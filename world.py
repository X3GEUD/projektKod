import pygame

import constants
from character import Character
from items import Item
from dungeon_generator import DungeonGenerator

TILE_FLOOR    = 0
TILE_WALL     = 7
TILE_EXIT     = 8
TILE_COIN     = 9
TILE_POTION   = 10
TILE_PLAYER   = 11
TILE_ENEMY_FIRST = 12
TILE_ENEMY_LAST  = 16
TILE_BOSS     = 17


class World:
 
    def __init__(self):
        self.map_tiles: list = []
        self.obstacle_tiles: list = []
        self.exit_tile: list | None = None
        self.item_list: list = []
        self.player:  Character | None = None
        self.character_list: list = []

    def generate_and_process(self, level, tile_list, item_images, mob_animations):
      
        gen = DungeonGenerator(cols=constants.COLS, rows=constants.ROWS, level=level)
        data = gen.generate()
        self.process_data(data, tile_list, item_images, mob_animations)

    def process_data(self, data, tile_list, item_images, mob_animations):
        self.map_tiles = []
        self.obstacle_tiles = []
        self.exit_tile  = None
        self.item_list = []
        self.player = None
        self.character_list = []

        for y, row in enumerate(data):
            for x, tile_id in enumerate(row):
                if tile_id < 0:
                    continue

                image = tile_list[tile_id]
                image_x = x * constants.TILE_SIZE
                image_y = y * constants.TILE_SIZE
                image_rect = image.get_rect(center=(image_x, image_y))
                tile_data  = [image, image_rect, image_x, image_y]

                if tile_id == TILE_WALL:
                    self.obstacle_tiles.append(tile_data)

                elif tile_id == TILE_EXIT:
                    self.exit_tile = tile_data

                elif tile_id == TILE_COIN:
                    self.item_list.append(Item(image_x, image_y, 0, item_images[0]))
                    tile_data[0] = tile_list[TILE_FLOOR]

                elif tile_id == TILE_POTION:
                    self.item_list.append(Item(image_x, image_y, 1, [item_images[1]]))
                    tile_data[0] = tile_list[TILE_FLOOR]

                elif tile_id == TILE_PLAYER:
                    self.player = Character(image_x, image_y, 100, mob_animations, 0, False, 1)
                    tile_data[0] = tile_list[TILE_FLOOR]

                elif TILE_ENEMY_FIRST <= tile_id <= TILE_ENEMY_LAST:
                    char_type = tile_id - 11
                    enemy = Character(image_x, image_y, 100, mob_animations, char_type, False, 1)
                    self.character_list.append(enemy)
                    tile_data[0] = tile_list[TILE_FLOOR]

                elif tile_id == TILE_BOSS:
                    if not any(enemy.boss for enemy in self.character_list):
                        boss = Character(
                            image_x, image_y, 200,
                            mob_animations, 6, True, 2
                        )
                        self.character_list.append(boss)
                    tile_data[0] = tile_list[TILE_FLOOR]

                self.map_tiles.append(tile_data)

    def update(self, screen_scroll):
        for tile in self.map_tiles:
            tile[2] += screen_scroll[0]
            tile[3] += screen_scroll[1]
            tile[1].center = (tile[2], tile[3])

    def draw(self, surface):
        for tile in self.map_tiles:
            surface.blit(tile[0], tile[1])
