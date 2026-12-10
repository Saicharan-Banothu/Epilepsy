"""Attention, inhibition and speed exercises.

FocusWatch  - Continuous Performance Test (CPT): respond only to rare targets in a stream.
GoNoGo      - Go/No-Go: respond to frequent "go" (guide awake), withhold for "no-go" (asleep).
SpotIt      - visual search: feature search (easy) -> conjunction search (hard).
QuickMatch  - symbol matching (processing speed).
Lightning   - simple reaction time with a variable foreperiod (alertness).
"""
import math

import pygame

from .. import gfx
from ..art import critters
from ..cognitive import instruments
from ..config import W, H, WHITE, INK, INK_SOFT, GOLD, GREEN, TEAL, STAR
from .base import Exercise, stamp, DT

SHAPES = gfx.MEM_SHAPES
COLORS = gfx.MEM_COLORS
COLOR_NAMES = ["yellow", "blue", "green", "red", "purple", "pink"]
# colour pairs that colour-blind children may confuse are never the ONLY difference
_CONFUSABLE = {(2, 3), (3, 2), (4, 1), (1, 4)}


def _sigmoid(x):
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def _median(v):
    s = sorted(v)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _plural(word, n=2):
    return word if n == 1 else (word + "es" if word.endswith(("x", "sh")) else word + "s")


# ============================================================================= Lightning Reflex
class Lightning(Exercise):
    family = "lightning"

    def setup(self):
        self.n = 6 if self.mode == "assess" else (5 if self.level <= 5 else 6)
        self.fp = (1.2, 3.0) if self.level <= 5 else (1.0, 3.6)
        self.trial = 0
        self.state = "wait"
        self.st = 0.0
        self.delay = 2.0
        self.on_ms = None
        self.retries = 0
        self.last_rt = None

    def instructions(self):
        return "Wait for the star... then tap as fast as you can!"

    def progress(self):
        return self.trial / self.n

    def on_begin(self):
        self._wait()

    def _wait(self):
        self.state = "wait"
        self.st = 0.0
        self.delay = self.rng.uniform(*self.fp)
        self.on_ms = None

    def step(self):
        self.st += DT
        if self.state == "wait" and self.st >= self.delay:
            self.state = "go"
            self.st = 0.0
        elif self.state == "go" and self.on_ms is not None and self.now - self.on_ms > 2600:
            self.retries += 1
            if self.retries <= 2:
                self.lapse(self.now - self.on_ms, msg="Welcome back! Here comes another star.")
                self._wait()
            else:
                self.r["omissions"] += 1
                self._next()
        elif self.state == "done" and self.st > 0.85:
            self._next()

    def _next(self):
        self.trial += 1
        self.retries = 0
        if self.trial >= self.n:
            self._score()
        else:
            self._wait()

    def on_key(self, key):
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP):
            self.on_press(None)

    def on_press(self, pos):
        if self.state == "wait":
            self.r["false_starts"] += 1
            self.oops("Too early! Wait for the star.")
            self._wait()
        elif self.state == "go" and self.on_ms is not None:
            rt = self.now - self.on_ms
            self.r["rts"].append(rt)
            self.r["hits"] += 1
            self.r["trials"] += 1
            self.last_rt = rt
            self.state = "done"
            self.st = 0.0
            self.cheer((W // 2, 380), "coin", STAR)

    def _score(self):
        rts = [x for x in self.r["rts"] if x >= 150]
        med = _median(rts) or 1500
        m, sd = instruments.norm("simple_rt_ms", self.age)
        z = (m - med) / sd
        score = _sigmoid(1.1 + 0.9 * z) * (1 - 0.08 * min(4, self.r["false_starts"]))
        self.r["targets"] = self.n
        self.finish(score, True, median_rt=int(med))

    def outro_detail(self):
        med = (self.result or {}).get("median_rt")
        return f"Your typical speed: {med / 1000:.2f} seconds" if med else ""

    def _scene(self, surf, cx, cy, rad):
        pygame.draw.circle(surf, (30, 36, 80), (cx, cy), rad)
        pygame.draw.circle(surf, gfx.lighter(self.ctx.accent, 0.3), (cx, cy), rad, 6)

    def draw_play(self, surf):
        cx, cy = W // 2, 390
        self._scene(surf, cx, cy, 190)
        if self.state == "wait":
            dots = "." * (1 + int(self.st * 2) % 3)
            gfx.text(surf, "Wait for it" + dots, 34, WHITE, (cx, cy), "center", "title")
        elif self.state == "go" and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, (self.now - self.on_ms) / 150))
            pygame.draw.polygon(surf, (220, 150, 30), gfx.star_points(cx, cy + 6, 130 * k, 58 * k))
            pygame.draw.polygon(surf, STAR, gfx.star_points(cx, cy, 130 * k, 58 * k))
            gfx.text(surf, "TAP!", 42, INK, (cx, cy + 4), "center", "title")
        elif self.state == "done":
            gfx.icon(surf, "check", (cx, cy - 20), 110, GREEN)
            if self.last_rt:
                txt = f"{self.last_rt / 1000:.2f} s" + ("  Lightning fast!" if self.last_rt < 450 else "")
                gfx.text(surf, txt, 34, WHITE, (cx, cy + 90), "center", "title", shadow=(0, 0, 0))
        hint = "Tap anywhere or press Space" if not self.app.touch.enabled else "Tap anywhere"
        gfx.text(surf, hint, 28, (220, 226, 250), (cx, H - 34), "center", "bold", shadow=(0, 0, 0))

    def draw_example(self, surf, r):
        cx, cy = r.centerx - 120, r.centery
        pygame.draw.circle(surf, (30, 36, 80), (cx, cy), 62)
        gfx.text(surf, "Wait...", 22, WHITE, (cx, cy), "center", "title")
        gfx.icon(surf, "next", (r.centerx, cy), 40, INK_SOFT)
        cx2 = r.centerx + 120
        pygame.draw.circle(surf, (30, 36, 80), (cx2, cy), 62)
        pygame.draw.polygon(surf, STAR, gfx.star_points(cx2, cy, 50, 22))
        gfx.icon(surf, "hand", (cx2 + 54, cy + 40), 40, INK)


