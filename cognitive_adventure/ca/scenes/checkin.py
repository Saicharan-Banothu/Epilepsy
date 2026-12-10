"""Explorer Check-in: the first-run assessment (patent: survey-based assessment + game-based
interaction -> analytical engine -> personalised plan).

    intro & consent  ->  caregiver questions (background + 21 ratings, one per screen)
    ->  hand-over  ->  Explorer Camp (5 baseline mini-games)  ->  child feelings check (8 items)
    ->  analysis (architecture layers, animated)  ->  explorer card + parent summary

Can be skipped (age only) and repeated any time from the Parents area.
"""
import datetime
import random

import pygame

from .. import gfx, host
from ..app import Scene
from ..art import critters
from ..cognitive import instruments, decision, catalog
from ..cognitive.preprocessing import DOMAIN_LABELS
from ..config import (W, H, WHITE, INK, INK_SOFT, GOLD, STAR, GREEN, BLUE, PANEL, PANEL_EDGE, PURPLE, TEAL, ORANGE,
                      PAPER, GRAY_DARK, RED)
from .. import exercises as ex
from .common import menu_bg, showcase

CAMP_GUIDE = "panda"
CAMP_TASKS = [  # (task id used by acquisition.score_baseline, exercise family, badge name)
    ("lightning", "lightning", "Lightning Badge"),
    ("star_watch", "go_nogo", "Watchful Badge"),
    ("memory_path", "memory_path", "Pathfinder Badge"),
    ("spot_it", "spot_it", "Sharp Eyes Badge"),
    ("switch_sort", "switch_sort", "Shape-Shifter Badge"),
]
DOMAIN_ICON = {"attention": "eye", "inhibition": "hand", "memory": "cards", "speed": "bolt", "flexibility": "refresh",
               "emotional": "heart", "calm": "leaf"}
SECTION = {"attention": "Attention", "impulsivity": "Impulse control", "memory": "Memory",
           "anxiety": "Worries", "emotional": "Feelings"}


