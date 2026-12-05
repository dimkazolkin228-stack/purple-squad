"""Автотест: открывает окно, проходит экраны и куски уровней, сохраняет скриншоты.
Запуск: python tools/smoke_test.py <папка_для_скриншотов>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import arcade
from squad.constants import SCREEN_W, SCREEN_H, TITLE, TILE
from squad import views

OUT = sys.argv[1] if len(sys.argv) > 1 else "shots"
os.makedirs(OUT, exist_ok=True)
win = arcade.Window(SCREEN_W, SCREEN_H, TITLE)


def frame(view, name=None, dt=1 / 60):
    view.on_update(dt)
    win.clear()
    view.on_draw()
    if name:
        arcade.get_image(0, 0, SCREEN_W, SCREEN_H).save(os.path.join(OUT, name + ".png"))
    win.flip()
    win.dispatch_events()


menu = views.MenuView(); win.show_view(menu)
frame(menu, "01_menu")
menu.on_mouse_motion(SCREEN_W / 2, 330 - 70, 0, 0); frame(menu, "02_menu_hover")
h = views.HelpView(menu); win.show_view(h); frame(h, "03_help")

for lvl in (1, 2, 3):
    g = views.GameView(level=lvl); win.show_view(g)
    g.player.hp = 99  # бессмертие на время теста
    for i in range(60):
        frame(g)
    frame(g, f"1{lvl}_level_start")
    g.keys.add(arcade.key.RIGHT)
    for i in range(420):
        if i % 40 == 0 and g.engine.can_jump():
            g.player.change_y = 18
        if i % 25 == 0:
            g.on_key_press(arcade.key.J, 0)
        frame(g, f"1{lvl}_run_{i:03d}" if i in (120, 300) else None)
        if win.current_view is not g:
            break
    print(f"level {lvl}: x={g.player.center_x:.0f}/{g.world_w}, score={g.score}, kills={g.kills}, medals={g.medals_taken}, enemies left={len(g.enemies)}")

e = views.EndView(1234, 2, won=False); win.show_view(e); frame(e, "20_end_name")
e.name = "Тест"; e.on_key_press(arcade.key.ENTER, 0); frame(e, "21_end_saved")
r = views.RecordsView(views.MenuView(), highlight=e.place); win.show_view(r); frame(r, "22_records")
print("OK")
