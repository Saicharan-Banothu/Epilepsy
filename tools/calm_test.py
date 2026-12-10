"""Calm Island test: opens every calm activity from the hub, plays it with taps and drags,
checks that it reacts, that a long enough visit counts as a calm break, and saves screenshots.

    python tools/calm_test.py [shots_dir]
"""
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from testkit import app, screen, tick, frames, TMP  # noqa: E402

import pygame  # noqa: E402

from ca.config import OX, W, H  # noqa: E402
from ca.scenes import wellness, calm  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(TMP, "calm_shots")
os.makedirs(OUT, exist_ok=True)
errors = []


def shot(name):
    pygame.image.save(screen, os.path.join(OUT, name + ".png"))


def ev(kind, x, y, **kw):
    app.handle_event(pygame.event.Event(kind, pos=(x + OX, y), touch=False, **kw))


def tap(x, y, settle=2):
    ev(pygame.MOUSEMOTION, x, y, rel=(0, 0), buttons=(0, 0, 0))
    ev(pygame.MOUSEBUTTONDOWN, x, y, button=1)
    tick()
    ev(pygame.MOUSEBUTTONUP, x, y, button=1)
    tick()
    frames(settle)


def drag(points, steps=6):
    x0, y0 = points[0]
    ev(pygame.MOUSEMOTION, x0, y0, rel=(0, 0), buttons=(0, 0, 0))
    ev(pygame.MOUSEBUTTONDOWN, x0, y0, button=1)
    tick()
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        for i in range(1, steps + 1):
            x, y = ax + (bx - ax) * i / steps, ay + (by - ay) * i / steps
            ev(pygame.MOUSEMOTION, int(x), int(y), rel=(0, 0), buttons=(1, 0, 0))
            tick()
    ev(pygame.MOUSEBUTTONUP, *points[-1], button=1)
    tick()


def go(scene, n=30):
    app.switch(scene, fade=False)
    frames(n)


def step(name, fn):
    try:
        fn()
        print("ok  ", name)
    except Exception:
        errors.append(name)
        print("FAIL", name)
        traceback.print_exc()


