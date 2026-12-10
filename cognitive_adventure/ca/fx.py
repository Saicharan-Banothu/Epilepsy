"""Visual effects: particles, floating text, ring pulses, toasts, camera.

All effects respect the photosensitivity rules in config.py and the user's
"reduce motion" / particle-quality settings.
"""
import math
import random

import pygame

from . import gfx
from .config import W, H, SW, WHITE, GOLD, PANEL

QUALITY_MULT = {"low": 0.35, "medium": 0.7, "high": 1.0}


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "col", "size", "shape", "grav", "drag", "rot", "vrot",
                 "screen")

    def __init__(self):
        self.life = 0


class Particles:
    MAX = 420

    def __init__(self, settings):
        self.settings = settings
        self.items = []

    @property
    def mult(self):
        m = QUALITY_MULT.get(self.settings.get("particles", "high"), 1.0)
        if self.settings.get("reduce_motion"):
            m *= 0.4
        return m

    def clear(self):
        self.items.clear()

    def add(self, x, y, col, vx=0.0, vy=0.0, life=30, size=5, shape="dot", grav=0.15, drag=0.99, vrot=0.0,
            screen=False):
        if len(self.items) >= self.MAX:
            return
        p = Particle()
        p.x, p.y, p.vx, p.vy = x, y, vx, vy
        p.life = p.max_life = max(1, int(life))
        p.col, p.size, p.shape, p.grav, p.drag = col, size, shape, grav, drag
        p.rot, p.vrot, p.screen = random.uniform(0, 6.28), vrot, screen
        self.items.append(p)

    def _n(self, count):
        c = count * self.mult
        n = int(c)
        if random.random() < c - n:
            n += 1
        return n

    # ------------------------------------------------------------------ presets
    def burst(self, x, y, col, count=12, speed=3.5, shape="dot", size=(3, 7), life=(20, 40), grav=0.15, screen=False):
        for _ in range(self._n(count)):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(speed * 0.3, speed)
            self.add(x, y, col, math.cos(a) * sp, math.sin(a) * sp - 1, random.randint(*life), random.uniform(*size),
                     shape, grav, 0.97, screen=screen)

    def sparkle(self, x, y, col=GOLD, count=10, screen=False):
        for _ in range(self._n(count)):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(1, 4)
            self.add(x, y, col, math.cos(a) * sp, math.sin(a) * sp, random.randint(25, 45), random.uniform(6, 12),
                     "glow", 0.02, 0.94, screen=screen)
        for _ in range(self._n(count // 2)):
            a = random.uniform(0, 2 * math.pi)
            sp = random.uniform(2, 5)
            self.add(x, y, WHITE, math.cos(a) * sp, math.sin(a) * sp, random.randint(20, 35), random.uniform(5, 8),
                     "star", 0.05, 0.95, vrot=random.uniform(-0.2, 0.2), screen=screen)

    def confetti(self, x, y, count=40, screen=True, spread=6):
        cols = [(255, 120, 120), (100, 170, 255), (255, 210, 70), (120, 220, 140), (190, 130, 255), (255, 160, 200)]
        for _ in range(self._n(count)):
            self.add(x + random.uniform(-20, 20), y, random.choice(cols), random.uniform(-spread, spread),
                     random.uniform(-9, -3), random.randint(60, 110), random.uniform(5, 9), "confetti", 0.18, 0.985,
                     vrot=random.uniform(-0.25, 0.25), screen=screen)

    def rain_confetti(self, count=60):
        cols = [(255, 120, 120), (100, 170, 255), (255, 210, 70), (120, 220, 140), (190, 130, 255)]
        for _ in range(self._n(count)):
            self.add(random.uniform(0, W), random.uniform(-80, -10), random.choice(cols), random.uniform(-1, 1),
                     random.uniform(1.5, 4), random.randint(120, 200), random.uniform(5, 9), "confetti", 0.03, 0.995,
                     vrot=random.uniform(-0.2, 0.2), screen=True)

    def dust(self, x, y, count=6, col=(235, 235, 245), strength=1.0):
        for _ in range(self._n(count)):
            self.add(x + random.uniform(-14, 14), y, col, random.uniform(-2.5, 2.5) * strength,
                     random.uniform(-1.6, -0.3), random.randint(14, 26), random.uniform(3, 6), "soft", 0.02, 0.92)

    def trail(self, kind, x, y, vx):
        """Cosmetic trail emitted behind the player."""
        if random.random() > 0.55 * self.mult + 0.1:
            return
        jx, jy = random.uniform(-6, 6), random.uniform(-8, 8)
        if kind == "sparkle":
            self.add(x + jx, y + jy, (255, 236, 150), -vx * 0.1, random.uniform(-0.6, 0.2), 30, random.uniform(5, 9), "glow", 0)
        elif kind == "bubbles":
            self.add(x + jx, y + jy, (170, 220, 255), -vx * 0.1, random.uniform(-1.2, -0.4), 40, random.uniform(4, 8), "bubble", -0.01)
        elif kind == "hearts":
            self.add(x + jx, y + jy, (255, 130, 180), -vx * 0.1, random.uniform(-1, -0.3), 40, random.uniform(6, 9), "heart", -0.01)
        elif kind == "leaves":
            self.add(x + jx, y + jy, random.choice([(120, 200, 90), (230, 180, 60), (200, 120, 60)]), -vx * 0.15,
                     random.uniform(-0.5, 0.5), 50, random.uniform(5, 8), "leaf", 0.04, vrot=random.uniform(-0.15, 0.15))
        elif kind == "snow":
            self.add(x + jx, y + jy, (235, 245, 255), -vx * 0.1, random.uniform(-0.3, 0.5), 50, random.uniform(5, 8), "snowflake", 0.02, vrot=0.05)
        elif kind == "rainbow":
            hue = (pygame.time.get_ticks() * 0.0004) % 1.0
            c = pygame.Color(0)
            c.hsva = (hue * 360, 45, 100, 100)  # pastel - low saturation, no flashing
            self.add(x + jx * 0.5, y + jy * 0.6, (c.r, c.g, c.b), -vx * 0.05, 0, 34, random.uniform(6, 9), "soft", 0)
        elif kind == "stars":
            self.add(x + jx, y + jy, (255, 220, 120), -vx * 0.1, random.uniform(-0.5, 0.5), 36, random.uniform(5, 8), "star", 0.02, vrot=0.1)
        elif kind == "bolts":
            self.add(x + jx, y + jy, (255, 230, 120), -vx * 0.1, random.uniform(-0.6, 0.6), 24, random.uniform(4, 7), "glow", 0)

    # ------------------------------------------------------------------ update/draw
    def update(self):
        alive = []
        for p in self.items:
            p.vy += p.grav
            p.vx *= p.drag
            p.vy *= p.drag
            p.x += p.vx
            p.y += p.vy
            p.rot += p.vrot
            p.life -= 1
            if p.life > 0:
                alive.append(p)
        self.items = alive

    def draw(self, surf, cam_x=0, cam_y=0, screen_layer=False):
        from .zdraw import zd, IDENT
        D = IDENT if screen_layer else zd          # world particles follow the gameplay zoom
        zz = D.z
        sw = surf.get_width()
        for p in self.items:
            if p.screen != screen_layer:
                continue
            x = p.x if p.screen else p.x - cam_x
            y = p.y if p.screen else p.y - cam_y
            if x * zz < -40 or x * zz > sw + 40 or y * zz < -60 or y * zz > H + 40:
                continue
            k = p.life / p.max_life
            sh = p.shape
            if sh == "glow":
                # quantised radius/strength so glow sprites stay cached (regenerating them is slow on web)
                r = max(2, int(p.size * (0.5 + 0.5 * k) * 1.6) // 2 * 2)
                D.glow(surf, (x, y), r, p.col, round(k * 8) / 8)
            elif sh == "dot":
                r = p.size * k
                if r >= 0.8:
                    D.aacircle(surf, p.col, (x, y), max(1.0, r))
            elif sh == "soft":
                rz = max(2, int(p.size * (0.6 + 0.6 * (1 - k)) * zz) // 2 * 2)
                s = gfx.glow_sprite(rz, p.col, round(0.9 * k * 8) / 8)
                gfx.put(surf, s, (x * zz - rz, y * zz - rz))
            elif sh == "confetti":
                # a little paper strip that turns as it flutters down (smooth edges, gentle colours)
                turn = math.cos(p.rot * 1.7)
                hw, hh = p.size * 0.62, p.size * 0.34 * (0.2 + 0.8 * abs(turn))
                ca, sa = math.cos(p.rot), math.sin(p.rot)
                col = p.col if turn > 0 else gfx.darker(p.col, 0.82)
                if k < 0.25:
                    col = gfx.lerp_col(col, (60, 60, 90), 1 - k * 4)
                D.aapoly(surf, col, [(x + ca * dx - sa * dy, y + sa * dx + ca * dy)
                                     for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))])
            elif sh == "star":
                r = p.size * (0.4 + 0.6 * k)
                D.aapoly(surf, p.col, gfx.star_points(x, y, r, r * 0.45, 5, p.rot))
            elif sh == "heart":
                D.aapoly(surf, p.col, gfx.heart_points(x, y, p.size * 2 * (0.5 + 0.5 * k), 12))
            elif sh == "leaf":
                r = p.size
                pts = [(x + math.cos(p.rot) * r, y + math.sin(p.rot) * r),
                       (x + math.cos(p.rot + 1.9) * r * 0.45, y + math.sin(p.rot + 1.9) * r * 0.45),
                       (x - math.cos(p.rot) * r, y - math.sin(p.rot) * r),
                       (x + math.cos(p.rot - 1.9) * r * 0.45, y + math.sin(p.rot - 1.9) * r * 0.45)]
                D.aapoly(surf, p.col, pts)
            elif sh == "snowflake":
                r = p.size * (0.5 + 0.5 * k)
                for i in range(3):
                    a = p.rot + i * math.pi / 3
                    D.line(surf, p.col, (x - math.cos(a) * r, y - math.sin(a) * r),
                           (x + math.cos(a) * r, y + math.sin(a) * r), 2)
            elif sh == "bubble":
                r = max(2.0, p.size)
                D.aacircle(surf, p.col, (x, y), r, 2)
                D.aacircle(surf, WHITE, (x - r * 0.35, y - r * 0.35), max(1.0, r / 4))


class FloatText:
    def __init__(self, x, y, s, col, size=26, screen=False, icon=None):
        self.x, self.y, self.s, self.col, self.size = x, y, s, col, size
        self.t = 0
        self.life = 60
        self.screen = screen
        self.icon = icon

    def update(self):
        self.t += 1
        self.y -= 1.2 * max(0.15, 1 - self.t / self.life)
        return self.t < self.life

    def draw(self, surf, cam_x=0, cam_y=0):
        from .zdraw import zd
        x = self.x if self.screen else self.x - cam_x
        y = self.y if self.screen else self.y - cam_y
        k = self.t / self.life
        alpha = int(255 * (1 - max(0, (k - 0.6) / 0.4)))
        pop = gfx.ease_out_back(min(1, self.t / 10))
        sc = 0.6 + 0.4 * pop
        if not self.screen:                    # world text follows the gameplay zoom
            x, y, sc = x * zd.z, y * zd.z, sc * zd.z
        r = gfx.text_scaled(surf, self.s, self.size, self.col, (x + (12 if self.icon else 0), y), sc, alpha=alpha)
        if self.icon and alpha > 60:
            gfx.icon(surf, self.icon, (r.left - 14, r.centery), int(self.size * sc * 0.95))


class Ring:
    def __init__(self, x, y, col, max_r=70, life=24, width=4):
        self.x, self.y, self.col, self.max_r, self.life, self.t, self.width = x, y, col, max_r, life, 0, width

    def update(self):
        self.t += 1
        return self.t < self.life

    def draw(self, surf, cam_x=0, cam_y=0):
        k = self.t / self.life
        r = int(8 + (self.max_r - 8) * gfx.ease_out_cubic(k))
        a = int(200 * (1 - k))
        if r < 2 or a < 5:
            return
        from .zdraw import zd
        z = zd.z
        rz = int(r * z)
        s = pygame.Surface((rz * 2 + 8, rz * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.col, a), (rz + 4, rz + 4), rz, max(1, int(self.width * z * (1 - k * 0.6))))
        surf.blit(s, ((self.x - cam_x) * z - rz - 4, (self.y - cam_y) * z - rz - 4))


class Toasts:
    """Top-of-screen notifications (mission complete, achievement, level up...)."""

    def __init__(self, audio=None):
        self.queue = []
        self.audio = audio

    def push(self, title, subtitle="", icon="star", col=GOLD, sound="notify"):
        # merge duplicates that are still waiting
        for t in self.queue[1:]:
            if t["title"] == title and t["subtitle"] == subtitle:
                return
        self.queue.append({"title": title, "subtitle": subtitle, "icon": icon, "col": col, "t": 0, "sound": sound})

    def update(self):
        if not self.queue:
            return
        t = self.queue[0]
        if t["t"] == 0 and self.audio and t["sound"]:
            self.audio.play(t["sound"])
        t["t"] += 1
        if t["t"] > 200:
            self.queue.pop(0)

    def draw(self, surf, top=16):
        if not self.queue:
            return
        t = self.queue[0]
        k = t["t"]
        if k < 20:
            off = gfx.ease_out_back(k / 20)
        elif k > 180:
            off = 1 - gfx.ease_out_cubic((k - 180) / 20)
        else:
            off = 1
        w = min(W - 40, max(400, gfx.measure(t["title"], 30, "title") + 124, gfx.measure(t["subtitle"], 24, "bold") + 124))
        r = pygame.Rect(0, 0, w, 90)
        r.centerx = W // 2
        r.y = int(-104 + (104 + top) * off)
        gfx.panel(surf, r, PANEL, 24, t["col"], 3)
        gfx.aacircle(surf, gfx.darker(t["col"], 0.55), (r.x + 48, r.centery), 31)
        gfx.icon(surf, t["icon"], (r.x + 48, r.centery), 40, t["col"])
        if t["subtitle"]:
            gfx.text(surf, t["title"], gfx.fit_size(t["title"], 30, w - 112, "title"), WHITE, (r.x + 92, r.y + 12),
                     "topleft", "title")
            gfx.text(surf, t["subtitle"], gfx.fit_size(t["subtitle"], 24, w - 112, "bold"), (210, 216, 248),
                     (r.x + 92, r.y + 50), "topleft", "bold")
        else:
            gfx.text(surf, t["title"], 30, WHITE, (r.x + 92, r.centery), "midleft", "title")


class Camera:
    def __init__(self, settings, z=1.0):
        self.settings = settings
        self.x = self.y = 0.0
        self.shake_amt = 0.0
        self.ox = self.oy = 0.0
        self.look = 0.0
        self.z = z                     # gameplay zoom: the camera sees SW / z by H / z world pixels

    def snap(self, rect):
        self.x = rect.centerx - SW / self.z * 0.4
        self.y = rect.centery - H / self.z * 0.55

    def shake(self, amount):
        if self.settings.get("reduce_motion") or not self.settings.get("screen_shake", True):
            return
        self.shake_amt = max(self.shake_amt, min(amount, 10))  # capped: never violent

    def update(self, rect, facing, vx, min_y=-2000, max_y=400, max_x=None):
        target_look = 140 if facing > 0 else -60
        if abs(vx) < 0.5:
            target_look *= 0.5
        self.look += (target_look - self.look) * 0.04
        tx = rect.centerx - SW / self.z * 0.4 + self.look
        ty = rect.centery - H / self.z * 0.58
        self.x += (tx - self.x) * 0.12
        dy = ty - self.y
        if abs(dy) > 40:  # vertical dead-zone keeps the view calm
            self.y += (dy - math.copysign(40, dy)) * 0.1
        self.y = gfx.clamp(self.y, min_y, max_y)
        self.x = max(0.0, self.x)
        if max_x is not None:
            self.x = min(self.x, max_x)
        if self.shake_amt > 0.3:
            self.ox = random.uniform(-self.shake_amt, self.shake_amt)
            self.oy = random.uniform(-self.shake_amt, self.shake_amt)
            self.shake_amt *= 0.85
        else:
            self.shake_amt = self.ox = self.oy = 0.0

    @property
    def ix(self):
        return int(self.x + self.ox)

    @property
    def iy(self):
        return int(self.y + self.oy)
