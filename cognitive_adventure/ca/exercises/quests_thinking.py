"""Thinking quests: flexible thinking, planning, reasoning and speed.

StarTrails     - trail making: join stars in order (numbers), then switch between two orders (yellow /
                 blue, numbers / letters), finally backwards. Measures scanning speed and switching.
RuleDetective  - find a secret sorting rule (animal, hat colour or how many) from yes/no clues; the
                 rule changes (announced, later in secret). Measures set shifting / perseveration.
TowerPlanner   - Tower of London-style puzzles: copy the picture in as few moves as possible.
PatternPuzzles - what comes next? rows, growing patterns, number rules and 3 x 3 grids.
SortingStation - sort things into the right bins quickly; the signs change halfway at higher levels.
"""
import math
import random
from collections import deque

import pygame

from .. import gfx
from ..art import things
from ..config import W, H, WHITE, INK, INK_SOFT
from .base import Exercise, ChoiceExercise, Choice, DT
from . import scenery
from .quests_attention import friend_sprite


def _starry(s):
    w, h = s.get_size()
    rng = random.Random(21)
    for _ in range(180):
        x, y = rng.randrange(0, w), rng.randrange(0, h)
        c = rng.choice(((255, 255, 255), (200, 210, 255), (255, 240, 200)))
        gfx.aacircle(s, c, (x, y), rng.choice((1, 1.5, 2)))
    gfx.glow(s, (w * 0.8, h * 0.3), 220, (60, 40, 120), 0.6)
    gfx.glow(s, (w * 0.2, h * 0.7), 240, (30, 60, 120), 0.5)


# ============================================================================= Star Trails
TRAIL_LEVELS = {1: ("num", 5), 2: ("num", 7), 3: ("col", 8), 4: ("col", 10), 5: ("let", 8), 6: ("let", 10),
                7: ("let", 12), 8: ("let", 14), 9: ("back", 12), 10: ("let", 16)}
LETTERS = "ABCDEFGHIJ"
STAR_Y, STAR_B = (255, 210, 70), (110, 170, 255)


