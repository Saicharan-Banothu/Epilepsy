"""Calm Island: relaxing activities with no timers, no scores and nothing to get wrong.

    SandGarden     rake soothing patterns in sand around smooth stones (tactile, rhythmic)
    MandalaColours fill a symmetrical mandala with soft colours (focused, calming colouring)
    StarHarp       touch stars to play gentle pentatonic notes and draw constellations
    KoiPond        feed slow koi fish in a quiet pond; ripples spread where you tap
    CloudShapes    tap a cloud and watch it turn into an animal or a thing (imagination)
    HappyJar       drop a star into your jar for something that made you smile today (gratitude)

Safety: everything moves slowly, nothing flashes or flickers (WCAG 2.3.1), sounds are soft and
consonant. Spending a little while in any activity counts as a calm break for the game.
"""
import datetime
import math
import random

import pygame

from .. import gfx, host
from ..app import Scene
from ..art import things
from ..config import W, H, WHITE, INK, GOLD, GREEN, PURPLE
from ..exercises import scenery

HARP = [f"harp{i}" for i in range(12)]


def screen_of(surf):
    """(whole screen, x offset of the 1280-wide stage on it): wide phones show more than the stage."""
    r = gfx.root(surf)
    return r, (surf.get_abs_offset()[0] if r is not surf else 0)


