"""Parents & therapists area: PIN lock and the family dashboard.

Everything here is written for parents first: plain words, large text, stars instead of model
numbers. Detailed results for therapists are in the PDF reports (Reports tab).
"""
import contextlib
import datetime
import math

import pygame

from .. import gfx, host, analytics, insights
from ..cognitive import catalog, decision
from ..app import Scene
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, ORANGE, PURPLE,
                      TEAL, PINK, SKY, GRAY, GRAY_DARK)
from ..ui import Scroll

DASH_BG = ((24, 30, 52), (34, 44, 74))
CARD = (40, 50, 84)
CARD_EDGE = (74, 88, 136)
SOFT = (200, 208, 236)
MUTED = (168, 178, 214)


class PinScene(Scene):
    music = None

    def __init__(self, app, back_to=None, mode="enter", then=None):
        super().__init__(app)
        self.back_to = back_to
        self.then = then          # scene factory to open after a correct PIN (default: the dashboard)
        self.mode = mode          # enter / new / confirm
        self.pin = ""
        self.first = ""
        self.shake = 0
        self.msg = "Enter the 4-digit PIN" if mode == "enter" else "Choose 4 digits you will remember"

    def back(self):
        if self.mode != "enter":
            self.app.switch(TherapistScene(self.app, self.back_to, tab=TAB["Reports"]))
        elif self.back_to:
            self.app.switch(self.back_to())
        else:
            from .lobby import LobbyScene
            self.app.switch(LobbyScene(self.app))

    def press(self, d):
        if len(self.pin) < 4:
            self.pin += d
            self.app.audio.play("tick")
        if len(self.pin) == 4:
            self.submit()

    def submit(self):
        app = self.app
        if self.mode == "enter":
            if self.pin == app.profiles.pin:
                app.audio.play("correct")
                app.switch(self.then() if self.then else TherapistScene(app, self.back_to))
            else:
                app.audio.play("wrong")
                self.shake = 20
                self.pin = ""
                self.msg = "That PIN is not right - try again"
        elif self.mode == "new":
            self.first = self.pin
            self.pin = ""
            self.mode = "confirm"
            self.msg = "Type the new PIN again"
        else:
            if self.pin == self.first:
                app.profiles.set_pin(self.pin)
                app.toasts.push("PIN changed", "Keep it somewhere safe", "shield", GREEN)
                app.switch(TherapistScene(app, self.back_to, tab=TAB["Reports"]))
            else:
                app.audio.play("wrong")
                self.mode, self.pin, self.first, self.shake = "new", "", "", 20
                self.msg = "PINs did not match - choose a new PIN"

    def on_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.unicode and e.unicode.isdigit():
                self.press(e.unicode)
            elif e.key == pygame.K_BACKSPACE:
                self.pin = self.pin[:-1]

    def update(self):
        super().update()
        if self.shake > 0:
            self.shake -= 1

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        gfx.paint_full(surf, gfx.vgrad(gfx.root(surf).get_width(), H, *DASH_BG))
        if ui.button(surf, (14, 12, 156, 72), "Back", RED, icon="back", size=30, sound="back"):
            self.back()
        title = {"enter": "Parents & Therapists", "new": "Choose a new PIN", "confirm": "Confirm new PIN"}[self.mode]
        gfx.icon(surf, "shield", (W // 2, 56), 56, SKY)
        gfx.title(surf, title, 44, (W // 2, 116))
        sx = int(gfx.clamp(self.shake, 0, 20) % 6 - 3) * 3 if self.shake else 0
        gfx.text(surf, self.msg, 28, (210, 216, 245), (W // 2 + sx, 164), "center", "bold")
        for i in range(4):
            cx = W // 2 - 105 + i * 70 + sx
            pygame.draw.circle(surf, (60, 70, 110), (cx, 212), 22)
            if i < len(self.pin):
                pygame.draw.circle(surf, SKY, (cx, 212), 17)
        keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "del", "0", "ok"]
        for i, k in enumerate(keys):
            r = pygame.Rect(W // 2 - 195 + (i % 3) * 135, 252 + (i // 3) * 104, 120, 92)
            if k == "del":
                if ui.button(surf, r, "", (110, 90, 120), icon="backspace", icon_size=42, sound="tick"):
                    self.pin = self.pin[:-1]
            elif k == "ok":
                if ui.button(surf, r, "", GREEN, icon="check", icon_size=42, enabled=len(self.pin) == 4):
                    self.submit()
            elif ui.button(surf, r, k, (70, 86, 140), size=42, sound=None):
                self.press(k)
        if self.mode == "enter":
            gfx.text(surf, "The PIN keeps your child's information private. The parent guide has the first PIN.",
                     22, (170, 180, 210), (W // 2, H - 20), "center", "bold")


TABS = [("Summary", "star"), ("Progress", "chart"), ("Skills", "brain"), ("Plan", "target"), ("Patterns", "bulb"),
        ("Check-in", "scroll"), ("Reports", "download"), ("Account", "cloud")]
TAB = {name: i for i, (name, _) in enumerate(TABS)}
SURVEY_Q = [
    ("attention", "Attention", "How long can your child stay focused on a task?", ("Very short", "Very long")),
    ("anxiety", "Worries", "How worried or anxious has your child seemed?", ("Very calm", "Very worried")),
    ("emotional", "Mood", "How steady has your child's mood been?", ("Very changeable", "Very steady")),
    ("memory", "Memory", "How well does your child remember instructions?", ("Forgets easily", "Remembers well")),
]
BODY = pygame.Rect(24, 180, 1232, 528)


def draw_stars(surf, x, y, n, size=26, col=STAR):
    for i in range(5):
        cx = x + i * (size + 6) + size // 2
        pts = gfx.star_points(cx, y, size // 2, size // 4.6)
        gfx.aapoly(surf, col if i < n else (70, 80, 120), pts)


class TherapistScene(Scene):
    music = None
    cloud_ok = True

    def __init__(self, app, back_to=None, tab=0):
        super().__init__(app)
        self.back_to = back_to
        self.tab = tab
        self.an = app.analytics(refresh=True)
        last = app.save["surveys"][-1] if app.save.get("surveys") else None
        self.survey = {k: (last[k] if last else 3) for k, *_ in SURVEY_Q}
        self.scroll = Scroll(BODY)
        self.export_msg = ""
        cog = app.cog
        cog.refresh()                              # newest play -> patterns -> plan
        self.profile = cog.current_profile()
        self.plan = cog.plan
        self.areas = insights.area_summary(app)
        self.kp = insights.kpis(app)

    def back(self):
        if self.back_to:
            self.app.switch(self.back_to())
        else:
            from .lobby import LobbyScene
            self.app.switch(LobbyScene(self.app))

    @property
    def name(self):
        return self.app.save.get("player_name", "Your child")

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        gfx.paint_full(surf, gfx.vgrad(gfx.root(surf).get_width(), H, *DASH_BG))
        if ui.button(surf, (14, 12, 156, 72), "Exit", RED, icon="back", size=30, sound="back"):
            self.back()
            return
        gfx.title(surf, "Parents & Therapists", 42, (W // 2 + 30, 46))
        nm = self.name
        gfx.text(surf, nm, gfx.fit_size(nm, 30, 220, "title"), (210, 220, 250), (W - 24, 46), "midright", "title")
        new = ui.tabs(surf, (14, 100, W - 28, 68), TABS, self.tab, (60, 110, 200))
        if new != self.tab:
            self.tab = new
            self.scroll.offset = 0
        [self._summary, self._progress, self._skills, self._plan, self._patterns, self._survey, self._reports,
         self._account][self.tab](surf)

    # ------------------------------------------------------------------ helpers
    def _card(self, surf, r, title=None, col=CARD_EDGE, icon=None):
        gfx.panel(surf, r, CARD, 22, col, 3)
        if title:
            x = r.x + 22
            if icon:
                gfx.icon(surf, icon, (r.x + 38, r.y + 34), 34, col)
                x = r.x + 66
            gfx.text(surf, title, 30, WHITE, (x, r.y + 34), "midleft", "title")

    def _bullets(self, surf, items, rect, size=25, col=SOFT, gap=12):
        y = rect.y
        for it in items:
            if y > rect.bottom - size:
                break
            gfx.aacircle(surf, GOLD, (rect.x + 9, y + size * 0.62), 6)
            h = gfx.text_block(surf, it, size, col, (rect.x + 28, y, rect.w - 28, rect.bottom - y), "bold", align="left")
            y += h + gap
        return y

    def _bars(self, surf, r, values, col, labels=None, fmt="{:.0f}", vmax=None):
        vals = [v or 0 for v in values]
        if not vals or max(vals) <= 0:
            gfx.text(surf, "Nothing to show yet", 26, MUTED, r.center, "center", "bold")
            return
        vmax = vmax or max(vals)
        n = len(vals)
        bw = max(8, min(56, int(r.w / n) - 8))
        for i, v in enumerate(vals):
            h = int((r.h - 40) * v / vmax) if vmax else 0
            x = r.x + i * (r.w / n) + (r.w / n - bw) / 2
            pygame.draw.rect(surf, col if v else (64, 76, 116), (x, r.bottom - 26 - max(4, h), bw, max(4, h)),
                             border_radius=6)
            if v:
                gfx.text(surf, fmt.format(v), 20, WHITE, (x + bw / 2, r.bottom - 32 - h), "midbottom", "title")
            if labels and i % max(1, (n + 6) // 7) == 0:
                gfx.text(surf, labels[i], 18, MUTED, (x + bw / 2, r.bottom - 4), "midbottom", "bold")

    def _line(self, surf, r, values, col, ymax=100):
        vals = [v for v in values if v is not None]
        if len(vals) < 2:
            gfx.text(surf, "The chart appears after a few stages", 26, MUTED, r.center, "center", "bold")
            return
        for i in range(5):
            y = r.bottom - r.h * i / 4
            pygame.draw.line(surf, (56, 68, 106), (r.x, y), (r.right, y), 1)
            gfx.text(surf, f"{int(ymax * i / 4)}", 20, MUTED, (r.x - 10, y), "midright", "bold")
        pts = []
        for i, v in enumerate(values):
            if v is None:
                continue
            pts.append((r.x + r.w * i / max(1, len(values) - 1), r.bottom - r.h * min(1, v / ymax)))
        poly = pts + [(pts[-1][0], r.bottom), (pts[0][0], r.bottom)]
        layer = pygame.Surface((r.w + 2, r.h + 2), pygame.SRCALPHA)
        pygame.draw.polygon(layer, (*col, 46), [(x - r.x, y - r.y) for x, y in poly])
        surf.blit(layer, r.topleft)
        pygame.draw.lines(surf, col, False, pts, 4)
        for p in pts:
            gfx.aacircle(surf, WHITE, p, 6)
            gfx.aacircle(surf, col, p, 4)

    # ------------------------------------------------------------------ tabs
    def _summary(self, surf):
        k = self.kp
        left = pygame.Rect(24, 184, 600, 304)
        self._card(surf, left, "In plain words", GOLD, "star")
        self._bullets(surf, insights.headline(self.app), pygame.Rect(left.x + 24, left.y + 66, left.w - 44, left.h - 72), 24,
                      gap=8)
        tiles = [("flag", "Days played", k["days_played"], GREEN), ("clock", "Minutes this week", k["minutes_week"], SKY),
                 ("crown", "Quests found", f"{k['found']}/{k['total_quests']}", ORANGE),
                 ("wind", "Calm breaks", k["calm_breaks"], TEAL)]
        for i, (ic, lab, val, col) in enumerate(tiles):
            r = pygame.Rect(24 + (i % 2) * 308, 500 + (i // 2) * 106, 292, 98)
            gfx.panel(surf, r, CARD, 20, gfx.darker(col, 0.85), 3)
            gfx.icon(surf, ic, (r.x + 40, r.y + 34), 34, col)
            gfx.text(surf, str(val), 38, WHITE, (r.x + 74, r.y + 34), "midleft", "title")
            gfx.text(surf, lab, 23, SOFT, (r.x + 22, r.bottom - 22), "midleft", "bold")
        right = pygame.Rect(640, 184, 616, 532)
        self._card(surf, right, "Skill areas", SKY, "brain")
        gfx.text(surf, "3 stars = on track for age", 20, MUTED, (right.right - 20, right.y + 34), "midright", "bold")
        y = right.y + 70
        for a in self.areas:
            row = pygame.Rect(right.x + 16, y, right.w - 32, 60)
            gfx.panel(surf, row, (34, 42, 72), 16, (60, 72, 112), 2, drop=False)
            gfx.icon(surf, a["icon"], (row.x + 30, row.centery), 30, a["color"])
            gfx.text(surf, a["name"], gfx.fit_size(a["name"], 27, 200, "title"), WHITE, (row.x + 58, row.centery), "midleft",
                     "title")
            if a["stars"]:
                draw_stars(surf, row.x + 268, row.centery, a["stars"], 26)
                tr = {"up": ("next", GREEN, "improving"), "down": ("back", ORANGE, "dipping"),
                      "steady": ("minus", SKY, "steady")}.get(a["trend"])
                if tr:
                    gfx.text(surf, tr[2], 22, tr[1], (row.right - 16, row.centery), "midright", "bold")
            else:
                gfx.text(surf, "not played yet", 22, MUTED, (row.x + 250, row.centery), "midleft", "bold")
            y += 66

    def _progress(self, surf):
        ser = insights.progress_series(self.app)
        r = pygame.Rect(24, 184, 1232, 260)
        self._card(surf, r, "Scores per stage (out of 100)", SKY, "chart")
        self._line(surf, pygame.Rect(r.x + 70, r.y + 70, r.w - 100, r.h - 96), ser["score"], SKY)
        r2 = pygame.Rect(24, 456, 608, 252)
        self._card(surf, r2, "Minutes played per day", GREEN, "clock")
        days = insights.minutes_by_day(self.app, 14)
        self._bars(surf, pygame.Rect(r2.x + 24, r2.y + 66, r2.w - 48, r2.h - 80), [m for _, m in days], GREEN,
                   [d for d, _ in days])
        r3 = pygame.Rect(648, 456, 608, 252)
        self._card(surf, r3, "Pauses per stage", PINK, "eye")
        gfx.text(surf, "(long gaps with no answer)", 20, MUTED, (r3.right - 20, r3.y + 34), "midright", "bold")
        self._bars(surf, pygame.Rect(r3.x + 24, r3.y + 66, r3.w - 48, r3.h - 80), ser["pauses"], PINK)

    def _skills(self, surf):
        ui = self.ui = self.app.ui
        self.scroll.rect = BODY
        self.scroll.content_h = len(self.areas) * 176 + 20
        self.scroll.update(ui)
        self.scroll.begin(surf)
        y = BODY.y + 4 - self.scroll.y
        for a in self.areas:
            r = pygame.Rect(BODY.x, y, BODY.w - 16, 164)
            if r.bottom > BODY.y - 10 and r.y < BODY.bottom + 10:
                gfx.panel(surf, r, CARD, 22, a["color"], 3)
                gfx.icon(surf, a["icon"], (r.x + 42, r.y + 40), 40, a["color"])
                gfx.text(surf, a["name"], 34, WHITE, (r.x + 80, r.y + 40), "midleft", "title")
                if a["stars"]:
                    draw_stars(surf, r.x + 330, r.y + 40, a["stars"], 30)
                    gfx.text(surf, insights.STAR_WORDS[a["stars"]], 24, GOLD, (r.x + 520, r.y + 40), "midleft", "bold")
                    tr = {"up": "Improving lately", "down": "A little lower lately", "steady": "Steady"}.get(a["trend"])
                    if tr:
                        gfx.text(surf, tr, 24, SOFT, (r.right - 24, r.y + 40), "midright", "bold")
                else:
                    gfx.text(surf, "Not played yet", 24, MUTED, (r.x + 330, r.y + 40), "midleft", "bold")
                gfx.text_block(surf, a["meaning"], 23, SOFT, (r.x + 30, r.y + 72, r.w - 60, 40), "bold", align="left")
                acts = ", ".join(a["activities"]) if a["activities"] else "Coming up on the journey"
                txt = f"Activities: {acts}"
                gfx.text_block(surf, txt, gfx.fit_size(txt, 22, 2 * (r.w - 60), "bold", 17), MUTED,
                               (r.x + 30, r.y + 106, r.w - 60, 54), "bold", align="left")
            y += 176
        self.scroll.end(surf)

    def _plan(self, surf):
        app, ui = self.app, self.app.ui
        prof = self.profile
        r = pygame.Rect(24, 184, 520, 524)
        self._card(surf, r, "Profile", SKY, "target")
        gfx.text(surf, "middle ring = typical for age", 20, MUTED, (r.right - 18, r.y + 34), "midright", "bold")
        idx = prof.get("index") or {}
        doms = decision.DOMAINS
        cx, cy, R = r.centerx, r.y + 222, 116
        ang = [-math.pi / 2 + i * 2 * math.pi / len(doms) for i in range(len(doms))]
        for ring in (25, 50, 75, 100):
            pts = [(cx + math.cos(a) * R * ring / 100, cy + math.sin(a) * R * ring / 100) for a in ang]
            pygame.draw.polygon(surf, (110, 130, 190) if ring == 50 else (58, 70, 110), pts, 3 if ring == 50 else 1)
        vals = [idx.get(d) for d in doms]
        pts = [(cx + math.cos(a) * R * (v if v is not None else 50) / 100, cy + math.sin(a) * R * (v if v is not None else 50) / 100)
               for a, v in zip(ang, vals)]
        layer = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        pygame.draw.polygon(layer, (90, 200, 255, 80), [(x - r.x, y - r.y) for x, y in pts])
        surf.blit(layer, r.topleft)
        pygame.draw.polygon(surf, SKY, pts, 3)
        for (px, py), v, a, d in zip(pts, vals, ang, doms):
            gfx.aacircle(surf, WHITE if v is not None else (120, 130, 170), (px, py), 6)
            lx, ly = cx + math.cos(a) * (R + 50), cy + math.sin(a) * (R + 30)
            lab = catalog.DOMAIN_PLAIN.get(d, d)
            gfx.text(surf, lab, gfx.fit_size(lab, 23, 150, "bold"), WHITE, (lx, ly), "center", "bold")
        growth, strong = insights.growth_and_strengths(app)
        y = r.y + 392
        gt = "Growing: " + (", ".join(growth) if growth else "a balanced mix")
        st = "Strengths: " + (", ".join(strong) if strong else "more play needed")
        gfx.text(surf, gt, gfx.fit_size(gt, 24, r.w - 44, "bold"), ORANGE, (r.x + 22, y), "midleft", "bold")
        gfx.text(surf, st, gfx.fit_size(st, 24, r.w - 44, "bold"), GREEN, (r.x + 22, y + 34), "midleft", "bold")
        a = app.cog.latest_assessment()
        when = (a or {}).get("date", "")[:10]
        gfx.text(surf, f"Check-in: {when}" if when else "No check-in yet", 21, MUTED, (r.x + 22, r.bottom - 34),
                 "midleft", "bold")
        if ui.button(surf, (r.right - 236, r.bottom - 74, 214, 60), "Redo check-in" if a else "Start check-in", PURPLE,
                     icon="refresh", size=24):
            from .checkin import CheckinScene
            back = self.back_to
            app.switch(CheckinScene(app, retake=bool(a), back_to=lambda: TherapistScene(app, back, tab=TAB["Plan"])))
        r2 = pygame.Rect(560, 184, 696, 524)
        self._card(surf, r2, f"What the game is doing for {self.name}", GOLD, "target")
        self._bullets(surf, insights.plan_points(app), pygame.Rect(r2.x + 26, r2.y + 74, r2.w - 50, r2.h - 90), 24)

    def _patterns(self, surf):
        app = self.app
        pats = insights.patterns(app)
        r = pygame.Rect(24, 184, 1232, 270)
        self._card(surf, r, f"Patterns noticed in {self.name}'s play", PURPLE, "bulb")
        inner = pygame.Rect(r.x + 26, r.y + 74, r.w - 52, r.h - 84)
        if pats:
            self._bullets(surf, pats, inner, 25)
        else:
            gfx.text_block(surf, "Patterns appear after about 5 stages of play. The game looks for things like the best "
                                 "time of day to play, or whether tired days make some games harder.", 26, SOFT, inner,
                           "bold", align="left")
        r2 = pygame.Rect(24, 468, 1232, 240)
        self._card(surf, r2, "Ideas for home", GREEN, "heart")
        self._bullets(surf, insights.home_tips(app), pygame.Rect(r2.x + 26, r2.y + 70, r2.w - 52, r2.h - 80), 24)

    def _survey(self, surf):
        app, ui = self.app, self.app.ui
        gfx.text(surf, "A quick weekly check-in from a parent or therapist (1 = low, 5 = high).", 25, SOFT,
                 (W // 2, 198), "center", "bold")
        for i, (key, label, q, (lo, hi)) in enumerate(SURVEY_Q):
            r = pygame.Rect(24, 222 + i * 108, 1232, 98)
            gfx.panel(surf, r, CARD, 20, CARD_EDGE, 3)
            gfx.text(surf, label, 30, WHITE, (r.x + 24, r.y + 28), "midleft", "title")
            gfx.text(surf, q, gfx.fit_size(q, 23, 520, "bold"), SOFT, (r.x + 24, r.y + 68), "midleft", "bold")
            opts = [(v, str(v)) for v in range(1, 6)]
            self.survey[key] = ui.segmented(surf, pygame.Rect(r.x + 640, r.y + 12, 420, 58), opts, self.survey[key],
                                            (60, 110, 200))
            gfx.text(surf, lo, 20, MUTED, (r.x + 640, r.y + 86), "midleft", "bold")
            gfx.text(surf, hi, 20, MUTED, (r.x + 1060, r.y + 86), "midright", "bold")
        last = app.save["surveys"][-1] if app.save.get("surveys") else None
        gfx.text(surf, f"Last saved: {last['date']}" if last else "Not saved yet", 24, SOFT, (40, 676), "midleft", "bold")
        if ui.button(surf, (W - 330, 650, 300, 62), "Save", GREEN, icon="check", size=28):
            entry = dict(self.survey)
            entry["date"] = datetime.date.today().isoformat()
            surveys = app.save.setdefault("surveys", [])
            if surveys and surveys[-1]["date"] == entry["date"]:
                surveys[-1] = entry
            else:
                surveys.append(entry)
            app.save_now()
            self.an = app.analytics(refresh=True)
            app.toasts.push("Check-in saved", "It will shape the next plan", "check", GREEN)

    def _reports(self, surf):
        app, ui = self.app, self.app.ui
        from .. import reports
        items = [
            ("Parent report", "A friendly summary: progress, skill stars and ideas for home.", "heart", PINK,
             lambda: reports.export_parent(app)),
            ("Therapist report", "Detailed results, trends, the activity log and how the game adapts.", "scroll", SKY,
             lambda: reports.export_therapist(app)),
        ]
        for i, (label, desc, icon, col, fn) in enumerate(items):
            r = pygame.Rect(24, 186 + i * 132, 1232, 118)
            gfx.panel(surf, r, CARD, 22, col, 3)
            gfx.icon(surf, icon, (r.x + 52, r.centery), 46, col)
            gfx.text(surf, label + " (PDF)", 32, WHITE, (r.x + 100, r.y + 38), "midleft", "title")
            gfx.text(surf, desc, 23, SOFT, (r.x + 100, r.y + 82), "midleft", "bold")
            if ui.button(surf, (r.right - 300, r.y + 22, 276, 74), "Download", BLUE, icon="download", size=30):
                try:
                    path = fn()
                    self.export_msg = f"Saved: {path}"
                    app.audio.play("claim")
                except Exception as e:                       # never crash the dashboard on a save problem
                    self.export_msg = f"Could not save the report: {e}"
        r = pygame.Rect(24, 452, 1232, 80)
        gfx.panel(surf, r, CARD, 18, CARD_EDGE, 2)
        gfx.text(surf, "For researchers: every play session as a spreadsheet (CSV)", 23, SOFT, (r.x + 24, r.centery),
                 "midleft", "bold")
        if ui.button(surf, (r.right - 240, r.y + 12, 216, 56), "Spreadsheet", (90, 100, 150), icon="chart", size=24):
            try:
                path = host.export_file(f"cognitive_adventure_{_stamp()}.csv", analytics.full_csv(app.save), "text/csv")
                self.export_msg = f"Saved: {path}"
            except Exception as e:
                self.export_msg = f"Could not save: {e}"
        if self.export_msg:
            col = GREEN if self.export_msg.startswith("Saved") else ORANGE
            gfx.text(surf, self.export_msg, gfx.fit_size(self.export_msg, 24, 1200, "bold"), col, (W // 2, 552), "center",
                     "bold")
        r = pygame.Rect(24, 580, 1232, 128)
        gfx.panel(surf, r, CARD, 20, CARD_EDGE, 2)
        gfx.icon(surf, "shield", (r.x + 50, r.centery), 44, GOLD)
        cl = app.cloud
        where = ("Progress is also backed up in your family's private Google Drive space."
                 if cl.signed_in and cl.consent else "All information stays on this device unless you turn on backup.")
        dest = "Reports are saved in Downloads/CognitiveAdventure." if host.IS_APP else \
            "Reports are saved to Downloads (browser) or userdata/exports (computer)."
        gfx.text_block(surf, where + " " + dest, 23, SOFT, (r.x + 94, r.y + 18, r.w - 94 - 290, r.h - 30), "bold",
                       align="left", valign="center")
        if ui.button(surf, (r.right - 270, r.y + 30, 246, 68), "Change PIN", PURPLE, icon="lock", size=26):
            app.switch(PinScene(app, self.back_to, mode="new"))

    def _account(self, surf):
        app, ui, cl = self.app, self.app.ui, self.app.cloud
        from .account import AccountScene, chip
        r = pygame.Rect(24, 186, 1232, 270)
        gfx.panel(surf, r, CARD, 22, SKY, 3)
        gfx.icon(surf, "cloud_up", (r.x + 64, r.y + 66), 64, SKY, (40, 70, 140))
        gfx.text(surf, "Family account & backup", 32, WHITE, (r.x + 120, r.y + 42), "midleft", "title")
        kind, text = cl.status()
        who = f"Signed in as {cl.user.get('email')}" if cl.signed_in else "Not signed in"
        gfx.text(surf, who, 25, SOFT, (r.x + 120, r.y + 86), "midleft", "bold")
        col = {"ok": GREEN, "work": SKY, "error": RED, "consent": GOLD}.get(kind, MUTED)
        gfx.text(surf, text, gfx.fit_size(text, 25, 760, "bold"), col, (r.x + 120, r.y + 122), "midleft", "bold")
        gfx.text_block(surf, "Back up each child's journey with a parent's Google account and continue on any phone, "
                             "tablet or computer - even after the game is deleted.", 23, SOFT,
                       (r.x + 120, r.y + 150, 740, 100), "bold", align="left")
        if cl.test_mode:
            chip(surf, r.right - 20, r.y + 18, "TEST CLOUD", ORANGE)
        if ui.button(surf, (r.right - 330, r.bottom - 100, 300, 78), "Open account", BLUE, icon="user", size=28):
            back = self.back_to
            app.switch(AccountScene(app, back_to=lambda: TherapistScene(app, back, tab=TAB["Account"])))
        r2 = pygame.Rect(24, 470, 1232, 238)
        gfx.panel(surf, r2, CARD, 22, GOLD, 3)
        gfx.icon(surf, "lock", (r2.x + 60, r2.y + 56), 52, GOLD)
        gfx.text(surf, "Who can open what", 32, WHITE, (r2.x + 110, r2.y + 42), "midleft", "title")
        lines = ["Children: play, wardrobe, missions, Quest Book and their profile - no PIN needed.",
                 "Grown-ups (PIN): this dashboard, reports, adding or removing explorers, backup.",
                 "Backup: only someone signed in with the family's Google account can read it."]
        y = r2.y + 82
        for ln in lines:
            gfx.text(surf, "- " + ln, gfx.fit_size("- " + ln, 23, r2.w - 150, "bold"), SOFT, (r2.x + 110, y), "topleft",
                     "bold")
            y += 40
        if app.profiles.pin_is_default:
            gfx.text(surf, "The PIN is still the one from the parent guide - please choose your own (Reports tab).", 22,
                     ORANGE, (r2.x + 110, r2.bottom - 30), "midleft", "bold")


def _stamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M")
