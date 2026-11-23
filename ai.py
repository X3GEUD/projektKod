import math
import random
from collections import deque
from enum import Enum, auto

import constants


class AIState(Enum):
    PATROL = auto()
    CHASE  = auto()
    FLEE   = auto()
    ATTACK = auto()



def bfs_next_step(
    start: tuple[int, int],
    goal: tuple[int, int],
    obstacle_tiles: list,
    tile_size: int,
    bounds: tuple[int, int, int, int] | None = None,
) -> tuple[int, int] | None:
    if tile_size <= 0:
        raise ValueError("tile_size must be positive")

    obstacles = {
        (rect.centerx // tile_size, rect.centery // tile_size)
        for _, rect, *_ in obstacle_tiles
    }

    source = (start[0] // tile_size, start[1] // tile_size)
    target = (goal[0] // tile_size, goal[1] // tile_size)

    if source == target:
        return None

    if bounds is None:
        if obstacles:
            xs = [x for x, _ in obstacles]
            ys = [y for _, y in obstacles]
            bounds = (
                min(xs + [source[0], target[0]]) - 1,
                min(ys + [source[1], target[1]]) - 1,
                max(xs + [source[0], target[0]]) + 1,
                max(ys + [source[1], target[1]]) + 1,
            )
        else:
            bounds = (
                min(source[0], target[0]) - 2,
                min(source[1], target[1]) - 2,
                max(source[0], target[0]) + 2,
                max(source[1], target[1]) + 2,
            )

    min_x, min_y, max_x, max_y = bounds

    def valid(cell):
        x, y = cell
        return (
            min_x <= x <= max_x
            and min_y <= y <= max_y
            and cell not in obstacles
        )

    if not valid(source) or not valid(target):
        return None

    queue = deque([source])
    parents = {source: None}

    while queue:
        current = queue.popleft()

        if current == target:
            first = current
            while parents[first] != source:
                first = parents[first]

            return (
                (first[0] - source[0]) * constants.ENEMY_SPEED,
                (first[1] - source[1]) * constants.ENEMY_SPEED,
            )

        x, y = current

        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nxt = (x + dx, y + dy)

            if nxt not in parents and valid(nxt):
                parents[nxt] = current
                queue.append(nxt)

    return None

class EnemyAI:
  

    FLEE_HP_THRESHOLD = 0.25   
    DETECTION_RANGE = 250    
    PATROL_WAIT_MIN = 60     
    PATROL_WAIT_MAX = 180
    BFS_UPDATE_INTERVAL = 12
    SEARCH_MEMORY_FRAMES = 300 

    def __init__(self, max_health: int, patrol_points: list[tuple[int,int]] | None = None) -> None:
        self.max_health = max_health
        self.state = AIState.PATROL
        self.patrol_points = patrol_points or []
        self.patrol_index = 0
        self.patrol_wait = 0

        
        self._bfs_timer = 0
        self._bfs_step: tuple[int, int] | None = None
        self._last_seen: tuple[int, int] | None = None
        self._memory_left = 0

    def decide(
        self,
        pos: tuple[int, int],   
        health: int,
        player_pos: tuple[int, int],
        has_los:  bool,              
        dist: float,
        obstacle_tiles: list,
    ) -> tuple[float, float]:
       
        hp_ratio = health / max(self.max_health, 1)

        if hp_ratio <= self.FLEE_HP_THRESHOLD:
            self.state = AIState.FLEE

        elif has_los and dist < self.DETECTION_RANGE:
            self._last_seen = player_pos
            self._memory_left = self.SEARCH_MEMORY_FRAMES
            self.state = (
                AIState.ATTACK
                if dist < constants.ATTACK_RANGE
                else AIState.CHASE
            )

        elif self._memory_left > 0 and self._last_seen is not None:
            self._memory_left -= 1
            self.state = AIState.CHASE

        else:
            self.state = AIState.PATROL
            self._last_seen = None
            self._bfs_step = None
            self._bfs_timer = 0

        if self.state == AIState.PATROL:
            return self._patrol(pos)

        elif self.state == AIState.CHASE:
            return self._chase(
                pos,
                player_pos if has_los else self._last_seen,
                has_los,
                obstacle_tiles,
            )

        elif self.state == AIState.FLEE:
            return self._flee(pos, player_pos)

        else:
            return (0.0, 0.0)


    def _patrol(self, pos: tuple[int, int]) -> tuple[float, float]:
       
        if not self.patrol_points:
            return (0.0, 0.0)

        if self.patrol_wait > 0:
            self.patrol_wait -= 1
            return (0.0, 0.0)

        target = self.patrol_points[self.patrol_index % len(self.patrol_points)]
        dx = target[0] - pos[0]
        dy = target[1] - pos[1]
        dist = math.hypot(dx, dy)

        if dist < constants.TILE_SIZE:
           
            self.patrol_index = (self.patrol_index + 1) % len(self.patrol_points)
            self.patrol_wait  = random.randint(self.PATROL_WAIT_MIN, self.PATROL_WAIT_MAX)
            return (0.0, 0.0)

        speed = constants.ENEMY_SPEED
        return (dx / dist * speed, dy / dist * speed)

    def _chase(
        self,
        pos: tuple[int, int],
        player_pos: tuple[int, int] | None,
        has_los: bool,
        obstacle_tiles: list,
         ) -> tuple[float, float]:

            if player_pos is None:
                return (0.0, 0.0)

            if has_los:
                self._bfs_step = None
                self._bfs_timer = 0

                dx = player_pos[0] - pos[0]
                dy = player_pos[1] - pos[1]
                dist = math.hypot(dx, dy)

                if dist == 0:
                    return (0.0, 0.0)

                speed = constants.ENEMY_SPEED
                return (
                    dx / dist * speed,
                    dy / dist * speed,
                )

            self._bfs_timer += 1

            if (
                self._bfs_step is None
                or self._bfs_timer >= self.BFS_UPDATE_INTERVAL
            ):
                self._bfs_timer = 0
                self._bfs_step = bfs_next_step(
                    pos,
                    player_pos,
                    obstacle_tiles,
                    constants.TILE_SIZE,
                )

            if self._bfs_step is not None:
                return self._bfs_step

            return (0.0, 0.0)

    def _flee(self, pos: tuple[int, int], player_pos: tuple[int, int]) -> tuple[float, float]:
        
        dx = pos[0] - player_pos[0]
        dy = pos[1] - player_pos[1]
        dist = math.hypot(dx, dy)
        if dist == 0:
            return (float(constants.ENEMY_SPEED), 0.0)
        s = constants.ENEMY_SPEED
        return (dx / dist * s, dy / dist * s)


def make_patrol_points(center_x: int, center_y: int, radius: int = 3) -> list[tuple[int, int]]:
   
    ts = constants.TILE_SIZE
    points = []
    for _ in range(4):
        ox = random.randint(-radius, radius) * ts
        oy = random.randint(-radius, radius) * ts
        points.append((center_x + ox, center_y + oy))
    return points
