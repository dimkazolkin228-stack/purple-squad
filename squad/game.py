"""Игровой экран: загрузка уровня из карты, движение игрока, камера, финиш."""
import arcade

from .constants import SCREEN_W, SCREEN_H, TILE, GRAVITY, PLAYER_SPEED, PLAYER_JUMP, FONT, COLOR_TEXT, COLOR_ACCENT, COLOR_BG, asset
from .levels import LEVELS


class GameView(arcade.View):
    def __init__(self, level=1):
        super().__init__()
        self.level_no = level
        self.camera = arcade.Camera2D()
        self.gui_camera = arcade.Camera2D()
        self.keys = set()                # множество нажатых клавиш
        self.finished = False
        self.load_level(level)
        self.title = arcade.Text(self.level_name, 20, SCREEN_H - 40, COLOR_TEXT, 20, font_name=FONT)
        self.win_text = arcade.Text("Уровень пройден!  R — заново", SCREEN_W / 2, SCREEN_H / 2, COLOR_ACCENT, 36,
                                    anchor_x="center", font_name=FONT, bold=True)

    def load_level(self, n):
        data = LEVELS[n]
        cols = max(len(row) for row in data["map"])
        grid = [row.ljust(cols, ".") for row in data["map"]]   # выравниваем строки карты
        rows = len(grid)
        self.level_name = data["name"]
        self.world_w, self.world_h = cols * TILE, rows * TILE
        self.walls = arcade.SpriteList(use_spatial_hash=True)
        self.flag = arcade.SpriteList()
        self.player = arcade.Sprite(asset("player_idle.png"))
        self.player_list = arcade.SpriteList()
        self.player_list.append(self.player)

        for r, row in enumerate(grid):
            for c, ch in enumerate(row):
                x, y = c * TILE + TILE / 2, (rows - 1 - r) * TILE + TILE / 2
                if ch == "#":
                    above = grid[r - 1][c] if r > 0 else "."
                    name = "tile_ground.png" if above != "#" else "tile_dirt.png"
                    self.walls.append(arcade.Sprite(asset(name), center_x=x, center_y=y))
                elif ch == "=":
                    s = arcade.Sprite(asset("tile_platform.png"), center_x=x)
                    s.top = y + TILE / 2                     # тонкая платформа — по верхнему краю клетки
                    self.walls.append(s)
                elif ch == "C":
                    self.walls.append(arcade.Sprite(asset("tile_crate.png"), center_x=x, center_y=y))
                elif ch == "P":
                    self.player.center_x = x
                    self.player.bottom = y - TILE / 2
                    self.spawn = (self.player.center_x, self.player.center_y)
                elif ch == "F":
                    f = arcade.Sprite(asset("flag.png"), center_x=x)
                    f.bottom = y - TILE / 2
                    self.flag.append(f)
        self.engine = arcade.PhysicsEnginePlatformer(self.player, walls=self.walls, gravity_constant=GRAVITY)

    def on_show_view(self):
        self.window.background_color = COLOR_BG

    def on_update(self, dt):
        if self.finished:
            return
        p = self.player
        left = arcade.key.LEFT in self.keys or arcade.key.A in self.keys
        right = arcade.key.RIGHT in self.keys or arcade.key.D in self.keys
        p.change_x = (right - left) * PLAYER_SPEED
        self.engine.update()
        if p.top < -TILE:                                # упал в пропасть — на старт
            p.center_x, p.center_y = self.spawn
            p.change_y = 0
        if arcade.check_for_collision_with_list(p, self.flag):
            self.finished = True
        # камера следует за игроком, не выходя за края уровня
        x = min(max(p.center_x, SCREEN_W / 2), self.world_w - SCREEN_W / 2)
        y = max(p.center_y, SCREEN_H / 2)
        self.camera.position = (x, y)

    def on_draw(self):
        self.clear()
        self.camera.use()
        self.walls.draw(pixelated=True)
        self.flag.draw(pixelated=True)
        self.player_list.draw(pixelated=True)
        self.gui_camera.use()
        self.title.draw()
        if self.finished:
            self.win_text.draw()

    def on_key_press(self, key, modifiers):
        self.keys.add(key)
        if key in (arcade.key.UP, arcade.key.W, arcade.key.SPACE) and self.engine.can_jump():
            self.player.change_y = PLAYER_JUMP
        elif key == arcade.key.R:
            self.window.show_view(GameView(self.level_no))

    def on_key_release(self, key, modifiers):
        self.keys.discard(key)
