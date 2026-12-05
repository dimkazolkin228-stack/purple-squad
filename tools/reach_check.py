"""Проверка достижимости: BFS по «точкам опоры» карты с учётом двойного прыжка.
Высоты считаются по физике игры (тайл = 64 px)."""
import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from squad.levels import LEVELS
from squad.constants import GRAVITY, PLAYER_JUMP, DOUBLE_JUMP_PERFECT, PLAYER_SPEED, TILE

SOLID = set("#=C")
h1 = PLAYER_JUMP ** 2 / (2 * GRAVITY)
h2 = h1 + DOUBLE_JUMP_PERFECT ** 2 / (2 * GRAVITY)
UP = int(h2 // TILE) - 0          # сколько тайлов вверх можно подняться (с запасом на высоту героя)
air = (PLAYER_JUMP + DOUBLE_JUMP_PERFECT) / GRAVITY * 2
DX = int(PLAYER_SPEED * air // TILE) - 1
print(f"одинарный прыжок {h1:.0f}px, двойной {h2:.0f}px -> вверх {UP} тайла(ов), по горизонтали до {DX}")

for n, lv in LEVELS.items():
    cols = max(map(len, lv["map"]))
    g = [r.ljust(cols, ".") for r in lv["map"]]
    R = len(g)
    cell = lambda c, r: g[r][c] if 0 <= r < R and 0 <= c < cols else "#"
    stand = {(c, r) for r in range(R) for c in range(cols) if cell(c, r) not in SOLID and cell(c, r + 1) in SOLID}
    start = next((c, r) for r in range(R) for c in range(cols) if g[r][c] == "P")
    seen, q = {start}, deque([start])
    while q:
        c, r = q.popleft()
        for (c2, r2) in stand:
            if (c2, r2) in seen:
                continue
            dy = r - r2                     # >0 — вверх
            dx = abs(c2 - c)
            ok = (dy <= UP and dx <= (DX if dy <= 1 else DX - dy + 1)) if dy >= 0 else dx <= DX + 2
            if ok:
                seen.add((c2, r2)); q.append((c2, r2))
    bad = []
    for r in range(R):
        for c in range(cols):
            ch = g[r][c]
            if ch in "*ahF":
                reach = any(abs(c - sc) <= 2 and 0 <= sr - r <= UP for sc, sr in seen)
                if not reach:
                    bad.append((ch, c, r))
    plats = {(c, r - 1) for r in range(R) for c in range(cols) if g[r][c] == "=" and (c, r - 1) in stand}
    unreached_plats = sorted(plats - seen)
    print(f"уровень {n}: опор достижимо {len(seen)}/{len(stand)}; недостижимые предметы: {bad or 'нет'}; "
          f"платформы без доступа: {unreached_plats[:8] or 'нет'}")
