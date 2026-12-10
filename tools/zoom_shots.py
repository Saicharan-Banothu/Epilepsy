"""Gameplay screenshots at different 'Game view size' settings (the play bot walks the stage).

Run: .venv/Scripts/python.exe tools/zoom_shots.py OUTDIR
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
sys.argv = [sys.argv[0]]
import smoke_test as T  # noqa: E402
import testkit  # noqa: E402

import pygame  # noqa: E402
from ca.scenes import play  # noqa: E402

os.makedirs(OUT, exist_ok=True)
for view in ("normal", "bigger"):
    T.app.settings["view_size"] = view
    for key in ((1, 0, 1), (1, 0, 0), (2, 3, 1)):
        c, k, s = key
        T.app.session_mood = "happy"
        sc = play.PlayScene(T.app, c, k, s)
        T.app.switch(sc, fade=False)
        T.app.update()
        sc.intro_t = 0
        sc.read_input = T.make_bot(sc)
        shot = 0
        for f in range(2400):
            T.app.update()
            ov = sc.overlay
            if isinstance(ov, (play.ExerciseOverlay, play.BossOverlay, play.PostcardOverlay)):
                if isinstance(ov, play.ExerciseOverlay) or isinstance(ov, play.BossOverlay):
                    sc.open_gate(ov.gate)
                ov.close()
            testkit.FAKE[0] += 1000 / 60
            if f in (240, 900, 1700):
                T.app.draw()
                pygame.image.save(T.screen, os.path.join(OUT, f"{view}_{c}{k}{s}_{shot}.png"))
                shot += 1
        print(view, key, "zoom", sc.zoom, "player x", sc.player.rect.x)
print("done")
