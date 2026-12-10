"""Attention quests.

LanternWatch  - Lantern Festival: continuous performance test; from level 4 the AX rule (tap a gold
                lantern only right after a blue one) adds context maintenance (AX-CPT).
FishSchool    - Fish School: child flanker task (Attention Network Test for children, Rueda 2004):
                which way is the MIDDLE fish swimming? Conflict = slower on mixed-direction rows.
ShellGame     - Hide & Seek Shells: multiple object tracking with 1-3 pearls.
FindFriend    - Find My Friend: conjunction search for a described friend in a busy plaza.
FogCounter    - Count Through the Fog: count one kind of animal; fog interrupts (a pretend 'blank
                moment' with a firefly to tap) and the child has to pick the count up again.

Safety: nothing flashes (stimuli fade in over >= 150 ms, steady soft glows). Misses are never
punished; two misses in a row pause the task with a kind "Welcome back!" (Exercise.lapse).
"""
import math

import pygame

from .. import gfx
from ..art import critters
from ..config import W, H, WHITE, INK, INK_SOFT, GOLD
from .base import Exercise, DT
from . import scenery


def _median(v):
    s = sorted(v)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _speed_score(med_ms, fast=600, slow=2200):
    if med_ms is None:
        return 0.5
    return gfx.clamp((slow - med_ms) / (slow - fast), 0.0, 1.0)


# ============================================================================= Lantern Festival
LANTERN = {"gold": (255, 196, 50), "blue": (80, 150, 250), "red": (240, 96, 110), "green": (100, 206, 130),
           "purple": (176, 116, 240), "orange": (255, 128, 40)}


def lantern_sprite(name, size):
    col = LANTERN[name]

    def paint(s, k):
        w, h = s.get_width(), s.get_height()
        cx = w / 2
        body = pygame.Rect(w * 0.12, h * 0.16, w * 0.76, h * 0.62)
        pygame.draw.ellipse(s, gfx.darker(col, 0.62), body.inflate(6 * k, 6 * k))
        pygame.draw.ellipse(s, col, body)
        glow = body.inflate(-body.w * 0.36, -body.h * 0.3)
        pygame.draw.ellipse(s, gfx.lighter(col, 0.55), glow)
        pygame.draw.ellipse(s, gfx.lighter(col, 0.8), glow.inflate(-glow.w * 0.45, -glow.h * 0.4))
        for f in (-0.3, 0.0, 0.3):
            x = cx + f * body.w
            pygame.draw.line(s, gfx.darker(col, 0.8), (x, body.y + 6 * k), (x, body.bottom - 6 * k), max(1, int(2 * k)))
        cap = (70, 50, 46)
        pygame.draw.rect(s, cap, (cx - w * 0.22, h * 0.1, w * 0.44, h * 0.1), border_radius=int(5 * k))
        pygame.draw.rect(s, cap, (cx - w * 0.2, h * 0.74, w * 0.4, h * 0.09), border_radius=int(5 * k))
        pygame.draw.line(s, (200, 70, 60), (cx, h * 0.83), (cx, h * 0.97), max(1, int(3 * k)))
        pygame.draw.circle(s, (220, 80, 70), (cx, h * 0.97 - 2 * k), 4 * k)
        pygame.draw.line(s, (90, 80, 90), (cx, 0), (cx, h * 0.1), max(1, int(2 * k)))
    return gfx.ss_sprite(("lantern", name, size), size, int(size * 1.3), paint)


