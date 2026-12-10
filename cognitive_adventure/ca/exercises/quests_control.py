"""Self-control quests ("stop and think").

SunMoon     - Sun & Moon Swap: Day-Night Stroop (Gerstadt, Hong & Diamond 1994) - tap MOON for a sun
              card and SUN for a moon card; later the card's border says whether to answer the same or
              the opposite (rule switching under conflict).
SignalStop  - Signal Stop: stop-signal task. Tap GO when the light turns green; if it turns red a
              moment later, hold back. The stop delay adapts (staircase) so it is always just possible;
              from level 6 a blue light means 'keep going' (selective stopping).
GuideSays   - Guide Says: 'Simon says' - only act when the command starts with the guide's name;
              later with colours, 'everything except...' and commands that vanish quickly.

Errors are soft (no buzzers, no red flashes); the child always continues.
"""
import math

import pygame

from .. import gfx
from ..art import things
from ..config import W, WHITE, INK, INK_SOFT, GREEN
from .base import Exercise, DT
from . import scenery


def _median(v):
    s = sorted(v)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


# ============================================================================= Sun & Moon Swap
def _sky_deco(s):
    w, h = s.get_size()
    for i in range(0, w, 3):
        pass
    gfx.glow(s, (w * 0.18, 150), 160, (255, 220, 140), 0.6)
    for x in range(0, w, 160):
        gfx.aacircle(s, (255, 255, 255), (x + 60, 640 + 14 * math.sin(x)), 60)
    for x in range(40, w, 90):
        gfx.aacircle(s, (240, 240, 255), (x, 700), 70)


