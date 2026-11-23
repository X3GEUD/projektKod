import pygame

import constants
from button import Button
from character import Character
from items import Item
from weapon import Weapon
from world import World


def scale_img(image, scale):
    return pygame.transform.scale(
        image,
        (int(image.get_width() * scale), int(image.get_height() * scale))
    )


def draw_text(surface, text, font, color, x, y):
    surface.blit(font.render(text, True, color), (x, y))


def draw_text_centered(surface, text, font, color, y):
    img = font.render(text, True, color)
    x = (constants.SCREEN_WIDTH - img.get_width()) // 2
    surface.blit(img, (x, y))


class ScreenFade:
    WHOLE_SCREEN = 1
    VERTICAL_DOWN = 2

    def __init__(self, direction, colour, speed):
        self.direction = direction
        self.colour = colour
        self.speed = speed
        self.fade_counter = 0

    def fade(self, surface):
        self.fade_counter += self.speed
        w, h = constants.SCREEN_WIDTH, constants.SCREEN_HEIGHT
        fc = self.fade_counter
        if self.direction == self.WHOLE_SCREEN:
            pygame.draw.rect(surface, self.colour, (0 - fc, 0, w // 2, h))
            pygame.draw.rect(surface, self.colour, (w // 2 + fc, 0, w, h))
            pygame.draw.rect(surface, self.colour, (0, 0 - fc, w, h // 2))
            pygame.draw.rect(surface, self.colour, (0, h // 2 + fc, w, h))
        elif self.direction == self.VERTICAL_DOWN:
            pygame.draw.rect(surface, self.colour, (0, 0, w, fc))
        return self.fade_counter >= w

    def reset(self):
        self.fade_counter = 0


class DamageText(pygame.sprite.Sprite):
    def __init__(self, x, y, damage, color, font, scroll_ref):
        super().__init__()
        self.image = font.render(damage, True, color)
        self.rect = self.image.get_rect(center=(x, y))
        self.counter = 0
        self._scroll = scroll_ref

    def update(self):
        self.rect.x += self._scroll[0]
        self.rect.y += self._scroll[1]
        self.rect.y -= 1
        self.counter += 1
        if self.counter > 30:
            self.kill()


class HUD:
    def __init__(self, font, heart_images, coin_images):
        self.font = font
        self.heart_full = heart_images["full"]
        self.heart_half = heart_images["half"]
        self.heart_empty = heart_images["empty"]
        self.coin_images = coin_images

    def draw(self, surface, player, level):
        pygame.draw.rect(surface, constants.PANEL, (0, 0, constants.SCREEN_WIDTH, 50))
        pygame.draw.line(surface, constants.WHITE, (0, 50), (constants.SCREEN_WIDTH, 50))
        self._draw_hearts(surface, player.health)
        draw_text(
            surface,
            f"LEVEL: {level}",
            self.font,
            constants.WHITE,
            constants.SCREEN_WIDTH // 2 - 50,
            15,
        )
        draw_text(
            surface,
            f"X{player.score}",
            self.font,
            constants.WHITE,
            constants.SCREEN_WIDTH - 100,
            15,
        )

    def _draw_hearts(self, surface, health):
        half_drawn = False
        for i in range(5):
            if health >= (i + 1) * 20:
                surface.blit(self.heart_full, (10 + i * 50, 0))
            elif (health % 20 > 0) and not half_drawn:
                surface.blit(self.heart_half, (10 + i * 50, 0))
                half_drawn = True
            else:
                surface.blit(self.heart_empty, (10 + i * 50, 0))


class GameOverScreen:
    def __init__(self, font, big_font):
        self.font = font
        self.big_font = big_font
        cx = constants.SCREEN_WIDTH // 2
        cy = constants.SCREEN_HEIGHT // 2
        self.restart_button = Button(cx - 100, cy + 20, 200, 60, "RESTART")
        self.exit_button = Button(cx - 100, cy + 100, 200, 60, "EXIT")

    def draw(self, surface, score):
        overlay = pygame.Surface((constants.SCREEN_WIDTH, constants.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        draw_text_centered(
            surface,
            "GAME OVER",
            self.big_font,
            constants.PINK,
            constants.SCREEN_HEIGHT // 2 - 100,
        )
        draw_text_centered(
            surface,
            f"SCORE: {score}",
            self.font,
            constants.WHITE,
            constants.SCREEN_HEIGHT // 2 - 40,
        )

        restart = self.restart_button.draw(surface)
        exiting = self.exit_button.draw(surface)
        return restart, exiting


class VictoryScreen:
    def __init__(self, font, big_font):
        self.font = font
        self.big_font = big_font
        cx = constants.SCREEN_WIDTH // 2
        cy = constants.SCREEN_HEIGHT // 2
        self.exit_button = Button(cx - 100, cy + 80, 200, 60, "EXIT")

    def draw(self, surface, score, level):
        overlay = pygame.Surface((constants.SCREEN_WIDTH, constants.SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surface.blit(overlay, (0, 0))

        draw_text_centered(
            surface,
            "Victory!",
            self.big_font,
            (255, 215, 0),
            constants.SCREEN_HEIGHT // 2 - 120,
        )
        draw_text_centered(
            surface,
            f"COMPLETED LEVELS: {level}",
            self.font,
            constants.WHITE,
            constants.SCREEN_HEIGHT // 2 - 50,
        )
        draw_text_centered(
            surface,
            f"FINAL SCORE: {score}",
            self.font,
            constants.WHITE,
            constants.SCREEN_HEIGHT // 2 - 10,
        )

        return self.exit_button.draw(surface)


MAX_LEVEL = 5


def main():
    pygame.init()

    screen = pygame.display.set_mode((constants.SCREEN_WIDTH, constants.SCREEN_HEIGHT))
    pygame.display.set_caption("Dungeon Hero")
    clock = pygame.time.Clock()

    font = pygame.font.SysFont(None, 20)
    big_font = pygame.font.SysFont(None, 40)

    heart_images = {
        "empty": scale_img(pygame.image.load("assets/images/items/heart_empty.png").convert_alpha(), constants.ITEM_SCALE),
        "half":  scale_img(pygame.image.load("assets/images/items/heart_half.png").convert_alpha(), constants.ITEM_SCALE),
        "full":  scale_img(pygame.image.load("assets/images/items/heart_full.png").convert_alpha(), constants.ITEM_SCALE),
    }
    coin_images = [
        scale_img(pygame.image.load(f"assets/images/items/coin_f{i}.png").convert_alpha(), constants.ITEM_SCALE)
        for i in range(4)
    ]
    red_potion = scale_img(pygame.image.load("assets/images/items/potion_red.png").convert_alpha(), constants.POTION_SCALE)
    item_images = [coin_images, red_potion]
    bow_image = scale_img(pygame.image.load("assets/images/weapons/bow.png").convert_alpha(), constants.WEAPON_SCALE)
    arrow_image = scale_img(pygame.image.load("assets/images/weapons/arrow.png").convert_alpha(), constants.WEAPON_SCALE)
    fireball_image = scale_img(pygame.image.load("assets/images/weapons/fireball.png").convert_alpha(), constants.FIREBALL_SCALE)

    tile_list = [
        pygame.transform.scale(
            pygame.image.load(f"assets/images/tiles/{i}.png").convert_alpha(),
            (constants.TILE_SIZE, constants.TILE_SIZE),
        )
        for i in range(constants.TILE_TYPES)
    ]

    mob_types = ["elf", "imp", "skeleton", "pumpkin_dude", "muddy", "chort", "big_demon"]
    mob_animations = []
    for mob in mob_types:
        anim = []
        for anim_type in ("idle", "run"):
            frames = [
                scale_img(
                    pygame.image.load(f"assets/images/characters/{mob}/{anim_type}/{i}.png").convert_alpha(),
                    constants.SCALE,
                )
                for i in range(4)
            ]
            anim.append(frames)
        mob_animations.append(anim)

    cx = constants.SCREEN_WIDTH // 2
    cy = constants.SCREEN_HEIGHT // 2
    start_button = Button(cx - 210, cy - 80, 200, 60, "START")
    exit_button = Button(cx + 10, cy - 80, 200, 60, "EXIT")
    resume_button = Button(cx - 210, cy - 80, 200, 60, "RESUME")
    pause_exit = Button(cx + 10, cy - 80, 200, 60, "EXIT")

    gameover_screen = GameOverScreen(font, big_font)
    victory_screen = VictoryScreen(font, big_font)

    hud = HUD(font, heart_images, coin_images)
    intro_fade = ScreenFade(ScreenFade.WHOLE_SCREEN, constants.BLACK, 4)
    death_fade = ScreenFade(ScreenFade.VERTICAL_DOWN, constants.MENU_BG, 4)

    damage_text_group = pygame.sprite.Group()
    arrow_group = pygame.sprite.Group()
    item_group = pygame.sprite.Group()
    fireball_group = pygame.sprite.Group()
    screen_scroll = [0, 0]

    def clear_groups():
        for g in (damage_text_group, arrow_group, item_group, fireball_group):
            g.empty()

    def load_level(level, keep_health=True, keep_score=True):
        nonlocal world, player, enemy_list, bow, score_coin, screen_scroll

        prev_health = player.health if player and keep_health else 100
        prev_score  = player.score if player and keep_score else 0

        clear_groups()
        screen_scroll = [0, 0]

        world = World()
        world.generate_and_process(level, tile_list, item_images, mob_animations)

        player = world.player
        player.health = prev_health
        player.score = prev_score
        enemy_list = world.character_list
        bow = Weapon(bow_image, arrow_image)

        score_coin = Item(constants.SCREEN_WIDTH - 115, 23, 0, coin_images, True)
        item_group.add(*world.item_list)

    world = None
    player = None
    enemy_list = []
    bow = None
    score_coin = None

    level = 1
    start_game = False
    pause_game = False
    start_intro = False
    show_gameover = False
    show_victory  = False

    moving_left = False
    moving_right = False
    moving_up = False
    moving_down = False

    run = True
    while run:
        clock.tick(constants.FPS)

        if not start_game:
            screen.fill(constants.MENU_BG)
            draw_text_centered(screen, "Dungeon hero", big_font, constants.WHITE, cy - 220)
            if start_button.draw(screen):
                level = 1
                load_level(level, keep_health=False, keep_score=False)
                start_game = True
                start_intro = True
            if exit_button.draw(screen):
                run = False

        elif pause_game:
            screen.fill(constants.MENU_BG)
            draw_text_centered(screen, "PAUSED", big_font, constants.WHITE, cy - 220)
            if resume_button.draw(screen):
                pause_game = False
            if pause_exit.draw(screen):
                run = False

        elif show_gameover:
            screen.fill(constants.BG)
            world.draw(screen)
            restart, exiting = gameover_screen.draw(screen, player.score)
            if restart:
                show_gameover = False
                level = 1
                load_level(level, keep_health=False, keep_score=False)
                death_fade.reset()
                start_intro = True
            if exiting:
                run = False

        elif show_victory:
            screen.fill(constants.BG)
            world.draw(screen)
            if victory_screen.draw(screen, player.score, level):
                run = False

        else:
            screen.fill(constants.BG)

            if player.alive:
                dx = (constants.SPEED if moving_right else 0) - (constants.SPEED if moving_left else 0)
                dy = (constants.SPEED if moving_down else 0) - (constants.SPEED if moving_up else 0)

                screen_scroll, level_complete = player.move(
                    dx, dy, world.obstacle_tiles, world.exit_tile
                )

                world.update(screen_scroll)

                for enemy in enemy_list:
                    fb = enemy.ai(player, world.obstacle_tiles, screen_scroll, fireball_image)
                    if fb:
                        fireball_group.add(fb)
                    if enemy.alive:
                        enemy.update()

                player.update()

                arrow = bow.update(player)
                if arrow:
                    arrow_group.add(arrow)

                for arrow in arrow_group:
                    dmg, dmg_pos = arrow.update(screen_scroll, world.obstacle_tiles, enemy_list)
                    if dmg:
                        dt = DamageText(
                            dmg_pos.centerx,
                            dmg_pos.y,
                            str(dmg),
                            constants.RED,
                            font,
                            screen_scroll,
                        )
                        damage_text_group.add(dt)

                damage_text_group.update()
                fireball_group.update(screen_scroll, player, world.obstacle_tiles)
                item_group.update(screen_scroll, player)

                if level_complete:
                    boss_alive = any(
                        enemy.boss and enemy.alive
                        for enemy in enemy_list
                    )

                    if level == MAX_LEVEL and boss_alive:
                        pass
                    else:
                        if level == MAX_LEVEL:
                            show_victory = True
                        else:
                            level += 1
                            load_level(level, keep_health=True, keep_score=True)
                            start_intro = True

            world.draw(screen)
            for enemy in enemy_list:
                enemy.draw(screen)
            player.draw(screen)
            bow.draw(screen)
            for arrow in arrow_group:
                arrow.draw(screen)
            for fb in fireball_group:
                fb.draw(screen)
            damage_text_group.draw(screen)
            item_group.draw(screen)
            hud.draw(screen, player, level)
            score_coin.draw(screen)

            if start_intro:
                if intro_fade.fade(screen):
                    start_intro = False
                    intro_fade.reset()

            if not player.alive:
                if death_fade.fade(screen):
                    show_gameover = True

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_a:
                    moving_left = True
                if event.key == pygame.K_d:
                    moving_right = True
                if event.key == pygame.K_w:
                    moving_up = True
                if event.key == pygame.K_s:
                    moving_down = True
                if event.key == pygame.K_ESCAPE:
                    pause_game = not pause_game
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_a:
                    moving_left = False
                if event.key == pygame.K_d:
                    moving_right = False
                if event.key == pygame.K_w:
                    moving_up = False
                if event.key == pygame.K_s:
                    moving_down = False

        pygame.display.update()

    pygame.quit()


if __name__ == "__main__":
    main()