import pygame

import constants


HEALTH_POTION = 1
COIN = 0


class Item(pygame.sprite.Sprite):
    def __init__(self, x, y, item_type, animation_list, dummy_coin=False):
        pygame.sprite.Sprite.__init__(self)
        self.item_type = item_type
        self.animation_list = animation_list
        self.frame_index = 0
        self.update_time = pygame.time.get_ticks()
        self.dummy_coin = dummy_coin

        if item_type == HEALTH_POTION:
            self.image = animation_list[0]
        else:
            self.image = animation_list[self.frame_index]

        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

    def update(self, screen_scroll, player):
        self.rect.x += screen_scroll[0]
        self.rect.y += screen_scroll[1]

        if self.item_type == COIN and not self.dummy_coin:
            animation_cooldown = 150
            self.image = self.animation_list[self.frame_index]

            if pygame.time.get_ticks() - self.update_time > animation_cooldown:
                self.update_time += animation_cooldown
                self.frame_index += 1

                if self.frame_index >= len(self.animation_list):
                    self.frame_index = 0

        if self.rect.colliderect(player.rect):
            if self.item_type == COIN and not self.dummy_coin:
                player.score += 1
                self.kill()
            elif self.item_type == HEALTH_POTION:
                player.health += 25
                if player.health > 100:
                    player.health = 100
                self.kill()

    def draw(self, surface):
        surface.blit(self.image, self.rect)