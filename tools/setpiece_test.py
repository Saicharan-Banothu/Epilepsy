"""City set-piece test: for every signature (train ride, cable car, temple steps...) build a real
stage of a city that has it, screenshot the set piece in action, and let the look-ahead bot play
the whole stage (brain challenges auto-pass here; tools/exercise_test.py covers those).

Run:  .venv/Scripts/python.exe tools/setpiece_test.py [screenshot_dir]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT_ARG = sys.argv[1] if len(sys.argv) > 1 else None
sys.argv = [sys.argv[0]] + ([OUT_ARG] if OUT_ARG else [])
import smoke_test as T  # noqa: E402  (headless app + bot)

import pygame  # noqa: E402
from ca.scenes import play  # noqa: E402
from ca.content import places  # noqa: E402
from ca import setpieces  # noqa: E402


def city_for(sig):
    for key, c in places.CITIES.items():
        if c.get("signature") == sig:
            return key
    return None


def run_stage(key, frames=14000):
    c, k, s = key
    T.app.session_mood = "happy"
    sc = play.PlayScene(T.app, c, k, s)
    T.app.switch(sc, fade=False)
    T.app.update()
    sc.intro_t = 0
    sc.read_input = T.make_bot(sc)
    for f in range(frames):
        T.app.update()
        ov = sc.overlay
        if isinstance(ov, (play.ExerciseOverlay, play.BossOverlay)):
            ov.close()
            sc.open_gate(ov.gate)
        elif isinstance(ov, (play.CalmOverlay, play.PauseOverlay)):
            ov.close()
        elif isinstance(ov, play.SummaryOverlay):
            return sc, True, f
    return sc, False, frames


def shoot(key, sig):
    c, k, s = key
    sc = play.PlayScene(T.app, c, k, s)
    T.app.switch(sc, fade=False)
    T.app.update()
    sc.intro_t = 0
    if not sc.level.safe_points:
        return False
    x, y = sc.level.safe_points[0]
    sc.player.place(x, y)
    sc.checkpoint = (x, y)
    sc.cam.snap(sc.player.rect)
    sc.read_input = T.make_bot(sc)
    for f in range(420):
        T.app.update()
        if sc.overlay is not None:
            sc.overlay.close()
        T.app.draw()
        if f in (150, 400):
            pygame.image.save(T.screen, os.path.join(T.OUT, f"set_{sig}_{f}.png"))
    return True


def main():
    results = []
    for sig in setpieces.SIGNATURES:
        key = city_for(sig)
        if key is None:
            print(f"{sig:16s} (no city uses it)")
            continue
        name = places.city(*key)["name"]
        shoot(key, sig)
        sc, done, f = run_stage(key)
        n_sp = len(sc.level.safe_points)
        results.append(done)
        print(f"{sig:16s} {name:18s} set pieces={n_sp}  {'FINISHED' if done else 'stuck x=%d/%d' % (sc.player.rect.x, sc.level.end_x)}"
              f"  falls={sc.m['falls']}  {f / 60:.0f}s")
    print(f"\n{sum(results)}/{len(results)} stages finished; screenshots in {T.OUT}")


if __name__ == "__main__":
    main()
