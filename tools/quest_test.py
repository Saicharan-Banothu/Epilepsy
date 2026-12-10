"""Headless test of the quest activities: every family x every level, with a good and a weak bot.

Run:  .venv/Scripts/python.exe tools/quest_test.py [family ...] [--shots DIR] [--quick]
Checks: no exceptions, the activity finishes, the result dict is complete, scores in [0, 1],
and a weak player still finishes (children are never stuck).
"""
import os
import random
import sys
import time
import traceback

import pygame

from testkit import app, screen, tick, Oracle, TMP  # noqa: E402

from ca.app import Scene  # noqa: E402
from ca import exercises as ex  # noqa: E402
from ca.cognitive import catalog  # noqa: E402

REQUIRED = ["family", "skill", "level", "mode", "score", "passed", "rts", "targets", "hits", "omissions",
            "nontargets", "commissions", "trials", "correct", "lapses", "duration_s", "city"]
PLACES = [(1, 0, 1), (3, 3, 1), (5, 4, 1), (2, 1, 2), (7, 0, 2), (6, 1, 0), (4, 2, 0)]


class Host(Scene):
    def __init__(self, app_, exc):
        super().__init__(app_)
        self.ex = exc

    def update(self):
        self.ex.update()

    def draw(self, surf):
        self.ex.draw(surf)

    def on_event(self, e):
        self.ex.on_event(e)


def run(family, level, p, place, shots=None, max_frames=60 * 300, seed=0, extra_spec=None):
    ctx = ex.Ctx(*place)
    spec = {"family": family, "level": level}
    spec.update(extra_spec or {})
    e = ex.make(app, spec, "game", ctx, random.Random(level * 7 + len(family) + seed))
    app.switch(Host(app, e), fade=False)
    bot = Oracle(e, p, random.Random(seed + level))
    marks = {4: "intro", 60 * 5: "play1", 60 * 14: "play2"}
    for f in range(max_frames):
        bot.act()
        tick()
        if shots and f in marks:
            pygame.image.save(screen, os.path.join(shots, f"{family}_L{level}_{marks[f]}.png"))
        if e.finished:
            break
    return e, f


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    shots = None
    if "--shots" in sys.argv:
        shots = sys.argv[sys.argv.index("--shots") + 1]
        args = [a for a in args if a != shots]
        os.makedirs(shots, exist_ok=True)
    quick = "--quick" in sys.argv
    fams = args or [f for f in catalog.quest_order() if f in ex.CLASSES]
    errors = []
    t0 = time.time()
    for fam in fams:
        levels = (1, 4, 7, 10) if quick else range(1, 11)
        for lv in levels:
            for p in (0.9, 0.35):
                place = PLACES[(lv + len(fam)) % len(PLACES)]
                try:
                    e, f = run(fam, lv, p, place, shots if (shots and p > 0.5 and lv in (1, 5, 9)) else None)
                except Exception:
                    errors.append(f"{fam} L{lv} p{p}: exception\n{traceback.format_exc()}")
                    print("EXC ", fam, lv, p)
                    traceback.print_exc()
                    continue
                r = e.result
                if not e.finished or r is None:
                    errors.append(f"{fam} L{lv} p{p}: did not finish ({f} frames, state {getattr(e, 'state', None)})")
                    print("FAIL", fam, lv, p, "unfinished", e.phase, getattr(e, "state", None))
                    continue
                miss = [k for k in REQUIRED if k not in r]
                if miss or not (0 <= r["score"] <= 1):
                    errors.append(f"{fam} L{lv} p{p}: bad result {miss} score={r.get('score')}")
                print(f"ok   {fam:16s} L{lv:<2d} p={p:.2f} {f / 60:6.1f}s score={r['score']:.2f} "
                      f"passed={r['passed']} trials={r['trials']} correct={r['correct']}")
    print(f"\n{len(errors)} problem(s) in {time.time() - t0:.0f}s")
    for e in errors:
        print(" -", e)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
