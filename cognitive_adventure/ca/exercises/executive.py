"""Cognitive flexibility: Switch Sort (Dimensional Change Card Sort, Zelazo 2006).

Cards are sorted by COLOUR or by SHAPE. The pre-switch block teaches one rule, the post-switch
block reverses it, and the mixed block cues the rule on every card (the hardest part).
Colours are yellow/blue (safe for colour-blind children).
"""
import pygame

from .. import gfx
from ..config import W, H, WHITE, INK, INK_SOFT, GREEN
from .base import Exercise, DT

YELLOW, BLUE = (255, 196, 40), (66, 150, 245)
CARD_COLS = [YELLOW, BLUE]
CARD_SHAPES = ["star", "heart"]
RULE_TEXT = {"color": "COLOUR game", "shape": "SHAPE game"}


class SwitchSort(Exercise):
    family = "switch_sort"

    def setup(self):
        lv = self.level
        first = "color" if self.mode == "assess" or self.rng.random() < 0.5 else "shape"
        second = "shape" if first == "color" else "color"
        if self.mode == "assess":
            blocks = [(first, 6), (second, 6), ("mixed", 8)]
        elif lv <= 3:
            blocks = [(first, 4), (second, 4)]
        elif lv <= 6:
            blocks = [(first, 3), (second, 3), ("mixed", 6)]
        else:
            blocks = [(first, 2), (second, 2), ("mixed", 8 + (lv - 7) * 2)]
        self.blocks = blocks
        self.trials = []
        for bi, (rule, n) in enumerate(blocks):
            prev = None
            for j in range(n):
                if rule == "mixed":
                    r = self.rng.choice(["color", "shape"])
                    if j == 0:
                        r = first
                else:
                    r = rule
                card = self.rng.choice([(0, 1), (1, 0)])       # conflict cards: blue star / yellow heart
                self.trials.append({"block": bi, "rule": r, "card": card, "switch": prev is not None and r != prev})
                prev = r
        self.i = -1
        self.state = "between"
        self.st = 0.0
        self.on_ms = None
        self.fly = None
        self.fb = None
        self.block_acc = {}

    def instructions(self):
        return "Put each card in the right box. Look at the sign: COLOUR game or SHAPE game!"

    def progress(self):
        return max(0, self.i) / len(self.trials)

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= len(self.trials):
            self._score()
            return
        tr = self.trials[self.i]
        prev_block = self.trials[self.i - 1]["block"] if self.i > 0 else None
        if prev_block != tr["block"]:
            rule = self.blocks[tr["block"]][0]
            if rule == "mixed":
                msg = "Now the game can change on every card - watch the sign!"
            elif rule == "color":
                msg = "Let's play the COLOUR game! Yellow ones here, blue ones there."
            else:
                msg = "Let's play the SHAPE game! Stars here, hearts there."
            self.show_banner(msg, (90, 160, 110), 2.4)
            self.speak(msg)
            self.paused = 1.6
        elif tr["rule"] != self.trials[self.i - 1]["rule"]:
            self.speak("Colour!" if tr["rule"] == "color" else "Shape!")
        self.state = "show"
        self.on_ms = None
        self.st = 0.0

    def _target(self, tr):
        shape_i, col_i = tr["card"]
        return col_i if tr["rule"] == "color" else shape_i

    def step(self):
        self.st += DT
        if self.state == "show" and self.on_ms is not None and self.now - self.on_ms > 9000:
            self.lapse(self.now - self.on_ms)
            self.on_ms = None
        elif self.state == "fly" and self.st > 0.7:
            self.state = "between"
            self.st = 0.0
        elif self.state == "between" and self.st > 0.15:
            self._next()

    def _trays(self):
        return pygame.Rect(150, 400, 330, 250), pygame.Rect(W - 480, 400, 330, 250)

    def _choose(self, side):
        if self.state != "show" or self.on_ms is None:
            return
        tr = self.trials[self.i]
        ok = side == self._target(tr)
        rt = self.now - self.on_ms
        tr["ok"], tr["rt"] = ok, rt
        self.r["trials"] += 1
        self.r["rts"].append(rt)
        if ok:
            self.r["correct"] += 1
            self.cheer(None, "coin")
        else:
            self.app.audio.play("denied", 0.5)
        self.fb = (ok, self.t, tr["rule"])
        self.fly = side
        self.state = "fly"
        self.st = 0.0

    def on_press(self, pos):
        if pos is None:
            return
        a, b = self._trays()
        if a.collidepoint(pos):
            self._choose(0)
        elif b.collidepoint(pos):
            self._choose(1)

    def on_key(self, key):
        if key in (pygame.K_LEFT, pygame.K_a, pygame.K_1):
            self._choose(0)
        elif key in (pygame.K_RIGHT, pygame.K_d, pygame.K_2):
            self._choose(1)

    def _score(self):
        def acc(bi):
            t = [x for x in self.trials if x["block"] == bi and "ok" in x]
            return sum(1 for x in t if x["ok"]) / len(t) if t else None
        pre_acc, post_acc = acc(0), acc(1)
        mixed = acc(2) if len(self.blocks) > 2 else None
        sw = [x["rt"] for x in self.trials if x["block"] == 2 and x.get("switch") and x.get("ok")]
        rp = [x["rt"] for x in self.trials if x["block"] == 2 and not x.get("switch") and x.get("ok")]
        cost = int(sum(sw) / len(sw) - sum(rp) / len(rp)) if sw and rp else None
        score = mixed if mixed is not None else (post_acc if post_acc is not None else 0.0)
        self.finish(score, score >= 0.5, pre_acc=pre_acc, post_acc=post_acc, mixed_acc=mixed, switch_cost_ms=cost)

    def _card(self, surf, center, card, size=1.0):
        r = pygame.Rect(0, 0, int(150 * size), int(190 * size))
        r.center = center
        gfx.panel(surf, r, (255, 255, 255), int(20 * size), (210, 214, 236), 4)
        gfx.mem_shape(surf, CARD_SHAPES[card[0]], r.center, int(52 * size), CARD_COLS[card[1]])

    def draw_play(self, surf):
        ui = self.app.ui
        a, b = self._trays()
        for side, tray in enumerate((a, b)):
            held = self.state == "show" and ui.held(tray)
            rr = tray.move(0, 5 if held else 0)
            pygame.draw.rect(surf, (120, 86, 60), rr.move(0, 8), border_radius=28)
            pygame.draw.rect(surf, (176, 132, 92), rr, border_radius=28)
            pygame.draw.rect(surf, (210, 170, 120), rr.inflate(-24, -24), border_radius=20)
            key = (0, 0) if side == 0 else (1, 1)           # yellow star / blue heart
            self._card(surf, (rr.centerx, rr.centery - 10), key, 0.85)
        if 0 <= self.i < len(self.trials):
            tr = self.trials[self.i]
            rule = tr["rule"]
            sign = pygame.Rect(0, 0, 400, 84)
            sign.center = (W // 2, 178)
            col = (240, 150, 70) if rule == "color" else (90, 170, 120)
            gfx.panel(surf, sign, col, 40, WHITE, 4)
            if rule == "color":
                for j, c in enumerate((YELLOW, BLUE)):
                    pygame.draw.circle(surf, c, (sign.x + 44 + j * 28, sign.centery), 16)
                    pygame.draw.circle(surf, WHITE, (sign.x + 44 + j * 28, sign.centery), 16, 2)
            else:
                gfx.mem_shape(surf, "star", (sign.x + 44, sign.centery), 16, (250, 250, 250))
                gfx.mem_shape(surf, "heart", (sign.x + 76, sign.centery), 16, (250, 250, 250))
            gfx.text(surf, RULE_TEXT[rule], 34, WHITE, (sign.x + 108, sign.centery), "midleft", "title")
            if self.state == "show":
                if self.on_ms is None and self.paused <= 0:
                    self.on_ms = self.now
                self._card(surf, (W // 2, 420), tr["card"], 1.15)
            elif self.state == "fly" and self.fly is not None:
                k = gfx.ease_out_cubic(min(1, self.st / 0.35))
                tx = (a if self.fly == 0 else b).centerx
                x = W // 2 + (tx - W // 2) * k
                y = 420 + (520 - 420) * k
                self._card(surf, (x, y), tr["card"], 1.15 - 0.5 * k)
        if self.fb and self.t - self.fb[1] < 0.9:
            ok, _, rule = self.fb
            msg = "Yes!" if ok else f"Oops - it's the {RULE_TEXT[rule]}!"
            gfx.text(surf, msg, 30, WHITE, (W // 2, 640), "center", "title", shadow=(0, 0, 0), outline=2)

    def draw_example(self, surf, r):
        self._card(surf, (r.x + 70, r.centery), (0, 0), 0.55)
        self._card(surf, (r.right - 70, r.centery), (1, 1), 0.55)
        self._card(surf, (r.centerx, r.centery), (0, 1), 0.6)
        gfx.text(surf, "COLOUR: blue goes with blue", 18, INK_SOFT, (r.centerx, r.y + 14), "center", "bold")
        gfx.text(surf, "SHAPE: star goes with star", 18, INK_SOFT, (r.centerx, r.bottom - 14), "center", "bold")
