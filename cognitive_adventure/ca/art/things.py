"""Picture library: everyday things drawn as smooth, outlined 'stickers'.

Used by the memory, sorting and story activities (Pack the Backpack, Little Chef, Postcard Memory,
Sorting Station ...). Every item is painted once in a 100 x 100 unit box at 3x resolution and
scaled down (anti-aliased edges), then cached - drawing an item costs one blit.

    sprite(name, size)          -> pygame.Surface (per-pixel alpha), cached
    draw(surf, name, center, size)
    NAMES[name] -> label, CATEGORY[name] -> category, by_category(cat) -> [names]
"""
import math

import pygame

INK = (46, 40, 70)
_SS = 3                     # supersampling factor
_O = 4.2                    # outline thickness in units


class _Pen:
    """Unit-box painter (0..100, y down). pass 0 = outline (ink, expanded), pass 1 = colour."""

    def __init__(self, surf, k, outline):
        self.s, self.k, self.o = surf, k, outline

    def p(self, x, y):
        return (x * self.k, y * self.k)

    def _w(self, w):
        return max(1, int(round(w * self.k)))

    def circle(self, x, y, r, col, d=False):
        if self.o:
            if d:
                return
            r += _O
            col = INK
        pygame.draw.circle(self.s, col, self.p(x, y), r * self.k)

    def ellipse(self, x, y, w, h, col, d=False):
        if self.o:
            if d:
                return
            w, h, col = w + 2 * _O, h + 2 * _O, INK
        pygame.draw.ellipse(self.s, col, pygame.Rect((x - w / 2) * self.k, (y - h / 2) * self.k, w * self.k, h * self.k))

    def rect(self, x, y, w, h, col, r=0, d=False):
        if self.o:
            if d:
                return
            x, y, w, h, r, col = x - _O, y - _O, w + 2 * _O, h + 2 * _O, (r + _O if r else 0), INK
        pygame.draw.rect(self.s, col, pygame.Rect(x * self.k, y * self.k, w * self.k, h * self.k),
                         border_radius=int(r * self.k))

    def poly(self, pts, col, d=False):
        q = [self.p(x, y) for x, y in pts]
        if self.o:
            if d:
                return
            pygame.draw.polygon(self.s, INK, q)
            pygame.draw.polygon(self.s, INK, q, self._w(2 * _O))
            for c in q:
                pygame.draw.circle(self.s, INK, c, _O * self.k)
            return
        pygame.draw.polygon(self.s, col, q)

    def line(self, pts, col, w, d=False):
        if self.o:
            if d:
                return
            w, col = w + 2 * _O, INK
        q = [self.p(x, y) for x, y in pts]
        pygame.draw.lines(self.s, col, False, q, self._w(w))
        for c in q:
            pygame.draw.circle(self.s, col, c, w * self.k / 2)

    def arc(self, x, y, w, h, a0, a1, col, width, d=False):
        if self.o:
            if d:
                return
            x, y, w, h, width, col = x - _O, y - _O, w + 2 * _O, h + 2 * _O, width + 2 * _O, INK
        pygame.draw.arc(self.s, col, pygame.Rect(x * self.k, y * self.k, w * self.k, h * self.k), a0, a1,
                        self._w(width))

    def shine(self, x, y, r, col=(255, 255, 255)):
        if not self.o:
            pygame.draw.circle(self.s, col, self.p(x, y), r * self.k)


def _l(c, f=0.35):
    return tuple(int(v + (255 - v) * f) for v in c)


def _d(c, f=0.75):
    return tuple(int(v * f) for v in c)


# ============================================================================= painters
def _apple(p):
    p.circle(37, 56, 27, (232, 70, 70))
    p.circle(63, 56, 27, (232, 70, 70))
    p.ellipse(50, 70, 60, 40, (232, 70, 70))
    p.line([(50, 32), (53, 16)], (120, 80, 40), 5)
    p.poly([(55, 24), (74, 14), (78, 22), (60, 30)], (90, 190, 90))
    p.shine(35, 46, 7, (255, 170, 170))


def _banana(p):
    pts = [(18, 34), (30, 66), (52, 82), (80, 80), (86, 72), (60, 68), (40, 54), (28, 30)]
    p.poly(pts, (250, 214, 70))
    p.line([(22, 30), (18, 22)], (120, 90, 40), 6)
    p.line([(30, 60), (50, 74), (76, 76)], (230, 180, 40), 3, d=True)