class CheckinScene(Scene):
    music = "lobby"

    def __init__(self, app, retake=False, back_to=None):
        super().__init__(app)
        self.retake = retake
        self.back_to = back_to
        self.page = "intro"
        self.page_t = 0.0
        self.consent = retake
        child = app.save.get("child", {})
        self.parent_info = {"age": child.get("age")} if child.get("age") else {}
        self.parent_ratings = {}
        self.child_ratings = {}
        self.tasks = {}
        self.q_items = [dict(it, section="info") for it in instruments.PARENT_INFO] + \
                       [dict(it, kind="rating", section=it["domain"]) for it in instruments.PARENT_ITEMS]
        self.qi = 0
        self.age_pick = child.get("age")
        self.camp_i = 0
        self.exercise = None
        self.badge_t = 0.0
        self.ci = 0
        self.report = None
        self.show_parent = False
        self.name = app.save.get("player_name", "Explorer")

    # ------------------------------------------------------------------ helpers
    @property
    def age(self):
        return int(self.parent_info.get("age") or self.age_pick or 9)

    def camp_tasks(self):
        return [t for t in CAMP_TASKS if self.age >= next((b["min_age"] for b in instruments.BASELINE_TASKS
                                                          if b["id"] == t[0]), 5)]

    def go(self, page):
        self.page = page
        self.page_t = 0.0
        if page == "handoff":
            host.speak(f"Thank you! Now it's {self.name}'s turn.")
        elif page == "camp":
            self.app.audio.music("calm")

    def back(self):
        if self.page == "parent" and self.qi > 0:
            self.qi -= 1
        elif self.page in ("intro", "age_only"):
            self.leave()

    def leave(self):
        app = self.app
        if self.back_to:
            app.switch(self.back_to())
            return
        from .lobby import LobbyScene
        if app.daily_reward:
            from .boot import DailyChestScene
            app.switch(DailyChestScene(app))
        else:
            app.switch(LobbyScene(app))

    # ------------------------------------------------------------------ update / events
    def update(self):
        super().update()
        self.page_t += 1 / 60
        if self.page == "camp" and self.exercise is not None:
            self.exercise.update()
            if self.exercise.finished:
                tid = self.camp_tasks()[self.camp_i][0]
                self.tasks[tid] = self.exercise.result
                self.exercise = None
                self.app.audio.set_duck(1.0)
                self.badge_t = 0.0
                self.camp_i += 1
                self.app.audio.play("levelup")
                self.app.overlay_fx.confetti(W // 2, 220, 40)
        if self.page == "camp":
            self.badge_t += 1 / 60

    def on_event(self, e):
        if self.page == "camp" and self.exercise is not None:
            self.exercise.on_event(e)
            return
        if e.type != pygame.KEYDOWN:
            return
        if self.page == "parent" and pygame.K_1 <= e.key <= pygame.K_9:
            self._key_answer(e.key - pygame.K_1)
        elif self.page == "feelings" and pygame.K_1 <= e.key <= pygame.K_3:
            self._child_answer(e.key - pygame.K_1)

    # ------------------------------------------------------------------ draw dispatch
    def draw(self, surf):
        if self.page == "camp" and self.exercise is not None:
            self.exercise.draw(surf)
            return
        bg = {"intro": ((50, 70, 160), (120, 90, 200)), "parent": ((44, 60, 120), (70, 110, 170)),
              "age_only": ((44, 60, 120), (70, 110, 170)), "handoff": ((60, 80, 190), (150, 100, 210)),
              "camp": ((40, 110, 150), (90, 170, 140)), "feelings": ((70, 80, 170), (170, 110, 190)),
              "analysis": ((20, 26, 60), (40, 50, 110)), "reveal": ((60, 60, 170), (200, 110, 160))}[self.page]
        menu_bg(surf, self.t, bg[0], bg[1], self.app.settings.get("reduce_motion"))
        getattr(self, "draw_" + self.page)(surf)

    # ------------------------------------------------------------------ 1. intro & consent
    def draw_intro(self, surf):
        app, ui = self.app, self.app.ui
        gfx.title(surf, "Explorer Check-in", 56, (W // 2, 62), GOLD)
        critters.draw_critter(surf, CAMP_GUIDE, (150, 470), 210, "awake", self.t, wave=True)
        r = pygame.Rect(300, 112, 930, 470)
        gfx.panel(surf, r, PANEL, 26, PANEL_EDGE, 4)
        gfx.icon(surf, "shield", (r.x + 44, r.y + 42), 38, (140, 220, 255))
        gfx.text(surf, "For parents and caregivers", 30, WHITE, (r.x + 78, r.y + 42), "midleft", "title")
        body = (f"Every child is different. Before the adventure begins, this short check-in learns how "
                f"{self.name} focuses, remembers and feels, so every level can be tailored to them.\n"
                f"About 10 minutes: first some questions for you (3 min), then 5 short games for {self.name}.")
        h = gfx.text_block(surf, body, 24, (228, 233, 252), (r.x + 36, r.y + 74, r.w - 72, 170), "bold", align="left")
        y = r.y + 92 + h
        for ic, col, txt in (("info", (255, 210, 120), "This is a personalisation check, NOT a medical test or diagnosis."),
                             ("lock", (150, 230, 170), "Answers are stored on this device. Cloud backup only if you sign in."),
                             ("refresh", (160, 200, 255), "You can repeat it or change answers any time in the Parents area.")):
            gfx.icon(surf, ic, (r.x + 50, y + 14), 28, col)
            gfx.text(surf, txt, gfx.fit_size(txt, 24, r.w - 120, "bold"), WHITE, (r.x + 80, y + 14), "midleft", "bold")
            y += 44
        cb = pygame.Rect(r.x + 36, y + 14, r.w - 72, 66)
        gfx.panel(surf, cb, (54, 62, 116), 16, GOLD if self.consent else PANEL_EDGE, 3, drop=False)
        box = pygame.Rect(cb.x + 18, cb.centery - 20, 40, 40)
        pygame.draw.rect(surf, WHITE, box, border_radius=8)
        if self.consent:
            gfx.icon(surf, "check", box.center, 34, (40, 150, 84))
        txt = f"I am {self.name}'s parent or legal guardian and I agree to this check-in."
        gfx.text(surf, txt, gfx.fit_size(txt, 25, cb.w - 100, "bold"), WHITE, (box.right + 18, cb.centery), "midleft", "bold")
        if ui.clicked(cb):
            self.consent = not self.consent
            app.audio.play("tick")
        if ui.button(surf, (W - 430, H - 112, 400, 84), "Start check-in", GREEN, icon="play", size=30, enabled=self.consent):
            app.save["consent"] = {"checkin": True, "date": datetime.date.today().isoformat()}
            app.mark_dirty()
            self.go("parent")
        if not self.retake and ui.button(surf, (300, H - 104, 290, 68), "Skip for now", GRAY_DARK, size=24):
            self.go("age_only")
        if self.retake and ui.button(surf, (300, H - 104, 230, 68), "Cancel", RED, icon="back", size=24):
            self.leave()

    # ------------------------------------------------------------------ skip: age only
    def draw_age_only(self, surf):
        ui = self.app.ui
        gfx.title(surf, f"How old is {self.name}?", 48, (W // 2, 90))
        gfx.text(surf, "We use age to pick the right starting difficulty.", 24, WHITE, (W // 2, 150), "center", "bold",
                 shadow=(0, 0, 0))
        self._age_grid(surf, 230)
        if ui.button(surf, (W // 2 - 170, H - 120, 340, 84), "Continue", GREEN, icon="check", size=30,
                     enabled=self.age_pick is not None):
            app = self.app
            app.save.setdefault("child", {})["age"] = int(self.age_pick)
            app.save["checkin_skipped"] = datetime.date.today().isoformat()
            app.cog.set_age(int(self.age_pick))
            app.mark_dirty()
            self.leave()

    def _age_grid(self, surf, y0):
        ui = self.app.ui
        ages = list(range(5, 16))
        for i, a in enumerate(ages):
            row, col = divmod(i, 6)
            n_row = 6 if row == 0 else len(ages) - 6
            x0 = W // 2 - (n_row * 150 - 20) // 2
            r = pygame.Rect(x0 + col * 150, y0 + row * 130, 130, 110)
            sel = self.age_pick == a
            if ui.button(surf, r, str(a), GOLD if sel else BLUE, size=48, sound="tick"):
                self.age_pick = a
                return a
        return None

    # ------------------------------------------------------------------ 2. caregiver questions
    def _key_answer(self, i):
        it = self.q_items[self.qi]
        if it["kind"] == "rating" and i < 4:
            self._answer(i)
        elif it["kind"] == "choice" and i < len(it["options"]):
            self._answer(it["options"][i][0])

    def _answer(self, value):
        it = self.q_items[self.qi]
        if it["kind"] == "rating":
            self.parent_ratings[it["id"]] = int(value)
        else:
            self.parent_info[it["id"]] = value
            if it["id"] == "age":
                self.age_pick = value
        self.app.audio.play("tick")
        self.qi += 1
        if self.qi >= len(self.q_items):
            self.qi = len(self.q_items) - 1
            self.go("handoff")

    def draw_parent(self, surf):
        ui = self.app.ui
        it = self.q_items[self.qi]
        n = len(self.q_items)
        # top bar: back + progress
        if self.qi > 0 and ui.button(surf, (18, 16, 130, 58), "Back", RED, icon="back", size=22, sound="back"):
            self.qi -= 1
            return
        pr = pygame.Rect(180, 36, W - 360, 20)
        gfx.progress_bar(surf, pr, self.qi / n, GOLD, (20, 26, 60), border=WHITE)
        gfx.text(surf, f"{self.qi + 1} / {n}", 22, WHITE, (pr.right + 20, pr.centery), "midleft", "title")
        sec = "About your child" if it["section"] == "info" else SECTION.get(it["section"], "")
        chip = pygame.Rect(0, 84, gfx.measure(sec, 22, "title") + 60, 44)
        chip.centerx = W // 2
        gfx.panel(surf, chip, (40, 50, 100), 22, TEAL, 2, drop=False)
        gfx.text(surf, sec, 22, WHITE, chip.center, "center", "title")
        card = pygame.Rect(W // 2 - 520, 146, 1040, 170)
        gfx.panel(surf, card, PAPER, 26, PANEL_EDGE, 3)
        text = it["text"]
        if it["kind"] == "rating":
            gfx.text(surf, "In the last month, how often does your child...", 20, INK_SOFT, (card.x + 34, card.y + 26),
                     "midleft", "bold")
        gfx.text_block(surf, text, gfx.fit_size(text, 34, 2 * (card.w - 80), "title"), INK,
                       (card.x + 40, card.y + 48, card.w - 80, 110), "title", valign="center")
        y = 350
        if it["kind"] == "age":
            a = self._age_grid(surf, y)
            if a is not None:
                self._answer(a)
        elif it["kind"] == "choice":
            opts = it["options"]
            bw = 760 if len(opts) <= 3 else 600
            cols = 1 if len(opts) <= 3 else 2
            for i, (val, label) in enumerate(opts):
                row, col = divmod(i, cols)
                x = W // 2 - (cols * bw + (cols - 1) * 24) // 2 + col * (bw + 24)
                r = pygame.Rect(x, y + row * 92, bw, 78)
                cur = self.parent_info.get(it["id"]) == val
                if ui.button(surf, r, label, GOLD if cur else BLUE, size=28, sound=None):
                    self._answer(val)
        else:
            cur = self.parent_ratings.get(it["id"])
            for i, label in enumerate(instruments.PARENT_SCALE):
                r = pygame.Rect(W // 2 - 520 + i * 265, y + 20, 245, 150)
                col = GOLD if cur == i else (90, 120, 210)
                if ui.button(surf, r, "", col, sound=None):
                    self._answer(i)
                    return
                for d in range(3):                 # frequency dots: 0..3 filled
                    filled = d < i
                    pygame.draw.circle(surf, WHITE if filled else gfx.darker(col, 0.75), (r.centerx - 36 + d * 36, r.y + 52), 13)
                gfx.text(surf, label, 30, WHITE, (r.centerx, r.y + 106), "center", "title", shadow=gfx.darker(col, 0.5))
                if not self.app.touch.enabled:
                    gfx.text(surf, str(i + 1), 16, (230, 236, 255), (r.x + 14, r.y + 12), "topleft", "bold")
            gfx.text(surf, "There are no right or wrong answers - go with your first feeling.", 20, (220, 228, 250),
                     (W // 2, H - 40), "center", "bold", shadow=(0, 0, 0))

    # ------------------------------------------------------------------ 3. hand over to the child
    def draw_handoff(self, surf):
        ui = self.app.ui
        gfx.title(surf, "Thank you!", 54, (W // 2, 80), GOLD)
        gfx.text(surf, f"Now it's {self.name}'s turn. Please hand the device to {self.name}.", 28, WHITE,
                 (W // 2, 140), "center", "title", shadow=(0, 0, 0))
        showcase(self.app, surf, (W // 2 - 220, 560), 2.4, t=self.t, emotion="happy")
        critters.draw_critter(surf, CAMP_GUIDE, (W // 2 + 220, 470), 200, "awake", self.t, wave=True)
        from ..exercises.base import speech_bubble
        speech_bubble(surf, f"Hi {self.name}! I'm Bao. Let's play 5 quick games at Explorer Camp!", (W // 2 + 220, 350), 24, 380)
        if ui.button(surf, (W // 2 - 200, H - 112, 400, 88), f"I'm {self.name}! Let's go!", GREEN, icon="play", size=30):
            self.go("camp")

    # ------------------------------------------------------------------ 4. Explorer Camp (baseline tasks)
    def start_task(self):
        tid, fam, badge = self.camp_tasks()[self.camp_i]
        ctx = ex.Ctx(guide=CAMP_GUIDE)
        self.exercise = ex.make(self.app, {"family": fam, "level": 4}, "assess", ctx, random.Random())
        self.app.audio.set_duck(0.35)

    def draw_camp(self, surf):
        ui = self.app.ui
        tasks = self.camp_tasks()
        gfx.title(surf, "Explorer Camp", 52, (W // 2, 70), GOLD)
        # badge trail
        n = len(tasks)
        x0 = W // 2 - (n - 1) * 110
        for i, (tid, fam, badge) in enumerate(tasks):
            cx = x0 + i * 220
            cy = 210
            done = i < self.camp_i
            cur = i == self.camp_i
            if i < n - 1:
                pygame.draw.line(surf, (230, 240, 255) if done else (120, 140, 170), (cx + 60, cy), (cx + 160, cy), 6)
            famd = catalog.FAMILIES[fam]
            r = 58 if cur else 50
            pygame.draw.circle(surf, gfx.darker(famd["color"], 0.6), (cx, cy + 5), r)
            pygame.draw.circle(surf, famd["color"] if (done or cur) else (110, 120, 150), (cx, cy), r)
            pygame.draw.circle(surf, GOLD if done else WHITE, (cx, cy), r, 5)
            gfx.icon(surf, "check" if done else famd["icon"], (cx, cy), int(r * 1.0), WHITE)
            gfx.text(surf, badge.replace(" Badge", ""), 18, WHITE, (cx, cy + r + 22), "center", "title", shadow=(0, 0, 0))
        if self.camp_i >= n:
            critters.draw_critter(surf, CAMP_GUIDE, (W // 2, 520), 200, "happy", self.t, wave=True)
            gfx.text(surf, "All badges collected! Amazing!", 36, WHITE, (W // 2, 330), "center", "title", shadow=(0, 0, 0), outline=2)
            if ui.button(surf, (W // 2 - 190, H - 110, 380, 86), "One last thing!", GREEN, icon="next", size=30):
                self.go("feelings")
                self._speak_child_item()
            return
        tid, fam, badge = tasks[self.camp_i]
        famd = catalog.FAMILIES[fam]
        critters.draw_critter(surf, CAMP_GUIDE, (250, 560), 190, "happy" if self.badge_t < 1.2 and self.camp_i else "awake",
                              self.t, wave=True)
        card = pygame.Rect(420, 330, 760, 230)
        gfx.panel(surf, card, PAPER, 28, famd["color"], 5)
        label = "First game" if self.camp_i == 0 else f"Game {self.camp_i + 1} of {n}"
        gfx.text(surf, label, 22, INK_SOFT, (card.x + 36, card.y + 34), "midleft", "bold")
        gfx.text(surf, famd["name"], 40, INK, (card.x + 36, card.y + 80), "midleft", "title")
        gfx.text_block(surf, famd["kid"], 26, INK_SOFT, (card.x + 36, card.y + 112, card.w - 72, 60), "title", align="left")
        if self.camp_i:
            gfx.text(surf, "Badge earned! Take a breath, then play the next one.", 22, (40, 150, 84),
                     (card.x + 36, card.bottom - 34), "midleft", "bold")
        if ui.button(surf, (W - 430, H - 120, 390, 92), "Play!", GREEN, icon="play", size=36):
            self.start_task()

    # ------------------------------------------------------------------ 5. child feelings check
    def _speak_child_item(self):
        it = instruments.CHILD_ITEMS[self.ci]
        host.speak(it["text"] + ". Is that like you?")

    def _child_answer(self, v):
        it = instruments.CHILD_ITEMS[self.ci]
        self.child_ratings[it["id"]] = int(v)
        self.app.audio.play("tick")
        self.ci += 1
        if self.ci >= len(instruments.CHILD_ITEMS):
            self.ci = len(instruments.CHILD_ITEMS) - 1
            self.finish_assessment()
        else:
            self._speak_child_item()

    def draw_feelings(self, surf):
        ui = self.app.ui
        it = instruments.CHILD_ITEMS[self.ci]
        n = len(instruments.CHILD_ITEMS)
        gfx.title(surf, "All about me", 48, (W // 2, 60), GOLD)
        pr = pygame.Rect(W // 2 - 300, 104, 600, 16)
        gfx.progress_bar(surf, pr, self.ci / n, GOLD, (30, 30, 70), border=WHITE)
        critters.draw_critter(surf, CAMP_GUIDE, (170, 420), 180, "awake", self.t)
        card = pygame.Rect(320, 150, 900, 170)
        gfx.panel(surf, card, PAPER, 28, PANEL_EDGE, 4)
        gfx.text_block(surf, f"“{it['text']}”", 38, INK, (card.x + 40, card.y + 20, card.w - 120, 130), "title",
                       valign="center")
        if ui.round_button(surf, (card.right - 50, card.y + 50), 30, "speaker", TEAL):
            host.set_tts(True)
            self._speak_child_item()
            host.set_tts(self.app.settings.get("voice", True))
        gfx.text(surf, "Is that like you?", 30, WHITE, (770, 360), "center", "title", shadow=(0, 0, 0))
        for i, label in enumerate(instruments.CHILD_SCALE):
            r = pygame.Rect(330 + i * 300, 400, 280, 230)
            cols = [(110, 140, 220), (130, 110, 220), (180, 100, 200)]
            if ui.button(surf, r, "", cols[i], sound=None):
                self._child_answer(i)
                return
            rad = (18, 34, 52)[i]
            pygame.draw.circle(surf, WHITE, (r.centerx, r.y + 90), rad)
            gfx.text(surf, label, 28, WHITE, (r.centerx, r.bottom - 46), "center", "title", shadow=gfx.darker(cols[i], 0.5))

    # ------------------------------------------------------------------ 6. analysis (architecture)
    def finish_assessment(self):
        app = self.app
        info = dict(self.parent_info)
        if "age" not in info:
            info["age"] = self.age
        self.report = app.cog.complete_assessment(info, self.parent_ratings, self.child_ratings, self.tasks)
        n_rules = len(app.cog.store.get("fired", []))
        layers = list(self.report["layers"])
        layers.insert(3, ("Choosing helpful games", (f"{n_rules} ideas picked to make the adventure just right for you"
                                                      if n_rules else "Picking games that are just right for you")))
        self.layers = layers
        app.save["checkin_done"] = True
        app.save.pop("checkin_skipped", None)
        app.save_now()
        self.go("analysis")
        self.app.audio.music("lobby")

    def draw_analysis(self, surf):
        ui = self.app.ui
        gfx.title(surf, "Building your adventure...", 44, (W // 2, 50), GOLD)
        k = self.page_t / 0.9
        n = len(self.layers)
        bx, bw, bh, gap = 150, 380, 62, 18
        for i, (name, desc) in enumerate(self.layers):
            r = pygame.Rect(bx, 100 + i * (bh + gap), bw, bh)
            on = k >= i
            c = (70, 150, 240) if on else (50, 56, 96)
            if i < n - 1:
                pygame.draw.line(surf, (200, 210, 255) if k >= i + 1 else (80, 90, 130), (r.centerx, r.bottom),
                                 (r.centerx, r.bottom + gap), 4)
            gfx.panel(surf, r, c, 18, WHITE if on else (90, 96, 140), 3)
            gfx.text(surf, name, gfx.fit_size(name, 26, bw - 30, "title"), WHITE, r.center, "center", "title")
            if on:
                pygame.draw.line(surf, (150, 170, 230), (r.right, r.centery), (r.right + 24, r.centery), 2)
                gfx.text_block(surf, desc, gfx.fit_size(desc, 25, 2 * (W - r.right - 90), "bold", 19), (225, 232, 255),
                               (r.right + 34, r.y, W - r.right - 90, bh), "bold", align="left", valign="center")
                if 0 <= self.page_t - i * 0.9 < 1 / 60 + 1e-6:
                    self.app.audio.play("tick")
        if k >= n + 0.5:
            if ui.button(surf, (W - 440, H - 100, 400, 80), "See my explorer card!", GREEN, icon="star", size=26):
                self.go("reveal")
                self.app.audio.play("levelup")
                self.app.overlay_fx.rain_confetti(80)

    # ------------------------------------------------------------------ 7. explorer card + parent summary
    def draw_reveal(self, surf):
        app, ui = self.app, self.app.ui
        prof = self.report["profile"]
        plan = app.cog.plan
        proto = decision.PROTOTYPES[prof["archetype"]]
        if not self.show_parent:
            gfx.title(surf, "Your Explorer Card", 52, (W // 2, 60), GOLD)
            card = pygame.Rect(W // 2 - 430, 110, 860, 470)
            gfx.panel(surf, card, PAPER, 34, GOLD, 6)
            showcase(app, surf, (card.x + 170, card.y + 400), 2.2, t=self.t, emotion="happy")
            gfx.text(surf, self.name, 44, INK, (card.x + 340, card.y + 60), "midleft", "title")
            gfx.text(surf, proto["kid"], gfx.fit_size(proto["kid"], 30, card.w - 380, "title"), (120, 80, 200),
                     (card.x + 340, card.y + 110), "midleft", "title")
            y = card.y + 170
            strengths = plan.get("strengths") or []
            gfx.text(surf, "Super-strengths", 24, INK_SOFT, (card.x + 340, y), "midleft", "title")
            y += 40
            for d in (strengths or ["curiosity"])[:3]:
                gfx.icon(surf, DOMAIN_ICON.get(d, "star"), (card.x + 360, y), 30, (230, 160, 30))
                gfx.text(surf, DOMAIN_LABELS.get(d, "Curiosity"), 26, INK, (card.x + 390, y), "midleft", "title")
                y += 40
            y += 10
            gfx.text(surf, "Your adventure will help you grow", 24, INK_SOFT, (card.x + 340, y), "midleft", "title")
            y += 40
            for d in (plan.get("focus") or ["attention", "memory"])[:3]:
                gfx.icon(surf, DOMAIN_ICON.get(d, "sparkle"), (card.x + 360, y), 30, (70, 150, 240))
                gfx.text(surf, DOMAIN_LABELS.get(d, d), 26, INK, (card.x + 390, y), "midleft", "title")
                y += 40
            if ui.button(surf, (W // 2 - 430, H - 112, 280, 80), "For grown-ups", PURPLE, icon="shield", size=24):
                self.show_parent = True
            if ui.button(surf, (W // 2 + 30, H - 112, 400, 80), "Start my adventure!", GREEN, icon="play", size=28):
                self.leave()
            return
        # ---- parent summary
        gfx.title(surf, "Summary for parents", 46, (W // 2, 54), WHITE)
        left = pygame.Rect(40, 100, 560, 520)
        gfx.panel(surf, left, PANEL, 24, PANEL_EDGE, 3)
        gfx.text(surf, proto["name"], gfx.fit_size(proto["name"], 30, left.w - 48, "title"), GOLD,
                 (left.x + 24, left.y + 32), "midleft", "title")
        gfx.text_block(surf, proto["about"], 22, (220, 226, 250), (left.x + 24, left.y + 56, left.w - 48, 60), "bold",
                       align="left")
        y = left.y + 122
        from ..cognitive.catalog import DOMAIN_PLAIN
        for d in decision.DOMAINS:
            idx = prof["index"].get(d)
            gfx.icon(surf, DOMAIN_ICON[d], (left.x + 40, y + 14), 28, WHITE)
            lab0 = DOMAIN_PLAIN.get(d, DOMAIN_LABELS[d])
            gfx.text(surf, lab0, gfx.fit_size(lab0, 24, 170, "title"), WHITE, (left.x + 64, y + 14), "midleft", "title")
            br = pygame.Rect(left.x + 238, y + 4, 180, 22)
            if idx is None:
                gfx.text(surf, "not measured", 22, (170, 176, 210), (br.x, br.centery), "midleft", "bold")
            else:
                col = (240, 150, 100) if idx < 38 else ((90, 200, 130) if idx > 62 else (120, 170, 240))
                gfx.progress_bar(surf, br, idx / 100, col, (30, 34, 70))
                lab = "to practise" if idx < 38 else ("strength" if idx > 62 else "typical")
                gfx.text(surf, lab, 22, (220, 226, 250), (br.right + 12, br.centery), "midleft", "bold")
            y += 54
        right = pygame.Rect(620, 100, 620, 520)
        gfx.panel(surf, right, PANEL, 24, PANEL_EDGE, 3)
        gfx.text(surf, "How the game will adapt", 26, GOLD, (right.x + 24, right.y + 32), "midleft", "title")
        y = right.y + 66
        for a in plan.get("advice", [])[:6]:
            if y > right.bottom - 96:
                break
            hgt = gfx.text_block(surf, "- " + a["text"], 22, WHITE, (right.x + 24, y, right.w - 48, right.bottom - 70 - y),
                                 "bold", align="left")
            y += hgt + 10
        note = "For personalising the game only - not a diagnosis. Talk to your child's doctor about any concerns."
        gfx.text(surf, note, gfx.fit_size(note, 22, right.w - 40, "bold"), (255, 220, 160), (right.centerx, right.bottom - 28),
                 "center", "bold")
        if ui.button(surf, (40, H - 92, 240, 72), "Back to card", BLUE, icon="back", size=22):
            self.show_parent = False
        if ui.button(surf, (W - 440, H - 92, 400, 72), "Start the adventure!", GREEN, icon="play", size=26):
            self.leave()
