"""Фиолетовый отряд — платформер на Python Arcade (учебная практика).

Установка библиотеки:  pip install arcade
Запуск:                 python main.py
"""
import arcade

from squad.constants import SCREEN_W, SCREEN_H, TITLE
from squad.game import GameView


def main():
    window = arcade.Window(SCREEN_W, SCREEN_H, TITLE)
    window.show_view(GameView())
    arcade.run()


if __name__ == "__main__":
    main()
