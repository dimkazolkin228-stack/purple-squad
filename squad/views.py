"""Экраны (View) игры: меню, игра, пауза, ввод имени, рекорды, справка."""
import time
from collections import deque

import arcade

from .constants import (TITLE, SCREEN_W, SCREEN_H, TILE, GRAVITY, PLAYER_SPEED, PLAYER_JUMP, STOMP_BOUNCE,
                        DOUBLE_JUMP_PERFECT, DOUBLE_JUMP_WEAK, PERFECT_WINDOW,
                        PLAYER_HP, SCORE_MEDAL, SCORE_ENEMY, SCORE_HP_BONUS, SCORE_TIME_BONUS_MAX,
                        FONT, COLOR_TEXT, COLOR_ACCENT, COLOR_PANEL, asset)
from .entities import Player, BugEnemy, DroneEnemy, SoldierEnemy, Pickup, tex_pair
from .levels import LEVELS
from .records import RecordTable

SOLID = set("#=C")


_TEXT_CACHE = {}   # словарь готовых текстовых объектов: (строка, размер, цвет, ...) -> arcade.Text


def text(s, x, y, size=20, color=COLOR_TEXT, anchor="left", bold=False):
    key = (s, size, tuple(color), anchor, bold)
    t = _TEXT_CACHE.get(key)
    if t is None:
        if len(_TEXT_CACHE) > 600:
            _TEXT_CACHE.clear()
        t = _TEXT_CACHE[key] = arcade.Text(s, x, y, color, size, anchor_x=anchor, font_name=FONT, bold=bold)
    t.x, t.y = x, y
    t.draw()


def panel(l, r, b, t, color=COLOR_PANEL):
    arcade.draw_lrbt_rectangle_filled(l, r, b, t, color)


class Background:
    """Многослойный параллакс-фон в экранных координатах.

    Локация = небо + дальний слой + ближний слой (assets/bg). Уровень задаёт две локации,
    между которыми фон плавно перетекает по мере продвижения игрока (progress 0..1).
    """
    LAYERS = (("far", 0.12), ("near", 0.35))   # слой и скорость прокрутки относительно камеры

    def __init__(self, start="city", end=None):
        self.locs = [self._load(start), self._load(end or start)]
        self.w, self.h = 480 * 3, 270 * 3

    @staticmethod
    def _load(name):
        return {k: arcade.load_texture(asset(f"bg/{k}_{name}.png")) for k in ("sky", "far", "near")}

    def draw(self, cam_x=0.0, progress=0.0):
        t = max(0.0, min(1.0, progress))
        t = t * t * (3 - 2 * t)                               # плавный переход (smoothstep)
        a, b = self.locs
        full = arcade.LBWH(0, 0, SCREEN_W, SCREEN_H)
        arcade.draw_texture_rect(a["sky"], full, pixelated=True)
        if t > 0:
            arcade.draw_texture_rect(b["sky"], full, alpha=int(255 * t), pixelated=True)
        for key, factor in self.LAYERS:
            ox = -(cam_x * factor) % self.w
            for loc, alpha in ((a, 1 - t), (b, t)):
                if alpha <= 0.01:
                    continue
                for i in (-1, 0, 1):
                    arcade.draw_texture_rect(loc[key], arcade.LBWH(ox + i * self.w, 40, self.w, self.h),
                                             alpha=int(255 * alpha), pixelated=True)