# ============================================================================= Wake or Sleep (Go/No-Go)
class GoNoGo(Exercise):
    family = "go_nogo"
    show_guide = False

    def setup(self):
        if self.mode == "assess":
            self.n, self.stim_ms, self.isi_ms = 36, 1100, 700
        else:
            self.n = int(18 + self.level * 1.6)
            self.stim_ms = 1400 - self.level * 60
            self.isi_ms = 650 - self.level * 20
        n_go = round(self.n * 0.75)
        seq = [True] * n_go + [False] * (self.n - n_go)
        for _ in range(200):
            self.rng.shuffle(seq)
            ok = all(seq[:3]) and not any(not seq[i] and not seq[i + 1] and not seq[i + 2] for i in range(len(seq) - 2))
            if ok:
                break
        self.seq = seq
        self.slots = [self.rng.randrange(3) for _ in seq]
        self.i = -1
        self.state = "isi"
        self.on_ms = None
        self.resp = False
        self.st = 0.0
        self.go_miss_run = 0
        self.react = None   # ("hit"/"shh", time)

    def instructions(self):
        g = self.ctx.guide_name
        return f"When {g} is AWAKE, tap! When {g} is ASLEEP, don't tap - let them sleep!"

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self.state = "isi"
        self.st = 0.0

    def step(self):
        self.st += DT
        if self.state == "isi" and self.st * 1000 >= self.isi_ms:
            self.i += 1
            if self.i >= self.n:
                self._score()
                return
            self.state = "stim"
            self.st = 0.0
            self.on_ms = None
            self.resp = False
        elif self.state == "stim" and self.st * 1000 >= self.stim_ms:
            go = self.seq[self.i]
            if go and not self.resp:
                self.r["omissions"] += 1
                self.go_miss_run += 1
                if self.go_miss_run >= 3:
                    self.go_miss_run = 0
                    self.lapse(self.stim_ms * 3)
            self.state = "isi"
            self.st = 0.0

    def on_key(self, key):
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP):
            self.on_press(None)

    def on_press(self, pos):
        if self.state != "stim" or self.resp or self.on_ms is None:
            return
        self.resp = True
        go = self.seq[self.i]
        rt = self.now - self.on_ms
        if go:
            self.r["hits"] += 1
            self.r["rts"].append(rt)
            self.go_miss_run = 0
            self.react = ("hit", self.t)
            self.cheer(None, "coin")
            self.state = "isi"       # the guide ducks down happily; next one comes
            self.st = 0.0
        else:
            self.r["commissions"] += 1
            self.react = ("shh", self.t)
            self.app.audio.play("denied", 0.45)

    def _score(self):
        go_n = sum(1 for g in self.seq if g)
        ng_n = self.n - go_n
        self.r["targets"], self.r["nontargets"] = go_n, ng_n
        self.r["trials"] = self.n
        self.r["correct"] = self.r["hits"] + (ng_n - self.r["commissions"])
        hit = self.r["hits"] / max(1, go_n)
        com = self.r["commissions"] / max(1, ng_n)
        self.finish(0.6 * (1 - com) + 0.4 * hit, True, commission_rate=round(com, 3), hit_rate=round(hit, 3))

    def outro_detail(self):
        r = self.result or {}
        return f"Woke {r.get('hits', 0)} friends and let {r.get('nontargets', 0) - r.get('commissions', 0)} sleep!"

    def _windows(self):
        return [pygame.Rect(W // 2 - 480 + i * 340, 230, 280, 300) for i in range(3)]

    def draw_play(self, surf):
        acc = self.ctx.accent
        for i, wr in enumerate(self._windows()):
            # little house front in the country's colours
            roof = [(wr.x - 24, wr.y + 10), (wr.centerx, wr.y - 64), (wr.right + 24, wr.y + 10)]
            pygame.draw.polygon(surf, gfx.darker(self.ctx.col1, 0.85), roof)
            pygame.draw.rect(surf, (246, 236, 214), wr.inflate(24, 0), border_radius=10)
            inner = wr.inflate(-36, -60).move(0, 10)
            pygame.draw.rect(surf, (46, 54, 100), inner, border_radius=14)
            pygame.draw.rect(surf, gfx.darker(acc, 0.8), inner, 6, border_radius=14)
            pygame.draw.rect(surf, (120, 90, 60), (wr.x - 10, wr.bottom - 10, wr.w + 20, 16), border_radius=6)
            if self.state == "stim" and self.slots[self.i] == i and (self.on_ms is not None or self.paused <= 0):
                if self.on_ms is None:
                    self.on_ms = self.now
                go = self.seq[self.i]
                k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, (self.now - self.on_ms) / 160))
                state = "awake" if go else "sleep"
                if self.react and self.react[0] == "shh" and self.t - self.react[1] < 0.8:
                    state = "sleep"
                critters.draw_critter(surf, self.ctx.guide, (inner.centerx, inner.bottom - 70 * k), 150 * k,
                                      state, self.t, wave=go)
            # curtains
            pygame.draw.polygon(surf, gfx.lighter(acc, 0.3), [(inner.x, inner.y), (inner.x + 40, inner.y), (inner.x, inner.y + 120)])
            pygame.draw.polygon(surf, gfx.lighter(acc, 0.3), [(inner.right, inner.y), (inner.right - 40, inner.y), (inner.right, inner.y + 120)])
        if self.react and self.t - self.react[1] < 0.9:
            kind = self.react[0]
            txt = "Hello!" if kind == "hit" else "Shh... let them sleep!"
            col = (60, 170, 100) if kind == "hit" else (120, 130, 200)
            gfx.text(surf, txt, 30, WHITE, (W // 2, 600), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)
        gfx.text(surf, "AWAKE = tap      ASLEEP = wait", 30, (230, 234, 255), (W // 2, H - 36), "center", "title",
                 shadow=(0, 0, 0))

    def draw_example(self, surf, r):
        a = (r.x + r.w // 4, r.bottom - 20)
        b = (r.x + 3 * r.w // 4, r.bottom - 20)
        critters.draw_critter(surf, self.ctx.guide, (a[0], a[1] - 60), 100, "awake", self.t, wave=True)
        critters.draw_critter(surf, self.ctx.guide, (b[0], b[1] - 60), 100, "sleep", self.t)
        gfx.text(surf, "TAP!", 26, (40, 150, 84), (a[0] + 90, r.y + 40), "center", "title")
        gfx.text(surf, "WAIT", 26, (120, 120, 200), (b[0] + 90, r.y + 40), "center", "title")


# ============================================================================= Focus Watch (CPT)
class FocusWatch(Exercise):
    family = "focus_watch"

    def setup(self):
        lv = self.level
        self.n = int(14 + lv * 1.6)
        self.stim_ms = 1450 - lv * 60
        self.isi_ms = 650 - lv * 20
        p = 0.3 if lv <= 4 else (0.25 if lv <= 7 else 0.2)
        n_t = max(3, round(self.n * p))
        self.similar = lv >= 6
        self.target = self.ctx.landmark
        self.others = self.ctx.landmarks_nearby(4, self.rng) or ["hills_green"]
        seq = ["T"] * n_t + ["N"] * (self.n - n_t)
        for _ in range(200):
            self.rng.shuffle(seq)
            if seq[0] == "N" and "TTT" not in "".join(seq):
                break
        self.seq = []
        for s in seq:
            if s == "T":
                self.seq.append((self.target, True, GOLD if self.similar else None))
            elif self.similar and self.rng.random() < 0.35:
                self.seq.append((self.target, False, (80, 150, 240)))   # lure: same picture, blue frame
            else:
                self.seq.append((self.rng.choice(self.others), False, None))
        self.i = -1
        self.state = "isi"
        self.st = 0.0
        self.on_ms = None
        self.resp = False
        self.miss_run = 0
        self.passport = 0
        self.react = None

    def instructions(self):
        if self.similar:
            return f"Tap only when the GOLD {self.ctx.city_name} stamp appears! Not the blue one!"
        return f"Tap only when the {self.ctx.city_name} stamp appears!"

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self.st = 0.0

    def step(self):
        self.st += DT
        if self.state == "isi" and self.st * 1000 >= self.isi_ms:
            self.i += 1
            if self.i >= self.n:
                self._score()
                return
            self.state = "stim"
            self.st = 0.0
            self.on_ms = None
            self.resp = False
        elif self.state == "stim" and self.st * 1000 >= self.stim_ms + self.isi_ms * 0.5:
            key, is_t, _ = self.seq[self.i]
            if is_t and not self.resp:
                self.r["omissions"] += 1
                self.miss_run += 1
                if self.miss_run >= 2:
                    self.miss_run = 0
                    self.lapse(self.stim_ms * 2)
            self.state = "isi"
            self.st = 0.0

    def on_key(self, key):
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP):
            self.on_press(None)

    def on_press(self, pos):
        if self.state != "stim" or self.resp or self.on_ms is None:
            return
        self.resp = True
        key, is_t, _ = self.seq[self.i]
        if is_t:
            self.r["hits"] += 1
            self.r["rts"].append(self.now - self.on_ms)
            self.miss_run = 0
            self.passport += 1
            self.react = ("hit", self.t)
            self.cheer((W // 2, 360), "coin")
        else:
            self.r["commissions"] += 1
            self.react = ("no", self.t)
            self.app.audio.play("denied", 0.45)

    def _score(self):
        nt = sum(1 for s in self.seq if s[1])
        nn = self.n - nt
        self.r["targets"], self.r["nontargets"], self.r["trials"] = nt, nn, self.n
        self.r["correct"] = self.r["hits"] + (nn - self.r["commissions"])
        hit = self.r["hits"] / max(1, nt)
        fa = self.r["commissions"] / max(1, nn)
        self.finish(hit * (1 - fa), True, commission_rate=round(fa, 3), hit_rate=round(hit, 3))

    def outro_detail(self):
        r = self.result or {}
        return f"You collected {r.get('hits', 0)} of {r.get('targets', 0)} {self.ctx.city_name} stamps!"

    def draw_play(self, surf):
        cx, cy = W // 2, 360
        frame = pygame.Rect(0, 0, 340, 340)
        frame.center = (cx, cy)
        gfx.panel(surf, frame, (34, 40, 84), 36, gfx.lighter(self.ctx.accent, 0.2), 5)
        if self.state == "stim" and self.i < self.n and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            vis = self.now - self.on_ms < self.stim_ms
            if vis:
                key, is_t, fr = self.seq[self.i]
                k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, (self.now - self.on_ms) / 170))
                stamp(surf, key, (cx, cy), int(270 * k), fr or (250, 248, 240))
        if self.react and self.t - self.react[1] < 0.7:
            if self.react[0] == "hit":
                gfx.icon(surf, "check", (cx + 150, cy - 150), 70, GREEN)
            else:
                gfx.text(surf, "Not that one!", 28, WHITE, (cx, cy + 210), "center", "title", shadow=(0, 0, 0), outline=2)
        # passport strip with collected stamps
        pr = pygame.Rect(W // 2 - 330, H - 104, 660, 70)
        gfx.fill_alpha(surf, pr, (255, 255, 255, 60), 18)
        gfx.text(surf, "Passport", 18, WHITE, (pr.x + 14, pr.y - 12), "midleft", "title", shadow=(0, 0, 0))
        for j in range(min(self.passport, 10)):
            stamp(surf, self.target, (pr.x + 40 + j * 64, pr.centery), 56, GOLD if self.similar else (250, 248, 240))

    def draw_example(self, surf, r):
        cy = r.centery
        stamp(surf, self.target, (r.x + r.w // 4, cy), min(120, r.h - 20), GOLD if self.similar else (250, 248, 240))
        gfx.text(surf, "TAP!", 26, (40, 150, 84), (r.x + r.w // 4 + 80, r.y + 26), "center", "title")
        other = self.others[0] if not self.similar else self.target
        stamp(surf, other, (r.x + 3 * r.w // 4, cy), min(110, r.h - 30), (80, 150, 240) if self.similar else (250, 248, 240))
        gfx.text(surf, "don't tap", 22, (170, 80, 100), (r.x + 3 * r.w // 4 + 78, r.y + 26), "center", "title")


# ============================================================================= Spot It (visual search)
class SpotIt(Exercise):
    family = "spot_it"
    BOARD = pygame.Rect(150, 200, 980, 440)

    def setup(self):
        lv = self.level
        if self.mode == "assess":
            self.plan = [(10, 3, False), (14, 3, True), (18, 3, True), (22, 3, True)]
        else:
            boards = 2 if lv <= 5 else 3
            size = 8 + lv * 2
            nt = 2 if lv <= 3 else (3 if lv <= 7 else 4)
            self.plan = [(size + b * 2, nt, lv >= 4) for b in range(boards)]
        self.b = -1
        self.items = []
        self.board_ms = 0
        self.total_ms = 0
        self.total_items = 0
        self.hints = 0
        self.last_find = 0.0
        self.st = 0.0
        self.state = "between"
        self.hinted = False

    def instructions(self):
        return "Find all the hidden shapes - tap each one you find!"

    def current_prompt(self):
        if self.state == "search":
            return self.board_prompt()
        return self.instructions()

    def board_prompt(self):
        n = sum(1 for it in self.items if it["t"])
        return f"Find all {n} {COLOR_NAMES[self.tc]} {_plural(self.ts)}!"

    def progress(self):
        return max(0, self.b) / len(self.plan)

    def on_begin(self):
        self._new_board()

    def _new_board(self):
        self.b += 1
        if self.b >= len(self.plan):
            self._score()
            return
        size, nt, conj = self.plan[self.b]
        rng = self.rng
        self.tc = rng.randrange(6)
        ts_i = rng.randrange(6)
        self.ts = SHAPES[ts_i]
        items = [{"s": ts_i, "c": self.tc, "t": True} for _ in range(nt)]
        for j in range(size - nt):
            if conj and j % 2 == 0:       # same colour, different shape
                s = rng.choice([k for k in range(6) if k != ts_i])
                c = self.tc
            elif conj:                    # same shape, different colour (never only a red/green difference)
                s = ts_i
                c = rng.choice([k for k in range(6) if k != self.tc and (k, self.tc) not in _CONFUSABLE])
            else:                         # feature search: differs in both
                s = rng.choice([k for k in range(6) if k != ts_i])
                c = rng.choice([k for k in range(6) if k != self.tc and (k, self.tc) not in _CONFUSABLE])
            items.append({"s": s, "c": c, "t": False})
        # jittered grid placement (never overlapping)
        B = self.BOARD
        cols = max(4, int(math.ceil(math.sqrt(len(items) * B.w / B.h))))
        rows = int(math.ceil(len(items) / cols))
        cells = [(i, j) for i in range(cols) for j in range(rows)]
        rng.shuffle(cells)
        cw, ch = B.w / cols, B.h / rows
        for it, (i, j) in zip(items, cells):
            it["x"] = B.x + (i + 0.5) * cw + rng.uniform(-cw * 0.18, cw * 0.18)
            it["y"] = B.y + (j + 0.5) * ch + rng.uniform(-ch * 0.15, ch * 0.15)
            it["found"] = False
            it["wig"] = 0.0
        self.r_item = max(20, min(34, int(min(cw, ch) * 0.36)))
        self.items = items
        self.state = "search"
        self.hinted = False
        self.board_ms = None
        self.last_find = 0.0
        self.st = 0.0
        self.speak(self.board_prompt())

    def step(self):
        self.st += DT
        if self.state == "search":
            self.last_find += DT
            for it in self.items:
                if it["wig"] > 0:
                    it["wig"] -= DT
            if self.last_find > 12.0 and not getattr(self, "hinted", False):
                self.hinted = True
                self.hints += 1
            if self.last_find > 30.0:
                # possibly not attending: pause kindly and show the remaining ones
                self.last_find = 0.0
                self.lapse(30000)
        elif self.state == "between" and self.st > 0.9:
            self._new_board()

    def on_press(self, pos):
        if self.state != "search" or pos is None:
            return
        best = None
        for it in self.items:
            d = math.hypot(pos[0] - it["x"], pos[1] - it["y"])
            if d <= self.r_item + 14 and (best is None or d < best[0]):
                best = (d, it)
        if not best:
            return
        it = best[1]
        if it["t"] and not it["found"]:
            it["found"] = True
            self.r["hits"] += 1
            self.last_find = 0.0
            self.hinted = False
            self.cheer((it["x"], it["y"]), "coin")
            if all(i["found"] for i in self.items if i["t"]):
                el = self.now - (self.board_ms or self.now)
                self.total_ms += el
                self.total_items += len(self.items)
                self.r["rts"].append(el)
                self.state = "between"
                self.st = 0.0
                self.app.audio.play("correct")
        elif not it["t"]:
            self.r["commissions"] += 1
            it["wig"] = 0.4
            self.app.audio.play("denied", 0.4)

    def _score(self):
        spi = (self.total_ms / 1000.0) / max(1, self.total_items)
        hits = self.r["hits"]
        acc = hits / max(1, hits + self.r["commissions"])
        m, _ = instruments.norm("search_s_per_item", self.age)
        speed = gfx.clamp(1.25 - 0.5 * (spi / m), 0.3, 1.0)
        self.r["targets"] = sum(p[1] for p in self.plan)
        self.r["trials"] = len(self.plan)
        self.r["correct"] = hits
        score = acc * speed * (1 - 0.08 * min(4, self.hints))
        self.finish(score, True, s_per_item=round(spi, 3), accuracy=round(acc, 3), hints=self.hints)

    def draw_play(self, surf):
        B = self.BOARD
        # a market rug in the country's colours
        rug = B.inflate(40, 40)
        pygame.draw.rect(surf, gfx.darker(self.ctx.col1, 0.55), rug, border_radius=26)
        pygame.draw.rect(surf, (250, 244, 228), rug.inflate(-14, -14), border_radius=20)
        pygame.draw.rect(surf, gfx.lighter(self.ctx.accent, 0.4), rug.inflate(-14, -14), 4, border_radius=20)
        if self.state == "search" and self.board_ms is None:
            self.board_ms = self.now
        for it in self.items:
            x, y = it["x"], it["y"]
            if it["wig"] > 0:
                x += math.sin(it["wig"] * 40) * 5
            if it["found"]:
                pygame.draw.circle(surf, (190, 240, 200), (int(x), int(y)), self.r_item + 10)
            gfx.mem_shape(surf, SHAPES[it["s"]], (x, y), self.r_item, COLORS[it["c"]])
            if it["found"]:
                gfx.icon(surf, "check", (int(x + self.r_item * 0.8), int(y - self.r_item * 0.8)), 26, (40, 150, 84))
            elif it["t"] and getattr(self, "hinted", False):
                k = 0.5 + 0.5 * math.sin(self.t * 2.4)   # slow (0.4 Hz), low-contrast hint ring
                pygame.draw.circle(surf, (250, 200, 80), (int(x), int(y)), int(self.r_item + 12 + 4 * k), 3)
        if self.state == "search":
            p = self.board_prompt()
            r = pygame.Rect(0, 0, gfx.measure(p, 30, "title") + 120, 60)
            r.center = (W // 2, 150)
            gfx.panel(surf, r, (255, 255, 255), 30, self.fam["color"], 4)
            gfx.mem_shape(surf, self.ts, (r.x + 40, r.centery), 20, COLORS[self.tc])
            gfx.text(surf, p, 30, INK, (r.x + 72, r.centery), "midleft", "title")
            found = sum(1 for i in self.items if i["t"] and i["found"])
            gfx.text(surf, f"{found} / {sum(1 for i in self.items if i['t'])}", 30, WHITE, (B.right, 150), "midright",
                     "title", shadow=(0, 0, 0))

    def draw_example(self, surf, r):
        cy = r.centery
        for j, (s, c, t) in enumerate([(0, 0, True), (1, 0, False), (0, 1, False), (0, 0, True), (3, 2, False)]):
            x = r.x + 60 + j * (r.w - 120) / 4
            gfx.mem_shape(surf, SHAPES[s], (x, cy), 28, COLORS[c])
            if t:
                gfx.icon(surf, "check", (int(x + 24), int(cy - 30)), 24, (40, 150, 84))
        gfx.text(surf, "Find all the yellow stars!", 20, INK_SOFT, (r.centerx, r.bottom - 18), "center", "bold")


# ============================================================================= Quick Match (processing speed)
class QuickMatch(Exercise):
    family = "quick_match"

    def setup(self):
        lv = self.level
        self.n = 8 + lv // 2
        self.k = 3 if lv <= 2 else (4 if lv <= 5 else (5 if lv <= 8 else 6))
        self.use_stamps = lv <= 4
        self.pool = [self.ctx.landmark] + self.ctx.landmarks_nearby(8, self.rng)
        self.i = -1
        self.state = "between"
        self.st = 0.0
        self.on_ms = None
        self.feedback = None

    def instructions(self):
        return "Find the twin of the picture at the top - quick!"

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        rng = self.rng
        if self.use_stamps and len(self.pool) >= self.k:
            opts = rng.sample(self.pool, self.k)
            self.opts = [("stamp", o) for o in opts]
        else:
            s, c = rng.randrange(6), rng.randrange(6)
            opts = {(s, c)}
            while len(opts) < self.k:
                if rng.random() < 0.5:
                    o = (s, rng.randrange(6))
                else:
                    o = (rng.randrange(6), c)
                if rng.random() < 0.25:
                    o = (rng.randrange(6), rng.randrange(6))
                opts.add(o)
            opts = list(opts)
            rng.shuffle(opts)
            self.opts = [("shape", o) for o in opts]
            self.opts.insert(0, self.opts.pop(self.opts.index(("shape", (s, c)))))
        target = self.opts[0]
        rng.shuffle(self.opts)
        self.answer = self.opts.index(target)
        self.target = target
        self.state = "show"
        self.on_ms = None
        self.st = 0.0

    def step(self):
        self.st += DT
        if self.state == "show" and self.on_ms is not None and self.now - self.on_ms > 9000:
            self.lapse(self.now - self.on_ms)
            self.on_ms = None
        elif self.state == "between" and self.st > 0.45:
            self._next()

    def _rects(self):
        n = len(self.opts)
        bw = 170 if n <= 4 else 150
        gap = 26
        total = n * bw + (n - 1) * gap
        x0 = W // 2 - total // 2
        return [pygame.Rect(x0 + i * (bw + gap), 430, bw, bw) for i in range(n)]

    def on_press(self, pos):
        if self.state != "show" or pos is None or self.on_ms is None:
            return
        for i, r in enumerate(self._rects()):
            if r.collidepoint(pos):
                rt = self.now - self.on_ms
                self.r["trials"] += 1
                if i == self.answer:
                    self.r["correct"] += 1
                    self.r["rts"].append(rt)
                    self.cheer(r.center, "coin")
                    self.feedback = ("ok", self.t)
                else:
                    self.r["commissions"] += 1
                    self.app.audio.play("denied", 0.5)
                    self.feedback = ("no", self.t)
                self.state = "between"
                self.st = 0.0
                return

    def on_key(self, key):
        if self.state == "show" and pygame.K_1 <= key <= pygame.K_6:
            i = key - pygame.K_1
            rects = self._rects()
            if i < len(rects):
                self.on_press(rects[i].center)

    def _draw_opt(self, surf, opt, center, size):
        kind, v = opt
        if kind == "stamp":
            stamp(surf, v, center, size)
        else:
            gfx.mem_shape(surf, SHAPES[v[0]], center, int(size * 0.34), COLORS[v[1]])

    def _score(self):
        acc = self.r["correct"] / max(1, self.r["trials"])
        med = _median(self.r["rts"]) or 4000
        m, _ = instruments.norm("simple_rt_ms", self.age)
        expected = 1.6 * m + 220 * self.k
        speed = gfx.clamp(expected / med, 0.4, 1.0)
        self.finish(acc * speed, True, median_rt=int(med), options=self.k)

    def draw_play(self, surf):
        if self.state in ("show", "between") and 0 <= self.i < self.n:
            top = pygame.Rect(0, 0, 220, 220)
            top.center = (W // 2, 260)
            gfx.panel(surf, top, (255, 255, 255), 30, GOLD, 5)
            self._draw_opt(surf, self.target, top.center, 190)
            if self.state == "show" and self.on_ms is None and self.paused <= 0:
                self.on_ms = self.now
            for i, (opt, r) in enumerate(zip(self.opts, self._rects())):
                held = self.app.ui.held(r)
                rr = r.move(0, 4 if held else 0)
                gfx.panel(surf, rr, (246, 248, 255), 24, self.fam["color"], 4)
                self._draw_opt(surf, opt, rr.center, r.w - 26)
                if not self.app.touch.enabled:
                    gfx.text(surf, str(i + 1), 16, INK_SOFT, (rr.x + 12, rr.y + 8), "topleft", "bold")
        if self.feedback and self.t - self.feedback[1] < 0.5:
            ok = self.feedback[0] == "ok"
            gfx.icon(surf, "check" if ok else "cross", (W // 2 + 150, 180), 56, GREEN if ok else (200, 120, 130))

    def draw_example(self, surf, r):
        cy = r.centery
        gfx.mem_shape(surf, "star", (r.x + 70, cy), 34, COLORS[0])
        gfx.icon(surf, "next", (r.x + 140, cy), 34, INK_SOFT)
        for j, (s, c) in enumerate([("heart", 0), ("star", 0), ("star", 1)]):
            x = r.x + 220 + j * 110
            gfx.mem_shape(surf, s, (x, cy), 30, COLORS[c])
            if j == 1:
                pygame.draw.circle(surf, (40, 150, 84), (int(x), int(cy)), 44, 4)
