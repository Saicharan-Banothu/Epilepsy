"""Memory quests.

Backpack     - Pack the Backpack: list memory (pictures + spoken names) with strategy coaching
               (say it again in your head, group the things). Higher levels: order matters, a short
               distraction before packing, and 'pack everything EXCEPT the food' (working with memory).
LittleChef   - Little Chef: remember and follow a recipe's steps in order - the everyday skill parents
               rate most often ("forgets instructions with two or three steps"). Later: reverse order
               ("upside-down recipes") and amounts ("TWO tomatoes").
PostcardRecall - Postcard Memory: pictures shown on a postcard at the START of the stage are recalled at
               the last gate, minutes later (delayed recall). When played on its own it shows the card
               itself and fills the wait with a short bubble game.
"""
import math

import pygame

from .. import gfx
from ..art import things
from ..config import W, H, WHITE, INK, INK_SOFT, GOLD, GREEN
from .base import Exercise, DT
from . import scenery

TIPS = [
    ("Say it again!", "Say the names again and again in your head while you wait."),
    ("Make groups!", "Put them in groups in your head - like 'two foods and two toys'."),
    ("Make a picture!", "Imagine all the things together in one funny picture."),
]


def grid_rects(n, top, bottom, max_cols=6, cell=150, gap=22):
    cols = min(max_cols, n) if n <= max_cols else math.ceil(n / math.ceil(n / max_cols))
    rows = math.ceil(n / cols)
    cell = min(cell, int((bottom - top - (rows - 1) * gap) / rows))
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        row_n = min(cols, n - r * cols)
        xr = W // 2 - (row_n * cell + (row_n - 1) * gap) // 2
        out.append(pygame.Rect(xr + c * (cell + gap), top + r * (cell + gap), cell, cell))
    return out


def item_tile(surf, rect, name, ui, state="idle", label=True, col=(120, 150, 230)):
    held = ui.held(rect) and state == "idle"
    rr = rect.move(0, 4 if held else 0)
    edge = {"idle": col, "right": (70, 190, 110), "wrong": (200, 120, 140), "used": (190, 196, 214),
            "missed": (240, 180, 60)}[state]
    gfx.panel(surf, rr, (255, 255, 255) if state != "used" else (236, 238, 246), 26, edge, 5 if state == "idle" else 7)
    size = int(rr.h * (0.62 if label else 0.78))
    things.draw(surf, name, (rr.centerx, rr.y + rr.h * (0.42 if label else 0.5)), size,
                alpha=120 if state == "used" else 255)
    if label:
        lab = things.label(name)
        gfx.text(surf, lab, gfx.fit_size(lab, 24, rr.w - 14, "title", 16), INK, (rr.centerx, rr.bottom - 20), "center",
                 "title")
    if state == "right":
        gfx.icon(surf, "check", (rr.right - 22, rr.y + 22), 32, GREEN)
    elif state == "missed":
        gfx.icon(surf, "star", (rr.right - 22, rr.y + 22), 30, GOLD)


def _room_deco(s):
    w, h = s.get_size()
    for y in range(0, 560, 36):
        pygame.draw.line(s, (236, 214, 190), (0, y), (w, y), 2)
    pygame.draw.rect(s, (170, 120, 80), (0, 560, w, h - 560))
    for x in range(0, w, 120):
        pygame.draw.line(s, (150, 104, 70), (x, 560), (x, h), 3)
    pygame.draw.rect(s, (130, 90, 60), (0, 552, w, 12))