# ---------------------------------------------------------------- MENU
class MenuView(arcade.View):
    ITEMS = ["Играть", "Рекорды", "Управление", "Выход"]

    def __init__(self):
        super().__init__()
        self.bg = Background()
        self.selected = 0
        self.t = 0.0
        self.hero = tex_pair("player_idle.png")[0]
        self.walk = [tex_pair(f"player_walk{i}.png")[0] for i in range(4)]

    def item_rect(self, i):
        y = 330 - i * 70
        return SCREEN_W / 2 - 160, SCREEN_W / 2 + 160, y - 28, y + 28

    def on_update(self, dt):
        self.t += dt

    def on_draw(self):
        self.clear()
        self.bg.draw(self.t * 60)                         # меню: город с медленной прокруткой
        text(TITLE.upper(), SCREEN_W / 2, 560, 56, COLOR_ACCENT, "center", True)
        text("пиксельный платформер · учебная практика · Python Arcade", SCREEN_W / 2, 515, 16, COLOR_TEXT, "center")
        frame = self.walk[int(self.t * 10) % 4]
        arcade.draw_texture_rect(frame, arcade.XYWH(SCREEN_W / 2 - 330, 230, 128, 144), pixelated=True)
        for i, item in enumerate(self.ITEMS):
            l, r, b, t = self.item_rect(i)
            active = i == self.selected
            panel(l, r, b, t, (122, 79, 192, 230) if active else COLOR_PANEL)   # смена состояния при наведении
            text(("▶ " if active else "") + item, SCREEN_W / 2, b + 16, 26 if active else 22,
                 COLOR_ACCENT if active else COLOR_TEXT, "center", active)
        text("↑ ↓ / мышь — выбор, Enter — подтвердить", SCREEN_W / 2, 40, 14, COLOR_TEXT, "center")

    def activate(self):
        item = self.ITEMS[self.selected]
        if item == "Играть":
            self.window.show_view(GameView())
        elif item == "Рекорды":
            self.window.show_view(RecordsView(back=self))
        elif item == "Управление":
            self.window.show_view(HelpView(back=self))
        else:
            arcade.exit()

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.UP, arcade.key.W):
            self.selected = (self.selected - 1) % len(self.ITEMS)
        elif key in (arcade.key.DOWN, arcade.key.S):
            self.selected = (self.selected + 1) % len(self.ITEMS)
        elif key in (arcade.key.ENTER, arcade.key.SPACE):
            self.activate()

    def on_mouse_motion(self, x, y, dx, dy):
        for i in range(len(self.ITEMS)):
            l, r, b, t = self.item_rect(i)
            if l <= x <= r and b <= y <= t:
                self.selected = i

    def on_mouse_press(self, x, y, button, modifiers):
        l, r, b, t = self.item_rect(self.selected)
        if l <= x <= r and b <= y <= t:
            self.activate()


