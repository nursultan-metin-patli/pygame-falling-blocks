from fruit import Fruit
import pygame, random
from sys import exit

# ------------------ CONFIG ------------------
WIDTH, HEIGHT = 800, 600
FPS = 60

GAME_MENU, GAME_PLAY, GAME_OVER = range(3)

DIFFICULTIES = {
    "Easy":   {"start": 2,  "speedup": 0.2, "max": 7, "fruit_delay": 1500},
    "Medium": {"start": 2.5,  "speedup": 0.4, "max": 8, "fruit_delay": 1000},
    "Hard":   {"start": 3, "speedup": 0.6, "max": 10, "fruit_delay": 500},
}

def load_high_scores(file_name = "highest_score.txt"):
    scores = {"Easy": 0, "Medium": 0, "Hard": 0}
    try:
        with open(file_name, "r") as file:
            for line in file:
                name, value = line.strip().split("=")
                scores[name] = int(value)
    except FileNotFoundError:
        pass

    return scores

def save_high_scores(scores, file_name = "highest_score.txt"):

    with open(file_name, "w") as file:
        for difficulty, score in scores.items():
            file.write(f"{difficulty}={score}\n")

def update_high_score(difficulty, score):
    scores = load_high_scores()
    previous_score = scores[difficulty]
    if score > previous_score:
        scores[difficulty] = score
        save_high_scores(scores)
    return scores

def create_fruit(lives):
    special_chance = 0.08  # 10%
    assist_chance = 0.04
    normal_choices = fruit_imgs[:-4]

    if lives <= 1:
        img = random.choice(normal_choices+[fruit_imgs[-1]])
        fruit_type = "heart" if img == fruit_imgs[-1] else "normal"
    elif random.random() < assist_chance:
        img = fruit_imgs[-2]
        fruit_type = "assist"
    elif random.random() < special_chance:
        img = random.choice(fruit_imgs[-4:-2])  # special
        fruit_type = "golden" if img == fruit_imgs[-4] else "freeze"
    else:
        img = random.choice(normal_choices)
        fruit_type = "normal"

    return Fruit(
        img,
        fruit_type,
        spawn_fruit,
        WIDTH,
        HEIGHT
    )

# ------------------ HELPERS ------------------
def spawn_fruit(img):
    x = random.randint(0, WIDTH - img.get_width())
    y = -img.get_height()
    return img.get_rect(topleft=(x, y))

# ------------------ INIT ------------------
pygame.init()
pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
VIRTUAL_WIDTH, VIRTUAL_HEIGHT = 800, 600
virtual_screen = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT))
pygame.display.set_caption("Falling Blocks")
clock = pygame.time.Clock()

font_big   = pygame.font.SysFont("arialblack", 72)
font_mid   = pygame.font.SysFont("arial", 40)
font_small = pygame.font.SysFont("arial", 24)

# ------------------ ASSETS ------------------
background = pygame.transform.scale(
    pygame.image.load("Pictures/background.png"),
    (VIRTUAL_WIDTH, VIRTUAL_HEIGHT)
)

