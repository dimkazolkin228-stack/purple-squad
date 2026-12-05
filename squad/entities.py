"""Игровые объекты: игрок, враги (компьютерные игроки), пули, предметы.

Иерархия классов:
  AnimatedSprite (arcade.Sprite)
    ├── Player
    └── Enemy
          ├── BugEnemy      — патрулирует участок земли
          ├── DroneEnemy    — летает и преследует игрока
          └── SoldierEnemy  — патрулирует и стреляет, когда видит игрока
  Bullet (arcade.Sprite), Pickup (arcade.Sprite)
"""
import math
import arcade

from .constants import (asset, TILE, PLAYER_SPEED, PLAYER_HP, PLAYER_AMMO, INVULNERABLE_TIME,
                        SHOOT_COOLDOWN, BULLET_SPEED)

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
            "shoot": ["player_shoot.png"],
        }, fps=10)
        self.hp = PLAYER_HP
        self.ammo = PLAYER_AMMO
        self.invulnerable = 0.0
        self.shoot_cooldown = 0.0
        self.shoot_flash = 0.0
        self.spawn = (0, 0)
        self.air_jumps = 1             # сколько дополнительных прыжков осталось в воздухе

    def hurt(self):
        """Получить урон. Возвращает True, если урон прошёл."""
        if self.invulnerable > 0:
            return False
        self.hp -= 1
        self.invulnerable = INVULNERABLE_TIME
        return True

    def double_jump(self, perfect_speed, weak_speed, window):
        """Второй прыжок в воздухе. Сила зависит от тайминга: в верхней точке
        траектории (вертикальная скорость близка к нулю) прыжок полный.
        Возвращает None, если прыжков не осталось, иначе True/False — «идеально» или нет."""
        if self.air_jumps <= 0:
            return None
        self.air_jumps -= 1
        perfect = abs(self.change_y) < window
        self.change_y = perfect_speed if perfect else weak_speed
        return perfect

    def try_shoot(self):
        if self.shoot_cooldown > 0 or self.ammo <= 0:
            return None
        self.ammo -= 1
        self.shoot_cooldown = SHOOT_COOLDOWN
        self.shoot_flash = 0.12
        direction = -1 if self.facing else 1
        return Bullet("bullet_player.png", self.center_x + direction * 34, self.center_y + 4, direction, friendly=True)

    def tick(self, dt, on_ground):
        self.invulnerable = max(0.0, self.invulnerable - dt)
        self.shoot_cooldown = max(0.0, self.shoot_cooldown - dt)
        self.shoot_flash = max(0.0, self.shoot_flash - dt)
        if on_ground:
            self.air_jumps = 1
        if self.change_x > 0:
            self.facing = 0
        elif self.change_x < 0:
            self.facing = 1
        if self.shoot_flash > 0:
            self.set_state("shoot")
        elif not on_ground:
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
    max_hp = 1

    def __init__(self, animations, fps=6):
        super().__init__(animations, fps)
        self.hp = self.max_hp
        self.hit_flash = 0.0

    def damage(self, amount=1):
        self.hp -= amount
        self.hit_flash = 0.12
        return self.hp <= 0

    def think(self, dt, player, game):
        """Логика ИИ — переопределяется в наследниках."""

    def tick(self, dt, player, game):
        self.think(dt, player, game)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.color = (255, 140, 140) if self.hit_flash > 0 else (255, 255, 255)
        self.update_animation(dt)


class PatrolMixin:
    """Ходьба между двумя границами (left, right), найденными по карте."""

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
    kind = "bug"
    max_hp = 1

    def __init__(self, left, right):
        super().__init__({"walk": ["bug_walk0.png", "bug_walk1.png"]}, fps=6)
        self.setup_patrol(left, right, 1.6)

    def think(self, dt, player, game):
        self.patrol()


class DroneEnemy(Enemy):
    kind = "drone"
    max_hp = 2
    SIGHT = 6 * TILE
    SPEED = 2.3

    def __init__(self, x, y):
        super().__init__({"fly": ["drone0.png", "drone1.png"]}, fps=14)
        self.home = (x, y)
        self.t = 0.0

    def think(self, dt, player, game):
        self.t += dt
        dx, dy = player.center_x - self.center_x, player.center_y - self.center_y
        dist = math.hypot(dx, dy)
        if dist < self.SIGHT:                       # преследование
            tx, ty = dx / dist, dy / dist
        else:                                        # возврат на пост
            hx, hy = self.home[0] - self.center_x, self.home[1] - self.center_y
            d = math.hypot(hx, hy) or 1
            tx, ty = (hx / d, hy / d) if d > 4 else (0, 0)
        self.center_x += tx * self.SPEED
        self.center_y += ty * self.SPEED + math.sin(self.t * 4) * 0.6
        self.facing = 0 if dx > 0 else 1


class SoldierEnemy(PatrolMixin, Enemy):
    kind = "soldier"
    max_hp = 3
    SIGHT = 7 * TILE
    COOLDOWN = 1.4

    def __init__(self, left, right):
        super().__init__({
            "walk": [f"enemy_soldier_walk{i}.png" for i in range(4)],
            "idle": ["enemy_soldier_idle.png"],
            "shoot": ["enemy_soldier_shoot.png"],
        }, fps=8)
        self.setup_patrol(left, right, 1.2)
        self.cooldown = 1.0
        self.flash = 0.0

    def think(self, dt, player, game):
        self.cooldown = max(0.0, self.cooldown - dt)
        self.flash = max(0.0, self.flash - dt)
        dx = player.center_x - self.center_x
        sees = abs(dx) < self.SIGHT and abs(player.center_y - self.center_y) < TILE * 0.9
        if sees:                                    # стоит и стреляет в сторону игрока
            self.facing = 0 if dx > 0 else 1
            if self.cooldown == 0:
                direction = 1 if dx > 0 else -1
                game.enemy_bullets.append(Bullet("bullet_enemy.png", self.center_x + direction * 34,
                                                 self.center_y + 4, direction, friendly=False, speed=8))
                self.cooldown, self.flash = self.COOLDOWN, 0.15
            self.set_state("shoot" if self.flash > 0 else "idle")
        else:
            self.patrol()
            self.set_state("walk")


class Bullet(arcade.Sprite):
    def __init__(self, image, x, y, direction, friendly, speed=BULLET_SPEED):
        right, left = tex_pair(image)
        super().__init__(right if direction > 0 else left, center_x=x, center_y=y)
        self.change_x = speed * direction
        self.friendly = friendly
        self.life = 1.6

    def tick(self, dt):
        self.center_x += self.change_x
        self.life -= dt
        return self.life > 0


class Pickup(arcade.Sprite):
    """Предмет: медаль, патроны или аптечка."""

    def __init__(self, kind, x, y):
        files = {"medal": ["item_medal0.png", "item_medal1.png"], "ammo": ["item_ammo.png"], "heart": ["item_heart.png"]}[kind]
        self.frames = [tex_pair(f)[0] for f in files]
        super().__init__(self.frames[0], center_x=x, center_y=y)
        self.kind = kind
        self.base_y = y
        self.t = x * 0.01

    def tick(self, dt):
        self.t += dt
        self.center_y = self.base_y + math.sin(self.t * 3) * 4
        self.texture = self.frames[int(self.t * 4) % len(self.frames)]