# ---------------------------------------------------------------- GAME
class GameView(arcade.View):
    def __init__(self, level=1, score=0, hp=PLAYER_HP):
        super().__init__()
        self.level_no = level
        self.score = score
        self.bg = Background(*LEVELS[level].get("bg", ("city", "city")))
        self.camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()
        self.popups = deque()            # очередь всплывающих надписей (+100 и т. п.)
        self.keys = set()                # множество нажатых клавиш
        self.medals_taken = 0
        self.kills = 0
        self.level_start = time.time()
        self.load_level(level)
        self.player.hp = hp

    # ---- загрузка уровня из карты
    def load_level(self, n):
        data = LEVELS[n]
        cols = max(len(row) for row in data["map"])
        grid = [row.ljust(cols, ".") for row in data["map"]]   # выравниваем строки карты
        self.level_name = data["name"]
        rows = len(grid)
        self.world_w, self.world_h = cols * TILE, rows * TILE
        self.walls = arcade.SpriteList(use_spatial_hash=True)
        self.hazards = arcade.SpriteList(use_spatial_hash=True)
        self.pickups = arcade.SpriteList()
        self.enemies = arcade.SpriteList()
        self.player_bullets = arcade.SpriteList()
        self.enemy_bullets = arcade.SpriteList()
        self.flag = arcade.SpriteList()
        self.player = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)
        self.medals_total = 0

        def cell(c, r):
            return grid[r][c] if 0 <= r < rows and 0 <= c < cols else "#"

        def bottom(r):
            return (rows - 1 - r) * TILE

        def patrol_bounds(c, r):
            left = c
            while cell(left - 1, r) not in SOLID and cell(left - 1, r + 1) in SOLID:
                left -= 1
            right = c
            while cell(right + 1, r) not in SOLID and cell(right + 1, r + 1) in SOLID:
                right += 1
            return left * TILE + TILE / 2, right * TILE + TILE / 2

        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                x, y = c * TILE + TILE / 2, bottom(r) + TILE / 2
                if ch == "#":
                    name = "tile_ground.png" if cell(c, r - 1) not in SOLID else "tile_dirt.png"
                    self.walls.append(arcade.Sprite(asset(name), center_x=x, center_y=y))
                elif ch == "=":
                    s = arcade.Sprite(asset("tile_platform.png"), center_x=x)
                    s.top = bottom(r) + TILE
                    self.walls.append(s)
                elif ch == "C":
                    self.walls.append(arcade.Sprite(asset("tile_crate.png"), center_x=x, center_y=y))
                elif ch == "^":
                    s = arcade.Sprite(asset("tile_spikes.png"), center_x=x)
                    s.bottom = bottom(r)
                    self.hazards.append(s)
                elif ch in "*ah":
                    p = Pickup({"*": "medal", "a": "ammo", "h": "heart"}[ch], x, y)
                    self.pickups.append(p)
                    self.medals_total += ch == "*"
                elif ch == "P":
                    self.player.center_x = x
                    self.player.bottom = bottom(r)
                    self.player.spawn = (self.player.center_x, self.player.center_y)
                elif ch == "F":
                    f = arcade.Sprite(asset("flag_locked.png"), center_x=x)
                    f.bottom = bottom(r)
                    self.flag.append(f)
                elif ch in "bs":
                    rg = r
                    while rg < rows - 1 and cell(c, rg + 1) not in SOLID:   # защита: опускаем на ближайшую опору
                        rg += 1
                    left, right = patrol_bounds(c, rg)
                    e = BugEnemy(left, right) if ch == "b" else SoldierEnemy(left, right)
                    e.center_x = x
                    e.bottom = bottom(rg)
                    self.enemies.append(e)
                elif ch == "d":
                    e = DroneEnemy(x, y)
                    e.center_x, e.center_y = x, y
                    self.enemies.append(e)
        self.engine = arcade.PhysicsEnginePlatformer(self.player, walls=self.walls, gravity_constant=GRAVITY)
        self.enemies_total = len(self.enemies)
        self.flag_open = self.enemies_total == 0
        self.flag_hint_cd = 0.0
        self.banner = None               # [текст, цвет, оставшееся время] — сообщение по центру экрана

    # ---- служебное
    def popup(self, s, x, y, color=COLOR_ACCENT):
        self.popups.append([s, x, y, 1.0, color])

    def hurt_player(self, knock=0):
        if self.player.hurt():
            self.popup("-1 ♥", self.player.center_x, self.player.top + 10, (255, 120, 120))
            if knock:
                self.player.change_y = 9
                self.player.center_x += knock * 24
            if self.player.hp <= 0:
                self.window.show_view(EndView(self.score, self.level_no, won=False))

    def follow_camera(self):
        x = min(max(self.player.center_x, SCREEN_W / 2), self.world_w - SCREEN_W / 2)
        y = min(max(self.player.center_y + 60, SCREEN_H / 2), max(SCREEN_H / 2, self.world_h - SCREEN_H / 2))
        cx, cy = self.camera.position
        self.camera.position = (cx + (x - cx) * 0.15, cy + (y - cy) * 0.15)

    # ---- игровой цикл
    def on_show_view(self):
        self.camera.position = (SCREEN_W / 2, SCREEN_H / 2)

    def on_update(self, dt):
        p = self.player
        left = arcade.key.LEFT in self.keys or arcade.key.A in self.keys
        right = arcade.key.RIGHT in self.keys or arcade.key.D in self.keys
        p.change_x = (right - left) * PLAYER_SPEED
        self.engine.update()
        on_ground = self.engine.can_jump()
        p.tick(dt, on_ground)

        # падение в пропасть
        if p.top < -TILE:
            self.hurt_player()
            p.center_x, p.center_y = p.spawn
            p.change_y = 0

        for e in self.enemies:
            e.tick(dt, p, self)
        for pk in self.pickups:
            pk.tick(dt)

        # пули игрока
        for b in list(self.player_bullets):
            if not b.tick(dt) or arcade.check_for_collision_with_list(b, self.walls):
                b.remove_from_sprite_lists()
                continue
            hit = arcade.check_for_collision_with_list(b, self.enemies)
            if hit:
                b.remove_from_sprite_lists()
                e = hit[0]
                if e.damage():
                    self.kill_enemy(e)
        # пули врагов
        for b in list(self.enemy_bullets):
            if not b.tick(dt) or arcade.check_for_collision_with_list(b, self.walls):
                b.remove_from_sprite_lists()
            elif arcade.check_for_collision(b, p):
                b.remove_from_sprite_lists()
                self.hurt_player(knock=1 if b.change_x > 0 else -1)

        # столкновения с врагами: прыжок сверху убивает, иначе — урон
        for e in arcade.check_for_collision_with_list(p, self.enemies):
            if p.change_y < 0 and p.bottom > e.center_y - 6 and e.kind != "drone":
                self.kill_enemy(e)
                p.change_y = STOMP_BOUNCE
            else:
                self.hurt_player(knock=1 if p.center_x > e.center_x else -1)

        if arcade.check_for_collision_with_list(p, self.hazards):
            self.hurt_player(knock=-1 if p.facing == 0 else 1)

        for pk in arcade.check_for_collision_with_list(p, self.pickups):
            if pk.kind == "medal":
                self.score += SCORE_MEDAL
                self.medals_taken += 1
                self.popup(f"+{SCORE_MEDAL}", pk.center_x, pk.center_y + 20)
            elif pk.kind == "ammo":
                p.ammo += 8
                self.popup("+8 патронов", pk.center_x, pk.center_y + 20, COLOR_TEXT)
            elif pk.kind == "heart":
                if p.hp < PLAYER_HP:
                    p.hp += 1
                self.popup("+1 ♥", pk.center_x, pk.center_y + 20, (255, 140, 160))
            pk.remove_from_sprite_lists()

        # флаг открывается только после уничтожения всех врагов уровня
        if not self.flag_open and len(self.enemies) == 0:
            self.flag_open = True
            self.flag[0].texture = arcade.load_texture(asset("flag.png"))
            self.banner = ["Все враги уничтожены — ФЛАГ ОТКРЫТ!", (190, 165, 255), 2.5]
        self.flag_hint_cd = max(0.0, self.flag_hint_cd - dt)
        if arcade.check_for_collision_with_list(p, self.flag):
            if self.flag_open:
                self.finish_level()
                return
            if self.flag_hint_cd == 0:
                self.banner = [f"Флаг закрыт — уничтожьте всех врагов: осталось {len(self.enemies)}", (255, 150, 150), 2.0]
                self.flag_hint_cd = 1.5
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None

        for item in list(self.popups):
            item[2] += 1.2
            item[3] -= dt
        while self.popups and self.popups[0][3] <= 0:
            self.popups.popleft()
        self.follow_camera()

    def kill_enemy(self, e):
        pts = SCORE_ENEMY[e.kind]
        self.score += pts
        self.kills += 1
        self.popup(f"+{pts}", e.center_x, e.top + 10)
        e.remove_from_sprite_lists()

    def finish_level(self):
        elapsed = time.time() - self.level_start
        bonus = max(0, int(SCORE_TIME_BONUS_MAX - elapsed * 10)) + self.player.hp * SCORE_HP_BONUS
        self.score += bonus
        if self.level_no < len(LEVELS):
            self.window.show_view(LevelDoneView(self.level_no, self.score, bonus, self.player.hp))
        else:
            self.window.show_view(EndView(self.score, self.level_no, won=True))

    def on_draw(self):
        self.clear()
        cx, cy = self.camera.position
        # фон — в экранных координатах (не заканчивается), смещение по камере даёт параллакс
        self.gui_camera.use()
        progress = (self.player.center_x / self.world_w - 0.3) / 0.4     # переход локаций на 30–70% уровня
        self.bg.draw(cx, progress)
        self.camera.use()
        for sl in (self.walls, self.hazards, self.flag, self.pickups, self.enemies,
                   self.player_bullets, self.enemy_bullets, self.player_list):
            sl.draw(pixelated=True)
        for s, x, y, life, color in self.popups:
            text(s, x, y, 16, color + (int(255 * max(0, min(1, life))),), "center", True)
        self.gui_camera.use()
        self.draw_hud()

    def draw_hud(self):
        panel(0, SCREEN_W, SCREEN_H - 56, SCREEN_H)
        heart = tex_pair("item_heart.png")[0]
        for i in range(PLAYER_HP):
            tex = heart if i < self.player.hp else heart
            arcade.draw_texture_rect(tex, arcade.XYWH(30 + i * 42, SCREEN_H - 28, 36, 32), alpha=255 if i < self.player.hp else 60, pixelated=True)
        text(f"Патроны: {self.player.ammo}", 170, SCREEN_H - 38, 18)
        text(f"Медали: {self.medals_taken}/{self.medals_total}", 360, SCREEN_H - 38, 18)
        left = len(self.enemies)
        text(f"Враги: {left}" if left else "Враги: 0 ✓", 545, SCREEN_H - 38, 18,
             (255, 150, 150) if left else (170, 140, 255), "left", True)
        text(self.level_name, 880, SCREEN_H - 38, 18, COLOR_TEXT, "center", True)
        text(f"Очки: {self.score}", SCREEN_W - 20, SCREEN_H - 38, 20, COLOR_ACCENT, "right", True)
        if self.banner:
            msg, color, _ = self.banner
            panel(SCREEN_W / 2 - 430, SCREEN_W / 2 + 430, SCREEN_H - 130, SCREEN_H - 76, (26, 16, 40, 225))
            text(msg, SCREEN_W / 2, SCREEN_H - 112, 22, color, "center", True)

    def on_key_press(self, key, modifiers):
        self.keys.add(key)
        jump_keys = (arcade.key.UP, arcade.key.W, arcade.key.SPACE)
        double_keys = (arcade.key.DOWN, arcade.key.S) + jump_keys
        if key in jump_keys and self.engine.can_jump():
            self.player.change_y = PLAYER_JUMP
        elif key in double_keys and not self.engine.can_jump():
            res = self.player.double_jump(DOUBLE_JUMP_PERFECT, DOUBLE_JUMP_WEAK, PERFECT_WINDOW)
            if res is not None:
                self.popup("ИДЕАЛЬНО!" if res else "рано / поздно", self.player.center_x, self.player.bottom - 10,
                           COLOR_ACCENT if res else (200, 190, 220))
        elif key in (arcade.key.J, arcade.key.F, arcade.key.LCTRL):
            b = self.player.try_shoot()
            if b:
                self.player_bullets.append(b)
            elif self.player.ammo <= 0:
                self.popup("нет патронов", self.player.center_x, self.player.top + 10, (255, 140, 140))
        elif key in (arcade.key.ESCAPE, arcade.key.P):
            self.keys.clear()
            self.window.show_view(PauseView(self))

    def on_key_release(self, key, modifiers):
        self.keys.discard(key)

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            b = self.player.try_shoot()
            if b:
                self.player_bullets.append(b)


