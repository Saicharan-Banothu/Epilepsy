"""Welcome / safety notice, first-run name entry, daily login chest."""
import math

import pygame

from .. import gfx, host
from ..app import Scene, DAY_REWARDS
from ..config import W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, PANEL, PANEL_EDGE, ORANGE, PURPLE, GRAY_DARK
from .common import menu_bg, showcase, pill, city_backdrop

NAME_SUGGESTIONS = ["Explorer", "Star", "Comet", "Pixel", "Sunny", "Nova", "Mango", "Bolt", "Luna", "Ziggy"]


def continue_after_profile(app):
    """Where a child goes once we know who is playing."""
    if not app.save.get("tutorial_done"):
        return NameScene(app, first_run=True)
    if app.daily_reward:
        return DailyChestScene(app)
    from .lobby import LobbyScene
    return LobbyScene(app)


class WelcomeScene(Scene):
    music = "lobby"
    cloud_ok = True
    CLOUD_WAIT = 8.0      # seconds the first screen waits for the start-up cloud check

    def __init__(self, app):
        super().__init__(app)
        self.waiting = None
        self.bg = None
        # fresh install / new device: offer to bring an explorer back from the cloud
        self.restore = (app.cloud.enabled and len(app.profiles.children) == 1 and not app.save.get("tutorial_done")
                        and app.profiles.is_pristine(app.pid, app.save))

    def update(self):
        super().update()
        if self.waiting is not None:
            cl = self.app.cloud
            if cl.conflict is None and (not cl.boot_busy or self.t - self.waiting > self.CLOUD_WAIT):
                self.waiting = None
                self._proceed()

    def draw(self, surf):
        app = self.app
        self.bg = city_backdrop(app, surf, self.t, self.bg)
        gfx.title(surf, "Cognitive Adventure", 64, (W // 2, 78), GOLD)
        gfx.text(surf, "A brain-training journey around the world", 26, WHITE, (W // 2, 132), "center", "bold", shadow=(0, 0, 0))
        showcase(app, surf, (230, 520), 2.6, t=self.t, emotion="happy" if (self.t % 6) < 1.5 else "normal")
        r = pygame.Rect(420, 168, 830, 404)
        gfx.panel(surf, r, PANEL, 28, PANEL_EDGE, 4)
        gfx.icon(surf, "shield", (r.x + 46, r.y + 44), 42, (140, 220, 255))
        gfx.text(surf, "For parents & caregivers", 32, WHITE, (r.x + 82, r.y + 44), "midleft", "title")
        body = ("This game helps children practise attention, memory and feelings skills. It supports therapy, "
                "but it is not a medical device and does not replace your doctor's advice.")
        gfx.text_block(surf, body, 25, (228, 233, 252), (r.x + 36, r.y + 82, r.w - 72, 120), "bold", align="left")
        gfx.icon(surf, "eye", (r.x + 46, r.y + 236), 38, (255, 210, 120))
        gfx.text(surf, "Gentle on the eyes", 28, WHITE, (r.x + 82, r.y + 236), "midleft", "title")
        body2 = ("No flashing lights. Calm colours, gentle effects and built-in calm breaks. "
                 "Stop and rest if your child feels unwell.")
        gfx.text_block(surf, body2, 25, (228, 233, 252), (r.x + 36, r.y + 270, r.w - 72, 120), "bold", align="left")
        restore = self.restore
        play_r = pygame.Rect(780, 588, 450, 86) if restore else pygame.Rect(r.centerx - 225, 588, 450, 86)
        if self.waiting is not None:
            gfx.panel(surf, play_r, PANEL, 20, PANEL_EDGE, 3)
            k = int(self.t * 2) % 4
            gfx.text(surf, "Checking your cloud save" + "." * k, 24, WHITE, play_r.center, "center", "title")
        elif app.ui.button(surf, play_r, "I understand - let's play!", GREEN, icon="play", size=28):
            self.go_next()
        if restore and self.waiting is None:
            if app.ui.button(surf, (430, 592, 330, 78), "I already play here", BLUE, icon="cloud", size=23,
                             sub=None):
                from .account import AccountScene
                app.switch(AccountScene(app, back_to=lambda: WelcomeScene(app), mode="restore"))
        if app.ui.button(surf, (W - 236, 14, 220, 64), "Parents", PURPLE, icon="shield", size=27):
            from .therapist import PinScene
            app.switch(PinScene(app, back_to=lambda: WelcomeScene(app)))

    def go_next(self):
        if self.app.cloud.boot_busy or self.app.cloud.conflict is not None:
            self.waiting = self.t          # finish the start-up cloud check first (max a few seconds)
            return
        self._proceed()

    def _proceed(self):
        app = self.app
        if len(app.profiles.children) > 1:
            from .account import WhoScene
            app.switch(WhoScene(app))
        else:
            app.switch(continue_after_profile(app))

    def on_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.waiting is None:
            self.go_next()


class NameScene(Scene):
    """Child-friendly on-screen keyboard (works on phones without a system keyboard)."""
    music = "lobby"
    ROWS = ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]

    def __init__(self, app, first_run=False):
        super().__init__(app)
        self.first_run = first_run
        self.name = "" if first_run else app.save.get("player_name", "")

    def finish(self):
        app = self.app
        nm = self.name.strip() or "Explorer"
        app.save["player_name"] = nm[:12]
        app.mark_dirty()
        if self.first_run:
            # first launch: the Explorer Check-in builds this child's profile and plan before the adventure
            app.save["tutorial_done"] = True
            from .checkin import CheckinScene
            app.switch(CheckinScene(app))
        else:
            from .profile import ProfileScene
            app.switch(ProfileScene(app))

    def back(self):
        if not self.first_run:
            from .profile import ProfileScene
            self.app.switch(ProfileScene(self.app))

    def on_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE:
                self.name = self.name[:-1]
            elif e.key == pygame.K_RETURN:
                self.finish()
            elif e.unicode and e.unicode.isalpha() and len(self.name) < 12:
                self.name += e.unicode.upper() if not self.name else e.unicode.lower()

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, reduce_motion=app.settings.get("reduce_motion"))
        gfx.title(surf, "What's your name, explorer?", 46, (790, 60), WHITE)
        showcase(app, surf, (190, 420), 2.3, t=self.t)
        box = pygame.Rect(0, 110, 620, 90)
        box.centerx = 790
        gfx.panel(surf, box, (250, 248, 255), 24, PANEL_EDGE, 4)
        shown = self.name + ("|" if (self.t % 1.0) < 0.5 else " ")
        gfx.text(surf, shown if self.name else "Type a name...", 44, INK if self.name else (150, 150, 180), box.center, "center", "title")
        # suggestions
        for i, s in enumerate(NAME_SUGGESTIONS[:5]):
            if ui.button(surf, (790 - 313 + i * 126, 216, 116, 46), s, ORANGE, size=20):
                self.name = s
        # keyboard laid out from measured row widths, centred in the area right of the avatar;
        # the backspace key is part of row 3, so it can never overlap a letter
        y0, pitch, key_w, bs_w = 290, 88, 78, 130
        area_cx = 790
        for r, row in enumerate(self.ROWS):
            row_w = len(row) * pitch - (pitch - key_w)
            if r == 2:
                row_w += 12 + bs_w
            x0 = area_cx - row_w // 2
            for i, ch in enumerate(row):
                if ui.button(surf, (x0 + i * pitch, y0 + r * 88, key_w, 76), ch, BLUE, size=32, sound="tick"):
                    if len(self.name) < 12:
                        self.name += ch if not self.name else ch.lower()
            if r == 2:
                bx = x0 + len(row) * pitch - (pitch - key_w) + 12
                if ui.button(surf, (bx, y0 + r * 88, bs_w, 76), "", (200, 90, 110), icon="backspace", icon_size=40):
                    self.name = self.name[:-1]
        if ui.button(surf, (790 - 180, H - 100, 360, 80), "Done!", GREEN, icon="check", size=32):
            self.finish()



class DailyChestScene(Scene):
    music = "lobby"

    def __init__(self, app):
        super().__init__(app)
        self.opened = False
        self.open_t = 0.0

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        rw = app.daily_reward or {"streak": 1, "coins": 40, "stars": 0}
        menu_bg(surf, self.t, (50, 40, 120), (200, 110, 150), app.settings.get("reduce_motion"))
        gfx.title(surf, "Daily Treasure!", 58, (W // 2, 70), GOLD)
        streak = rw["streak"]
        gfx.icon(surf, "flame", (W // 2 - 140, 132), 34, ORANGE)
        gfx.text(surf, f"{streak}-day streak - welcome back!", 28, WHITE, (W // 2 - 116, 132), "midleft", "title", shadow=(0, 0, 0))
        # 7-day calendar strip
        for i in range(7):
            r = pygame.Rect(W // 2 - 7 * 70 + i * 140 + 10, H - 170, 120, 120)
            day = i + 1
            cur = ((streak - 1) % 7) + 1
            col = GREEN if day < cur else (GOLD if day == cur else (70, 76, 130))
            gfx.panel(surf, r, col if day <= cur else (52, 58, 108), 18, WHITE if day == cur else None, 3)
            gfx.text(surf, f"Day {day}", 20, WHITE, (r.centerx, r.y + 18), "center", "title")
            c, s = DAY_REWARDS[i]
            gfx.icon(surf, "coin", (r.centerx - 22, r.centery + 6), 28)
            gfx.text(surf, str(c), 20, WHITE, (r.centerx + 10, r.centery + 6), "midleft", "title")
            if s:
                gfx.icon(surf, "star", (r.centerx - 22, r.bottom - 22), 24, STAR)
                gfx.text(surf, f"+{s}", 18, WHITE, (r.centerx + 2, r.bottom - 22), "midleft", "title")
            if day < cur:
                gfx.icon(surf, "check", (r.right - 18, r.y + 18), 22, WHITE)
        # chest
        cx, cy = W // 2, 360
        if self.opened:
            self.open_t = min(1.0, self.open_t + 0.04)
        wob = 0 if self.opened else math.sin(self.t * 5) * 3 * (1 if (self.t % 2.0) < 0.8 else 0)
        glow_r = int(140 + 20 * math.sin(self.t * 1.5))
        gfx.glow(surf, (cx, cy), glow_r, (255, 220, 120), 0.5)
        body = pygame.Rect(0, 0, 200, 120)
        body.midtop = (cx + wob, cy - 10)
        pygame.draw.rect(surf, (120, 70, 30), body.move(0, 6), border_radius=16)
        pygame.draw.rect(surf, (170, 100, 45), body, border_radius=16)
        pygame.draw.rect(surf, GOLD, (body.x, body.y + 40, body.w, 14))
        pygame.draw.rect(surf, (230, 230, 240), (body.centerx - 16, body.y + 30, 32, 34), border_radius=6)
        lid_lift = gfx.ease_out_back(self.open_t) * 70
        lid = pygame.Rect(0, 0, 210, 70)
        lid.midbottom = (cx + wob, body.y + 4 - lid_lift)
        pygame.draw.rect(surf, (140, 80, 35), lid, border_radius=24)
        pygame.draw.rect(surf, (190, 115, 50), lid.inflate(-10, -10), border_radius=20)
        pygame.draw.rect(surf, GOLD, (lid.x, lid.bottom - 18, lid.w, 12))
        if self.opened and self.open_t > 0.4:
            gfx.text(surf, f"+{rw['coins']}", 44, GOLD, (cx - 30, cy - 140), "center", "title", shadow=(0, 0, 0), outline=3)
            gfx.icon(surf, "coin", (cx - 100, cy - 140), 44)
            if rw["stars"]:
                gfx.icon(surf, "star", (cx + 60, cy - 140), 44, STAR)
                gfx.text(surf, f"+{rw['stars']}", 44, STAR, (cx + 110, cy - 140), "center", "title", shadow=(0, 0, 0), outline=3)
            if ui.button(surf, (W // 2 - 150, 500, 300, 76), "Awesome!", GREEN, icon="check", size=30):
                from .lobby import LobbyScene
                app.daily_reward = None
                app.switch(LobbyScene(app))
        elif not self.opened:
            gfx.text(surf, "Tap the chest to open it!", 28, WHITE, (W // 2, 540), "center", "title", shadow=(0, 0, 0))
            if ui.tapped_anywhere():
                self.open_chest()

    def open_chest(self):
        app = self.app
        rw = app.daily_reward or {"coins": 40, "stars": 0}
        self.opened = True
        app.grant(rw["coins"], rw["stars"])
        app.audio.play("claim")
        app.overlay_fx.confetti(W // 2, 330, 60)
        app.overlay_fx.sparkle(W // 2, 330, (255, 220, 120), 24, screen=True)

    def on_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) and not self.opened:
            self.open_chest()
