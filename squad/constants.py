"""Общие константы игры «Фиолетовый отряд»."""
import os

TITLE = "Фиолетовый отряд"
SCREEN_W, SCREEN_H = 1280, 720
TILE = 64                       # размер тайла в пикселях (спрайт 16x16, увеличен x4)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
RECORDS_FILE = os.path.join(ROOT, "records.json")

# физика
GRAVITY = 1.1
PLAYER_SPEED = 6.0
PLAYER_JUMP = 18.0
STOMP_BOUNCE = 12.0
DOUBLE_JUMP_PERFECT = 17.0      # второй прыжок, нажатый вовремя (в верхней точке)
DOUBLE_JUMP_WEAK = 11.0         # второй прыжок, нажатый не вовремя
PERFECT_WINDOW = 5.0            # |вертикальная скорость| меньше этого — «вовремя»

# игрок
PLAYER_HP = 3
PLAYER_AMMO = 12
INVULNERABLE_TIME = 1.2
SHOOT_COOLDOWN = 0.25
BULLET_SPEED = 14.0

# очки
SCORE_MEDAL = 100
SCORE_ENEMY = {"bug": 50, "drone": 80, "soldier": 150}
SCORE_HP_BONUS = 200
SCORE_TIME_BONUS_MAX = 1000     # бонус за быстрое прохождение уровня

FONT = "Arial"
COLOR_TEXT = (240, 232, 255)
COLOR_ACCENT = (242, 210, 122)
COLOR_PANEL = (26, 16, 40, 200)


def asset(name):
    return os.path.join(ASSETS, name)