def _orange(p):
    p.circle(50, 56, 33, (250, 156, 40))
    p.poly([(50, 24), (66, 14), (70, 22), (54, 28)], (90, 180, 80))
    p.circle(40, 46, 3, (255, 200, 120), d=True)
    p.circle(58, 62, 2.5, (230, 130, 30), d=True)
    p.circle(46, 70, 2.5, (230, 130, 30), d=True)
    p.shine(38, 44, 6, (255, 210, 150))


def _grapes(p):
    for x, y in ((38, 40), (62, 40), (50, 54), (32, 58), (68, 58), (44, 72), (58, 72), (50, 86)):
        p.circle(x, y, 12, (150, 90, 200))
    for x, y in ((38, 40), (62, 40), (50, 54), (32, 58), (68, 58), (44, 72), (58, 72), (50, 86)):
        p.circle(x - 4, y - 4, 3, (200, 160, 240), d=True)
    p.line([(50, 28), (52, 12)], (110, 80, 40), 5)
    p.poly([(52, 18), (72, 12), (70, 24)], (90, 180, 80))


def _carrot(p):
    p.poly([(32, 30), (68, 30), (52, 94), (48, 94)], (250, 140, 40))
    for y in (44, 58, 72):
        p.line([(40 + (y - 30) * 0.12, y), (48, y)], (220, 110, 30), 3, d=True)
    p.poly([(44, 30), (34, 8), (48, 22)], (80, 180, 80))
    p.poly([(50, 30), (50, 4), (58, 24)], (90, 190, 90))
    p.poly([(56, 30), (70, 10), (62, 28)], (80, 180, 80))


def _bread(p):
    p.ellipse(50, 50, 84, 46, (214, 150, 80))
    p.rect(10, 50, 80, 30, (214, 150, 80), 10)
    p.rect(14, 54, 72, 22, (246, 214, 150), 8, d=True)
    for x in (32, 50, 68):
        p.line([(x - 6, 36), (x + 4, 46)], (170, 110, 50), 3, d=True)


def _cheese(p):
    p.poly([(12, 74), (88, 74), (88, 46), (12, 34)], (250, 208, 70))
    p.poly([(12, 34), (88, 46), (70, 26)], (255, 228, 120))
    for x, y, r in ((30, 56, 6), (58, 62, 5), (74, 56, 4), (44, 66, 3)):
        p.circle(x, y, r, (220, 170, 40), d=True)


def _egg(p):
    p.ellipse(50, 54, 56, 72, (252, 248, 236))
    p.shine(40, 38, 6, (255, 255, 255))
    p.ellipse(58, 66, 14, 10, (236, 230, 214), d=True)


def _tomato(p):
    p.ellipse(50, 58, 76, 64, (230, 60, 50))
    p.poly([(36, 30), (50, 36), (64, 30), (58, 40), (50, 38), (42, 40)], (80, 170, 70))
    p.shine(34, 48, 7, (255, 160, 150))


def _watermelon(p):
    p.poly([(8, 36), (92, 36), (50, 92)], (90, 180, 80))
    p.poly([(16, 40), (84, 40), (50, 84)], (240, 90, 100), d=True)
    for x, y in ((36, 50), (50, 62), (64, 50), (50, 48), (42, 64), (58, 64)):
        p.ellipse(x, y, 4, 7, (50, 40, 50), d=True)


def _icecream(p):
    p.poly([(30, 50), (70, 50), (50, 96)], (220, 170, 100))
    p.line([(38, 58), (56, 84)], (190, 140, 80), 3, d=True)
    p.line([(62, 58), (46, 84)], (190, 140, 80), 3, d=True)
    p.circle(38, 42, 16, (255, 190, 210))
    p.circle(62, 42, 16, (255, 190, 210))
    p.circle(50, 28, 18, (255, 236, 180))
    p.circle(50, 10, 5, (230, 60, 70))


def _cookie(p):
    p.circle(50, 50, 38, (214, 160, 90))
    for x, y in ((36, 38), (60, 34), (66, 58), (44, 62), (52, 48), (32, 56)):
        p.circle(x, y, 5, (110, 70, 40), d=True)


