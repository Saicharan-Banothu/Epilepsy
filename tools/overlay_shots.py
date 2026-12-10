"""Screenshots: zoomed gameplay HUD, pause menu, stage summary (play bot)."""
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
T.app.settings["view_size"] = "auto"
T.app.is_touch = True
sc = play.PlayScene(T.app, 1, 1, 1)
T.app.switch(sc, fade=False)
T.app.update()
sc.intro_t = 0
sc.read_input = T.make_bot(sc)
for f in range(900):
    T.app.update()
    ov = sc.overlay
    if isinstance(ov, (play.ExerciseOverlay, play.BossOverlay)):
        sc.open_gate(ov.gate)
        ov.close()
    elif isinstance(ov, play.PostcardOverlay):
        if f % 200 == 10:
            T.app.draw()
            pygame.image.save(T.screen, os.path.join(OUT, "postcard.png"))
        ov.done()
    testkit.FAKE[0] += 1000 / 60
T.app.draw()
pygame.image.save(T.screen, os.path.join(OUT, "hud_zoom.png"))
sc.pause()
for _ in range(20):
    T.app.update()
    testkit.FAKE[0] += 1000 / 60
T.app.draw()
pygame.image.save(T.screen, os.path.join(OUT, "pause.png"))
sc.overlay.close()
sc.complete()
for _ in range(90):
    T.app.update()
    testkit.FAKE[0] += 1000 / 60
T.app.draw()
pygame.image.save(T.screen, os.path.join(OUT, "summary.png"))
print("zoom", sc.zoom)
