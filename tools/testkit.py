"""Shared headless test harness for the tools/ scripts.

* temporary userdata folder (real progress is never touched), no audio, no speech
* deterministic virtual clock: one app.update() == 1/60 s of pygame.time.get_ticks()
  (exercises measure reaction times with get_ticks, so bots need game time, not wall time)
* input helpers (press / key) and the Oracle bot that plays any exercise family

Import it first:  from testkit import app, screen, tick, press, key, Oracle, FAKE, TMP
"""
import os
import random
import sys
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
if not os.environ.get("CA_CLOUD_CONFIG"):
    os.environ["CA_CLOUD_OFF"] = "1"      # tests never talk to a real (or the developer's test) cloud
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cognitive_adventure"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

import pygame  # noqa: E402

pygame.init()
FAKE = [100000.0]
pygame.time.get_ticks = lambda: int(FAKE[0])

from ca import host  # noqa: E402

TMP = tempfile.mkdtemp(prefix="ca_test_")
host.DATA_DIR = TMP
host.EXPORT_DIR = os.path.join(TMP, "exports")
host.speak = lambda *a, **k: None

from ca.config import W, H, SW, OX  # noqa: E402
from ca.app import App  # noqa: E402
from ca.exercises.base import Exercise  # noqa: E402

screen = pygame.display.set_mode((SW, H))
app = App(screen)
app.settings["voice"] = False


def tick(draw=True):
    """One game frame: update, advance the virtual clock, optionally draw."""
    app.update()
    FAKE[0] += 1000.0 / 60
    if draw:
        app.draw()


def frames(n=30, draw=True):
    for _ in range(n):
        tick(draw)


def press(x, y, settle=0):
    """A tap: the UI registers presses while drawing, so draw between down and up.
    (x, y) are stage coordinates (the 1280x720 layout); wide test screens (CA_SCREEN_W) shift them."""
    x += OX
    app.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(x, y), rel=(0, 0), buttons=(0, 0, 0), touch=False))
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1, touch=False))
    app.draw()
    app.handle_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(x, y), button=1, touch=False))
    app.draw()
    frames(settle)


def key(k):
    app.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="", scancode=0))
    app.handle_event(pygame.event.Event(pygame.KEYUP, key=k, mod=0, unicode="", scancode=0))


class Oracle:
    """Plays an exercise correctly with probability p per trial, with human-like delays (330-700 ms)."""

    def __init__(self, e, p=0.85, rng=None):
        self.e, self.p, self.rng = e, p, rng or random.Random(3)
        self.wait = 0
        self.done_trial = None
        self.ok = True
        self.delay = 400

    def act(self):
        e = self.e
        if e.phase == "intro":
            if not e.short_intro:
                key(pygame.K_RETURN)
            return
        if e.phase != "play" or e.paused > 0:
            return
        if self.wait > 0:
            self.wait -= 1
            return
        f = e.family
        tid = (getattr(e, "i", None), getattr(e, "trial", None), getattr(e, "state", None),
               getattr(e, "round", None), getattr(e, "q", None))
        if tid != self.done_trial:
            self.done_trial = tid
            self.ok = self.rng.random() < self.p
            self.delay = self.rng.randint(330, 700)
        ok = self.ok
        if type(e).bot is not Exercise.bot:          # quests carry their own test player
            act = e.bot(ok, self.rng)
            if act:
                kind, arg, wait = act
                if kind == "press":
                    press(int(arg[0]), int(arg[1]))
                else:
                    key(arg)
                self.wait = wait
            return
        if f == "lightning":
            if e.state == "go" and e.on_ms is not None and e.now - e.on_ms > self.delay:
                key(pygame.K_SPACE)
                self.wait = 10
            elif e.state == "wait" and self.rng.random() < 0.002:
                key(pygame.K_SPACE)   # occasional false start
        elif f == "go_nogo":
            if e.state == "stim" and e.on_ms is not None and not e.resp and e.now - e.on_ms > self.delay:
                if e.seq[e.i] or not ok:
                    key(pygame.K_SPACE)
        elif f == "focus_watch":
            if e.state == "stim" and e.on_ms is not None and not e.resp and e.now - e.on_ms > 420:
                is_t = e.seq[e.i][1]
                if (is_t and ok) or (not is_t and not ok and self.rng.random() < 0.3):
                    key(pygame.K_SPACE)
        elif f == "spot_it":
            if e.state == "search" and e.board_ms is not None:
                left = [it for it in e.items if it["t"] and not it["found"]]
                tgt = left[0] if (ok and left) else self.rng.choice(e.items)
                press(int(tgt["x"]), int(tgt["y"]))
                self.wait = 25
        elif f == "quick_match":
            if e.state == "show" and e.on_ms is not None and e.now - e.on_ms > 300:
                i = e.answer if ok else (e.answer + 1) % len(e.opts)
                press(*e._rects()[i].center)
                self.wait = 6
        elif f == "memory_path":
            if e.state == "recall":
                n = len(e.inp)
                tile = e.seq[n] if ok or n == 0 else (e.seq[n] + 1) % 9
                x, y = e.tiles[tile]
                press(int(x), int(y))
                self.wait = 14
        elif f == "sound_sequence":
            if e.state == "recall":
                n = len(e.inp)
                s = e.seq[n] if ok else (e.seq[n] + 1) % e.n_sym
                press(*e._rects()[s].center)
                self.wait = 14
        elif f == "n_back":
            if e.state == "show" and e.i >= e.N and e.on_ms is not None and e.now - e.on_ms > 500:
                same = e._is_match(e.i)
                key(pygame.K_LEFT if (same == ok) else pygame.K_RIGHT)
        elif f == "switch_sort":
            if e.state == "show" and e.on_ms is not None and e.now - e.on_ms > 500:
                tgt = e._target(e.trials[e.i])
                side = tgt if ok else 1 - tgt
                key(pygame.K_LEFT if side == 0 else pygame.K_RIGHT)
        elif f in ("culture_quest", "math_trail", "feelings"):
            if e.state == "ask" and e.ask_ms is not None and e.now - e.ask_ms > 600:
                it = e.item
                i = it.correct if ok else (it.correct + 1) % len(it.options)
                key(pygame.K_1 + i)