def _cake(p):
    p.rect(16, 46, 68, 40, (250, 220, 230), 10)
    p.rect(16, 46, 68, 14, (240, 130, 170), 8)
    p.rect(44, 18, 10, 26, (130, 190, 250), 3)
    p.ellipse(49, 14, 8, 12, (255, 200, 60))
    for x in (26, 40, 60, 74):
        p.circle(x, 70, 4, (240, 130, 170), d=True)


def _fish(p):
    p.ellipse(46, 50, 64, 40, (90, 170, 230))
    p.poly([(76, 50), (94, 32), (94, 68)], (70, 140, 210))
    p.circle(30, 46, 5, (255, 255, 255), d=True)
    p.circle(29, 46, 2.5, INK, d=True)
    p.arc(36, 36, 28, 28, -0.9, 0.9, (60, 130, 200), 3, d=True)


def _rice(p):
    p.poly([(14, 56), (86, 56), (74, 86), (26, 86)], (230, 120, 90))
    p.ellipse(50, 52, 72, 34, (252, 252, 246))
    for x, y in ((40, 46), (54, 42), (62, 50), (46, 54), (32, 52)):
        p.ellipse(x, y, 6, 3, (226, 226, 220), d=True)
    p.line([(70, 60), (92, 22)], (180, 130, 80), 4)
    p.line([(76, 60), (96, 26)], (180, 130, 80), 4)


def _lettuce(p):
    for i in range(7):
        a = math.pi * (0.1 + i * 0.13)
        p.ellipse(50 + math.cos(a) * 22, 60 - math.sin(a) * 14, 34, 42, (110, 200, 90) if i % 2 else (90, 180, 70))
    p.ellipse(50, 66, 56, 36, (150, 220, 120))
    p.line([(50, 50), (50, 82)], (200, 240, 180), 3, d=True)


def _honey(p):
    p.rect(22, 34, 56, 56, (240, 170, 40), 14)
    p.rect(26, 20, 48, 16, (160, 110, 60), 6)
    p.rect(30, 50, 40, 20, (255, 236, 170), 6, d=True)
    p.text_hex = True


def _milk(p):
    p.poly([(28, 30), (50, 12), (72, 30)], (130, 180, 240))
    p.rect(28, 30, 44, 62, (250, 250, 255), 4)
    p.rect(28, 50, 44, 18, (130, 180, 240), 0, d=True)
    p.circle(50, 59, 5, (255, 255, 255), d=True)


def _hat(p):
    p.ellipse(50, 64, 92, 26, (240, 200, 120))
    p.ellipse(50, 46, 50, 40, (240, 200, 120))
    p.rect(26, 50, 48, 10, (230, 90, 90), 3)


def _cap(p):
    p.ellipse(44, 50, 62, 52, (70, 130, 230))
    p.rect(14, 50, 62, 14, (70, 130, 230), 6)
    p.ellipse(76, 62, 44, 14, (50, 100, 200))
    p.circle(44, 26, 5, (250, 250, 250))


def _scarf(p):
    p.rect(14, 26, 72, 22, (230, 80, 90), 10)
    p.poly([(60, 40), (78, 40), (80, 90), (62, 90)], (230, 80, 90))
    for y in (52, 64, 76):
        p.line([(62, y), (78, y)], (255, 220, 220), 4, d=True)
    for x in (64, 70, 76):
        p.line([(x, 90), (x, 98)], (230, 80, 90), 3)


def _sock(p):
    p.poly([(38, 10), (66, 10), (66, 62), (80, 72), (80, 88), (40, 88), (38, 70)], (120, 200, 150))
    p.rect(38, 10, 28, 14, (250, 250, 250), 3, d=True)
    p.line([(40, 40), (64, 40)], (250, 250, 250), 5, d=True)


def _boot(p):
    p.poly([(28, 14), (56, 14), (58, 58), (86, 66), (88, 86), (24, 86)], (170, 100, 60))
    p.rect(22, 80, 68, 10, (90, 60, 40), 4)
    for y in (26, 38, 50):
        p.line([(32, y), (52, y)], (240, 210, 150), 3, d=True)


def _mitten(p):
    p.ellipse(52, 42, 50, 62, (240, 120, 160))
    p.ellipse(26, 50, 20, 30, (240, 120, 160))
    p.rect(32, 64, 40, 26, (250, 250, 250), 6)


