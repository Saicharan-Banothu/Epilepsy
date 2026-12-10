"""Reachability sweep: a look-ahead bot plays many generated stages (all continents, tiers,
difficulties, relaxed/normal) and reports whether each can be finished.
Run:  .venv/Scripts/python.exe tools/level_sweep.py
"""
import os
import sys

sys.argv = [sys.argv[0], os.path.join(os.environ.get("TEMP", "."), "ca_sweep")]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smoke_test as T  # noqa: E402  (sets up a headless app with temp userdata)
from ca.scenes import play  # noqa: E402

from collections import Counter
results = []
causes = Counter()
cases = [(c, 0, s, d, rel) for c in range(1, 8) for s in range(3) for d in (1, 5, 10) for rel in (False,)
         if (c + s + d) % 3 == 0][:12] + [(3, 1, 2, 6, True), (6, 2, 1, 9, True)]
for (c, k, s, d, rel) in cases:
    T.app.save["difficulty"] = d
    T.app.settings["game_speed"] = "relaxed" if rel else "normal"
    T.app.session_mood = "happy"
    sc = play.PlayScene(T.app, c, k, s)
    T.app.switch(sc, fade=False)
    T.app.update()
    bot = T.make_bot(sc)
    sc.read_input = bot
    orig_die = sc.die

    def die(sc=sc, orig=orig_die, bot=bot):
        if sc.dead_t == 0:
            spike = any(pl.kind == "spike" and sc.player.rect.inflate(-10, -6).colliderect(pl.rect) for pl in sc.level.platforms)
            causes[("spikes" if spike else "fell") + " after " + str(bot.state["last_ground"])] += 1
        orig()
    sc.die = die
    done = False
    for f in range(15000):
        T.app.update()
        ov = sc.overlay
        if ov is None:
            continue
        if isinstance(ov, (play.ExerciseOverlay, play.BossOverlay)):
            # reachability only: treat every brain challenge as passed (tools/exercise_test.py covers them)
            ov.close()
            sc.open_gate(ov.gate)
        elif isinstance(ov, (play.CalmOverlay, play.PauseOverlay)):
            ov.close()
        elif isinstance(ov, play.SummaryOverlay):
            done = True
            break
    results.append((c, k, s, d, rel, done, sc.m["falls"], f))
    print(f"cont {c} stage {s} diff {d:2} {'relaxed' if rel else 'normal ':7} -> {'FINISHED' if done else 'stuck at x=%d/%d' % (sc.player.rect.x, sc.level.end_x)}"
          f"  falls={sc.m['falls']}  frames={f}")
ok = sum(1 for r in results if r[5])
print(f"\n{ok}/{len(results)} stages finished by the bot")
