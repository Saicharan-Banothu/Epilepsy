"""Headless test of every exercise family at several levels/modes with an "oracle" bot.

Run:  .venv/Scripts/python.exe tools/exercise_test.py [screenshot_dir]
Checks: no exceptions, every exercise finishes, result dicts are complete, scores in [0,1].
"""
import os
import random
import sys
import traceback

import pygame

from testkit import app, screen, tick, Oracle, TMP  # noqa: E402  (sets up the headless game first)

from ca.app import Scene  # noqa: E402
from ca import exercises as ex  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "shots")
os.makedirs(OUT, exist_ok=True)
REQUIRED = ["family", "skill", "level", "mode", "score", "passed", "rts", "targets", "hits", "omissions",
            "nontargets", "commissions", "trials", "correct", "lapses", "duration_s", "city"]


class Host(Scene):
    def __init__(self, app, exc):
        super().__init__(app)
        self.ex = exc

    def update(self):
        self.ex.update()

    def draw(self, surf):
        self.ex.draw(surf)

    def on_event(self, e):
        self.ex.on_event(e)


def run(family, level, mode, place, p=0.85, shots=False, max_frames=60 * 240):
    ctx = ex.Ctx(*place) if place else ex.Ctx()
    e = ex.make(app, {"family": family, "level": level}, mode, ctx, random.Random(level * 7 + len(family)))
    host_scene = Host(app, e)
    app.switch(host_scene, fade=False)
    bot = Oracle(e, p)
    shot_at = {5: "intro", 60 * 6: "play"}
    for f in range(max_frames):
        bot.act()
        tick()
        if shots and f in shot_at:
            pygame.image.save(screen, os.path.join(OUT, f"{family}_L{level}_{mode}_{shot_at[f]}.png"))
        if e.finished:
            break
    return e, f


def main():
    import time
    errors = []
    families = list(ex.CLASSES)
    places = [(1, 0, 0), (3, 3, 1), (5, 4, 1), (2, 1, 2), (7, 0, 2), (6, 1, 0)]
    t0 = time.time()
    combos = []
    for fam in families:
        for lv in (1, 5, 10):
            combos.append((fam, lv, "game", places[(len(fam) + lv) % len(places)], lv == 5))
    for fam in ("lightning", "go_nogo", "memory_path", "spot_it", "switch_sort"):
        combos.append((fam, 5, "assess", None, True))
    for fam, lv, mode, place, shots in combos:
        try:
            e, f = run(fam, lv, mode, place, shots=shots)
            r = e.result
            if not e.finished or r is None:
                errors.append(f"{fam} L{lv} {mode}: did not finish ({f} frames, phase {e.phase})")
                print("FAIL", fam, lv, mode, "unfinished", e.phase, getattr(e, "state", None))
                continue
            miss = [k for k in REQUIRED if k not in r]
            if miss or not (0 <= r["score"] <= 1):
                errors.append(f"{fam} L{lv} {mode}: bad result {miss} score={r.get('score')}")
            extra = {k: r[k] for k in ("span", "s_per_item", "mixed_acc", "median_rt", "commission_rate") if k in r}
            print(f"ok   {fam:15s} L{lv:<2d} {mode:6s} {f / 60:6.1f}s  score={r['score']:.2f} passed={r['passed']} "
                  f"trials={r['trials']} lapses={r['lapses']} {extra}")
        except Exception:
            errors.append(f"{fam} L{lv} {mode}: exception")
            print("FAIL", fam, lv, mode)
            traceback.print_exc()
    print(f"\n{len(combos)} runs, {len(errors)} errors, {time.time() - t0:.0f}s wall")
    for e in errors:
        print("  -", e)
    print("shots:", OUT)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