class StarTrails(Exercise):
    family = "star_trails"
    show_guide = False
    TWISTS = {3: "New rule: take turns between YELLOW and BLUE stars - yellow 1, blue 1, yellow 2, blue 2...",
              5: "Numbers and letters take turns now: 1, A, 2, B, 3, C...",
              9: "Backwards trail! Start with the biggest: 6, F, 5, E..."}

    def setup(self):
        mode, n = TRAIL_LEVELS[self.level]
        if mode in ("let", "back") and self.age < 7:
            mode = "col"
        self.trail, self.n_nodes = mode, n
        self.rounds = 2
        self.round = 0
        self.i = 0
        self.errors = 0
        self.times = []
        self._new_trail()

    def _labels(self):
        n = self.n_nodes
        if self.trail == "num":
            return [(str(k + 1), STAR_Y) for k in range(n)]
        if self.trail == "col":
            out = []
            for k in range(n // 2):
                out += [(str(k + 1), STAR_Y), (str(k + 1), STAR_B)]
            return out
        out = []
        for k in range(n // 2):
            out += [(str(k + 1), STAR_Y), (LETTERS[k], STAR_B)]
        if self.trail == "back":
            half = n // 2
            out = []
            for k in range(half, 0, -1):
                out += [(str(k), STAR_Y), (LETTERS[k - 1], STAR_B)]
        return out

    def _new_trail(self):
        rng = self.rng
        labels = self._labels()
        pts = []
        area = pygame.Rect(90, 140, W - 180, 540)
        tries = 0
        while len(pts) < len(labels) and tries < 4000:
            tries += 1
            p = (rng.randint(area.x, area.right), rng.randint(area.y, area.bottom))
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 128 for q in pts):
                pts.append(p)
        while len(pts) < len(labels):
            pts.append((rng.randint(area.x, area.right), rng.randint(area.y, area.bottom)))
        self.nodes = [{"lab": lab, "col": col, "pos": p} for (lab, col), p in zip(labels, pts)]
        self.next = 0
        self.state = "trail"
        self.st = 0.0
        self.round_ms = None
        self.miss_here = 0
        self.shake = {}

    def backdrop(self):
        return scenery.gradient_scene(("starry",), (12, 14, 46), (40, 30, 90), _starry)

    def instructions(self):
        if self.trail == "num":
            return "Tap the stars in order: 1, 2, 3... and draw a star trail!"
        if self.trail == "col":
            return "Take turns: YELLOW 1, BLUE 1, YELLOW 2, BLUE 2... Tap them in order!"
        if self.trail == "back":
            return "Backwards, taking turns: start at the biggest number, then its letter, and count down!"
        return "Take turns between numbers and letters: 1, A, 2, B, 3, C..."

    def progress(self):
        return (self.round + self.next / max(1, len(self.nodes))) / self.rounds

    def on_begin(self):
        self.round_ms = self.now

    def step(self):
        self.st += DT
        if self.state == "trail" and self.round_ms and self.now - self.round_ms > 60000 and not getattr(self, "_slow", 0):
            self._slow = 1
            self.r["lapses"] += 1
        if self.state == "trail" and self.round_ms and self.now - self.round_ms > 90000:
            # never let a child get stuck: finish this trail together and move on
            self.times.append(90.0 / len(self.nodes))
            self.r["trials"] += 1
            self.next = len(self.nodes)
            self.show_banner("Let's finish this trail together!", (110, 120, 200), 1.5)
            self.state = "done"
            self.st = 0.0
        elif self.state == "done" and self.st > 1.6:
            self.round += 1
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_trail()
                self.round_ms = self.now

    def on_press(self, pos):
        if self.state != "trail":
            return
        if self.round_ms is None:
            self.round_ms = self.now
        for j, nd in enumerate(self.nodes):
            if math.hypot(pos[0] - nd["pos"][0], pos[1] - nd["pos"][1]) < 56:
                self._tap(j)
                return

    def _tap(self, j):
        if j < self.next:
            return
        if j == self.next:
            self.next += 1
            self.miss_here = 0
            self.r["hits"] += 1
            self.app.audio.play(f"harp{(self.next - 1) % 12}", 0.5)     # a rising scale as the trail grows
            if self.next >= len(self.nodes):
                t = (self.now - self.round_ms) / 1000.0
                self.times.append(t / len(self.nodes))
                self.r["rts"].append(int(t * 1000))
                self.r["trials"] += 1
                self.r["correct"] += 1
                self.cheer(None, "star")
                self.show_banner("A shining star trail!", (90, 120, 220), 1.5)
                self.state = "done"
                self.st = 0.0
        else:
            self.errors += 1
            self.miss_here += 1
            self.r["commissions"] += 1
            self.shake[j] = self.t
            self.app.audio.play("denied", 0.35)

    def _score(self):
        per = sum(self.times) / max(1, len(self.times))
        speed = gfx.clamp((4.0 - per) / 2.8, 0.0, 1.0)
        acc = gfx.clamp(1 - 0.08 * self.errors, 0.3, 1.0)
        self.r["targets"] = self.rounds * len(self.nodes)
        self.finish(acc * (0.6 + 0.4 * speed), True, s_per_node=round(per, 2), trail=self.trail, errors=self.errors)

    def outro_detail(self):
        return f"Two trails done with {self.errors} slip{'s' if self.errors != 1 else ''}. Super switching!"

    def draw_play(self, surf):
        pts = [nd["pos"] for nd in self.nodes[:self.next]]
        if len(pts) >= 2:
            pygame.draw.lines(surf, (255, 236, 160), False, pts, 8)
            pygame.draw.lines(surf, (255, 255, 230), False, pts, 3)
        for j, nd in enumerate(self.nodes):
            x, y = nd["pos"]
            if j in self.shake and self.t - self.shake[j] < 0.4:
                x += int(math.sin((self.t - self.shake[j]) * 50) * 6)
            done = j < self.next
            col = nd["col"]
            if done:
                gfx.glow(surf, (x, y), 64, gfx.darker(col, 0.5), 0.8)
            hint = (j == self.next and self.miss_here >= 2)
            r_out = 50 if not hint else 50 + 6 * (1 + math.sin(self.t * 4)) / 2
            pts_ = gfx.star_points(x, y + 2, r_out, r_out * 0.55)
            gfx.aapoly(surf, (60, 50, 90), [(px, py + 4) for px, py in pts_])
            gfx.aapoly(surf, col if not done else gfx.lighter(col, 0.35), pts_)
            gfx.text(surf, nd["lab"], 32, INK, (x, y + 4), "center", "title")
        if self.state == "trail" and self.next < len(self.nodes) and self.trail != "num" and self.next > 0:
            gfx.text(surf, f"Next: after {self.nodes[self.next - 1]['lab']}...", 28, (220, 226, 255), (W // 2, H - 28),
                     "center", "title")

    def draw_example(self, surf, r):
        labs = self._labels()[:4]
        for j, (lab, col) in enumerate(labs):
            x = r.x + r.w * (0.16 + 0.22 * j)
            y = r.centery + (-20 if j % 2 else 16)
            if j:
                px = r.x + r.w * (0.16 + 0.22 * (j - 1))
                py = r.centery + (-20 if (j - 1) % 2 else 16)
                pygame.draw.line(surf, (230, 190, 90), (px, py), (x, y), 5)
            gfx.aapoly(surf, col, gfx.star_points(x, y, 36, 20))
            gfx.text(surf, lab, 24, INK, (x, y + 2), "center", "title")

    def bot(self, ok, rng):
        if self.state != "trail" or self.next >= len(self.nodes):
            return None
        if not ok and self.miss_here > 0:
            ok = rng.random() < 0.6                       # after a slip a child looks again
        j = self.next if ok else rng.randrange(len(self.nodes))
        return ("press", self.nodes[j]["pos"], 14)


# ============================================================================= Rule Detective
DET_SPECIES = ["panda", "frog", "penguin"]
DET_HATS = ["red", "blue", "green"]


def _office(s):
    w, h = s.get_size()
    for x in range(0, w, 64):
        pygame.draw.line(s, (196, 170, 140), (x, 0), (x, 470), 2)
    pygame.draw.rect(s, (130, 90, 60), (0, 470, w, h - 470))
    pygame.draw.rect(s, (160, 116, 80), (0, 470, w, 20))


class RuleDetective(Exercise):
    family = "rule_detective"
    show_guide = True
    TWISTS = {4: "Now cards can also match by HOW MANY friends are on them!",
              7: "Shh! The rule now changes in secret - no warning. Notice when your matches stop working!"}

    def setup(self):
        lv = self.level
        self.dims = ["animal", "hat"] if lv <= 3 else ["animal", "hat", "count"]
        self.announce = lv <= 6
        self.run_len = 4 if lv <= 3 else 5
        self.n = min(26, 16 + lv)
        self.keys = [{"animal": DET_SPECIES[k], "hat": DET_HATS[k], "count": k + 1 if len(self.dims) == 3 else 1}
                     for k in range(3)]
        order = list(self.dims)
        self.rng.shuffle(order)
        self.rule_seq = order + order
        self.rule_i = 0
        self.streak = 0
        self.prev_rule = None
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.card = None
        self.fb = None
        self.categories = 0
        self.persev = 0
        self.on_ms = None

    @property
    def rule(self):
        return self.rule_seq[self.rule_i % len(self.rule_seq)]

    def backdrop(self):
        return scenery.gradient_scene(("office",), (234, 210, 176), (246, 228, 200), _office)

    def instructions(self):
        clues = "the animal, the hat colour or how many" if len(self.dims) == 3 else "the animal or the hat colour"
        return f"Detective time! Match each card to a card below. The secret rule is {clues} - the clues will tell you!"

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _make_card(self):
        perm = [0, 1, 2]
        while True:
            self.rng.shuffle(perm)
            if len(self.dims) == 3 or perm[0] != perm[1]:
                break
        card = {"animal": DET_SPECIES[perm[0]], "hat": DET_HATS[perm[1]]}
        card["count"] = (perm[2] + 1) if len(self.dims) == 3 else 1
        return card

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        self.card = self._make_card()
        self.state = "card"
        self.st = 0.0
        self.on_ms = None

    def _answer_for(self, rule):
        for k, key in enumerate(self.keys):
            if key[rule] == self.card[rule]:
                return k
        return 0

    def step(self):
        self.st += DT
        if self.state == "fb" and self.st >= 1.1:
            if self.fb and self.fb[0] == "switch" and self.announce:
                self.fb = ("changed", self.t)
                self.state = "changed"
                self.st = 0.0
            else:
                self._next()
        elif self.state == "changed" and self.st >= 1.6:
            self._next()

    def _rects(self):
        return [pygame.Rect(W // 2 - 520 + k * 360, 470, 320, 220) for k in range(3)]

    def on_press(self, pos):
        if self.state != "card":
            return
        for k, r in enumerate(self._rects()):
            if r.collidepoint(pos):
                self._choose(k)
                return

    def on_key(self, key):
        if self.state == "card" and pygame.K_1 <= key <= pygame.K_3:
            self._choose(key - pygame.K_1)

    def _choose(self, k):
        right = self._answer_for(self.rule)
        ok = k == right
        self.r["trials"] += 1
        if self.on_ms:
            self.r["rts"].append(self.now - self.on_ms)
        if ok:
            self.r["correct"] += 1
            self.streak += 1
            self.app.audio.play("correct", 0.55)
            self.fb = ("yes", self.t)
            if self.streak >= self.run_len:
                self.categories += 1
                self.prev_rule = self.rule
                self.rule_i += 1
                self.streak = 0
                self.fb = ("switch", self.t)
        else:
            self.r["commissions"] += 1
            if self.prev_rule and k == self._answer_for(self.prev_rule):
                self.persev += 1
            self.streak = 0
            self.app.audio.play("denied", 0.35)
            self.fb = ("no", self.t)
        self.state = "fb"
        self.st = 0.0

    def _score(self):
        acc = self.r["correct"] / max(1, self.r["trials"])
        sc = gfx.clamp(0.7 * acc + 0.1 * min(3, self.categories), 0, 1)
        self.r["targets"] = self.n
        self.finish(sc, sc >= 0.45, categories=self.categories, perseverative=self.persev)

    def outro_text(self, score, passed):
        if not passed:
            return "Good detective work! Secret rules are tricky."
        return "Master detective!" if score >= 0.85 else "Case solved!"

    def outro_detail(self):
        return f"You cracked {self.categories} secret rule{'s' if self.categories != 1 else ''}!"

    def _draw_card(self, surf, rect, card):
        n = card["count"]
        size = 120 if n == 1 else (100 if n == 2 else 86)
        for j in range(n):
            x = rect.centerx + (j - (n - 1) / 2) * (size * 0.82)
            spr = friend_sprite(card["animal"], card["hat"], None, size)
            surf.blit(spr, spr.get_rect(midbottom=(int(x), rect.bottom - 14)))

    def draw_play(self, surf):
        ui = self.app.ui
        if self.state in ("card", "fb") and self.card:
            if self.on_ms is None and self.state == "card":
                self.on_ms = self.now
            cr = pygame.Rect(0, 0, 340, 230)
            cr.midtop = (W // 2, 120)
            gfx.panel(surf, cr, (255, 255, 255), 30, (110, 170, 120), 6)
            self._draw_card(surf, cr, self.card)
        if self.state == "changed":
            gfx.text(surf, "The rule changed! Find the new one.", 40, WHITE, (W // 2, 230), "center", "title",
                     shadow=(60, 40, 30), outline=2)
        for k, r in enumerate(self._rects()):
            held = ui.held(r) and self.state == "card"
            rr = r.move(0, 5 if held else 0)
            gfx.panel(surf, rr, (255, 252, 240), 30, (170, 140, 100), 6)
            self._draw_card(surf, rr, self.keys[k])
        if self.fb and self.state == "fb":
            yes = self.fb[0] in ("yes", "switch")
            txt = "Yes! That's the rule." if yes else "Not this time - think about the clue."
            col = (60, 170, 100) if yes else (130, 120, 200)
            gfx.text(surf, txt, 36, WHITE, (W // 2, 400), "center", "title", shadow=gfx.darker(col, 0.5), outline=2)

    def draw_example(self, surf, r):
        a = pygame.Rect(r.x + 20, r.y + 10, r.w // 2 - 40, r.h - 20)
        b = pygame.Rect(r.centerx + 20, r.y + 10, r.w // 2 - 40, r.h - 20)
        spr = friend_sprite("panda", "blue", None, 90)
        surf.blit(spr, spr.get_rect(midbottom=a.midbottom))
        spr = friend_sprite("panda", "red", None, 90)
        surf.blit(spr, spr.get_rect(midbottom=b.midbottom))
        gfx.text(surf, "Same animal? Same hat? Find out!", 24, INK, (r.centerx, r.y + 18), "center", "title")

    def bot(self, ok, rng):
        if self.state != "card" or self.on_ms is None or self.now - self.on_ms < 600:
            return None
        k = self._answer_for(self.rule)
        if not ok:
            k = (k + 1) % 3
        return ("key", pygame.K_1 + k, 8)


# ============================================================================= Tower Planner
CAPS = (3, 2, 1)
FRUIT = ("apple", "orange", "grapes")


def _moves(state):
    out = []
    for i in range(3):
        if not state[i]:
            continue
        for j in range(3):
            if i != j and len(state[j]) < CAPS[j]:
                s = [list(p) for p in state]
                s[j].append(s[i].pop())
                out.append(tuple(tuple(p) for p in s))
    return out


def _all_states():
    start = ((0, 1, 2), (), ())
    seen = {start}
    q = deque([start])
    while q:
        s = q.popleft()
        for n in _moves(s):
            if n not in seen:
                seen.add(n)
                q.append(n)
    return sorted(seen)


_STATES = None


def _dist(a, b):
    q = deque([(a, 0)])
    seen = {a}
    while q:
        s, d = q.popleft()
        if s == b:
            return d
        for n in _moves(s):
            if n not in seen:
                seen.add(n)
                q.append((n, d + 1))
    return 99


TOWER_LEVELS = {1: 1, 2: 2, 3: 3, 4: 3, 5: 4, 6: 4, 7: 5, 8: 5, 9: 6, 10: 6}


class TowerPlanner(Exercise):
    family = "tower_planner"
    show_guide = False
    TWISTS = {5: "Trickier towers: you'll need to plan 4 moves ahead!",
              9: "Expert towers - 6 moves! Make a plan before your first move."}

    def setup(self):
        global _STATES
        if _STATES is None:
            _STATES = _all_states()
        self.target_moves = TOWER_LEVELS[self.level]
        self.rounds = 2
        self.round = 0
        self.i = 0
        self.scores = []
        self.plan_ms = []
        self.extra = 0
        self._new_problem()

    def _new_problem(self):
        rng = self.rng
        for _ in range(300):
            a, b = rng.sample(_STATES, 2)
            if _dist(a, b) == self.target_moves:
                break
        self.state_now = [list(p) for p in a]
        self.goal = b
        self.best = _dist(a, b)
        self.moves = 0
        self.held = None
        self.state = "solve"
        self.st = 0.0
        self.round_ms = None
        self.first_move_ms = None

    def backdrop(self):
        def deco(s):
            w, h = s.get_size()
            pygame.draw.rect(s, (140, 190, 110), (0, 600, w, h - 600))
            for x in range(0, w, 90):
                gfx.aacircle(s, (120, 176, 96), (x, 606), 40)
        return scenery.gradient_scene(("orchard",), (170, 220, 250), (236, 248, 255), deco)

    def instructions(self):
        return "Make your baskets look like the picture! Tap a stick to lift the top fruit, then tap where it goes."

    def progress(self):
        return (self.round + (1 if self.state == "solved" else 0)) / self.rounds

    def on_begin(self):
        self.round_ms = self.now

    def _peg_x(self, i):
        return W // 2 - 380 + i * 330

    def step(self):
        self.st += DT
        if self.state == "solved" and self.st > 1.8:
            self.round += 1
            if self.round >= self.rounds:
                self._score()
            else:
                self._new_problem()
                self.round_ms = self.now

    def on_press(self, pos):
        if self.state != "solve" or pos[1] < 250:
            return
        for i in range(3):
            if abs(pos[0] - self._peg_x(i)) < 150:
                self._tap_peg(i)
                return

    def on_key(self, key):
        if self.state == "solve" and pygame.K_1 <= key <= pygame.K_3:
            self._tap_peg(key - pygame.K_1)

    def _tap_peg(self, i):
        if self.round_ms is None:
            self.round_ms = self.now
        if self.held is None:
            if self.state_now[i]:
                self.held = i
                self.app.audio.play("pop", 0.5)
            return
        if i == self.held:
            self.held = None
            return
        if len(self.state_now[i]) >= CAPS[i]:
            self.app.audio.play("denied", 0.3)
            self.show_banner("That stick is full!", (130, 120, 200), 1.0)
            return
        self.state_now[i].append(self.state_now[self.held].pop())
        self.held = None
        self.moves += 1
        if self.first_move_ms is None:
            self.first_move_ms = self.now
            self.plan_ms.append(self.now - self.round_ms)
        self.app.audio.play("tick", 0.6)
        if tuple(tuple(p) for p in self.state_now) == self.goal:
            extra = self.moves - self.best
            self.extra += max(0, extra)
            sc = 1.0 if extra <= 0 else (0.8 if extra <= 2 else (0.6 if extra <= 4 else 0.4))
            self.scores.append(sc)
            self.r["trials"] += 1
            self.r["rts"].append(self.now - self.round_ms)
            if extra <= 0:
                self.r["correct"] += 1
                self.cheer(None, "star")
                self.show_banner(f"Perfect - only {self.best} move{'s' if self.best > 1 else ''}!", (60, 170, 100), 1.6)
            else:
                self.show_banner("Solved! Can you do it in fewer moves next time?", (90, 140, 200), 1.6)
                self.app.audio.play("correct", 0.6)
            self.state = "solved"
            self.st = 0.0
        elif self.moves >= self.best * 3 + 8:
            self.scores.append(0.25)
            self.r["trials"] += 1
            self.show_banner("Great effort! Let's try a new one.", (130, 120, 200), 1.6)
            self.state = "solved"
            self.st = 0.0

    def _score(self):
        sc = sum(self.scores) / max(1, len(self.scores))
        self.r["targets"] = self.rounds
        plan = sum(self.plan_ms) / len(self.plan_ms) if self.plan_ms else None
        self.finish(sc, sc >= 0.4, min_moves=self.target_moves, extra_moves=self.extra,
                    plan_ms=int(plan) if plan else None)

    def outro_text(self, score, passed):
        if not passed:
            return "Good thinking! Planning gets easier with practice."
        return "Brilliant planner!" if score >= 0.9 else "Well planned!"

    def outro_detail(self):
        return "Thinking before moving is a real superpower!"

    def _draw_pegs(self, surf, state, x0, base_y, scale=1.0, held=None, peg_x=None):
        for i in range(3):
            x = peg_x(i) if peg_x else x0 + i * 150 * scale
            hgt = (CAPS[i] * 96 + 30) * scale
            pygame.draw.rect(surf, (120, 80, 50), (x - 8 * scale, base_y - hgt, 16 * scale, hgt), border_radius=int(6 * scale))
            pygame.draw.rect(surf, (150, 104, 70), (x - 110 * scale, base_y - 6 * scale, 220 * scale, 20 * scale),
                             border_radius=int(8 * scale))
            for j, item in enumerate(state[i]):
                y = base_y - 50 * scale - j * 92 * scale
                if held == i and j == len(state[i]) - 1:
                    y -= 40 * scale + 6 * math.sin(self.t * 6)
                things.draw(surf, FRUIT[item], (x, y), int(104 * scale))

    def draw_play(self, surf):
        # goal picture
        g = pygame.Rect(W - 420, 196, 380, 230)
        gfx.panel(surf, g, (255, 255, 255), 26, (230, 170, 60), 5)
        gfx.text(surf, "Make this:", 28, INK, (g.x + 20, g.y + 24), "midleft", "title")
        self._draw_pegs(surf, self.goal, g.x + 80, g.bottom - 14, 0.5)
        gfx.text(surf, f"Moves: {self.moves}", 36, INK, (60, 140), "midleft", "title")
        gfx.text(surf, f"Best: {self.best}", 30, INK_SOFT, (60, 186), "midleft", "title")
        self._draw_pegs(surf, self.state_now, 0, 640, 1.0, self.held, self._peg_x)
        if self.held is not None:
            gfx.text(surf, "Now tap where it goes", 30, INK, (W // 2 - 120, 160), "center", "title")

    def draw_example(self, surf, r):
        st = ((0, 1), (2,), ())
        self._draw_pegs(surf, st, r.x + 70, r.bottom - 10, 0.42)
        gfx.icon(surf, "next", (r.centerx + 20, r.centery), 34, INK_SOFT)
        st2 = ((0,), (2,), (1,))
        self._draw_pegs(surf, st2, r.centerx + 90, r.bottom - 10, 0.42)

    def bot(self, ok, rng):
        if self.state != "solve":
            return None
        cur = tuple(tuple(p) for p in self.state_now)
        if self.held is not None:
            nxt = None
            if ok:
                best = None
                for i in range(3):
                    if i != self.held and len(self.state_now[i]) < CAPS[i]:
                        s = [list(p) for p in self.state_now]
                        s[i].append(s[self.held].pop())
                        d = _dist(tuple(tuple(p) for p in s), self.goal)
                        if best is None or d < best:
                            best, nxt = d, i
            else:
                opts = [i for i in range(3) if i != self.held and len(self.state_now[i]) < CAPS[i]]
                nxt = rng.choice(opts) if opts else self.held
            return ("key", pygame.K_1 + nxt, 10)
        d0 = _dist(cur, self.goal)
        for i in range(3):
            if not self.state_now[i]:
                continue
            for j in range(3):
                if i != j and len(self.state_now[j]) < CAPS[j]:
                    s = [list(p) for p in self.state_now]
                    s[j].append(s[i].pop())
                    if not ok or _dist(tuple(tuple(p) for p in s), self.goal) < d0:
                        return ("key", pygame.K_1 + i, 8)
        return None


# ============================================================================= Pattern Puzzles
SHAPE_COLS = [(240, 100, 110), (80, 150, 240), (90, 196, 110), (250, 196, 60), (170, 110, 240)]


def draw_tile(surf, tile, rect):
    """One pattern tile in rect."""
    gfx.panel(surf, rect, (255, 255, 255), 18, (200, 206, 236), 3, drop=False)
    k = tile.get("kind")
    c = rect.center
    s = min(rect.w, rect.h)
    if k == "thing":
        sc = tile.get("scale", 1.0)
        things.draw(surf, tile["name"], c, int(s * 0.78 * sc))
    elif k == "dots":
        n = tile["n"]
        cols = 3 if n > 4 else 2 if n > 1 else 1
        rows = math.ceil(n / cols)
        for j in range(n):
            rr, cc = divmod(j, cols)
            x = c[0] + (cc - (cols - 1) / 2) * s * 0.26
            y = c[1] + (rr - (rows - 1) / 2) * s * 0.26
            gfx.aacircle(surf, (60, 50, 80), (x, y), s * 0.1)
            gfx.aacircle(surf, tile.get("col", (240, 120, 120)), (x, y), s * 0.085)
    elif k == "arrow":
        a = math.radians(tile["rot"])
        pts = [(0, -0.36), (0.26, 0.0), (0.1, 0.0), (0.1, 0.34), (-0.1, 0.34), (-0.1, 0.0), (-0.26, 0.0)]
        out = [(c[0] + (x * math.cos(a) - y * math.sin(a)) * s, c[1] + (x * math.sin(a) + y * math.cos(a)) * s)
               for x, y in pts]
        gfx.aapoly(surf, tile.get("col", (90, 150, 240)), out)
    elif k == "num":
        gfx.text(surf, str(tile["n"]), int(s * 0.5), INK, c, "center", "title")
    elif k == "shape":
        gfx.mem_shape(surf, tile["shape"], c, s * 0.34 * tile.get("scale", 1.0), tile["col"])
    elif k == "q":
        gfx.text(surf, "?", int(s * 0.6), (150, 160, 210), c, "center", "title")


class PatternPuzzles(ChoiceExercise):
    family = "pattern_path"
    n_items = 4
    TWISTS = {4: "Growing patterns: watch how things change, not just what repeats!",
              7: "Number patterns: find the rule - like 'add 2 each time'!",
              8: "Grid puzzles: every row and column follows the rule!"}

    def instructions(self):
        return "What comes next? Find the rule of the pattern, then pick the missing piece!"

    def _row_picture(self, tiles):
        def paint(surf, rect):
            n = len(tiles)
            size = min(130, int((rect.w - (n - 1) * 14) / n), rect.h - 8)
            total = n * size + (n - 1) * 14
            x0 = rect.centerx - total // 2
            for j, t in enumerate(tiles):
                draw_tile(surf, t, pygame.Rect(x0 + j * (size + 14), rect.centery - size // 2, size, size))
        return paint

    def _grid_picture(self, grid):
        def paint(surf, rect):
            size = min(110, (rect.h - 24) // 3)
            total = 3 * size + 2 * 12
            x0, y0 = rect.centerx - total // 2, rect.centery - total // 2
            for rr in range(3):
                for cc in range(3):
                    draw_tile(surf, grid[rr][cc], pygame.Rect(x0 + cc * (size + 12), y0 + rr * (size + 12), size, size))
        return paint

    def _opt(self, tile):
        def paint(surf, rect):
            s = min(rect.w, rect.h)
            draw_tile(surf, tile, pygame.Rect(rect.centerx - s // 2, rect.centery - s // 2, s, s))
        return ("", paint)

    def _choice(self, prompt, pic, answer, wrongs, explain, grid=False):
        wrongs = [w for w in wrongs if w != answer][:3]
        opts = [answer] + wrongs
        self.rng.shuffle(opts)
        return Choice(prompt, [self._opt(t) for t in opts], opts.index(answer), picture=pic, explain=explain,
                      pic_options=True, pic_h=230 if grid else 150)

    def make_items(self):
        lv, rng = self.level, self.rng
        makers = {1: [self._ab], 2: [self._ab, self._abc], 3: [self._abc, self._aab], 4: [self._grow, self._aab],
                  5: [self._rot, self._grow], 6: [self._two_attr, self._rot], 7: [self._numbers, self._two_attr],
                  8: [self._grid, self._numbers], 9: [self._grid2, self._numbers], 10: [self._grid2, self._numbers2]}
        items = []
        pool = makers[lv]
        for j in range(self.n_items):
            items.append(pool[j % len(pool)]())
        rng.shuffle(items)
        return items

    def _things(self, n):
        pool = [x for x, _, cat, _ in things.SPECS if cat in ("food", "toys", "nature")]
        return self.rng.sample(pool, n)

    def _ab(self):
        a, b, c = self._things(3)
        seq = [a, b, a, b, a]
        tiles = [{"kind": "thing", "name": x} for x in seq] + [{"kind": "q"}]
        ans = {"kind": "thing", "name": b}
        return self._choice("What comes next?", self._row_picture(tiles), ans,
                            [{"kind": "thing", "name": a}, {"kind": "thing", "name": c}],
                            "The pattern goes one, two, one, two - so next comes the second one.")

    def _abc(self):
        a, b, c, d = self._things(4)
        seq = [a, b, c, a, b]
        tiles = [{"kind": "thing", "name": x} for x in seq] + [{"kind": "q"}]
        return self._choice("What comes next?", self._row_picture(tiles), {"kind": "thing", "name": c},
                            [{"kind": "thing", "name": a}, {"kind": "thing", "name": d}],
                            "Three things repeat in the same order.")

    def _aab(self):
        a, b, c = self._things(3)
        seq = [a, a, b, a, a]
        tiles = [{"kind": "thing", "name": x} for x in seq] + [{"kind": "q"}]
        return self._choice("What comes next?", self._row_picture(tiles), {"kind": "thing", "name": b},
                            [{"kind": "thing", "name": a}, {"kind": "thing", "name": c}],
                            "Two the same, then one different - again and again.")

    def _grow(self):
        col = self.rng.choice(SHAPE_COLS)
        start = self.rng.randint(1, 2)
        seq = [start + j for j in range(4)]
        tiles = [{"kind": "dots", "n": n, "col": col} for n in seq] + [{"kind": "q"}]
        ans = {"kind": "dots", "n": seq[-1] + 1, "col": col}
        return self._choice("How many dots come next?", self._row_picture(tiles), ans,
                            [{"kind": "dots", "n": seq[-1], "col": col}, {"kind": "dots", "n": seq[-1] + 2, "col": col}],
                            "One more dot each time!")

    def _rot(self):
        col = self.rng.choice(SHAPE_COLS)
        step = self.rng.choice((90, -90))
        start = self.rng.choice((0, 90, 180, 270))
        seq = [(start + j * step) % 360 for j in range(5)]
        tiles = [{"kind": "arrow", "rot": r, "col": col} for r in seq] + [{"kind": "q"}]
        ans = {"kind": "arrow", "rot": (seq[-1] + step) % 360, "col": col}
        wrong = [{"kind": "arrow", "rot": (seq[-1] - step) % 360, "col": col},
                 {"kind": "arrow", "rot": seq[-1], "col": col}]
        return self._choice("Which way does the next arrow point?", self._row_picture(tiles), ans, wrong,
                            "The arrow turns a quarter turn each time.")

    def _two_attr(self):
        shapes = self.rng.sample(gfx.MEM_SHAPES[:5], 3)
        cols = self.rng.sample(SHAPE_COLS, 2)
        seq = [(shapes[j % 3], cols[j % 2]) for j in range(5)]
        tiles = [{"kind": "shape", "shape": s, "col": c} for s, c in seq] + [{"kind": "q"}]
        a_s, a_c = shapes[5 % 3], cols[5 % 2]
        ans = {"kind": "shape", "shape": a_s, "col": a_c}
        wrong = [{"kind": "shape", "shape": a_s, "col": cols[0] if a_c == cols[1] else cols[1]},
                 {"kind": "shape", "shape": shapes[0] if a_s != shapes[0] else shapes[1], "col": a_c}]
        return self._choice("Shape AND colour both follow a rule. What comes next?", self._row_picture(tiles), ans,
                            wrong, "The shapes repeat in threes while the colours take turns.")

    def _numbers(self):
        step = self.rng.choice((2, 3, 5, 10))
        start = self.rng.randint(1, 9)
        seq = [start + step * j for j in range(4)]
        tiles = [{"kind": "num", "n": n} for n in seq] + [{"kind": "q"}]
        ans = {"kind": "num", "n": seq[-1] + step}
        wrong = [{"kind": "num", "n": seq[-1] + step + 1}, {"kind": "num", "n": seq[-1] + 1},
                 {"kind": "num", "n": seq[-1] + step - 1}]
        return self._choice("Which number comes next?", self._row_picture(tiles), ans, wrong,
                            f"The rule is: add {step} each time.")

    def _numbers2(self):
        if self.rng.random() < 0.5:
            start = self.rng.randint(1, 3)
            seq = [start * (2 ** j) for j in range(4)]
            ans = seq[-1] * 2
            why = "Each number is double the one before."
        else:
            start = self.rng.randint(1, 5)
            seq = [start]
            for j in range(1, 4):
                seq.append(seq[-1] + j)
            ans = seq[-1] + 4
            why = "Add 1, then 2, then 3... the steps grow by one."
        tiles = [{"kind": "num", "n": n} for n in seq] + [{"kind": "q"}]
        wrong = [{"kind": "num", "n": ans + 1}, {"kind": "num", "n": ans - 2}, {"kind": "num", "n": ans + 2}]
        return self._choice("Find the rule - which number is next?", self._row_picture(tiles), {"kind": "num", "n": ans},
                            wrong, why)

    def _grid(self):
        a, b, c, d = self._things(4)
        base = [a, b, c]
        grid = [[{"kind": "thing", "name": base[(r + col) % 3]} for col in range(3)] for r in range(3)]
        ans = grid[2][2]
        grid[2][2] = {"kind": "q"}
        wrong = [{"kind": "thing", "name": base[(2 + 2 + 1) % 3]}, {"kind": "thing", "name": d}]
        return self._choice("Every row and column has each thing once. What is missing?", self._grid_picture(grid), ans,
                            wrong, "Each row has one of each - find the one this row is missing.", grid=True)

    def _grid2(self):
        shapes = self.rng.sample(gfx.MEM_SHAPES[:5], 3)
        cols = self.rng.sample(SHAPE_COLS, 3)
        grid = [[{"kind": "shape", "shape": shapes[col], "col": cols[r]} for col in range(3)] for r in range(3)]
        ans = grid[2][2]
        grid[2][2] = {"kind": "q"}
        wrong = [{"kind": "shape", "shape": shapes[2], "col": cols[1]}, {"kind": "shape", "shape": shapes[1], "col": cols[2]},
                 {"kind": "shape", "shape": shapes[0], "col": cols[2]}]
        return self._choice("Rows share a colour, columns share a shape. What is missing?", self._grid_picture(grid), ans,
                            wrong, "Look along the row for the colour and up the column for the shape.", grid=True)

    def praise(self):
        return self.rng.choice(["Pattern master!", "You found the rule!", "Clever thinking!", "Brilliant!"])

    def outro_detail(self):
        return f"{self.r['correct']} of {self.r['trials']} patterns cracked!"


# ============================================================================= Sorting Station
def _rules():
    food, toys = things.by_category("food"), things.by_category("toys")
    clothes, nature, travel = things.by_category("clothes"), things.by_category("nature"), things.by_category("travel")
    two = [("Food", food, "Toys", toys), ("Clothes", clothes, "Nature", nature), ("Warm", things.WARM, "Cold", things.COLD),
           ("Round", things.ROUND, "Not round", things.NOT_ROUND), ("Travel", travel, "Food", food)]
    three = [("Food", food, "Toys", toys, "Clothes", clothes), ("Nature", nature, "Travel", travel, "Food", food)]
    return two, three


class SortingStation(Exercise):
    family = "sorting_station"
    show_guide = False
    TWISTS = {5: "Halfway through, the signs on the bins change! Read the new signs.",
              8: "Three bins now - left, middle or right!"}

    def setup(self):
        lv = self.level
        self.n = 12 + lv
        self.fall = max(1.2, 2.6 - 0.14 * lv)
        self.switch = lv >= 5
        two, three = _rules()
        rng = self.rng
        if lv >= 8:
            self.rule_sets = [rng.choice(three)]
        else:
            sets = rng.sample(two, 2)
            self.rule_sets = sets if self.switch else sets[:1]
        self.rule_k = 0
        self.items = []
        self._make_items()
        self.i = -1
        self.state = "gap"
        self.st = 0.0
        self.on_ms = None
        self.fly = None
        self.fb = None
        self.miss_run = 0

    def _bins(self, rs):
        return [(rs[j], rs[j + 1]) for j in range(0, len(rs), 2)]

    def _make_items(self):
        rng = self.rng
        self.items = []
        for j in range(self.n):
            rk = 0 if (not self.switch or j < self.n // 2) else min(1, len(self.rule_sets) - 1)
            bins = self._bins(self.rule_sets[rk])
            b = rng.randrange(len(bins))
            others = {x for k, (_, lst) in enumerate(bins) if k != b for x in lst}
            pool = [x for x in bins[b][1] if x not in others]
            self.items.append({"name": rng.choice(pool), "bin": b, "rk": rk})

    def backdrop(self):
        def deco(s):
            w, h = s.get_size()
            pygame.draw.rect(s, (200, 206, 220), (w // 2 - 120, 100, 240, 470), border_radius=30)
            pygame.draw.rect(s, (170, 176, 196), (w // 2 - 100, 100, 200, 470), border_radius=24)
            for y in range(130, 560, 44):
                pygame.draw.line(s, (150, 156, 180), (w // 2 - 96, y), (w // 2 + 96, y), 3)
        return scenery.gradient_scene(("factory",), (250, 236, 200), (250, 220, 180), deco)

    def instructions(self):
        names = " or ".join(name for name, _ in self._bins(self.rule_sets[0]))
        return f"Sort each thing into the right bin - {names}! Be quick, but careful."

    def progress(self):
        return max(0, self.i) / self.n

    def on_begin(self):
        self._next()

    def _next(self):
        self.i += 1
        if self.i >= self.n:
            self._score()
            return
        it = self.items[self.i]
        if it["rk"] != self.rule_k:
            self.rule_k = it["rk"]
            self.state = "signs"
            self.st = 0.0
            self.speak("The signs changed! Read the new bins.")
            return
        self.state = "gap"
        self.st = 0.0
        self.on_ms = None

    def _bin_rects(self):
        n = len(self._bins(self.rule_sets[self.rule_k]))
        if n == 2:
            return [pygame.Rect(60, 470, 360, 220), pygame.Rect(W - 420, 470, 360, 220)]
        return [pygame.Rect(30, 470, 330, 220), pygame.Rect(W // 2 - 165, 580, 330, 120), pygame.Rect(W - 360, 470, 330, 220)]

    def step(self):
        self.st += DT
        if self.fly:
            self.fly[3] += DT
            if self.fly[3] > 0.4:
                self.fly = None
        if self.state == "signs" and self.st >= 2.2:
            self.state = "gap"
            self.st = 0.0
        elif self.state == "gap" and self.st >= 0.35:
            self.state = "fall"
            self.st = 0.0
            self.on_ms = self.now
        elif self.state == "fall" and self.st >= self.fall:
            self.r["omissions"] += 1
            self.r["trials"] += 1
            self.miss_run += 1
            self.fb = ("Missed one - next!", self.t)
            if self.miss_run >= 2:
                self.miss_run = 0
                self.lapse(int(self.fall * 1000))
            self._next()

    def _y(self):
        return 160 + 380 * min(1.0, self.st / self.fall)

    def _sort(self, b):
        if self.state != "fall":
            return
        it = self.items[self.i]
        rt = self.now - self.on_ms
        self.r["trials"] += 1
        self.r["rts"].append(rt)
        self.miss_run = 0
        r = self._bin_rects()[b]
        self.fly = [it["name"], W // 2, self._y(), 0.0, r.center]
        if b == it["bin"]:
            self.r["correct"] += 1
            self.r["hits"] += 1
            self.app.audio.play("coin", 0.6)
            self.fb = None
        else:
            self.r["commissions"] += 1
            self.app.audio.play("denied", 0.35)
            self.fb = ("Oops - wrong bin!", self.t)
        self._next()

    def on_press(self, pos):
        for b, r in enumerate(self._bin_rects()):
            if r.collidepoint(pos):
                self._sort(b)
                return

    def on_key(self, key):
        n = len(self._bin_rects())
        if key in (pygame.K_LEFT, pygame.K_a):
            self._sort(0)
        elif key in (pygame.K_RIGHT, pygame.K_d):
            self._sort(n - 1)
        elif key in (pygame.K_DOWN, pygame.K_s) and n == 3:
            self._sort(1)

    def _score(self):
        acc = self.r["correct"] / max(1, self.n)
        rts = sorted(self.r["rts"])
        med = rts[len(rts) // 2] if rts else None
        speed = gfx.clamp((self.fall * 1000 - (med or self.fall * 1000)) / (self.fall * 700), 0, 1)
        self.r["targets"] = self.n
        self.finish(acc * (0.75 + 0.25 * speed), True, median_rt=med, switched=self.switch)

    def outro_detail(self):
        return f"You sorted {self.r['correct']} of {self.n} things into the right bins!"

    def draw_play(self, surf):
        ui = self.app.ui
        bins = self._bins(self.rule_sets[self.rule_k])
        for b, (r, (name, lst)) in enumerate(zip(self._bin_rects(), bins)):
            held = ui.held(r) and self.state == "fall"
            rr = r.move(0, 5 if held else 0)
            col = [(90, 160, 230), (240, 150, 80), (120, 190, 120)][b]
            gfx.panel(surf, rr, gfx.lighter(col, 0.75), 30, col, 7)
            gfx.text(surf, name, gfx.fit_size(name, 40, rr.w - 30, "title"), gfx.darker(col, 0.6), (rr.centerx, rr.y + 40),
                     "center", "title")
            ex = [x for x in lst][:3]
            for j, x in enumerate(ex):
                things.draw(surf, x, (rr.centerx + (j - 1) * 84, rr.bottom - (60 if rr.h > 150 else 36)),
                            60 if rr.h > 150 else 44, alpha=170)
        if self.state == "fall" and 0 <= self.i < self.n:
            it = self.items[self.i]
            things.draw(surf, it["name"], (W // 2, int(self._y())), 150)
            lab = things.label(it["name"])
            gfx.text(surf, lab, 30, INK, (W // 2, int(self._y()) + 86), "center", "title")
        if self.fly:
            name, x, y, t, dest = self.fly
            k = min(1.0, t / 0.4)
            things.draw(surf, name, (x + (dest[0] - x) * k, y + (dest[1] - y) * k), int(150 - 80 * k))
        if self.state == "signs":
            gfx.text(surf, "New signs on the bins!", 44, WHITE, (W // 2, 300), "center", "title", shadow=(120, 80, 40),
                     outline=3)
        if self.fb and self.t - self.fb[1] < 0.8:
            gfx.text(surf, self.fb[0], 34, WHITE, (W // 2, 120), "center", "title", shadow=(80, 60, 120), outline=2)

    def draw_example(self, surf, r):
        name1, lst1, name2, lst2 = self.rule_sets[0][:4]
        gfx.text(surf, name1, 28, (60, 120, 200), (r.x + r.w * 0.2, r.y + 26), "center", "title")
        gfx.text(surf, name2, 28, (200, 110, 50), (r.x + r.w * 0.8, r.y + 26), "center", "title")
        things.draw(surf, lst1[0], (r.x + r.w * 0.2, r.centery + 16), 72)
        things.draw(surf, lst2[0], (r.x + r.w * 0.8, r.centery + 16), 72)
        gfx.icon(surf, "back", (r.centerx - 40, r.centery + 16), 34, INK_SOFT)
        gfx.icon(surf, "next", (r.centerx + 40, r.centery + 16), 34, INK_SOFT)

    def bot(self, ok, rng):
        if self.state != "fall" or self.on_ms is None or self.now - self.on_ms < 500:
            return None
        b = self.items[self.i]["bin"]
        if not ok:
            b = (b + 1) % len(self._bin_rects())
        return ("press", self._bin_rects()[b].center, 6)