class SunMoon(Exercise):
    family = "sun_moon"
    show_guide = True
    TWISTS = {4: "The reminder will hide after a few cards - keep the rule in your head!",
              6: "Watch the border! GREEN means tap the SAME picture, PURPLE means tap the OPPOSITE!",
              8: "Faster now - stop, think, then tap!"}

    def setup(self):
        lv = self.level
        self.n = 10 + lv
        self.mixed = lv >= 6
        self.reminder_cards = 99 if lv <= 3 else 3
        self.limit_ms = None if lv <= 5 else (3200 if lv <= 7 else 2300)
        rng = self.rng
        cards = []
        for i in range(self.n):
            pic = rng.choice(("sun", "moon"))
            rule = "opp" if not self.mixed else ("same" if rng.random() < 0.4 else "opp")
            cards.append({"pic": pic, "rule": rule})
        self.cards = cards
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.on_ms = None
        self.fb = None
        self.switch_rts, self.stay_rts = [], []
        self.miss_run = 0

    def backdrop(self):
        return scenery.gradient_scene(("sunmoon",), (120, 170, 250), (200, 220, 255), _sky_deco)

    def instructions(self):
        if self.mixed:
            return "GREEN border: tap the SAME picture.  PURPLE border: tap the OPPOSITE!"
        return "Opposite day! See a SUN - tap MOON. See a MOON - tap SUN!"

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        self.state = "gap"
        self.st = 0.0
        self.on_ms = None
        self.fb = None

    def _want(self, card):
        if card["rule"] == "same":
            return card["pic"]
        return "moon" if card["pic"] == "sun" else "sun"

    def step(self):
        self.st += DT
        if self.state == "gap" and self.st >= 0.5:
            self.state = "card"
            self.st = 0.0
        elif self.state == "card" and self.limit_ms and self.on_ms is not None and self.now - self.on_ms > self.limit_ms:
            self.r["omissions"] += 1
            self.r["trials"] += 1
            self.fb = ("slow", self.t)
            self.miss_run += 1
            if self.miss_run >= 2:
                self.miss_run = 0
                self.lapse(self.limit_ms)
            self.state = "fb"
            self.st = 0.0
        elif self.state == "card" and not self.limit_ms and self.on_ms is not None and self.now - self.on_ms > 15000:
            self.on_ms = self.now
            self.lapse(15000)
        elif self.state == "fb" and self.st >= 0.7:
            self._next()

    def _buttons(self):
        return {"sun": pygame.Rect(W // 2 - 380, 520, 340, 150), "moon": pygame.Rect(W // 2 + 40, 520, 340, 150)}

    def _answer(self, pic):
        if self.state != "card" or self.on_ms is None:
            return
        card = self.cards[self.i]
        rt = self.now - self.on_ms
        ok = pic == self._want(card)
        self.r["trials"] += 1
        self.r["rts"].append(rt)
        self.miss_run = 0
        if self.mixed and self.i > 0:
            (self.switch_rts if card["rule"] != self.cards[self.i - 1]["rule"] else self.stay_rts).append(rt if ok else None)
        if ok:
            self.r["correct"] += 1
            self.r["hits"] += 1
            self.app.audio.play("coin", 0.7)
            self.fb = ("ok", self.t)
        else:
            self.r["commissions"] += 1
            self.app.audio.play("denied", 0.4)
            self.fb = ("no", self.t)
        self.state = "fb"
        self.st = 0.0

    def on_key(self, key):
        if key in (pygame.K_LEFT, pygame.K_1):
            self._answer("sun")
        elif key in (pygame.K_RIGHT, pygame.K_2):
            self._answer("moon")

    def on_press(self, pos):
        for pic, r in self._buttons().items():
            if r.collidepoint(pos):
                self._answer(pic)

    def _score(self):
        acc = self.r["correct"] / max(1, self.n)
        med = _median(self.r["rts"])
        speed = gfx.clamp((2600 - (med or 2600)) / 1800, 0, 1)
        sw = [x for x in self.switch_rts if x]
        st = [x for x in self.stay_rts if x]
        cost = int(_median(sw) - _median(st)) if sw and st else None
        self.r["targets"] = self.n
        self.finish(acc * (0.85 + 0.15 * speed), True, median_rt=int(med) if med else None, switch_cost_ms=cost)

    def outro_detail(self):
        return f"{self.r['correct']} of {self.n} cards right. Great stop-and-think!"

    def draw_play(self, surf):
        ui = self.app.ui
        if self.state in ("card", "fb") and 0 <= self.i < self.n and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            card = self.cards[self.i]
            k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1.0, (self.now - self.on_ms) / 220))
            r = pygame.Rect(0, 0, int(300 * k), int(300 * k))
            r.center = (W // 2, 300)
            if r.w > 20:
                edge = (80, 190, 110) if card["rule"] == "same" else (160, 100, 230)
                gfx.panel(surf, r, (255, 255, 255), 34, edge if self.mixed else (240, 200, 90), 12 if self.mixed else 6)
                if k > 0.9:
                    things.draw(surf, card["pic"], r.center, 220)
                    if self.mixed:
                        lab = "SAME" if card["rule"] == "same" else "OPPOSITE"
                        scenery.chip(surf, lab, (r.centerx, r.bottom + 4), edge, 26)
        if self.fb and self.t - self.fb[1] < 0.7:
            txt, col = {"ok": ("Yes!", (60, 170, 100)), "no": ("Oops - think opposite!", (130, 120, 200)),
                        "slow": ("Next one!", (130, 120, 200))}[self.fb[0]]
            if self.fb[0] == "no" and self.mixed and self.i < self.n and self.cards[self.i]["rule"] == "same":
                txt = "Oops - green means same!"
            gfx.text(surf, txt, 36, WHITE, (W // 2, 112), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)
        for pic, r in self._buttons().items():
            held = ui.held(r) and self.state == "card"
            rr = r.move(0, 5 if held else 0)
            gfx.panel(surf, rr, (255, 255, 255), 32, (90, 120, 210), 6)
            things.draw(surf, pic, (rr.x + 90, rr.centery), 110)
            gfx.text(surf, pic.upper(), 44, INK, (rr.x + 160, rr.centery), "midleft", "title")
        if not self.mixed and self.i < self.reminder_cards:
            gfx.text(surf, "sun card -> tap MOON     moon card -> tap SUN", 28, INK, (W // 2, 488), "center", "title")

    def draw_example(self, surf, r):
        things.draw(surf, "sun", (r.x + r.w * 0.25, r.centery - 8), 90)
        gfx.icon(surf, "next", (r.centerx, r.centery - 8), 34, INK_SOFT)
        things.draw(surf, "moon", (r.x + r.w * 0.75, r.centery - 8), 90)
        gfx.text(surf, "card", 26, INK_SOFT, (int(r.x + r.w * 0.25), r.bottom - 20), "center", "title")
        gfx.text(surf, "you tap", 26, (40, 150, 84), (int(r.x + r.w * 0.75), r.bottom - 20), "center", "title")

    def bot(self, ok, rng):
        if self.state != "card" or self.on_ms is None or self.now - self.on_ms < 650:
            return None
        want = self._want(self.cards[self.i])
        if not ok:
            want = "moon" if want == "sun" else "sun"
        return ("key", pygame.K_LEFT if want == "sun" else pygame.K_RIGHT, 6)


# ============================================================================= Signal Stop
def _station_deco(s):
    w, h = s.get_size()
    for x in range(0, w, 220):
        r = pygame.Rect(x + 20, 200, 180, 200)
        pygame.draw.rect(s, (230, 220, 200), r, border_radius=10)
        for wy in (230, 300):
            for wx in (x + 40, x + 120):
                pygame.draw.rect(s, (140, 170, 220), (wx, wy, 50, 44), border_radius=6)
    pygame.draw.rect(s, (200, 196, 190), (0, 400, w, 70))
    pygame.draw.rect(s, (160, 156, 150), (0, 470, w, 12))
    pygame.draw.rect(s, (110, 100, 96), (0, 560, w, 60))
    for x in range(0, w, 48):
        pygame.draw.rect(s, (140, 110, 80), (x, 548, 30, 84), border_radius=4)
    for y in (566, 600):
        pygame.draw.rect(s, (190, 196, 210), (0, y, w, 8))


def draw_train(surf, x, y, col, t=0.0):
    """A friendly little train (front at x, wheels on y)."""
    body = pygame.Rect(x - 300, y - 150, 300, 120)
    pygame.draw.rect(surf, (60, 50, 70), body.inflate(8, 8), border_radius=26)
    pygame.draw.rect(surf, col, body, border_radius=24)
    pygame.draw.rect(surf, gfx.lighter(col, 0.3), (body.x + 10, body.y + 10, body.w - 20, 22), border_radius=12)
    for wx in (body.x + 30, body.x + 120, body.x + 210):
        pygame.draw.rect(surf, (200, 230, 255), (wx, body.y + 44, 60, 44), border_radius=10)
    pygame.draw.rect(surf, (250, 210, 70), (body.right - 40, body.y + 60, 24, 24), border_radius=6)
    for wx in (body.x + 50, body.x + 150, body.x + 250):
        gfx.aacircle(surf, (60, 50, 70), (wx, y - 22), 24)
        gfx.aacircle(surf, (150, 150, 170), (wx, y - 22), 12)
        a = t * 8
        pygame.draw.line(surf, (60, 50, 70), (wx, y - 22), (wx + 12 * math.cos(a), y - 22 + 12 * math.sin(a)), 3)


class SignalStop(Exercise):
    family = "signal_stop"
    show_guide = False
    TWISTS = {4: "Red lights come more often now - be ready to stop!",
              6: "A BLUE light may come on. Blue means keep going - only RED means stop!"}

    def setup(self):
        lv = self.level
        self.n = 14 + lv // 2 * 2
        p_stop = 0.22 if lv <= 3 else (0.3 if lv <= 7 else 0.34)
        self.blue = lv >= 6
        self.window = max(1100, 1900 - 70 * lv)
        n_stop = max(3, round(self.n * p_stop))
        n_blue = max(2, round(self.n * 0.15)) if self.blue else 0
        kinds = ["stop"] * n_stop + ["blue"] * n_blue + ["go"] * (self.n - n_stop - n_blue)
        rng = self.rng
        for _ in range(100):
            rng.shuffle(kinds)
            if kinds[0] == "go" and kinds[1] == "go" and "stopstop" not in "".join(k[:4] for k in kinds):
                break
        self.kinds = kinds
        self.ssd = 250
        self.ssds = []
        self.i = -1
        self.state = "ready"
        self.st = 0.0
        self.wait = 1.0
        self.go_ms = None
        self.sig = "amber"       # amber / green / red / blue
        self.resp = False
        self.outcome = None
        self.go_rts = []
        self.stop_ok = 0
        self.stop_n = 0
        self.train_x = W // 2 + 160
        self.leave_t = 0.0
        self.miss_run = 0
        self.col = self.ctx.accent

    def backdrop(self):
        return scenery.gradient_scene(("station",), (150, 200, 250), (230, 240, 255), _station_deco)

    def instructions(self):
        s = "When the light turns GREEN, tap GO fast! If it turns RED, stop - don't tap!"
        if self.blue:
            s += " Blue means keep going."
        return s

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        self.state = "ready"
        self.st = 0.0
        self.wait = self.rng.uniform(0.8, 1.6)
        self.sig = "amber"
        self.go_ms = None
        self.resp = False
        self.outcome = None
        self.train_x = W // 2 + 160
        self.leave_t = 0.0

    def step(self):
        self.st += DT
        kind = self.kinds[self.i] if 0 <= self.i < self.n else "go"
        if self.state == "ready" and self.st >= self.wait:
            self.state = "go"
            self.sig = "green"
            self.st = 0.0
            self.go_ms = self.now
        elif self.state == "go":
            el = self.now - self.go_ms
            if kind == "stop" and self.sig == "green" and el >= self.ssd:
                self.sig = "red"
            elif kind == "blue" and self.sig == "green" and el >= self.ssd:
                self.sig = "blue"
            if kind == "stop" and self.sig == "red" and el >= self.ssd + 1200:
                self._result("stopped")
            elif kind != "stop" and el >= self.window:
                self._result("miss")
        elif self.state == "leave":
            self.leave_t += DT
            self.train_x += 18 * min(1.0, self.leave_t * 2)
            if self.leave_t >= 0.9:
                self._next()
        elif self.state == "fb" and self.st >= 0.9:
            self._next()

    def _result(self, what):
        self.r["trials"] += 1
        if what == "stopped":
            self.stop_n += 1
            self.stop_ok += 1
            self.r["correct"] += 1
            self.ssds.append(self.ssd)
            self.ssd = min(900, self.ssd + 50)
            self.outcome = "Great stop!"
            self.app.audio.play("correct", 0.6)
            self.state = "fb"
        elif what == "miss":
            self.r["omissions"] += 1
            self.miss_run += 1
            if self.miss_run >= 2:
                self.miss_run = 0
                self.lapse(self.window)
            self.outcome = "The train waited for you!"
            self.state = "fb"
        self.st = 0.0

    def press_go(self):
        if self.state == "ready":
            self.r["false_starts"] += 1
            self.outcome = "Wait for green!"
            self.app.audio.play("denied", 0.35)
            return
        if self.state != "go" or self.resp:
            return
        self.resp = True
        self.miss_run = 0
        kind = self.kinds[self.i]
        rt = self.now - self.go_ms
        self.r["trials"] += 1
        if kind == "stop" and self.sig == "red":
            self.stop_n += 1
            self.r["commissions"] += 1
            self.ssds.append(self.ssd)
            self.ssd = max(50, self.ssd - 50)
            self.outcome = "Oops - red means stop!"
            self.app.audio.play("denied", 0.4)
            self.state = "fb"
            self.st = 0.0
            return
        if kind == "stop":            # tapped before the red came: a normal go response
            self.stop_n += 1
            self.ssds.append(self.ssd)
            self.ssd = max(50, self.ssd - 50)
        self.go_rts.append(rt)
        self.r["rts"].append(rt)
        self.r["hits"] += 1
        self.r["correct"] += 1 if kind != "stop" else 0
        self.outcome = "Toot toot!"
        self.app.audio.play("coin", 0.7)
        self.state = "leave"
        self.leave_t = 0.0

    def _btn(self):
        return pygame.Rect(W - 330, 560, 280, 130)

    def on_key(self, key):
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP):
            self.press_go()

    def on_press(self, pos):
        if self._btn().collidepoint(pos) or pos[1] > 150:
            self.press_go()

    def _score(self):
        n_go = sum(1 for k in self.kinds if k != "stop")
        go_acc = len(self.go_rts) / max(1, n_go)
        stop_rate = self.stop_ok / max(1, self.stop_n)
        mean_go = sum(self.go_rts) / len(self.go_rts) if self.go_rts else None
        mean_ssd = sum(self.ssds) / len(self.ssds) if self.ssds else None
        ssrt = int(mean_go - mean_ssd) if (mean_go and mean_ssd is not None) else None
        score = 0.55 * go_acc + 0.45 * min(1.0, stop_rate / 0.55)
        self.r["targets"] = n_go
        self.r["nontargets"] = self.stop_n
        self.finish(score, True, stop_rate=round(stop_rate, 3), ssrt_ms=ssrt,
                    mean_go_ms=int(mean_go) if mean_go else None)

    def outro_detail(self):
        return f"{len(self.go_rts)} trains sent and {self.stop_ok} great stops!"

    def draw_play(self, surf):
        # signal post
        px, py = 250, 170
        pygame.draw.rect(surf, (70, 70, 86), (px - 10, py + 150, 20, 380), border_radius=6)
        box = pygame.Rect(px - 64, py - 20, 128, 196)
        pygame.draw.rect(surf, (50, 50, 66), box, border_radius=26)
        lights = {"red": (px, py + 30), "green": (px, py + 120)}
        cols = {"red": (240, 80, 80), "green": (70, 210, 110), "blue": (80, 150, 250)}
        for name, c in lights.items():
            gfx.aacircle(surf, (30, 30, 40), c, 38)
            on = self.sig == name or (name == "green" and self.sig == "blue")
            if on:
                col = cols["blue"] if (name == "green" and self.sig == "blue") else cols[name]
                gfx.glow(surf, c, 80, gfx.darker(col, 0.6), 0.8)
                gfx.aacircle(surf, col, c, 34)
                gfx.aacircle(surf, gfx.lighter(col, 0.5), (c[0] - 10, c[1] - 10), 9)
            else:
                gfx.aacircle(surf, (70, 70, 84), c, 34)
        if self.sig == "amber":
            gfx.text(surf, "Ready...", 34, INK, (px, py - 50), "center", "title")
        draw_train(surf, self.train_x + 180, 560, self.col, self.leave_t)
        b = self._btn()
        held = self.app.ui.held(b) and self.state == "go"
        rr = b.move(0, 5 if held else 0)
        gfx.panel(surf, rr, (70, 200, 110), 40, (40, 140, 80), 6)
        gfx.text(surf, "GO!", 60, WHITE, rr.center, "center", "title", shadow=(30, 90, 50))
        if self.outcome:
            col = (60, 170, 100) if self.outcome in ("Great stop!", "Toot toot!") else (130, 120, 200)
            gfx.text(surf, self.outcome, 38, WHITE, (W // 2 + 120, 180), "center", "title", shadow=gfx.darker(col, 0.5),
                     outline=2)

    def draw_example(self, surf, r):
        for x, col, lab, lc in ((r.x + r.w * 0.27, (70, 210, 110), "TAP!", (40, 150, 84)),
                                (r.x + r.w * 0.73, (240, 80, 80), "STOP", (190, 80, 90))):
            gfx.aacircle(surf, (50, 50, 66), (int(x), r.centery - 10), 46)
            gfx.aacircle(surf, col, (int(x), r.centery - 10), 38)
            gfx.text(surf, lab, 28, lc, (int(x), r.bottom - 20), "center", "title")

    def bot(self, ok, rng):
        if self.state != "go" or self.resp or self.go_ms is None:
            return None
        el = self.now - self.go_ms
        kind = self.kinds[self.i]
        if kind == "stop":
            if not ok and self.sig == "red" and el > self.ssd + 150:
                return ("key", pygame.K_SPACE, 10)
            if ok and el > 380 and self.sig == "green" and rng.random() < 0.03:
                return ("key", pygame.K_SPACE, 10)       # sometimes too quick for the red light
            return None
        if el > 420:
            return ("key", pygame.K_SPACE, 10)
        return None


# ============================================================================= Guide Says
TARGET_SETS = [("star", "moon", "sun", "flower"), ("apple", "banana", "orange", "grapes"),
               ("ball", "kite", "balloon", "drum"), ("hat", "cap", "boot", "sock")]
TINTS = {"red": (240, 96, 96), "blue": (80, 140, 240), "green": (90, 196, 110), "yellow": (250, 204, 60)}


class GuideSays(Exercise):
    family = "guide_says"
    show_guide = False
    TWISTS = {4: "Now listen for the COLOUR too - which circle should you tap?",
              6: "New command: 'tap everything EXCEPT...' - tap all the others!",
              8: "The words disappear quickly now - listen and remember!"}

    def setup(self):
        lv = self.level
        self.n = 8 + lv // 2
        self.colors = lv >= 4
        self.except_cmds = lv >= 6
        self.vanish = lv >= 8
        self.window = 4200 if lv <= 5 else 3600
        rng = self.rng
        self.set = list(rng.choice(TARGET_SETS))
        n_targets = 3 if lv <= 3 else 4
        self.targets = []
        names = self.set[:n_targets]
        cols = list(TINTS)
        rng.shuffle(cols)
        for j, nm in enumerate(names):
            self.targets.append({"name": nm, "col": cols[j % len(cols)]})
        if self.colors:                         # two of the same picture in different colours
            self.targets[-1]["name"] = self.targets[0]["name"]
        self.cmds = []
        for i in range(self.n):
            says = i < 2 or rng.random() > 0.28
            kind = "single"
            if self.except_cmds and rng.random() < 0.3:
                kind = "except"
            t = rng.randrange(len(self.targets))
            self.cmds.append({"says": says, "kind": kind, "t": t})
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.cmd_ms = None
        self.tapped = []
        self.fb = None
        self.nogo_ok = 0
        self.nogo_n = 0
        self.guide_tag = self.ctx.guide_name

    def backdrop(self):
        def deco(s):
            w, h = s.get_size()
            for x in range(-40, w, 120):
                pygame.draw.polygon(s, (110, 70, 160), [(x, 0), (x + 60, 0), (x + 30, 120)])
            pygame.draw.rect(s, (120, 80, 60), (0, 600, w, 120))
            pygame.draw.rect(s, (150, 100, 70), (0, 600, w, 14))
        return scenery.gradient_scene(("stage",), (70, 50, 120), (160, 110, 190), deco)

    def _target_label(self, t):
        tg = self.targets[t]
        name = things.label(tg["name"])
        if self.colors and sum(1 for x in self.targets if x["name"] == tg["name"]) > 1:
            return f"{tg['col']} {name}"
        return name

    def cmd_text(self, c):
        lab = self._target_label(c["t"])
        body = f"tap everything EXCEPT the {lab}!" if c["kind"] == "except" else f"tap the {lab}!"
        if c["says"]:
            return f"{self.guide_tag} says: {body}"
        return body[0].upper() + body[1:]

    def instructions(self):
        return f"Only do it when you hear '{self.guide_tag} says'! If not, don't tap anything - just wait."

    def current_prompt(self):
        if self.state in ("cmd",) and 0 <= self.i < self.n:
            return self.cmd_text(self.cmds[self.i])
        return self.instructions()

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        self.state = "gap"
        self.st = 0.0
        self.tapped = []
        self.fb = None
        self.cmd_ms = None

    def _needed(self, c):
        if c["kind"] == "except":
            return [j for j in range(len(self.targets)) if j != c["t"]]
        return [c["t"]]

    def step(self):
        self.st += DT
        if self.state == "gap" and self.st >= 0.6:
            self.state = "cmd"
            self.st = 0.0
            self.cmd_ms = self.now
            self.speak(self.cmd_text(self.cmds[self.i]))
        elif self.state == "cmd":
            c = self.cmds[self.i]
            el = self.now - self.cmd_ms
            if not c["says"] and el > 3000:
                self.nogo_n += 1
                self.nogo_ok += 1
                self.r["correct"] += 1
                self.r["trials"] += 1
                self.fb = ("Well waited!", True)
                self.app.audio.play("correct", 0.5)
                self.state = "fb"
                self.st = 0.0
            elif c["says"] and el > self.window + 1500 * (c["kind"] == "except"):
                self.r["trials"] += 1
                self.r["omissions"] += 1
                self.fb = ("Let's try the next one!", False)
                self.state = "fb"
                self.st = 0.0
        elif self.state == "fb" and self.st >= 1.0:
            self._next()

    def _rects(self):
        n = len(self.targets)
        bw, gap = 210, 34
        x0 = W // 2 - (n * bw + (n - 1) * gap) // 2
        return [pygame.Rect(x0 + j * (bw + gap), 420, bw, 210) for j in range(n)]

    def on_press(self, pos):
        if self.state != "cmd":
            return
        for j, r in enumerate(self._rects()):
            if r.collidepoint(pos):
                self._tap(j)
                return

    def on_key(self, key):
        if self.state == "cmd" and pygame.K_1 <= key <= pygame.K_4:
            j = key - pygame.K_1
            if j < len(self.targets):
                self._tap(j)

    def _tap(self, j):
        if j in self.tapped:
            return
        c = self.cmds[self.i]
        rt = self.now - self.cmd_ms
        if not c["says"]:
            self.nogo_n += 1
            self.r["commissions"] += 1
            self.r["trials"] += 1
            self.fb = (f"Oops - {self.guide_tag} didn't say!", False)
            self.app.audio.play("denied", 0.4)
            self.state = "fb"
            self.st = 0.0
            return
        need = self._needed(c)
        if j not in need:
            self.r["trials"] += 1
            self.r["commissions"] += 1
            self.fb = ("Not that one!", False)
            self.app.audio.play("denied", 0.4)
            self.state = "fb"
            self.st = 0.0
            return
        self.tapped.append(j)
        self.app.audio.play("pop", 0.6)
        if all(x in self.tapped for x in need):
            self.r["trials"] += 1
            self.r["correct"] += 1
            self.r["hits"] += 1
            self.r["rts"].append(rt)
            self.fb = ("Yes!", True)
            self.app.audio.play("correct", 0.6)
            self.state = "fb"
            self.st = 0.0

    def _score(self):
        acc = self.r["correct"] / max(1, self.n)
        self.r["targets"] = self.n - self.nogo_n
        self.r["nontargets"] = self.nogo_n
        self.finish(acc, True, nogo_waits=self.nogo_ok, nogo_trials=self.nogo_n)

    def outro_detail(self):
        return f"{self.r['correct']} of {self.n} right - and {self.nogo_ok} great waits!"

    def draw_play(self, surf):
        # guide on a little stage
        spr = scenery.critter(self.ctx.guide, 170, "happy" if (self.fb and self.fb[1]) else "awake")
        surf.blit(spr, spr.get_rect(midbottom=(150, 400)))
        if self.state in ("cmd", "fb") and 0 <= self.i < self.n:
            c = self.cmds[self.i]
            show = not (self.vanish and self.state == "cmd" and self.now - self.cmd_ms > 2200)
            bubble = pygame.Rect(260, 120, W - 320, 130)
            gfx.panel(surf, bubble, (255, 255, 255), 34, (170, 120, 230), 5)
            pygame.draw.polygon(surf, (255, 255, 255), [(bubble.x + 4, bubble.y + 60), (bubble.x - 30, bubble.y + 96),
                                                        (bubble.x + 4, bubble.y + 90)])
            if show:
                txt = self.cmd_text(c)
                size = gfx.fit_size(txt, 40, bubble.w - 60, "title", 26)
                if c["says"]:
                    pre = f"{self.guide_tag} says:"
                    rest = txt[len(pre):].strip()
                    w1 = gfx.measure(pre + " ", size, "title")
                    total = w1 + gfx.measure(rest, size, "title")
                    x0 = bubble.centerx - total // 2
                    gfx.text(surf, pre, size, (150, 80, 220), (x0, bubble.centery), "midleft", "title")
                    gfx.text(surf, rest, size, INK, (x0 + w1, bubble.centery), "midleft", "title")
                else:
                    gfx.text(surf, txt, size, INK, bubble.center, "center", "title")
            else:
                gfx.icon(surf, "speaker", bubble.center, 54, (170, 120, 230))
        ui = self.app.ui
        for j, (tg, r) in enumerate(zip(self.targets, self._rects())):
            held = ui.held(r) and self.state == "cmd"
            rr = r.move(0, 5 if held else 0)
            col = TINTS[tg["col"]]
            done = j in self.tapped
            gfx.panel(surf, rr, (255, 255, 255), 36, col, 8 if not done else 12)
            gfx.aacircle(surf, gfx.lighter(col, 0.65), rr.center, 84)
            things.draw(surf, tg["name"], rr.center, 140)
            if done:
                gfx.icon(surf, "check", (rr.right - 30, rr.y + 30), 40, GREEN)
        if self.fb and self.state == "fb":
            col = (60, 170, 100) if self.fb[1] else (130, 120, 200)
            gfx.text(surf, self.fb[0], 40, WHITE, (W // 2, 690), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)

    def draw_example(self, surf, r):
        gfx.text(surf, f"'{self.guide_tag} says: tap the star!'", 28, (40, 150, 84), (r.centerx, r.y + 30), "center", "title")
        gfx.text(surf, "-> tap it!", 26, INK_SOFT, (r.centerx, r.y + 66), "center", "title")
        gfx.text(surf, "'Tap the star!'", 28, (150, 90, 200), (r.centerx, r.y + 110), "center", "title")
        gfx.text(surf, "-> don't tap, just wait", 26, INK_SOFT, (r.centerx, r.y + 146), "center", "title")

    def bot(self, ok, rng):
        if self.state != "cmd" or self.cmd_ms is None or self.now - self.cmd_ms < 900:
            return None
        c = self.cmds[self.i]
        if not c["says"]:
            if not ok:
                return ("press", self._rects()[c["t"]].center, 20)
            return None
        need = [j for j in self._needed(c) if j not in self.tapped]
        if not ok:
            wrong = [j for j in range(len(self.targets)) if j not in self._needed(c)]
            if wrong:
                return ("press", self._rects()[wrong[0]].center, 20)
        if need:
            return ("press", self._rects()[need[0]].center, 16)
        return None