def _glasses(p):
    p.line([(10, 42), (90, 42)], (60, 60, 70), 5)
    p.circle(30, 54, 18, (60, 60, 80))
    p.circle(70, 54, 18, (60, 60, 80))
    p.circle(24, 48, 5, (140, 140, 170), d=True)
    p.circle(64, 48, 5, (140, 140, 170), d=True)


def _tshirt(p):
    p.poly([(28, 16), (40, 12), (50, 20), (60, 12), (72, 16), (92, 34), (80, 46), (72, 40), (72, 90), (28, 90),
            (28, 40), (20, 46), (8, 34)], (250, 200, 60))
    p.circle(50, 54, 8, (240, 120, 60), d=True)


def _map(p):
    p.poly([(10, 24), (36, 16), (64, 24), (90, 16), (90, 80), (64, 88), (36, 80), (10, 88)], (250, 236, 190))
    p.line([(36, 16), (36, 80)], (220, 200, 150), 3, d=True)
    p.line([(64, 24), (64, 88)], (220, 200, 150), 3, d=True)
    p.line([(20, 70), (32, 52), (50, 58), (62, 40), (78, 34)], (230, 90, 90), 3, d=True)
    p.line([(74, 30), (82, 38)], (230, 60, 60), 4, d=True)
    p.line([(82, 30), (74, 38)], (230, 60, 60), 4, d=True)


def _camera(p):
    p.rect(10, 32, 80, 54, (70, 76, 96), 10)
    p.rect(30, 22, 26, 14, (70, 76, 96), 4)
    p.circle(50, 59, 19, (210, 220, 240))
    p.circle(50, 59, 12, (60, 90, 150), d=True)
    p.circle(45, 54, 4, (200, 220, 255), d=True)
    p.circle(78, 42, 4, (250, 200, 60), d=True)


def _compass(p):
    p.circle(50, 52, 38, (220, 180, 90))
    p.circle(50, 52, 30, (250, 248, 236), d=True)
    p.poly([(50, 26), (57, 52), (43, 52)], (230, 70, 70), d=True)
    p.poly([(50, 78), (57, 52), (43, 52)], (110, 120, 150), d=True)
    p.circle(50, 12, 6, (220, 180, 90))


def _umbrella(p):
    p.poly([(8, 50), (20, 30), (36, 20), (50, 16), (64, 20), (80, 30), (92, 50)], (150, 110, 230))
    for x in (8, 36, 64, 92):
        pass
    p.line([(50, 18), (50, 80), (44, 88), (38, 82)], (90, 70, 60), 5)
    p.line([(36, 20), (30, 50)], (180, 150, 250), 3, d=True)
    p.line([(64, 20), (70, 50)], (180, 150, 250), 3, d=True)


def _ticket(p):
    p.rect(8, 28, 84, 46, (250, 210, 90), 8)
    p.line([(64, 30), (64, 72)], (230, 160, 60), 3, d=True)
    p.circle(8, 51, 8, (0, 0, 0, 0), d=True)
    p.rect(16, 40, 40, 6, (230, 160, 60), 3, d=True)
    p.rect(16, 54, 30, 6, (230, 160, 60), 3, d=True)
    p.circle(78, 51, 7, (230, 100, 80), d=True)


def _suitcase(p):
    p.rect(12, 32, 76, 56, (90, 160, 210), 10)
    p.rect(36, 16, 28, 18, (0, 0, 0, 0), 6)
    p.line([(38, 32), (38, 20), (62, 20), (62, 32)], (60, 70, 90), 5)
    p.rect(12, 52, 76, 8, (70, 130, 180), 0, d=True)
    p.circle(30, 76, 5, (250, 200, 80), d=True)


def _torch(p):
    p.rect(22, 40, 44, 22, (90, 100, 120), 6)
    p.poly([(66, 34), (86, 26), (86, 76), (66, 68)], (110, 120, 140))
    p.circle(40, 51, 4, (240, 90, 90), d=True)
    p.poly([(88, 32), (98, 24), (98, 78), (88, 70)], (255, 236, 150), d=True)


def _bottle(p):
    p.rect(30, 26, 40, 66, (120, 200, 240), 14)
    p.rect(38, 10, 24, 18, (60, 120, 200), 4)
    p.rect(34, 46, 32, 20, (250, 250, 255), 4, d=True)
    p.shine(38, 34, 4, (220, 245, 255))