# ---------------------------------------------------------------- OTHER VIEWS
class PauseView(arcade.View):
    def __init__(self, game):
        super().__init__()
        self.game = game

    def on_draw(self):
        self.game.on_draw()
        panel(0, SCREEN_W, 0, SCREEN_H, (10, 6, 20, 170))
        text("ПАУЗА", SCREEN_W / 2, SCREEN_H / 2 + 40, 48, COLOR_ACCENT, "center", True)
        text("Esc — продолжить   ·   M — выйти в меню", SCREEN_W / 2, SCREEN_H / 2 - 20, 20, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE, arcade.key.P):
            self.game.level_start += 0  # время паузы не учитываем упрощённо
            self.window.show_view(self.game)
        elif key == arcade.key.M:
            self.window.show_view(MenuView())


class LevelDoneView(arcade.View):
    def __init__(self, level, score, bonus, hp):
        super().__init__()
        self.level, self.score, self.bonus, self.hp = level, score, bonus, hp

    def on_draw(self):
        self.clear((26, 16, 40))
        text(f"{LEVELS[self.level]['name']} пройден!", SCREEN_W / 2, 450, 40, COLOR_ACCENT, "center", True)
        text(f"Бонус за время и здоровье: +{self.bonus}", SCREEN_W / 2, 370, 24, COLOR_TEXT, "center")
        text(f"Всего очков: {self.score}", SCREEN_W / 2, 320, 28, COLOR_TEXT, "center", True)
        text("Enter — следующий уровень", SCREEN_W / 2, 220, 20, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ENTER, arcade.key.SPACE):
            self.window.show_view(GameView(self.level + 1, self.score, self.hp))


