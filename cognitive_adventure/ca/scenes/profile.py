"""Player profile dashboard: Overview / Skills / Journey."""
import math

import pygame

from .. import gfx, state
from ..app import Scene
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, ORANGE, PURPLE,
                      TEAL, PINK, SKY, GRAY_DARK, CONT_DATA, WORLDS_DATA, TIER_COLORS)
from ..missions import ACHIEVEMENTS
from .common import menu_bg, header, showcase

TABS = [("Overview", "user"), ("Skills", "brain"), ("Journey", "globe")]
# kid-facing names for the engine's profile domains (fused check-in + gameplay; 50 = typical for age)
KID_SKILLS = [("Focus", "attention"), ("Stop & Think", "inhibition"), ("Memory", "memory"), ("Speed", "speed"),
              ("Switching", "flexibility"), ("Feelings", "emotional")]
SKILL_COLS = {"Focus": TEAL, "Stop & Think": ORANGE, "Memory": PURPLE, "Speed": PINK, "Switching": BLUE, "Feelings": GREEN}
SKILL_TIPS = {
    "Focus": "Lantern Festival and Fish School: keep your eyes on what matters!",
    "Stop & Think": "Sun & Moon Swap and Signal Stop: stop, think, then tap!",
    "Memory": "Pack the Backpack and Little Chef: say it again in your head!",
    "Speed": "Sorting Station: quick - but careful!",
    "Switching": "Star Trails and Rule Detective: spot the rule, then switch!",
    "Feelings": "Body Clues and Brave Steps: name it, calm it, be brave!",
}


class ProfileScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app, tab=0):
        super().__init__(app)
        self.tab = tab
        idx = (app.cog.current_profile() or {}).get("index") or {}
        self.skills = {name: idx.get(dom) for name, dom in KID_SKILLS}

    def back(self):
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, (40, 90, 170), (80, 170, 200), app.settings.get("reduce_motion"))
        if header(app, surf, "My Profile", "user"):
            self.back()
        self.tab = ui.tabs(surf, (260, 104, 760, 66), TABS, self.tab, BLUE)
        [self._overview, self._skills, self._journey][self.tab](surf)

    # ------------------------------------------------------------------ overview
    def _overview(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        lr = pygame.Rect(40, 176, 400, 520)
        gfx.panel(surf, lr, PANEL, 26, PANEL_EDGE, 3)
        gfx.glow(surf, (lr.centerx, 360), 150, (110, 150, 240), 0.22)
        clip = surf.get_clip()
        surf.set_clip(lr.inflate(-6, -6))
        showcase(app, surf, (lr.centerx - 30, 470), 2.3, t=self.t)
        surf.set_clip(clip)
        nm = sv.get("player_name", "Explorer")
        gfx.title(surf, nm, 36, (lr.centerx, lr.y + 36))
        if ui.button(surf, (lr.right - 64, lr.y + 14, 48, 44), "", BLUE, icon="refresh", size=18, icon_size=24):
            from .boot import NameScene
            app.switch(NameScene(app))
        gfx.text(surf, state.level_title(sv["level"]), 26, (255, 230, 150), (lr.centerx, lr.y + 74), "center", "bold")
        # level ring
        cx, cy = lr.centerx, lr.bottom - 70
        need = state.xp_needed(sv["level"])
        pygame.draw.circle(surf, (24, 28, 62), (cx, cy), 46)
        frac = sv["xp"] / need
        if frac > 0:
            pygame.draw.arc(surf, GREEN, (cx - 46, cy - 46, 92, 92), math.pi / 2, math.pi / 2 + 2 * math.pi * frac, 10)
        pygame.draw.circle(surf, GOLD, (cx, cy), 32)
        gfx.text(surf, str(sv["level"]), 30, INK, (cx, cy), "center", "title")
        gfx.text(surf, f"{sv['xp']} / {need} XP", 22, WHITE, (cx + 58, cy), "midleft", "bold")
        gfx.text(surf, "Level", 24, WHITE, (cx - 58, cy), "midright", "bold")

        st = sv["stats"]
        stage_stars = sum(sv["stage_stars"].values())
        badges = sum(sv["achievements"].values())
        mins = int(st.get("play_seconds", 0) // 60)
        best_rx = st.get("best_reaction_ms", 0)
        cards = [
            ("flag", "Cities visited", len(sv["stage_stars"]), GREEN),
            ("star", "Stage stars", stage_stars, STAR),
            ("coin", "Coins collected", st.get("coins_collected", 0), GOLD),
            ("brain", "Correct answers", st.get("correct_answers", 0), PINK),
            ("cards", "Perfect memories", st.get("memory_perfect", 0), PURPLE),
            ("bolt", "Fastest reaction", f"{best_rx} ms" if best_rx else "-", ORANGE),
            ("flame", "Best streak", f"{st.get('best_streak', 0)} day" + ("" if st.get("best_streak", 0) == 1 else "s"), ORANGE),
            ("trophy", "Badges earned", f"{badges}/{len(ACHIEVEMENTS) * 3}", GOLD),
            ("shirt", "Wardrobe items", len(sv["owned"]), PINK),
            ("clock", "Time played", f"{mins // 60}h {mins % 60}m" if mins >= 60 else f"{mins} min", TEAL),
        ]
        for i, (icon, label, val, col) in enumerate(cards):
            r = pygame.Rect(464 + (i % 2) * 392, 184 + (i // 2) * 104, 376, 94)
            gfx.panel(surf, r, PANEL, 20, gfx.darker(col, 0.8), 3)
            pygame.draw.circle(surf, gfx.darker(col, 0.45), (r.x + 46, r.centery), 32)
            gfx.icon(surf, icon, (r.x + 46, r.centery), 38, col)
            gfx.text(surf, str(val), 34, WHITE, (r.x + 94, r.y + 32), "midleft", "title")
            gfx.text(surf, label, 23, (205, 212, 244), (r.x + 94, r.y + 70), "midleft", "bold")

    # ------------------------------------------------------------------ skills
    def _skills(self, surf):
        app, sv = self.app, self.app.save
        lr = pygame.Rect(40, 176, 580, 520)
        gfx.panel(surf, lr, PANEL, 26, PANEL_EDGE, 3)
        gfx.text(surf, "Brain Skills", 30, WHITE, (lr.centerx, lr.y + 32), "center", "title")
        cx, cy, R = lr.centerx, lr.y + 280, 150
        names = [name for name, _ in KID_SKILLS]
        n = len(names)

        def pt(i, frac):
            a = -math.pi / 2 + i * 2 * math.pi / n
            return (cx + math.cos(a) * R * frac, cy + math.sin(a) * R * frac)

        for ring in (0.25, 0.5, 0.75, 1.0):
            pygame.draw.polygon(surf, (70, 78, 140), [pt(i, ring) for i in range(n)], 2)
        for i in range(n):
            pygame.draw.line(surf, (70, 78, 140), (cx, cy), pt(i, 1.0), 2)
        grow = gfx.ease_out_cubic(min(1, self.t / 0.8))
        vals = [self.skills.get(s) for s in names]
        if any(v is not None for v in vals):
            poly = [pt(i, grow * max(0.06, (v or 0) / 100)) for i, v in enumerate(vals)]
            fill = pygame.Surface((W, H), pygame.SRCALPHA)
            pygame.draw.polygon(fill, (120, 200, 255, 90), poly)
            surf.blit(fill, (0, 0))
            pygame.draw.polygon(surf, SKY, poly, 4)
            for i, p in enumerate(poly):
                pygame.draw.circle(surf, SKILL_COLS[names[i]], (int(p[0]), int(p[1])), 8)
        for i, s in enumerate(names):
            lx, ly = pt(i, 1.24)
            v = self.skills.get(s)
            gfx.text(surf, s, 26, SKILL_COLS[s], (lx, ly - 12), "center", "title")
            gfx.text(surf, "-" if v is None else f"{int(v)}", 24, WHITE, (lx, ly + 16), "center", "bold")
        if all(v is None for v in vals):
            gfx.text_block(surf, "Play a few stages to see your skill map grow!", 24, WHITE, (cx - 200, cy - 20, 400, 80), valign="center")

        rr = pygame.Rect(644, 176, 596, 300)
        gfx.panel(surf, rr, PANEL, 26, PANEL_EDGE, 3)
        gfx.text(surf, "Recent scores", 30, WHITE, (rr.x + 24, rr.y + 18), "topleft", "title")
        sess = [s for s in sv.get("sessions", []) if s.get("asked")][-12:]
        if not sess:
            hist = sv.get("history_log", [])[-12:]
            sess = [{"acc": h.get("acc", 0), "city": ""} for h in hist]
        base_y = rr.bottom - 40
        if sess:
            bw = min(40, (rr.w - 60) // len(sess) - 8)
            for i, s in enumerate(sess):
                h = int((rr.h - 110) * s.get("acc", 0) / 100 * grow)
                x = rr.x + 30 + i * (bw + 8)
                col = GREEN if s.get("acc", 0) >= 80 else (GOLD if s.get("acc", 0) >= 60 else ORANGE)
                pygame.draw.rect(surf, col, (x, base_y - h, bw, h), border_top_left_radius=6, border_top_right_radius=6)
            pygame.draw.line(surf, (120, 130, 190), (rr.x + 24, base_y), (rr.right - 24, base_y), 2)
        else:
            gfx.text(surf, "No stages played yet", 22, (200, 206, 240), rr.center, "center", "bold")

        tr = pygame.Rect(644, 492, 596, 204)
        gfx.panel(surf, tr, PANEL, 26, GOLD, 3)
        known = {k: v for k, v in self.skills.items() if v is not None}
        if known:
            best = max(known, key=known.get)
            unknown = [name for name, _ in KID_SKILLS if name not in known]
            weak = min(known, key=known.get) if len(known) > 1 else unknown[0]
            gfx.icon(surf, "trophy", (tr.x + 40, tr.y + 44), 40, GOLD)
            gfx.text(surf, f"Super power: {best}!", 30, WHITE, (tr.x + 76, tr.y + 44), "midleft", "title")
            gfx.icon(surf, "bulb", (tr.x + 40, tr.y + 112), 38, SKILL_COLS[weak])
            gfx.text(surf, f"Practice idea ({weak})", 26, WHITE, (tr.x + 76, tr.y + 96), "midleft", "title")
            gfx.text_block(surf, SKILL_TIPS[weak], 23, (210, 216, 245), (tr.x + 76, tr.y + 118, tr.w - 100, 80), "bold",
                           align="left")
        else:
            gfx.text_block(surf, "Your strengths and practice ideas will show up here.", 22, WHITE, tr.inflate(-40, -40), valign="center")

    # ------------------------------------------------------------------ journey
    def _journey(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        for i, cid in enumerate(sorted(CONT_DATA)):
            r = pygame.Rect(40 + (i % 4) * 302, 176 + (i // 4) * 186, 288, 172)
            unlocked = str(cid) in sv["unlocked"]
            d, n, stars = state.continent_progress(sv, cid)
            top, bot = CONT_DATA[cid]["sky"]
            if unlocked:
                surf.blit(gfx.vgrad(r.w, r.h, top, bot), r.topleft)
                pygame.draw.rect(surf, WHITE, r, 3, border_radius=20)
            else:
                gfx.panel(surf, r, (50, 56, 96), 20, (90, 96, 140), 3)
            gfx.text(surf, CONT_DATA[cid]["name"], 26, WHITE if unlocked else (160, 160, 190), (r.x + 18, r.y + 16), "topleft", "title", shadow=(0, 0, 0))
            if unlocked:
                gfx.progress_bar(surf, (r.x + 18, r.y + 66, r.w - 36, 16), d / n, GREEN, (30, 34, 70))
                gfx.text(surf, f"{d}/{n} cities", 23, WHITE, (r.x + 18, r.y + 94), "topleft", "bold", shadow=(0, 0, 0))
                gfx.icon(surf, "star", (r.x + 30, r.y + 140), 30, STAR)
                gfx.text(surf, f"{stars} / {n * 3}", 22, WHITE, (r.x + 52, r.y + 140), "midleft", "title", shadow=(0, 0, 0))
            else:
                gfx.icon(surf, "lock", (r.centerx, r.centery + 16), 52, (170, 170, 200))
        # medal shelf
        r = pygame.Rect(40 + 3 * 302, 176 + 186, 288, 172)
        gfx.panel(surf, r, PANEL, 20, GOLD, 3)
        gfx.text(surf, "Medal shelf", 24, GOLD, (r.x + 18, r.y + 14), "topleft", "title")
        got = [(a, sv["achievements"].get(a["id"], 0)) for a in ACHIEVEMENTS if sv["achievements"].get(a["id"], 0)]
        if not got:
            gfx.text_block(surf, "Claim badges in Missions to fill your shelf!", 23, (210, 216, 245),
                           (r.x + 18, r.y + 56, r.w - 36, 100), "bold", align="left")
        for i, (a, tier) in enumerate(got[:10]):
            x = r.x + 32 + (i % 5) * 54
            y = r.y + 76 + (i // 5) * 54
            pygame.draw.circle(surf, TIER_COLORS[tier - 1], (x, y), 22)
            gfx.icon(surf, a["icon"], (x, y), 24, WHITE)