def _binoculars(p):
    p.rect(12, 40, 30, 46, (70, 80, 100), 10)
    p.rect(58, 40, 30, 46, (70, 80, 100), 10)
    p.rect(36, 46, 28, 16, (90, 100, 120), 4)
    p.circle(27, 76, 10, (150, 190, 240), d=True)
    p.circle(73, 76, 10, (150, 190, 240), d=True)


def _key(p):
    p.circle(30, 50, 20, (250, 200, 60))
    p.circle(30, 50, 8, (255, 255, 255, 0), d=True)
    p.rect(44, 44, 46, 12, (250, 200, 60), 3)
    p.rect(74, 54, 8, 14, (250, 200, 60), 2)
    p.rect(84, 54, 6, 10, (250, 200, 60), 2)


def _book(p):
    p.rect(14, 18, 72, 70, (80, 150, 220), 6)
    p.rect(14, 18, 12, 70, (60, 120, 190), 4)
    p.rect(36, 32, 40, 12, (250, 250, 250), 3, d=True)
    p.rect(20, 80, 66, 6, (250, 246, 230), 2, d=True)


def _ball(p):
    p.circle(50, 52, 38, (250, 250, 252))
    cols = ((240, 90, 90), (80, 150, 240), (250, 200, 60))
    for i in range(3):
        a0 = -math.pi / 2 + i * 2 * math.pi / 3
        pts = [(50, 52)] + [(50 + math.cos(a0 + j * 0.105) * 38, 52 + math.sin(a0 + j * 0.105) * 38) for j in range(11)]
        p.poly(pts, cols[i], d=True)
    p.circle(50, 52, 8, (250, 250, 252), d=True)
    p.shine(36, 36, 6, (255, 255, 255))


def _kite(p):
    p.poly([(50, 6), (82, 40), (50, 74), (18, 40)], (90, 190, 230))
    p.poly([(50, 6), (82, 40), (50, 40)], (250, 120, 140), d=True)
    p.poly([(50, 40), (18, 40), (50, 74)], (250, 210, 80), d=True)
    p.line([(50, 74), (44, 86), (54, 92), (46, 98)], (120, 110, 140), 3)


def _teddy(p):
    p.circle(30, 24, 11, (190, 130, 80))
    p.circle(70, 24, 11, (190, 130, 80))
    p.ellipse(50, 72, 52, 44, (190, 130, 80))
    p.circle(50, 40, 25, (190, 130, 80))
    p.ellipse(50, 48, 20, 14, (240, 210, 170), d=True)
    p.circle(42, 36, 3.5, INK, d=True)
    p.circle(58, 36, 3.5, INK, d=True)
    p.circle(50, 45, 3.5, INK, d=True)
    p.ellipse(50, 74, 28, 26, (230, 190, 140), d=True)


def _balloon(p):
    p.ellipse(50, 38, 56, 64, (240, 90, 140))
    p.poly([(46, 70), (54, 70), (50, 76)], (240, 90, 140))
    p.line([(50, 76), (44, 88), (54, 98)], (120, 110, 140), 3)
    p.shine(38, 24, 6, (255, 190, 220))


def _drum(p):
    p.rect(16, 34, 68, 50, (230, 90, 80), 6)
    p.ellipse(50, 34, 68, 22, (250, 240, 220))
    for x in (24, 40, 56, 72):
        p.line([(x, 42), (x + 8, 80)], (250, 220, 120), 3, d=True)
    p.line([(70, 8), (52, 30)], (200, 160, 100), 5)


def _crayon(p):
    p.rect(16, 38, 60, 24, (90, 140, 240), 4)
    p.poly([(76, 38), (94, 50), (76, 62)], (240, 210, 170))
    p.poly([(88, 46), (94, 50), (88, 54)], (90, 140, 240))
    p.rect(24, 38, 8, 24, (60, 100, 200), 0, d=True)
    p.rect(60, 38, 8, 24, (60, 100, 200), 0, d=True)


def _blocks(p):
    p.rect(10, 52, 38, 38, (240, 100, 100), 6)
    p.rect(52, 52, 38, 38, (90, 160, 240), 6)
    p.rect(31, 12, 38, 38, (250, 200, 60), 6)
    p.rect(20, 62, 18, 18, (255, 170, 170), 3, d=True)
    p.rect(62, 62, 18, 18, (170, 210, 255), 3, d=True)
    p.rect(41, 22, 18, 18, (255, 230, 150), 3, d=True)


