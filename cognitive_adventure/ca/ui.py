"""Immediate-mode UI widgets that work identically with mouse and touch.

Widgets are drawn and hit-tested in the same call (no duplicated rectangles between
draw and click code). A click fires on release, only if the pointer did not drag.
"""
from contextlib import contextmanager

import pygame

from . import gfx
from .config import W, H, SW, OX, WHITE, INK, BLUE, GRAY, GRAY_DARK, GREEN, PANEL, PANEL_LIGHT, PANEL_EDGE, GOLD, RED

CLICK_SLOP = 16  # px of movement still counted as a tap


class UI:
    def __init__(self, audio):
        self.audio = audio
        self.pos = (W // 2, H // 2)
        self.down = False
        self.press_pos = None
        self.click_pos = None
        self.pressed = False
        self.released = False
        self.moved = 0.0
        self.wheel = 0
        self.dy = 0.0
        self.finger_mode = False
        self._last_finger_ms = -10000
        self._primary = None
        self._frozen = 0
        self.consumed = False
        self.drag_owner = None

    # ------------------------------------------------------------------ input
    def feed(self, e):
        now = pygame.time.get_ticks()
        if e.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
            self.finger_mode = True
            self._last_finger_ms = now
            p = (e.x * SW - OX, e.y * H)          # stage coordinates (see config.SW)
            if e.type == pygame.FINGERDOWN:
                if self._primary is None:
                    self._primary = e.finger_id
                    self._press(p)
            elif e.finger_id == self._primary:
                if e.type == pygame.FINGERMOTION:
                    self._motion(p)
                else:
                    self._release(p)
                    self._primary = None
            return
        if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            # ignore mouse events synthesised from touches (we already handled the finger)
            if getattr(e, "touch", False) or now - self._last_finger_ms < 500:
                return
            pos = (e.pos[0] - OX, e.pos[1])
            if e.type == pygame.MOUSEMOTION:
                self.finger_mode = False
                self._motion(pos)
            elif e.button == 1:
                if e.type == pygame.MOUSEBUTTONDOWN:
                    self._press(pos)
                else:
                    self._release(pos)
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button in (4, 5):
                self.wheel += 1 if e.button == 4 else -1
            return
        if e.type == pygame.MOUSEWHEEL:
            self.wheel += e.y

    def _press(self, p):
        self.pos = p
        self.down = True
        self.pressed = True
        self.press_pos = p
        self.moved = 0.0

    def _motion(self, p):
        if self.down:
            self.moved += abs(p[0] - self.pos[0]) + abs(p[1] - self.pos[1])
            self.dy += p[1] - self.pos[1]
        self.pos = p

    def _release(self, p):
        self._motion(p)
        self.down = False
        self.released = True
        if self.press_pos is not None and self.moved < CLICK_SLOP:
            self.click_pos = p

    def end_frame(self):
        self.click_pos = None
        self.pressed = False
        self.released = False
        self.wheel = 0
        self.dy = 0.0
        self.consumed = False
        if not self.down:
            self.drag_owner = None
            self.press_pos = None

    @contextmanager
    def frozen(self):
        """Widgets drawn inside are visible but not interactive (used under modals)."""
        self._frozen += 1
        try:
            yield
        finally:
            self._frozen -= 1

    # ------------------------------------------------------------------ hit testing
    @property
    def active(self):
        return self._frozen == 0

    def hover(self, rect):
        return self.active and not self.finger_mode and pygame.Rect(rect).collidepoint(self.pos)

    def held(self, rect):
        r = pygame.Rect(rect)
        return (self.active and self.down and self.press_pos is not None and r.collidepoint(self.press_pos)
                and r.collidepoint(self.pos) and self.moved < CLICK_SLOP)

    def clicked(self, rect, clip=None):
        if not self.active or self.click_pos is None or self.consumed:
            return False
        r = pygame.Rect(rect)
        if clip is not None and not pygame.Rect(clip).collidepoint(self.click_pos):
            return False
        if r.collidepoint(self.click_pos) and self.press_pos is not None and r.collidepoint(self.press_pos):
            self.consumed = True
            return True
        return False

    def tapped_anywhere(self):
        if self.active and self.click_pos is not None and not self.consumed:
            self.consumed = True
            return True
        return False

    # ------------------------------------------------------------------ widgets
    _BTN_PAD = 18            # room for the soft shadow and the badge around a cached button image
    _btn_cache = {}

    @staticmethod
    def _hit(surf, r):
        """The pointer is tracked in stage coordinates; a widget drawn straight on the whole (wider)
        screen - HUD buttons at the real screen edges - is shifted to match."""
        if OX and surf.get_parent() is None and surf.get_width() > W:
            return r.move(-OX, 0)
        return r

    def button(self, surf, rect, label="", color=BLUE, icon=None, size=26, enabled=True, sound="click",
               badge=None, text_col=WHITE, radius=16, clip=None, icon_size=None, sub=None):
        r = pygame.Rect(rect)
        hr = self._hit(surf, r)
        held = enabled and self.held(hr)
        hov = enabled and self.hover(hr)
        # a button looks the same frame after frame: draw each state once, then just blit it
        # (menus have many buttons - this keeps phones and the web build smooth)
        key = (r.w, r.h, label, tuple(color), icon, size, enabled, held, hov, tuple(text_col), radius, icon_size,
               sub, badge)
        img = UI._btn_cache.get(key)
        if img is None:
            img = self._render_button(r.w, r.h, label, color, icon, size, enabled, held, hov, text_col, radius,
                                      icon_size, sub, badge)
            if len(UI._btn_cache) > 150:
                UI._btn_cache.clear()
            UI._btn_cache[key] = img
        gfx.put(surf, img, (r.x - UI._BTN_PAD, r.y - UI._BTN_PAD))
        if self.clicked(hr, clip):
            if enabled:
                if sound:
                    self.audio.play(sound)
                return True
            self.audio.play("denied")
        return False

    @staticmethod
    def _render_button(w, h, label, color, icon, size, enabled, held, hov, text_col, radius, icon_size, sub, badge):
        pad = UI._BTN_PAD
        depth = 6 if h >= 44 else 4
        surf = pygame.Surface((w + 2 * pad, h + depth + 2 * pad), pygame.SRCALPHA)
        r = pygame.Rect(pad, pad, w, h)
        col = color if enabled else GRAY_DARK
        if hov:
            col = gfx.lighter(col, 0.12)
        top = r.move(0, depth if held else 0)
        base = pygame.Rect(r.x, r.y + depth, r.w, r.h)
        gfx.shadow(surf, base, radius, 3, 60)
        gfx.rrect(surf, gfx.darker(col, 0.68), base, radius)
        gfx.rrect(surf, col, top, radius)
        gfx.rrect(surf, gfx.lighter(col, 0.22), (top.x + 6, top.y + 4, top.w - 12, max(4, top.h // 3)),
                  max(2, radius - 6))
        pygame.draw.rect(surf, col, (top.x + 6, top.y + 4 + max(4, top.h // 3) // 2, top.w - 12, max(2, top.h // 3 - max(4, top.h // 3) // 2)))
        tc = text_col if enabled else (200, 204, 220)
        if icon and label:
            isz = icon_size or int(size * 1.2)
            tw = gfx.measure(label, size, "title")
            total = isz + 10 + tw
            x0 = top.centerx - total // 2
            gfx.icon(surf, icon, (x0 + isz // 2, top.centery), isz, tc)
            gfx.text(surf, label, size, tc, (x0 + isz + 10, top.centery), "midleft", "title", shadow=gfx.darker(col, 0.5))
        elif icon:
            gfx.icon(surf, icon, top.center, icon_size or int(min(w, h) * 0.55), tc)
        elif label:
            fs = gfx.fit_size(label, size, w - 16, "title")
            if sub:
                gfx.text(surf, label, fs, tc, (top.centerx, top.centery - 9), "center", "title", shadow=gfx.darker(col, 0.5))
                gfx.text(surf, sub, 17, tc, (top.centerx, top.centery + 15), "center", "bold")
            else:
                gfx.text(surf, label, fs, tc, top.center, "center", "title", shadow=gfx.darker(col, 0.5))
        if badge:
            bc = (top.right - 6, top.top + 4)
            gfx.aacircle(surf, RED, bc, 15)
            gfx.aacircle(surf, WHITE, bc, 15, 2)
            gfx.text(surf, str(badge), 17, WHITE, bc, "center", "title")
        return surf

    def round_button(self, surf, center, radius, icon, color=BLUE, sound="click", enabled=True):
        r = pygame.Rect(0, 0, radius * 2, radius * 2)
        r.center = center
        r = self._hit(surf, r)
        held = enabled and self.held(r)
        col = color if enabled else GRAY_DARK
        if self.hover(r):
            col = gfx.lighter(col, 0.12)
        c = (center[0], center[1] + (4 if held else 0))
        gfx.aacircle(surf, gfx.darker(col, 0.45), (center[0], center[1] + 6), radius)
        gfx.aacircle(surf, gfx.darker(col, 0.68), (center[0], center[1] + 4), radius)
        gfx.aacircle(surf, col, c, radius)
        gfx.aacircle(surf, gfx.lighter(col, 0.25), (c[0] - radius // 3, c[1] - radius // 3), max(2, radius // 4))
        gfx.icon(surf, icon, c, int(radius * 1.05), WHITE)
        if self.clicked(r):
            if enabled:
                if sound:
                    self.audio.play(sound)
                return True
            self.audio.play("denied")
        return False

    def toggle(self, surf, rect, value):
        r = pygame.Rect(rect)
        col = GREEN if value else GRAY_DARK
        gfx.rrect(surf, gfx.darker(col, 0.7), r.move(0, 3), r.h // 2)
        gfx.rrect(surf, col, r, r.h // 2)
        kx = r.right - r.h // 2 if value else r.x + r.h // 2
        gfx.aacircle(surf, gfx.darker(col, 0.6), (kx, r.centery + 3), r.h // 2 - 3)
        gfx.aacircle(surf, WHITE, (kx, r.centery), r.h // 2 - 4)
        if value:
            gfx.icon(surf, "check", (kx, r.centery), int(r.h * 0.5), GREEN)
        if self.clicked(r.inflate(20, 16)):
            self.audio.play("click")
            return not value
        return value

    def slider(self, surf, rect, value, color=BLUE, key=None):
        r = pygame.Rect(rect)
        hit = r.inflate(24, 30)
        key = key or "slider"
        if self.active and self.down and self.press_pos and hit.collidepoint(self.press_pos) \
                and self.drag_owner in (None, key):
            self.drag_owner = key
            value = gfx.clamp((self.pos[0] - r.x) / r.w, 0.0, 1.0)
        gfx.progress_bar(surf, r, value, color, (24, 28, 54))
        kx = r.x + int(r.w * value)
        gfx.aacircle(surf, gfx.darker(color, 0.6), (kx, r.centery + 3), r.h // 2 + 9)
        gfx.aacircle(surf, WHITE, (kx, r.centery), r.h // 2 + 9)
        gfx.aacircle(surf, color, (kx, r.centery), r.h // 2 + 3)
        return value

    def segmented(self, surf, rect, options, current, color=BLUE):
        r = pygame.Rect(rect)
        n = len(options)
        gfx.rrect(surf, (24, 28, 54), r, r.h // 2)
        w = r.w / n
        new = current
        for i, (val, label) in enumerate(options):
            cr = pygame.Rect(int(r.x + i * w) + 3, r.y + 3, int(w) - 6, r.h - 6)
            sel = val == current
            if sel:
                gfx.rrect(surf, color, cr, cr.h // 2)
            fs = gfx.fit_size(label, max(20, int(r.h * 0.44)), cr.w - 10, "title", 16)
            gfx.text(surf, label, fs, WHITE if sel else (186, 194, 226), cr.center, "center", "title")
            if self.clicked(cr) and not sel:
                self.audio.play("click")
                new = val
        return new

    def tabs(self, surf, rect, labels, current, color=BLUE):
        """labels: list of (text, icon). Returns selected index."""
        r = pygame.Rect(rect)
        n = len(labels)
        w = r.w / n
        new = current
        for i, (label, icon) in enumerate(labels):
            tr = pygame.Rect(int(r.x + i * w) + 4, r.y, int(w) - 8, r.h)
            sel = i == current
            col = color if sel else PANEL_LIGHT
            gfx.rrect(surf, gfx.darker(col, 0.7), tr.move(0, 4), 14)
            gfx.rrect(surf, col, tr.move(0, 0 if sel else 2), 14)
            isz = max(24, int(r.h * 0.42))
            fs = gfx.fit_size(label, max(22, int(r.h * 0.4)), tr.w - (isz + 22 if icon else 12), "title", 16)
            if icon:
                tw = gfx.measure(label, fs, "title")
                x0 = tr.centerx - (tw + isz + 6) // 2
                gfx.icon(surf, icon, (x0 + isz // 2, tr.centery + (0 if sel else 2)), isz, WHITE if sel else (190, 196, 230))
                gfx.text(surf, label, fs, WHITE if sel else (190, 196, 230), (x0 + isz + 6, tr.centery + (0 if sel else 2)),
                         "midleft", "title")
            else:
                gfx.text(surf, label, fs, WHITE if sel else (190, 196, 230), tr.move(0, 0 if sel else 2).center, "center", "title")
            if self.clicked(tr) and not sel:
                self.audio.play("click")
                new = i
        return new


class Scroll:
    """Vertical scroll region with wheel, drag and inertia (touch friendly)."""

    def __init__(self, rect):
        self.rect = pygame.Rect(rect)
        self.offset = 0.0
        self.vel = 0.0
        self.content_h = 0
        self._dragging = False

    @property
    def max_off(self):
        return max(0, self.content_h - self.rect.h)

    def update(self, ui):
        r = self.rect
        if ui.active and ui.wheel and r.collidepoint(ui.pos):
            self.vel = 0
            self.offset -= ui.wheel * 60
        if ui.active and ui.down and ui.press_pos and r.collidepoint(ui.press_pos) and ui.moved >= CLICK_SLOP * 0.6 \
                and ui.drag_owner in (None, self):
            ui.drag_owner = self
            self._dragging = True
            self.offset -= ui.dy
            self.vel = -ui.dy
        else:
            if self._dragging and not ui.down:
                self._dragging = False
            if not self._dragging:
                self.offset += self.vel
                self.vel *= 0.9
                if abs(self.vel) < 0.3:
                    self.vel = 0
        if self.offset < 0:
            self.offset += (0 - self.offset) * 0.35 if not self._dragging else 0
            if not self._dragging and self.offset > -0.5:
                self.offset = 0
        elif self.offset > self.max_off:
            self.offset += (self.max_off - self.offset) * 0.35 if not self._dragging else 0
            if not self._dragging and self.offset - self.max_off < 0.5:
                self.offset = self.max_off
        self.offset = gfx.clamp(self.offset, -120, self.max_off + 120)

    @property
    def y(self):
        return int(self.offset)

    def begin(self, surf):
        self._prev_clip = surf.get_clip()
        surf.set_clip(self.rect)

    def end(self, surf):
        surf.set_clip(self._prev_clip)
        if self.content_h > self.rect.h:
            r = self.rect
            frac = r.h / self.content_h
            bh = max(30, int(r.h * frac))
            by = r.y + int((r.h - bh) * gfx.clamp(self.offset / max(1, self.max_off), 0, 1))
            gfx.fill_alpha(surf, (r.right - 9, by, 6, bh), (255, 255, 255, 110), 3)
