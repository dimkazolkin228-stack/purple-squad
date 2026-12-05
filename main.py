"""Фиолетовый отряд — пиксельный платформер на Python Arcade.

Учебная практика (технологическая), Золкин Т. М., гр. 3-МЗ-4.
Установка библиотеки:  pip install arcade
Запуск:                 python main.py
"""
import arcade

from squad.constants import SCREEN_W, SCREEN_H, TITLE
from squad.views import MenuView


def main():
    window = arcade.Window(SCREEN_W, SCREEN_H, TITLE)
    window.show_view(MenuView())
    arcade.run()


if __name__ == "__main__":
    main()