class CalmActivity(Scene):
    music = "calm"
    cloud_ok = True
    kind = "calm"
    name = "Calm time"
    hint = ""
    MIN_S = 35                   # time that counts as a calm break

    def __init__(self, app):
        super().__init__(app)
        self.counted = False

    def enter(self):
        super().enter()
        if self.hint:
            host.speak(self.hint)

    def back(self):
        self.leave()

    def leave(self):
        if not self.counted and self.t >= self.MIN_S:
            self.counted = True
            from .wellness import _calm_done
            _calm_done(self.app, self.kind, self.name)
        from .wellness import CalmCornerScene
        self.app.switch(CalmCornerScene(self.app))

    def top(self, surf, dark=True):
        ui = self.app.ui
        if ui.button(surf, (14, 12, 170, 72), "Done", GREEN, icon="check", size=30, sound="back"):
            self.leave()
            return True
        col = WHITE
        gfx.title(surf, self.name, 46, (W // 2, 46), col)
        if self.hint:
            gfx.text(surf, self.hint, gfx.fit_size(self.hint, 26, W - 420, "bold"), (236, 242, 255) if dark else INK,
                     (W // 2, 98), "center", "bold", shadow=(0, 0, 0) if dark else None)
        return False

    def harp(self, i, vol=0.55):
        a = self.app.audio
        name = HARP[i % len(HARP)]
        if a.web or name in a.sfx:
            a.play(name, vol)
        else:                                          # sound files missing: the memory tones are pentatonic too
            a.play(f"mem{i % 6}", vol * 0.8)


# ============================================================================= Sand Garden
class SandGarden(CalmActivity):
    kind = "sand_garden"
    name = "Sand Garden"
    hint = "Draw slow lines in the sand. Breathe gently as you rake."

    def __init__(self, app):
        super().__init__(app)
        rng = random.Random(8)
        disp = pygame.display.get_surface()
        self.sw = max(W, disp.get_width() if disp is not None else W)
        self.ox = (self.sw - W) // 2            # the stage sits in the middle of the sand
        self.base = self._sand()
        self.canvas = self.base.copy()
        self.stones = []
        for _ in range(4):
            self._add_stone(rng)
        self.tines = 4
        self.last = None
        self.smooth_t = 0.0
        self.old = None
        self.swish_t = 0.0

    def _sand(self):
        sw = self.sw
        s = gfx.vgrad(sw, H, (238, 214, 168), (224, 196, 146)).copy()
        rng = random.Random(2)
        for _ in range(int(2600 * sw / W)):
            x, y = rng.randrange(sw), rng.randrange(H)
            c = rng.choice(((214, 186, 136), (246, 226, 186), (226, 200, 152)))
            s.set_at((x, y), c)
        for y in range(150, H, 18):                    # a calm, ready-raked start
            pygame.draw.line(s, (220, 192, 142), (40, y), (sw - 40, y), 2)
            pygame.draw.line(s, (246, 228, 190), (40, y + 3), (sw - 40, y + 3), 1)
        return s.convert() if pygame.display.get_surface() is not None else s

    def _add_stone(self, rng=None):
        rng = rng or random
        for _ in range(60):
            x, y = rng.randint(220, W - 200), rng.randint(220, H - 120)
            r = rng.randint(34, 58)
            if all(math.hypot(x - sx, y - sy) > r + sr + 70 for sx, sy, sr in self.stones):
                self.stones.append((x, y, r))
                return

    def _in_stone(self, x, y, pad=10):
        return any(math.hypot(x - sx, (y - sy) * 1.3) < sr + pad for sx, sy, sr in self.stones)

    def update(self):
        super().update()
        ui = self.app.ui
        self.swish_t = max(0.0, self.swish_t - 1 / 60)
        if self.smooth_t > 0:
            self.smooth_t -= 1 / 60
            return
        if ui.down and ui.pos and ui.pos[1] > 128 and not (ui.pos[0] > W - 850 and ui.pos[1] > H - 112):
            p = ui.pos
            if self.last is not None and math.hypot(p[0] - self.last[0], p[1] - self.last[1]) > 3:
                self._rake(self.last, p)
                if self.swish_t <= 0:
                    self.app.audio.play("rake", 0.5)
                    self.swish_t = 0.5
            self.last = p
        else:
            self.last = None

    def _rake(self, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d, dx / d
        gap = 13
        for i in range(self.tines):
            off = (i - (self.tines - 1) / 2) * gap
            p1 = (a[0] + nx * off, a[1] + ny * off)
            p2 = (b[0] + nx * off, b[1] + ny * off)
            if self._in_stone(*p1) or self._in_stone(*p2):
                continue
            o = self.ox                                # stage -> sand canvas coordinates
            q1, q2 = (p1[0] + o, p1[1]), (p2[0] + o, p2[1])
            pygame.draw.line(self.canvas, (204, 174, 124), q1, q2, 5)
            pygame.draw.circle(self.canvas, (204, 174, 124), (int(q2[0]), int(q2[1])), 2)
            pygame.draw.line(self.canvas, (250, 234, 198), (q1[0] + 1, q1[1] + 3), (q2[0] + 1, q2[1] + 3), 2)

    def smooth(self):
        self.old = self.canvas
        self.canvas = self.base.copy()
        self.smooth_t = 0.8
        self.app.audio.play("whoosh", 0.25)

    def draw(self, surf):
        ui = self.app.ui
        gfx.paint_full(surf, self.canvas)
        if self.smooth_t > 0 and self.old is not None:
            self.old.set_alpha(int(255 * self.smooth_t / 0.8))
            gfx.paint_full(surf, self.old)
            self.old.set_alpha(None)
        for x, y, r in self.stones:
            gfx.fill_alpha(surf, (x - r - 4, y + r * 0.45, 2 * r + 8, r * 0.5), (120, 96, 60, 70), int(r * 0.25))
            pygame.draw.ellipse(surf, (110, 112, 120), (x - r, y - r * 0.75, 2 * r, r * 1.5))
            pygame.draw.ellipse(surf, (150, 152, 160), (x - r + 6, y - r * 0.72, 2 * r - 16, r * 1.2))
            pygame.draw.ellipse(surf, (196, 198, 206), (x - r * 0.5, y - r * 0.55, r * 0.7, r * 0.35))
            for k in range(1, 3):                       # the sand ripples around a stone
                rr = pygame.Rect(0, 0, 2 * r + 30 * k, (r * 1.5) + 24 * k)
                rr.center = (x, y)
                pygame.draw.ellipse(surf, (210, 182, 132), rr, 3)
        scr, _ = screen_of(surf)
        gfx.fill_alpha(scr, (0, 0, scr.get_width(), 124), (60, 48, 30, 110))
        if self.top(surf):
            return
        if ui.button(surf, (W - 290, H - 98, 270, 80), "Smooth", (180, 140, 90), icon="refresh", size=30):
            self.smooth()
        if ui.button(surf, (W - 570, H - 98, 260, 80), f"Rake: {self.tines}", (150, 120, 80), icon="hand", size=30):
            self.tines = 3 if self.tines == 5 else self.tines + 1
        if len(self.stones) < 7 and ui.button(surf, (W - 830, H - 98, 240, 80), "Stone", (120, 120, 130), icon="plus",
                                               size=30):
            self._add_stone()


# ============================================================================= Mandala Colours
PALETTE = [(255, 170, 180), (255, 200, 140), (255, 230, 140), (180, 230, 160), (140, 210, 220), (150, 180, 250),
           (190, 160, 240), (240, 170, 230), (250, 250, 250), (120, 110, 170)]


class MandalaColours(CalmActivity):
    kind = "mandala"
    name = "Mandala Colours"
    hint = "Pick a colour, then tap the shapes. Take your time."

    def __init__(self, app):
        super().__init__(app)
        self.seed = 0
        self.mirror = True
        self.sel = 4
        self._build()

    def _build(self):
        rng = random.Random(self.seed * 13 + 5)
        cx, cy = W // 2 + 150, H // 2 + 46
        self.center = (cx, cy)
        n = rng.choice((6, 8, 10, 12))
        regions = []

        def circle(x, y, r, ring, steps=28):
            pts = [(x + math.cos(i * 2 * math.pi / steps) * r, y + math.sin(i * 2 * math.pi / steps) * r) for i in range(steps)]
            regions.append({"pts": pts, "ring": ring, "col": None, "from": None, "t": 1.0})

        def petal(a, r0, r1, wdt, ring):
            pts = []
            for i in range(17):
                k = i / 16
                rr = r0 + (r1 - r0) * k
                w = math.sin(k * math.pi) * wdt
                pts.append((cx + math.cos(a) * rr - math.sin(a) * w, cy + math.sin(a) * rr + math.cos(a) * w))
            for i in range(16, -1, -1):
                k = i / 16
                rr = r0 + (r1 - r0) * k
                w = math.sin(k * math.pi) * wdt
                pts.append((cx + math.cos(a) * rr + math.sin(a) * w, cy + math.sin(a) * rr - math.cos(a) * w))
            regions.append({"pts": pts, "ring": ring, "col": None, "from": None, "t": 1.0})

        def band(a0, a1, r0, r1, ring):
            pts = [(cx + math.cos(a0 + (a1 - a0) * i / 8) * r1, cy + math.sin(a0 + (a1 - a0) * i / 8) * r1) for i in range(9)]
            pts += [(cx + math.cos(a1 - (a1 - a0) * i / 8) * r0, cy + math.sin(a1 - (a1 - a0) * i / 8) * r0) for i in range(9)]
            regions.append({"pts": pts, "ring": ring, "col": None, "from": None, "t": 1.0})

        step = 2 * math.pi / n
        for i in range(2 * n):                                   # outer band
            band(i * step / 2, (i + 1) * step / 2, 250, 290, 0)
        for i in range(n):                                       # big petals
            petal(i * step + step / 2, 120, 250, 48 + rng.randint(-6, 8), 1)
        for i in range(n):                                       # dots between petals
            a = i * step
            circle(cx + math.cos(a) * 205, cy + math.sin(a) * 205, 20 + rng.randint(-3, 4), 2)
        for i in range(n):                                       # inner petals
            petal(i * step, 46, 132, 30, 3)
        circle(cx, cy, 44, 4, 32)
        circle(cx, cy, 20, 5, 24)
        self.regions = regions

    @staticmethod
    def swatch(i):
        return 64 + (i % 2) * 92, 158 + (i // 2) * 80

    def _hit(self, pos):
        for reg in reversed(self.regions):
            if _point_in_poly(pos[0], pos[1], reg["pts"]):
                return reg
        return None

    def _fill(self, reg):
        col = PALETTE[self.sel]
        targets = [r for r in self.regions if r["ring"] == reg["ring"]] if self.mirror else [reg]
        for r in targets:
            r["from"] = r["col"] or (250, 248, 240)
            r["col"] = col
            r["t"] = 0.0
        self.harp(3 + reg["ring"], 0.4)
        if all(r["col"] for r in self.regions):
            self.app.overlay_fx.sparkle(*self.center, GOLD, 14, screen=True)
            host.speak("Beautiful!")

    def update(self):
        super().update()
        for r in self.regions:
            if r["t"] < 1.0:
                r["t"] = min(1.0, r["t"] + 1 / 18)

    def draw(self, surf):
        ui = self.app.ui
        gfx.paint_full(surf, gfx.vgrad(gfx.root(surf).get_width(), H, (54, 46, 104), (98, 76, 150)))
        cx, cy = self.center
        gfx.aacircle(surf, (70, 62, 120), (cx, cy), 300)
        for r in self.regions:
            base = r["col"] or (250, 248, 240)
            col = gfx.lerp_col(r["from"] or base, base, gfx.ease_in_out(r["t"])) if r["from"] else base
            pygame.draw.polygon(surf, col, r["pts"])
            pygame.draw.aalines(surf, (90, 80, 130), True, r["pts"])
        if self.top(surf):
            return
        # palette
        for i, col in enumerate(PALETTE):
            x, y = self.swatch(i)
            sel = i == self.sel
            if sel:
                gfx.aacircle(surf, WHITE, (x, y), 40)
            gfx.aacircle(surf, (40, 34, 70), (x, y), 35)
            gfx.aacircle(surf, col, (x, y), 32)
            if ui.clicked(pygame.Rect(x - 41, y - 41, 82, 82)):
                self.sel = i
                self.app.audio.play("pop", 0.5)
        if ui.button(surf, (20, H - 172, 210, 74), "Mirror" if self.mirror else "One", (120, 100, 190),
                     icon="swap", size=28):
            self.mirror = not self.mirror
        if ui.button(surf, (20, H - 90, 210, 74), "New", (160, 110, 200), icon="refresh", size=30):
            self.seed += 1
            self._build()
        if ui.clicked(pygame.Rect(cx - 300, cy - 300, 600, 600)):
            reg = self._hit(ui.click_pos)
            if reg:
                self._fill(reg)


def _point_in_poly(x, y, pts):
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


# ============================================================================= Star Harp
class StarHarp(CalmActivity):
    kind = "star_harp"
    name = "Star Harp"
    hint = "Touch the stars to play music. Every note sounds lovely together."

    SONG = [4, 5, 7, 5, 4, 2, 4, 1, 2, 4, 5, 4]

    def __init__(self, app):
        super().__init__(app)
        rng = random.Random(3)
        self.stars = []
        for i in range(12):
            x = 130 + i * (W - 260) / 11
            y = 470 - 220 * math.sin(i / 11 * math.pi) + rng.randint(-40, 40)
            self.stars.append({"x": x, "y": y, "glow": 0.0, "note": 0})
        order = sorted(range(12), key=lambda k: -self.stars[k]["y"])  # higher on screen = higher note
        for rank, k in enumerate(order):
            self.stars[k]["note"] = rank
        self.trail = []                  # [(star index, time)]
        self.touch_t = {}
        self.song_i = None
        self.song_t = 0.0
        self.bg_stars = [(rng.randrange(-260, W + 260), rng.randrange(120, H - 120), rng.choice((1, 1.5, 2)))
                         for _ in range(190)]

    def _ring(self, k):
        s = self.stars[k]
        s["glow"] = 1.0
        self.harp(s["note"])
        self.trail.append((k, self.t))
        self.trail = self.trail[-10:]

    def update(self):
        super().update()
        ui = self.app.ui
        for s in self.stars:
            s["glow"] = max(0.0, s["glow"] - 1 / 90)
        if ui.down and ui.pos:
            for k, s in enumerate(self.stars):
                if math.hypot(ui.pos[0] - s["x"], ui.pos[1] - s["y"]) < 54 and self.t - self.touch_t.get(k, -9) > 0.35:
                    self.touch_t[k] = self.t
                    self._ring(k)
        if self.song_i is not None:
            self.song_t += 1 / 60
            if self.song_t >= 0.55:
                self.song_t = 0.0
                if self.song_i >= len(self.SONG):
                    self.song_i = None
                else:
                    note = self.SONG[self.song_i]
                    k = next((j for j, s in enumerate(self.stars) if s["note"] == note), 0)
                    self._ring(k)
                    self.song_i += 1

    def draw(self, surf):
        ui = self.app.ui
        gfx.paint_full(surf, scenery.gradient_scene(("harp",), (10, 12, 40), (44, 34, 96)))
        scr, ox = screen_of(surf)
        for x, y, r in self.bg_stars:
            tw = 0.75 + 0.25 * math.sin(self.t * 0.6 + x)
            gfx.aacircle(scr, tuple(int(c * tw) for c in (230, 230, 255)), (x + ox, y), r)
        # constellation lines (fade slowly)
        for (a, ta), (b, tb) in zip(self.trail, self.trail[1:]):
            age = self.t - tb
            if age < 6:
                k = 1 - age / 6
                col = tuple(int(c * k + 34 * (1 - k)) for c in (190, 200, 255))
                sa, sb = self.stars[a], self.stars[b]
                p1, p2 = (sa["x"], sa["y"]), (sb["x"], sb["y"])
                pygame.draw.line(surf, tuple(int(c * 0.6) for c in col), p1, p2, 4)
                pygame.draw.aaline(surf, col, p1, p2)
        for s in self.stars:
            g = s["glow"]
            if g > 0:
                gfx.glow(surf, (s["x"], s["y"]), int(50 + 50 * g), (120, 110, 60), 0.6 * g)
            r = 24 + 10 * g + 2 * math.sin(self.t * 0.8 + s["x"])
            gfx.aapoly(surf, (255, 236, 160) if g > 0.05 else (240, 232, 200), gfx.star_points(s["x"], s["y"], r, r * 0.46))
        if self.top(surf):
            return
        if ui.button(surf, (W - 300, H - 100, 280, 80), "Play a song", PURPLE, icon="music", size=30,
                     enabled=self.song_i is None):
            self.song_i, self.song_t = 0, 0.4


# ============================================================================= Koi Pond
KOI = [((250, 140, 60), (250, 250, 250)), ((250, 250, 250), (240, 90, 70)), ((250, 200, 70), (250, 240, 200)),
       ((240, 110, 80), (40, 40, 50)), ((250, 250, 250), (250, 160, 60)), ((255, 180, 90), (255, 240, 220))]


def koi_sprite(body, spots, size):
    def paint(s, k):
        w, h = s.get_width(), s.get_height()
        cy = h / 2
        pts = [(w * 0.08, cy), (w * 0.3, cy - h * 0.32), (w * 0.62, cy - h * 0.22), (w * 0.8, cy - h * 0.06),
               (w * 0.8, cy + h * 0.06), (w * 0.62, cy + h * 0.22), (w * 0.3, cy + h * 0.32)]
        pygame.draw.polygon(s, body, pts)
        pygame.draw.polygon(s, body, [(w * 0.78, cy), (w * 0.99, cy - h * 0.34), (w * 0.93, cy), (w * 0.99, cy + h * 0.34)])
        for fx, fy, r in ((0.35, -0.05, 0.13), (0.55, 0.05, 0.1), (0.24, 0.08, 0.08)):
            pygame.draw.circle(s, spots, (w * fx, cy + h * fy), h * r)
        pygame.draw.polygon(s, gfx.darker(body, 0.85), [(w * 0.36, cy - h * 0.28), (w * 0.5, cy - h * 0.5), (w * 0.48, cy - h * 0.2)])
        pygame.draw.polygon(s, gfx.darker(body, 0.85), [(w * 0.36, cy + h * 0.28), (w * 0.5, cy + h * 0.5), (w * 0.48, cy + h * 0.2)])
        pygame.draw.circle(s, (30, 30, 40), (w * 0.15, cy - h * 0.1), h * 0.05)
    return gfx.ss_sprite(("koi", body, spots, size), size, size // 2, paint)


def lily_pad(r):
    def paint(s, k):
        w, h = s.get_size()
        pygame.draw.ellipse(s, (34, 96, 62), (0, h * 0.08, w, h * 0.92))
        pygame.draw.ellipse(s, (60, 140, 84), (0, 0, w, h * 0.9))
        pygame.draw.ellipse(s, (90, 170, 104), (w * 0.18, h * 0.12, w * 0.4, h * 0.3))
        pygame.draw.polygon(s, (0, 0, 0, 0), [(w / 2, h * 0.45), (w * 1.02, h * 0.18), (w * 1.02, h * 0.6)])
        for a in (-0.9, -0.3, 0.3, 0.9, 1.6, 2.4, 3.1, 3.9):
            pygame.draw.line(s, (48, 120, 72), (w / 2, h * 0.45), (w / 2 + math.cos(a) * w * 0.42, h * 0.45 + math.sin(a) * h * 0.38),
                             max(1, int(k)))
    return gfx.ss_sprite(("lily", r), 2 * r, int(r * 1.4), paint)


class KoiPond(CalmActivity):
    kind = "koi_pond"
    name = "Koi Pond"
    hint = "Tap the water to feed the fish. Watch them glide."

    def __init__(self, app):
        super().__init__(app)
        rng = random.Random(6)
        self.pond = pygame.Rect(40, 130, W - 80, H - 160)
        self.fish = []
        for i, (b, sp) in enumerate(KOI):
            x, y = rng.randint(self.pond.x + 100, self.pond.right - 100), rng.randint(self.pond.y + 80, self.pond.bottom - 80)
            self.fish.append({"x": x, "y": y, "vx": rng.uniform(-1, 1), "vy": rng.uniform(-0.5, 0.5), "tx": x, "ty": y,
                              "body": b, "spots": sp, "ph": rng.uniform(0, 6), "size": rng.choice((120, 130, 140))})
        self.food = []
        self.ripples = []
        self.pads = [(rng.randint(self.pond.x + 60, self.pond.right - 60), rng.randint(self.pond.y + 60, self.pond.bottom - 60),
                      rng.randint(34, 52)) for _ in range(7)]
        self.rng = rng
        p = self.pond
        water = pygame.Surface(p.size, pygame.SRCALPHA)
        pygame.draw.rect(water, (255, 255, 255, 255), water.get_rect(), border_radius=110)
        water.blit(gfx.vgrad(p.w, p.h, (40, 120, 140), (24, 80, 110)), (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        for _ in range(26):                                         # soft light on the water
            x, y = rng.randrange(p.w), rng.randrange(p.h)
            pygame.draw.ellipse(water, (70, 150, 170, 255), (x, y, rng.randint(40, 120), rng.randint(6, 12)))
        mask = pygame.Surface(p.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=110)
        water.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self.water = water

    def update(self):
        super().update()
        ui = self.app.ui
        if ui.pressed and ui.press_pos and self.pond.collidepoint(ui.press_pos) and ui.press_pos[1] > 128:
            x, y = ui.press_pos
            self.ripples.append([x, y, 0.0])
            for _ in range(3):
                self.food.append([x + self.rng.randint(-26, 26), y + self.rng.randint(-20, 20), 0.0])
            self.app.audio.play("drop", 0.45)
        for r in self.ripples:
            r[2] += 1 / 60
        self.ripples = [r for r in self.ripples if r[2] < 2.5]
        for f in self.food:
            f[2] += 1 / 60
        for fish in self.fish:
            target = None
            if self.food:
                target = min(self.food, key=lambda f: math.hypot(f[0] - fish["x"], f[1] - fish["y"]))
                if math.hypot(target[0] - fish["x"], target[1] - fish["y"]) > 420:
                    target = None
            if target is not None:
                tx, ty, speed = target[0], target[1], 2.2
            else:
                if math.hypot(fish["tx"] - fish["x"], fish["ty"] - fish["y"]) < 30 or self.rng.random() < 0.004:
                    fish["tx"] = self.rng.randint(self.pond.x + 80, self.pond.right - 80)
                    fish["ty"] = self.rng.randint(self.pond.y + 70, self.pond.bottom - 60)
                tx, ty, speed = fish["tx"], fish["ty"], 1.0
            dx, dy = tx - fish["x"], ty - fish["y"]
            d = math.hypot(dx, dy) or 1
            fish["vx"] += dx / d * 0.05
            fish["vy"] += dy / d * 0.05
            v = math.hypot(fish["vx"], fish["vy"])
            if v > speed:
                fish["vx"], fish["vy"] = fish["vx"] / v * speed, fish["vy"] / v * speed
            fish["x"] += fish["vx"]
            fish["y"] += fish["vy"]
            fish["ph"] += 0.08 + v * 0.05
            if target is not None and d < 22:
                self.food.remove(target)
                self.ripples.append([fish["x"], fish["y"], 1.2])
                self.app.audio.play("pop", 0.3)

    def draw(self, surf):
        gfx.paint_full(surf, scenery.gradient_scene(("pondbg",), (70, 130, 90), (50, 110, 80)))
        p = self.pond
        pygame.draw.rect(surf, (132, 122, 104), p.inflate(30, 30).move(0, 6), border_radius=124)
        pygame.draw.rect(surf, (168, 158, 136), p.inflate(30, 30), border_radius=124)
        surf.blit(self.water, p.topleft)
        for x, y, r in self.pads:
            pad = lily_pad(r)
            surf.blit(pad, pad.get_rect(center=(x, y)))
        for x, y, t in self.ripples:
            for k in range(2):
                rr = 12 + (t - k * 0.35) * 70
                if rr > 8:
                    a = max(0.0, 1 - t / 2.5)
                    pygame.draw.ellipse(surf, (int(60 + 120 * a), int(140 + 90 * a), int(160 + 80 * a)),
                                        (x - rr, y - rr * 0.6, 2 * rr, rr * 1.2), 2)
        for x, y, t in self.food:
            gfx.aacircle(surf, (230, 190, 110), (x, y), 6)
        for fish in self.fish:
            spr = koi_sprite(fish["body"], fish["spots"], fish["size"])
            ang = math.degrees(math.atan2(-fish["vy"], fish["vx"])) + 180
            wig = math.sin(fish["ph"]) * 6
            img = pygame.transform.rotozoom(spr, ang + wig, 1.0)    # filtered rotation: smooth edges
            sh = img.copy()
            sh.fill((0, 30, 50, 70), special_flags=pygame.BLEND_RGBA_MIN)
            surf.blit(sh, sh.get_rect(center=(int(fish["x"]) + 8, int(fish["y"]) + 12)))
            surf.blit(img, img.get_rect(center=(int(fish["x"]), int(fish["y"]))))
        self.top(surf)


# ============================================================================= Cloud Shapes
SHAPES = [("critter", "elephant", "an elephant"), ("critter", "giraffe", "a giraffe"), ("critter", "penguin", "a penguin"),
          ("critter", "kiwi", "a kiwi bird"), ("critter", "frog", "a frog"), ("critter", "panda", "a panda"),
          ("critter", "llama", "a llama"), ("critter", "camel", "a camel"), ("thing", "fish", "a fish"),
          ("thing", "teddy", "a teddy bear"), ("thing", "kite", "a kite"), ("thing", "umbrella", "an umbrella"),
          ("thing", "flower", "a flower"), ("thing", "star", "a star"), ("thing", "icecream", "an ice cream")]


def _cloud_sprite(seed, w):
    def paint(s, k):
        rng = random.Random(seed)
        ww, hh = s.get_width(), s.get_height()
        puffs = [(rng.uniform(0.25, 0.75) * ww, rng.uniform(0.42, 0.6) * hh, rng.uniform(0.15, 0.25) * ww) for _ in range(9)]
        for x, y, r in puffs:                                       # soft blue-grey underside first
            pygame.draw.circle(s, (214, 228, 246, 255), (x, y + hh * 0.05), r)
        pygame.draw.ellipse(s, (214, 228, 246, 255), (ww * 0.12, hh * 0.55, ww * 0.76, hh * 0.3))
        for x, y, r in puffs:
            pygame.draw.circle(s, (255, 255, 255, 255), (x, y), r * 0.94)
        pygame.draw.ellipse(s, (255, 255, 255, 255), (ww * 0.14, hh * 0.5, ww * 0.72, hh * 0.28))
    return gfx.ss_sprite(("cloud", seed, w), w, int(w * 0.62), paint, ss=2)


def _shape_cloud(kind, key, size):
    ck = ("shapecloud", kind, key, size)
    s = scenery._spr.hit(ck)
    if s is None:
        src = scenery.critter(key, size) if kind == "critter" else things.sprite(key, size)
        sil = src.copy()
        sil.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
        shade = src.copy()
        shade.fill((214, 228, 246, 0), special_flags=pygame.BLEND_RGBA_MAX)
        shade.fill((214, 228, 246, 255), special_flags=pygame.BLEND_RGBA_MIN)
        w, h = sil.get_size()
        pad = size // 5
        d = max(2, size // 28)                                      # puff the outline out a little
        big = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
        for ox, oy in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d), (d, d), (-d, d), (d, -d), (-d, -d)):
            big.blit(shade, (pad + ox, pad + oy + d))
        for ox, oy in ((0, 0), (d, 0), (-d, 0), (0, d), (0, -d)):
            big.blit(sil, (pad + ox, pad + oy))
        small = pygame.transform.smoothscale(big, (max(1, big.get_width() // 5), max(1, big.get_height() // 5)))
        soft = pygame.transform.smoothscale(small, big.get_size())
        soft.blit(big, (0, 0))
        s = soft
        scenery._spr.keep(ck, s)
    return s


class CloudShapes(CalmActivity):
    kind = "cloud_shapes"
    name = "Cloud Shapes"
    hint = "What can you see in the clouds? Tap one and watch."

    def __init__(self, app):
        super().__init__(app)
        self.rng = random.Random()
        disp = pygame.display.get_surface()
        self.ox = max(0, ((disp.get_width() if disp is not None else W) - W) // 2)   # wide-screen margin
        self.clouds = []
        for i in range(5):
            self.clouds.append(self._new_cloud(x=self.rng.randint(-self.ox, W + self.ox)))
        self.msg = None

    def _new_cloud(self, x=None):
        w = self.rng.randint(240, 340)
        return {"x": -self.ox - w if x is None else x, "y": self.rng.randint(170, 470), "w": w,
                "seed": self.rng.randint(0, 9999), "v": self.rng.uniform(0.22, 0.45), "shape": None, "k": 0.0,
                "hold": 0.0}

    def update(self):
        super().update()
        ui = self.app.ui
        speed = 0.5 if self.app.settings.get("reduce_motion") else 1.0
        for c in self.clouds:
            c["x"] += c["v"] * speed * (0.3 if c["shape"] else 1.0)
            if c["shape"]:
                if c["hold"] > 0:
                    c["k"] = min(1.0, c["k"] + 1 / 75)
                    if c["k"] >= 1.0:
                        c["hold"] -= 1 / 60
                else:
                    c["k"] = max(0.0, c["k"] - 1 / 90)
                    if c["k"] <= 0:
                        c["shape"] = None
        self.clouds = [c for c in self.clouds if c["x"] < W + self.ox + 360]
        while len(self.clouds) < 5:
            self.clouds.append(self._new_cloud())
        if ui.pressed and ui.press_pos:
            for c in sorted(self.clouds, key=lambda c: -c["y"]):
                r = pygame.Rect(c["x"] - c["w"] / 2, c["y"] - c["w"] * 0.3, c["w"], c["w"] * 0.6)
                if r.collidepoint(ui.press_pos) and not c["shape"]:
                    c["shape"] = self.rng.choice(SHAPES)
                    c["hold"] = 4.0
                    self.msg = (f"It looks like {c['shape'][2]}!", self.t)
                    host.speak(self.msg[0])
                    self.harp(self.rng.randrange(12), 0.4)
                    break

    def draw(self, surf):
        def deco(s):
            w, h = s.get_size()
            gfx.glow(s, (w * 0.85, 150), 160, (255, 230, 170), 0.7)
            gfx.aacircle(s, (255, 244, 200), (w * 0.85, 150), 54)
            for x in range(-60, w + 60, 140):
                gfx.aacircle(s, (130, 196, 120), (x, h + 40), 150)
        gfx.paint_full(surf, scenery.gradient_scene(("cloudsky",), (110, 180, 250), (200, 232, 255), deco))
        scr, ox = screen_of(surf)
        for c in self.clouds:
            spr = _cloud_sprite(c["seed"], c["w"])
            k = c["k"]
            at = (int(c["x"]) + ox, int(c["y"]))
            if k < 1.0:
                img = spr
                if k > 0:
                    img = spr.copy()
                    img.set_alpha(int(255 * (1 - k)))
                scr.blit(img, img.get_rect(center=at))
            if c["shape"] and k > 0:
                sh = _shape_cloud(c["shape"][0], c["shape"][1], int(c["w"] * 0.85))
                img = sh.copy()
                img.set_alpha(int(240 * k))
                scr.blit(img, img.get_rect(center=at))
        if self.msg and self.t - self.msg[1] < 4.5:
            gfx.text(surf, self.msg[0], 40, WHITE, (W // 2, H - 70), "center", "title", shadow=(60, 90, 140), outline=3)
        self.top(surf)


# ============================================================================= Happy Jar
HAPPY = [("sun", "A sunny day"), ("cake", "Yummy food"), ("ball", "Playing"), ("flower", "Nature"),
         ("book", "Learning"), ("drum", "Music"), ("teddy", "A cuddle"), ("rainbow", "Something kind")]


class HappyJar(CalmActivity):
    kind = "happy_jar"
    name = "Happy Jar"
    hint = "What made you smile today? Tap it to add a star to your jar."
    MIN_S = 20

    def __init__(self, app):
        super().__init__(app)
        self.store = app.save.setdefault("calm", {}).setdefault("jar", [])
        self.fly = None
        self.msg = None

    def today_n(self):
        today = datetime.date.today().isoformat()
        return sum(1 for e in self.store if e.get("date") == today)

    def _add(self, name, rect):
        if self.today_n() >= 3:
            self.msg = ("Your jar is glowing! Come back tomorrow for more.", self.t)
            return
        self.store.append({"date": datetime.date.today().isoformat(), "thing": name})
        del self.store[:-200]
        self.app.mark_dirty()
        self.fly = [name, rect.centerx, rect.centery, 0.0]
        self.harp(len(self.store) % 12, 0.5)
        self.msg = ("That's a lovely happy thought!", self.t)
        host.speak(self.msg[0])
        if not self.counted:
            from .wellness import _calm_done
            self.counted = True
            _calm_done(self.app, self.kind, "Happy thought saved")

    def update(self):
        super().update()
        if self.fly:
            self.fly[3] += 1 / 60
            if self.fly[3] > 1.0:
                self.fly = None
                self.app.overlay_fx.sparkle(330, 560, GOLD, 10, screen=True)
                self.app.audio.play("chime", 0.6)

    def _jar_slot(self, i):
        rng = random.Random(i * 7 + 1)
        row = i // 6
        x = 330 + (i % 6 - 2.5) * 34 + rng.uniform(-6, 6)
        y = 600 - row * 30 + rng.uniform(-4, 4)
        return x, y

    def draw(self, surf):
        ui = self.app.ui
        gfx.paint_full(surf, scenery.gradient_scene(("jarbg",), (90, 70, 150), (170, 120, 190)))
        # the jar
        jar = pygame.Rect(170, 230, 320, 420)
        gfx.fill_alpha(surf, jar, (230, 240, 255, 60), 70)
        pygame.draw.rect(surf, (230, 240, 255), jar, 4, border_radius=70)
        pygame.draw.rect(surf, (180, 120, 80), (jar.x + 30, jar.y - 40, jar.w - 60, 46), border_radius=14)
        pygame.draw.rect(surf, (210, 150, 100), (jar.x + 30, jar.y - 40, jar.w - 60, 14), border_radius=8)
        n = len(self.store)
        for i in range(min(n, 66)):
            x, y = self._jar_slot(i)
            gfx.aapoly(surf, (255, 214, 92), gfx.star_points(x, y, 17, 8))
        if n:
            gfx.glow(surf, (jar.centerx, jar.bottom - 80), 150, (120, 100, 40), min(0.8, 0.2 + n / 40))
        pygame.draw.line(surf, (255, 255, 255), (jar.x + 30, jar.y + 60), (jar.x + 30, jar.bottom - 70), 6)
        gfx.text(surf, f"{n} happy star{'s' if n != 1 else ''}", 34, WHITE, (jar.centerx, jar.bottom + 36), "center", "title",
                 shadow=(60, 40, 90))
        # choices
        for i, (name, lab) in enumerate(HAPPY):
            r = pygame.Rect(560 + (i % 4) * 172, 200 + (i // 4) * 220, 158, 200)
            held = ui.held(r)
            rr = r.move(0, 4 if held else 0)
            gfx.panel(surf, rr, (255, 255, 255), 26, (250, 200, 120), 4)
            things.draw(surf, name, (rr.centerx, rr.y + 78), 110)
            gfx.text(surf, lab, gfx.fit_size(lab, 26, rr.w - 16, "title"), INK, (rr.centerx, rr.bottom - 30), "center", "title")
            if ui.clicked(r):
                self._add(name, r)
        if self.fly:
            name, x, y, t = self.fly
            k = gfx.ease_in_out(min(1.0, t))
            tx, ty = self._jar_slot(len(self.store) - 1)
            px, py = x + (tx - x) * k, y + (ty - y) * k - math.sin(k * math.pi) * 120
            things.draw(surf, name, (px, py), int(110 - 70 * k))
        if self.msg and self.t - self.msg[1] < 3.5:
            gfx.text(surf, self.msg[0], gfx.fit_size(self.msg[0], 32, 690, "title"), WHITE, (896, 664), "center", "title",
                     shadow=(60, 40, 90), outline=2)
        self.top(surf)
