"""Screenshots of the UP / DOWN moves in real stages (touch buttons on, phone zoom).

Run:  .venv/Scripts/python.exe tools/moves_shots.py OUTDIR
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else "moves_shots"
sys.argv = [sys.argv[0]]
import smoke_test as T  # noqa: E402
import pygame  # noqa: E402
from ca.scenes import play  # noqa: E402
from ca.config import WORLDS_DATA  # noqa: E402

os.makedirs(OUT, exist_ok=True)
T.app.settings["touch_controls"] = "on"
T.app.settings["view_size"] = "big"
T.app.save["moves_done"] = {}
WANT = {"climb_up": lambda p: p.climbing and p.vy < 0, "climb_down": lambda p: p.climbing and p.vy > 0,
        "crawl": lambda p: p.crouch and abs(p.vx) > 0.5, "drop": lambda p: p.dropped or (not p.on_ground and p.vy > 3),
        "dive": lambda p: p.swimming and p.vy > 0.5, "swim_out": lambda p: p.water_jump_t > 0,
        "jump_through": lambda p: not p.on_ground and p.vy < -2}
found = {}
for c in range(1, 8):
    for k in range(len(WORLDS_DATA[c])):
        for s in range(3):
            if len(found) == len(WANT):
                break
            sc = play.PlayScene(T.app, c, k, s)
            T.app.switch(sc, fade=False)
            T.app.update()
            todo = [h for h in sc.level.hints if h["move"] in WANT and h["move"] not in found]
            if not todo:
                continue
            h = todo[0]
            mv = h["move"]
            sc.intro_t = 0
            sc.player.place(h["rect"].x - 260, h["rect"].y - 300)
            sc.cam.snap(sc.player.rect)
            sc.read_input = T.make_bot(sc)
            for f in range(60 * 25):
                T.app.update()
                if sc.overlay is not None:
                    sc.overlay = None
                if WANT[mv](sc.player) and f > 20:
                    for _ in range(6):
                        T.app.update()
                    T.app.draw()
                    pygame.image.save(T.screen, os.path.join(OUT, f"move_{mv}_{sc.level.style}.png"))
                    found[mv] = (c, k, s, sc.level.style)
                    break
print("captured:", found)
missing = set(WANT) - set(found)
print("missing:", missing or "none")