def _robot(p):
    p.rect(26, 26, 48, 38, (170, 186, 210), 10)
    p.rect(30, 64, 40, 28, (140, 156, 190), 8)
    p.line([(50, 26), (50, 12)], (120, 130, 160), 4)
    p.circle(50, 10, 5, (240, 90, 90))
    p.circle(40, 44, 6, (90, 220, 240), d=True)
    p.circle(60, 44, 6, (90, 220, 240), d=True)
    p.line([(42, 56), (58, 56)], (90, 100, 130), 3, d=True)


def _flower(p):
    for i in range(6):
        a = i * math.pi / 3
        p.circle(50 + math.cos(a) * 18, 40 + math.sin(a) * 18, 13, (250, 130, 170))
    p.circle(50, 40, 11, (255, 210, 70))
    p.line([(50, 56), (50, 96)], (80, 170, 80), 5)
    p.poly([(50, 80), (70, 70), (66, 82)], (90, 190, 90))


def _leaf(p):
    p.poly([(14, 86), (20, 44), (44, 18), (86, 12), (80, 54), (54, 80)], (110, 190, 80))
    p.line([(16, 86), (78, 18)], (80, 150, 60), 3, d=True)
    p.line([(40, 60), (36, 40)], (80, 150, 60), 2, d=True)
    p.line([(54, 46), (70, 42)], (80, 150, 60), 2, d=True)


def _shell(p):
    p.poly([(14, 74), (30, 26), (50, 16), (70, 26), (86, 74)], (250, 190, 170))
    p.rect(36, 72, 28, 14, (250, 190, 170), 5)
    for x in (30, 42, 58, 70):
        p.line([(50, 78), (x, 30 + abs(50 - x) * 0.6)], (230, 150, 130), 3, d=True)


def _star(p):
    pts = []
    for i in range(10):
        r = 42 if i % 2 == 0 else 19
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((50 + math.cos(a) * r, 54 + math.sin(a) * r))
    p.poly(pts, (255, 206, 60))
    p.shine(42, 40, 5, (255, 240, 170))


def _moon(p):
    pts = []
    for i in range(0, 361, 6):                  # outer rim, skipping the bitten part
        a = math.radians(i)
        x, y = 50 + math.cos(a) * 38, 50 + math.sin(a) * 38
        if math.hypot(x - 66, y - 40) > 31:
            pts.append((a, x, y))
    # rotate the list so it starts right after the bite
    gaps = [j for j in range(1, len(pts)) if pts[j][0] - pts[j - 1][0] > 0.2]
    if gaps:
        pts = pts[gaps[0]:] + pts[:gaps[0]]
    rim = [(x, y) for _, x, y in pts]
    inner = []
    for i in range(0, 361, 6):
        a = math.radians(i)
        x, y = 66 + math.cos(a) * 31, 40 + math.sin(a) * 31
        if math.hypot(x - 50, y - 50) < 38:
            inner.append((a, x, y))
    gi = [j for j in range(1, len(inner)) if inner[j][0] - inner[j - 1][0] > 0.2]
    if gi:
        inner = inner[gi[0]:] + inner[:gi[0]]
    p.poly(rim + [(x, y) for _, x, y in reversed(inner)], (250, 228, 140))
    p.circle(30, 60, 4, (232, 206, 120), d=True)
    p.circle(40, 76, 3, (232, 206, 120), d=True)


def _sun(p):
    for i in range(10):
        a = i * math.pi / 5
        p.line([(50 + math.cos(a) * 32, 50 + math.sin(a) * 32), (50 + math.cos(a) * 44, 50 + math.sin(a) * 44)],
               (255, 190, 50), 7)
    p.circle(50, 50, 26, (255, 210, 70))
    p.circle(42, 46, 3, INK, d=True)
    p.circle(58, 46, 3, INK, d=True)
    p.arc(40, 46, 20, 14, math.pi + 0.4, 2 * math.pi - 0.4, INK, 3, d=True)


def _tree(p):
    p.rect(42, 56, 16, 38, (150, 100, 60), 4)
    p.circle(50, 34, 26, (80, 170, 80))
    p.circle(30, 50, 18, (80, 170, 80))
    p.circle(70, 50, 18, (80, 170, 80))
    p.circle(40, 26, 6, (130, 210, 120), d=True)


