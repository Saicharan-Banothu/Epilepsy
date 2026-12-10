"""Every stage of the journey, several random builds each, played by the look-ahead bot
(brain challenges auto-pass). Reports stages the bot cannot finish, with the layout around it.

Run:  .venv/Scripts/python.exe tools/stage_sweep_all.py [builds_per_stage]
"""
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BUILDS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
sys.argv = [sys.argv[0]]
import smoke_test as T  # noqa: E402
from ca.scenes import play  # noqa: E402
from ca.config import WORLDS_DATA  # noqa: E402
from collections import Counter  # noqa: E402

t0 = time.time()
stuck, falls, n = [], Counter(), 0
for c in range(1, 8):
    for k in range(len(WORLDS_DATA[c])):
        for s in range(3):
            for b in range(BUILDS):
                random.seed(c * 1000 + k * 100 + s * 10 + b)
                T.app.session_mood = "happy"
                sc = play.PlayScene(T.app, c, k, s)
                T.app.switch(sc, fade=False)
                T.app.update()
                sc.intro_t = 0
                sc.read_input = T.make_bot(sc)
                best, best_f, done = 0, 0, False
                for f in range(60 * 240):
                    T.app.update()
                    ov = sc.overlay
                    if ov is not None:
                        if isinstance(ov, (play.ExerciseOverlay, play.BossOverlay)):
                            ov.close()
                            sc.open_gate(ov.gate)
                        elif isinstance(ov, (play.CalmOverlay, play.PauseOverlay, play.PostcardOverlay)):
                            ov.close() if hasattr(ov, "close") else None
                            sc.overlay = None
                        elif isinstance(ov, play.SummaryOverlay):
                            done = True
                            break
                    x = sc.player.rect.x
                    if x > best + 40:
                        best, best_f = x, f
                    if f - best_f > 60 * 30:
                        break
                n += 1
                falls[sc.level.style] += sc.m["falls"]
                if not done:
                    p = sc.player
                    hints = [h["move"] for h in sc.level.hints if abs(h["rect"].centerx - p.rect.x) < 500]
                    stuck.append((c, k, s, b, sc.level.style, p.rect.x, sc.level.end_x, hints,
                                  p.ground.kind if p.ground else None, p.climbing, p.swimming, p.crouch))
                    print("STUCK", stuck[-1], flush=True)
print(f"{n} stage builds in {time.time() - t0:.0f}s; falls by style: {dict(falls)}")
print("ALL FINISHED" if not stuck else f"{len(stuck)} STUCK")
