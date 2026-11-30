"""Focused tests for asterioids-pygame-project/source_code_final/space_rocks/game.py."""

import doctest
import importlib.util
import io
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock

SPACE_ROCKS_DIR = pathlib.Path(__file__).resolve().parents[1] / "space_rocks"
GAME_PATH = SPACE_ROCKS_DIR / "game.py"

PRECONDITIONS = (
    "game.py#L6: class SpaceRocks",
    "game.py#L7: MIN_ASTEROID_DISTANCE = 250",
    "game.py#L16: self.asteroids = []",
    "game.py#L17: self.bullets = []",
    "game.py#L18: self.spaceship = Spaceship((400, 300), self.bullets.append)",
    "game.py#L58-L82: _process_game_logic updates movement, collisions, and win/loss message",
)


class FakePoint:
    """Minimal 2D point supporting distance_to for asteroid spawn checks."""

    def __init__(self, x, y):
        self.x = x
        self.y = y

    def distance_to(self, other):
        dx = self.x - other.x
        dy = self.y - other.y
        return (dx * dx + dy * dy) ** 0.5


class FakeRect:
    """Minimal screen rectangle supporting collidepoint for bullet bounds."""

    def __init__(self, width=800, height=600):
        self.width = width
        self.height = height

    def collidepoint(self, position):
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height


class FakeEntity:
    """Deterministic stub for Spaceship, Asteroid, and Bullet."""

    def __init__(
        self,
        position,
        collides=False,
        split_children=(),
        move_delta=(0, 0),
    ):
        self.position = position
        self._collides = collides
        self._split_children = list(split_children)
        self._move_delta = move_delta
        self.moved_count = 0
        self.split_count = 0
        self.asteroids_list = None

    def move(self, surface):
        self.moved_count += 1
        x, y = self.position
        dx, dy = self._move_delta
        self.position = (x + dx, y + dy)

    def collides_with(self, other):
        return self._collides or self.position == other.position

    def split(self):
        self.split_count += 1
        if self.asteroids_list is not None:
            self.asteroids_list.extend(self._split_children)


