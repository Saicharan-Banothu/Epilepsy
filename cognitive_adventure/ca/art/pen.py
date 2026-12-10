"""Tiny vector 'pen' used by every landmark / scenery painter.

Coordinates are UNITS with y pointing UP from the ground line and x centred on the object.
The same painter can draw:
  * full colour (mid layer, icons)
  * silhouette mode (mono=tint colour): every colour is mapped to the tint, keeping its
    relative brightness, which gives soft atmospheric depth for far layers.
"""
import math

import pygame


def _lum(c):
    return (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255.0


def mix(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def shade(c, f):
    return (max(0, min(255, int(c[0] * f))), max(0, min(255, int(c[1] * f))), max(0, min(255, int(c[2] * f))))


class Pen:
    def __init__(self, surf, ox, oy, s=1.0, mono=None, haze=None, haze_amt=0.0, flip=False):
        self.surf, self.ox, self.oy, self.s = surf, ox, oy, s
        self.mono, self.haze, self.haze_amt = mono, haze, haze_amt
        self.flip = flip

    # ------------------------------------------------------------------ colour pipeline
    def c(self, col):
        if self.mono is not None:
            f = 0.78 + 0.45 * (_lum(col) - 0.5)
            return shade(self.mono, f)
        if self.haze is not None and self.haze_amt > 0:
            return mix(col, self.haze, self.haze_amt)
        return col

    # ------------------------------------------------------------------ transforms
    def P(self, x, y):
        if self.flip:
            x = -x
        return (self.ox + x * self.s, self.oy - y * self.s)

    def n(self, v):
        return max(1, int(round(v * self.s)))

    # ------------------------------------------------------------------ primitives
    def poly(self, pts, col):
        if len(pts) >= 3:
            pygame.draw.polygon(self.surf, self.c(col), [self.P(x, y) for x, y in pts])

    def rect(self, x, y, w, h, col, r=0):
        """x = left, y = bottom (units)."""
        x0, y0 = self.P(x, y + h)
        if self.flip:
            x0 = self.ox - (x + w) * self.s
        rr = pygame.Rect(round(x0), round(y0), max(1, round(w * self.s)), max(1, round(h * self.s)))
        pygame.draw.rect(self.surf, self.c(col), rr, border_radius=self.n(r) if r else 0)

    def crect(self, cx, y, w, h, col, r=0):
        self.rect(cx - w / 2, y, w, h, col, r)

    def circle(self, x, y, r, col, width=0):
        pygame.draw.circle(self.surf, self.c(col), [round(v) for v in self.P(x, y)], max(1, round(r * self.s)),
                           self.n(width) if width else 0)

    def ellipse(self, cx, cy, w, h, col, width=0):
        x0, y0 = self.P(cx - w / 2, cy + h / 2)
        if self.flip:
            x0 = self.ox - (cx + w / 2) * self.s
        pygame.draw.ellipse(self.surf, self.c(col), (round(x0), round(y0), max(1, round(w * self.s)), max(1, round(h * self.s))),
                            self.n(width) if width else 0)

    def line(self, x1, y1, x2, y2, w, col):
        pygame.draw.line(self.surf, self.c(col), self.P(x1, y1), self.P(x2, y2), self.n(w))

    def lines(self, pts, w, col, closed=False):
        if len(pts) >= 2:
            pygame.draw.lines(self.surf, self.c(col), closed, [self.P(x, y) for x, y in pts], self.n(w))

    def arc_pts(self, cx, cy, rx, ry, a0, a1, n=24):
        return [(cx + math.cos(a0 + (a1 - a0) * i / (n - 1)) * rx, cy + math.sin(a0 + (a1 - a0) * i / (n - 1)) * ry)
                for i in range(n)]

    # ------------------------------------------------------------------ building blocks
    def tower(self, cx, y, w0, w1, h, col):
        self.poly([(cx - w0 / 2, y), (cx + w0 / 2, y), (cx + w1 / 2, y + h), (cx - w1 / 2, y + h)], col)

    def lit_tower(self, cx, y, w0, w1, h, col):
        """Two-tone tower: lit left half, shaded right half."""
        self.poly([(cx - w0 / 2, y), (cx, y), (cx, y + h), (cx - w1 / 2, y + h)], col)
        self.poly([(cx, y), (cx + w0 / 2, y), (cx + w1 / 2, y + h), (cx, y + h)], shade(col, 0.82))

    def dome(self, cx, y, r, col, h=None, onion=False):
        h = r if h is None else h
        if onion:
            pts = [(cx - r, y)]
            for i in range(1, 20):
                t = i / 20
                wv = r * (1.0 + 0.25 * math.sin(t * math.pi * 1.1)) * (1 - t) ** 0.8
                pts.append((cx - wv, y + h * t))
            pts.append((cx, y + h * 1.25))
            pts += [(2 * cx - px, py) for px, py in reversed(pts[1:-1])]
            pts.append((cx + r, y))
            self.poly(pts, col)
        else:
            self.poly([(cx - r, y)] + self.arc_pts(cx, y, r, h, math.pi, 0, 20) + [(cx + r, y)], col)
            self.poly(self.arc_pts(cx, y, r, h, math.pi / 2, 0, 12) + [(cx, y)], shade(col, 0.84))

    def spire(self, cx, y, w, h, col):
        self.poly([(cx - w / 2, y), (cx + w / 2, y), (cx, y + h)], col)

    def windows(self, x, y, w, h, cols, rows, col, ww=0.5, wh=0.55):
        if cols <= 0 or rows <= 0:
            return
        cw, ch = w / cols, h / rows
        for i in range(cols):
            for j in range(rows):
                self.rect(x + i * cw + cw * (1 - ww) / 2, y + j * ch + ch * (1 - wh) / 2, cw * ww, ch * wh, col)

    def arch_hole(self, cx, y, w, h, col):
        """Dark arched opening (door/gate)."""
        r = w / 2
        self.rect(cx - r, y, w, h - r, col)
        self.poly([(cx - r, y + h - r)] + self.arc_pts(cx, y + h - r, r, r, math.pi, 0, 14) + [(cx + r, y + h - r)], col)

    def battlements(self, x, y, w, n, h, col):
        step = w / (2 * n - 1)
        for i in range(n):
            self.rect(x + i * 2 * step, y, step, h, col)

    def asian_roof(self, cx, y, w, h, col, lift=0.35):
        """Curved roof with upturned eaves (pagodas, temples, gates)."""
        ew = w / 2
        pts = [(cx - ew - w * 0.06, y + h * lift), (cx - ew * 0.75, y), (cx + ew * 0.75, y),
               (cx + ew + w * 0.06, y + h * lift), (cx + ew * 0.55, y + h * 0.55), (cx + ew * 0.25, y + h),
               (cx - ew * 0.25, y + h), (cx - ew * 0.55, y + h * 0.55)]
        self.poly(pts, col)

    def gable(self, cx, y, w, h, col):
        self.poly([(cx - w / 2, y), (cx + w / 2, y), (cx, y + h)], col)
