import pygame, random

class Fruit:
    def __init__(self, img, fruit_type, spawn_func, width, height):
        self.img = img
        self.type = fruit_type
        self.rect = spawn_func(img)
        self.y = float(self.rect.y)
        self.width = width
        self.height = height

    def update(self, speed, dt, wind_dir, wind_strength, is_frozen):
        if is_frozen:
            return

        self.y += speed * dt
        self.rect.y = int(self.y)

        self.rect.x += wind_dir * wind_strength
        self.rect.x = max(
            0,
            min(self.width - self.rect.width, self.rect.x)
        )

    def draw(self, surface):
        surface.blit(self.img, self.rect)

    def is_off_screen(self):
        return self.rect.top > self.height
