"""Screenshots of quest activities: the intro card (with NEW ACTIVITY / NEW TWIST ribbons) and play.

Run: .venv/Scripts/python.exe tools/quest_shots.py OUTDIR family:level[:t1,t2,...] ...
"""
import os
import random
import sys

import pygame

from testkit import app, screen, tick, Oracle  # noqa: E402
from ca import exercises as ex  # noqa: E402
import quest_test as qt  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
for arg in sys.argv[2:]:
    parts = arg.split(":")
    fam, lv = parts[0], int(parts[1])
    times = [float(x) for x in parts[2].split(",")] if len(parts) > 2 else [3, 8]
    twist = len(parts) > 3
    cog = app.cog
    if twist:                       # pretend the child met this activity before (shows NEW TWIST)
        cog.store.setdefault("met", []).append(fam)
        cog.bandit.store.setdefault(fam, []).extend([0.7])
        cog.store.setdefault("twists_seen", {})[fam] = 0
    e = ex.make(app, {"family": fam, "level": lv}, "game", ex.Ctx(*qt.PLACES[lv % 7]), random.Random(lv))
    app.switch(qt.Host(app, e), fade=False)
    for _ in range(40):
        tick()
    pygame.image.save(screen, os.path.join(out, f"{fam}_L{lv}_intro.png"))
    bot = Oracle(e, 0.9, random.Random(1))
    f = 0
    for t in times:
        while f < t * 60 and not e.finished:
            bot.act()
            tick()
            f += 1
        pygame.image.save(screen, os.path.join(out, f"{fam}_L{lv}_t{int(t)}.png"))
    print("shot", fam, lv)
