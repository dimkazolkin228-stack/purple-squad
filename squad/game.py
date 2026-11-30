"""Игровой экран: уровень из карты, анимированный игрок, медали, шипы, плавная камера."""
import arcade

from .constants import (SCREEN_W, SCREEN_H, TILE, GRAVITY, PLAYER_SPEED, PLAYER_JUMP, SCORE_MEDAL,
                        FONT, COLOR_TEXT, COLOR_ACCENT, COLOR_BG, asset)
from .entities import Player, Pickup
from .levels import LEVELS


def text(s, x, y, size=20, color=COLOR_TEXT, anchor="left", bold=False):
    arcade.Text(s, x, y, color, size, anchor_x=anchor, font_name=FONT, bold=bold).draw()


class GameView(arcade.View):
    def __init__(self, level=1):
        super().__init__()
        self.level_no = level
        self.camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()
        self.keys = set()                # множество нажатых клавиш
        self.finished = False
        self.score = 0
        self.load_level(level)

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
        self.flag = arcade.SpriteList()
        self.player = Player()
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)
        self.medals_total = 0

        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                x, bottom = c * TILE + TILE / 2, (rows - 1 - r) * TILE
                y = bottom + TILE / 2
                if ch == "#":
                    above = grid[r - 1][c] if r > 0 else "."
                    name = "tile_ground.png" if above != "#" else "tile_dirt.png"
                    self.walls.append(arcade.Sprite(asset(name), center_x=x, center_y=y))
                elif ch == "=":
                    s = arcade.Sprite(asset("tile_platform.png"), center_x=x)
                    s.top = bottom + TILE                    # тонкая платформа — по верхнему краю клетки
                    self.walls.append(s)
                elif ch == "C":
                    self.walls.append(arcade.Sprite(asset("tile_crate.png"), center_x=x, center_y=y))
                elif ch == "^":
                    s = arcade.Sprite(asset("tile_spikes.png"), center_x=x)
                    s.bottom = bottom
                    self.hazards.append(s)
                elif ch == "*":
                    self.pickups.append(Pickup(x, y))
                    self.medals_total += 1
                elif ch == "P":
                    self.player.center_x = x
                    self.player.bottom = bottom
                    self.player.spawn = (self.player.center_x, self.player.center_y)
                elif ch == "F":
                    f = arcade.Sprite(asset("flag.png"), center_x=x)
                    f.bottom = bottom
                    self.flag.append(f)
        self.engine = arcade.PhysicsEnginePlatformer(self.player, walls=self.walls, gravity_constant=GRAVITY)
        self.medals_taken = 0

    def respawn(self):
        self.player.center_x, self.player.center_y = self.player.spawn
        self.player.change_x = self.player.change_y = 0

    def on_show_view(self):
        self.window.background_color = COLOR_BG
        self.camera.position = (SCREEN_W / 2, SCREEN_H / 2)

    def on_update(self, dt):
        if self.finished:
            return
        p = self.player
        left = arcade.key.LEFT in self.keys or arcade.key.A in self.keys
        right = arcade.key.RIGHT in self.keys or arcade.key.D in self.keys
        p.change_x = (right - left) * PLAYER_SPEED
        self.engine.update()
        p.tick(dt, self.engine.can_jump())
        for pk in self.pickups:
            pk.tick(dt)

        if p.top < -TILE or arcade.check_for_collision_with_list(p, self.hazards):
            self.respawn()                               # пропасть или шипы — на старт
        for pk in arcade.check_for_collision_with_list(p, self.pickups):
            self.score += SCORE_MEDAL
            self.medals_taken += 1
            pk.remove_from_sprite_lists()
        if arcade.check_for_collision_with_list(p, self.flag):
            self.finished = True

        # камера плавно догоняет игрока и не выходит за края уровня
        x = min(max(p.center_x, SCREEN_W / 2), self.world_w - SCREEN_W / 2)
        y = min(max(p.center_y + 60, SCREEN_H / 2), max(SCREEN_H / 2, self.world_h - SCREEN_H / 2))
        cx, cy = self.camera.position
        self.camera.position = (cx + (x - cx) * 0.15, cy + (y - cy) * 0.15)

    def on_draw(self):
        self.clear()
        self.camera.use()
        for sl in (self.walls, self.hazards, self.flag, self.pickups, self.player_list):
            sl.draw(pixelated=True)
        self.gui_camera.use()
        text(self.level_name, 20, SCREEN_H - 40, 20)
        text(f"Медали: {self.medals_taken}/{self.medals_total}", 420, SCREEN_H - 40, 20)
        text(f"Очки: {self.score}", SCREEN_W - 20, SCREEN_H - 40, 22, COLOR_ACCENT, "right", True)
        if self.finished:
            text("Уровень пройден!", SCREEN_W / 2, SCREEN_H / 2 + 20, 40, COLOR_ACCENT, "center", True)
            text(f"Очки: {self.score}   ·   R — заново", SCREEN_W / 2, SCREEN_H / 2 - 30, 22, COLOR_TEXT, "center")

    def on_key_press(self, key, modifiers):
        self.keys.add(key)
        if key in (arcade.key.UP, arcade.key.W, arcade.key.SPACE) and self.engine.can_jump():
            self.player.change_y = PLAYER_JUMP
        elif key == arcade.key.R:
            self.window.show_view(GameView(self.level_no))

    def on_key_release(self, key, modifiers):
        self.keys.discard(key)
