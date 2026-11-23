import pygame
import constants
from ai import AIState, EnemyAI, bfs_next_step
from character import Character
from items import Item, HEALTH_POTION
from weapon import Arrow, Fireball
from dungeon_generator import DungeonGenerator, TILE_BOSS


class DummySound:
    def play(self):
        pass


def make_obstacle(x, y, w=40, h=40):
    return (None, pygame.Rect(x, y, w, h))

def test_bfs_direct():
    ts = constants.TILE_SIZE
    start = (ts // 2, ts // 2)
    goal = (ts + ts // 2, ts // 2)
    step = bfs_next_step(start, goal, [], constants.TILE_SIZE)
    assert step == (constants.ENEMY_SPEED, 0)


def test_bfs_with_obstacle():
    ts = constants.TILE_SIZE

    start = (ts // 2, ts // 2)
    goal = (2 * ts + ts // 2, ts // 2)

    obstacle = make_obstacle(ts, 0, ts, ts)

    step = bfs_next_step(
        start,
        goal,
        [obstacle],
        ts,
        (0, 0, 3, 3),
    )

    assert step in (
        (0, constants.ENEMY_SPEED),
        (0, -constants.ENEMY_SPEED),
    )


def test_bfs_same_position():
    start = (40, 40)
    goal = (40, 40)
    step = bfs_next_step(start, goal, [], constants.TILE_SIZE)
    assert step is None

def test_ai_attack():
    ai = EnemyAI(max_health=100, patrol_points=[])
    move = ai.decide(
        pos=(100, 100),
        health=100,
        player_pos=(110, 100),
        has_los=True,
        dist=10,
        obstacle_tiles=[],
    )
    assert ai.state == AIState.ATTACK
    assert move == (0.0, 0.0)


def test_ai_flee():
    ai = EnemyAI(max_health=100, patrol_points=[])
    move = ai.decide(
        pos=(100, 100),
        health=10,
        player_pos=(80, 100),
        has_los=True,
        dist=20,
        obstacle_tiles=[],
    )
    assert ai.state == AIState.FLEE
    assert move[0] > 0

def test_character_wall():
    surf = pygame.Surface((32, 32))
    anim = [[[surf], [surf]]] * 6
    enemy = Character(100, 100, 100, anim, 1, False, 1)

    start_x = enemy.rect.x
    obstacle = make_obstacle(enemy.rect.right + 5, enemy.rect.y)

    enemy.move(10, 0, [obstacle], None)

    assert enemy.rect.right == obstacle[1].left
    assert enemy.rect.x >= start_x


def test_arrow_damage():
    surf = pygame.Surface((32, 32))
    arrow = Arrow(surf, 100, 100, 0)

    class Enemy:
        def __init__(self):
            self.rect = pygame.Rect(110, 90, 40, 40)
            self.health = 100
            self.alive = True
            self.hit = False

    enemy = Enemy()
    damage, _ = arrow.update([0, 0], [], [enemy])
    assert damage > 0
    assert enemy.health < 100

def test_potion_heal():
    surf = pygame.Surface((32, 32))
    item = Item(100, 100, HEALTH_POTION, [surf])

    class Player:
        def __init__(self):
            self.rect = item.rect.copy()
            self.health = 90
            self.score = 0

    player = Player()
    item.update([0, 0], player)
    assert player.health == 100
      
def test_fireball_wall_collision():
        surf = pygame.Surface((16, 16))

        fireball = Fireball(
            surf,
            100, 100,
            200, 100
        )

        group = pygame.sprite.Group(fireball)

        class Player:
            def __init__(self):
                self.rect = pygame.Rect(200, 100, 32, 32)
                self.health = 100
                self.hit = False

        player = Player()

        obstacle = make_obstacle(
            fireball.rect.x + constants.FIREBALL_SPEED,
            fireball.rect.y,
            40,
            40
        )

        fireball.update(
            [0, 0],
            player,
            [obstacle]
        )

        assert not fireball.alive()
        assert player.health == 100
def test_ai_chase_after_losing_sight():
    ai = EnemyAI(max_health=100, patrol_points=[])

    ai.decide(
        pos=(100, 100),
        health=100,
        player_pos=(200, 100),
        has_los=True,
        dist=100,
        obstacle_tiles=[],
    )

    assert ai.state == AIState.CHASE

    ai.decide(
        pos=(100, 100),
        health=100,
        player_pos=(200, 100),
        has_los=False,
        dist=100,
        obstacle_tiles=[],
    )

    assert ai.state == AIState.CHASE
    assert ai._memory_left > 0

def test_camera_scroll_patrol_points():
    surf = pygame.Surface((32, 32))
    anim = [[[surf], [surf]]] * 6

    enemy = Character(200, 200, 100, anim, 1, False, 1)
    player = Character(400, 400, 100, anim, 0, False, 1)

    original_points = enemy.ai_controller.patrol_points.copy()
    scroll = [20, -10]

    enemy.ai(player, [], scroll, surf)

    expected_points = [
        (x + scroll[0], y + scroll[1])
        for x, y in original_points
    ]

    assert enemy.ai_controller.patrol_points == expected_points

def test_boss_spawn_level_five():
    for seed in range(100):
        dungeon = DungeonGenerator(
            cols=60,
            rows=40,
            level=5,
            seed=seed
        )

        grid = dungeon.generate()

        boss_count = sum(
            row.count(TILE_BOSS)
            for row in grid
        )

        assert boss_count == 1, (
            f"Boss hiba az alábbi seed esetén: {seed}, "
            f"bossok száma: {boss_count}"
        )

def test_bfs_unreachable_goal():
    ts = constants.TILE_SIZE
    start = (ts // 2, ts // 2)
    goal = (2 * ts + ts // 2, 2 * ts + ts // 2)

    obstacles = [
        make_obstacle(ts, 2 * ts, ts, ts),
        make_obstacle(3 * ts, 2 * ts, ts, ts),
        make_obstacle(2 * ts, ts, ts, ts),
        make_obstacle(2 * ts, 3 * ts, ts, ts),
    ]

    step = bfs_next_step(
        start, goal, obstacles, ts, (0, 0, 4, 4)
    )
    assert step is None


def test_bfs_outside_bounds():
    ts = constants.TILE_SIZE
    start = (ts // 2, ts // 2)
    goal = (10 * ts + ts // 2, 10 * ts + ts // 2)

    step = bfs_next_step(
        start, goal, [], ts, (0, 0, 4, 4)
    )
    assert step is None