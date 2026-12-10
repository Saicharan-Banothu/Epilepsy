"""Settings, grouped: Sound & voice / Comfort & safety / Controls / Screen / Family & data.

Phone-first layout: a column of big category tabs on the left, and at most four large rows per
category on the right - no long scrolling list, everything readable at arm's length.
"""
import contextlib

import pygame

from .. import gfx, host, state, VERSION
from ..app import Scene
from ..config import (W, H, WHITE, INK, GOLD, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, ORANGE, PURPLE, TEAL,
                      PINK, GRAY_DARK)
from .common import menu_bg, header, Confirm

CATS = [("sound", "Sound & voice", "music", TEAL), ("comfort", "Comfort & safety", "heart", PINK),
        ("controls", "Controls", "hand", ORANGE), ("screen", "Screen", "eye", BLUE),
        ("family", "Family & data", "shield", PURPLE)]
TABS_X, TABS_W = 22, 330
AREA = pygame.Rect(372, 112, 886, 596)
ROW_H = 132


class SettingsScene(Scene):
    music = None
    cloud_ok = True

    def __init__(self, app, back_to=None, cat=0):
        super().__init__(app)
        self.back_to = back_to
        self.cat = cat
        self.confirm = None

    def back(self):
        self.app.mark_dirty()
        self.app.save_now()
        if self.back_to:
            self.app.switch(self.back_to())
        else:
            from .lobby import LobbyScene
            self.app.switch(LobbyScene(self.app))

    def rows(self):
        key = CATS[self.cat][0]
        if key == "sound":
            return [("slider", "music_vol", "Music volume", "Calm background music"),
                    ("slider", "sfx_vol", "Sound effects", "Coins, jumps and rewards"),
                    ("toggle", "voice", "Read questions aloud", "Great for early readers"),
                    ("toggle", "chatter", "Buddy talks in the lobby", "Your character says friendly things")]
        if key == "comfort":
            return [("toggle", "reduce_motion", "Reduce motion", "Fewer moving effects, no camera shake"),
                    ("toggle", "screen_shake", "Gentle screen shake", "A tiny wobble when you fall"),
                    ("seg", "particles", "Sparkles", "How many sparkles and stars",
                     [("low", "Few"), ("medium", "Some"), ("high", "Lots")]),
                    ("seg", "break_minutes", "Break reminder", "Minutes of play before a rest",
                     [(0, "Off"), (10, "10"), (15, "15"), (20, "20"), (30, "30")])]
        if key == "controls":
            return [("seg", "touch_controls", "Touch buttons", "On-screen arrow buttons",
                     [("auto", "Auto"), ("on", "On"), ("off", "Off")]),
                    ("seg", "button_size", "Button size", "How big the arrow buttons are",
                     [("small", "Small"), ("medium", "Medium"), ("large", "Large")]),
                    ("toggle", "left_handed", "Left-handed layout", "UP and DOWN buttons on the left"),
                    ("seg", "game_speed", "Game speed", "Relaxed = slower platforms, easier gaps",
                     [("relaxed", "Relaxed"), ("normal", "Normal")])]
        if key == "screen":
            out = [("seg", "view_size", "Game view size", "How close the camera is",
                    [("auto", "Auto"), ("normal", "Normal"), ("big", "Big"), ("bigger", "Bigger")]),
                   ("toggle", "show_tracker", "Missions while playing", "Shows your missions at the side")]
            if not host.IS_WEB:
                out.append(("toggle", "fullscreen", "Full screen", "Fill the whole screen (also F11)"))
            out.append(("toggle", "show_fps", "Smoothness meter", "For grown-ups: shows how smoothly the game runs"))
            return out
        return [("account", "Family account & backup", self._account_desc()),
                ("reset", "Reset progress", "Deletes this explorer's coins, items and history"),
                ("info", self._privacy_line()),
                ("info", f"Cognitive Adventure {VERSION}  -  fonts: Fredoka & Andika (SIL Open Font License)")]

    def _account_desc(self):
        cl = self.app.cloud
        if not cl.enabled:
            return "Not available in this version"
        if cl.signed_in and cl.consent:
            return f"Backed up with {cl.user.get('email', 'Google')}"
        if cl.signed_in:
            return "Signed in - waiting for a parent's OK"
        return "Keep progress safe in a parent's Google account"

    def _privacy_line(self):
        cl = self.app.cloud
        if cl.signed_in and cl.consent:
            return "Progress is saved on this device and in your family's private backup."
        return "All progress stays on this device. Nothing is uploaded or shared."

    def _open_account(self):
        app, back = self.app, self.back_to
        from .account import AccountScene
        from .therapist import PinScene
        cat = self.cat
        here = lambda: SettingsScene(app, back, cat)  # noqa: E731
        app.switch(PinScene(app, back_to=here, then=lambda: AccountScene(app, back_to=here)))

    def draw(self, surf):
        app, ui, s = self.app, self.app.ui, self.app.settings
        menu_bg(surf, self.t, (50, 60, 120), (90, 110, 170), s.get("reduce_motion"))
        modal = self.confirm is not None
        with (ui.frozen() if modal else contextlib.nullcontext()):
            for i, (key, label, icon, col) in enumerate(CATS):
                r = pygame.Rect(TABS_X, 112 + i * 120, TABS_W, 104)
                sel = i == self.cat
                fill = col if sel else PANEL
                held = ui.held(r) and not sel
                rr = r.move(0, 4 if held else 0)
                gfx.panel(surf, rr, fill, 28, WHITE if sel else gfx.darker(col, 0.9), 4 if sel else 3)
                gfx.icon(surf, icon, (rr.x + 50, rr.centery), 42, WHITE if sel else col)
                gfx.text_block(surf, label, gfx.fit_size(label, 31, 2 * (rr.w - 110), "title", 22), WHITE,
                               (rr.x + 92, rr.y + 6, rr.w - 104, rr.h - 12), "title", align="left", valign="center")
                if ui.clicked(r) and not sel:
                    app.audio.play("click")
                    self.cat = i
            gfx.panel(surf, AREA, (30, 36, 78, 210), 30, CATS[self.cat][3], 3, drop=False)
            y = AREA.y + 16
            for row in self.rows():
                h = ROW_H if row[0] != "info" else 76
                self._row(surf, row, pygame.Rect(AREA.x + 16, y, AREA.w - 32, h - 14))
                y += h
            if header(app, surf, "Settings", "gear"):
                self.back()
        if modal:
            r = self.confirm.draw(app, surf)
            if r is not None:
                self.confirm = None
                if r:
                    self._reset()

    def _row(self, surf, row, r):
        app, ui, s = self.app, self.app.ui, self.app.settings
        kind = row[0]
        if kind == "info":
            gfx.text_block(surf, row[1], gfx.fit_size(row[1], 24, 2 * (r.w - 20), "bold", 18), (215, 222, 248),
                           r.inflate(-20, 0), "bold", align="left", valign="center")
            return
        gfx.panel(surf, r, PANEL, 24, PANEL_EDGE, 2, drop=False)
        if kind in ("account", "reset"):
            gfx.text(surf, row[1], 32, WHITE, (r.x + 26, r.y + 38), "midleft", "title")
            gfx.text(surf, row[2], gfx.fit_size(row[2], 24, r.w - 330, "bold"), (205, 212, 244), (r.x + 26, r.y + 80),
                     "midleft", "bold")
            if kind == "account":
                if ui.button(surf, (r.right - 270, r.y + 20, 250, r.h - 40), "Open", BLUE, icon="cloud", size=30,
                             enabled=app.cloud.enabled):
                    self._open_account()
            else:
                if ui.button(surf, (r.right - 270, r.y + 20, 250, r.h - 40), "Reset...", RED, icon="refresh", size=30):
                    linked = app.cloud.signed_in and app.cloud.consent and app.profiles.cloud_meta(app.pid)
                    where = "on this device and in the backup" if linked else "on this device"
                    self.confirm = Confirm("Reset everything?", f"All of {app.save.get('player_name', 'this explorer')}'s "
                                           f"coins, stars, items, missions and history {where} will be deleted. "
                                           "This cannot be undone.", "Delete all", "Keep my progress")
            return
        _, key, label, desc = row[:4]
        seg_w = 0
        if kind == "seg":
            seg_w = min(400, 116 * len(row[4]))
        right = {"toggle": 170, "slider": 430, "seg": seg_w + 40}[kind]
        tw = r.w - right - 40
        gfx.text(surf, label, gfx.fit_size(label, 32, tw, "title", 22), WHITE, (r.x + 26, r.y + 38), "midleft", "title")
        gfx.text(surf, desc, gfx.fit_size(desc, 24, tw, "bold", 18), (205, 212, 244), (r.x + 26, r.y + 82), "midleft", "bold")
        if kind == "toggle":
            v = ui.toggle(surf, pygame.Rect(r.right - 150, r.centery - 30, 120, 60), bool(s.get(key)))
            if v != bool(s.get(key)):
                self._set(key, v)
        elif kind == "slider":
            v = ui.slider(surf, pygame.Rect(r.right - 410, r.centery - 11, 300, 22), float(s.get(key, 0.5)),
                          TEAL if key == "music_vol" else ORANGE, key=key)
            if abs(v - s.get(key, 0.5)) > 0.001:
                self._set(key, round(v, 2))
            gfx.text(surf, f"{int(s.get(key, 0) * 100)}%", 30, WHITE, (r.right - 24, r.centery), "midright", "title")
        elif kind == "seg":
            opts = row[4]
            v = ui.segmented(surf, pygame.Rect(r.right - seg_w - 24, r.centery - 33, seg_w, 66), opts, s.get(key), BLUE)
            if v != s.get(key):
                self._set(key, v)

    def _set(self, key, v):
        app = self.app
        app.settings[key] = v
        if key in ("music_vol", "sfx_vol"):
            app.audio.refresh_volumes()
        elif key == "voice":
            host.set_tts(v)
            if v:
                host.speak("I will read the questions out loud.")
        elif key == "fullscreen":
            app.settings[key] = not v
            app.toggle_fullscreen()
        app.mark_dirty()

    def _reset(self):
        app = self.app
        fresh = state.default_save()
        fresh["settings"] = dict(app.settings)
        fresh["tutorial_done"] = True
        fresh["player_name"] = app.save.get("player_name", "Explorer")
        app.replace_save(fresh)     # also re-attaches the cognitive engine to the fresh save
        app.audio.play("whoosh")
        app.toasts.push("Progress reset", "A fresh adventure begins!", "refresh", BLUE)
        from .lobby import LobbyScene
        app.switch(LobbyScene(app))