class EndView(arcade.View):
    """Конец игры: победа или поражение + ввод имени для таблицы рекордов."""

    def __init__(self, score, level, won):
        super().__init__()
        self.score, self.level, self.won = score, level, won
        self.table = RecordTable()
        self.name = ""
        self.need_name = self.table.is_record(score)
        self.place = None

    def on_text(self, s):
        """Ввод символов (в т. ч. кириллицы): arcade передаёт событие текущему экрану."""
        if self.need_name and s.isprintable() and len(self.name) < 14:
            self.name += s

    def on_draw(self):
        self.clear((26, 16, 40))
        title = "ПОБЕДА! База противника захвачена" if self.won else "ОТРЯД ПОТЕРЯЛ БОЙЦА"
        text(title, SCREEN_W / 2, 520, 38, COLOR_ACCENT if self.won else (255, 120, 120), "center", True)
        text(f"Набрано очков: {self.score}", SCREEN_W / 2, 450, 28, COLOR_TEXT, "center", True)
        if self.need_name:
            text("Новый рекорд! Введите имя и нажмите Enter:", SCREEN_W / 2, 360, 22, COLOR_TEXT, "center")
            panel(SCREEN_W / 2 - 220, SCREEN_W / 2 + 220, 280, 330, (122, 79, 192, 230))
            cursor = "_" if int(time.time() * 2) % 2 else " "
            text(self.name + cursor, SCREEN_W / 2, 293, 26, COLOR_ACCENT, "center", True)
        else:
            if self.place:
                text(f"Вы заняли {self.place}-е место в таблице рекордов", SCREEN_W / 2, 360, 22, COLOR_TEXT, "center")
            text("Enter — таблица рекордов   ·   R — играть снова", SCREEN_W / 2, 220, 20, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if self.need_name:
            if key == arcade.key.BACKSPACE:
                self.name = self.name[:-1]
            elif key == arcade.key.ENTER:
                self.place = self.table.add(self.name.strip(), self.score, self.level)
                self.need_name = False
            return
        if key == arcade.key.ENTER:
            self.window.show_view(RecordsView(back=MenuView(), highlight=self.place))
        elif key == arcade.key.R:
            self.window.show_view(GameView())


class RecordsView(arcade.View):
    def __init__(self, back, highlight=None):
        super().__init__()
        self.back, self.highlight = back, highlight
        self.table = RecordTable()

    def on_draw(self):
        self.clear((26, 16, 40))
        text("ТАБЛИЦА РЕКОРДОВ", SCREEN_W / 2, 620, 40, COLOR_ACCENT, "center", True)
        cols = [(260, "№"), (330, "Имя"), (640, "Очки"), (800, "Уровень"), (960, "Дата")]
        for x, h in cols:
            text(h, x, 550, 18, COLOR_ACCENT, "left", True)
        if not self.table.records:
            text("Пока пусто — сыграйте первым!", SCREEN_W / 2, 450, 22, COLOR_TEXT, "center")
        for i, r in enumerate(self.table.records):
            y = 505 - i * 40
            if self.highlight == i + 1:
                panel(240, 1060, y - 10, y + 28, (122, 79, 192, 200))
            for (x, _), v in zip(cols, (i + 1, r["name"], r["score"], r["level"], r["date"])):
                text(str(v), x, y, 18)
        text("Esc / Enter — назад", SCREEN_W / 2, 40, 16, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE, arcade.key.ENTER):
            self.window.show_view(self.back)


class HelpView(arcade.View):
    LINES = [
        ("← → / A D", "движение"),
        ("↑ / W / Пробел", "прыжок"),
        ("↓ / S в воздухе", "двойной прыжок (в верхней точке сильнее)"),
        ("J / F / Ctrl / ЛКМ", "выстрел (патроны ограничены)"),
        ("Прыжок на врага сверху", "уничтожить жука или солдата"),
        ("Esc / P", "пауза"),
        ("Медали ★", f"+{SCORE_MEDAL} очков"),
        ("Сердце / ящик патронов", "здоровье / +8 патронов"),
        ("Флаг", "выход, открывается после всех врагов"),
    ]

    def __init__(self, back):
        super().__init__()
        self.back = back

    def on_draw(self):
        self.clear((26, 16, 40))
        text("УПРАВЛЕНИЕ И ПРАВИЛА", SCREEN_W / 2, 620, 38, COLOR_ACCENT, "center", True)
        for i, (k, v) in enumerate(self.LINES):
            y = 540 - i * 50
            text(k, SCREEN_W / 2 - 90, y, 22, COLOR_ACCENT, "right", True)
            text("— " + v, SCREEN_W / 2 - 70, y, 22)
        text("Цель: на каждом уровне уничтожить всех врагов, чтобы открыть флаг. Медали — очки. 3 сердца.",
             SCREEN_W / 2, 80, 16, COLOR_TEXT, "center")
        text("Esc / Enter — назад", SCREEN_W / 2, 40, 16, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE, arcade.key.ENTER):
            self.window.show_view(self.back)
