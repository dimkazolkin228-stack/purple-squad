"""Экраны игры: уровень, пауза, «уровень пройден».

GameView — уровень из карты, игрок, враги с ИИ, стрельба, предметы, здоровье.
"""
import time

import arcade

from .constants import (SCREEN_W, SCREEN_H, TILE, GRAVITY, PLAYER_SPEED, PLAYER_JUMP, STOMP_BOUNCE,
                        PLAYER_HP, SCORE_MEDAL, SCORE_ENEMY, SCORE_HP_BONUS, SCORE_TIME_BONUS_MAX,
                        FONT, COLOR_TEXT, COLOR_ACCENT, COLOR_BG, COLOR_PANEL, asset)
from .entities import Player, BugEnemy, DroneEnemy, SoldierEnemy, Pickup, tex_pair
from .levels import LEVELS

SOLID = set("#=C")


def text(s, x, y, size=20, color=COLOR_TEXT, anchor="left", bold=False):
    arcade.Text(s, x, y, color, size, anchor_x=anchor, font_name=FONT, bold=bold).draw()


def panel(l, r, b, t, color=COLOR_PANEL):
    arcade.draw_lrbt_rectangle_filled(l, r, b, t, color)


class GameView(arcade.View):
    def __init__(self, level=1, score=0, hp=PLAYER_HP):
        super().__init__()
        self.level_no = level
        self.score = score
        self.camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()
        self.keys = set()                # множество нажатых клавиш
        self.game_over = False
        self.won = False
        self.kills = 0
        self.level_start = time.time()
        self.load_level(level)
        self.player.hp = hp

    # ---- загрузка уровня из карты
    def load_level(self, n):
        data = LEVELS[n]
        cols = max(len(row) for row in data["map"])
        grid = [row.ljust(cols, ".") for row in data["map"]]   # выравниваем строки карты
        rows = len(grid)
        self.level_name = data["name"]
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
        self.medals_taken = 0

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
                    self.pickups.append(Pickup({"*": "medal", "a": "ammo", "h": "heart"}[ch], x, y))
                    self.medals_total += ch == "*"
                elif ch == "P":
                    self.player.center_x = x
                    self.player.bottom = bottom(r)
                    self.player.spawn = (self.player.center_x, self.player.center_y)
                elif ch == "F":
                    f = arcade.Sprite(asset("flag.png"), center_x=x)
                    f.bottom = bottom(r)
                    self.flag.append(f)
                elif ch in "bs":
                    rg = r
                    while rg < rows - 1 and cell(c, rg + 1) not in SOLID:   # опускаем на ближайшую опору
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

    # ---- служебное
    def hurt_player(self, knock=0):
        p = self.player
        if p.hurt():
            if knock:
                p.change_y = 9
                p.center_x += knock * 24
            if p.hp <= 0:
                self.game_over = True

    def kill_enemy(self, e):
        self.score += SCORE_ENEMY[e.kind]
        self.kills += 1
        e.remove_from_sprite_lists()

    def finish_level(self):
        elapsed = time.time() - self.level_start
        bonus = max(0, int(SCORE_TIME_BONUS_MAX - elapsed * 10)) + self.player.hp * SCORE_HP_BONUS
        self.score += bonus
        if self.level_no < len(LEVELS):
            self.window.show_view(LevelDoneView(self.level_no, self.score, bonus, self.player.hp))
        else:
            self.won = True

    def follow_camera(self):
        x = min(max(self.player.center_x, SCREEN_W / 2), self.world_w - SCREEN_W / 2)
        y = min(max(self.player.center_y + 60, SCREEN_H / 2), max(SCREEN_H / 2, self.world_h - SCREEN_H / 2))
        cx, cy = self.camera.position
        self.camera.position = (cx + (x - cx) * 0.15, cy + (y - cy) * 0.15)

    # ---- игровой цикл
    def on_show_view(self):
        self.window.background_color = COLOR_BG
        self.camera.position = (SCREEN_W / 2, SCREEN_H / 2)

    def on_update(self, dt):
        if self.game_over or self.won:
            return
        p = self.player
        left = arcade.key.LEFT in self.keys or arcade.key.A in self.keys
        right = arcade.key.RIGHT in self.keys or arcade.key.D in self.keys
        p.change_x = (right - left) * PLAYER_SPEED
        self.engine.update()
        p.tick(dt, self.engine.can_jump())

        if p.top < -TILE:                                # падение в пропасть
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
                if hit[0].damage():
                    self.kill_enemy(hit[0])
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
            elif pk.kind == "ammo":
                p.ammo += 8
            elif pk.kind == "heart" and p.hp < PLAYER_HP:
                p.hp += 1
            pk.remove_from_sprite_lists()

        if arcade.check_for_collision_with_list(p, self.flag):
            self.finish_level()
            return
        self.follow_camera()

    def on_draw(self):
        self.clear()
        self.camera.use()
        for sl in (self.walls, self.hazards, self.flag, self.pickups, self.enemies,
                   self.player_bullets, self.enemy_bullets, self.player_list):
            sl.draw(pixelated=True)
        self.gui_camera.use()
        self.draw_hud()

    def draw_hud(self):
        panel(0, SCREEN_W, SCREEN_H - 56, SCREEN_H)
        heart = tex_pair("item_heart.png")[0]
        for i in range(PLAYER_HP):
            arcade.draw_texture_rect(heart, arcade.XYWH(30 + i * 42, SCREEN_H - 28, 36, 32),
                                     alpha=255 if i < self.player.hp else 60, pixelated=True)
        text(f"Патроны: {self.player.ammo}", 170, SCREEN_H - 38, 18)
        text(f"Медали: {self.medals_taken}/{self.medals_total}", 360, SCREEN_H - 38, 18)
        text(self.level_name, 760, SCREEN_H - 38, 18, COLOR_TEXT, "center", True)
        text(f"Очки: {self.score}", SCREEN_W - 20, SCREEN_H - 38, 20, COLOR_ACCENT, "right", True)
        if self.game_over or self.won:
            panel(0, SCREEN_W, 0, SCREEN_H - 56, (10, 6, 20, 170))
            title, color = ("ПОБЕДА!", COLOR_ACCENT) if self.won else ("Игра окончена", (255, 120, 120))
            text(title, SCREEN_W / 2, SCREEN_H / 2 + 20, 44, color, "center", True)
            text(f"Очки: {self.score}   ·   R — играть снова", SCREEN_W / 2, SCREEN_H / 2 - 36, 22, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        self.keys.add(key)
        if key in (arcade.key.UP, arcade.key.W, arcade.key.SPACE) and self.engine.can_jump():
            self.player.change_y = PLAYER_JUMP
        elif key in (arcade.key.J, arcade.key.F, arcade.key.LCTRL):
            b = self.player.try_shoot()
            if b:
                self.player_bullets.append(b)
        elif key in (arcade.key.ESCAPE, arcade.key.P) and not (self.game_over or self.won):
            self.keys.clear()
            self.window.show_view(PauseView(self))
        elif key == arcade.key.R and (self.game_over or self.won):
            self.window.show_view(GameView())

    def on_key_release(self, key, modifiers):
        self.keys.discard(key)

    def on_mouse_press(self, x, y, button, modifiers):
        if button == arcade.MOUSE_BUTTON_LEFT:
            b = self.player.try_shoot()
            if b:
                self.player_bullets.append(b)


class PauseView(arcade.View):
    def __init__(self, game):
        super().__init__()
        self.game = game

    def on_draw(self):
        self.game.on_draw()
        panel(0, SCREEN_W, 0, SCREEN_H, (10, 6, 20, 170))
        text("ПАУЗА", SCREEN_W / 2, SCREEN_H / 2 + 20, 48, COLOR_ACCENT, "center", True)
        text("Esc — продолжить", SCREEN_W / 2, SCREEN_H / 2 - 30, 20, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        if key in (arcade.key.ESCAPE, arcade.key.P):
            self.window.show_view(self.game)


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
