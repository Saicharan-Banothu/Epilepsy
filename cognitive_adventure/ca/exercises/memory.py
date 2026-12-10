"""Working-memory exercises.

MemoryPath     - Corsi block-tapping (visual-spatial span). Assessment mode runs the classic
                 staircase (2 trials per length, stop when both fail) to measure span.
SoundSequence  - serial recall of shapes that each play their own note (dual coding).
NBack          - 1-back / 2-back updating with landmark stamps.
"""
import math

import pygame

from .. import gfx
from ..art import critters
from ..cognitive import instruments
from ..config import W, H, WHITE, INK, INK_SOFT, GOLD, GREEN, TEAL
from .base import Exercise, stamp, DT
from .attention import _sigmoid

# 9 irregular stepping-stone positions (normalised) - a Corsi-style board
CORSI = [(0.08, 0.62), (0.22, 0.18), (0.30, 0.80), (0.45, 0.40), (0.56, 0.88), (0.62, 0.12), (0.74, 0.58),
         (0.90, 0.26), (0.93, 0.86)]
SPAN_BY_LEVEL = {1: 2, 2: 3, 3: 3, 4: 4, 5: 4, 6: 5, 7: 5, 8: 6, 9: 7, 10: 8}


# ============================================================================= Memory Path (Corsi)
class MemoryPath(Exercise):
    family = "memory_path"
    show_guide = False
    BOARD = pygame.Rect(150, 200, 980, 410)

    def setup(self):
        self.tiles = [(self.BOARD.x + x * self.BOARD.w, self.BOARD.y + y * self.BOARD.h) for x, y in CORSI]
        self.step_s = 0.95 - (self.level - 1) * 0.022
        if self.mode == "assess":
            self.span = 2
            self.trial_at_span = 0
            self.correct_at_span = 0
            self.best_span = 0
            self.total_trials = 0
        else:
            self.span = SPAN_BY_LEVEL[self.level]
            self.attempt = 1
        self.state = "ready"
        self.st = 0.0
        self.seq = []
        self.inp = []
        self.lit = None
        self.guide_at = None
        self.idle = 0.0
        self.best_prefix = 0.0
        self.success = False

    def instructions(self):
        return f"Watch {self.ctx.guide_name} hop on the stones, then tap the same stones in the same order!"

    def progress(self):
        if self.mode == "assess":
            return min(1.0, self.total_trials / 12)
        return (self.attempt - 1) / 2

    def on_begin(self):
        self._new_seq()

    def _new_seq(self):
        self.seq = self.rng.sample(range(9), min(9, self.span))
        self._show()

    def _show(self):
        self.state = "show"
        self.st = -0.6
        self.inp = []
        self.lit = None

    def step(self):
        self.st += DT
        if self.state == "show":
            i = int(self.st / self.step_s) if self.st >= 0 else -1
            if 0 <= i < len(self.seq):
                within = self.st - i * self.step_s
                tile = self.seq[i]
                if self.lit != tile and within < self.step_s * 0.72:
                    self.lit = tile
                    self.guide_at = tile
                    self.app.audio.play("tick", 0.7)
                elif within >= self.step_s * 0.72:
                    self.lit = None
            if self.st > self.step_s * len(self.seq) + 0.3:
                self.state = "recall"
                self.st = 0.0
                self.idle = 0.0
                self.lit = None
                self.guide_at = None
        elif self.state == "recall":
            self.idle += DT
            if self.idle > 12.0:
                self.lapse(12000, msg="Welcome back! Let's watch the path again.")
                self._show()
        elif self.state in ("good", "bad") and self.st > 1.2:
            self._after_trial(self.state == "good")

    def on_press(self, pos):
        if self.state != "recall" or pos is None:
            return
        for k, (x, y) in enumerate(self.tiles):
            if math.hypot(pos[0] - x, pos[1] - y) <= 62:
                self.idle = 0.0
                self.guide_at = k
                self.app.audio.play("tick", 0.8)
                n = len(self.inp)
                self.inp.append(k)
                if k != self.seq[n]:
                    self.best_prefix = max(self.best_prefix, n / len(self.seq))
                    self.state = "bad"
                    self.st = 0.0
                    self.app.audio.play("wrong", 0.6)
                elif len(self.inp) == len(self.seq):
                    self.best_prefix = 1.0
                    self.state = "good"
                    self.st = 0.0
                    self.cheer((x, y - 40), "correct")
                return

    def _after_trial(self, ok):
        self.r["trials"] += 1
        if ok:
            self.r["correct"] += 1
        if self.mode == "assess":
            self.total_trials += 1
            self.trial_at_span += 1
            if ok:
                self.correct_at_span += 1
                self.best_span = max(self.best_span, self.span)
            if self.trial_at_span >= 2:
                if self.correct_at_span == 0 or self.span >= 9 or self.total_trials >= 14:
                    self._finish_assess()
                    return
                self.span += 1
                self.trial_at_span = 0
                self.correct_at_span = 0
                self.show_banner(f"Great! Now {self.span} stones!", GREEN, 1.4)
            self._new_seq()
            return
        if ok:
            self.success = True
            self._finish_game()
        elif self.attempt == 1:
            self.attempt = 2
            self.show_banner("Let's try another path!", TEAL, 1.4)
            self._new_seq()
        else:
            self._finish_game()

    def _finish_game(self):
        if self.success:
            score = 1.0 if self.attempt == 1 else 0.8
        else:
            score = 0.6 * self.best_prefix
        self.finish(score, self.success, span=self.span if self.success else self.span - 1)

    def _finish_assess(self):
        span = max(1, self.best_span)
        m, sd = instruments.norm("corsi_span", self.age)
        self.finish(_sigmoid(1.1 + 0.9 * (span - m) / sd), True, span=span)

    def outro_text(self, score, passed):
        if self.mode == "assess":
            return f"You remembered paths of {self.best_span} stones!"
        return super().outro_text(score, passed)

    def draw_play(self, surf):
        B = self.BOARD
        # path on a little map
        mapr = B.inflate(70, 60)
        pygame.draw.rect(surf, (232, 222, 190), mapr, border_radius=30)
        pygame.draw.rect(surf, gfx.darker(self.ctx.accent, 0.7), mapr, 5, border_radius=30)
        for k, (x, y) in enumerate(self.tiles):
            lit = self.lit == k or (self.state in ("recall", "good", "bad") and k in self.inp[-1:])
            col = gfx.lighter(self.ctx.accent, 0.15)
            pygame.draw.ellipse(surf, (150, 130, 100), (x - 58, y - 30, 116, 72))
            pygame.draw.ellipse(surf, gfx.darker(col, 0.7), (x - 54, y - 34, 108, 66))
            pygame.draw.ellipse(surf, col if not lit else (255, 226, 120), (x - 54, y - 40, 108, 66))
            if lit:
                pygame.draw.ellipse(surf, (255, 246, 200), (x - 54, y - 40, 108, 66), 5)
        if self.guide_at is not None:
            x, y = self.tiles[self.guide_at]
            hop = 0 if self.reduce_motion else abs(math.sin(self.t * 7)) * 8
            critters.draw_critter(surf, self.ctx.guide, (x, y - 68 - hop), 82, "happy" if self.state == "good" else "awake", self.t)
        msg = {"show": "Watch carefully...", "recall": "Your turn! Tap the stones in order",
               "good": "Perfect path!", "bad": "Oops! That's not the path"}.get(self.state)
        if msg:
            gfx.text(surf, msg, 30, WHITE, (W // 2, 134), "center", "title", shadow=(0, 0, 0), outline=2)
        if self.state == "recall":
            for j in range(len(self.seq)):
                done = j < len(self.inp)
                pygame.draw.circle(surf, GOLD if done else (90, 100, 150), (W // 2 - (len(self.seq) - 1) * 18 + j * 36, H - 40), 12)

    def draw_example(self, surf, r):
        pts = [(r.x + 80, r.centery + 20), (r.x + 220, r.centery - 30), (r.x + 360, r.centery + 26)]
        for j, (x, y) in enumerate(pts):
            pygame.draw.ellipse(surf, gfx.lighter(self.ctx.accent, 0.15), (x - 44, y - 26, 88, 52))
            gfx.text(surf, str(j + 1), 26, INK, (x, y), "center", "title")
        pygame.draw.lines(surf, INK_SOFT, False, pts, 3)


# ============================================================================= Song of Shapes
class SoundSequence(Exercise):
    family = "sound_sequence"

    def setup(self):
        lv = self.level
        self.n_sym = 4 if lv <= 3 else (5 if lv <= 6 else 6)
        self.length = min(7, 3 + (lv - 1) // 2)
        self.step_s = 1.0 - lv * 0.035
        seq = [self.rng.randrange(self.n_sym) for _ in range(self.length)]
        for i in range(1, len(seq)):
            if seq[i] == seq[i - 1] and self.rng.random() < 0.75:
                seq[i] = (seq[i] + self.rng.randrange(1, self.n_sym)) % self.n_sym
        self.seq = seq
        self.attempt = 1
        self.state = "ready"
        self.st = 0.0
        self.shown = -1
        self.inp = []
        self.idle = 0.0
        self.best_prefix = 0.0

    def instructions(self):
        return "Watch and listen to the shapes, then tap them in the same order!"

    def progress(self):
        return len(self.inp) / len(self.seq) if self.state == "recall" else 0.0

    def on_begin(self):
        self._show()

    def _show(self):
        self.state = "show"
        self.st = -0.5
        self.shown = -1
        self.inp = []

    def step(self):
        self.st += DT
        if self.state == "show":
            i = int(self.st / self.step_s) if self.st >= 0 else -1
            if 0 <= i < len(self.seq) and i != self.shown:
                self.shown = i
                self.app.audio.play(f"mem{self.seq[i]}")
            if self.st > self.step_s * len(self.seq) + 0.4:
                self.state = "recall"
                self.st = 0.0
                self.idle = 0.0
        elif self.state == "recall":
            self.idle += DT
            if self.idle > 12.0:
                self.lapse(12000, msg="Welcome back! Let's watch and listen again.")
                self._show()
        elif self.state == "retry" and self.st > 1.3:
            self._show()
        elif self.state in ("good", "bad") and self.st > 1.2:
            ok = self.state == "good"
            self.r["trials"] = self.attempt
            self.r["correct"] = 1 if ok else 0
            score = (1.0 if self.attempt == 1 else 0.75) if ok else 0.6 * self.best_prefix
            self.finish(score, ok, length=self.length)

    def _rects(self):
        bw = 150 if self.n_sym <= 5 else 136
        gap = 18
        total = self.n_sym * bw + (self.n_sym - 1) * gap
        x0 = W // 2 - total // 2
        return [pygame.Rect(x0 + i * (bw + gap), 440, bw, 150) for i in range(self.n_sym)]

    def on_press(self, pos):
        if self.state != "recall" or pos is None:
            return
        for s, r in enumerate(self._rects()):
            if r.collidepoint(pos):
                self._tap(s)
                return

    def on_key(self, key):
        if self.state == "recall" and pygame.K_1 <= key <= pygame.K_6:
            s = key - pygame.K_1
            if s < self.n_sym:
                self._tap(s)

    def _tap(self, s):
        self.idle = 0.0
        self.app.audio.play(f"mem{s}")
        pos = len(self.inp)
        self.inp.append(s)
        if s != self.seq[pos]:
            self.best_prefix = max(self.best_prefix, pos / len(self.seq))
            if self.attempt == 1:
                self.attempt = 2
                self.state = "retry"
                self.st = 0.0
                self.app.audio.play("wrong", 0.5)
            else:
                self.state = "bad"
                self.st = 0.0
                self.app.audio.play("wrong", 0.6)
            return
        if len(self.inp) == len(self.seq):
            self.best_prefix = 1.0
            self.state = "good"
            self.st = 0.0
            self.cheer((W // 2, 280), "star")

    def draw_play(self, surf):
        n = len(self.seq)
        slot = 120
        x0 = W // 2 - (n * slot) // 2 + slot // 2
        for i in range(n):
            cx, cy = x0 + i * slot, 290
            pygame.draw.circle(surf, (36, 44, 92), (cx, cy), 52)
            pygame.draw.circle(surf, gfx.lighter(self.ctx.accent, 0.2), (cx, cy), 52, 3)
            sym, pop = None, 1.0
            if self.state == "show" and i == self.shown:
                sym = self.seq[i]
                local = self.st - i * self.step_s
                pop = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, local / 0.2))
                if local > self.step_s * 0.8:
                    pop = max(0.0, 1 - (local - self.step_s * 0.8) / (self.step_s * 0.2))
            elif self.state in ("recall", "good", "bad", "retry") and i < len(self.inp):
                sym = self.inp[i]
            if sym is not None and pop > 0.05:
                gfx.mem_shape(surf, gfx.MEM_SHAPES[sym], (cx, cy), int(40 * pop), gfx.MEM_COLORS[sym])
        msg = {"show": "Watch and listen...", "recall": "Your turn! Tap them in the same order",
               "retry": "Oops! Let's watch it once more", "good": "Perfect memory!", "bad": "Good try!"}.get(self.state)
        if msg:
            gfx.text(surf, msg, 30, WHITE, (W // 2, 170), "center", "title", shadow=(0, 0, 0), outline=2)
        if self.state == "recall":
            ui = self.app.ui
            for s, br in enumerate(self._rects()):
                held = ui.held(br)
                rr = br.move(0, 5 if held else 0)
                gfx.panel(surf, rr, (242, 244, 255), 24, gfx.MEM_COLORS[s], 4)
                gfx.mem_shape(surf, gfx.MEM_SHAPES[s], rr.center, 44, gfx.MEM_COLORS[s])

    def draw_example(self, surf, r):
        for j, s in enumerate((0, 2, 1)):
            x = r.x + 80 + j * 110
            gfx.mem_shape(surf, gfx.MEM_SHAPES[s], (x, r.centery), 30, gfx.MEM_COLORS[s])
            gfx.text(surf, str(j + 1), 18, INK_SOFT, (x, r.centery + 46), "center", "bold")
        gfx.icon(surf, "music", (r.right - 70, r.centery), 50, (150, 110, 240))


# ============================================================================= Same as Before? (N-back)
class NBack(Exercise):
    family = "n_back"

    def setup(self):
        lv = self.level
        self.N = 1 if lv <= 6 else 2
        self.n = 14 + lv
        self.show_ms = int(3200 - lv * 100)
        pool = [self.ctx.landmark] + self.ctx.landmarks_nearby(5, self.rng)
        self.pool = pool[:6] if len(pool) >= 3 else ["hills_green", "skyline_modern", "pyramids"]
        seq = []
        for i in range(self.n + self.N):
            if i >= self.N and self.rng.random() < 0.33:
                seq.append(seq[i - self.N])
            else:
                choices = [p for p in self.pool if i < self.N or p != seq[i - self.N]]
                seq.append(self.rng.choice(choices))
        self.seq = seq
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.on_ms = None
        self.miss_run = 0
        self.fb = None

    def instructions(self):
        if self.N == 1:
            return "Is this stamp the SAME as the one just before? Tap Same or Different!"
        return "Is this stamp the SAME as the one TWO stamps ago? Tap Same or Different!"

    def progress(self):
        return max(0, self.i) / len(self.seq)

    def on_begin(self):
        self.st = 0.0

    def _is_match(self, i):
        return i >= self.N and self.seq[i] == self.seq[i - self.N]

    def step(self):
        self.st += DT
        if self.state == "gap" and self.st > 0.5:
            self.i += 1
            if self.i >= len(self.seq):
                self._score()
                return
            self.state = "show"
            self.st = 0.0
            self.on_ms = None
        elif self.state == "show":
            if self.i < self.N and self.st > 1.6:
                self.state, self.st = "gap", 0.0
            elif self.i >= self.N and self.on_ms is not None and self.now - self.on_ms > self.show_ms:
                self.r["omissions"] += 1
                self.r["trials"] += 1
                self.miss_run += 1
                if self.miss_run >= 3:
                    self.miss_run = 0
                    self.lapse(self.show_ms * 3)
                self.state, self.st = "gap", 0.0

    def _buttons(self):
        return pygame.Rect(W // 2 - 380, 540, 340, 96), pygame.Rect(W // 2 + 40, 540, 340, 96)

    def _respond(self, same):
        if self.state != "show" or self.i < self.N or self.on_ms is None:
            return
        rt = self.now - self.on_ms
        match = self._is_match(self.i)
        ok = same == match
        self.r["trials"] += 1
        self.r["rts"].append(rt)
        self.miss_run = 0
        if match:
            self.r["targets"] += 1
            if same:
                self.r["hits"] += 1
        else:
            self.r["nontargets"] += 1
            if same:
                self.r["commissions"] += 1
        if ok:
            self.r["correct"] += 1
            self.cheer(None, "coin")
        else:
            self.app.audio.play("denied", 0.45)
        self.fb = (ok, self.t)
        self.state, self.st = "gap", 0.0

    def on_press(self, pos):
        if pos is None:
            return
        a, b = self._buttons()
        if a.collidepoint(pos):
            self._respond(True)
        elif b.collidepoint(pos):
            self._respond(False)

    def on_key(self, key):
        if key in (pygame.K_LEFT, pygame.K_1, pygame.K_s):
            self._respond(True)
        elif key in (pygame.K_RIGHT, pygame.K_2, pygame.K_d):
            self._respond(False)

    def _score(self):
        need = len(self.seq) - self.N
        self.finish(self.r["correct"] / max(1, need), True, n_back=self.N)

    def draw_play(self, surf):
        cx, cy = W // 2, 330
        fr = pygame.Rect(0, 0, 290, 290)
        fr.center = (cx, cy)
        gfx.panel(surf, fr, (34, 40, 84), 32, gfx.lighter(self.ctx.accent, 0.2), 5)
        # small trail of the previous stamps (fades: memory, not a cheat - shown only as blanks)
        for j in range(self.N):
            x = cx - 250 - j * 110
            pygame.draw.rect(surf, (60, 70, 120), (x - 45, cy - 45, 90, 90), border_radius=14)
            gfx.text(surf, "?", 40, (150, 160, 210), (x, cy), "center", "title")
            gfx.text(surf, "1 before" if j == 0 else "2 before", 18, (200, 206, 240), (x, cy + 64), "center", "bold")
        if self.state == "show" and 0 <= self.i < len(self.seq) and (self.on_ms is not None or self.paused <= 0):
            if self.on_ms is None:
                self.on_ms = self.now
            k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, (self.now - self.on_ms) / 170))
            stamp(surf, self.seq[self.i], (cx, cy), int(240 * k))
            if self.i < self.N:
                gfx.text(surf, "Remember this one!", 28, WHITE, (cx, cy + 180), "center", "title", shadow=(0, 0, 0))
        ui = self.app.ui
        a, b = self._buttons()
        active = self.state == "show" and self.i >= self.N
        for rect, lab, ic, col in ((a, "Same!", "check", (60, 170, 100)), (b, "Different", "cross", (90, 120, 220))):
            held = active and ui.held(rect)
            rr = rect.move(0, 5 if held else 0)
            c = col if active else (110, 116, 150)
            pygame.draw.rect(surf, gfx.darker(c, 0.7), rect.move(0, 6), border_radius=22)
            pygame.draw.rect(surf, c, rr, border_radius=22)
            gfx.icon(surf, ic, (rr.x + 56, rr.centery), 40, WHITE)
            gfx.text(surf, lab, 34, WHITE, (rr.x + 94, rr.centery), "midleft", "title")
        if self.fb and self.t - self.fb[1] < 0.5:
            gfx.icon(surf, "check" if self.fb[0] else "cross", (cx + 170, cy - 150), 54,
                     GREEN if self.fb[0] else (200, 120, 130))

    def draw_example(self, surf, r):
        a = self.pool[0]
        stamp(surf, a, (r.x + 80, r.centery), 90)
        gfx.icon(surf, "next", (r.x + 160, r.centery), 34, INK_SOFT)
        stamp(surf, a, (r.x + 240, r.centery), 90)
        gfx.text(surf, "Same!", 26, (40, 150, 84), (r.x + 360, r.centery), "center", "title")