def _feather(p):
    p.poly([(20, 88), (30, 54), (52, 24), (82, 10), (74, 40), (52, 68)], (130, 200, 230))
    p.line([(18, 92), (76, 16)], (80, 140, 190), 3, d=True)


def _mushroom(p):
    p.rect(38, 50, 24, 40, (250, 240, 220), 8)
    p.ellipse(50, 44, 80, 46, (230, 70, 70))
    p.rect(10, 44, 80, 10, (230, 70, 70), 4)
    for x, y, r in ((32, 34, 6), (56, 28, 7), (70, 42, 5)):
        p.circle(x, y, r, (255, 255, 255), d=True)


def _rainbow(p):
    for i, col in enumerate(((240, 90, 90), (250, 170, 60), (250, 220, 80), (100, 200, 110), (90, 150, 240))):
        r = 44 - i * 7
        p.arc(50 - r, 74 - r, r * 2, r * 2, 0, math.pi, col, 7)
    p.circle(14, 76, 10, (250, 250, 255))
    p.circle(86, 76, 10, (250, 250, 255))


def _snowflake(p):
    for i in range(6):
        a = i * math.pi / 3
        x2, y2 = 50 + math.cos(a) * 40, 50 + math.sin(a) * 40
        p.line([(50, 50), (x2, y2)], (150, 210, 250), 6)
    for i in range(6):
        a = i * math.pi / 3
        mx, my = 50 + math.cos(a) * 26, 50 + math.sin(a) * 26
        for s in (-1, 1):
            b = a + s * 0.7
            p.line([(mx, my), (mx + math.cos(b) * 10, my + math.sin(b) * 10)], (190, 230, 255), 4, d=True)
    p.circle(50, 50, 8, (220, 240, 255))


def _bell(p):
    p.poly([(26, 70), (30, 40), (40, 24), (50, 20), (60, 24), (70, 40), (74, 70), (84, 78), (16, 78)], (250, 196, 60))
    p.circle(50, 82, 7, (220, 150, 40))
    p.circle(50, 16, 5, (220, 150, 40))
    p.shine(40, 40, 5, (255, 236, 160))


def _cup(p):
    p.poly([(20, 30), (72, 30), (66, 86), (26, 86)], (250, 250, 250))
    p.arc(62, 40, 26, 30, -1.4, 1.4, (250, 250, 250), 7)
    p.rect(24, 44, 46, 12, (120, 190, 240), 3, d=True)
    p.line([(36, 22), (40, 10)], (200, 200, 210), 3, d=True)
    p.line([(50, 22), (54, 8)], (200, 200, 210), 3, d=True)


def _pencil(p):
    p.poly([(14, 70), (64, 20), (80, 36), (30, 86)], (250, 200, 60))
    p.poly([(14, 70), (30, 86), (8, 92)], (240, 210, 170))
    p.poly([(10, 86), (14, 90), (8, 92)], (60, 60, 70))
    p.poly([(64, 20), (72, 12), (88, 28), (80, 36)], (240, 130, 150))


def _plate(p):
    p.ellipse(50, 56, 88, 50, (250, 250, 252))
    p.ellipse(50, 56, 60, 32, (232, 236, 246), d=True)


