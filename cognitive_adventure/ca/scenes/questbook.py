"""Quest Book: the child's album of every quest discovered on the journey.

Each card shows the quest, its rank (Bronze -> Silver -> Gold -> Diamond as the level grows) and
the next twist to look forward to. Quests not found yet are shown as mystery cards - something to
discover in the next cities.
"""
import contextlib

import pygame

from .. import gfx
from ..app import Scene
from ..cognitive import catalog
from ..config import W, H, WHITE, INK, INK_SOFT, GOLD, GREEN, PANEL, PANEL_EDGE, GRAY_DARK, PURPLE
from .. import exercises as ex
from ..ui import Scroll
from .common import menu_bg, header

BODY = pygame.Rect(40, 112, 1200, 596)
KID_TRAINS = {
    "lantern_watch": "Keeps your focus steady for longer",
    "fish_school": "Helps you ignore distractions",
    "shell_game": "Makes your eyes and mind follow moving things",
    "find_friend": "Makes you a super searcher",
    "fog_counter": "Helps you get back on track after a pause",
    "sun_moon": "Trains stop-and-think power",
    "signal_stop": "Helps you stop just in time",
    "guide_says": "Makes you a careful listener",
    "backpack": "Grows your memory for lists",
    "little_chef": "Helps you remember steps in order",
    "postcard": "Helps you remember things for longer",
    "star_trails": "Makes switching between rules easy",
    "rule_detective": "Helps you find secret rules",
    "tower_planner": "Helps you plan ahead",
    "pattern_path": "Makes you a pattern spotter",
    "sorting_station": "Speeds up quick thinking",
    "feelings": "Helps you understand feelings",
    "body_clues": "Helps you notice what your body is telling you",
    "thought_detective": "Helps you swap worries for brave thoughts",
    "brave_steps": "Helps you be brave, one step at a time",
    "friendship": "Helps you be a kind friend",
    "culture_quest": "Teaches you about the world",
    "math_trail": "Makes you a market maths whizz",
}
RANKS = [(1, "Bronze", (205, 127, 50)), (4, "Silver", (180, 190, 210)), (7, "Gold", (255, 200, 40)),
         (10, "Diamond", (120, 220, 255))]


def rank_of(level):
    name, col = RANKS[0][1], RANKS[0][2]
    for lv, n, c in RANKS:
        if level >= lv:
            name, col = n, c
    return name, col


class QuestBookScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app, back_to=None):
        super().__init__(app)
        self.back_to = back_to
        self.scroll = Scroll(BODY)
        self.open = None

    def back(self):
        if self.open:
            self.open = None
            return
        if self.back_to:
            self.app.switch(self.back_to())
            return
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    def _families(self):
        cog = self.app.cog
        allowed = set(catalog.families_for_age(cog.age, gates_only=True))
        return [f for f in catalog.quest_order() if f in allowed]

    def _level(self, fam):
        s = self.app.cog.elo.get(fam) or {}
        hist = s.get("hist") or []
        return int(hist[-1][1]) if hist else 0

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, (60, 50, 150), (110, 80, 180), app.settings.get("reduce_motion"))
        cog = app.cog
        met = set(cog.store.get("met", []))
        fams = self._families()
        modal = self.open is not None
        with (ui.frozen() if modal else contextlib.nullcontext()):
            cols, cw, ch, gap = 4, 286, 236, 18
            rows = (len(fams) + cols - 1) // cols
            self.scroll.content_h = rows * (ch + gap) + 70
            self.scroll.update(ui)
            self.scroll.begin(surf)
            y0 = BODY.y - self.scroll.y
            found = sum(1 for f in fams if f in met)
            gfx.text(surf, f"Quests discovered: {found} of {len(fams)}", 32, WHITE, (BODY.centerx, y0 + 28), "center",
                     "title", shadow=(0, 0, 0))
            for i, fam in enumerate(fams):
                r = pygame.Rect(BODY.x + (i % cols) * (cw + gap) + 4, y0 + 66 + (i // cols) * (ch + gap), cw, ch)
                if r.bottom < BODY.y - 10 or r.y > BODY.bottom + 10:
                    continue
                self._card(surf, r, fam, fam in met)
                if fam in met and ui.clicked(r, clip=BODY):
                    app.audio.play("click")
                    self.open = fam
            self.scroll.end(surf)
            if header(app, surf, "Quest Book", "scroll"):
                self.back()
        if self.open:
            self._detail(surf, self.open)

    def _card(self, surf, r, fam, found):
        d = catalog.FAMILIES[fam]
        if not found:
            gfx.panel(surf, r, (52, 48, 96), 26, (90, 86, 150), 3)
            gfx.text(surf, "?", 90, (120, 116, 180), (r.centerx, r.centery - 22), "center", "title")
            gfx.text(surf, "Not found yet", 26, (176, 172, 220), (r.centerx, r.bottom - 64), "center", "title")
            gfx.text(surf, "Keep travelling!", 22, (150, 146, 200), (r.centerx, r.bottom - 30), "center", "bold")
            return
        col = d["color"]
        lvl = max(1, self._level(fam))
        rank, rcol = rank_of(lvl)
        gfx.panel(surf, r, (255, 255, 255), 26, col, 5)
        pygame.draw.circle(surf, gfx.darker(col, 0.75), (r.x + 56, r.y + 58), 38)
        pygame.draw.circle(surf, col, (r.x + 56, r.y + 54), 38)
        gfx.icon(surf, d["icon"], (r.x + 56, r.y + 54), 44, WHITE)
        name = d["name"]
        gfx.text_block(surf, name, gfx.fit_size(name, 30, 2 * (r.w - 116), "title", 20), INK,
                       (r.x + 104, r.y + 18, r.w - 114, 80), "title", align="left", valign="center")
        badge = pygame.Rect(r.x + 16, r.y + 110, r.w - 32, 46)
        gfx.panel(surf, badge, gfx.lighter(rcol, 0.55), 23, rcol, 3, drop=False)
        gfx.icon(surf, "crown" if rank in ("Gold", "Diamond") else "star", (badge.x + 26, badge.centery), 28,
                 gfx.darker(rcol, 0.7))
        lab = f"{rank} - Level {lvl}"
        gfx.text(surf, lab, gfx.fit_size(lab, 26, badge.w - 64, "title"), INK, (badge.x + 50, badge.centery), "midleft",
                 "title")
        nxt = self._next_twist(fam, lvl)
        txt = f"Next twist at level {nxt}" if nxt else "All twists unlocked!"
        gfx.text(surf, txt, gfx.fit_size(txt, 22, r.w - 30, "bold"), INK_SOFT, (r.centerx, r.bottom - 50), "center", "bold")
        plays = len(self.app.cog.bandit.store.get(fam, []))
        gfx.text(surf, f"Played {plays} time{'s' if plays != 1 else ''}", 20, INK_SOFT, (r.centerx, r.bottom - 22),
                 "center", "bold")

    def _next_twist(self, fam, lvl):
        cls = ex.CLASSES.get(fam)
        tw = sorted(getattr(cls, "TWISTS", {}) or {})
        for t in tw:
            if t > lvl:
                return t
        return None

    def _detail(self, surf, fam):
        app, ui = self.app, self.app.ui
        d = catalog.FAMILIES[fam]
        gfx.dim(surf, 150)
        r = pygame.Rect(0, 0, 940, 560)
        r.center = (W // 2, H // 2 + 10)
        gfx.panel(surf, r, (250, 248, 255), 34, d["color"], 6)
        pygame.draw.circle(surf, d["color"], (r.x + 90, r.y + 90), 56)
        gfx.icon(surf, d["icon"], (r.x + 90, r.y + 90), 62, WHITE)
        gfx.text(surf, d["name"], 46, INK, (r.x + 170, r.y + 70), "midleft", "title")
        gfx.text(surf, KID_TRAINS.get(fam, d.get("kid", "")), 30, INK_SOFT, (r.x + 170, r.y + 118), "midleft", "title")
        lvl = max(1, self._level(fam))
        rank, rcol = rank_of(lvl)
        gfx.text(surf, f"Your rank: {rank} (level {lvl} of 10)", 32, INK, (r.x + 60, r.y + 190), "midleft", "title")
        gfx.progress_bar(surf, (r.x + 60, r.y + 222, r.w - 120, 26), lvl / 10, rcol, (220, 224, 240))
        cls = ex.CLASSES.get(fam)
        tw = getattr(cls, "TWISTS", {}) or {}
        gfx.text(surf, "Twists on this quest:", 30, INK, (r.x + 60, r.y + 290), "midleft", "title")
        y = r.y + 330
        if not tw:
            gfx.text(surf, "New questions every time you play!", 28, INK_SOFT, (r.x + 80, y), "midleft", "title")
        for lv_, txt in sorted(tw.items()):
            got = lvl >= lv_
            gfx.icon(surf, "sparkle" if got else "lock", (r.x + 84, y + 2), 30, GOLD if got else GRAY_DARK)
            show = txt if got else f"A surprise waits at level {lv_}!"
            gfx.text_block(surf, show, gfx.fit_size(show, 26, 2 * (r.w - 200), "bold", 18), INK if got else INK_SOFT,
                           (r.x + 110, y - 20, r.w - 170, 64), "bold", align="left", valign="center")
            y += 66
        if ui.button(surf, (r.centerx - 130, r.bottom - 96, 260, 76), "Close", PURPLE, icon="check", size=30):
            self.open = None