cup_img_original = pygame.transform.scale(
    pygame.image.load("Pictures/cup.png").convert_alpha(), (100, 200)
)
cup_rect = cup_img_original.get_rect(midbottom=(WIDTH//2, HEIGHT-10))

fruit_imgs = []
for name in ["apple", "banana", "grape", "orange", "watermelon", "golden_fruit", "frozen_fruit", "assist_fruit", "heart_fruit"]:
    img = pygame.image.load(f"Pictures/{name}.png").convert_alpha()
    if name in ["golden_fruit", "frozen_fruit", "assist_fruit", "heart_fruit"]:
        img = pygame.transform.scale(img, (img.get_width()//6, img.get_height()//6))
    else:
        img = pygame.transform.scale(img, (img.get_width()//4, img.get_height()//4))
    fruit_imgs.append(img)

heart_img = pygame.image.load("Pictures/heart.png")
heart_img = pygame.transform.scale(heart_img, (heart_img.get_width()//4, heart_img.get_height()//4))
empty_heart_img = pygame.image.load("Pictures/empty_heart.png")
empty_heart_img = pygame.transform.scale(empty_heart_img, (empty_heart_img.get_width()//4, empty_heart_img.get_height()//4))
dead_img = pygame.image.load("Pictures/dead.png")
dead_img = pygame.transform.scale(dead_img, (dead_img.get_width()//4, dead_img.get_height()//4))
pause_img = pygame.image.load("Pictures/pause.png")
plus_five = pygame.image.load("Pictures/plus_five.png")
plus_five = pygame.transform.scale(plus_five, (plus_five.get_width()//8, plus_five.get_height()//8))
combo10_img = pygame.image.load("Pictures/combo10.png")
combo10_img = pygame.transform.scale(combo10_img, (combo10_img.get_width()//8, combo10_img.get_height()//8))

# ------------------ GAME STATE ------------------
state = GAME_MENU
difficulty_names = list(DIFFICULTIES)
difficulty_idx = 0

difficulty = None
speed = 0
score = 0
combo = 0
max_combo = 0

paused = False
fruit_delay = 0
last_fruit = pygame.time.get_ticks()
FREEZE_DURATION = 2000  # milliseconds (2 seconds)
frozen = 0
fruits = []
lives = 3
wind_dir = 0              # -1 = left, 0 = calm, 1 = right
wind_strength = 0.0
next_wind_change = 0
WIND_INTERVAL_MIN = 800
WIND_INTERVAL_MAX = 2000
ASSIST_DURATION = 5000
CUP_WIDTH, CUP_HEIGHT = cup_img_original.get_size()
is_assisting = False
assist_end_time = 0
base_scale = 1.0
assist_scale = 1.0
muted = False
golden_catch_times = []
GOLDEN_TIME = 2000
golden_rects = []
COMBO_10_TIME = 800
combo10_times = []
combo10_rects = []
combo10_values = []
shake_time = 0
shake_strength = 0
flash_time = 0
flash_time_freeze = 0
slowmo_end = 0

# ------------------ SOUNDS ------------------

pygame.mixer.music.load("Sounds/menu.mp3")
pygame.mixer.music.set_volume(0.2)
pygame.mixer.music.play(-1)

fruit_caught_sound = pygame.mixer.Sound("Sounds/fruit-caught.wav")
game_over_sound = pygame.mixer.Sound("Sounds/game-over-short.wav")
menu_move_sound = pygame.mixer.Sound("Sounds/menu-move.wav")
pause_pressed_sound = pygame.mixer.Sound("Sounds/pause-pressed.wav")
golden_fruit_caught_sound = pygame.mixer.Sound("Sounds/golden-fruit-caught.wav")
frozen_fruit_caught_sound = pygame.mixer.Sound("Sounds/freeze_sound.wav")

# ------------------ MAIN LOOP ------------------
while True:
    clock.tick(FPS)
    now = pygame.time.get_ticks()
    # -------- EVENTS --------
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                exit()

            if state == GAME_MENU:
                if event.key == pygame.K_UP:
                    difficulty_idx = (difficulty_idx - 1) % len(difficulty_names)
                    menu_move_sound.play()
                elif event.key == pygame.K_DOWN:
                    difficulty_idx = (difficulty_idx + 1) % len(difficulty_names)
                    menu_move_sound.play()
                elif event.key == pygame.K_RETURN:
                    difficulty = difficulty_names[difficulty_idx]
                    settings = DIFFICULTIES[difficulty]
                    lives = 3
                    base_scale = 1.0
                    assist_scale = 1.0
                    speed = settings["start"]
                    score = 0
                    fruit_delay = settings["fruit_delay"]
                    last_fruit = now
                    state = GAME_PLAY
                    pygame.mixer.music.load("Sounds/background-gameplay.mp3")
                    pygame.mixer.music.set_volume(0.2)
                    pygame.mixer.music.play(-1)
                    wind_dir = random.choice([-1, 0, 1])
                    wind_strength = speed / 3
                    next_wind_change = now + random.randint(WIND_INTERVAL_MIN, WIND_INTERVAL_MAX)


            elif state == GAME_PLAY:
                if event.key == pygame.K_p:
                    paused = not paused
                    pygame.mixer.music.pause() if paused else pygame.mixer.music.unpause()
                    pause_pressed_sound.play()
                elif event.key == pygame.K_m:
                    muted = not muted
                    pygame.mixer.music.set_volume(0 if muted else 0.2)


            elif state == GAME_OVER and event.key == pygame.K_r:
                state = GAME_MENU
                pygame.mixer.music.load("Sounds/menu.mp3")
                pygame.mixer.music.set_volume(0.2)
                pygame.mixer.music.play(-1)

    # -------- INPUT --------
    keys = pygame.key.get_pressed()
    if state == GAME_PLAY and not paused:
        if keys[pygame.K_LEFT] and cup_rect.left > 0:
            cup_rect.x -= 10
        if keys[pygame.K_RIGHT] and cup_rect.right < WIDTH:
            cup_rect.x += 10

    is_frozen = now < frozen
    is_assisting = now < assist_end_time
    assist_scale = 1.3 if is_assisting else 1

    # -------- UPDATE --------
    if state == GAME_PLAY and not paused:

        if now - last_fruit >= fruit_delay and not is_frozen and len(fruits) <= 2:
            fruits.append(create_fruit(lives))
            last_fruit = now

        for i, time in enumerate(golden_catch_times):
            if now < time:
                golden_rects[i].y -= 2
            else:
                del golden_catch_times[i]
                del golden_rects[i]

        for i, time in enumerate(combo10_times):
            if now < time:
                combo10_rects[i].y -= 2
            else:
                del combo10_rects[i]
                del combo10_times[i]
                del combo10_values[i]

        final_scale = base_scale * assist_scale

        new_width = int(CUP_WIDTH * final_scale)
        new_height = int(CUP_HEIGHT * final_scale)

        center_x = cup_rect.centerx
        cup_img = pygame.transform.scale(cup_img_original, (new_width, new_height))
        cup_rect = cup_img.get_rect(midbottom=(center_x, HEIGHT-10))

        if not is_frozen:
            if score >= 40:
                strength = speed
            elif score >= 20:
                strength = speed / 1.5
            elif score >= 10:
                strength = speed / 3
            else:
                strength = 0

            if now >= next_wind_change:
                wind_dir = random.choice([-1, 0, 1])
                wind_strength = strength
                next_wind_change = now + random.randint(
                    WIND_INTERVAL_MIN, WIND_INTERVAL_MAX
                )
        else:
            wind_dir = 0

        dt = min(clock.get_time(), 50) / 16.67
        dt = dt * 0.3 if now < slowmo_end else dt

        for fruit in fruits[:]:
            fruit.update(speed, dt, wind_dir, wind_strength, is_frozen)

        for fruit in fruits[:]:
            # collision
            if cup_rect.colliderect(fruit.rect):
                if fruit.type == "normal":
                    fruit_caught_sound.play()
                    score += 1
                    shake_time = now + 120
                    shake_strength = 3
                elif fruit.type == "golden":
                    golden_fruit_caught_sound.play()
                    golden_catch_times.append(now + GOLDEN_TIME)
                    golden_rects.append(fruit.rect.copy())
                    score += 5
                    shake_time = now + 200
                    shake_strength = 8
                elif fruit.type == "freeze":
                    frozen_fruit_caught_sound.play()
                    frozen = now + FREEZE_DURATION
                    score += 1
                    shake_time = now + 120
                    shake_strength = 3
                    flash_time_freeze = now + 80
                elif fruit.type == "assist":
                    assist_end_time = now + ASSIST_DURATION
                    shake_time = now + 120
                    shake_strength = 3
                elif fruit.type == "heart":
                    base_scale = min(1.5, base_scale*1.3) if 0 <= lives < 3 else base_scale
                    lives = min(lives + 1, 3)
                    shake_time = now + 120
                    shake_strength = 3
                if fruit.type in ("normal", "golden", "freeze"):
                    combo += 1
                else:
                    pass
                max_combo = max(combo, max_combo)
                if combo > 0 and combo % 10 == 0:
                    score += 3
                    combo10_times.append(now + COMBO_10_TIME)
                    combo10_rects.append(fruit.rect.copy())
                    combo10_values.append(combo)
                    shake_time = now + 200
                    shake_strength = 8
                    flash_time = now + 80
                    slowmo_end = now + 2000
                if fruit.type in ("normal", "golden", "freeze"):
                    speed = min(speed + DIFFICULTIES[difficulty]["speedup"],
                                DIFFICULTIES[difficulty]["max"])
                fruits.remove(fruit)
                continue

            # missed fruit
            if fruit.is_off_screen():
                shake_time = now + 250
                shake_strength = 12
                lives -= 1
                base_scale = max(0.5, base_scale / 1.3)
                fruits.remove(fruit)
                combo = 0
                if lives <= 0:
                    state = GAME_OVER
                    fruits = []
                    highest_scores = update_high_score(difficulty, score)
                    high_score = highest_scores[difficulty]
                    text = font_small.render(f"High Score ({difficulty}): {high_score}" , True, (0,0,0))
                    text_rect = text.get_rect(center=(WIDTH//2, 400))
                    game_over_sound.play()
                    pygame.mixer.music.stop()
                    break

    # -------- DRAW --------
    virtual_screen.blit(background, (0, 0))

    if state == GAME_MENU:
        title = font_big.render("Falling Blocks", True, (0,0,0))
        virtual_screen.blit(title, title.get_rect(center=(WIDTH//2, 150)))

        for i, name in enumerate(difficulty_names):
            col = (200,0,0) if i == difficulty_idx else (0,0,0)
            txt = font_mid.render(name, True, col)
            virtual_screen.blit(txt, txt.get_rect(center=(WIDTH//2, 300+i*50)))

    elif state in (GAME_PLAY, GAME_OVER):

        if lives == 3:
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40, 100)))
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40+heart_img.get_width()+screen.get_width()//160, 100)))
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40+2*heart_img.get_width()+2*screen.get_width()//160, 100)))
        elif lives == 2:
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40, 100)))
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40+heart_img.get_width()+screen.get_width()//160, 100)))
            virtual_screen.blit(empty_heart_img, empty_heart_img.get_rect(center=(40+heart_img.get_width()*2+2*screen.get_width()//160, 100)))
        elif lives == 1:
            virtual_screen.blit(heart_img, heart_img.get_rect(center=(40, 100)))
            virtual_screen.blit(empty_heart_img, empty_heart_img.get_rect(center=(40+heart_img.get_width()+screen.get_width()//160, 100)))
            virtual_screen.blit(empty_heart_img, empty_heart_img.get_rect(center=(40+heart_img.get_width()+empty_heart_img.get_width()+2*screen.get_width()//160, 100)))
        else:
            virtual_screen.blit(dead_img, dead_img.get_rect(center=(40, 100)))
            virtual_screen.blit(dead_img, dead_img.get_rect(center=(40+dead_img.get_width()+screen.get_width()/160, 100)))
            virtual_screen.blit(dead_img, dead_img.get_rect(center=(40+2*dead_img.get_width()+2*screen.get_width()/160, 100)))

        info_background = pygame.Surface((screen.get_width(), 75), pygame.SRCALPHA)
        info_background.fill((30, 30, 30, 180))  # dark + transparent

        virtual_screen.blit(info_background, (0, 0))

        hint_board = pygame.Surface((VIRTUAL_WIDTH // 5, 75), pygame.SRCALPHA)
        hint_board.fill((30, 30, 30, 180))  # dark + transparent

        virtual_screen.blit(hint_board, (VIRTUAL_WIDTH-VIRTUAL_WIDTH//5, 0))

        mute_text = font_small.render("[M] Mute" if not muted else "[M] Unmute", True, (255, 255, 255))
        pause_text = font_small.render("[P] Pause" if not paused else "[P] Resume", True, (255, 255, 255))

        virtual_screen.blit(mute_text, (VIRTUAL_WIDTH-VIRTUAL_WIDTH//5+15, 10))
        virtual_screen.blit(pause_text, (VIRTUAL_WIDTH-VIRTUAL_WIDTH //5+15, 35))

        for rectangle in golden_rects:
            virtual_screen.blit(plus_five, rectangle)

        for i, rectangle in enumerate(combo10_rects):
            combo_rect = combo10_img.get_rect(center=rectangle.center)
            virtual_screen.blit(combo10_img, combo_rect)
            text_combo10 = font_small.render(f"x{combo10_values[i]}", True, (255, 255, 255))
            virtual_screen.blit(text_combo10, text_combo10.get_rect(center=combo_rect.center))

        score_text = font_small.render(f"Score: {score}", True, (255, 255, 255))
        virtual_screen.blit(score_text, (10, 10))
        virtual_screen.blit(font_small.render(f"Difficulty: {difficulty}", True, (255, 255, 255)), (10, 35))

        if combo >= 3:
            combo_text = font_small.render(f"Combo x{combo}", True, (255, 255, 255))
            virtual_screen.blit(combo_text, (10 + score_text.get_width() + 10, 10))

        virtual_screen.blit(cup_img, cup_rect)
        for fruit in fruits:
            fruit.draw(virtual_screen)
        if paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,120))
            virtual_screen.blit(overlay, (0,0))
            pause_rect = pause_img.get_rect(center=(WIDTH//2, HEIGHT//2))
            virtual_screen.blit(pause_img, pause_rect)

        if state == GAME_OVER:
            over = font_big.render("GAME OVER", True, (200,0,0))
            virtual_screen.blit(over, over.get_rect(center=(WIDTH//2, HEIGHT//2)))
            hint = font_small.render("R = Menu | ESC = Quit", True, (0,0,0))
            virtual_screen.blit(hint, hint.get_rect(center=(WIDTH//2, HEIGHT//2+60)))
            virtual_screen.blit(text, text_rect)

    win_w, win_h = screen.get_size()
    scale = min(win_w / VIRTUAL_WIDTH, win_h / VIRTUAL_HEIGHT)

    scaled_w = int(VIRTUAL_WIDTH * scale)
    scaled_h = int(VIRTUAL_HEIGHT * scale)

    if now < flash_time:
        flash = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        flash.fill((255, 255, 255, 120))
        virtual_screen.blit(flash, (0, 0))

    if now < flash_time_freeze:
        flash_freeze = pygame.Surface((VIRTUAL_WIDTH, VIRTUAL_HEIGHT), pygame.SRCALPHA)
        flash_freeze.fill((0, 0, 255, 120))
        virtual_screen.blit(flash_freeze, (0, 0))

    scaled_surface = pygame.transform.scale(
        virtual_screen, (scaled_w, scaled_h)
    )

    x = (win_w - scaled_w) // 2
    y = (win_h - scaled_h) // 2

    screen.fill((0, 0, 0))  # black bars

    shake_x = shake_y = 0
    if now < shake_time:
        shake_x = random.randint(-shake_strength, shake_strength)
        shake_y = random.randint(-shake_strength, shake_strength)

    screen.blit(scaled_surface, (x + shake_x, y + shake_y))
    pygame.display.flip()


