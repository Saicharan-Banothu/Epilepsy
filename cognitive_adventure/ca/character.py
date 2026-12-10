"""Avatar renderer with anchor-based cosmetics.

The character ("Cogni", a friendly slime) and every cosmetic are drawn into ONE local
canvas using the same unit coordinate frame, then the whole composite is squashed,
flipped, rotated and scaled together. That is why hats/glasses/scarves always sit
exactly where they belong - even mid-jump, mid-squash, or on the death spin.

Unit frame (facing right, y grows downward, origin = bottom-centre of the body):
    body      x -32..32, y -60..0   (rounded, corner radius 26)
    head top  ( 2, -60)
    eyes      (-9, -38) and (17, -38), radius 10
    mouth     ( 5, -22)
    neck band y -20..-10
    back      x < -20 (behind the body)
"""
import math

import pygame

from . import gfx
from .items import SKINS
from .config import WHITE, INK

CW, CH = 170, 190          # canvas size in units
OX, OY = 85, 150           # canvas position of the origin (bottom-centre of body)
BODY = (-32, -60, 64, 60)
BODY_R = 26
EYE_L, EYE_R, EYE_Y, EYE_RAD = -9, 17, -38, 10


def _skin(skin_id):
    return SKINS.get(skin_id or "mint", SKINS["mint"])


class _Ctx:
    """Unit->pixel helpers for one draw call."""

    def __init__(self, k):
        self.k = k

    def p(self, x, y):
        return (OX * self.k + x * self.k, OY * self.k + y * self.k)

    def r(self, x, y, w, h):
        return pygame.Rect(round(OX * self.k + x * self.k), round(OY * self.k + y * self.k),
                           max(1, round(w * self.k)), max(1, round(h * self.k)))

    def n(self, v):
        return max(1, round(v * self.k))

    def pts(self, lst):
        return [self.p(x, y) for x, y in lst]


def _blend(canvas, rect, draw_fn):
    """Draw translucent shapes with real alpha blending (pygame.draw overwrites alpha on
    SRCALPHA targets, so we draw on a temp surface and blit)."""
    rect = pygame.Rect(rect)
    if rect.w <= 0 or rect.h <= 0:
        return
    tmp = pygame.Surface(rect.size, pygame.SRCALPHA)
    draw_fn(tmp, -rect.x, -rect.y)
    canvas.blit(tmp, rect.topleft)


