"""Zoomed drawing for the game world (bigger view on phones, still crisp).

The world code computes screen positions at 1x as (world position - camera). `zd` takes those
same coordinates and scales every position and size by the current zoom before drawing, which is
exactly a camera zoom about the screen's top-left corner. Shapes are drawn at their final size
(no stretched pixels); finished sprites are scaled once and cached.

    zd.z = 1.45          # set by the play scene while it draws the world, reset to 1 afterwards
    zd.rect(surf, col, (x, y, w, h), border_radius=8)
"""
import pygame

from . import gfx
from .config import SW, H, INK, WHITE


class ZDraw:
    def __init__(self, z=1.0):
        self.z = z
        self._cache = gfx._LRU(240)
        self._ids = {}

    # ------------------------------------------------------------------ helpers
    @property
    def view_w(self):
        """Visible width in 1x world units."""
        return SW / self.z

    @property
    def view_h(self):
        return H / self.z

    def off(self, x, y, w, h, margin=80):
        """True when the 1x box (x, y, w, h) is completely outside the zoomed screen."""
        z = self.z
        return x * z > SW + margin or (x + w) * z < -margin or y * z > H + margin or (y + h) * z < -margin

    def p(self, pt):
        z = self.z
        return (pt[0] * z, pt[1] * z)

    def rr(self, rect):
        z = self.z
        if isinstance(rect, pygame.Rect):
            x, y, w, h = rect.x, rect.y, rect.w, rect.h
        else:
            x, y, w, h = rect
        return pygame.Rect(round(x * z), round(y * z), max(1, round(w * z)), max(1, round(h * z)))

    def w(self, width):
        return max(1, int(round(width * self.z))) if width else 0

    # ------------------------------------------------------------------ primitives
    def rect(self, surf, col, rect, width=0, border_radius=0, **corners):
        if self.z == 1.0:
            return pygame.draw.rect(surf, col, rect, width, border_radius, **corners)
        z = self.z
        kw = {k: int(round(v * z)) for k, v in corners.items()}
        return pygame.draw.rect(surf, col, self.rr(rect), self.w(width), int(round(border_radius * z)), **kw)

    def circle(self, surf, col, center, radius, width=0):
        if self.z == 1.0:
            return pygame.draw.circle(surf, col, (int(center[0]), int(center[1])), max(1, int(radius)), int(width))
        c = self.p(center)
        return pygame.draw.circle(surf, col, (int(c[0]), int(c[1])), max(1, int(round(radius * self.z))), self.w(width))

    def aacircle(self, surf, col, center, radius, width=0):
        gfx.aacircle(surf, col, self.p(center), radius * self.z, self.w(width))

    def ellipse(self, surf, col, rect, width=0):
        if self.z == 1.0:
            return pygame.draw.ellipse(surf, col, rect, width)
        return pygame.draw.ellipse(surf, col, self.rr(rect), self.w(width))

    def polygon(self, surf, col, pts, width=0):
        if self.z == 1.0:
            return pygame.draw.polygon(surf, col, pts, width)
        z = self.z
        return pygame.draw.polygon(surf, col, [(x * z, y * z) for x, y in pts], self.w(width))

    def aapoly(self, surf, col, pts):
        """Filled polygon with smooth (anti-aliased) edges."""
        z = self.z
        gfx.aapoly(surf, col, pts if z == 1.0 else [(x * z, y * z) for x, y in pts])

    def line(self, surf, col, a, b, width=1):
        if self.z == 1.0:
            return pygame.draw.line(surf, col, a, b, width)
        return pygame.draw.line(surf, col, self.p(a), self.p(b), self.w(width))

    def lines(self, surf, col, closed, pts, width=1):
        if self.z == 1.0:
            return pygame.draw.lines(surf, col, closed, pts, width)
        z = self.z
        return pygame.draw.lines(surf, col, closed, [(x * z, y * z) for x, y in pts], self.w(width))

    def arc(self, surf, col, rect, a0, a1, width=1):
        if self.z == 1.0:
            return pygame.draw.arc(surf, col, rect, a0, a1, width)
        return pygame.draw.arc(surf, col, self.rr(rect), a0, a1, self.w(width))

    # ------------------------------------------------------------------ sprites & text
    def ss_blit(self, surf, key, w, h, painter, pos, ss=3, alpha=255):
        """A supersampled sprite painted directly at the zoomed size: smooth edges at any zoom.
        painter(surface, k) draws in 1x units multiplied by k. Cached per key and zoom."""
        z = self.z
        img = gfx.ss_sprite((key, round(z, 3)), w * z, h * z, lambda s, k: painter(s, k * z), ss)
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        return surf.blit(img, (round(pos[0] * z), round(pos[1] * z)))

    def scaled(self, img, key=None):
        """img scaled by the zoom (smooth). Cached under key, or by identity when no key is given."""
        z = self.z
        if z == 1.0:
            return img
        if key is not None:
            k = (key, z)
            s = self._cache.hit(k)
            if s is None:
                s = self._scale(img)
                self._cache.keep(k, s)
            return s
        ent = self._ids.get(id(img))
        if ent is not None and ent[0] is img and ent[1] == z:
            return ent[2]
        s = self._scale(img)
        if len(self._ids) > 120:
            self._ids.clear()
        self._ids[id(img)] = (img, z, s)
        return s

    def _scale(self, img):
        w, h = img.get_size()
        size = (max(1, round(w * self.z)), max(1, round(h * self.z)))
        if img.get_colorkey() is not None and not img.get_flags() & pygame.SRCALPHA                 and pygame.display.get_surface() is not None:
            img = img.convert_alpha()            # keyed pixels become transparent: no coloured fringes
        return pygame.transform.smoothscale(img, size)

    def blit(self, surf, img, pos, key=None, alpha=255, special_flags=0):
        if self.z == 1.0 and alpha >= 255:
            return surf.blit(img, pos, None, special_flags)
        s = self.scaled(img, key)
        if alpha < 255:
            s = s.copy()
            s.set_alpha(alpha)
        return surf.blit(s, (round(pos[0] * self.z), round(pos[1] * self.z)), None, special_flags)

    def text(self, surf, s, size, color, pos, anchor="center", kind="body", shadow=None, outline=0, outline_col=INK,
             alpha=255):
        z = self.z
        return gfx.text(surf, s, max(8, int(round(size * z))), color, self.p(pos), anchor, kind, shadow,
                        int(round(outline * z)) if outline else 0, outline_col, alpha)

    def icon(self, surf, name, center, size, color=WHITE, color2=None):
        gfx.icon(surf, name, self.p(center), max(4, int(round(size * self.z))), color, color2)

    def glow(self, surf, pos, radius, color, strength=1.0, add=True):
        gfx.glow(surf, self.p(pos), max(2, int(radius * self.z)), color, strength, add)

    def put(self, surf, img, pos, key=None):
        """Like gfx.put (fast blit of RLE sprites) for world sprites."""
        if self.z == 1.0:
            return gfx.put(surf, img, pos)
        return surf.blit(self.scaled(img, key), (round(pos[0] * self.z), round(pos[1] * self.z)))

    def fill_alpha(self, surf, rect, rgba, radius=0):
        gfx.fill_alpha(surf, self.rr(rect), rgba, int(round(radius * self.z)))

    def progress_bar(self, surf, rect, frac, fill, back=(30, 34, 62), radius=None, border=None, shine=True):
        gfx.progress_bar(surf, self.rr(rect), frac, fill, back, None if radius is None else int(radius * self.z), border,
                         shine)


zd = ZDraw()
IDENT = ZDraw(1.0)          # same interface, never zoomed (screen-space effects)


def zoom_for(settings, touch):
    """Camera zoom for the play scene from the 'Game view size' setting."""
    v = settings.get("view_size", "auto")
    if v == "normal":
        return 1.0
    if v == "big":
        return 1.3
    if v == "bigger":
        return 1.55
    return 1.45 if touch else 1.15
