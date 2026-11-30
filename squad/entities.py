"""Игровые объекты: игрок с анимацией и предметы.

  AnimatedSprite (arcade.Sprite)
    └── Player
  Pickup (arcade.Sprite)
"""
import math
import arcade

from .constants import asset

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
        self.spawn = (0, 0)

    def tick(self, dt, on_ground):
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


class Pickup(arcade.Sprite):
    """Медаль — даёт очки, слегка покачивается и мерцает."""

    def __init__(self, x, y):
        self.frames = [tex_pair(f)[0] for f in ("item_medal0.png", "item_medal1.png")]
        super().__init__(self.frames[0], center_x=x, center_y=y)
        self.base_y = y
        self.t = x * 0.01

    def tick(self, dt):
        self.t += dt
        self.center_y = self.base_y + math.sin(self.t * 3) * 4
        self.texture = self.frames[int(self.t * 4) % len(self.frames)]