def load_game_module(spawn_positions=None):
    """Import space_rocks/game.py with mocked pygame, models, and utils."""
    positions = list(
        spawn_positions
        or [
            FakePoint(400, 300),  # distance 0 <= 250, rejected
            FakePoint(0, 0),
            FakePoint(799, 0),
            FakePoint(0, 599),
            FakePoint(799, 599),
            FakePoint(50, 300),
            FakePoint(750, 300),
        ]
    )

    fake_pygame = types.ModuleType("pygame")
    fake_pygame.QUIT = 1
    fake_pygame.KEYDOWN = 2
    fake_pygame.K_ESCAPE = 27
    fake_pygame.K_SPACE = 32
    fake_pygame.K_RIGHT = 275
    fake_pygame.K_LEFT = 276
    fake_pygame.K_UP = 273
    fake_pygame.init = MagicMock()
    fake_screen = MagicMock()
    fake_screen.get_rect.return_value = FakeRect(800, 600)
    fake_pygame.display = types.SimpleNamespace(
        set_mode=MagicMock(return_value=fake_screen),
        set_caption=MagicMock(),
        flip=MagicMock(),
    )
    fake_pygame.time = types.SimpleNamespace(Clock=MagicMock())
    fake_pygame.font = types.SimpleNamespace(Font=MagicMock())
    fake_pygame.event = types.SimpleNamespace(get=MagicMock(return_value=[]))
    fake_pygame.key = types.SimpleNamespace(
        get_pressed=MagicMock(return_value={})
    )

    class StubSpaceship:
        def __init__(self, position, shoot_callback):
            self.position = FakePoint(*position)
            self.shoot_callback = shoot_callback

    class StubAsteroid:
        def __init__(self, position, split_callback):
            self.position = position
            self.split_callback = split_callback

    fake_models = types.ModuleType("models")
    fake_models.Asteroid = StubAsteroid
    fake_models.Spaceship = StubSpaceship

    pos_iter = iter(positions)
    fake_utils = types.ModuleType("utils")
    fake_utils.get_random_position = lambda screen: next(pos_iter)
    fake_utils.load_sprite = MagicMock(return_value="sprite-surface")
    fake_utils.print_text = MagicMock()

    saved = {
        name: sys.modules.get(name) for name in ("pygame", "models", "utils")
    }
    sys.modules["pygame"] = fake_pygame
    sys.modules["models"] = fake_models
    sys.modules["utils"] = fake_utils
    module_name = "space_rocks_game_under_test"
    sys.modules.pop(module_name, None)
    try:
        spec = importlib.util.spec_from_file_location(module_name, GAME_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for name, orig in saved.items():
            if orig is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = orig


class TestSpaceRocks(unittest.TestCase):
    """Contract and state-transition tests for SpaceRocks in game.py."""

    def test_init_spawns_six_asteroids_outside_min_distance(self):
        # Precondition: game.py#L7 (MIN_ASTEROID_DISTANCE = 250), #L16-L29
        game_mod = load_game_module()
        game = game_mod.SpaceRocks()

        self.assertEqual(game.message, "")
        self.assertEqual(game.bullets, [])
        self.assertEqual(len(game.asteroids), 6)
        self.assertEqual(
            (game.spaceship.position.x, game.spaceship.position.y), (400, 300)
        )
        for asteroid in game.asteroids:
            self.assertGreater(
                asteroid.position.distance_to(game.spaceship.position),
                250,
            )

    def test_smallest_valid_input_empty_lists_wins_immediately(self):
        # Precondition: game.py#L16 (self.asteroids = []), #L17 (self.bullets = []), #L81-L82
        game_mod = load_game_module()
        game = object.__new__(game_mod.SpaceRocks)
        game.screen = types.SimpleNamespace(
            get_rect=lambda: FakeRect(800, 600)
        )
        ship = FakeEntity((400, 300))
        game.asteroids = []
        game.bullets = []
        game.spaceship = ship
        game.message = ""

        game._process_game_logic()

        self.assertEqual(ship.moved_count, 1)
        self.assertEqual(game.asteroids, [])
        self.assertEqual(game.bullets, [])
        self.assertIs(game.spaceship, ship)
        self.assertEqual(game.message, "You won!")

    def test_ordinary_input_bullet_destroys_last_asteroid_to_win(self):
        # Precondition: game.py#L69-L75 (bullet-asteroid collision) and #L81-L82 (win check)
        game_mod = load_game_module()
        game = object.__new__(game_mod.SpaceRocks)
        game.screen = types.SimpleNamespace(
            get_rect=lambda: FakeRect(800, 600)
        )
        ship = FakeEntity((400, 300))
        asteroid = FakeEntity((100, 100))
        bullet = FakeEntity((95, 100), move_delta=(5, 0))
        game.asteroids = [asteroid]
        game.bullets = [bullet]
        game.spaceship = ship
        game.message = ""

        game._process_game_logic()

        self.assertEqual(asteroid.split_count, 1)
        self.assertEqual(game.asteroids, [])
        self.assertEqual(game.bullets, [])
        self.assertIs(game.spaceship, ship)
        self.assertEqual(game.message, "You won!")

    def test_asteroid_collision_destroys_spaceship_and_loses(self):
        # Precondition: game.py#L62-L67 (asteroid.collides_with(self.spaceship))
        game_mod = load_game_module()
        game = object.__new__(game_mod.SpaceRocks)
        game.screen = types.SimpleNamespace(
            get_rect=lambda: FakeRect(800, 600)
        )
        ship = FakeEntity((400, 300))
        asteroid = FakeEntity((400, 300))
        game.asteroids = [asteroid]
        game.bullets = []
        game.spaceship = ship
        game.message = ""

        game._process_game_logic()

        self.assertIsNone(game.spaceship)
        self.assertEqual(game.message, "You lost!")

    def test_docstring_worked_example_executes_and_matches_output(self):
        # Execute the worked example in SpaceRocks.__doc__ and assert its output
        game_mod = load_game_module()
        parser = doctest.DocTestParser()
        test = parser.get_doctest(
            game_mod.SpaceRocks.__doc__,
            {"SpaceRocks": game_mod.SpaceRocks},
            "SpaceRocks",
            str(GAME_PATH),
            0,
        )
        self.assertGreater(len(test.examples), 0)
        buffer = io.StringIO()
        runner = doctest.DocTestRunner(verbose=False)
        result = runner.run(test, out=buffer.write)
        self.assertEqual(result.failed, 0, buffer.getvalue())
        self.assertGreater(result.attempted, 0)
        wants = [ex.want.strip() for ex in test.examples if ex.want.strip()]
        self.assertEqual(wants, ["(1, 1, '')", "(0, 0, 'You won!')"])


if __name__ == "__main__":
    unittest.main()