def _kitchen_deco(s):
    w, h = s.get_size()
    for y in range(0, 440, 56):
        for x in range((y // 56) % 2 * 28, w, 56):
            pygame.draw.rect(s, (236, 244, 250), (x + 2, y + 2, 52, 52), border_radius=6)
    pygame.draw.rect(s, (200, 150, 100), (0, 440, w, h - 440))
    pygame.draw.rect(s, (230, 190, 140), (0, 440, w, 22))
    for x in range(60, w, 260):
        pygame.draw.rect(s, (180, 130, 90), (x, 500, 200, 200), border_radius=10)
        pygame.draw.circle(s, (240, 210, 150), (x + 100, 560), 8)


# ============================================================================= Pack the Backpack
# level -> (list length, choices, order matters, distraction before packing, 'except food' rule)
PACK_LEVELS = {1: (2, 6, False, False, False), 2: (3, 6, False, False, False), 3: (3, 8, False, False, False),
               4: (4, 8, False, False, False), 5: (4, 9, True, False, False), 6: (5, 10, False, False, False),
               7: (5, 10, False, True, False), 8: (5, 10, True, True, False), 9: (6, 12, False, True, True),
               10: (6, 12, True, True, True)}


class Backpack(Exercise):
    family = "backpack"
    show_guide = False
    TWISTS = {5: "Now pack the things in the SAME ORDER you saw them!",
              7: "A butterfly will fly by before you pack. Tap it - and keep the list in your head!",
              9: "Tricky one: pack everything EXCEPT the food!"}

    def setup(self):
        self.n, self.n_choice, self.ordered, self.delay, self.except_food = PACK_LEVELS[self.level]
        self.rounds = 2
        self.round = 0
        self.i = 0
        self.scores = []
        self.best_span = 0
        cog = getattr(self.app, "cog", None)
        hint = cog is not None and cog.has_flag("chunking_hints")
        self.tip_i = 1 if hint else self.rng.randrange(len(TIPS))
        self._new_round()

    def _new_round(self):
        rng = self.rng
        cats = ["food", "clothes", "travel", "toys", "nature"]
        rng.shuffle(cats)
        n = self.n
        if self.except_food:
            food_n = max(1, n // 3)
            pool_food = things.by_category("food")
            rng.shuffle(pool_food)
            others = [x for c in cats[:3] if c != "food" for x in things.by_category(c)]
            rng.shuffle(others)
            lst = pool_food[:food_n] + others[:n - food_n]
            rng.shuffle(lst)
        else:
            # two or three categories so that grouping is possible
            k = 2 if n <= 4 else 3
            lst = []
            for j in range(n):
                pool = [x for x in things.by_category(cats[j % k]) if x not in lst]
                lst.append(rng.choice(pool))
            rng.shuffle(lst)
        self.list = lst
        self.need = [x for x in lst if not (self.except_food and things.CATEGORY.get(x) == "food")]
        # distractors: same categories first (makes exact memory matter)
        cats_in = {things.CATEGORY[x] for x in lst}
        pool = [x for c in cats_in for x in things.by_category(c) if x not in lst]
        rng.shuffle(pool)
        extra = pool[:max(0, self.n_choice - n)]
        if len(extra) < self.n_choice - n:
            more = [x for x, _, _, _ in things.SPECS if x not in lst and x not in extra]
            rng.shuffle(more)
            extra += more[:self.n_choice - n - len(extra)]
        self.choices = lst + extra
        rng.shuffle(self.choices)
        self.packed = []
        self.wrong = []
        self.state = "tip" if self.round == 0 else "show"
        self.st = 0.0
        self.show_i = -1
        self.flies = []
        self.pick_ms = None
        self.fly = []

    def backdrop(self):
        return scenery.gradient_scene(("room",), (252, 236, 214), (246, 222, 196), _room_deco)

    def instructions(self):
        s = "Watch and listen: remember everything to pack, then tap it on the shelf!"
        if self.ordered:
            s = "Remember the things AND their order. Then pack them in the same order!"
        if self.except_food:
            s += " Pack everything EXCEPT the food."
        return s

    def progress(self):
        return (self.round + (0.5 if self.state in ("pick", "check") else 0)) / self.rounds

    def on_begin(self):
        self.st = 0.0

    def show_time(self):
        return max(0.95, 1.5 - 0.05 * self.level)

    def step(self):
        self.st += DT
        for f in self.fly:
            f[3] += DT
        self.fly = [f for f in self.fly if f[3] < 0.6]
        if self.state == "tip" and self.st >= 2.6:
            self.state = "show"
            self.st = 0.0
        elif self.state == "show":
            k = int(self.st / self.show_time())
            if k != self.show_i and k < len(self.list):
                self.show_i = k
                self.speak(things.label(self.list[k]))
                self.app.audio.play("pop", 0.45)
            if self.st >= self.show_time() * len(self.list) + 0.8:
                if self.delay:
                    self.state = "distract"
                    self.flies = [[-80 - 340 * j, 240 + 120 * j, False] for j in range(2)]
                else:
                    self.state = "pick"
                    self.pick_ms = self.now
                self.st = 0.0
        elif self.state == "distract":
            for f in self.flies:
                f[0] += 6.5
            if self.st > 4.2 or all(f[2] or f[0] > W + 60 for f in self.flies):
                self.state = "pick"
                self.st = 0.0
                self.pick_ms = self.now
                self.speak("Now pack!")
        elif self.state == "pick":
            if self.pick_ms and self.now - self.pick_ms > 25000 and not getattr(self, "_slow", False):
                self._slow = True
                self.r["lapses"] += 1
        elif self.state == "check" and self.st >= 2.6:
            self.round += 1
            self._slow = False
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_round()

    def _rects(self):
        return grid_rects(len(self.choices), 300, 690, 6, 150, 20)

    def _done_btn(self):
        return pygame.Rect(W - 250, 112, 220, 80)

    def on_press(self, pos):
        if self.state == "distract":
            for f in self.flies:
                if not f[2] and math.hypot(pos[0] - f[0], pos[1] - f[1]) < 70:
                    f[2] = True
                    self.app.audio.play("coin", 0.5)
            return
        if self.state != "pick":
            return
        if self.packed and self._done_btn().collidepoint(pos):
            self._check()
            return
        for name, r in zip(self.choices, self._rects()):
            if r.collidepoint(pos) and name not in self.packed:
                self._pack(name, r)
                return

    def _pack(self, name, r):
        self.packed.append(name)
        self.r["rts"].append(self.now - (self.pick_ms or self.now))
        self.fly.append([name, r.centerx, r.centery, 0.0])
        self.app.audio.play("pop", 0.6)
        if len(self.packed) >= len(self.need):
            self._check()

    def _check(self):
        need = self.need
        if self.ordered:
            right = sum(1 for a, b in zip(self.packed, need) if a == b)
        else:
            right = sum(1 for x in self.packed if x in need)
        wrong = sum(1 for x in self.packed if x not in need)
        sc = max(0.0, (right - 0.5 * wrong) / max(1, len(need)))
        self.scores.append(sc)
        self.r["trials"] += 1
        self.r["targets"] += len(need)
        self.r["hits"] += right
        self.r["commissions"] += wrong
        self.r["omissions"] += max(0, len(need) - right)
        if sc >= 0.999:
            self.r["correct"] += 1
            self.best_span = max(self.best_span, len(need))
            self.cheer(None, "correct")
            self.show_banner("All packed - perfect!", (60, 170, 100), 2.0)
        elif sc >= 0.5:
            self.show_banner("Nearly! The stars show what was missing.", (90, 150, 200), 2.2)
            self.app.audio.play("correct", 0.5)
        else:
            self.show_banner("Good try! Here's what we needed.", (130, 120, 200), 2.2)
        self.state = "check"
        self.st = 0.0

    def _score(self):
        sc = sum(self.scores) / max(1, len(self.scores))
        self.finish(sc, sc >= 0.5, span=self.best_span, list_len=self.n, ordered=self.ordered,
                    tip=TIPS[self.tip_i][0])

    def outro_text(self, score, passed):
        if not passed:
            return "Good try! Packing lists gets easier with practice."
        return "Super packer!" if score >= 0.85 else "Well packed!"

    def outro_detail(self):
        return f"Tip that helps: {TIPS[self.tip_i][1]}"

    def draw_play(self, surf):
        ui = self.app.ui
        if self.state == "tip":
            card = pygame.Rect(0, 0, 820, 250)
            card.center = (W // 2, 380)
            gfx.panel(surf, card, (255, 250, 230), 34, (240, 190, 80), 6)
            gfx.icon(surf, "bulb", (card.x + 80, card.centery), 80, (240, 170, 40))
            gfx.text(surf, "Memory trick: " + TIPS[self.tip_i][0], 38, INK, (card.x + 150, card.y + 70), "midleft", "title")
            gfx.text_block(surf, TIPS[self.tip_i][1], 30, INK_SOFT, (card.x + 150, card.y + 110, card.w - 190, 120),
                           "title", align="left")
            return
        if self.state == "show":
            k = min(len(self.list) - 1, max(0, int(self.st / self.show_time())))
            card = pygame.Rect(0, 0, 520, 420)
            card.center = (W // 2, 400)
            gfx.panel(surf, card, (255, 252, 240), 36, (90, 180, 140), 6)
            gfx.text(surf, f"Thing {k + 1} of {len(self.list)}", 30, INK_SOFT, (card.centerx, card.y + 38), "center", "title")
            el = self.st - k * self.show_time()
            if el < self.show_time() - 0.12:
                things.draw(surf, self.list[k], (card.centerx, card.centery + 4), 230)
                lab = things.label(self.list[k])
                gfx.text(surf, lab, 44, INK, (card.centerx, card.bottom - 50), "center", "title")
            return
        if self.state == "distract":
            gfx.text(surf, "Quick - tap the butterflies! (Keep your list in your head)", 34, INK, (W // 2, 200),
                     "center", "title")
            for x, y, got in self.flies:
                if not got and -60 < x < W + 60:
                    wing = abs(math.sin(self.t * 6)) * 0.6 + 0.4
                    for sx in (-1, 1):
                        pygame.draw.ellipse(surf, (250, 140, 190), (x + sx * 30 * wing - 30 * wing, y - 30, 60 * wing, 50))
                        pygame.draw.ellipse(surf, (250, 200, 90), (x + sx * 24 * wing - 20 * wing, y + 10, 40 * wing, 34))
                    pygame.draw.ellipse(surf, (80, 60, 80), (x - 6, y - 26, 12, 60))
            return
        # shelf + backpack
        bag = pygame.Rect(40, 110, 360, 170)
        gfx.panel(surf, bag, (90, 170, 140), 40, (50, 120, 90), 6)
        gfx.text(surf, "Backpack", 30, WHITE, (bag.x + 24, bag.y + 30), "midleft", "title")
        for j, name in enumerate(self.packed[:7]):
            things.draw(surf, name, (bag.x + 50 + j * 46, bag.y + 108), 64)
        if self.state == "pick":
            left = len(self.need) - len(self.packed)
            msg = f"Pack {left} more" if left > 0 else "All packed!"
            if self.ordered:
                msg += " - in order!"
            gfx.text(surf, msg, 36, INK, (W // 2 + 120, 200), "center", "title")
            if self.packed and ui.button(surf, self._done_btn(), "Done", GREEN, icon="check", size=32, sound=None):
                pass
        rects = self._rects()
        for name, r in zip(self.choices, rects):
            st = "idle"
            if self.state == "check":
                if name in self.need and name in self.packed:
                    st = "right"
                elif name in self.need:
                    st = "missed"
                elif name in self.packed:
                    st = "wrong"
                else:
                    st = "used"
            elif name in self.packed:
                st = "used"
            item_tile(surf, r, name, ui, st)
        for name, x, y, t in self.fly:
            k = gfx.ease_in_out(min(1.0, t / 0.6))
            px, py = x + (bag.centerx - x) * k, y + (bag.centery - y) * k
            things.draw(surf, name, (px, py), int(110 - 50 * k))

    def draw_example(self, surf, r):
        for j, name in enumerate(("apple", "hat", "map")):
            things.draw(surf, name, (r.x + r.w * (0.2 + 0.3 * j), r.centery - 12), 86)
        gfx.text(surf, "Remember... then pack!", 26, INK, (r.centerx, r.bottom - 20), "center", "title")

    def bot(self, ok, rng):
        if self.state == "distract":
            for f in self.flies:
                if not f[2] and 60 < f[0] < W - 60:
                    return ("press", (int(f[0]), int(f[1])), 10)
            return None
        if self.state != "pick" or not self.pick_ms or self.now - self.pick_ms < 500:
            return None
        rects = dict(zip(self.choices, self._rects()))
        todo = [x for x in self.need if x not in self.packed]
        if not todo:
            return None
        name = todo[0]
        if self.packed:                                   # every pick is its own little decision
            ok = rng.random() < (0.9 if ok else 0.45)
        if not ok:
            wrong = [x for x in self.choices if x not in self.need and x not in self.packed]
            if wrong:
                name = wrong[0]
        return ("press", rects[name].center, 18)


# ============================================================================= Little Chef
RECIPES = {
    "fruit salad": ["banana", "apple", "grapes", "orange", "watermelon"],
    "sandwich": ["bread", "cheese", "lettuce", "tomato", "egg"],
    "breakfast": ["egg", "bread", "milk", "honey", "orange"],
    "picnic plate": ["cookie", "cake", "apple", "cheese", "grapes"],
    "rice bowl": ["rice", "fish", "egg", "carrot", "lettuce"],
}
# level -> (steps, choices, reverse order, amounts)
CHEF_LEVELS = {1: (2, 5, False, False), 2: (3, 6, False, False), 3: (3, 6, False, False), 4: (4, 7, False, False),
               5: (4, 8, False, False), 6: (3, 8, True, False), 7: (4, 8, True, False), 8: (4, 9, False, True),
               9: (5, 9, False, True), 10: (5, 10, True, True)}
NUM_WORD = {1: "", 2: "TWO ", 3: "THREE "}


class LittleChef(Exercise):
    family = "little_chef"
    show_guide = False
    TWISTS = {6: "Upside-down recipes! Add the steps in REVERSE order - the last one first!",
              8: "Count carefully: some steps say TWO - tap that food twice!"}

    def setup(self):
        self.steps_n, self.n_choice, self.reverse, self.amounts = CHEF_LEVELS[self.level]
        self.rounds = 2
        self.round = 0
        self.i = 0
        self.scores = []
        self.best_clean = 0          # most steps followed in a row without a slip (the 'span' measure)
        self.dishes = list(RECIPES)
        self.rng.shuffle(self.dishes)
        self._new_round()

    def _new_round(self):
        rng = self.rng
        self.dish = self.dishes[self.round % len(self.dishes)]
        pool = list(RECIPES[self.dish])
        rng.shuffle(pool)
        steps = []
        for name in pool[:self.steps_n]:
            n = 2 if (self.amounts and rng.random() < 0.4) else 1
            steps.append((name, n))
        if self.amounts and all(n == 1 for _, n in steps):
            j = rng.randrange(len(steps))
            steps[j] = (steps[j][0], 2)
        self.steps = steps
        order = list(reversed(steps)) if self.reverse else list(steps)
        self.expect = [name for name, n in order for _ in range(n)]
        used = {name for name, _ in steps}
        extra = [x for x in things.by_category("food") if x not in used]
        rng.shuffle(extra)
        self.choices = [name for name, _ in steps] + extra[:max(0, self.n_choice - len(steps))]
        rng.shuffle(self.choices)
        self.added = []
        self.mistakes = 0
        self.clean = None
        self.state = "read"
        self.st = 0.0
        self.read_i = -1
        self.cook_ms = None
        self.fb = None
        self.fly = []

    def backdrop(self):
        return scenery.gradient_scene(("kitchen",), (210, 230, 246), (230, 240, 250), _kitchen_deco)

    def instructions(self):
        s = "Watch the recipe card, then add the food in the same order!"
        if self.reverse:
            s = "Upside-down recipe: watch the card, then add the food in REVERSE order!"
        if self.amounts:
            s += " Some steps need TWO."
        return s

    def progress(self):
        return (self.round + (0.5 if self.state in ("cook", "done") else 0)) / self.rounds

    def read_t(self):
        return max(1.1, 1.8 - 0.06 * self.level)

    def step_text(self, j):
        name, n = self.steps[j]
        word = "First" if j == 0 else ("Then" if j < len(self.steps) - 1 else "Last")
        return f"{word}, {NUM_WORD[n]}{things.label(name)}" if n > 1 else f"{word}, {things.label(name)}"

    def on_begin(self):
        self.st = 0.0
        self.speak(f"Let's make a {self.dish}!")

    def step(self):
        self.st += DT
        for f in self.fly:
            f[3] += DT
        self.fly = [f for f in self.fly if f[3] < 0.55]
        if self.state == "read":
            k = int((self.st - 0.6) / self.read_t()) if self.st > 0.6 else -1
            if k != self.read_i and 0 <= k < len(self.steps):
                self.read_i = k
                self.speak(self.step_text(k))
            if self.st >= 0.6 + self.read_t() * len(self.steps) + 0.6:
                self.state = "cook"
                self.st = 0.0
                self.cook_ms = self.now
                self.speak("Your turn, chef!" if not self.reverse else "Your turn - backwards!")
        elif self.state == "cook":
            if self.now - self.cook_ms > 30000 and not getattr(self, "_slow", False):
                self._slow = True
                self.r["lapses"] += 1
        elif self.state == "done" and self.st >= 2.6:
            self.round += 1
            self._slow = False
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_round()

    def _rects(self):
        n = len(self.choices)
        bw = min(150, int((W - 120 - (n - 1) * 16) / n))
        total = n * bw + (n - 1) * 16
        x0 = W // 2 - total // 2
        return [pygame.Rect(x0 + j * (bw + 16), 556, bw, 140) for j in range(n)]

    def on_press(self, pos):
        if self.state != "cook":
            return
        for name, r in zip(self.choices, self._rects()):
            if r.collidepoint(pos):
                self._add(name, r)
                return

    def _add(self, name, r):
        pos = len(self.added)
        want = self.expect[pos]
        self.r["rts"].append(self.now - self.cook_ms)
        if name == want:
            self.added.append(name)
            self.fly.append([name, r.centerx, r.centery, 0.0])
            self.app.audio.play("pop", 0.6)
            self.fb = None
        else:
            if self.clean is None:
                self.clean = len(self.added)
            self.mistakes += 1
            self.r["commissions"] += 1
            self.fb = ("Hmm, what came next?", self.t)
            self.app.audio.play("denied", 0.35)
            if self.mistakes >= len(self.expect) + 1:
                self._finish_round()
                return
        if len(self.added) >= len(self.expect):
            self._finish_round()

    def _finish_round(self):
        n = len(self.expect)
        right = len(self.added)
        self.best_clean = max(self.best_clean, right if self.clean is None else self.clean)
        sc = max(0.0, (right - 0.35 * self.mistakes) / n)
        self.scores.append(min(1.0, sc))
        self.r["trials"] += 1
        self.r["targets"] += n
        self.r["hits"] += right
        self.r["omissions"] += n - right
        if right == n and self.mistakes == 0:
            self.r["correct"] += 1
            self.cheer(None, "star")
            self.show_banner(f"Yummy! A perfect {self.dish}!", (60, 170, 100), 2.0)
        elif right == n:
            self.show_banner("Cooked it! Well remembered.", (80, 160, 120), 2.0)
            self.app.audio.play("correct", 0.6)
        else:
            self.show_banner("Good try, chef! Let's look at the recipe.", (130, 120, 200), 2.2)
        self.state = "done"
        self.st = 0.0

    def _score(self):
        sc = sum(self.scores) / max(1, len(self.scores))
        self.finish(sc, sc >= 0.5, steps=self.steps_n, reverse=self.reverse, span=self.best_clean)

    def outro_text(self, score, passed):
        if not passed:
            return "Good try! Chefs practise every day."
        return "Master chef!" if score >= 0.85 else "Lovely cooking!"

    def outro_detail(self):
        return "Following steps in order is a super skill - for cooking, school and games!"

    def draw_play(self, surf):
        ui = self.app.ui
        # the dish
        plate = pygame.Rect(0, 0, 420, 180)
        plate.center = (W // 2 + 230, 400)
        things.draw(surf, "plate", plate.center, 300)
        for j, name in enumerate(self.added):
            ang = j * 2.4
            things.draw(surf, name, (plate.centerx + math.cos(ang) * 60 * min(1, j / 2),
                                     plate.centery - 10 + math.sin(ang) * 24 * min(1, j / 2) - j * 6), 104)
        for name, x, y, t in self.fly:
            k = gfx.ease_in_out(min(1.0, t / 0.55))
            things.draw(surf, name, (x + (plate.centerx - x) * k, y + (plate.centery - y) * k), int(100 - 10 * k))
        # recipe card
        card = pygame.Rect(40, 112, 560, 420)
        title = f"Recipe: {self.dish}" + (" (upside down!)" if self.reverse and self.state != "read" else "")
        gfx.panel(surf, card, (255, 252, 238), 30, (240, 150, 90), 6)
        gfx.text(surf, title, gfx.fit_size(title, 34, card.w - 40, "title"), INK, (card.x + 24, card.y + 34), "midleft",
                 "title")
        if self.state == "read":
            for j in range(len(self.steps)):
                if j <= self.read_i:
                    y = card.y + 80 + j * 66
                    name, n = self.steps[j]
                    gfx.aacircle(surf, (240, 150, 90), (card.x + 44, y + 26), 22)
                    gfx.text(surf, str(j + 1), 28, WHITE, (card.x + 44, y + 26), "center", "title")
                    for q in range(n):
                        things.draw(surf, name, (card.x + 104 + q * 50, y + 26), 58)
                    txt = self.step_text(j)
                    gfx.text(surf, txt, gfx.fit_size(txt, 30, card.w - 220, "title"), INK, (card.x + 160 + 40 * (n - 1), y + 26),
                             "midleft", "title")
        elif self.state == "cook":
            gfx.icon(surf, "question", (card.centerx, card.centery + 10), 120, (240, 190, 140))
            gfx.text(surf, "Remember the steps!", 32, INK_SOFT, (card.centerx, card.bottom - 50), "center", "title")
        else:
            for j, name in enumerate(self.expect):
                y = card.y + 80 + (j % 5) * 64
                x = card.x + 40 + (j // 5) * 260
                got = j < len(self.added)
                things.draw(surf, name, (x + 30, y + 26), 54)
                gfx.icon(surf, "check" if got else "star", (x + 80, y + 26), 30, GREEN if got else GOLD)
        if self.state == "cook":
            done = len(self.added)
            gfx.text(surf, f"Step {done + 1} of {len(self.expect)}", 34, INK, (W // 2 + 230, 160), "center", "title")
        if self.fb and self.t - self.fb[1] < 1.2:
            gfx.text(surf, self.fb[0], 34, WHITE, (W // 2 + 230, 230), "center", "title", shadow=(80, 60, 120), outline=2)
        if self.state in ("cook", "done"):
            for name, r in zip(self.choices, self._rects()):
                item_tile(surf, r, name, ui, "idle" if self.state == "cook" else "used", label=True, col=(240, 150, 90))

    def draw_example(self, surf, r):
        for j, name in enumerate(("bread", "cheese", "tomato")):
            x = r.x + r.w * (0.2 + 0.3 * j)
            gfx.aacircle(surf, (240, 150, 90), (int(x - 46), r.y + 26), 16)
            gfx.text(surf, str(j + 1), 22, WHITE, (int(x - 46), r.y + 26), "center", "title")
            things.draw(surf, name, (x, r.centery), 80)
        gfx.text(surf, "Same order!" if not self.reverse else "Reverse order!", 26, INK, (r.centerx, r.bottom - 20),
                 "center", "title")

    def bot(self, ok, rng):
        if self.state != "cook" or not self.cook_ms or self.now - self.cook_ms < 500:
            return None
        pos = len(self.added)
        if pos >= len(self.expect):
            return None
        want = self.expect[pos]
        if not ok and self.mistakes > 0:
            ok = rng.random() < 0.6                       # after a slip a child looks at the recipe again
        if not ok:
            others = [x for x in self.choices if x != want]
            want = rng.choice(others)
        r = dict(zip(self.choices, self._rects()))[want]
        return ("press", r.center, 16)


# ============================================================================= Postcard Memory
# level -> (things on the card, choices, order matters)
CARD_LEVELS = {1: (2, 6, False), 2: (2, 6, False), 3: (3, 8, False), 4: (3, 8, False), 5: (3, 9, False),
               6: (4, 10, False), 7: (4, 10, False), 8: (4, 12, True), 9: (5, 12, False), 10: (5, 12, True)}


def postcard_items(level, rng):
    """The things a stage's postcard shows (chosen when the stage starts)."""
    n = CARD_LEVELS[max(1, min(10, level))][0]
    pool = [x for x, _, cat, _ in things.SPECS if cat != "things"]
    return rng.sample(pool, n)


class PostcardRecall(Exercise):
    family = "postcard"
    show_guide = True
    TWISTS = {8: "Now remember the ORDER too - tap them in the order they were on the postcard!"}

    def setup(self):
        n, self.n_choice, self.ordered = CARD_LEVELS[self.level]
        items = list(self.spec.get("items") or [])
        self.encoded = bool(self.spec.get("encoded")) and len(items) >= 2
        if not items:
            items = postcard_items(self.level, self.rng)
        self.items = items
        cats = {things.CATEGORY.get(x) for x in items}
        pool = [x for c in cats for x in things.by_category(c) if x not in items]
        self.rng.shuffle(pool)
        extra = pool[:max(0, self.n_choice - len(items))]
        if len(extra) < self.n_choice - len(items):
            more = [x for x, _, _, _ in things.SPECS if x not in items and x not in extra]
            self.rng.shuffle(more)
            extra += more[:self.n_choice - len(items) - len(extra)]
        self.choices = items + extra
        self.rng.shuffle(self.choices)
        self.picked = []
        self.state = "recall" if self.encoded else "card"
        self.st = 0.0
        self.i = 0
        self.bubbles = []
        self.popped = 0
        self.recall_ms = None

    def backdrop(self):
        return self.ctx.backdrop()

    def instructions(self):
        if self.encoded:
            return f"Remember {self.ctx.guide_name}'s postcard from the start of this city? Tap the things that were on it!"
        return "Look at the postcard and remember the things on it. Later, find them again!"

    def current_prompt(self):
        return self.instructions()

    def progress(self):
        return {"card": 0.1, "wait": 0.4, "recall": 0.7, "done": 1.0}.get(self.state, 0)

    def on_begin(self):
        self.st = 0.0
        if self.state == "recall":
            self.recall_ms = self.now

    def step(self):
        self.st += DT
        if self.state == "card" and self.st >= 1.6 * len(self.items) + 1.2:
            self.state = "wait"
            self.st = 0.0
            self.bubbles = [[self.rng.randint(200, W - 200), H + 40 + j * 90, False] for j in range(8)]
            self.speak("While we wait, pop the bubbles!")
        elif self.state == "wait":
            for b in self.bubbles:
                b[1] -= 2.4
            if self.st >= 12.0:
                self.state = "recall"
                self.st = 0.0
                self.recall_ms = self.now
                self.speak("Which things were on the postcard?")
        elif self.state == "recall":
            if self.recall_ms is None:
                self.recall_ms = self.now
        elif self.state == "done" and self.st >= 2.4:
            self._score()

    def _rects(self):
        return grid_rects(len(self.choices), 240, 690, 6, 150, 20)

    def on_press(self, pos):
        if self.state == "wait":
            for b in self.bubbles:
                if not b[2] and math.hypot(pos[0] - b[0], pos[1] - b[1]) < 60:
                    b[2] = True
                    self.popped += 1
                    self.app.audio.play("pop", 0.6)
            return
        if self.state != "recall":
            return
        for name, r in zip(self.choices, self._rects()):
            if r.collidepoint(pos) and name not in self.picked:
                self.picked.append(name)
                self.r["rts"].append(self.now - (self.recall_ms or self.now))
                self.app.audio.play("pop", 0.6)
                if len(self.picked) >= len(self.items):
                    self._check()
                return

    def _check(self):
        n = len(self.items)
        if self.ordered:
            hits = sum(1 for a, b in zip(self.picked, self.items) if a == b)
        else:
            hits = sum(1 for x in self.picked if x in self.items)
        fa = sum(1 for x in self.picked if x not in self.items)
        self.r["targets"] = n
        self.r["nontargets"] = len(self.choices) - n
        self.r["hits"] = hits
        self.r["commissions"] = fa
        self.r["omissions"] = n - hits
        self.r["trials"] = n
        self.r["correct"] = hits
        self.sc = max(0.0, hits / n - 0.25 * fa / n)
        if hits == n:
            self.cheer(None, "star")
            self.show_banner("Amazing memory!", (60, 170, 100), 2.0)
        else:
            self.show_banner("Good remembering! The stars show the rest.", (110, 130, 200), 2.2)
        self.state = "done"
        self.st = 0.0

    def _score(self):
        self.finish(getattr(self, "sc", 0.0), getattr(self, "sc", 0.0) >= 0.5, delayed=self.encoded,
                    n_items=len(self.items), ordered=self.ordered)

    def outro_text(self, score, passed):
        if not passed:
            return "Good try! Remembering for longer takes practice."
        return "What a memory!" if score >= 0.85 else "Well remembered!"

    def outro_detail(self):
        return "Remembering things for minutes - not just seconds - helps at school every day."

    def draw_card(self, surf, center, k=1.0):
        card = pygame.Rect(0, 0, 820, 380)
        card.center = center
        gfx.panel(surf, card, (252, 249, 240), 30, self.ctx.col1, 8)
        for i in range(0, card.w - 60, 34):
            col = self.ctx.col1 if (i // 34) % 2 == 0 else self.ctx.col2
            pygame.draw.polygon(surf, col, [(card.x + 30 + i, card.bottom - 22), (card.x + 46 + i, card.bottom - 22),
                                            (card.x + 38 + i, card.bottom - 12), (card.x + 22 + i, card.bottom - 12)])
        gfx.text(surf, f"Postcard from {self.ctx.guide_name}", 34, INK, (card.centerx, card.y + 40), "center", "title")
        n = len(self.items)
        shown = len(self.items) if self.state != "card" else min(n, int(self.st / 1.6) + 1)
        for j in range(shown):
            x = card.centerx + (j - (n - 1) / 2) * min(160, 700 / n)
            things.draw(surf, self.items[j], (x, card.centery + 4), 120)
            lab = things.label(self.items[j])
            gfx.text(surf, lab, gfx.fit_size(lab, 26, 150, "title"), INK, (x, card.centery + 90), "center", "title")
            if self.ordered:
                gfx.text(surf, str(j + 1), 26, INK_SOFT, (x, card.centery - 84), "center", "title")

    def draw_play(self, surf):
        ui = self.app.ui
        if self.state == "card":
            self.draw_card(surf, (W // 2, 400))
            return
        if self.state == "wait":
            gfx.text(surf, "Pop the bubbles while you wait!", 36, WHITE, (W // 2, 150), "center", "title",
                     shadow=(0, 0, 0), outline=2)
            for x, y, got in self.bubbles:
                if not got and -60 < y < H + 60:
                    gfx.aacircle(surf, (200, 236, 255), (x, y), 46)
                    gfx.aacircle(surf, (240, 250, 255), (x, y), 40)
                    gfx.aacircle(surf, (255, 255, 255), (x - 14, y - 14), 10)
            return
        msg = "Tap the things from the postcard" + (" - in order!" if self.ordered else "!")
        if self.state == "recall":
            left = len(self.items) - len(self.picked)
            msg = f"{msg}  ({left} to go)"
        gfx.text(surf, msg, gfx.fit_size(msg, 36, W - 200, "title"), WHITE, (W // 2, 172), "center", "title",
                 shadow=(0, 0, 0), outline=2)
        for name, r in zip(self.choices, self._rects()):
            st = "idle"
            if self.state == "done":
                if name in self.items and name in self.picked:
                    st = "right"
                elif name in self.items:
                    st = "missed"
                elif name in self.picked:
                    st = "wrong"
                else:
                    st = "used"
            elif name in self.picked:
                st = "used"
            item_tile(surf, r, name, ui, st, col=(200, 140, 220))

    def draw_example(self, surf, r):
        things.draw(surf, "kite", (r.x + r.w * 0.3, r.centery - 10), 90)
        things.draw(surf, "shell", (r.x + r.w * 0.55, r.centery - 10), 90)
        gfx.text(surf, "...remember for later!", 26, INK, (r.centerx, r.bottom - 20), "center", "title")

    def bot(self, ok, rng):
        if self.state == "wait":
            for b in self.bubbles:
                if not b[2] and 120 < b[1] < H - 40:
                    return ("press", (b[0], int(b[1])), 12)
            return None
        if self.state != "recall" or not self.recall_ms or self.now - self.recall_ms < 600:
            return None
        rects = dict(zip(self.choices, self._rects()))
        todo = [x for x in self.items if x not in self.picked]
        if not todo:
            return None
        name = todo[0]
        if self.picked:                                   # every pick is its own little decision
            ok = rng.random() < (0.9 if ok else 0.45)
        if not ok:
            wrong = [x for x in self.choices if x not in self.items and x not in self.picked]
            if wrong:
                name = wrong[0]
        return ("press", rects[name].center, 18)