def card_center(i):
    return 36 + (i % 4) * 306 + 144, 140 + (i // 4) * 284 + 134


EXPECT = {"sand": "SandGarden", "mandala": "MandalaColours", "harp": "StarHarp", "koi": "KoiPond",
          "clouds": "CloudShapes", "jar": "HappyJar", "breathe": "BreathingScene", "squeeze": "SqueezeScene"}


def t_hub():
    go(wellness.CalmCornerScene(app), 30)
    shot("00_hub")
    for i, row in enumerate(wellness.CALM_ACTIVITIES):
        go(wellness.CalmCornerScene(app), 10)
        tap(*card_center(i), settle=40)
        got = type(app.scene).__name__
        assert got == EXPECT[row[0]], f"card {row[0]} opened {got}"


def t_sand():
    sc = calm.SandGarden(app)
    go(sc, 20)
    before = pygame.image.tobytes(sc.canvas, "RGB")
    drag([(200, 260), (500, 300), (800, 260), (1100, 330)])
    drag([(220, 420), (620, 520), (1000, 430)])
    assert pygame.image.tobytes(sc.canvas, "RGB") != before, "raking left no marks"
    shot("01_sand_raked")
    n = len(sc.stones)
    tap(W - 830 + 120, H - 98 + 40, settle=4)          # Stone
    assert len(sc.stones) == n + 1, "stone button did nothing"
    tines = sc.tines
    tap(W - 570 + 130, H - 98 + 40, settle=4)          # Rake: n
    assert sc.tines != tines, "rake button did nothing"
    drag([(300, 600), (900, 560)])
    shot("01_sand_more")
    tap(W - 290 + 135, H - 98 + 40, settle=20)         # Smooth (fading)
    shot("01_sand_smoothing")
    frames(60)
    assert pygame.image.tobytes(sc.canvas, "RGB") == pygame.image.tobytes(sc.base, "RGB"), "smooth did not reset"


def t_mandala():
    sc = calm.MandalaColours(app)
    go(sc, 20)
    shot("02_mandala_blank")
    cx, cy = sc.center
    for i, (dx, dy) in enumerate(((0, 0), (0, -80), (0, -190), (0, -270), (205, 0))):
        tap(*sc.swatch(i), settle=1)   # pick a colour
        tap(cx + dx, cy + dy, settle=2)
    filled = sum(1 for r in sc.regions if r["col"])
    assert filled >= 10, f"only {filled} regions filled"
    frames(30)
    shot("02_mandala_coloured")
    for r in sc.regions:                               # colour everything -> sparkle, no crash
        if not r["col"]:
            sc._fill(r)
    frames(40)
    shot("02_mandala_done")
    tap(20 + 105, H - 90 + 37, settle=4)               # New
    assert not any(r["col"] for r in sc.regions), "new mandala is not blank"
    tap(20 + 105, H - 172 + 37, settle=4)              # Mirror -> One
    assert not sc.mirror
    tap(cx, cy - 80, settle=2)
    assert sum(1 for r in sc.regions if r["col"]) == 1, "single fill coloured more than one shape"
    shot("02_mandala_new")


def t_harp():
    sc = calm.StarHarp(app)
    go(sc, 20)
    for s in sc.stars[:6]:
        tap(int(s["x"]), int(s["y"]), settle=8)
    assert len(sc.trail) >= 6, f"trail {len(sc.trail)}"
    pts = [(int(s["x"]), int(s["y"])) for s in sc.stars[6:]]
    drag(pts, steps=10)                                # glide across the stars
    assert len(sc.trail) == 10, "gliding did not ring the stars"
    shot("03_harp_played")
    tap(W - 300 + 140, H - 100 + 40, settle=10)        # Play a song
    assert sc.song_i is not None
    frames(60 * 4)
    shot("03_harp_song")
    frames(60 * 6)
    assert sc.song_i is None, "song did not finish"


def t_koi():
    sc = calm.KoiPond(app)
    go(sc, 30)
    for x, y in ((400, 300), (800, 450), (640, 600)):
        tap(x, y, settle=10)
    assert sc.food, "no food appeared"
    shot("04_koi_feeding")
    n0 = len(sc.food)
    frames(60 * 12)
    assert len(sc.food) < n0, "the fish ate nothing in 12 s"
    shot("04_koi_later")


def t_clouds():
    sc = calm.CloudShapes(app)
    go(sc, 30)
    shot("05_clouds")
    c = max(sc.clouds, key=lambda c: min(c["x"], W - c["x"]))
    tap(int(c["x"]), int(c["y"]), settle=2)
    assert c["shape"], "tapping a cloud did not change it"
    frames(90)
    shot("05_clouds_shape")
    frames(60 * 9)
    assert not c["shape"], "the shape did not drift back into a cloud"
    for _ in range(60 * 30):                            # a long drift: clouds keep coming
        tick(draw=False)
    assert len(sc.clouds) == 5


def t_jar():
    sc = calm.HappyJar(app)
    go(sc, 20)
    shot("06_jar_empty")
    done0 = app.save["stats"]["breathing_done"]
    for i in range(4):
        r = (560 + (i % 4) * 172 + 79, 200 + (i // 4) * 220 + 100)
        tap(*r, settle=70)
    assert sc.today_n() == 3, f"jar has {sc.today_n()} today"
    assert app.save["stats"]["breathing_done"] == done0 + 1, "a saved thought did not count as a calm break"
    shot("06_jar_three")


def t_counts():
    """Staying a while counts as a calm break; a quick peek does not."""
    for cls in (calm.SandGarden, calm.StarHarp, calm.KoiPond, calm.CloudShapes, calm.MandalaColours):
        n = app.save["stats"]["breathing_done"]
        sc = cls(app)
        go(sc, 10)
        tap(14 + 85, 12 + 36, settle=40)               # Done right away
        assert type(app.scene).__name__ == "CalmCornerScene", f"{cls.__name__}: Done did not return"
        assert app.save["stats"]["breathing_done"] == n, f"{cls.__name__}: a quick peek counted"
        sc = cls(app)
        go(sc, 10)
        for _ in range(60 * (cls.MIN_S + 1)):
            tick(draw=False)
        tap(14 + 85, 12 + 36, settle=40)
        assert app.save["stats"]["breathing_done"] == n + 1, f"{cls.__name__}: a long visit did not count"


def t_breathe_squeeze():
    go(wellness.CalmCornerScene(app), 10)
    tap(*card_center(6), settle=40)
    sc = app.scene
    assert isinstance(sc, wellness.BreathingScene)
    frames(150)
    shot("07_breathing_in")
    frames(240)
    shot("07_breathing_out")
    for _ in range(60 * 26):
        tick(draw=False)
    frames(40)
    assert type(app.scene).__name__ == "CalmCornerScene", "breathing did not return to Calm Island"
    sq = wellness.SqueezeScene(app)
    go(sq, 90)
    shot("08_squeeze")
    frames(60 * 4)
    shot("08_relax")
    for _ in range(60 * 37):
        tick(draw=False)
    frames(10)
    assert sq.done
    shot("08_squeeze_done")
    for kind in ("lemon", "turtle", "face", "mud"):
        for q in (0, 10):
            assert wellness.pmr_sprite(kind, q).get_width() == 440


for name, fn in (("hub", t_hub), ("sand garden", t_sand), ("mandala", t_mandala), ("star harp", t_harp),
                 ("koi pond", t_koi), ("cloud shapes", t_clouds), ("happy jar", t_jar), ("calm-break counting", t_counts),
                 ("breathing + squeeze", t_breathe_squeeze)):
    step(name, fn)

print("shots:", OUT)
print("ALL PASSED" if not errors else f"FAILED: {errors}")
sys.exit(1 if errors else 0)