SPECS = [
    # name, label, category, painter
    ("apple", "apple", "food", _apple), ("banana", "banana", "food", _banana), ("orange", "orange", "food", _orange),
    ("grapes", "grapes", "food", _grapes), ("carrot", "carrot", "food", _carrot), ("bread", "bread", "food", _bread),
    ("cheese", "cheese", "food", _cheese), ("egg", "egg", "food", _egg), ("tomato", "tomato", "food", _tomato),
    ("watermelon", "watermelon", "food", _watermelon), ("icecream", "ice cream", "food", _icecream),
    ("cookie", "cookie", "food", _cookie), ("cake", "cake", "food", _cake), ("fish", "fish", "food", _fish),
    ("rice", "rice", "food", _rice), ("lettuce", "lettuce", "food", _lettuce), ("honey", "honey", "food", _honey),
    ("milk", "milk", "food", _milk),
    ("hat", "sun hat", "clothes", _hat), ("cap", "cap", "clothes", _cap), ("scarf", "scarf", "clothes", _scarf),
    ("sock", "sock", "clothes", _sock), ("boot", "boot", "clothes", _boot), ("mitten", "mitten", "clothes", _mitten),
    ("glasses", "sunglasses", "clothes", _glasses), ("tshirt", "T-shirt", "clothes", _tshirt),
    ("map", "map", "travel", _map), ("camera", "camera", "travel", _camera), ("compass", "compass", "travel", _compass),
    ("umbrella", "umbrella", "travel", _umbrella), ("ticket", "ticket", "travel", _ticket),
    ("suitcase", "suitcase", "travel", _suitcase), ("torch", "torch", "travel", _torch),
    ("bottle", "water bottle", "travel", _bottle), ("binoculars", "binoculars", "travel", _binoculars),
    ("key", "key", "travel", _key),
    ("book", "book", "toys", _book), ("ball", "ball", "toys", _ball), ("kite", "kite", "toys", _kite),
    ("teddy", "teddy bear", "toys", _teddy), ("balloon", "balloon", "toys", _balloon), ("drum", "drum", "toys", _drum),
    ("crayon", "crayon", "toys", _crayon), ("blocks", "blocks", "toys", _blocks), ("robot", "robot", "toys", _robot),
    ("pencil", "pencil", "toys", _pencil),
    ("flower", "flower", "nature", _flower), ("leaf", "leaf", "nature", _leaf), ("shell", "shell", "nature", _shell),
    ("star", "star", "nature", _star), ("moon", "moon", "nature", _moon), ("sun", "sun", "nature", _sun),
    ("tree", "tree", "nature", _tree), ("feather", "feather", "nature", _feather),
    ("mushroom", "mushroom", "nature", _mushroom), ("rainbow", "rainbow", "nature", _rainbow),
    ("snowflake", "snowflake", "nature", _snowflake),
    ("bell", "bell", "things", _bell), ("cup", "cup", "things", _cup), ("plate", "plate", "things", _plate),
]
NAMES = {n: lab for n, lab, _, _ in SPECS}
CATEGORY = {n: cat for n, _, cat, _ in SPECS}
_PAINT = {n: f for n, _, _, f in SPECS}
CATEGORY_LABEL = {"food": "Food", "clothes": "Clothes", "travel": "Travel things", "toys": "Toys", "nature": "Nature",
                  "things": "Things"}
# extra groupings used by Sorting Station (each a list of names)
WARM = ["sun", "cup", "hat", "glasses", "torch", "bread", "cake", "tshirt"]
COLD = ["snowflake", "icecream", "mitten", "scarf", "boot", "milk", "watermelon", "bottle"]
ROUND = ["apple", "orange", "ball", "cookie", "egg", "tomato", "balloon", "sun", "moon", "plate", "compass", "drum"]
NOT_ROUND = ["carrot", "book", "map", "ticket", "key", "crayon", "pencil", "suitcase", "kite", "sock", "leaf", "feather"]


def by_category(cat):
    return [n for n, c in CATEGORY.items() if c == cat]


def label(name):
    return NAMES.get(name, name)


def article(name):
    lab = label(name)
    if lab.endswith("s") and lab not in ("glasses",):
        return lab
    if lab == "sunglasses":
        return "sunglasses"
    return ("an " if lab[0] in "aeiou" else "a ") + lab


_cache = {}


def sprite(name, size):
    """Anti-aliased sticker of an item at `size` px (cached)."""
    size = max(8, int(size))
    key = (name, size)
    s = _cache.get(key)
    if s is not None:
        return s
    painter = _PAINT.get(name, _star)
    big = size * _SS
    k = big / 100.0
    pad = int(_O * k * 1.6) + 2
    layer = pygame.Surface((big + pad * 2, big + pad * 2), pygame.SRCALPHA)
    sub = layer.subsurface((pad, pad, big, big))
    # pass 0: outline silhouette, pass 1: colours
    for outline in (True, False):
        painter(_Pen(sub, k, outline))
    out_w = size + int(2 * pad / _SS)
    s = pygame.transform.smoothscale(layer, (out_w, out_w))
    if len(_cache) > 500:
        _cache.clear()
    _cache[key] = s
    return s


def draw(surf, name, center, size, alpha=255):
    s = sprite(name, size)
    if alpha < 255:
        s = s.copy()
        s.set_alpha(alpha)
    surf.blit(s, s.get_rect(center=(int(center[0]), int(center[1]))))


def painter(name):
    """For Choice options: a painter(surf, rect) that draws the item."""
    def paint(surf, rect):
        draw(surf, name, rect.center, min(rect.w, rect.h) * 0.92)
    return paint