class LanternWatch(Exercise):
    family = "lantern_watch"
    show_guide = False
    TWISTS = {4: "Now tap a golden lantern ONLY when a BLUE lantern came just before it!",
              7: "Orange lanterns join the festival. They are not golden - let them float by!"}

    def setup(self):
        lv = self.level
        self.ax = lv >= 4
        self.lures = lv >= 7
        self.n = 14 + lv
        self.stim_ms = max(950, 1750 - 80 * lv)
        self.isi_ms = max(420, 820 - 40 * lv)
        others = ["red", "green", "purple"] + (["orange", "orange"] if self.lures else [])
        rng = self.rng
        seq = []
        if self.ax:
            events = ["AX"] * 5 + ["AY"] * 2 + ["BX"] * 2 + ["BY"] * 3
            while len(seq) < self.n:
                ev = rng.choice(events)
                a = "blue" if ev[0] == "A" else rng.choice(others)
                b = "gold" if ev[1] == "X" else rng.choice(others)
                seq += [a, b]
            seq = seq[:self.n]
            self.targets = [i > 0 and seq[i] == "gold" and seq[i - 1] == "blue" for i in range(len(seq))]
        else:
            for _ in range(200):
                seq = ["gold" if rng.random() < 0.3 else rng.choice(others) for _ in range(self.n)]
                s = "".join("g" if c == "gold" else "o" for c in seq)
                if s[0] != "g" and "ggg" not in s and 0.2 <= s.count("g") / self.n <= 0.4:
                    break
            self.targets = [c == "gold" for c in seq]
        self.seq = seq
        self.xs = [W // 2 + rng.randint(-70, 70) for _ in seq]
        self.i = -1
        self.state = "isi"
        self.st = 0.0
        self.on_ms = None
        self.resp = False
        self.miss_run = 0
        self.caught = 0
        self.react = None
        self.flyers = []           # caught lanterns flying to the basket
        self.half_hits = [0, 0]
        self.half_targets = [0, 0]

    def backdrop(self):
        return scenery.night_river(self.ctx)

    def instructions(self):
        if self.ax:
            s = "Tap a GOLDEN lantern only when a BLUE one came just before it!"
            if self.lures:
                s += " Orange is not gold!"
            return s
        return "Tap when a GOLDEN lantern floats up! Let the other colours float by."

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self.st = 0.0

    def step(self):
        self.st += DT
        for f in self.flyers:
            f[2] += DT
        self.flyers = [f for f in self.flyers if f[2] < 0.7]
        if self.state == "isi" and self.st * 1000 >= self.isi_ms:
            self.i += 1
            if self.i >= self.n:
                self._score()
                return
            self.state = "stim"
            self.st = 0.0
            self.on_ms = None
            self.resp = False
        elif self.state == "stim" and self.st * 1000 >= self.stim_ms + self.isi_ms * 0.4:
            if self.targets[self.i]:
                half = 0 if self.i < self.n / 2 else 1
                self.half_targets[half] += 1
                if not self.resp:
                    self.r["omissions"] += 1
                    self.miss_run += 1
                    if self.miss_run >= 2:
                        self.miss_run = 0
                        self.lapse(self.stim_ms * 2, msg="Welcome back! More lanterns are coming.")
            self.state = "isi"
            self.st = 0.0

    def on_key(self, key):
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP):
            self.on_press(None)

    def on_press(self, pos):
        if self.state != "stim" or self.resp or self.on_ms is None:
            return
        self.resp = True
        rt = self.now - self.on_ms
        if self.targets[self.i]:
            self.r["hits"] += 1
            self.r["rts"].append(rt)
            self.half_hits[0 if self.i < self.n / 2 else 1] += 1
            self.miss_run = 0
            self.caught += 1
            self.react = ("hit", self.t)
            self.flyers.append([self.xs[self.i], self._y(), 0.0, self.seq[self.i]])
            self.cheer(None, "coin", GOLD)
        else:
            self.r["commissions"] += 1
            self.react = ("no", self.t)
            self.app.audio.play("denied", 0.4)

    def _y(self):
        k = min(1.0, (self.now - (self.on_ms or self.now)) / max(1, self.stim_ms))
        return 430 - 110 * k

    def _score(self):
        nt = sum(1 for t in self.targets if t)
        nn = self.n - nt
        self.r["targets"], self.r["nontargets"], self.r["trials"] = nt, nn, self.n
        self.r["correct"] = self.r["hits"] + (nn - self.r["commissions"])
        hit = self.r["hits"] / max(1, nt)
        fa = self.r["commissions"] / max(1, nn)
        rts = self.r["rts"]
        cv = None
        if len(rts) >= 3:
            m = sum(rts) / len(rts)
            cv = round((sum((x - m) ** 2 for x in rts) / len(rts)) ** 0.5 / max(1, m), 3)
        h1 = self.half_hits[0] / max(1, self.half_targets[0])
        h2 = self.half_hits[1] / max(1, self.half_targets[1])
        self.finish(hit * (1 - 0.8 * fa), True, hit_rate=round(hit, 3), commission_rate=round(fa, 3),
                    rt_cv=cv, vigilance_drop=round(h1 - h2, 3), rule="AX" if self.ax else "X")

    def outro_detail(self):
        r = self.result or {}
        return f"You caught {r.get('hits', 0)} of {r.get('targets', 0)} golden lanterns!"

    def draw_play(self, surf):
        def basket_icon(s, p):
            spr = lantern_sprite("gold", 34)
            s.blit(spr, spr.get_rect(center=p))
        scenery.counter_badge(surf, basket_icon, self.caught, (W - 128, 112))
        if self.state == "stim" and 0 <= self.i < self.n and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            el = self.now - self.on_ms
            if el < self.stim_ms and not (self.resp and self.targets[self.i]):
                a = int(255 * gfx.clamp(el / 220.0, 0, 1) * gfx.clamp((self.stim_ms - el) / 250.0, 0, 1))
                name = self.seq[self.i]
                x, y = self.xs[self.i], int(self._y())
                if a > 40:
                    gfx.glow(surf, (x, y), 110, gfx.darker(LANTERN[name], 0.5), 0.55 * a / 255)
                spr = lantern_sprite(name, 150)
                if a < 255:
                    spr = spr.copy()
                    spr.set_alpha(a)
                surf.blit(spr, spr.get_rect(center=(x, y)))
                ref = pygame.transform.flip(lantern_sprite(name, 90), False, True)
                ref.set_alpha(int(70 * a / 255))
                surf.blit(ref, ref.get_rect(midtop=(x, 590)))
        for x, y, t, name in self.flyers:
            k = gfx.ease_in_out(min(1.0, t / 0.7))
            px = x + (W - 170 - x) * k
            py = y + (144 - y) * k
            spr = lantern_sprite(name, int(150 - 110 * k))
            surf.blit(spr, spr.get_rect(center=(int(px), int(py))))
        if self.react and self.t - self.react[1] < 0.8:
            txt, col = (("Caught it!", (60, 170, 100)) if self.react[0] == "hit" else ("Not that one!", (120, 120, 200)))
            gfx.text(surf, txt, 38, WHITE, (W // 2, 220), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)
        hint = "GOLD after BLUE = tap" if self.ax else "GOLD = tap"
        gfx.text(surf, hint + "     other colours = wait", 30, (236, 238, 255), (W // 2, H - 36), "center", "title",
                 shadow=(0, 0, 0))

    def draw_example(self, surf, r):
        if self.ax:
            xs = (r.x + r.w * 0.2, r.x + r.w * 0.42, r.x + r.w * 0.72)
            for x, name in zip(xs, ("blue", "gold", "red")):
                spr = lantern_sprite(name, 76)
                surf.blit(spr, spr.get_rect(center=(int(x), r.centery - 8)))
            gfx.icon(surf, "next", (int((xs[0] + xs[1]) / 2), r.centery - 8), 28, INK_SOFT)
            gfx.text(surf, "TAP!", 28, (40, 150, 84), (int(xs[1]), r.bottom - 22), "center", "title")
            gfx.text(surf, "wait", 28, (120, 120, 200), (int(xs[2]), r.bottom - 22), "center", "title")
        else:
            for x, name, lab, col in ((r.x + r.w * 0.3, "gold", "TAP!", (40, 150, 84)),
                                      (r.x + r.w * 0.7, "green", "wait", (120, 120, 200))):
                spr = lantern_sprite(name, 80)
                surf.blit(spr, spr.get_rect(center=(int(x), r.centery - 12)))
                gfx.text(surf, lab, 28, col, (int(x), r.bottom - 22), "center", "title")

    def bot(self, ok, rng):
        if self.state != "stim" or self.on_ms is None or self.resp or self.now - self.on_ms < 420:
            return None
        tgt = self.targets[self.i]
        if (tgt and ok) or (not tgt and not ok and rng.random() < 0.5):
            return ("key", pygame.K_SPACE, 6)
        return None


# ============================================================================= Fish School (flanker)
def fish_sprite(size, col=(255, 200, 70)):
    def paint(s, k):
        w, h = s.get_width(), s.get_height()
        body = pygame.Rect(w * 0.08, h * 0.2, w * 0.7, h * 0.6)
        tail = [(w * 0.7, h * 0.5), (w * 0.98, h * 0.14), (w * 0.94, h * 0.5), (w * 0.98, h * 0.86)]
        ink = (60, 50, 80)
        pygame.draw.polygon(s, ink, tail)
        pygame.draw.polygon(s, ink, tail, int(6 * k))
        pygame.draw.ellipse(s, ink, body.inflate(7 * k, 7 * k))
        pygame.draw.polygon(s, gfx.darker(col, 0.85), [(x - 3 * k, y) for x, y in tail])
        pygame.draw.ellipse(s, col, body)
        pygame.draw.ellipse(s, gfx.lighter(col, 0.45),
                            (body.x + body.w * 0.15, body.y + body.h * 0.5, body.w * 0.6, body.h * 0.36))
        pygame.draw.polygon(s, gfx.darker(col, 0.8), [(w * 0.36, h * 0.22), (w * 0.56, h * 0.06), (w * 0.6, h * 0.24)])
        pygame.draw.circle(s, (255, 255, 255), (body.x + body.w * 0.22, h * 0.43), h * 0.12)
        pygame.draw.circle(s, ink, (body.x + body.w * 0.19, h * 0.43), h * 0.065)
        pygame.draw.arc(s, ink, (body.x + body.w * 0.06, h * 0.52, body.w * 0.2, h * 0.14), math.pi * 1.1,
                        math.pi * 1.9, max(1, int(3 * k)))
    return gfx.ss_sprite(("fish", size, col), size, int(size * 0.62), paint)


class FishSchool(Exercise):
    family = "fish_school"
    show_guide = False
    TWISTS = {3: "Now the other fish may swim the OTHER way. Only the MIDDLE fish counts!",
              6: "A bubble pops up where the fish will appear - look there to get ready!",
              8: "The fish swim off faster now. Be quick - and careful!"}

    def setup(self):
        lv = self.level
        self.n = 14 + lv // 2
        self.k = 7 if lv >= 10 else 5
        self.cue = lv >= 6
        self.brief = lv >= 8
        rng = self.rng
        conds = []
        for i in range(self.n):
            if lv <= 2:
                conds.append("neutral" if i % 2 else "congruent")
            else:
                conds.append("incongruent" if i % 2 else "congruent")
        for _ in range(100):
            rng.shuffle(conds)
            s = "".join(c[0] for c in conds)
            if "iiii" not in s and "cccc" not in s:
                break
        self.trials = [{"cond": c, "dir": rng.choice((-1, 1)), "dy": (rng.choice((-100, 0, 100)) if self.cue else 0)}
                       for c in conds]
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.gap = 0.6
        self.on_ms = None
        self.answered = None
        self.rt_by = {"congruent": [], "incongruent": [], "neutral": []}
        self.right_by = {"congruent": 0, "incongruent": 0, "neutral": 0}
        self.n_by = {"congruent": 0, "incongruent": 0, "neutral": 0}
        self.miss_run = 0
        self.col = (255, 200, 70)

    def backdrop(self):
        return scenery.underwater(self.ctx)

    def instructions(self):
        if self.level <= 2:
            return "Which way is the MIDDLE fish swimming? Tap the arrow that points the same way!"
        return "Look at the MIDDLE fish only! Tap the arrow for the way IT is swimming."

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
        self.answered = None
        self.gap = self.rng.uniform(0.45, 0.8)

    def step(self):
        self.st += DT
        if self.state == "gap" and self.st >= self.gap:
            self.state = "cue" if self.cue else "stim"
            self.st = 0.0
        elif self.state == "cue" and self.st >= 0.45:
            self.state = "stim"
            self.st = 0.0
        elif self.state == "stim" and self.on_ms is not None and self.now - self.on_ms > 3200:
            tr = self.trials[self.i]
            self.r["omissions"] += 1
            self.n_by[tr["cond"]] += 1
            self.miss_run += 1
            if self.miss_run >= 2:
                self.miss_run = 0
                self.lapse(3200, msg="Welcome back! Here come more fish.")
            self._next()
        elif self.state == "fb" and self.st >= 0.55:
            self._next()

    def _buttons(self):
        return pygame.Rect(W // 2 - 310, 574, 270, 118), pygame.Rect(W // 2 + 40, 574, 270, 118)

    def _answer(self, d):
        if self.state != "stim" or self.on_ms is None:
            return
        tr = self.trials[self.i]
        rt = self.now - self.on_ms
        ok = d == tr["dir"]
        self.n_by[tr["cond"]] += 1
        self.r["trials"] += 1
        self.r["rts"].append(rt)
        if ok:
            self.r["correct"] += 1
            self.right_by[tr["cond"]] += 1
            self.rt_by[tr["cond"]].append(rt)
            self.app.audio.play("coin", 0.7)
        else:
            self.r["commissions"] += 1
            self.app.audio.play("denied", 0.4)
        self.miss_run = 0
        self.answered = ok
        self.state = "fb"
        self.st = 0.0

    def on_key(self, key):
        if key in (pygame.K_LEFT, pygame.K_a):
            self._answer(-1)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self._answer(1)

    def on_press(self, pos):
        lb, rb = self._buttons()
        if lb.collidepoint(pos):
            self._answer(-1)
        elif rb.collidepoint(pos):
            self._answer(1)

    def _score(self):
        tot = max(1, self.n)
        acc = self.r["correct"] / tot
        mc, mi = _median(self.rt_by["congruent"]), _median(self.rt_by["incongruent"])
        conflict = int(mi - mc) if (mc and mi) else None
        med = _median(self.r["rts"])
        score = acc * (0.8 + 0.2 * _speed_score(med, 500, 2000))
        inc_acc = self.right_by["incongruent"] / self.n_by["incongruent"] if self.n_by["incongruent"] else None
        self.r["targets"] = self.n
        self.finish(score, True, conflict_ms=conflict, incongruent_acc=None if inc_acc is None else round(inc_acc, 3),
                    median_rt=int(med) if med else None)

    def outro_detail(self):
        r = self.result or {}
        return f"You read {r.get('correct', 0)} of {self.n} fish right!"

    def _row(self, surf, cx, cy, tr, alpha=255, size=118):
        n = 1 if tr["cond"] == "neutral" else self.k
        gap = size + 8 if n <= 5 else size - 6
        for j in range(n):
            mid = j == n // 2
            d = tr["dir"] if (mid or tr["cond"] == "congruent") else -tr["dir"]
            spr = fish_sprite(size, self.col)
            if d < 0:
                spr = pygame.transform.flip(spr, True, False)
            if alpha < 255:
                spr = spr.copy()
                spr.set_alpha(alpha)
            x = cx + (j - n // 2) * gap
            surf.blit(spr, spr.get_rect(center=(int(x), int(cy))))

    def draw_play(self, surf):
        cy = 350
        if self.state in ("gap", "cue") and 0 <= self.i < self.n:
            gfx.aacircle(surf, (220, 244, 255), (W // 2, cy), 9)
        if self.state == "cue" and 0 <= self.i < self.n:
            tr = self.trials[self.i]
            k = min(1.0, self.st / 0.2)
            gfx.aacircle(surf, (230, 250, 255), (W // 2, cy + tr["dy"]), 34 * k, 4)
        if self.state in ("stim", "fb") and 0 <= self.i < self.n and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            tr = self.trials[self.i]
            el = self.now - self.on_ms
            a = int(255 * gfx.clamp(el / 150.0, 0, 1))
            if self.brief and el > 1500 and self.state == "stim":
                a = int(a * gfx.clamp(1 - (el - 1500) / 300.0, 0, 1))
            if a > 0:
                self._row(surf, W // 2, cy + tr["dy"], tr, a)
            if self.state == "fb":
                col = (70, 200, 120) if self.answered else (150, 160, 220)
                txt = "Yes!" if self.answered else "Oops - watch the middle one!"
                gfx.text(surf, txt, 36, WHITE, (W // 2, 196), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)
        lb, rb = self._buttons()
        ui = self.app.ui
        for rect, d in ((lb, -1), (rb, 1)):
            held = ui.held(rect) and self.state == "stim"
            rr = rect.move(0, 4 if held else 0)
            gfx.panel(surf, rr, (255, 255, 255), 30, (60, 150, 210), 5)
            spr = fish_sprite(100, (255, 200, 70))
            if d < 0:
                spr = pygame.transform.flip(spr, True, False)
            surf.blit(spr, spr.get_rect(center=(rr.centerx + 30 * d, rr.centery)))
            gfx.icon(surf, "back" if d < 0 else "next", (rr.centerx - 76 * d, rr.centery), 44, (60, 150, 210))

    def draw_example(self, surf, r):
        tr = {"cond": "incongruent" if self.level >= 3 else "congruent", "dir": 1, "dy": 0}
        self._row(surf, r.centerx, r.centery - 16, tr, 255, 72)
        pygame.draw.circle(surf, GOLD, (r.centerx, r.centery - 16), 46, 4)
        gfx.text(surf, "The middle one swims RIGHT: tap right", 26, INK, (r.centerx, r.bottom - 22), "center", "title")

    def bot(self, ok, rng):
        if self.state != "stim" or self.on_ms is None or self.now - self.on_ms < 550:
            return None
        d = self.trials[self.i]["dir"] * (1 if ok else -1)
        return ("key", pygame.K_RIGHT if d > 0 else pygame.K_LEFT, 6)


# ============================================================================= Hide & Seek Shells (MOT)
def shell_sprite(size):
    def paint(s, k):
        w, h = s.get_width(), s.get_height()
        ink = (110, 70, 60)
        dome = [(w * 0.5 + math.cos(a) * w * 0.44, h * 0.86 - math.sin(a) * h * 0.78) for a in
                [math.pi * i / 24 for i in range(25)]]
        pygame.draw.polygon(s, ink, dome)
        pygame.draw.polygon(s, ink, dome, int(8 * k))
        inner = [(w * 0.5 + math.cos(a) * w * 0.41, h * 0.84 - math.sin(a) * h * 0.74) for a in
                 [math.pi * i / 24 for i in range(25)]]
        pygame.draw.polygon(s, (250, 196, 170), inner)
        for i in range(1, 8):
            a = math.pi * i / 8
            pygame.draw.line(s, (230, 160, 140), (w * 0.5, h * 0.84),
                             (w * 0.5 + math.cos(a) * w * 0.38, h * 0.84 - math.sin(a) * h * 0.7), max(1, int(4 * k)))
        pygame.draw.rect(s, ink, (w * 0.04, h * 0.8, w * 0.92, h * 0.16), border_radius=int(10 * k))
        pygame.draw.rect(s, (236, 170, 150), (w * 0.06, h * 0.82, w * 0.88, h * 0.12), border_radius=int(8 * k))
        pygame.draw.circle(s, (255, 230, 220), (w * 0.34, h * 0.36), 7 * k)
    return gfx.ss_sprite(("shell", size), size, int(size * 0.8), paint)


def pearl_sprite(size):
    def paint(s, k):
        w = s.get_width()
        pygame.draw.circle(s, (170, 170, 200), (w / 2, w / 2), w * 0.46)
        pygame.draw.circle(s, (246, 244, 255), (w / 2, w / 2), w * 0.42)
        pygame.draw.circle(s, (255, 255, 255), (w * 0.38, w * 0.36), w * 0.13)
    return gfx.ss_sprite(("pearl", size), size, size, paint)


# level -> (shells, pearls, swaps, seconds per swap, two pairs at once)
SHELL_LEVELS = {1: (3, 1, 3, 0.95, False), 2: (3, 1, 5, 0.85, False), 3: (4, 1, 5, 0.75, False),
                4: (4, 1, 7, 0.65, False), 5: (4, 2, 5, 0.7, False), 6: (5, 2, 6, 0.62, False),
                7: (5, 2, 8, 0.55, False), 8: (5, 3, 6, 0.6, True), 9: (6, 3, 8, 0.52, True),
                10: (6, 3, 10, 0.46, True)}


class ShellGame(Exercise):
    family = "shell_game"
    TWISTS = {5: "Now there are TWO pearls to follow - keep your eyes on both!",
              8: "Three pearls - and two pairs of shells swap at the SAME time!"}

    def setup(self):
        self.n_shells, self.n_pearls, self.n_swaps, self.swap_t, self.double = SHELL_LEVELS[self.level]
        self.rounds = 3
        self.round = 0
        self.i = 0
        self.found_total = 0
        self.pearls_total = 0
        self.pick_ms = 0
        self._slow = False
        self._new_round()

    def _new_round(self):
        n = self.n_shells
        span = min(980, 200 * n)
        self.slots = [W // 2 - span // 2 + span * (j + 0.5) / n for j in range(n)]
        self.pos = list(range(n))                # shell j sits in slot pos[j]
        self.pearls = set(self.rng.sample(range(n), self.n_pearls))
        self.swaps = []
        for _ in range(self.n_swaps):
            a, b = self.rng.sample(range(n), 2)
            pair = [(a, b)]
            if self.double and n >= 4:
                rest = [j for j in range(n) if j not in (a, b)]
                c, d = self.rng.sample(rest, 2)
                pair.append((c, d))
            self.swaps.append(pair)
        self.state = "show"
        self.st = 0.0
        self.sw_i = 0
        self.picked = []
        self.lift = {j: 1.0 for j in range(n)}

    def backdrop(self):
        return scenery.beach(self.ctx)

    def instructions(self):
        if self.n_pearls == 1:
            return "Watch the shell with the pearl. Then tap where the pearl is hiding!"
        return f"Watch the {self.n_pearls} shells with pearls. Then tap ALL the shells hiding a pearl!"

    def progress(self):
        return (self.round + (1 if self.state == "reveal" else 0)) / self.rounds

    def on_begin(self):
        self.state = "show"
        self.st = 0.0

    def _shell_xy(self, j):
        """Current position of shell j (animated while swapping)."""
        x = self.slots[self.pos[j]]
        y = 490
        if self.state == "shuffle" and self.sw_i < len(self.swaps):
            k = gfx.ease_in_out(min(1.0, self.st / self.swap_t))
            for a, b in self.swaps[self.sw_i]:
                if j in (a, b):
                    other = b if j == a else a
                    x0, x1 = self.slots[self.pos[j]], self.slots[self.pos[other]]
                    x = x0 + (x1 - x0) * k
                    y = 490 + (-1 if j == a else 1) * 46 * math.sin(math.pi * k)
        return x, y

    def step(self):
        self.st += DT
        if self.state == "show":
            if self.st >= 1.9:
                self.state = "cover"
                self.st = 0.0
        elif self.state == "cover":
            k = min(1.0, self.st / 0.5)
            self.lift = {j: 1 - k for j in self.lift}
            if self.st >= 0.75:
                self.state = "shuffle"
                self.st = 0.0
                self.app.audio.play("whoosh", 0.35)
        elif self.state == "shuffle":
            if self.st >= self.swap_t:
                for a, b in self.swaps[self.sw_i]:
                    self.pos[a], self.pos[b] = self.pos[b], self.pos[a]
                self.sw_i += 1
                self.st = 0.0
                if self.sw_i >= len(self.swaps):
                    self.state = "pick"
                    self.pick_ms = self.now
                    self.speak("Where are the pearls?" if self.n_pearls > 1 else "Where is the pearl?")
                else:
                    self.app.audio.play("whoosh", 0.25)
        elif self.state == "pick":
            if self.now - self.pick_ms > 20000 and not self._slow:
                self._slow = True
                self.r["lapses"] += 1
        elif self.state == "reveal":
            k = min(1.0, self.st / 0.4)
            for j in self.lift:
                if j not in self.picked:
                    self.lift[j] = k
            if self.st >= 1.7:
                self.round += 1
                if self.round >= self.rounds:
                    self._score()
                else:
                    self._slow = False
                    self._new_round()

    def _hit_shell(self, pos):
        for j in range(self.n_shells):
            x, y = self._shell_xy(j)
            if pygame.Rect(x - 92, y - 140, 184, 180).collidepoint(pos):
                return j
        return None

    def on_press(self, pos):
        if self.state != "pick":
            return
        j = self._hit_shell(pos)
        if j is None or j in self.picked:
            return
        self.picked.append(j)
        self.lift[j] = 1.0
        rt = self.now - self.pick_ms
        self.r["rts"].append(rt)
        self.r["trials"] += 1
        if j in self.pearls:
            self.r["hits"] += 1
            self.r["correct"] += 1
            self.cheer((int(self._shell_xy(j)[0]), 400), "coin", (250, 250, 255))
        else:
            self.r["commissions"] += 1
            self.app.audio.play("denied", 0.4)
        if len(self.picked) >= self.n_pearls:
            found = len([p for p in self.picked if p in self.pearls])
            self.found_total += found
            self.pearls_total += self.n_pearls
            if found == self.n_pearls:
                self.show_banner("You found them!" if self.n_pearls > 1 else "You found it!", (60, 170, 100), 1.4)
            else:
                self.show_banner("Good watching! Look where they were.", (120, 130, 200), 1.6)
            self.state = "reveal"
            self.st = 0.0

    def _score(self):
        acc = self.found_total / max(1, self.pearls_total)
        self.r["targets"] = self.pearls_total
        self.r["omissions"] = self.pearls_total - self.found_total
        self.finish(acc, True, tracked=self.n_pearls, shells=self.n_shells, swaps=self.n_swaps)

    def outro_detail(self):
        return f"You found {self.found_total} of {self.pearls_total} pearls!"

    def draw_play(self, surf):
        order = sorted(range(self.n_shells), key=lambda j: self._shell_xy(j)[1])
        size = 180 if self.n_shells <= 4 else 158
        for j in order:
            x, y = self._shell_xy(j)
            lift = self.lift.get(j, 0.0)
            if j in self.pearls and lift > 0.05:
                p = pearl_sprite(64)
                surf.blit(p, p.get_rect(center=(int(x), int(y) - 20)))
            gfx.fill_alpha(surf, (int(x - size / 2), int(y) + 8, size, 22), (120, 90, 60, 60), 11)
            spr = shell_sprite(size)
            surf.blit(spr, spr.get_rect(midbottom=(int(x), int(y + 24 - lift * 115))))
        msg = None
        if self.state == "pick":
            left = self.n_pearls - len(self.picked)
            msg = "Tap the shell with the pearl!" if self.n_pearls == 1 else \
                f"Tap {left} more shell{'s' if left > 1 else ''}!"
        elif self.state == "show":
            msg = "Remember where the pearls are!" if self.n_pearls > 1 else "Remember where the pearl is!"
        elif self.state == "shuffle":
            msg = "Keep watching..."
        if msg:
            gfx.text(surf, msg, 38, WHITE, (W // 2, 186), "center", "title", shadow=(80, 60, 40), outline=2)

    def draw_example(self, surf, r):
        for j in range(3):
            x = r.x + r.w * (0.22 + 0.28 * j)
            if j == 1:
                p = pearl_sprite(34)
                surf.blit(p, p.get_rect(center=(int(x), r.centery + 18)))
            spr = shell_sprite(96)
            surf.blit(spr, spr.get_rect(midbottom=(int(x), r.centery + (-26 if j == 1 else 30))))
        gfx.text(surf, "Follow the pearl!", 26, INK, (r.centerx, r.bottom - 20), "center", "title")

    def bot(self, ok, rng):
        if self.state != "pick" or self.now - self.pick_ms < 500:
            return None
        if ok:
            left = [j for j in self.pearls if j not in self.picked]
        else:
            left = [j for j in range(self.n_shells) if j not in self.picked and j not in self.pearls] or \
                   [j for j in range(self.n_shells) if j not in self.picked]
        if not left:
            return None
        x, y = self._shell_xy(left[0])
        return ("press", (int(x), int(y) - 40), 14)


# ============================================================================= Find My Friend (search)
FRIENDS = ["panda", "tiger", "elephant", "frog", "penguin", "llama", "giraffe", "bear"]
SHORT = {"panda": "panda", "tiger": "tiger", "elephant": "elephant", "frog": "frog", "penguin": "penguin",
         "llama": "llama", "giraffe": "giraffe", "bear": "bear"}
HATS = {"red": (236, 80, 80), "blue": (70, 130, 236), "green": (80, 190, 110), "yellow": (250, 206, 60)}
BALLOONS = {"pink": (250, 130, 190), "orange": (255, 150, 60), "purple": (160, 110, 240), "white": (245, 245, 250)}
_INK = (60, 50, 80)


def friend_sprite(species, hat, balloon, size):
    """A crowd member: critter (about `size` px tall) with an optional hat and balloon."""
    key = ("friend", species, hat, balloon, size)

    def paint(s, k):
        w, h = s.get_width(), s.get_height()
        crit = scenery.critter(species, int(size * 0.86))
        cr = crit.get_rect(midbottom=(w * 0.44, h))
        s.blit(crit, cr)
        if balloon:
            bx, by = w * 0.86, cr.y + size * 0.12
            pygame.draw.line(s, (90, 90, 110), (bx, by + size * 0.13), (cr.right - size * 0.12, cr.y + cr.h * 0.62), 2)
            gfx.aacircle(s, _INK, (bx, by), size * 0.15)
            gfx.aacircle(s, BALLOONS[balloon], (bx, by), size * 0.135)
            gfx.aacircle(s, (255, 255, 255), (bx - size * 0.045, by - size * 0.05), size * 0.03)
        if hat:
            hx, hy = cr.centerx, cr.y + size * 0.02
            col = HATS[hat]
            pygame.draw.ellipse(s, _INK, (hx - size * 0.25, hy - size * 0.01, size * 0.5, size * 0.12))
            pygame.draw.ellipse(s, col, (hx - size * 0.23, hy + size * 0.005, size * 0.46, size * 0.09))
            pygame.draw.rect(s, _INK, (hx - size * 0.16, hy - size * 0.17, size * 0.32, size * 0.21), border_radius=8)
            pygame.draw.rect(s, col, (hx - size * 0.145, hy - size * 0.155, size * 0.29, size * 0.19), border_radius=6)
            pygame.draw.rect(s, (255, 255, 255), (hx - size * 0.145, hy - size * 0.03, size * 0.29, size * 0.035))
    return gfx.ss_sprite(key, int(size * 1.1), int(size * 1.12), paint, ss=1)


class FindFriend(Exercise):
    family = "find_friend"
    show_guide = False
    TWISTS = {3: "Now check TWO clues: the animal AND the colour of its hat!",
              7: "Three clues now: the animal, its hat AND its balloon!",
              9: "The crowd is moving around - look carefully!"}

    def setup(self):
        lv = self.level
        self.n_feat = 1 if lv <= 2 else (2 if lv <= 6 else 3)
        self.n_chars = [6, 8, 10, 12, 14, 16, 16, 18, 20, 22][lv - 1]
        self.moving = lv >= 9
        self.rounds = 3
        self.round = 0
        self.i = 0
        self.found = 0
        self.search_ms = []
        self.wrong = 0
        self._new_round()

    def _new_round(self):
        rng = self.rng
        sp = rng.sample(FRIENDS, 4 if self.n_feat > 1 else 6)
        hats = list(HATS)
        balloons = list(BALLOONS)
        tgt = {"species": sp[0], "hat": rng.choice(hats) if self.n_feat >= 2 else None,
               "balloon": rng.choice(balloons) if self.n_feat >= 3 else None}
        crowd = [dict(tgt)]
        tries = 0
        while len(crowd) < self.n_chars and tries < 500:
            tries += 1
            c = {"species": rng.choice(sp), "hat": rng.choice(hats) if self.n_feat >= 2 else None,
                 "balloon": rng.choice(balloons) if self.n_feat >= 3 else None}
            if self.n_feat >= 2 and rng.random() < 0.7:      # hard distractors share all but one clue
                c = dict(tgt)
                f = rng.choice([k for k in ("species", "hat", "balloon") if tgt[k] is not None])
                if f == "species":
                    c["species"] = rng.choice([s for s in sp if s != tgt["species"]])
                elif f == "hat":
                    c["hat"] = rng.choice([h for h in hats if h != tgt["hat"]])
                else:
                    c["balloon"] = rng.choice([b for b in balloons if b != tgt["balloon"]])
            if all(c[k] == tgt[k] for k in ("species", "hat", "balloon")):
                continue
            crowd.append(c)
        cols = 6 if self.n_chars <= 12 else 8
        rows = (len(crowd) + cols - 1) // cols
        cells = [(cx, cy) for cy in range(rows) for cx in range(cols)]
        rng.shuffle(cells)
        self.size = 128 if self.n_chars <= 12 else (112 if self.n_chars <= 16 else 100)
        area = pygame.Rect(70, 240, W - 140, 450)
        for c, (gx, gy) in zip(crowd, cells):
            c["x"] = area.x + (gx + 0.5) * area.w / cols + rng.uniform(-18, 18)
            c["y"] = area.y + (gy + 0.5) * area.h / rows + rng.uniform(-10, 10) + self.size * 0.42
            c["ph"] = rng.uniform(0, 6.28)
        self.crowd = crowd
        self.target = crowd[0]
        self.state = "search"
        self.st = 0.0
        self.board_ms = None
        self.flash_wrong = []
        if self.phase == "play":
            self.speak(self.clue_text())

    def clue_text(self):
        t = self.target
        nm = SHORT.get(t["species"], t["species"])
        s = f"Find the {nm}"
        if t["hat"]:
            s += f" with a {t['hat']} hat"
        if t["balloon"]:
            s += f" and a {t['balloon']} balloon"
        return s + "!"

    def backdrop(self):
        return scenery.plaza(self.ctx)

    def instructions(self):
        return "Read the clue card, then find that friend in the crowd and tap them!"

    def current_prompt(self):
        return self.clue_text() if self.phase == "play" else self.instructions()

    def progress(self):
        return (self.round + (1 if self.state == "found" else 0)) / self.rounds

    def on_begin(self):
        self.board_ms = None
        self.speak(self.clue_text())

    def _pos(self, c):
        x, y = c["x"], c["y"]
        if self.moving:
            x += 22 * math.sin(self.t * 0.6 + c["ph"])
            y += 6 * math.sin(self.t * 0.9 + c["ph"] * 1.3)
        return x, y

    def step(self):
        self.st += DT
        if self.state == "search" and self.board_ms is not None and self.now - self.board_ms > 25000:
            self.r["omissions"] += 1
            self.r["lapses"] += 1
            self.state = "found"
            self.st = 0.0
            self.show_banner("Here they are! Let's try another.", (120, 130, 200), 1.6)
        elif self.state == "found" and self.st > 1.4:
            self.round += 1
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_round()

    def on_press(self, pos):
        if self.state != "search" or self.board_ms is None:
            return
        best = None
        for c in self.crowd:
            x, y = self._pos(c)
            r = pygame.Rect(x - self.size * 0.45, y - self.size * 1.05, self.size * 0.9, self.size * 1.05)
            if r.collidepoint(pos):
                best = c
        if best is None:
            return
        if best is self.target:
            ms = self.now - self.board_ms
            self.search_ms.append(ms)
            self.r["rts"].append(ms)
            self.r["hits"] += 1
            self.r["correct"] += 1
            self.found += 1
            self.state = "found"
            self.st = 0.0
            x, y = self._pos(best)
            self.cheer((int(x), int(y - self.size * 0.5)), "correct", GOLD)
        else:
            self.wrong += 1
            self.r["commissions"] += 1
            self.flash_wrong.append((best, self.t))
            self.app.audio.play("denied", 0.4)

    def _score(self):
        self.r["targets"] = self.rounds
        self.r["trials"] = self.rounds
        acc = self.found / self.rounds
        per = [ms / 1000.0 / self.n_chars for ms in self.search_ms]
        spi = sum(per) / len(per) if per else None
        speed = 1.0 if spi is None else gfx.clamp((0.9 - spi) / 0.7, 0.2, 1.0)
        score = acc * (0.7 + 0.3 * speed) * (1 - 0.05 * min(4, self.wrong))
        self.finish(score, True, s_per_item=None if spi is None else round(spi, 3), clues=self.n_feat)

    def outro_detail(self):
        return f"You found {self.found} of {self.rounds} friends!"

    def draw_play(self, surf):
        if self.board_ms is None and self.phase == "play" and self.paused <= 0:
            self.board_ms = self.now
        for c in sorted(self.crowd, key=lambda c: c["y"]):
            x, y = self._pos(c)
            spr = friend_sprite(c["species"], c["hat"], c["balloon"], self.size)
            surf.blit(spr, spr.get_rect(midbottom=(int(x), int(y))))
            if self.state == "found" and c is self.target:
                gfx.aacircle(surf, GOLD, (int(x), int(y - self.size * 0.45)), int(self.size * 0.62), 6)
        for c, t0 in self.flash_wrong:
            if self.t - t0 < 0.6:
                x, y = self._pos(c)
                gfx.icon(surf, "cross", (int(x), int(y - self.size * 1.0)), 34, (200, 110, 120))
        # clue card
        t = self.target
        card = pygame.Rect(0, 0, 900, 118)
        card.midtop = (W // 2 + 10, 106)
        gfx.panel(surf, card, (255, 255, 255), 28, self.fam["color"], 5)
        spr = scenery.critter(t["species"], 96)
        surf.blit(spr, spr.get_rect(center=(card.x + 70, card.centery)))
        txt = self.clue_text()
        tw = card.w - 150 - (170 if t["hat"] else 0) - (70 if t["balloon"] else 0) + (90 if t["hat"] and not t["balloon"] else 0)
        size = gfx.fit_size(txt, 36, tw, "title", 22)
        if size < 28:
            gfx.text_block(surf, txt, 30, INK, (card.x + 132, card.y + 8, tw, card.h - 16), "title", align="left",
                           valign="center")
        else:
            gfx.text(surf, txt, size, INK, (card.x + 132, card.centery), "midleft", "title")
        cx = card.right - (150 if t["balloon"] else 90)
        if t["hat"]:
            pygame.draw.rect(surf, INK, (cx - 30, card.centery - 28, 60, 34), border_radius=10)
            pygame.draw.rect(surf, HATS[t["hat"]], (cx - 27, card.centery - 25, 54, 28), border_radius=8)
            pygame.draw.ellipse(surf, INK, (cx - 42, card.centery - 2, 84, 20))
            pygame.draw.ellipse(surf, HATS[t["hat"]], (cx - 40, card.centery, 80, 16))
        if t["balloon"]:
            bx = card.right - 50
            gfx.aacircle(surf, INK, (bx, card.centery - 10), 27)
            gfx.aacircle(surf, BALLOONS[t["balloon"]], (bx, card.centery - 10), 24)
            pygame.draw.line(surf, INK, (bx, card.centery + 16), (bx - 4, card.bottom - 8), 2)

    def draw_example(self, surf, r):
        xs = [r.x + r.w * f for f in (0.16, 0.39, 0.62, 0.85)]
        sp = ["panda", "tiger", "panda", "frog"]
        hats = ["blue", "red", "red", "red"] if self.n_feat >= 2 else [None] * 4
        for x, s, h in zip(xs, sp, hats):
            spr = friend_sprite(s, h, None, 92)
            surf.blit(spr, spr.get_rect(midbottom=(int(x), r.bottom - 8)))
        gfx.aacircle(surf, GOLD, (int(xs[2]), r.bottom - 52), 52, 4)

    def bot(self, ok, rng):
        if self.state != "search" or self.board_ms is None or self.now - self.board_ms < 900:
            return None
        if not ok and getattr(self, "_bot_miss", None) == self.round:
            ok = rng.random() < 0.6                       # after a wrong tap a child looks again
        if not ok:
            self._bot_miss = self.round
        c = self.target if ok else rng.choice([c for c in self.crowd if c is not self.target])
        x, y = self._pos(c)
        return ("press", (int(x), int(y - self.size * 0.45)), 30)


# ============================================================================= Count Through the Fog
DISTRACT = ["penguin", "elephant", "frog", "llama", "panda", "tiger", "giraffe", "bear"]


class FogCounter(Exercise):
    family = "fog_counter"
    show_guide = False
    TWISTS = {3: "Fog will roll in! Tap the firefly in the fog - then keep counting from where you were.",
              7: "The fog comes TWICE now. Hold on to your number!",
              9: "Count BOTH animals - you'll be asked about each one!"}

    def setup(self):
        lv = self.level
        self.two_kinds = lv >= 2
        self.fogs = 0 if lv <= 2 else (1 if lv <= 6 else 2)
        self.ask_both = lv >= 9
        self.cross_t = max(0.95, 1.7 - 0.08 * lv)
        self.overlap = 0.35 if lv <= 4 else (0.5 if lv <= 7 else 0.62)
        self.n_animals = [5, 6, 7, 7, 8, 8, 9, 9, 10, 11][lv - 1]
        self.fireflies = 1 if lv <= 5 else 2
        self.target = self.ctx.guide if self.ctx.guide in critters.SPECIES else "panda"
        others = [d for d in DISTRACT if d != self.target]
        self.other = self.rng.choice(others)
        self.rounds = 2
        self.round = 0
        self.i = 0
        self.scores = []
        self.fog_scores = []
        self._new_round()

    def _new_round(self):
        rng = self.rng
        n = self.n_animals
        if self.two_kinds:
            k = rng.randint(max(2, n // 2 - 1), n // 2 + 2)
            kinds = [self.target] * k + [self.other] * (n - k)
            rng.shuffle(kinds)
        else:
            kinds = [self.target] * n
        self.kinds = kinds
        self.walkers = []                  # [kind, start_time]
        self.next_i = 0
        self.clock = 0.0
        self.next_at = 0.4
        self.fog_at = sorted(rng.sample(range(2, n - 1), min(self.fogs, max(0, n - 3))))
        self.fog = 0.0                     # 0..1 fog cover
        self.fog_state = None              # None / "in" / "hold" / "out"
        self.flies = []
        self.fly_ms = 0
        self.state = "watch"
        self.st = 0.0
        self.questions = [self.target] + ([self.other] if self.ask_both else [])
        self.q = 0
        self.answers = []
        self.opts = []
        self.answer = 0
        self.ask_ms = None

    def backdrop(self):
        return scenery.meadow(self.ctx)

    def _name(self, sp, plural=True):
        nm = critters.NAMES.get(sp, sp)
        return nm + ("s" if plural and not nm.endswith("s") else "")

    def instructions(self):
        if not self.two_kinds:
            return f"Count the {self._name(self.target)} that hop over the fence!"
        s = f"Count only the {self._name(self.target)} - not the {self._name(self.other)}!"
        if self.ask_both:
            s = f"Count the {self._name(self.target)} AND the {self._name(self.other)}, separately!"
        if self.fogs:
            s += " If fog comes, tap the firefly, then keep counting."
        return s

    def progress(self):
        return (self.round + (0.5 if self.state == "ask" else 0)) / self.rounds

    def on_begin(self):
        self.st = 0.0

    def step(self):
        self.st += DT
        if self.state == "watch":
            if self.fog_state is None:
                self.clock += DT
                if self.next_i in self.fog_at and self.clock >= self.next_at and not self.walkers:
                    self.fog_at.remove(self.next_i)
                    self.fog_state = "in"
                    self.st = 0.0
                    self.app.audio.play("whoosh", 0.3)
                elif self.next_i < len(self.kinds) and self.clock >= self.next_at and self.next_i not in self.fog_at:
                    self.walkers.append([self.kinds[self.next_i], self.clock])
                    self.next_i += 1
                    self.next_at = self.clock + self.cross_t * (1 - self.overlap) + self.rng.uniform(0, 0.25)
                self.walkers = [w for w in self.walkers if self.clock - w[1] < self.cross_t]
                if self.next_i >= len(self.kinds) and not self.walkers:
                    self.state = "ask"
                    self._ask()
            else:
                self._fog_step()
        elif self.state == "done_round" and self.st > 1.6:
            self.round += 1
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_round()

    def _fog_step(self):
        if self.fog_state == "in":
            self.fog = min(1.0, self.st / 0.9)
            if self.st >= 0.9:
                self.fog_state = "hold"
                self.st = 0.0
                self.flies = [[self.rng.randint(300, W - 300), self.rng.randint(280, 520), False]
                              for _ in range(self.fireflies)]
                self.fly_ms = self.now
                self.speak("Tap the firefly!")
        elif self.fog_state == "hold":
            if all(f[2] for f in self.flies) or self.now - self.fly_ms > 5000:
                if not all(f[2] for f in self.flies):
                    self.r["omissions"] += 1
                self.fog_state = "out"
                self.st = 0.0
        elif self.fog_state == "out":
            self.fog = max(0.0, 1 - self.st / 0.9)
            if self.st >= 0.9:
                self.fog_state = None
                self.fog = 0.0
                self.next_at = self.clock + 0.3

    def _ask(self):
        sp = self.questions[self.q]
        right = self.kinds.count(sp)
        opts = {right}
        for d in (1, -1, 2, -2, 3):
            if len(opts) >= 4:
                break
            if right + d >= 0:
                opts.add(right + d)
        self.opts = sorted(opts)
        self.answer = right
        self.ask_ms = self.now
        self.speak(f"How many {self._name(sp)} hopped over the fence?")

    def _opt_rects(self):
        n = len(self.opts)
        bw, gap = 196, 28
        x0 = W // 2 - (n * bw + (n - 1) * gap) // 2
        return [pygame.Rect(x0 + i * (bw + gap), 452, bw, 160) for i in range(n)]

    def _choose(self, i):
        if self.state != "ask":
            return
        v = self.opts[i]
        rt = self.now - (self.ask_ms or self.now)
        self.r["rts"].append(rt)
        self.r["trials"] += 1
        sc = 1.0 if v == self.answer else (0.5 if abs(v - self.answer) == 1 else 0.0)
        if sc == 1.0:
            self.r["correct"] += 1
            self.cheer(None, "correct")
        else:
            self.app.audio.play("denied", 0.4)
        self.answers.append(sc)
        self.q += 1
        if self.q < len(self.questions):
            self._ask()
            return
        rs = sum(self.answers) / len(self.answers)
        self.scores.append(rs)
        if self.fogs:
            self.fog_scores.append(rs)
        msg = "Spot on!" if rs >= 1 else (f"It was {self.answer}. So close!" if rs > 0 else f"It was {self.answer}. Good try!")
        self.show_banner(msg, (60, 170, 100) if rs >= 1 else (120, 130, 200), 1.5)
        self.state = "done_round"
        self.st = 0.0

    def on_press(self, pos):
        if self.state == "watch" and self.fog_state == "hold":
            for f in self.flies:
                if not f[2] and math.hypot(pos[0] - f[0], pos[1] - f[1]) < 75:
                    f[2] = True
                    self.app.audio.play("coin", 0.6)
            return
        if self.state == "ask":
            for i, r in enumerate(self._opt_rects()):
                if r.collidepoint(pos):
                    self._choose(i)
                    return

    def on_key(self, key):
        if self.state == "ask" and pygame.K_1 <= key <= pygame.K_4:
            i = key - pygame.K_1
            if i < len(self.opts):
                self._choose(i)

    def _score(self):
        acc = sum(self.scores) / max(1, len(self.scores))
        self.r["targets"] = len(self.scores)
        self.finish(acc, True, count_acc=round(acc, 3), fog_rounds=len(self.fog_scores), interruptions=self.fogs)

    def outro_detail(self):
        good = sum(1 for s in self.scores if s >= 1)
        return f"Exact counts: {good} of {len(self.scores)}. Great focus!"

    def draw_play(self, surf):
        fy = 470
        for x in range(60, W - 40, 90):
            pygame.draw.rect(surf, (150, 104, 70), (x, fy - 70, 16, 96), border_radius=4)
        for y in (fy - 54, fy - 18):
            pygame.draw.rect(surf, (186, 136, 92), (40, y, W - 80, 14), border_radius=6)
        if self.state == "watch":
            for kind, t0 in self.walkers:
                k = (self.clock - t0) / self.cross_t
                x = -60 + (W + 120) * k
                hop = max(0.0, math.sin(math.pi * gfx.clamp((k - 0.35) / 0.3, 0, 1))) * 150
                bob = abs(math.sin(k * 14)) * 10
                spr = scenery.critter(kind, 150)
                surf.blit(spr, spr.get_rect(midbottom=(int(x), int(fy + 70 - hop - bob))))
        if self.fog > 0:
            fog = gfx.glow_sprite(360, (250, 250, 255), 0.95)
            for i, fx in enumerate((W * 0.15, W * 0.5, W * 0.85, W * 0.33, W * 0.67)):
                dx = (1 - self.fog) * (600 if i % 2 else -600)
                surf.blit(fog, fog.get_rect(center=(int(fx + dx), 380 + (i % 2) * 60)))
            gfx.fill_alpha(surf, (0, 100, W, H - 100), (240, 244, 250, int(200 * self.fog)))
            if self.fog_state == "hold":
                for fx, fyy, got in self.flies:
                    if not got:
                        gfx.glow(surf, (fx, fyy), 64, (200, 200, 80), 0.9)
                        gfx.aacircle(surf, (255, 240, 120), (fx, fyy), 15)
                        gfx.aacircle(surf, (90, 80, 60), (fx - 6, fyy - 15), 7)
                gfx.text(surf, "Tap the firefly!", 38, INK, (W // 2, 196), "center", "title")
        if self.state == "ask":
            sp = self.questions[self.q]
            card = pygame.Rect(0, 0, 960, 124)
            card.midtop = (W // 2, 150)
            gfx.panel(surf, card, (255, 255, 255), 28, self.fam["color"], 5)
            spr = scenery.critter(sp, 104)
            surf.blit(spr, spr.get_rect(center=(card.x + 72, card.centery)))
            q = f"How many {self._name(sp)} hopped over the fence?"
            gfx.text(surf, q, gfx.fit_size(q, 37, card.w - 180, "title"), INK, (card.x + 136, card.centery), "midleft",
                     "title")
            ui = self.app.ui
            for v, r in zip(self.opts, self._opt_rects()):
                rr = r.move(0, 4 if ui.held(r) else 0)
                gfx.panel(surf, rr, (255, 255, 255), 28, self.fam["color"], 6)
                gfx.text(surf, str(v), 76, INK, rr.center, "center", "title")
        elif self.state == "watch" and self.fog_state is None:
            gfx.text(surf, "Count in your head...", 32, WHITE, (W // 2, 140), "center", "title", shadow=(40, 80, 40),
                     outline=2)

    def draw_example(self, surf, r):
        spr = scenery.critter(self.target, 96)
        surf.blit(spr, spr.get_rect(midbottom=(int(r.x + r.w * 0.3), r.bottom - 8)))
        if self.two_kinds:
            spr2 = scenery.critter(self.other, 96)
            surf.blit(spr2, spr2.get_rect(midbottom=(int(r.x + r.w * 0.7), r.bottom - 8)))
            gfx.text(surf, "count", 28, (40, 150, 84), (int(r.x + r.w * 0.3), r.y + 22), "center", "title")
            gfx.text(surf, "skip", 28, (120, 120, 200), (int(r.x + r.w * 0.7), r.y + 22), "center", "title")

    def bot(self, ok, rng):
        if self.state == "watch" and self.fog_state == "hold":
            for f in self.flies:
                if not f[2]:
                    return ("press", (f[0], f[1]), 20)
        if self.state == "ask" and self.ask_ms is not None and self.now - self.ask_ms > 700:
            i = self.opts.index(self.answer)
            if not ok:
                i = (i + 1) % len(self.opts)
            return ("press", self._opt_rects()[i].center, 20)
        return None
