"""Игровые объекты: игрок, враги (компьютерные игроки), предметы.

  AnimatedSprite (arcade.Sprite)
    ├── Player
    └── Enemy
          └── BugEnemy — патрулирует участок опоры (PatrolMixin)
  Pickup (arcade.Sprite)
"""
import math
import arcade

from .constants import asset, TILE, PLAYER_HP, INVULNERABLE_TIME

_TEX_CACHE = {}


def tex_pair(name):
    """Загрузка текстуры из файла и её зеркальной копии: (вправо, влево)."""
    if name not in _TEX_CACHE:
        t = arcade.load_texture(asset(name))
        _TEX_CACHE[name] = (t, t.flip_left_right())
    return _TEX_CACHE[name]


class AnimatedSprite(arcade.Sprite):
    """Спрайт с набором анимаций: словарь «состояние -> список кадров»."""

    def __init__(self, animations, fps=8):
        self.animations = {k: [tex_pair(f) for f in files] for k, files in animations.items()}
        first = next(iter(self.animations.values()))[0][0]
        super().__init__(first)
        self.state = next(iter(self.animations))
        self.facing = 0            # 0 — вправо, 1 — влево
        self.frame_time = 0.0
        self.fps = fps

    def set_state(self, state):
        if state != self.state:
            self.state = state
            self.frame_time = 0.0

    def update_animation(self, delta_time=1 / 60, *args, **kwargs):
        self.frame_time += delta_time
        frames = self.animations[self.state]
        idx = int(self.frame_time * self.fps) % len(frames)
        self.texture = frames[idx][self.facing]


class Player(AnimatedSprite):
    def __init__(self):
        super().__init__({
            "idle": ["player_idle.png"],
            "walk": [f"player_walk{i}.png" for i in range(4)],
            "jump": ["player_jump.png"],
        }, fps=10)
        self.hp = PLAYER_HP
        self.invulnerable = 0.0
        self.spawn = (0, 0)

    def hurt(self):
        """Получить урон. Возвращает True, если урон прошёл."""
        if self.invulnerable > 0:
            return False
        self.hp -= 1
        self.invulnerable = INVULNERABLE_TIME
        return True

    def tick(self, dt, on_ground):
        self.invulnerable = max(0.0, self.invulnerable - dt)
        if self.change_x > 0:
            self.facing = 0
        elif self.change_x < 0:
            self.facing = 1
        if not on_ground:
            self.set_state("jump")
        elif abs(self.change_x) > 0.1:
            self.set_state("walk")
        else:
            self.set_state("idle")
        self.update_animation(dt)
        # мигание при неуязвимости
        self.alpha = 120 if self.invulnerable > 0 and int(self.invulnerable * 12) % 2 else 255


class Enemy(AnimatedSprite):
    """Базовый класс компьютерного противника."""
    kind = "enemy"

    def think(self, dt, player, game):
        """Логика ИИ — переопределяется в наследниках."""

    def tick(self, dt, player, game):
        self.think(dt, player, game)
        self.update_animation(dt)


class PatrolMixin:
    """Ходьба между двумя границами (left, right), найденными по карте уровня."""

    def setup_patrol(self, left, right, speed):
        self.left_bound, self.right_bound, self.speed = left, right, speed
        self.change_x = speed

    def patrol(self):
        self.center_x += self.change_x
        if self.center_x < self.left_bound:
            self.center_x, self.change_x = self.left_bound, abs(self.speed)
        elif self.center_x > self.right_bound:
            self.center_x, self.change_x = self.right_bound, -abs(self.speed)
        self.facing = 0 if self.change_x > 0 else 1


class BugEnemy(PatrolMixin, Enemy):
    """Жук-робот: патрулирует участок опоры, на краю разворачивается."""
    kind = "bug"

    def __init__(self, left, right):
        super().__init__({"walk": ["bug_walk0.png", "bug_walk1.png"]}, fps=6)
        self.setup_patrol(left, right, 1.6)

    def think(self, dt, player, game):
        self.patrol()


class Pickup(arcade.Sprite):
    """Предмет: медаль (очки) или аптечка-сердце."""

    def __init__(self, kind, x, y):
        files = {"medal": ["item_medal0.png", "item_medal1.png"], "heart": ["item_heart.png"]}[kind]
        self.frames = [tex_pair(f)[0] for f in files]
        super().__init__(self.frames[0], center_x=x, center_y=y)
        self.kind = kind
        self.base_y = y
        self.t = x * 0.01

    def tick(self, dt):
        self.t += dt
        self.center_y = self.base_y + math.sin(self.t * 3) * 4
        self.texture = self.frames[int(self.t * 4) % len(self.frames)]
