"""Missions screen: Journey / Daily / Badges."""
import contextlib
import datetime
import math

import pygame

from .. import gfx, state
from ..app import Scene
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, ORANGE, PURPLE,
                      TEAL, PINK, GRAY_DARK, WORLDS_DATA, CONT_DATA, TIER_COLORS, RARITY)
from ..missions import ACHIEVEMENTS, DAILY_BY_KIND, DAILY_BONUS, TIER_REWARD, TIER_NAMES, item_rewards_for
from ..ui import Scroll
from .common import menu_bg, header

TABS = [("Journey", "map"), ("Daily", "scroll"), ("Badges", "trophy")]
BODY = pygame.Rect(40, 170, 1200, 530)


class MissionsScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app, tab=1):
        super().__init__(app)
        self.tab = tab
        self.scroll = Scroll(BODY)

    def back(self):
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, (60, 50, 150), (90, 140, 200), app.settings.get("reduce_motion"))
        if header(app, surf, "Missions", "scroll"):
            self.back()
        new = ui.tabs(surf, (300, 100, 680, 56), TABS, self.tab, PURPLE)
        if new != self.tab:
            self.tab = new
            self.scroll.offset = 0
        # claimable dots on tabs
        dcount = sum(1 for d in app.missions.daily() if d["progress"] >= d["target"] and not d["claimed"])
        bcount = sum(1 for a in ACHIEVEMENTS if app.missions.ach_status(a)[1] > app.missions.ach_status(a)[0])
        for i, n in ((1, dcount), (2, bcount)):
            if n:
                cx = 300 + int((i + 1) * 680 / 3) - 18
                pygame.draw.circle(surf, RED, (cx, 104), 13)
                gfx.text(surf, str(n), 16, WHITE, (cx, 104), "center", "title")
        if self.tab == 0:
            self._journey(surf)
        elif self.tab == 1:
            self._daily(surf)
        else:
            self._badges(surf)

    # ------------------------------------------------------------------ journey
    def _journey(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        story = app.missions.story()
        chap = app.missions.chapter()
        c, k, s = story["dest"]
        r = pygame.Rect(60, 180, 720, 220)
        gfx.panel(surf, r, PANEL, 24, GREEN, 4)
        gfx.icon(surf, "pin", (r.x + 56, r.y + 60), 56, GREEN)
        gfx.text(surf, "Current journey", 22, (190, 230, 200), (r.x + 100, r.y + 30), "topleft", "bold")
        gfx.text(surf, story["text"], gfx.fit_size(story["text"], 36, 560, "title"), WHITE, (r.x + 100, r.y + 58), "topleft", "title")
        tier = state_tier_name(s)
        gfx.text(surf, f"{tier} stage  -  {CONT_DATA[c]['name']}", 22, (210, 216, 245), (r.x + 100, r.y + 106), "topleft", "bold")
        gfx.text(surf, "Reward: coins, XP and a new destination!", 20, (255, 230, 150), (r.x + 30, r.bottom - 50), "topleft", "bold")
        if ui.button(surf, (r.right - 250, r.bottom - 84, 220, 66), "Go there!", ORANGE, icon="play", size=26):
            from .lobby import LobbyScene
            LobbyScene(app).play((c, k, s))
        # chapter
        r2 = pygame.Rect(60, 420, 720, 130)
        gfx.panel(surf, r2, PANEL, 24, BLUE, 3)
        gfx.icon(surf, "map", (r2.x + 50, r2.centery), 48, BLUE)
        gfx.text(surf, chap["text"], 28, WHITE, (r2.x + 96, r2.y + 24), "topleft", "title")
        for i in range(3):
            cr = pygame.Rect(r2.x + 96 + i * 200, r2.y + 70, 186, 40)
            done = state.stage_key(c, k, i) in sv["stage_stars"]
            pygame.draw.rect(surf, GREEN if done else (50, 56, 100), cr, border_radius=14)
            nm = WORLDS_DATA[c][k]["cities"][i]
            gfx.text(surf, nm, gfx.fit_size(nm, 20, 150, "title"), WHITE, (cr.x + 14, cr.centery), "midleft", "title")
            if done:
                gfx.icon(surf, "check", (cr.right - 20, cr.centery), 22, WHITE)
        # world tour
        r3 = pygame.Rect(800, 180, 420, 370)
        gfx.panel(surf, r3, PANEL, 24, GOLD, 3)
        done_all = len(sv["stage_stars"])
        tot = state.total_stages()
        gfx.icon(surf, "globe", (r3.x + 40, r3.y + 40), 40, GOLD)
        gfx.text(surf, "World Tour", 28, WHITE, (r3.x + 72, r3.y + 40), "midleft", "title")
        gfx.progress_bar(surf, (r3.x + 24, r3.y + 72, r3.w - 48, 18), done_all / tot, GOLD)
        gfx.text(surf, f"{done_all} / {tot} cities visited", 23, WHITE, (r3.x + 24, r3.y + 100), "topleft", "bold")
        for i, cid in enumerate(sorted(CONT_DATA)):
            y = r3.y + 154 + i * 30
            d, n, stars = state.continent_progress(sv, cid)
            unlocked = str(cid) in sv["unlocked"]
            gfx.text(surf, CONT_DATA[cid]["name"], 21, WHITE if unlocked else (150, 150, 180), (r3.x + 24, y), "midleft", "bold")
            gfx.progress_bar(surf, (r3.x + 196, y - 7, 140, 14), d / n, GREEN if unlocked else GRAY_DARK)
            if not unlocked:
                gfx.icon(surf, "lock", (r3.right - 46, y), 22, (170, 170, 200))
            else:
                gfx.text(surf, f"{d}/{n}", 20, WHITE, (r3.right - 24, y), "midright", "bold")

    # ------------------------------------------------------------------ daily
    def _daily(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        m = app.missions
        tracked = sv["missions"].get("tracked", "story")
        for i, d in enumerate(m.daily()):
            tpl = DAILY_BY_KIND[d["kind"]]
            r = pygame.Rect(60, 180 + i * 130, 820, 116)
            done = d["progress"] >= d["target"]
            gfx.panel(surf, r, PANEL, 22, tpl["col"] if not d["claimed"] else GRAY_DARK, 3)
            pygame.draw.circle(surf, gfx.darker(tpl["col"], 0.55), (r.x + 58, r.centery), 40)
            gfx.icon(surf, "check" if d["claimed"] else tpl["icon"], (r.x + 58, r.centery), 46, tpl["col"] if not d["claimed"] else GREEN)
            txt = m.daily_text(d)
            gfx.text(surf, txt, gfx.fit_size(txt, 28, 440, "title"), WHITE, (r.x + 116, r.y + 18), "topleft", "title")
            gfx.progress_bar(surf, (r.x + 116, r.y + 62, 360, 20), d["progress"] / d["target"], tpl["col"])
            gfx.text(surf, f"{d['progress']} / {d['target']}", 20, WHITE, (r.x + 490, r.y + 72), "midleft", "title")
            # reward
            gfx.icon(surf, "coin", (r.x + 590, r.y + 36), 26)
            gfx.text(surf, f"+{d['reward']['coins']}", 20, WHITE, (r.x + 608, r.y + 36), "midleft", "title")
            gfx.icon(surf, "star", (r.x + 590, r.y + 72), 26, STAR)
            gfx.text(surf, f"+{d['reward']['stars']}", 20, WHITE, (r.x + 608, r.y + 72), "midleft", "title")
            br = pygame.Rect(r.right - 150, r.y + 24, 134, 66)
            if d["claimed"]:
                gfx.text(surf, "Done!", 26, GREEN, br.center, "center", "title")
            elif done:
                if ui.button(surf, br, "Claim", GREEN, icon="gift", size=24):
                    if m.claim_daily(i):
                        app.audio.play("claim")
                        app.overlay_fx.confetti(br.centerx, br.centery, 40)
                        app.save_now()
            else:
                key = f"daily:{i}"
                is_t = tracked == key
                if ui.button(surf, br, "Tracking" if is_t else "Track", BLUE if is_t else PANEL_LIGHT, icon="pin", size=20):
                    sv["missions"]["tracked"] = "story" if is_t else key
                    app.mark_dirty()
        # bonus chest
        r = pygame.Rect(900, 180, 320, 376)
        gfx.panel(surf, r, PANEL, 24, GOLD, 4)
        gfx.text(surf, "Bonus Chest", 30, GOLD, (r.centerx, r.y + 34), "center", "title")
        n_claimed = sum(1 for d in m.daily() if d["claimed"])
        bob = math.sin(self.t * 2) * 4
        cx, cy = r.centerx, int(r.y + 150 + bob)
        gfx.glow(surf, (cx, cy), 90, (255, 210, 110), 0.4 if n_claimed == 3 else 0.12)
        pygame.draw.rect(surf, (120, 70, 30), (cx - 70, cy - 20, 140, 80), border_radius=14)
        pygame.draw.rect(surf, (180, 110, 50), (cx - 66, cy - 18, 132, 72), border_radius=12)
        pygame.draw.rect(surf, (150, 90, 40), (cx - 74, cy - 54, 148, 44), border_radius=18)
        pygame.draw.rect(surf, GOLD, (cx - 74, cy - 18, 148, 12))
        pygame.draw.rect(surf, (230, 230, 240), (cx - 12, cy - 24, 24, 26), border_radius=5)
        for i in range(3):
            pygame.draw.circle(surf, GREEN if i < n_claimed else (60, 66, 110), (cx - 50 + i * 50, r.y + 250), 16)
            if i < n_claimed:
                gfx.icon(surf, "check", (cx - 50 + i * 50, r.y + 250), 18, WHITE)
        gfx.text(surf, f"+{DAILY_BONUS['coins']}", 20, WHITE, (cx - 40, r.y + 290), "center", "title")
        gfx.icon(surf, "coin", (cx - 82, r.y + 290), 24)
        gfx.icon(surf, "star", (cx + 30, r.y + 290), 24, STAR)
        gfx.text(surf, f"+{DAILY_BONUS['stars']}", 20, WHITE, (cx + 62, r.y + 290), "center", "title")
        if sv["missions"].get("daily_bonus_claimed"):
            gfx.text(surf, "Opened today!", 24, GREEN, (cx, r.bottom - 44), "center", "title")
        elif n_claimed == 3:
            if ui.button(surf, (r.x + 40, r.bottom - 74, r.w - 80, 60), "Open!", GREEN, icon="gift", size=26):
                if m.claim_daily_bonus():
                    app.audio.play("claim")
                    app.overlay_fx.confetti(cx, cy, 60)
                    app.save_now()
        else:
            gfx.text(surf, "Claim all 3 missions", 20, (210, 216, 245), (cx, r.bottom - 44), "center", "bold")
        now = datetime.datetime.now()
        left = datetime.datetime.combine(now.date() + datetime.timedelta(days=1), datetime.time()) - now
        hh, mm = left.seconds // 3600, (left.seconds % 3600) // 60
        gfx.icon(surf, "clock", (78, 580), 26, WHITE)
        gfx.text(surf, f"New missions in {hh}h {mm}m", 22, WHITE, (100, 580), "midleft", "bold")

    # ------------------------------------------------------------------ badges
    def _badges(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        m = app.missions
        cols, cw, ch = 3, 388, 168
        rows = (len(ACHIEVEMENTS) + cols - 1) // cols
        self.scroll.content_h = rows * (ch + 14) + 10
        self.scroll.update(ui)
        self.scroll.begin(surf)
        tracked = sv["missions"].get("tracked", "story")
        for i, a in enumerate(ACHIEVEMENTS):
            r = pygame.Rect(BODY.x + (i % cols) * (cw + 18), BODY.y + 6 + (i // cols) * (ch + 14) - self.scroll.y, cw, ch)
            if r.bottom < BODY.y or r.y > BODY.bottom:
                continue
            claimed, reach, val, nxt = m.ach_status(a)
            medal = TIER_COLORS[claimed - 1] if claimed else (70, 76, 120)
            gfx.panel(surf, r, PANEL, 20, medal if claimed else PANEL_EDGE, 3)
            pygame.draw.circle(surf, gfx.darker(medal, 0.6), (r.x + 52, r.y + 60), 40)
            pygame.draw.circle(surf, medal, (r.x + 52, r.y + 56), 40)
            pygame.draw.circle(surf, gfx.lighter(medal, 0.3), (r.x + 52, r.y + 56), 32, 3)
            gfx.icon(surf, a["icon"], (r.x + 52, r.y + 56), 38, WHITE if claimed else (180, 186, 220))
            gfx.text(surf, a["name"], 24, WHITE, (r.x + 104, r.y + 16), "topleft", "title")
            gfx.text(surf, a["desc"], 18, (200, 206, 240), (r.x + 104, r.y + 46), "topleft", "bold")
            for t in range(3):
                pygame.draw.circle(surf, TIER_COLORS[t] if t < claimed else (60, 64, 100), (r.x + 30 + t * 22, r.y + 118), 8)
            if claimed < 3:
                gfx.progress_bar(surf, (r.x + 104, r.y + 76, 180, 14), min(1, val / nxt), GOLD)
                gfx.text(surf, f"{min(val, nxt)}/{nxt}", 16, WHITE, (r.x + 292, r.y + 83), "midleft", "bold")
                rewards = item_rewards_for(a["id"], claimed + 1)
                if rewards:
                    txt = f"Unlocks: {rewards[0]['name']}"
                    gfx.text(surf, txt, gfx.fit_size(txt, 16, 200, "bold"), RARITY["legendary"]["col"], (r.x + 104, r.y + 100), "topleft", "bold")
            else:
                gfx.text(surf, "All tiers complete!", 18, GOLD, (r.x + 104, r.y + 84), "topleft", "title")
            br = pygame.Rect(r.right - 132, r.bottom - 52, 118, 42)
            if reach > claimed:
                if ui.button(surf, br, "Claim", GREEN, icon="gift", size=20, clip=BODY):
                    got = m.claim_ach(a["id"])
                    app.audio.play("claim")
                    app.overlay_fx.confetti(r.centerx, r.centery, 40)
                    for it in got:
                        app.toasts.push(f"New item: {it['name']}!", "Find it in your Wardrobe", "shirt", GOLD, "star")
                    app.save_now()
            elif claimed < 3:
                key = f"ach:{a['id']}"
                is_t = tracked == key
                if ui.button(surf, br, "Tracking" if is_t else "Track", BLUE if is_t else PANEL_LIGHT, icon="pin", size=18, clip=BODY):
                    sv["missions"]["tracked"] = "story" if is_t else key
                    app.mark_dirty()
        self.scroll.end(surf)


def state_tier_name(s):
    from ..config import STAGE_TIERS
    return STAGE_TIERS[s]