class Avatar:
    def __init__(self):
        self._canvases = {}
        self._body_cache = {}
        self._mask_cache = {}

    # ------------------------------------------------------------------ public
    def draw(self, surf, pos, scale, outfit, st=None, sx=1.0, sy=1.0, facing=1, angle=0.0, alpha=255,
             show_shadow=False):
        """pos = screen position of the body's bottom-centre. scale = pixels per unit
        (0.625 gives a 40px-wide body). st = animation state dict."""
        st = st or {}
        k = scale
        canvas = self._paint(k, outfit, st)
        img, (ox, oy) = self._finish(canvas, k, sx, sy, facing)
        if show_shadow:
            sw = int(70 * k * sx)
            sh_s = pygame.Surface((sw, max(4, int(14 * k))), pygame.SRCALPHA)
            pygame.draw.ellipse(sh_s, (0, 0, 0, 60), sh_s.get_rect())
            surf.blit(sh_s, (pos[0] - sw // 2, pos[1] - sh_s.get_height() // 2))
        if angle:
            # rotate around the body centre
            rot = pygame.transform.rotozoom(img, angle, 1.0)
            body_c = (pos[0], pos[1] - 30 * k * sy)
            rr = rot.get_rect(center=body_c)
            if alpha < 255:
                rot.set_alpha(alpha)
            surf.blit(rot, rr)
            return
        if alpha < 255:
            img = img.copy()
            img.set_alpha(alpha)
        surf.blit(img, (int(pos[0] - ox), int(pos[1] - oy)))

    def render(self, scale, outfit, st=None, sx=1.0, sy=1.0, facing=1):
        """Render to an image; blit it at (pos.x - off.x, pos.y - off.y). The returned surface is a
        reused canvas - copy it if you keep it."""
        st = st or {}
        k = scale
        canvas = self._paint(k, outfit, st)
        return self._finish(canvas, k, sx, sy, facing)

    SS_MAX_W = 260         # avatars up to this width are drawn at 2x and scaled down: smooth edges

    def _paint(self, k, outfit, st):
        cw, ch = int(CW * k), int(CH * k)
        ss = 2 if cw <= self.SS_MAX_W else 1
        kk = k * ss
        bw, bh = (cw, ch) if ss == 1 else (int(CW * kk), int(CH * kk))
        canvas = self._canvases.get((bw, bh))
        if canvas is None:
            canvas = pygame.Surface((bw, bh), pygame.SRCALPHA)
            if len(self._canvases) > 24:
                self._canvases.clear()
            self._canvases[(bw, bh)] = canvas
        canvas.fill((0, 0, 0, 0))
        c = _Ctx(kk)
        skin = _skin(outfit.get("skin"))
        hat = outfit.get("hat")
        self._draw_back(canvas, c, outfit.get("back"), st)
        if hat in ("bunny", "cat_ears"):
            self._draw_hat(canvas, c, hat, st, behind=True)
        self._draw_feet(canvas, c, skin, st)
        self._draw_body(canvas, c, outfit.get("skin") or "mint", kk)
        self._draw_face(canvas, c, skin, st)
        self._draw_neck(canvas, c, outfit.get("neck"), st, kk)
        self._draw_eyes_item(canvas, c, outfit.get("eyes"), st)
        if hat:
            self._draw_hat(canvas, c, hat, st)
        if ss > 1:
            canvas = pygame.transform.smoothscale(canvas, (cw, ch))
        return canvas

    def _finish(self, canvas, k, sx, sy, facing):
        cw, ch = canvas.get_size()
        img = canvas
        if facing < 0:
            img = pygame.transform.flip(img, True, False)
        if abs(sx - 1) > 0.01 or abs(sy - 1) > 0.01:
            img = pygame.transform.smoothscale(img, (max(1, int(cw * sx)), max(1, int(ch * sy))))
        ox = (OX * k if facing > 0 else cw - OX * k) * sx
        oy = OY * k * sy
        return img, (ox, oy)

    # ------------------------------------------------------------------ body
    def _body_mask(self, k):
        key = round(k, 3)
        m = self._mask_cache.get(key)
        if m is None:
            m = pygame.Surface((max(1, round(64 * k)), max(1, round(60 * k))), pygame.SRCALPHA)
            pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_radius=max(1, round(BODY_R * k)))
            self._mask_cache[key] = m
        return m

    def _body_surface(self, skin_id, k):
        key = (skin_id, round(k, 3))
        s = self._body_cache.get(key)
        if s is not None:
            return s
        sk = _skin(skin_id)
        base = sk["col"]
        mask = self._body_mask(k)
        w, h = mask.get_size()
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        pat = sk.get("pattern")
        if pat == "gradient":
            for y in range(h):
                pygame.draw.line(s, gfx.lerp_col(base, sk["col2"], y / max(1, h - 1)), (0, y), (w, y))
        elif pat == "pastel":
            bands = [(255, 190, 210), (255, 220, 180), (255, 244, 190), (200, 240, 210), (190, 220, 255), (220, 200, 255)]
            for y in range(h):
                f = y / max(1, h - 1) * (len(bands) - 1)
                i = min(len(bands) - 2, int(f))
                pygame.draw.line(s, gfx.lerp_col(bands[i], bands[i + 1], f - i), (0, y), (w, y))
        else:
            s.fill(base)
        if pat == "spots":
            for (x, y, r) in ((14, 14, 6), (46, 10, 5), (52, 34, 7), (20, 42, 6), (36, 26, 4), (6, 30, 4), (40, 50, 5)):
                pygame.draw.circle(s, sk["col2"], (round(x * k), round(y * k)), max(1, round(r * k)))
        elif pat == "galaxy":
            for (x, y, r) in ((18, 18, 18), (46, 40, 16)):
                gs = gfx.glow_sprite(max(2, round(r * k)), sk["col2"], 0.7)
                s.blit(gs, (round(x * k) - gs.get_width() // 2, round(y * k) - gs.get_height() // 2))
            for (x, y) in ((10, 10), (30, 8), (52, 16), (22, 30), (44, 24), (12, 44), (34, 48), (56, 44), (28, 20)):
                pygame.draw.circle(s, (255, 255, 230), (round(x * k), round(y * k)), max(1, round(1.3 * k)))
        # soft shading: darker belly bottom, light rim top
        shade = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(shade, (0, 0, 0, 38), (-round(6 * k), round(36 * k), w + round(12 * k), round(40 * k)))
        pygame.draw.ellipse(shade, (255, 255, 255, 70), (round(8 * k), round(4 * k), round(26 * k), round(14 * k)))
        pygame.draw.ellipse(shade, (255, 255, 255, 150), (round(12 * k), round(7 * k), round(9 * k), round(5 * k)))
        s.blit(shade, (0, 0))
        s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        # outline
        out = pygame.Surface((w + 2 * max(1, round(2.4 * k)), h + 2 * max(1, round(2.4 * k))), pygame.SRCALPHA)
        o = max(1, round(2.4 * k))
        pygame.draw.rect(out, gfx.darker(base, 0.55) + (255,), out.get_rect(), border_radius=round(BODY_R * k) + o)
        out.blit(s, (o, o))
        if len(self._body_cache) > 60:
            self._body_cache.clear()
        self._body_cache[key] = out
        return out

    def _draw_body(self, canvas, c, skin_id, k):
        s = self._body_surface(skin_id, k)
        o = max(1, round(2.4 * k))
        x, y = c.p(-32, -60)
        canvas.blit(s, (round(x) - o, round(y) - o))

    def _draw_feet(self, canvas, c, skin, st):
        col = gfx.darker(skin["col"], 0.7)
        ph = st.get("run_phase", 0.0)
        moving = st.get("moving", False) and not st.get("airborne", False)
        for i, fx in enumerate((-15, 15)):
            off = math.sin(ph + i * math.pi) * 5 if moving else 0
            lift = max(0, math.cos(ph + i * math.pi)) * 3 if moving else 0
            if st.get("airborne"):
                lift = 3
            pygame.draw.ellipse(canvas, gfx.darker(col, 0.8), c.r(fx - 10 + off, -7 - lift, 20, 11))
            pygame.draw.ellipse(canvas, col, c.r(fx - 9 + off, -7.5 - lift, 18, 9))

    def _draw_face(self, canvas, c, skin, st):
        emo = st.get("emotion", "normal")
        blink = st.get("blink", 0.0)
        lx, ly = st.get("look", (0.0, 0.0))
        # blush
        def blush(tmp, dx, dy):
            for bx in (-21, 29):
                pygame.draw.ellipse(tmp, (255, 110, 140, 90 if emo != "happy" else 140),
                                    c.r(bx - 6, -28, 12, 6).move(dx, dy))
        _blend(canvas, c.r(-30, -32, 68, 12), blush)

        for ex in (EYE_L, EYE_R):
            if emo == "happy":
                # closed smiling eyes ^ ^
                pygame.draw.arc(canvas, INK, c.r(ex - 8, EYE_Y - 6, 16, 14), 0.25, math.pi - 0.25, c.n(3.4))
                continue
            rad = EYE_RAD * (1.15 if emo == "surprised" else 1.0)
            hgt = max(0.12, 1.0 - blink)
            er = c.r(ex - rad, EYE_Y - rad * hgt, rad * 2, rad * 2 * hgt)
            pygame.draw.ellipse(canvas, INK, er.inflate(c.n(2.6), c.n(2.6)))
            pygame.draw.ellipse(canvas, WHITE, er)
            if hgt > 0.35:
                pr = 4.8 if emo != "sad" else 4.0
                px, py = ex + 1.5 + lx * 3.2, EYE_Y + 0.5 + ly * 3.0
                pygame.draw.circle(canvas, INK, c.p(px, py), c.n(pr))
                pygame.draw.circle(canvas, WHITE, c.p(px + 1.6, py - 1.8), c.n(1.7))
            if emo == "sad":
                pygame.draw.line(canvas, INK, c.p(ex - 7, EYE_Y - 13 + (2 if ex == EYE_L else -2)),
                                 c.p(ex + 7, EYE_Y - 13 + (-2 if ex == EYE_L else 2)), c.n(2.6))
        # mouth
        mx, my = 5, -21
        if emo == "happy":
            pygame.draw.ellipse(canvas, INK, c.r(mx - 7, my - 4, 14, 11))
            pygame.draw.rect(canvas, INK, c.r(mx - 7, my - 4, 14, 5))
            pygame.draw.ellipse(canvas, (255, 120, 140), c.r(mx - 4, my + 1.5, 8, 5))
        elif emo == "sad":
            pygame.draw.arc(canvas, INK, c.r(mx - 6, my - 1, 12, 9), 0.3, math.pi - 0.3, c.n(2.6))
        elif emo == "surprised":
            pygame.draw.ellipse(canvas, INK, c.r(mx - 4, my - 4, 8, 9))
        else:
            pygame.draw.arc(canvas, INK, c.r(mx - 6, my - 7, 12, 9), math.pi + 0.35, 2 * math.pi - 0.35, c.n(2.6))

    # ------------------------------------------------------------------ neck
    def _clip_to_body(self, canvas, c, k, draw_fn):
        """Draw onto a body-sized layer and clip it to the body silhouette (perfect fit)."""
        mask = self._body_mask(k)
        layer = pygame.Surface(mask.get_size(), pygame.SRCALPHA)
        x0, y0 = c.p(-32, -60)
        draw_fn(layer, -round(x0), -round(y0))
        layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        canvas.blit(layer, (round(x0), round(y0)))

    def _draw_neck(self, canvas, c, item, st, k):
        if not item:
            return
        if item == "scarf":
            red, red_d = (230, 80, 90), (180, 50, 70)

            def band(l, dx, dy):
                pygame.draw.rect(l, red_d, c.r(-34, -14, 68, 12).move(dx, dy))
                pygame.draw.rect(l, red, c.r(-34, -14, 68, 9).move(dx, dy))
                for sx_ in range(-30, 34, 12):
                    pygame.draw.rect(l, (250, 236, 226), c.r(sx_, -14, 4, 9).move(dx, dy))
            self._clip_to_body(canvas, c, k, band)
            sway = math.sin(st.get("t", 0) * 3) * 2 - st.get("vx", 0) * 0.8
            tail = [(-12, -7), (-4, -7), (-6 + sway * 0.4, 8), (-16 + sway, 9)]
            pygame.draw.polygon(canvas, red_d, c.pts(tail))
            pygame.draw.polygon(canvas, red, c.pts([(x + 1, y) for x, y in tail[:2]] + [(tail[2][0], tail[2][1] - 2), (tail[3][0] + 2, tail[3][1] - 2)]))
        elif item == "bowtie":
            col, dark = (90, 120, 240), (50, 70, 170)
            cx, cy = 6, -15
            pygame.draw.polygon(canvas, dark, c.pts([(cx, cy), (cx - 12, cy - 7), (cx - 12, cy + 7)]))
            pygame.draw.polygon(canvas, dark, c.pts([(cx, cy), (cx + 12, cy - 7), (cx + 12, cy + 7)]))
            pygame.draw.polygon(canvas, col, c.pts([(cx, cy), (cx - 10, cy - 5), (cx - 10, cy + 5)]))
            pygame.draw.polygon(canvas, col, c.pts([(cx, cy), (cx + 10, cy - 5), (cx + 10, cy + 5)]))
            pygame.draw.ellipse(canvas, dark, c.r(cx - 3.5, cy - 4, 7, 8))
        elif item == "bandana":
            col = (230, 70, 80)
            pygame.draw.polygon(canvas, gfx.darker(col, 0.75), c.pts([(-24, -14), (32, -14), (5, 5)]))
            pygame.draw.polygon(canvas, col, c.pts([(-22, -13), (30, -13), (5, 3)]))
            for (x, y) in ((-10, -10), (4, -10), (18, -10), (6, -2), (-2, -6), (12, -6)):
                pygame.draw.circle(canvas, WHITE, c.p(x, y), c.n(1.6))
        elif item == "medal":
            pygame.draw.polygon(canvas, (60, 110, 220), c.pts([(-8, -26), (-2, -26), (6, -10), (2, -8)]))
            pygame.draw.polygon(canvas, (230, 70, 80), c.pts([(16, -26), (22, -26), (9, -8), (6, -10)]))
            pygame.draw.circle(canvas, (200, 140, 20), c.p(5, -5), c.n(8))
            pygame.draw.circle(canvas, (255, 205, 60), c.p(5, -5), c.n(6.5))
            pygame.draw.polygon(canvas, (255, 240, 170), gfx.star_points(*c.p(5, -5), 4.5 * c.k, 2 * c.k))
        elif item == "pearls":
            for i in range(11):
                a = math.pi * (0.12 + 0.76 * i / 10)
                x = 4 + math.cos(a) * -27
                y = -24 + math.sin(a) * 10
                pygame.draw.circle(canvas, (210, 210, 225), c.p(x, y + 0.6), c.n(3.2))
                pygame.draw.circle(canvas, (250, 250, 255), c.p(x, y), c.n(2.9))
                pygame.draw.circle(canvas, WHITE, c.p(x - 0.8, y - 0.9), c.n(1))
        elif item == "lei":
            cols = [(255, 130, 180), (255, 210, 80), (190, 130, 250), (255, 160, 90)]
            for i in range(9):
                a = math.pi * (0.1 + 0.8 * i / 8)
                x = 4 + math.cos(a) * -28
                y = -22 + math.sin(a) * 11
                col = cols[i % len(cols)]
                for j in range(5):
                    aa = j * 2 * math.pi / 5
                    pygame.draw.circle(canvas, col, c.p(x + math.cos(aa) * 2.6, y + math.sin(aa) * 2.6), c.n(2.4))
                pygame.draw.circle(canvas, (255, 240, 160), c.p(x, y), c.n(1.5))

    # ------------------------------------------------------------------ eyewear
    def _draw_eyes_item(self, canvas, c, item, st):
        if not item:
            return
        frame = INK
        if item == "sun":
            for ex in (EYE_L, EYE_R):
                pygame.draw.rect(canvas, frame, c.r(ex - 12.5, EYE_Y - 9.5, 25, 19), border_radius=c.n(6))
                pygame.draw.rect(canvas, (30, 34, 60), c.r(ex - 10.5, EYE_Y - 7.5, 21, 15), border_radius=c.n(5))
                pygame.draw.line(canvas, (120, 130, 180), c.p(ex - 6, EYE_Y - 4), c.p(ex - 1, EYE_Y - 4), c.n(2))
            pygame.draw.line(canvas, frame, c.p(EYE_L + 12, EYE_Y - 3), c.p(EYE_R - 12, EYE_Y - 3), c.n(3))
            self._arms(canvas, c, frame)
        elif item == "shades_gold":
            gold = (230, 170, 40)
            for ex in (EYE_L, EYE_R):
                pygame.draw.polygon(canvas, gold, c.pts([(ex - 13, EYE_Y - 9), (ex + 13, EYE_Y - 9), (ex + 10, EYE_Y + 8), (ex - 10, EYE_Y + 8)]))
                pygame.draw.polygon(canvas, (60, 40, 30), c.pts([(ex - 10.5, EYE_Y - 7), (ex + 10.5, EYE_Y - 7), (ex + 8, EYE_Y + 6), (ex - 8, EYE_Y + 6)]))
                pygame.draw.line(canvas, (255, 220, 150), c.p(ex - 6, EYE_Y - 4), c.p(ex, EYE_Y - 4), c.n(2))
            pygame.draw.line(canvas, gold, c.p(EYE_L + 12, EYE_Y - 6), c.p(EYE_R - 12, EYE_Y - 6), c.n(3))
            self._arms(canvas, c, gold)
        elif item == "nerd":
            def lens(tmp, dx, dy):
                for ex in (EYE_L, EYE_R):
                    pygame.draw.circle(tmp, (200, 230, 255, 70), (c.p(ex, EYE_Y)[0] + dx, c.p(ex, EYE_Y)[1] + dy), c.n(11.5))
            _blend(canvas, c.r(-24, -52, 56, 28), lens)
            for ex in (EYE_L, EYE_R):
                pygame.draw.circle(canvas, frame, c.p(ex, EYE_Y), c.n(12.5), c.n(3))
            pygame.draw.arc(canvas, frame, c.r(EYE_L + 9, EYE_Y - 6, EYE_R - EYE_L - 18, 8), 0.2, math.pi - 0.2, c.n(3))
            self._arms(canvas, c, frame)
        elif item == "heart_glasses":
            pink, dark = (255, 110, 170), (200, 60, 120)
            for ex in (EYE_L, EYE_R):
                pygame.draw.polygon(canvas, dark, gfx.heart_points(*c.p(ex, EYE_Y + 0.5), 29 * c.k))
                pygame.draw.polygon(canvas, pink, gfx.heart_points(*c.p(ex, EYE_Y), 24 * c.k))
                pygame.draw.circle(canvas, (255, 200, 225), c.p(ex - 4, EYE_Y - 3), c.n(2.2))
            pygame.draw.line(canvas, dark, c.p(EYE_L + 11, EYE_Y - 3), c.p(EYE_R - 11, EYE_Y - 3), c.n(3))
            self._arms(canvas, c, dark)
        elif item == "star_glasses":
            gold, dark = (255, 205, 60), (200, 140, 20)
            for ex in (EYE_L, EYE_R):
                pygame.draw.polygon(canvas, dark, gfx.star_points(*c.p(ex, EYE_Y + 0.5), 15 * c.k, 7.5 * c.k))
                pygame.draw.polygon(canvas, gold, gfx.star_points(*c.p(ex, EYE_Y), 13 * c.k, 6.5 * c.k))
                pygame.draw.circle(canvas, (255, 245, 200), c.p(ex - 2, EYE_Y - 3), c.n(2))
            pygame.draw.line(canvas, dark, c.p(EYE_L + 9, EYE_Y - 2), c.p(EYE_R - 9, EYE_Y - 2), c.n(3))
            self._arms(canvas, c, dark)
        elif item == "monocle":
            gold = (220, 170, 50)
            def lens(tmp, dx, dy):
                p = c.p(EYE_R, EYE_Y)
                pygame.draw.circle(tmp, (220, 240, 255, 70), (p[0] + dx, p[1] + dy), c.n(12))
            _blend(canvas, c.r(EYE_R - 14, EYE_Y - 14, 28, 28), lens)
            pygame.draw.circle(canvas, gold, c.p(EYE_R, EYE_Y), c.n(12.5), c.n(2.6))
            pts = [c.p(EYE_R + 9, EYE_Y + 9), c.p(EYE_R + 12, EYE_Y + 18), c.p(EYE_R + 8, EYE_Y + 26)]
            pygame.draw.lines(canvas, gold, False, pts, c.n(1.6))
        elif item == "goggles":
            band = (60, 160, 200)
            pygame.draw.rect(canvas, gfx.darker(band, 0.8), c.r(-33, EYE_Y - 4, 66, 8))
            for ex in (EYE_L, EYE_R):
                pygame.draw.circle(canvas, (40, 110, 150), c.p(ex, EYE_Y), c.n(13.5))
                def lens(tmp, dx, dy, ex=ex):
                    p = c.p(ex, EYE_Y)
                    pygame.draw.circle(tmp, (170, 230, 255, 120), (p[0] + dx, p[1] + dy), c.n(10.5))
                _blend(canvas, c.r(ex - 12, EYE_Y - 12, 24, 24), lens)
                pygame.draw.arc(canvas, WHITE, c.r(ex - 8, EYE_Y - 8, 16, 16), 1.8, 2.8, c.n(2))
        elif item == "retro3d":
            pygame.draw.rect(canvas, WHITE, c.r(EYE_L - 14, EYE_Y - 10, EYE_R - EYE_L + 28, 20), border_radius=c.n(4))
            pygame.draw.rect(canvas, INK, c.r(EYE_L - 14, EYE_Y - 10, EYE_R - EYE_L + 28, 20), c.n(1.5), border_radius=c.n(4))
            pygame.draw.rect(canvas, (230, 90, 100), c.r(EYE_L - 10.5, EYE_Y - 7, 21, 14), border_radius=c.n(3))
            pygame.draw.rect(canvas, (90, 200, 230), c.r(EYE_R - 10.5, EYE_Y - 7, 21, 14), border_radius=c.n(3))
            self._arms(canvas, c, WHITE)
        elif item == "visor":
            def lens(tmp, dx, dy):
                pygame.draw.rect(tmp, (90, 230, 255, 150), c.r(EYE_L - 15, EYE_Y - 8, EYE_R - EYE_L + 30, 16).move(dx, dy), border_radius=c.n(8))
            _blend(canvas, c.r(-30, -52, 66, 30), lens)
            pygame.draw.rect(canvas, (40, 60, 110), c.r(EYE_L - 15, EYE_Y - 8, EYE_R - EYE_L + 30, 16), c.n(2.4), border_radius=c.n(8))
            pygame.draw.line(canvas, WHITE, c.p(EYE_L - 8, EYE_Y - 3), c.p(EYE_L + 6, EYE_Y - 3), c.n(2))

    def _arms(self, canvas, c, col):
        pygame.draw.line(canvas, col, c.p(EYE_L - 12, EYE_Y - 3), c.p(-31, EYE_Y - 5), c.n(2.6))
        pygame.draw.line(canvas, col, c.p(EYE_R + 12, EYE_Y - 3), c.p(31.5, EYE_Y - 5), c.n(2.6))

    # ------------------------------------------------------------------ hats
    def _draw_hat(self, canvas, c, hat, st, behind=False):
        t = st.get("t", 0.0)
        if hat == "bunny":
            if not behind:
                return
            for bx, tilt in ((-12, -0.18), (16, 0.12)):
                cx, cy = bx, -84
                pts_out, pts_in = [], []
                for i in range(24):
                    a = 2 * math.pi * i / 24
                    x, y = math.cos(a) * 8, math.sin(a) * 24
                    xr = x * math.cos(tilt) - y * math.sin(tilt)
                    yr = x * math.sin(tilt) + y * math.cos(tilt)
                    pts_out.append((cx + xr, cy + yr))
                    pts_in.append((cx + xr * 0.55, cy + 3 + yr * 0.7))
                pygame.draw.polygon(canvas, (200, 200, 215), c.pts([(x, y + 1) for x, y in pts_out]))
                pygame.draw.polygon(canvas, (250, 250, 255), c.pts(pts_out))
                pygame.draw.polygon(canvas, (255, 170, 200), c.pts(pts_in))
            return
        if hat == "cat_ears":
            if not behind:
                return
            col = (90, 80, 100)
            for (a, b, tip) in (((-28, -46), (-6, -58), (-24, -76)), ((10, -58), (32, -46), (28, -76))):
                pygame.draw.polygon(canvas, gfx.darker(col, 0.7), c.pts([a, b, tip]))
                pygame.draw.polygon(canvas, col, c.pts([(a[0] + 1.5, a[1] - 1), (b[0] - 1.5, b[1] + 1), (tip[0], tip[1] + 2)]))
                ia = ((a[0] * 0.6 + tip[0] * 0.4), (a[1] * 0.6 + tip[1] * 0.4) + 4)
                ib = ((b[0] * 0.6 + tip[0] * 0.4), (b[1] * 0.6 + tip[1] * 0.4) + 4)
                pygame.draw.polygon(canvas, (255, 160, 190), c.pts([ia, ib, (tip[0], tip[1] + 9)]))
            return
        if behind:
            return
        hx, hy = 2, -58  # head-top anchor (slightly sunk into the body for a snug fit)

        def dome(rx, ry, cx=hx, cy=hy, n=26):
            return [(cx + math.cos(math.pi + math.pi * i / (n - 1)) * rx, cy + math.sin(math.pi + math.pi * i / (n - 1)) * ry) for i in range(n)]

        if hat == "cap":
            red, dark = (230, 72, 80), (176, 44, 60)
            pygame.draw.polygon(canvas, dark, c.pts(dome(27, 22, hx, hy + 1)))
            pygame.draw.polygon(canvas, red, c.pts(dome(25.5, 20.5, hx, hy)))
            pygame.draw.polygon(canvas, dark, c.pts([(hx + 12, hy - 2), (hx + 44, hy - 1), (hx + 42, hy + 4), (hx + 10, hy + 3)]))
            pygame.draw.polygon(canvas, red, c.pts([(hx + 12, hy - 3), (hx + 43, hy - 2), (hx + 41, hy + 2), (hx + 12, hy + 1)]))
            pygame.draw.line(canvas, dark, c.p(hx - 2, hy - 20), c.p(hx - 4, hy), c.n(1.6))
            pygame.draw.circle(canvas, dark, c.p(hx, hy - 21), c.n(3))
            pygame.draw.ellipse(canvas, (255, 150, 150), c.r(hx - 16, hy - 15, 10, 6))
        elif hat == "beanie":
            col, dark = (90, 150, 230), (60, 100, 180)
            pygame.draw.polygon(canvas, dark, c.pts(dome(28, 24, hx, hy + 1)))
            pygame.draw.polygon(canvas, col, c.pts(dome(26.5, 22.5, hx, hy)))
            for i in range(-3, 4):
                pygame.draw.line(canvas, dark, c.p(hx + i * 7, hy - 3), c.p(hx + i * 5.5, hy - 18 + abs(i) * 1.5), c.n(1.2))
            pygame.draw.rect(canvas, dark, c.r(hx - 29, hy - 6, 58, 11), border_radius=c.n(5))
            pygame.draw.rect(canvas, (250, 240, 230), c.r(hx - 28, hy - 6, 56, 9), border_radius=c.n(4))
            pygame.draw.circle(canvas, (230, 230, 240), c.p(hx, hy - 24), c.n(7.5))
            pygame.draw.circle(canvas, WHITE, c.p(hx - 1, hy - 25), c.n(6.5))
        elif hat == "party":
            base = [(hx - 19, hy + 1), (hx + 21, hy + 1), (hx + 2, hy - 48)]
            pygame.draw.polygon(canvas, (220, 120, 200), c.pts(base))
            for i, col in enumerate([(255, 220, 120), (150, 210, 255)]):
                f0, f1 = 0.28 + i * 0.32, 0.42 + i * 0.32
                L0 = (base[0][0] + (base[2][0] - base[0][0]) * f0, base[0][1] + (base[2][1] - base[0][1]) * f0)
                L1 = (base[0][0] + (base[2][0] - base[0][0]) * f1, base[0][1] + (base[2][1] - base[0][1]) * f1)
                R0 = (base[1][0] + (base[2][0] - base[1][0]) * f0, base[1][1] + (base[2][1] - base[1][1]) * f0)
                R1 = (base[1][0] + (base[2][0] - base[1][0]) * f1, base[1][1] + (base[2][1] - base[1][1]) * f1)
                pygame.draw.polygon(canvas, col, c.pts([L0, R0, R1, L1]))
            pygame.draw.polygon(canvas, (160, 70, 150), c.pts(base), c.n(1.6))
            for i in range(7):
                a = i * 2 * math.pi / 7
                pygame.draw.circle(canvas, (255, 240, 120), c.p(hx + 2 + math.cos(a) * 4, hy - 49 + math.sin(a) * 4), c.n(3))
        elif hat == "chef":
            pygame.draw.rect(canvas, (210, 210, 225), c.r(hx - 21, hy - 13, 42, 15), border_radius=c.n(3))
            pygame.draw.rect(canvas, WHITE, c.r(hx - 20, hy - 13, 40, 13), border_radius=c.n(3))
            for (x, y, r) in ((-12, -24, 12), (12, -24, 12), (0, -32, 14)):
                pygame.draw.circle(canvas, (210, 210, 225), c.p(hx + x, hy + y + 1), c.n(r + 1))
            for (x, y, r) in ((-12, -24, 12), (12, -24, 12), (0, -32, 14)):
                pygame.draw.circle(canvas, WHITE, c.p(hx + x, hy + y), c.n(r))
            pygame.draw.rect(canvas, WHITE, c.r(hx - 19, hy - 22, 38, 12))
        elif hat == "cowboy":
            brown, dark = (170, 110, 60), (120, 74, 40)
            pygame.draw.ellipse(canvas, dark, c.r(hx - 44, hy - 7, 88, 15))
            pygame.draw.ellipse(canvas, brown, c.r(hx - 42, hy - 8, 84, 12))
            pygame.draw.polygon(canvas, dark, c.pts([(hx - 21, hy - 3), (hx - 18, hy - 30), (hx - 4, hy - 26), (hx + 2, hy - 31), (hx + 8, hy - 26),
                                                     (hx + 22, hy - 30), (hx + 25, hy - 3)]))
            pygame.draw.polygon(canvas, brown, c.pts([(hx - 19, hy - 4), (hx - 16, hy - 28), (hx - 4, hy - 24), (hx + 2, hy - 29), (hx + 8, hy - 24),
                                                      (hx + 20, hy - 28), (hx + 23, hy - 4)]))
            pygame.draw.rect(canvas, dark, c.r(hx - 20, hy - 10, 44, 6))
        elif hat == "explorer":
            khaki, dark = (226, 200, 140), (170, 140, 90)
            pygame.draw.ellipse(canvas, dark, c.r(hx - 38, hy - 7, 76, 13))
            pygame.draw.ellipse(canvas, khaki, c.r(hx - 36, hy - 8, 72, 10))
            pygame.draw.polygon(canvas, dark, c.pts(dome(25, 25, hx, hy - 2)))
            pygame.draw.polygon(canvas, khaki, c.pts(dome(23.5, 23.5, hx, hy - 3)))
            pygame.draw.rect(canvas, (110, 80, 50), c.r(hx - 24, hy - 9, 48, 6))
            pygame.draw.circle(canvas, dark, c.p(hx, hy - 27), c.n(3))
        elif hat == "headphones":
            band, cup = (70, 80, 110), (240, 90, 120)
            pygame.draw.arc(canvas, band, c.r(-38, -78, 80, 80), 0.15, math.pi - 0.15, c.n(6))
            for cx_ in (-35, 39):
                pygame.draw.rect(canvas, gfx.darker(cup, 0.7), c.r(cx_ - 7, -46, 14, 22), border_radius=c.n(6))
                pygame.draw.rect(canvas, cup, c.r(cx_ - 6, -45, 12, 19), border_radius=c.n(5))
        elif hat == "flower_crown":
            pygame.draw.arc(canvas, (90, 160, 80), c.r(-30, -68, 64, 30), 0.15, math.pi - 0.15, c.n(3))
            cols = [(255, 140, 180), (255, 220, 90), (180, 140, 255), (255, 170, 110), (140, 200, 255)]
            for i in range(5):
                a = math.pi * (0.15 + 0.7 * i / 4)
                fx, fy = 2 + math.cos(a) * 30, -54 - math.sin(a) * 13
                for j in range(5):
                    aa = j * 2 * math.pi / 5 + i
                    pygame.draw.circle(canvas, cols[i], c.p(fx + math.cos(aa) * 4, fy + math.sin(aa) * 4), c.n(3.6))
                pygame.draw.circle(canvas, (255, 236, 150), c.p(fx, fy), c.n(2.5))
        elif hat == "propeller":
            cols = [(240, 90, 90), (255, 210, 80), (90, 170, 240), (110, 200, 120)]
            pts = dome(26, 22, hx, hy)
            n = len(pts)
            for i in range(4):
                seg = [(hx, hy)] + pts[i * (n - 1) // 4:(i + 1) * (n - 1) // 4 + 1]
                pygame.draw.polygon(canvas, cols[i], c.pts(seg))
            pygame.draw.polygon(canvas, INK, c.pts(pts), c.n(1.5))
            pygame.draw.line(canvas, INK, c.p(hx, hy - 22), c.p(hx, hy - 28), c.n(2))
            spin = abs(math.cos(t * 6))  # gentle visual spin (~2 Hz shape change, tiny area)
            pygame.draw.ellipse(canvas, (240, 90, 90), c.r(hx - 18 * spin - 1, hy - 31, 36 * spin + 2, 5))
            pygame.draw.circle(canvas, (255, 210, 80), c.p(hx, hy - 29), c.n(2.6))
        elif hat == "tophat":
            blk, band = (40, 40, 56), (200, 70, 90)
            pygame.draw.ellipse(canvas, blk, c.r(hx - 31, hy - 7, 62, 12))
            pygame.draw.rect(canvas, blk, c.r(hx - 20, hy - 44, 40, 40), border_radius=c.n(3))
            pygame.draw.ellipse(canvas, (64, 64, 84), c.r(hx - 20, hy - 47, 40, 8))
            pygame.draw.rect(canvas, band, c.r(hx - 20, hy - 14, 40, 7))
            pygame.draw.line(canvas, (90, 90, 120), c.p(hx - 14, hy - 40), c.p(hx - 14, hy - 18), c.n(2))
        elif hat == "viking":
            metal, dark, horn = (170, 180, 200), (110, 120, 140), (250, 240, 215)
            for sgn in (-1, 1):
                pts = [(hx + sgn * 20, hy - 10), (hx + sgn * 30, hy - 14), (hx + sgn * 38, hy - 26), (hx + sgn * 38, hy - 40),
                       (hx + sgn * 33, hy - 28), (hx + sgn * 26, hy - 20), (hx + sgn * 20, hy - 18)]
                pygame.draw.polygon(canvas, (200, 190, 160), c.pts(pts))
                pygame.draw.polygon(canvas, horn, c.pts([(x - sgn * 0.8, y - 0.8) for x, y in pts]))
            pygame.draw.polygon(canvas, dark, c.pts(dome(27, 24, hx, hy + 1)))
            pygame.draw.polygon(canvas, metal, c.pts(dome(25.5, 22.5, hx, hy)))
            pygame.draw.rect(canvas, dark, c.r(hx - 27, hy - 6, 54, 8), border_radius=c.n(3))
            for i in range(-2, 3):
                pygame.draw.circle(canvas, (230, 230, 240), c.p(hx + i * 10, hy - 2), c.n(1.5))
            pygame.draw.ellipse(canvas, (230, 236, 250), c.r(hx - 14, hy - 18, 9, 6))
        elif hat == "wizard":
            purple, dark = (120, 80, 210), (80, 50, 150)
            sway = math.sin(t * 2) * 2
            pygame.draw.polygon(canvas, dark, c.pts([(hx - 23, hy), (hx + 27, hy), (hx + 14 + sway, hy - 50), (hx + 20 + sway * 1.5, hy - 58)]))
            pygame.draw.polygon(canvas, purple, c.pts([(hx - 21, hy - 1), (hx + 25, hy - 1), (hx + 13 + sway, hy - 48), (hx + 19 + sway * 1.5, hy - 56)]))
            pygame.draw.ellipse(canvas, dark, c.r(hx - 35, hy - 6, 70, 12))
            pygame.draw.ellipse(canvas, purple, c.r(hx - 33, hy - 7, 66, 9))
            for (x, y, r) in ((-6, -14, 4), (8, -28, 3), (3, -40, 2.5)):
                pygame.draw.polygon(canvas, (255, 220, 90), gfx.star_points(*c.p(hx + x + sway * (-y / 60), hy + y), r * c.k, r * 0.45 * c.k))
        elif hat == "crown":
            gold, dark = (255, 200, 50), (200, 140, 20)
            pts = [(hx - 22, hy + 1), (hx - 22, hy - 20), (hx - 11, hy - 10), (hx, hy - 27), (hx + 11, hy - 10), (hx + 22, hy - 20), (hx + 22, hy + 1)]
            pygame.draw.polygon(canvas, dark, c.pts([(x, y + 1.5) for x, y in pts]))
            pygame.draw.polygon(canvas, gold, c.pts(pts))
            pygame.draw.rect(canvas, dark, c.r(hx - 22, hy - 5, 44, 5))
            for (x, col) in ((-11, (90, 160, 255)), (0, (240, 80, 110)), (11, (90, 210, 140))):
                pygame.draw.circle(canvas, col, c.p(hx + x, hy - 3), c.n(2.8))
            for x, y in ((-22, -20), (0, -27), (22, -20)):
                pygame.draw.circle(canvas, (255, 240, 170), c.p(hx + x, hy + y), c.n(2.6))
        elif hat == "space_helmet":
            def bubble(tmp, dx, dy):
                p = c.p(0, -31)
                pygame.draw.circle(tmp, (180, 225, 255, 55), (p[0] + dx, p[1] + dy), c.n(45))
                pygame.draw.circle(tmp, (220, 240, 255, 200), (p[0] + dx, p[1] + dy), c.n(45), c.n(2.5))
                pygame.draw.arc(tmp, (255, 255, 255, 220), c.r(-36, -70, 50, 50).move(dx, dy), 1.7, 2.9, c.n(4))
            _blend(canvas, c.r(-48, -80, 96, 96), bubble)
            pygame.draw.rect(canvas, (200, 206, 224), c.r(-34, -8, 68, 9), border_radius=c.n(4))
            pygame.draw.rect(canvas, (150, 156, 180), c.r(-34, -8, 68, 9), c.n(1.5), border_radius=c.n(4))
        elif hat == "halo":
            bob = math.sin(t * 2.2) * 2
            def ring(tmp, dx, dy):
                gr = c.r(hx - 20, hy - 26 + bob, 40, 11).move(dx, dy)
                pygame.draw.ellipse(tmp, (255, 230, 120, 70), gr.inflate(c.n(8), c.n(6)), c.n(5))
                pygame.draw.ellipse(tmp, (255, 214, 80, 255), gr, c.n(3.5))
            _blend(canvas, c.r(hx - 28, hy - 34 + bob, 56, 24), ring)
        elif hat == "grad_cap":
            navy, dark = (50, 60, 100), (30, 36, 66)
            pygame.draw.rect(canvas, dark, c.r(hx - 19, hy - 13, 38, 14), border_radius=c.n(3))
            pygame.draw.polygon(canvas, dark, c.pts([(hx - 34, hy - 16), (hx, hy - 28), (hx + 36, hy - 16), (hx + 2, hy - 5)]))
            pygame.draw.polygon(canvas, navy, c.pts([(hx - 32, hy - 17), (hx, hy - 27), (hx + 34, hy - 17), (hx + 2, hy - 7)]))
            sw = math.sin(t * 2.5) * 1.5
            pygame.draw.circle(canvas, (255, 200, 50), c.p(hx + 1, hy - 17), c.n(2.4))
            pygame.draw.line(canvas, (255, 200, 50), c.p(hx + 1, hy - 17), c.p(hx + 26 + sw, hy - 12), c.n(1.8))
            pygame.draw.line(canvas, (255, 200, 50), c.p(hx + 26 + sw, hy - 12), c.p(hx + 27 + sw, hy + 4), c.n(1.8))
            pygame.draw.rect(canvas, (255, 200, 50), c.r(hx + 24.5 + sw, hy + 2, 5, 7), border_radius=c.n(1))

    # ------------------------------------------------------------------ back items
    def _draw_back(self, canvas, c, item, st):
        if not item:
            return
        t = st.get("t", 0.0)
        air = st.get("airborne", False)
        vx = st.get("vx", 0.0)
        flap = math.sin(t * (9 if air else 2.4)) * (0.35 if air else 0.12)
        if item == "cape":
            red, dark = (220, 60, 80), (160, 36, 60)
            sway = math.sin(t * 3) * 3 + min(18, abs(vx) * 2.5) + (6 if air else 0)
            pts = [(-20, -50), (10, -50), (0, 4), (-44 - sway, 6), (-50 - sway * 0.6, -22)]
            pygame.draw.polygon(canvas, dark, c.pts(pts))
            pygame.draw.polygon(canvas, red, c.pts([(-18, -50), (6, -50), (-4, 2), (-42 - sway, 3), (-47 - sway * 0.6, -22)]))
            pygame.draw.circle(canvas, (255, 210, 80), c.p(-16, -48), c.n(3.5))
        elif item == "backpack":
            col, dark = (240, 160, 60), (190, 110, 30)
            pygame.draw.rect(canvas, dark, c.r(-54, -50, 30, 40), border_radius=c.n(8))
            pygame.draw.rect(canvas, col, c.r(-53, -49, 28, 37), border_radius=c.n(7))
            pygame.draw.rect(canvas, dark, c.r(-53, -41, 28, 9), border_radius=c.n(3))
            pygame.draw.rect(canvas, (255, 210, 120), c.r(-49, -27, 18, 10), border_radius=c.n(3))
            pygame.draw.circle(canvas, dark, c.p(-39, -37), c.n(2))
        elif item == "jetpack":
            metal, dark = (180, 190, 210), (110, 120, 145)
            for x in (-50, -40):
                pygame.draw.rect(canvas, dark, c.r(x, -50, 12, 34), border_radius=c.n(5))
                pygame.draw.rect(canvas, metal, c.r(x + 1, -49, 10, 31), border_radius=c.n(4))
                pygame.draw.rect(canvas, (240, 90, 100), c.r(x + 1, -44, 10, 5))
                pygame.draw.polygon(canvas, dark, c.pts([(x + 2, -16), (x + 10, -16), (x + 12, -10), (x, -10)]))
                if air:
                    fl = 6 + math.sin(t * 12 + x) * 1.5  # small, soft flame
                    def flame(tmp, dx, dy, x=x, fl=fl):
                        pygame.draw.polygon(tmp, (255, 170, 60, 210), [(p[0] + dx, p[1] + dy) for p in c.pts([(x + 1, -10), (x + 11, -10), (x + 6, -10 + fl * 2)])])
                        pygame.draw.polygon(tmp, (255, 240, 150, 230), [(p[0] + dx, p[1] + dy) for p in c.pts([(x + 3.5, -10), (x + 8.5, -10), (x + 6, -10 + fl)])])
                    _blend(canvas, c.r(x - 2, -12, 16, 30), flame)
        elif item in ("angel", "phoenix", "butterfly", "dragon_wings"):
            for side, scale_, dark_f in ((1, 0.8, 0.82), (-1, 1.15, 1.0)):
                ax, ay = (-22, -40) if side < 0 else (-8, -46)
                ang = (-0.35 + flap) if side < 0 else (-0.9 - flap * 0.6)
                self._wing(canvas, c, item, ax, ay, ang, scale_, dark_f, t)

    def _wing(self, canvas, c, item, ax, ay, ang, sc, dark_f, t):
        def rot(pts):
            ca, sa = math.cos(ang), math.sin(ang)
            return [(ax + (x * ca - y * sa) * sc, ay + (x * sa + y * ca) * sc) for x, y in pts]

        if item == "angel":
            col = gfx.darker((250, 250, 255), dark_f)
            edge = gfx.darker((200, 210, 235), dark_f)
            for i, (L, Wd) in enumerate(((34, 12), (28, 11), (21, 10))):
                y0 = -4 + i * 8
                pts = rot([(0, y0), (-L * 0.5, y0 - Wd * 0.7), (-L, y0 - Wd * 0.2), (-L * 0.9, y0 + Wd * 0.4), (0, y0 + Wd * 0.6)])
                pygame.draw.polygon(canvas, edge, c.pts(pts))
                pts2 = rot([(0, y0 + 0.8), (-L * 0.5, y0 - Wd * 0.5), (-L + 2, y0 - Wd * 0.1), (-L * 0.88, y0 + Wd * 0.3), (0, y0 + Wd * 0.45)])
                pygame.draw.polygon(canvas, col, c.pts(pts2))
        elif item == "phoenix":
            cols = [(255, 120, 60), (255, 170, 60), (255, 220, 100)]
            for i, (L, Wd) in enumerate(((38, 12), (31, 11), (24, 10))):
                y0 = -4 + i * 8
                col = gfx.darker(cols[i], dark_f)
                pts = rot([(0, y0), (-L * 0.55, y0 - Wd * 0.8), (-L, y0 - Wd * 0.4), (-L * 0.85, y0 + Wd * 0.2),
                           (-L * 0.95, y0 + Wd * 0.5), (0, y0 + Wd * 0.6)])
                pygame.draw.polygon(canvas, gfx.darker(col, 0.8), c.pts(pts))
                pygame.draw.polygon(canvas, col, c.pts(rot([(0, y0 + 1), (-L * 0.55, y0 - Wd * 0.6), (-L + 2, y0 - Wd * 0.3),
                                                                (-L * 0.83, y0 + Wd * 0.2), (0, y0 + Wd * 0.45)])))
        elif item == "butterfly":
            up, lo = gfx.darker((140, 120, 255), dark_f), gfx.darker((255, 150, 200), dark_f)
            pts_u = rot([(0, -2), (-14, -22), (-34, -24), (-36, -8), (-20, 2)])
            pts_l = rot([(0, 2), (-22, 4), (-30, 18), (-14, 22), (-4, 12)])
            pygame.draw.polygon(canvas, gfx.darker(up, 0.7), c.pts(pts_u))
            pygame.draw.polygon(canvas, up, c.pts(rot([(-1, -3), (-14, -20), (-32, -22), (-34, -9), (-20, 0)])))
            pygame.draw.polygon(canvas, gfx.darker(lo, 0.75), c.pts(pts_l))
            pygame.draw.polygon(canvas, lo, c.pts(rot([(-1, 3), (-21, 5), (-28, 17), (-14, 20), (-5, 12)])))
            for (x, y, r) in ((-24, -14, 4), (-17, 10, 3)):
                p = rot([(x, y)])[0]
                pygame.draw.circle(canvas, (255, 250, 220), c.p(*p), c.n(r * sc))
        elif item == "dragon_wings":
            col = gfx.darker((90, 190, 120), dark_f)
            mem = gfx.darker((150, 230, 170), dark_f)
            bone = rot([(0, 0), (-16, -20), (-38, -18)])
            memb = rot([(0, 0), (-16, -20), (-38, -18), (-32, -6), (-26, 0), (-18, 2), (-10, 8)])
            pygame.draw.polygon(canvas, mem, c.pts(memb))
            pygame.draw.lines(canvas, col, False, c.pts(bone), c.n(4))
            for tip in ((-32, -6), (-26, 0), (-18, 2)):
                pygame.draw.line(canvas, col, c.p(*rot([(-16, -20)])[0]), c.p(*rot([tip])[0]), c.n(2))


# ----------------------------------------------------------------------------- pets
def draw_pet(surf, pet, pos, scale, t, facing=1):
    """Small floating companion, ~24 units across. pos = centre in screen px."""
    if not pet:
        return
    k = scale
    x, y = pos
    bob = math.sin(t * 3) * 3 * k

    def P(px, py):
        return (int(x + px * k * facing), int(y + py * k + bob))

    def R(v):
        return max(1, int(v * k))

    def eyes(ex, ey, gap=5, r=2.6, col=INK):
        blink = (t % 3.7) < 0.12
        for sx in (-1, 1):
            if blink:
                pygame.draw.line(surf, col, P(ex + sx * gap - 2, ey), P(ex + sx * gap + 2, ey), R(1.5))
            else:
                pygame.draw.circle(surf, col, P(ex + sx * gap, ey), R(r))
                pygame.draw.circle(surf, WHITE, P(ex + sx * gap + 0.8, ey - 0.9), R(0.9))

    sh = pygame.Surface((R(26), R(8)), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 40), sh.get_rect())
    surf.blit(sh, (x - R(13), y + R(22)))

    if pet == "birdie":
        flap = math.sin(t * 10) * 6
        pygame.draw.circle(surf, (60, 130, 220), P(0, 0), R(12))
        pygame.draw.circle(surf, (90, 170, 250), P(0, -1), R(11))
        pygame.draw.ellipse(surf, (230, 240, 255), (*P(-6, 1), R(12), R(9)))
        pygame.draw.polygon(surf, (70, 140, 230), [P(-4, -2), P(-16, -4 - flap), P(-12, 4)])
        pygame.draw.polygon(surf, (255, 180, 60), [P(10, -2), P(17, 0), P(10, 3)])
        eyes(4, -4, 3.2, 2.2)
    elif pet == "kitty":
        col = (255, 170, 90)
        pygame.draw.polygon(surf, gfx.darker(col, 0.8), [P(-12, -6), P(-9, -19), P(-2, -10)])
        pygame.draw.polygon(surf, gfx.darker(col, 0.8), [P(12, -6), P(9, -19), P(2, -10)])
        pygame.draw.circle(surf, col, P(0, 0), R(13))
        pygame.draw.polygon(surf, (255, 190, 200), [P(-9, -9), P(-8.5, -15), P(-4, -10)])
        pygame.draw.polygon(surf, (255, 190, 200), [P(9, -9), P(8.5, -15), P(4, -10)])
        eyes(0, -2, 5, 2.4)
        pygame.draw.circle(surf, (240, 110, 130), P(0, 3), R(1.6))
        for sy in (-1, 1):
            pygame.draw.line(surf, INK, P(6, 4 + sy), P(15, 3 + sy * 3), R(0.8))
            pygame.draw.line(surf, INK, P(-6, 4 + sy), P(-15, 3 + sy * 3), R(0.8))
    elif pet == "star_sprite":
        gfx.glow(surf, P(0, 0), R(22), (255, 200, 90), 0.5)
        pygame.draw.polygon(surf, (230, 170, 30), gfx.star_points(*P(0, 1), 15 * k, 7.5 * k, 5, -math.pi / 2 + math.sin(t) * 0.15))
        pygame.draw.polygon(surf, (255, 215, 70), gfx.star_points(*P(0, 0), 14 * k, 7 * k, 5, -math.pi / 2 + math.sin(t) * 0.15))
        eyes(0, -1, 3.5, 1.8)
    elif pet == "ghosty":
        s = pygame.Surface((R(30), R(34)), pygame.SRCALPHA)
        pts = [(R(3), R(14))]
        for i in range(7):
            pts.append((R(3 + i * 4), R(30 + (3 if i % 2 else 0) + math.sin(t * 4 + i) * 1.2)))
        pts.append((R(27), R(14)))
        pygame.draw.circle(s, (240, 244, 255, 220), (R(15), R(14)), R(12))
        pygame.draw.polygon(s, (240, 244, 255, 220), pts)
        surf.blit(s, (P(-15, -14)[0] if facing > 0 else P(15, -14)[0] - R(30), P(-15, -14)[1]))
        eyes(0, -2, 4, 2.2)
        pygame.draw.ellipse(surf, INK, (*P(-2, 3), R(4), R(5)))
    elif pet == "robo":
        pygame.draw.line(surf, (120, 130, 150), P(0, -12), P(0, -18), R(1.5))
        prop = abs(math.cos(t * 8))
        pygame.draw.ellipse(surf, (150, 160, 180), (P(0, -19)[0] - R(9 * prop), P(0, -19)[1] - R(1.5), R(18 * prop) + 1, R(3)))
        pygame.draw.circle(surf, (120, 130, 150), P(0, 0), R(13))
        pygame.draw.circle(surf, (190, 200, 220), P(0, -1), R(12))
        pygame.draw.rect(surf, (40, 50, 80), (*P(-8, -6), R(16), R(9)), border_radius=R(4))
        pygame.draw.circle(surf, (90, 230, 255), P(-3, -2), R(2))
        pygame.draw.circle(surf, (90, 230, 255), P(3, -2), R(2))
    elif pet == "fishbowl":
        s = pygame.Surface((R(32), R(32)), pygame.SRCALPHA)
        pygame.draw.circle(s, (170, 220, 255, 110), (R(16), R(16)), R(15))
        pygame.draw.rect(s, (90, 170, 240, 120), (0, R(14), R(32), R(18)))
        mask = pygame.Surface((R(32), R(32)), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255, 255), (R(16), R(16)), R(15))
        s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surf.blit(s, (x - R(16), y - R(16) + bob))
        fx = math.sin(t * 1.5) * 5
        pygame.draw.ellipse(surf, (255, 150, 60), (*P(-5 + fx, 0), R(10), R(7)))
        pygame.draw.polygon(surf, (255, 120, 50), [P(-5 + fx, 3.5), P(-10 + fx, 0), P(-10 + fx, 7)])
        pygame.draw.circle(surf, INK, P(2 + fx, 2.5), R(1.2))
        pygame.draw.circle(surf, (230, 245, 255), P(0, 0), R(15.5), R(1.6))
        pygame.draw.arc(surf, WHITE, (*P(-11, -11), R(14), R(14)), 1.8, 2.8, R(2))
    elif pet == "brain_buddy":
        col = (255, 160, 190)
        for (bx, by, r) in ((-6, -4, 8), (6, -5, 8), (-8, 4, 7), (8, 4, 7), (0, 6, 7), (0, -6, 7)):
            pygame.draw.circle(surf, gfx.darker(col, 0.85), P(bx, by + 0.8), R(r))
        for (bx, by, r) in ((-6, -4, 7.5), (6, -5, 7.5), (-8, 4, 6.5), (8, 4, 6.5), (0, 6, 6.5), (0, -6, 6.5)):
            pygame.draw.circle(surf, col, P(bx, by), R(r))
        pygame.draw.line(surf, gfx.darker(col, 0.7), P(0, -11), P(0, 11), R(1.2))
        eyes(0, 0, 4.5, 2.2)
        pygame.draw.arc(surf, INK, (*P(-3, 3), R(6), R(4)), math.pi + 0.3, 2 * math.pi - 0.3, R(1.2))
    elif pet == "dragonling":
        col = (100, 200, 130)
        flap = math.sin(t * 7) * 5
        pygame.draw.polygon(surf, (150, 230, 170), [P(-4, -4), P(-16, -14 - flap), P(-14, 0)])
        pygame.draw.circle(surf, gfx.darker(col, 0.8), P(0, 1), R(12))
        pygame.draw.circle(surf, col, P(0, 0), R(11))
        pygame.draw.ellipse(surf, (220, 250, 200), (*P(-4, 2), R(10), R(8)))
        pygame.draw.polygon(surf, (255, 220, 120), [P(-5, -10), P(-3, -16), P(-1, -10)])
        pygame.draw.polygon(surf, (255, 220, 120), [P(3, -10), P(5, -16), P(7, -10)])
        eyes(3, -3, 4, 2.2)
