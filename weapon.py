import math
import random
from typing import Optional

import pygame

import constants


class Weapon:
    

    SHOT_COOLDOWN = 300  

    def __init__(self, image: pygame.Surface, arrow_image: pygame.Surface) -> None:
        self.original_image = image
        self.arrow_image = arrow_image
        self.angle: float = 0.0
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect()
        self.fired: bool = False
        self.last_shot: int = pygame.time.get_ticks()

    def update(self, player) -> Optional["Arrow"]:
       
        self.rect.center = player.rect.center
        mouse_pos = pygame.mouse.get_pos()
        dx = mouse_pos[0] - self.rect.centerx
        dy = -(mouse_pos[1] - self.rect.centery) 
        self.angle = math.degrees(math.atan2(dy, dx))

        lmb = pygame.mouse.get_pressed()[0]
        now = pygame.time.get_ticks()

        arrow = None
        if lmb and not self.fired and (now - self.last_shot) >= self.SHOT_COOLDOWN:
            arrow = Arrow(self.arrow_image, self.rect.centerx, self.rect.centery, self.angle)
            self.fired = True
            self.last_shot = now

        if not lmb:
            self.fired = False

        return arrow

    def draw(self, surface: pygame.Surface) -> None:
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        x = self.rect.centerx - self.image.get_width() // 2
        y = self.rect.centery - self.image.get_height() // 2
        surface.blit(self.image, (x, y))


class Arrow(pygame.sprite.Sprite):
   

    def __init__(self, image: pygame.Surface, x: int, y: int, angle: float) -> None:
        super().__init__()
        self.original_image = image
        self.angle = angle
        self.image = pygame.transform.rotate(self.original_image, self.angle - 90)
        self.rect = self.image.get_rect(center=(x, y))

        rad = math.radians(angle)
        self.dx = math.cos(rad) * constants.ARROW_SPEED
        self.dy = -math.sin(rad) * constants.ARROW_SPEED  

    def update(
        self,
        screen_scroll: list[int],
        obstacle_tiles: list,
        enemy_list: list,
    ) -> tuple[int, Optional[pygame.Rect]]:
       
        self.rect.x += screen_scroll[0] + self.dx
        self.rect.y += screen_scroll[1] + self.dy

        if any(obs[1].colliderect(self.rect) for obs in obstacle_tiles):
            self.kill()
            return 0, None

        if (
            self.rect.right < 0
            or self.rect.left > constants.SCREEN_WIDTH
            or self.rect.bottom < 0
            or self.rect.top > constants.SCREEN_HEIGHT
        ):
            self.kill()
            return 0, None

        for enemy in enemy_list:
            if enemy.rect.colliderect(self.rect) and enemy.alive:
                damage = 10 + random.randint(-5, 5)
                enemy.health -= damage
                enemy.hit = True
                self.kill()
                return damage, enemy.rect

        return 0, None

    def draw(self, surface: pygame.Surface) -> None:
        x = self.rect.centerx - self.image.get_width() // 2
        y = self.rect.centery - self.image.get_height() // 2
        surface.blit(self.image, (x, y))


class Fireball(pygame.sprite.Sprite):

    def __init__(
        self,
        image: pygame.Surface,
        x: int, y: int,
        target_x: int, target_y: int,
    ) -> None:
        super().__init__()
        self.original_image = image
        dx = target_x - x
        dy = -(target_y - y)
        self.angle = math.degrees(math.atan2(dy, dx))
        self.image = pygame.transform.rotate(self.original_image, self.angle - 90)
        self.rect = self.image.get_rect(center=(x, y))

        rad = math.radians(self.angle)
        self.dx = math.cos(rad) * constants.FIREBALL_SPEED
        self.dy = -math.sin(rad) * constants.FIREBALL_SPEED

    def update(self, screen_scroll: list[int], player, obstacle_tiles: list) -> None:
        self.rect.x += screen_scroll[0] + self.dx
        self.rect.y += screen_scroll[1] + self.dy
        if any(obs[1].colliderect(self.rect) for obs in obstacle_tiles):
            self.kill()
            return

        if (
            self.rect.right < 0
            or self.rect.left > constants.SCREEN_WIDTH
            or self.rect.bottom < 0
            or self.rect.top > constants.SCREEN_HEIGHT
        ):
            self.kill()
            return

        if player.rect.colliderect(self.rect) and not player.hit:
            player.hit = True
            player.last_hit = pygame.time.get_ticks()
            player.health -= 10
            self.kill()

    def draw(self, surface: pygame.Surface) -> None:
        x = self.rect.centerx - self.image.get_width() // 2
        y = self.rect.centery - self.image.get_height() // 2
        surface.blit(self.image, (x, y))
