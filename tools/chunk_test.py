"""Per-chunk playability test: builds tiny levels (start ground + one chunk + end ground)
for every chunk type and difficulty, and checks the look-ahead bot can cross each one.
Run:  .venv/Scripts/python.exe tools/chunk_test.py
"""
import os
import random
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cognitive_adventure"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame  # noqa: E402

pygame.init()
from ca import level as lv  # noqa: E402


class FakeScene:
    pass


def make_level(kind, diff, relaxed, seed):
    lvl = lv.Level.__new__(lv.Level)
    lvl.cont, lvl.country, lvl.stage, lvl.diff, lvl.relaxed = 3, 0, 1, diff, relaxed
    lvl.platforms, lvl.coins, lvl.gates, lvl.checkpoints = [], [], [], []
    lvl.zones, lvl.hints, lvl.signs, lvl.decor, lvl.safe_points = [], [], [], [], []
    lvl.style = {"pool": "lagoon", "tunnel": "cave"}.get(kind, "climb")
    lvl.rng = random.Random(seed)
    lvl.gate_specs, lvl.length, lvl.landmark = [{"family": "culture_quest", "level": 3}], 1.0, None
    lvl.platforms.append(lv.Platform(-200, 400, 620, 900))
    x, y = lvl._chunk(kind, 420, 400)
    gap = lvl._gap(70)
    lvl.platforms.append(lv.Platform(x + gap, y, 400, 900))
    lvl.goal_x = x + gap + 60
    lvl.fall_y = max(p.rect.y for p in lvl.platforms if p.kind != "spike") + 420
    return lvl


def run(lvl, relaxed):
    import smoke_test as T  # reuse the bot (imports a headless app once)
    sc = FakeScene()
    sc.level = lvl
    sc.player = lv.Player(120, 300)
    bot = T.make_bot(sc)
    for f in range(1500):
        for p in lvl.platforms:
            p.update(0.75 if relaxed else 1.0)
        left, right, jump, down = bot()
        sc.player.update(left, right, jump, lvl.platforms, relaxed, lvl.zones, down)
        pr = sc.player.rect
        if any(p.kind == "spike" and pr.inflate(-10, -6).colliderect(p.rect) for p in lvl.platforms) or pr.top > lvl.fall_y:
            return "died"
        if pr.x > lvl.goal_x and sc.player.on_ground:
            return "ok"
    return "stuck"


if __name__ == "__main__":
    sys.argv = [sys.argv[0], os.path.join(os.environ.get("TEMP", "."), "ca_chunk")]
    kinds = ["flat", "gap", "steps_up", "steps_down", "hazard", "moving", "bounce", "crumble", "ice", "mystery",
             "ladder_up", "drop_shaft", "tunnel", "jump_through", "pool"]
    for kind in kinds:
        res = {}
        for diff in (1, 4, 7, 10):
            for rel in (False, True):
                for seed in range(3):
                    r = run(make_level(kind, diff, rel, seed), rel)
                    res[r] = res.get(r, 0) + 1
        print(f"{kind:11} {res}")
