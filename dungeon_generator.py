import random
from dataclasses import dataclass, field

TILE_FLOOR = 0
TILE_WALL = 7
TILE_EXIT = 8
TILE_COIN = 9
TILE_POTION = 10
TILE_PLAYER = 11
TILE_IMP = 12
TILE_SKELETON = 13
TILE_PUMPKIN_DUDE = 14
TILE_MUDDY = 15
TILE_CHORT = 16
TILE_BOSS = 17

ENEMY_TILES = [TILE_IMP, TILE_SKELETON, TILE_PUMPKIN_DUDE, TILE_MUDDY, TILE_CHORT]


@dataclass
class Room:

    x: int
    y: int
    w: int
    h: int

    @property
    def center(self) -> tuple[int, int]:
        return (self.x + self.w // 2, self.y + self.h // 2)

    @property
    def inner_tiles(self) -> list[tuple[int, int]]:
        return [
            (self.x + dx, self.y + dy)
            for dx in range(1, self.w - 1)
            for dy in range(1, self.h - 1)
        ]


@dataclass
class BSPNode:

    x: int
    y: int
    w: int
    h: int
    left:  "BSPNode | None" = field(default=None, repr=False)
    right: "BSPNode | None" = field(default=None, repr=False)
    room:  "Room | None" = None

    def is_leaf(self) -> bool:
        return self.left is None and self.right is None


class DungeonGenerator:
   

    MIN_ROOM_SIZE = 6
    MAX_ROOM_SIZE = 12
    MIN_SPLIT_SIZE = 8
    CORRIDOR_WIDTH = 3   

    def __init__(self, cols: int, rows: int, level: int = 1, seed: int | None = None) -> None:
        self.cols = cols
        self.rows = rows
        self.level = level
        if seed is not None:
            random.seed(seed)

        self.grid: list[list[int]] = [
            [TILE_WALL] * cols for _ in range(rows)
        ]
        self.rooms: list[Room] = []


    def generate(self) -> list[list[int]]:
        root = BSPNode(1, 1, self.cols - 2, self.rows - 2)
        self._split(root, depth=0)
        self._create_rooms(root)
        self._connect_rooms(root)
        self._place_objects()
        return self.grid


    def _split(self, node: BSPNode, depth: int) -> None:
        if depth > 5:
            return
        if node.w < self.MIN_SPLIT_SIZE * 2 and node.h < self.MIN_SPLIT_SIZE * 2:  
            return

        can_h = node.h >= self.MIN_SPLIT_SIZE * 2
        can_v = node.w >= self.MIN_SPLIT_SIZE * 2

        if can_h and can_v:
            horizontal = random.random() < 0.5
        else:
            horizontal = can_h

        if horizontal:
            split = random.randint(self.MIN_SPLIT_SIZE, node.h - self.MIN_SPLIT_SIZE)
            node.left = BSPNode(node.x, node.y,         node.w, split)
            node.right = BSPNode(node.x, node.y + split, node.w, node.h - split)
        else:
            split = random.randint(self.MIN_SPLIT_SIZE, node.w - self.MIN_SPLIT_SIZE)
            node.left = BSPNode(node.x,         node.y, split,          node.h)
            node.right = BSPNode(node.x + split, node.y, node.w - split, node.h)

        self._split(node.left,  depth + 1)
        self._split(node.right, depth + 1)


    def _create_rooms(self, node: BSPNode) -> None:
        if node.is_leaf():
            rw = random.randint(self.MIN_ROOM_SIZE, min(self.MAX_ROOM_SIZE, node.w - 2))
            rh = random.randint(self.MIN_ROOM_SIZE, min(self.MAX_ROOM_SIZE, node.h - 2))
            rx = node.x + random.randint(1, max(1, node.w - rw - 1))
            ry = node.y + random.randint(1, max(1, node.h - rh - 1))
            room = Room(rx, ry, rw, rh)
            node.room = room
            self.rooms.append(room)
            self._carve_room(room)
        else:
            if node.left:  self._create_rooms(node.left)
            if node.right: self._create_rooms(node.right)

    def _carve_room(self, room: Room) -> None:
        for tx, ty in room.inner_tiles:
            if 0 <= ty < self.rows and 0 <= tx < self.cols:
                self.grid[ty][tx] = TILE_FLOOR


    def _connect_rooms(self, node: BSPNode) -> None:
        if node.is_leaf():
            return
        if node.left:  self._connect_rooms(node.left)
        if node.right: self._connect_rooms(node.right)

        left_room = self._get_leaf_room(node.left)
        right_room = self._get_leaf_room(node.right)
        if left_room and right_room:
            self._carve_corridor(left_room.center, right_room.center)

    def _get_leaf_room(self, node: "BSPNode | None") -> "Room | None":
        if node is None:
            return None
        if node.is_leaf():
            return node.room
        candidates = []
        for child in (node.left, node.right):
            r = self._get_leaf_room(child)
            if r:
                candidates.append(r)
        return random.choice(candidates) if candidates else None

    def _carve_corridor(self, a: tuple[int, int], b: tuple[int, int]) -> None:
        ax, ay = a
        bx, by = b
        if random.random() < 0.5:
            self._carve_h(ay, ax, bx)
            self._carve_v(bx, ay, by)
        else:
            self._carve_v(ax, ay, by)
            self._carve_h(by, ax, bx)

    def _carve_h(self, y: int, x1: int, x2: int) -> None:
        half = self.CORRIDOR_WIDTH // 2
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for dy in range(-half, half + 1):
                ny = y + dy
                if 0 < ny < self.rows - 1 and 0 <= x < self.cols:
                    self.grid[ny][x] = TILE_FLOOR

    def _carve_v(self, x: int, y1: int, y2: int) -> None:
        half = self.CORRIDOR_WIDTH // 2
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for dx in range(-half, half + 1):
                nx = x + dx
                if 0 < nx < self.cols - 1 and 0 <= y < self.rows:
                    self.grid[y][nx] = TILE_FLOOR


    def _place_objects(self) -> None:
        if not self.rooms:
            return

        shuffled = self.rooms[:]
        random.shuffle(shuffled)

        player_room = shuffled[0]
        cx, cy = player_room.center
        self.grid[cy][cx] = TILE_PLAYER

        exit_room = max(
            shuffled[1:] or [shuffled[-1]],
            key=lambda r: abs(r.center[0] - cx) + abs(r.center[1] - cy),
        )
        ex, ey = exit_room.center
        self.grid[ey][ex] = TILE_EXIT

        enemy_count  = 5 + self.level * 3   
        coin_count = max(3, 10 - self.level)
        potion_count = max(1, 3 - self.level // 2)
        place_boss = self.level == 5

        if place_boss:
            candidates = [
                (x, y)
                for room in [exit_room] + [
                    r for r in shuffled if r is not exit_room
                ]
                for x, y in room.inner_tiles
                if self.grid[y][x] == TILE_FLOOR
                and all(
                    0 <= x + dx < self.cols
                    and 0 <= y + dy < self.rows
                    and self.grid[y + dy][x + dx] == TILE_FLOOR
                    for dx in (-1, 0, 1)
                    for dy in (-1, 0, 1)
                )
            ]

            if not candidates:
                raise RuntimeError(
                    "No valid boss spawn in generated dungeon"
                )

            bx, by = min(
                candidates,
                key=lambda cell: (
                    abs(cell[0] - ex) + abs(cell[1] - ey)
                ),
            )

            self.grid[by][bx] = TILE_BOSS

        enemy_rooms = [
            r for r in shuffled if r is not player_room
        ] or shuffled

        for _ in range(enemy_count):
            room = random.choice(enemy_rooms)
            self._place_in_room(
                room,
                random.choice(ENEMY_TILES),
            )

        for _ in range(coin_count):
            room = random.choice(shuffled)
            self._place_in_room(room, TILE_COIN)

        for _ in range(potion_count):
            room = random.choice(shuffled)
            self._place_in_room(room, TILE_POTION)

    def _place_in_room(self, room: Room, tile: int, attempts: int = 10) -> bool:
        for _ in range(attempts):
            tx = random.randint(room.x + 1, room.x + room.w - 2)
            ty = random.randint(room.y + 1, room.y + room.h - 2)
            if self.grid[ty][tx] == TILE_FLOOR:
                self.grid[ty][tx] = tile
                return True
        return False
