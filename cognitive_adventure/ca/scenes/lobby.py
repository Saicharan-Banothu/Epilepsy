"""Lobby / home screen."""
import math
import random

import pygame

from .. import gfx, host, state
from ..app import Scene
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_EDGE, ORANGE, PURPLE, TEAL,
                      PINK, LOBBY_LINES, WORLDS_DATA, CONT_DATA)
from .common import city_backdrop, showcase, pill, currency


class LobbyScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app):
        super().__init__(app)
        self.bubble = ""
        self.bubble_t = 0.0
        self.next_chatter = 6.0
        self.jump_t = 0.0
        self.emotion = "normal"
        self.emotion_t = 0.0
        self.bg = None            # the next-stop city behind the lobby

    def enter(self):
        super().enter()
        greet = f"Hi {self.app.save.get('player_name', 'Explorer')}! Ready to explore?"
        self.say(greet, speak=False)

    def say(self, text, speak=True):
        self.bubble = text
        self.bubble_t = 4.5
        if speak and self.app.settings.get("chatter"):
            host.speak(text)

    def update(self):
        super().update()
        self.bubble_t -= 1 / 60
        self.emotion_t -= 1 / 60
        if self.emotion_t <= 0:
            self.emotion = "normal"
        if self.jump_t > 0:
            self.jump_t -= 1 / 60
        self.next_chatter -= 1 / 60
        if self.next_chatter <= 0:
            self.next_chatter = 14.0
            self.say(random.choice(LOBBY_LINES))

    def poke(self):
        self.app.audio.play("jump")
        self.jump_t = 0.6
        self.emotion = "happy"
        self.emotion_t = 1.5
        self.say(random.choice(LOBBY_LINES))
        self.app.overlay_fx.sparkle(W // 2, 330, (255, 230, 140), 10, screen=True)

    def play(self, dest=None):
        app = self.app
        from .worldmap import WorldMapScene
        if app.session_mood is None:
            from .wellness import MoodScene
            app.switch(MoodScene(app, dest))
        elif dest:
            from .play import PlayScene
            app.switch(PlayScene(app, *dest))
        else:
            app.switch(WorldMapScene(app))

    def draw(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        self.bg = city_backdrop(app, surf, self.t, self.bg)

        # ---- profile card (top-left)
        pr = pygame.Rect(16, 10, 372, 94)
        gfx.panel(surf, pr, PANEL, 24, PANEL_EDGE, 3)
        lv = sv["level"]
        gfx.aacircle(surf, gfx.darker(GOLD, 0.7), (pr.x + 50, pr.centery + 3), 34)
        gfx.aacircle(surf, GOLD, (pr.x + 50, pr.centery), 34)
        gfx.text(surf, str(lv), 32, INK, (pr.x + 50, pr.centery), "center", "title")
        nm = sv.get("player_name", "Explorer")
        gfx.text(surf, nm, gfx.fit_size(nm, 30, 260, "title"), WHITE, (pr.x + 96, pr.y + 26), "midleft", "title")
        gfx.text(surf, state.level_title(lv), 22, (200, 210, 246), (pr.x + 96, pr.y + 56), "midleft", "bold")
        gfx.progress_bar(surf, (pr.x + 96, pr.y + 74, 256, 12), sv["xp"] / state.xp_needed(lv), GREEN)
        if ui.clicked(pr):
            app.audio.play("click")
            from .profile import ProfileScene
            app.switch(ProfileScene(app))
        if len(app.profiles.children) > 1 and ui.round_button(surf, (pr.right + 36, pr.centery), 28, "swap", PURPLE):
            from .account import WhoScene
            app.switch(WhoScene(app))       # another child's turn

        currency(app, surf, W - 96, 22)
        if ui.round_button(surf, (W - 50, 44), 30, "gear", (110, 116, 160)):
            from .settings import SettingsScene
            app.switch(SettingsScene(app, back_to=lambda: LobbyScene(app)))

        # ---- streak chip
        streak = sv.get("play_streak", 1)
        sr = pygame.Rect(W // 2 - 140, 16, 280, 56)
        gfx.panel(surf, sr, (24, 28, 62), 28, ORANGE, 3, drop=False, top_shine=False)
        gfx.icon(surf, "flame", (sr.x + 32, sr.centery), 34, ORANGE)
        gfx.text(surf, f"{streak}-day streak", 28, WHITE, (sr.x + 58, sr.centery), "midleft", "title")

        # ---- avatar
        jump = 0
        if self.jump_t > 0:
            k = 1 - self.jump_t / 0.6
            jump = math.sin(k * math.pi) * 70
        ax, ay = W // 2, 540
        av_rect = pygame.Rect(ax - 130, ay - 260, 260, 270)
        pr_ = pygame.Rect(0, 0, 300, 56)
        pr_.center = (ax, ay + 10)
        pygame.draw.ellipse(surf, (40, 36, 100), pr_.move(0, 12))
        pygame.draw.ellipse(surf, (110, 100, 210), pr_)
        pygame.draw.ellipse(surf, (150, 140, 240), pr_.inflate(-30, -18))
        showcase(app, surf, (ax, ay - int(jump)), 3.3, t=self.t, emotion=self.emotion, pedestal=False)
        pr2 = pygame.Rect(0, 0, 300, 60)
        pr2.center = (ax, ay + 14)
        if jump == 0:
            pass
        if ui.clicked(av_rect):
            self.poke()
        if self.bubble_t > 0 and self.bubble:
            alpha = int(255 * min(1, self.bubble_t / 0.4))
            tw = min(420, gfx.measure(self.bubble, 22, "bold") + 40)
            lines = gfx.wrap(self.bubble, 22, tw - 30, "bold")
            br = pygame.Rect(0, 0, tw, 26 * len(lines) + 24)
            br.midbottom = (ax + 40, ay - 300)
            key = (br.w, br.h)
            if getattr(self, "_bubble_key", None) != key:
                bs = pygame.Surface((br.w, br.h + 16), pygame.SRCALPHA)
                pygame.draw.rect(bs, (255, 255, 255, 235), (0, 0, br.w, br.h), border_radius=18)
                pygame.draw.polygon(bs, (255, 255, 255, 235), [(br.w // 2 - 50, br.h - 2), (br.w // 2 - 20, br.h - 2), (br.w // 2 - 46, br.h + 14)])
                self._bubble_key, self._bubble = key, bs
            self._bubble.set_alpha(alpha)
            surf.blit(self._bubble, br.topleft)
            for i, ln in enumerate(lines):
                gfx.text(surf, ln, 22, INK, (br.centerx, br.y + 12 + i * 26), "midtop", "bold", alpha=alpha)

        # ---- left menu
        bx = 26
        mcount = app.missions.claimable_count()
        if ui.button(surf, (bx, 112, 272, 80), "Wardrobe", PINK, icon="shirt", size=30):
            from .wardrobe import WardrobeScene
            app.switch(WardrobeScene(app))
        if ui.button(surf, (bx, 202, 272, 80), "Missions", PURPLE, icon="scroll", size=30, badge=mcount or None):
            from .missions_scene import MissionsScene
            app.switch(MissionsScene(app))
        if ui.button(surf, (bx, 292, 272, 80), "Quest Book", (226, 120, 60), icon="crown", size=30):
            from .questbook import QuestBookScene
            app.switch(QuestBookScene(app))
        if ui.button(surf, (bx, 382, 272, 80), "Profile", BLUE, icon="user", size=30):
            from .profile import ProfileScene
            app.switch(ProfileScene(app))
        if ui.button(surf, (bx, 472, 272, 80), "Relax", TEAL, icon="wind", size=30):
            from .wellness import CalmCornerScene
            app.switch(CalmCornerScene(app))
        if not sv.get("checkin_done"):
            # the adventure is tailored from the Explorer Check-in; remind until it has been done once
            if ui.button(surf, (bx, 562, 272, 70), "Check-in", ORANGE, icon="sparkle", size=28, badge="!"):
                from .checkin import CheckinScene
                app.switch(CheckinScene(app, back_to=lambda: LobbyScene(app)))
        if ui.button(surf, (bx, H - 72, 220, 60), "Parents", (120, 100, 170), icon="shield", size=26):
            from .therapist import PinScene
            app.switch(PinScene(app, back_to=lambda: LobbyScene(app)))

        # ---- right: play + journey + tracker
        rx = W - 330
        pulse = 1 + 0.02 * math.sin(self.t * 2.5)
        pw_ = int(300 * pulse) // 4 * 4  # stepped sizes stay cached (smooth enough, cheap on phones)
        prr = pygame.Rect(0, 0, pw_, int(pw_ * 110 / 300))
        prr.center = (rx + 150, 205)
        if ui.button(surf, prr, "PLAY", GREEN, icon="play", size=46, icon_size=48, radius=26):
            self.play()
        story = app.missions.story()
        c, k, s = story["dest"]
        jr = pygame.Rect(rx - 20, 276, 320, 140)
        gfx.panel(surf, jr, PANEL, 22, GREEN, 3)
        gfx.icon(surf, "pin", (jr.x + 30, jr.y + 30), 32, GREEN)
        gfx.text(surf, "Next stop", 24, (200, 230, 210), (jr.x + 54, jr.y + 30), "midleft", "bold")
        city = WORLDS_DATA[c][k]["cities"][s]
        gfx.text(surf, city, gfx.fit_size(city, 34, 200, "title"), WHITE, (jr.x + 20, jr.y + 74), "midleft", "title")
        where = f"{WORLDS_DATA[c][k]['name']}, {CONT_DATA[c]['name']}"
        gfx.text(surf, where, gfx.fit_size(where, 22, 200, "bold"), (205, 212, 244), (jr.x + 20, jr.y + 112), "midleft",
                 "bold")
        if ui.button(surf, (jr.right - 100, jr.y + 46, 84, 66), "Go", ORANGE, size=30):
            self.play((c, k, s))

        tr = pygame.Rect(rx - 20, 430, 320, 210)
        gfx.panel(surf, tr, PANEL, 22, PANEL_EDGE, 3)
        gfx.text(surf, "Today's missions", 26, WHITE, (tr.x + 18, tr.y + 26), "midleft", "title")
        for i, d in enumerate(app.missions.daily()):
            from ..missions import DAILY_BY_KIND
            tpl = DAILY_BY_KIND[d["kind"]]
            y = tr.y + 52 + i * 52
            gfx.icon(surf, "check" if d["progress"] >= d["target"] else tpl["icon"], (tr.x + 28, y + 13), 28,
                     GREEN if d["progress"] >= d["target"] else tpl["col"])
            txt = app.missions.daily_text(d)
            clip = surf.get_clip()
            surf.set_clip(pygame.Rect(tr.x + 50, y - 4, tr.right - tr.x - 62, 34).clip(clip))   # never past the panel
            gfx.text(surf, txt, gfx.fit_size(txt, 22, 252, "bold", 19), WHITE, (tr.x + 52, y), "topleft", "bold")
            surf.set_clip(clip)
            gfx.progress_bar(surf, (tr.x + 52, y + 32, 246, 10), d["progress"] / d["target"], tpl["col"])
        if ui.clicked(tr):
            app.audio.play("click")
            from .missions_scene import MissionsScene
            app.switch(MissionsScene(app))

    def on_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
            self.poke()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.play()
