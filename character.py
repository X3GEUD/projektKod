import math
from typing import Optional

import pygame

import constants
from ai import EnemyAI, make_patrol_points


class Character:


    IDLE = 0
    RUN  = 1

    def __init__(self, x, y, health, mob_animations, char_type, boss, size):
        self.char_type  = char_type
        self.boss = boss
        self.score = 0
        self.flip  = False
        self.animation_list = mob_animations[char_type]
        self.frame_index = 0
        self.action  = self.IDLE
        self.update_time = pygame.time.get_ticks()
        self.running  = False
        self.health  = health
        self.max_health  = health
        self.alive  = True
        self.hit = False
        self.stunned = False
        self.last_hit = pygame.time.get_ticks()
        self.last_attack = pygame.time.get_ticks()

        self.image = self.animation_list[self.action][self.frame_index]
        self.rect = pygame.Rect(0, 0, constants.TILE_SIZE * size, constants.TILE_SIZE * size)
        self.rect.center = (x, y)

        if char_type != 0:
            patrol_pts = make_patrol_points(x, y, radius=3)
            self.ai_controller = EnemyAI(health, patrol_pts)
        else:
            self.ai_controller = None


    def move(self, dx, dy, obstacle_tiles, exit_tile=None):
        screen_scroll = [0, 0]
        level_complete = False
        self.running = dx != 0 or dy != 0

        if dx < 0:   self.flip = True
        elif dx > 0: self.flip = False

        if dx != 0 and dy != 0:
            factor = math.sqrt(2) / 2
            dx *= factor
            dy *= factor

        self.rect.x += dx
        for _, obs, *_ in obstacle_tiles:
            if obs.colliderect(self.rect):
                if dx > 0:  self.rect.right = obs.left
                elif dx < 0: self.rect.left = obs.right

        self.rect.y += dy
        for _, obs, *_ in obstacle_tiles:
            if obs.colliderect(self.rect):
                if dy > 0:  self.rect.bottom = obs.top
                elif dy < 0: self.rect.top   = obs.bottom

        if self.char_type == 0:
            level_complete = self._check_exit(exit_tile)
            screen_scroll  = self._update_scroll()

        return screen_scroll, level_complete

    def _check_exit(self, exit_tile):
        if exit_tile is None:
            return False
        _, exit_rect, *_ = exit_tile
        if not exit_rect.colliderect(self.rect):
            return False
        dist = math.hypot(self.rect.centerx - exit_rect.centerx,
                          self.rect.centery - exit_rect.centery)
        return dist < 20

    def _update_scroll(self):
        scroll = [0, 0]
        re = constants.SCREEN_WIDTH  - constants.SCROLL_THRESH
        be = constants.SCREEN_HEIGHT - constants.SCROLL_THRESH
        st = constants.SCROLL_THRESH

        if self.rect.right > re: scroll[0] = re - self.rect.right; self.rect.right = re
        if self.rect.left < st: scroll[0] = st - self.rect.left; self.rect.left = st
        if self.rect.bottom > be: scroll[1] = be - self.rect.bottom; self.rect.bottom = be
        if self.rect.top < st: scroll[1] = st - self.rect.top; self.rect.top = st

        return scroll


    def ai(self, player, obstacle_tiles, screen_scroll, fireball_image):
        import weapon

        STUN_CD = 100
        FIREBALL_CD = 700
        BOSS_RANGE = 500

        self.rect.x += screen_scroll[0]
        self.rect.y += screen_scroll[1]

        if self.ai_controller is not None and (
            screen_scroll[0] or screen_scroll[1]
        ):
            self.ai_controller.patrol_points = [
                (x + screen_scroll[0], y + screen_scroll[1])
                for x, y in self.ai_controller.patrol_points
            ]

            if self.ai_controller._last_seen is not None:
                x, y = self.ai_controller._last_seen
                self.ai_controller._last_seen = (
                    x + screen_scroll[0],
                    y + screen_scroll[1],
                )


        fireball = None
        line_of_sight = ((self.rect.centerx, self.rect.centery),
                         (player.rect.centerx, player.rect.centery))
        has_los = not any(obs[1].clipline(line_of_sight) for obs in obstacle_tiles)
        dist = math.hypot(self.rect.centerx - player.rect.centerx,
                          self.rect.centery  - player.rect.centery)

        if self.alive:
            if not self.stunned:
                ai_dx, ai_dy = self.ai_controller.decide(
                    pos=(self.rect.centerx, self.rect.centery),
                    health=self.health,
                    player_pos=(player.rect.centerx, player.rect.centery),
                    has_los=has_los,
                    dist=dist,
                    obstacle_tiles=obstacle_tiles,
                )
                self.move(ai_dx, ai_dy, obstacle_tiles)

                if (
                        dist < constants.ATTACK_RANGE
                        and has_los
                        and not player.hit
                    ):
                    player.health -= 10
                    player.hit     = True
                    player.last_hit = pygame.time.get_ticks()

                if self.boss and dist < BOSS_RANGE and has_los:
                    now = pygame.time.get_ticks()
                    if now - self.last_attack >= FIREBALL_CD:
                        fireball = weapon.Fireball(
                            fireball_image,
                            self.rect.centerx, self.rect.centery,
                            player.rect.centerx, player.rect.centery,
                        )
                        self.last_attack = now

            if self.hit:
                self.hit = False
                self.last_hit = pygame.time.get_ticks()
                self.stunned  = True
                self.running  = False
                self.update_action(self.IDLE)

            if pygame.time.get_ticks() - self.last_hit > STUN_CD:
                self.stunned = False

        return fireball


    def update(self):
        if self.health <= 0:
            self.health = 0
            self.alive  = False

        if self.char_type == 0 and self.hit:
            if pygame.time.get_ticks() - self.last_hit > 1000:
                self.hit = False

        self.update_action(self.RUN if self.running else self.IDLE)

        self.image = self.animation_list[self.action][self.frame_index]
        if pygame.time.get_ticks() - self.update_time > 70:
            self.frame_index = (self.frame_index + 1) % len(self.animation_list[self.action])
            self.update_time = pygame.time.get_ticks()

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.update_time = pygame.time.get_ticks()


    def draw(self, surface):
        flipped = pygame.transform.flip(self.image, self.flip, False)
        if self.char_type == 0:
            surface.blit(flipped, (self.rect.x, self.rect.y - constants.SCALE * constants.OFFSET))
        else:
            surface.blit(flipped, self.rect)
            if self.alive:
                self._draw_health_bar(surface)

    def _draw_health_bar(self, surface):
        bw = self.rect.width
        bx = self.rect.x
        by = self.rect.y - 8
        ratio = self.health / max(self.max_health, 1)
        pygame.draw.rect(surface, constants.RED, (bx, by, bw, 4))
        pygame.draw.rect(surface, (0, 200, 0),   (bx, by, int(bw * ratio), 4))
