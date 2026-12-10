"""Level entities, procedural stage generation and player physics (fixed 60 Hz step)."""
import math
import random

import pygame

from . import gfx
from .config import WORLDS_DATA, GOLD, WHITE, INK, TEAL, PURPLE, ORANGE, PINK, GREEN
from .zdraw import zd

# Jump physics (60 Hz). Apex ~120 px, flat jump reach ~198 px (tools/reach_check.py measures them);
# gaps are generated well inside that.
GRAVITY = 0.9
JUMP_V = -15.2
MAX_FALL = 15.0
RUN_MAX = 6.2
ACC_GROUND = 1.1
ACC_AIR = 0.7
COYOTE = 7
JUMP_BUFFER = 8
BOUNCE_V = -23.0

# New moves (60 Hz). A crouched explorer is 24 px tall, so it fits the 32 px crawl tunnels a
# standing one (40 px) cannot enter. A jump out of a pool rises ~87 px; banks are 28 px above it.
STAND_H, CROUCH_H = 40, 24
TUNNEL_H = 32
CRAWL_MAX = 2.8
CLIMB_UP, CLIMB_DOWN, CLIMB_SIDE = 3.4, 4.2, 2.0
LADDER_SLACK = 6
SWIM_ACC, SWIM_MAX, SWIM_RUN = 0.5, 3.6, 3.8
WATER_JUMP_V = -12.5
DOWN_BUFFER = 8
DROP_FRAMES = 16


# ----------------------------------------------------------------------------- platforms
_plat_cache = {}


def _plat_surface(kind, w, h, body, top):
    h = min(h, 420)
    key = (kind, w, h, body, top)
    s = _plat_cache.get(key)
    if s is not None:
        return s
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    rad = 12 if h > 30 else 8
    # body with downward darkening
    for y in range(0, h, 4):
        pygame.draw.rect(s, gfx.lerp_col(body, gfx.darker(body, 0.55), y / max(1, h)), (0, y, w, 4))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_top_left_radius=rad, border_top_right_radius=rad)
    s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    rng = random.Random(w * 31 + h)
    if h > 40:  # little pebbles in the dirt
        for _ in range(w // 28):
            px, py = rng.randint(8, w - 8), rng.randint(26, min(h - 6, 160))
            pygame.draw.ellipse(s, gfx.darker(body, 0.78), (px, py, rng.randint(6, 12), rng.randint(4, 7)))
    # top layer (grass / snow / ice ...)
    th = 14 if h > 30 else max(6, h // 2)
    pygame.draw.rect(s, gfx.darker(top, 0.8), (0, 0, w, th + 4), border_top_left_radius=rad, border_top_right_radius=rad)
    pygame.draw.rect(s, top, (0, 0, w, th), border_top_left_radius=rad, border_top_right_radius=rad)
    pygame.draw.line(s, gfx.lighter(top, 0.45), (rad // 2 + 2, 3), (w - rad // 2 - 2, 3), 2)
    if kind == "ground" and h > 40:
        for x in range(6, w - 6, 9):  # grass tufts hanging over the edge
            if rng.random() < 0.6:
                pygame.draw.polygon(s, top, [(x, th + 2), (x + 4, th + 2 + rng.randint(3, 7)), (x + 8, th + 2)])
    # opaque copy with a colour key: far cheaper to blit than per-pixel alpha (phones/web)
    op = pygame.Surface((w, h))
    op.fill((255, 0, 255))
    op.blit(s, (0, 0))
    if pygame.display.get_surface() is not None:
        op = op.convert()
    op.set_colorkey((255, 0, 255), pygame.RLEACCEL)
    s = op
    _plat_cache[key] = s
    if len(_plat_cache) > 400:
        _plat_cache.clear()
    return s


class Platform:
    def __init__(self, x, y, w, h, kind="ground", rng_x=0, speed=1.6, skin=None, rng_y=0, dwell=0, belt=0.0):
        self.rect = pygame.Rect(int(x), int(y), int(w), int(h))
        self.kind = kind
        self.x0 = x
        self.y0 = y
        self.px, self.py = float(x), float(y)
        self.range = rng_x
        self.range_y = rng_y          # lifts: travel upwards from y0 by range_y
        self.speed = speed
        self.dir = 1 if kind != "lift" else -1
        self.dwell = dwell            # frames to wait at each end (time to step on / off)
        self.wait = dwell
        self.skin = skin              # city set-piece look (see setpieces.py)
        self.belt = belt              # conveyor surface speed (px / frame)
        self.dx = 0
        self.dy = 0
        self.timer = 0          # crumble countdown
        self.alpha = 255
        self.gone = False
        self.respawn = 0
        self.used = False       # mystery box hit
        self.bump = 0

    @property
    def solid(self):
        return not self.gone and self.kind != "spike"

    def update(self, speed_mult=1.0):
        self.dx = self.dy = 0
        if self.kind == "moving" and self.range:
            # shuttle between x0 and x0 + range (never back over the previous platform)
            if self.wait > 0:
                self.wait -= 1
            else:
                nx = self.px + self.speed * speed_mult * self.dir
                if nx >= self.x0 + self.range or nx <= self.x0:
                    nx = gfx.clamp(nx, self.x0, self.x0 + self.range)
                    self.dir *= -1
                    self.wait = self.dwell
                self.px = nx
                self.dx = round(nx) - self.rect.x
                self.rect.x = round(nx)
        elif self.kind == "lift" and self.range_y:
            if self.wait > 0:
                self.wait -= 1
            else:
                top = self.y0 - self.range_y
                ny = self.py + self.speed * speed_mult * self.dir
                if ny <= top or ny >= self.y0:
                    ny = gfx.clamp(ny, top, self.y0)
                    self.dir *= -1
                    self.wait = self.dwell
                self.py = ny
                self.dy = round(ny) - self.rect.y
                self.rect.y = round(ny)
        elif self.kind == "crumble":
            if self.timer > 0:
                self.timer -= 1
                if self.timer == 0:
                    self.gone = True
                    self.respawn = 200
            if self.gone:
                # smooth fade-out (never a flicker), then respawn
                self.alpha = max(0, self.alpha - 25)
                self.respawn -= 1
                if self.respawn <= 0:
                    self.gone = False
                    self.alpha = 255
        if self.bump > 0:
            self.bump -= 1

    def step_on(self, relaxed):
        if self.kind == "crumble" and self.timer == 0 and not self.gone:
            self.timer = 75 if relaxed else 54  # warning shake gives children time to react

    def draw(self, surf, cx, cy, scheme):
        x, y = self.rect.x - cx, self.rect.y - cy
        if zd.off(x, y - 60, self.rect.w, min(self.rect.h, 420) + 60, 60):
            return
        if self.skin and self.kind not in ("thin", "rock"):
            from . import setpieces
            if setpieces.draw_platform(surf, self, x, y, scheme):
                return
        if self.kind in ("thin", "rock"):
            from . import moves
            moves.draw_platform(surf, self, x, y, scheme)
            return
        k = self.kind
        if k == "spike":
            for i in range(0, self.rect.w, 22):
                bx = x + i
                zd.polygon(surf, (90, 96, 130), [(bx, y + self.rect.h), (bx + 11, y - 2), (bx + 22, y + self.rect.h)])
                zd.polygon(surf, (200, 206, 230), [(bx + 3, y + self.rect.h), (bx + 11, y + 4), (bx + 13, y + self.rect.h)])
            return
        if k == "ground":
            s = _plat_surface("ground", self.rect.w, self.rect.h, scheme[0], scheme[1])
        elif k == "ice":
            s = _plat_surface("ice", self.rect.w, self.rect.h, (120, 170, 230), (200, 236, 255))
        elif k == "moving":
            s = _plat_surface("moving", self.rect.w, self.rect.h, (214, 130, 50), (255, 190, 90))
        elif k == "crumble":
            s = _plat_surface("crumble", self.rect.w, self.rect.h, (170, 130, 100), (220, 190, 150))
        elif k == "bounce":
            self._draw_bounce(surf, x, y)
            return
        elif k == "box":
            self._draw_box(surf, x, y)
            return
        else:
            s = _plat_surface("ground", self.rect.w, self.rect.h, scheme[0], scheme[1])
        key = ("plat", k, self.rect.w, min(self.rect.h, 420), scheme if k == "ground" else None)
        if k == "crumble" and (self.timer > 0 or self.gone):
            shake = (self.timer % 4 - 2) * 0.6 if self.timer > 0 else 0
            zd.blit(surf, s, (x + shake, y + (0 if not self.gone else (255 - self.alpha) // 8)), key, self.alpha)
        else:
            zd.blit(surf, s, (x, y), key)
        if y + s.get_height() < zd.view_h and self.rect.h > 420:
            zd.rect(surf, gfx.darker(scheme[0], 0.55),
                    (x, y + s.get_height() - 1, self.rect.w, zd.view_h - (y + s.get_height()) + 4))
        if k == "ice":
            zd.icon(surf, "snow", (x + self.rect.w // 2, y + 8), 14, (90, 150, 220))
        elif k == "moving":
            ar = "next" if self.dir > 0 else "back"
            zd.icon(surf, ar, (x + self.rect.w // 2, y + self.rect.h // 2 + 3), 16, (150, 80, 20))
        elif k == "crumble" and not self.gone:
            c = gfx.darker((170, 130, 100), 0.6)
            zd.lines(surf, c, False, [(x + 10, y + 4), (x + 18, y + 12), (x + 14, y + 20)], 2)
            zd.lines(surf, c, False, [(x + self.rect.w - 16, y + 5), (x + self.rect.w - 24, y + 14)], 2)

    def _draw_bounce(self, surf, x, y):
        w = self.rect.w
        squash = 4 if self.bump > 0 else 0
        zd.rect(surf, (120, 60, 110), (x + 4, y + 8, w - 8, self.rect.h - 4), border_radius=6)
        for i in range(3):
            zd.line(surf, (200, 200, 220), (x + 10 + i * (w - 20) // 2, y + 10), (x + 10 + i * (w - 20) // 2, y + self.rect.h), 3)
        zd.rect(surf, (190, 70, 140), (x, y + squash, w, 12 - squash // 2), border_radius=6)
        zd.rect(surf, PINK, (x + 2, y + squash, w - 4, 8 - squash // 2), border_radius=5)

    def _draw_box(self, surf, x, y):
        by = y - (6 if self.bump > 0 else 0)
        r = pygame.Rect(x, by, self.rect.w, self.rect.h)
        col = (190, 140, 70) if self.used else GOLD
        zd.rect(surf, gfx.darker(col, 0.65), r.move(0, 3), border_radius=8)
        zd.rect(surf, col, r, border_radius=8)
        zd.rect(surf, gfx.darker(col, 0.7), r, 3, border_radius=8)
        if not self.used:
            zd.icon(surf, "question", r.center, 28, WHITE)
        else:
            zd.rect(surf, gfx.darker(col, 0.8), r.inflate(-16, -16), border_radius=4)


# ----------------------------------------------------------------------------- pickups & gates
class Coin:
    def __init__(self, x, y):
        self.x, self.y = float(x), float(y)
        self.base_y = y
        self.t = random.uniform(0, 6)
        self.taken = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x) - 12, int(self.y) - 12, 24, 24)

    def update(self, player_rect, magnet=110):
        if self.taken:
            return
        self.t += 0.08
        dx = player_rect.centerx - self.x
        dy = player_rect.centery - self.y
        d = math.hypot(dx, dy)
        if d < magnet and d > 1:
            sp = 4 + (magnet - d) * 0.12
            self.x += dx / d * sp
            self.y += dy / d * sp
            self.base_y = self.y
        else:
            self.y = self.base_y + math.sin(self.t) * 4

    def draw(self, surf, cx, cy):
        if self.taken:
            return
        x, y = self.x - cx, self.y - cy
        if zd.off(x - 13, y - 13, 26, 26, 30):
            return
        w = max(3, int(22 * abs(math.cos(self.t * 0.8))))
        zd.ss_blit(surf, ("coin", w), 26, 26, _coin_painter(w), (x - 13, y - 13))


_coin_painters = {}


def _coin_painter(w):
    """One spin frame of a coin (w = visible width), painted supersampled for smooth edges."""
    p = _coin_painters.get(w)
    if p is None:
        def p(s, k):
            def E(col, cx, cy, ew, eh, width=0):
                r = pygame.Rect(0, 0, max(1, round(ew * k)), max(1, round(eh * k)))
                r.center = (round(cx * k), round(cy * k))
                pygame.draw.ellipse(s, col, r, max(1, round(width * k)) if width else 0)
            E((196, 132, 18), 13, 14, w, 22)
            E(GOLD, 13, 12.5, w, 21)
            if w > 8:
                E((255, 236, 150), 13, 12.5, w / 2, 11, 1.6)
            pygame.draw.circle(s, (255, 250, 220), (round((13 - w / 4) * k), round(8 * k)), max(1, round(2 * k)))
        _coin_painters[w] = p
    return p


LEGACY_GATES = {"question": ("question", PURPLE), "memory": ("cards", TEAL), "reaction": ("bolt", ORANGE)}
BOSS_STYLE = ("crown", (255, 196, 70))


def gate_style(kind):
    """(icon, colour) of a gate: every gate is one exercise family chosen for this child."""
    if kind == "boss":
        return BOSS_STYLE
    from .cognitive.catalog import FAMILIES
    f = FAMILIES.get(kind)
    if f:
        return f["icon"], f["color"]
    return LEGACY_GATES.get(kind, ("question", PURPLE))


class Gate:
    def __init__(self, x, ground_y, kind="question", final=False, boss_hp=0, spec=None, landmark=None):
        self.rect = pygame.Rect(x, ground_y - 130, 70, 130)
        self.kind = kind
        self.final = final
        self.open = False
        self.open_t = 0
        self.t = random.uniform(0, 6)
        self.hp = boss_hp
        self.max_hp = boss_hp
        self.spec = spec or {"family": kind, "level": 3}
        self.landmark = landmark

    def update(self):
        self.t += 1 / 60
        if self.open:
            self.open_t += 1

    def draw(self, surf, cx, cy):
        x, y = self.rect.x - cx, self.rect.y - cy
        if zd.off(x - 140, y - 160, self.rect.w + 280, self.rect.h + 200, 100):
            return
        icon, col = gate_style(self.kind)
        if self.kind == "boss":
            self._draw_boss(surf, x, y)
            return
        fade = 255 if not self.open else max(0, 255 - self.open_t * 8)
        # stone arch pillars
        stone, stone_d = (150, 156, 190), (100, 106, 140)
        for px in (x - 6, x + self.rect.w - 14):
            zd.rect(surf, stone_d, (px, y + 4, 20, self.rect.h - 4), border_radius=6)
            zd.rect(surf, stone, (px + 2, y + 4, 16, self.rect.h - 8), border_radius=5)
        zd.rect(surf, stone_d, (x - 10, y - 8, self.rect.w + 20, 20), border_radius=8)
        zd.rect(surf, stone, (x - 8, y - 8, self.rect.w + 16, 16), border_radius=7)
        if fade > 0:
            # energy field: slow, gentle shimmer (<= 1 Hz, low contrast)
            field = pygame.Surface((self.rect.w - 14, self.rect.h - 10), pygame.SRCALPHA)
            a = int((110 + 25 * math.sin(self.t * 2.0)) * fade / 255)
            field.fill((*col, a))
            for i in range(4):
                yy = (self.t * 30 + i * 32) % field.get_height()
                pygame.draw.line(field, (*gfx.lighter(col, 0.5), int(90 * fade / 255)), (4, yy), (field.get_width() - 4, yy), 2)
            zd.blit(surf, field, (x + 7, y + 8))
            # challenge badge
            bob = math.sin(self.t * 2) * 3
            zd.circle(surf, gfx.darker(col, 0.6), (x + self.rect.w // 2, int(y - 34 + bob) + 3), 22)
            zd.circle(surf, col, (x + self.rect.w // 2, int(y - 34 + bob)), 22)
            zd.circle(surf, WHITE, (x + self.rect.w // 2, int(y - 34 + bob)), 22, 3)
            zd.icon(surf, icon, (x + self.rect.w // 2, int(y - 34 + bob)), 26, WHITE)
            if self.spec.get("new") and not self.open:
                tag = pygame.Rect(0, 0, 66, 28)
                tag.midbottom = (x + self.rect.w // 2, int(y - 58 + bob))
                zd.rect(surf, (200, 130, 20), tag.move(0, 3), border_radius=14)
                zd.rect(surf, GOLD, tag, border_radius=14)
                zd.text(surf, "NEW!", 18, INK, tag.center, "center", "title")
        if self.final:
            zd.text(surf, "FINISH", 20, WHITE, (x + self.rect.w // 2, y - 72), "center", "title", shadow=(0, 0, 0), outline=2)

    def _draw_boss(self, surf, x, y):
        # friendly City Guardian: the city's landmark as a giant living postcard
        z = zd.z
        draw_guardian(surf, self.landmark, (int((x + self.rect.w // 2) * z), int((y + self.rect.h) * z)), self.hp,
                      self.max_hp, self.t, self.open, z)


def draw_guardian(surf, landmark, base, hp, max_hp, t, opened=False, scale=1.0):
    from .art import registry
    cx, by = base
    k = 0.0 if opened else hp / max(1, max_hp)
    bob = math.sin(t * 1.6) * 4
    size = int(170 * scale)
    card = pygame.Rect(0, 0, size, size)
    card.midbottom = (cx, by - 6 + bob)
    pygame.draw.ellipse(surf, (40, 40, 60), (cx - size // 2, by - 14, size, 20))
    pygame.draw.rect(surf, (120, 90, 40), card.move(0, 6), border_radius=size // 8)
    pygame.draw.rect(surf, (250, 246, 232), card, border_radius=size // 8)
    inner = card.inflate(-size // 7, -size // 7)
    surf.blit(gfx.vgrad(inner.w, inner.h, (150, 200, 250), (230, 244, 255)), inner.topleft)
    if landmark:
        ic = registry.icon(landmark, inner.w)
        surf.blit(ic, inner.topleft)
    pygame.draw.rect(surf, (255, 196, 70), card, max(3, size // 30), border_radius=size // 8)
    # face (eyes peek over the top of the card)
    ey = card.y + size * 0.16
    for sx in (-1, 1):
        ex = cx + sx * size * 0.22
        pygame.draw.circle(surf, WHITE, (int(ex), int(ey)), int(size * 0.09))
        pygame.draw.circle(surf, INK, (int(ex), int(ey)), int(size * 0.09), 2)
        if opened:
            pygame.draw.arc(surf, INK, (ex - size * 0.05, ey - size * 0.03, size * 0.1, size * 0.07), 0.3, math.pi - 0.3, 3)
        else:
            pygame.draw.circle(surf, INK, (int(ex + 2), int(ey + 2)), int(size * 0.045))
    # little arms
    for sx in (-1, 1):
        ax = card.centerx + sx * (size // 2 + 4)
        wave = math.sin(t * 3 + sx) * 6
        pygame.draw.line(surf, (250, 246, 232), (ax - sx * 6, card.centery), (ax + sx * 18, card.centery - 20 + wave), 8)
    if not opened and max_hp:
        bw = int(size * 0.9)
        r = pygame.Rect(cx - bw // 2, card.y - 40, bw, 18)
        gfx.progress_bar(surf, r, k, (255, 196, 70), (40, 34, 70), border=WHITE)
        gfx.text(surf, f"City Guardian  {hp}", 18, WHITE, (cx, card.y - 56), "center", "title", shadow=(0, 0, 0), outline=2)


class Zone:
    """Non-solid area: 'updraft' (floats you up), 'gust' (pushes back, on/off), 'water' (splash)."""

    def __init__(self, x, y, w, h, kind, skin=None, power=1.0, period=5.0, on=2.4):
        self.rect = pygame.Rect(int(x), int(y), int(w), int(h))
        self.kind, self.skin, self.power = kind, skin, power
        self.period, self.on = period, on
        self.t = 0.0

    def update(self):
        self.t += 1 / 60

    @property
    def active(self):
        return self.kind != "gust" or (self.t % self.period) < self.on


class Checkpoint:
    def __init__(self, x, ground_y):
        self.x, self.y = x, ground_y
        self.active = False
        self.raise_t = 0

    @property
    def rect(self):
        return pygame.Rect(self.x - 20, self.y - 100, 40, 100)

    def draw(self, surf, cx, cy):
        x, y = self.x - cx, self.y - cy
        if zd.off(x - 30, y - 110, 80, 120, 50):
            return
        zd.rect(surf, (120, 110, 100), (x - 3, y - 90, 6, 90), border_radius=3)
        zd.circle(surf, GOLD, (x, y - 92), 6)
        if self.active and self.raise_t < 30:
            self.raise_t += 1
        k = gfx.ease_out_back(self.raise_t / 30) if self.active else 0
        fy = y - 30 - 50 * k
        col = GREEN if self.active else (170, 170, 190)
        wave = math.sin(pygame.time.get_ticks() * 0.004) * 3
        zd.polygon(surf, col, [(x + 3, fy - 14), (x + 38, fy - 8 + wave), (x + 3, fy + 4)])


# ----------------------------------------------------------------------------- level generation
class Level:
    def __init__(self, cont, country, stage, difficulty, relaxed=False, gate_specs=None, length=1.0, landmark=None):
        self.cont, self.country, self.stage = cont, country, stage
        self.gate_specs = gate_specs or [{"family": "culture_quest", "level": 3}] * 3
        self.length = length
        self.landmark = landmark
        self.diff = difficulty
        self.relaxed = relaxed
        self.platforms = []
        self.coins = []
        self.gates = []
        self.checkpoints = []
        self.zones = []
        self.decor = []               # set-piece props drawn behind the platforms
        self.safe_points = []         # respawn spots at the start of set pieces
        self.hints = []               # where a move is needed: {"rect", "move"} (signs, tips, test bots)
        self.signs = []
        from . import moves
        self.style = moves.stage_style(cont, country, stage)
        self.start = (120, 300)
        from .content import places
        self.city = places.city(cont, country, stage) or {}
        self.country_info = places.country(cont, country) or {}
        cd = WORLDS_DATA[cont][country]
        self.scheme = (cd["plat"], cd["plat_top"])
        self.rng = random.Random(random.getrandbits(32))      # reproducible when tests seed `random`
        self._build()

    def _gap(self, base):
        # max flat jump is ~198 px; keep gaps well inside it (children, not speed-runners)
        g = base + self.diff * 4 + self.stage * 5
        return int(gfx.clamp(g, 70, 140 if not self.relaxed else 115))

    def _coins_arc(self, x0, x1, y, n, h=60):
        for i in range(n):
            t = (i + 0.5) / n
            self.coins.append(Coin(x0 + (x1 - x0) * t, y - 46 - math.sin(t * math.pi) * h))

    def _build(self):
        rng = self.rng
        P = self.platforms
        P.append(Platform(-200, 400, 620, 900))
        x, y = 420, 400
        n_chunks = max(6, int(round((9 + self.cont + self.stage * 2 + min(4, self.diff // 3)) * self.length)))
        specs = self.gate_specs
        n_g = len(specs)
        n_chunks = max(n_chunks, n_g * 2)
        types = ["flat", "gap", "steps_up", "steps_down", "mystery"]
        if self.stage >= 1 or self.cont >= 2:
            types += ["hazard", "moving"]
        if self.stage >= 1 or self.cont >= 3:
            types += ["bounce", "crumble"]
        if self.cont >= 4 or self.stage == 2 or self.cont == 7:
            types += ["ice"]
        gate_at = {int(round((g + 1) * n_chunks / n_g)) - 1 for g in range(n_g)}
        # this stage's style: its signature pieces, spread evenly (see moves.py)
        from . import moves
        style_types = list(moves.STYLES[self.style]["types"])
        first_stage = (self.cont, self.country, self.stage) == (1, 0, 0)
        if first_stage:
            style_types = ["tunnel"]                      # the journey's first stage: one gentle crawl
        sig_at = set()
        if style_types:
            n_sig = 1 if first_stage else max(2, n_chunks // 3)
            for j in range(n_sig):
                sig_at.add(min(n_chunks - 1, int((j + 0.5) * n_chunks / n_sig)))
        # this city's signature set piece (train ride, cable car, temple steps...) once or twice
        from . import setpieces
        sig = self.city.get("signature")
        set_at = set()
        if sig in setpieces.SIGNATURES:
            n_set = 1 if n_chunks < 10 else 2
            for j in range(n_set):
                i = int(round((j + 1) * n_chunks / (n_set + 1)))
                while i in gate_at or (i - 1) in set_at:
                    i += 1
                if 0 < i < n_chunks:
                    set_at.add(i)
        last = None
        gi = 0
        for i in range(n_chunks):
            # only allow chunks that keep the height band sensible (never "clamp" a height
            # afterwards: that could create a step taller than a jump)
            ok = []
            for tp in types:
                if tp == last:
                    continue
                if last in ("crumble", "ice") and tp == "moving":
                    continue    # never make a child wait for a mover on crumbling or slippery ground
                if tp == "steps_down" and y + 180 > 540:
                    continue
                if tp == "steps_up" and y - 195 < 240:
                    continue
                if tp == "bounce" and y - 200 < 200:
                    continue
                ok.append(tp)
            if i in set_at:
                x, y = setpieces.build(self, sig, x, y)
                last = "setpiece"
            else:
                special = [tp for tp in style_types if tp != last and moves.allowed(tp, y)]
                if i in sig_at and not special:
                    special = [tp for tp in moves.NEW_TYPES if moves.allowed(tp, y)][:1]
                if i in sig_at and special:
                    t = rng.choice(special)
                elif special and not first_stage and rng.random() < 0.2:
                    t = rng.choice(special)                   # a little extra style flavour
                else:
                    t = rng.choice(ok or ["flat"])
                last = t
                x, y = self._chunk(t, x, y)
            if i in gate_at and gi < n_g:
                final = gi == n_g - 1
                spec = specs[gi]
                boss = spec["family"] == "boss"
                gw = 300 if not boss else 420
                gap = self._gap(70)
                x += gap
                P.append(Platform(x, y, gw, 900))
                gate = Gate(x + gw // 2 - 35, y, spec["family"], final, len(spec.get("parts", [])) if boss else 0,
                            spec, self.landmark)
                self.gates.append(gate)
                if not final:
                    self.checkpoints.append(Checkpoint(x + gw // 2 + 80, y))
                    self._coins_arc(x + 20, x + gw // 2 - 50, y, 2, 10)
                x += gw
                gi += 1
        self.end_x = x + 400
        P.append(Platform(x + self._gap(60), y, 500, 900))
        self.fall_y = max(p.rect.y for p in P if p.kind != "spike") + 420

    def _chunk(self, t, x, y):
        from . import moves
        if t in moves.CHUNKS:
            return moves.CHUNKS[t](self, x, y)
        P, rng = self.platforms, self.rng
        g = self._gap
        if t == "flat":
            gap = g(70)
            w = rng.randint(340, 480)
            P.append(Platform(x + gap, y, w, 900))
            self._coins_arc(x + gap + 40, x + gap + w - 40, y, 4, 8)
            return x + gap + w, y
        if t == "gap":
            gap = g(110)
            w = rng.randint(220, 320)
            self._coins_arc(x - 40, x + gap + 40, y, 3, 70)
            P.append(Platform(x + gap, y, w, 900))
            return x + gap + w, y
        if t == "steps_up":
            for i in range(3):
                gap = min(g(60) - 20, 110)
                x += gap
                y -= 65
                P.append(Platform(x, y, 150, 900))
                self.coins.append(Coin(x + 75, y - 50))
                x += 150
            return x, y
        if t == "steps_down":
            for i in range(3):
                gap = g(60) - 10
                x += gap
                y += 60
                P.append(Platform(x, y, 160, 900))
                x += 160
            self.coins.append(Coin(x - 80, y - 50))
            return x, y
        if t == "hazard":
            P.append(Platform(x, y + 130, 350 + 140, 24, "spike"))
            P.append(Platform(x, y + 150, 350 + 140, 900))
            for i in range(2):
                px = x + 70 + i * 170
                P.append(Platform(px, y - 20, 110, 28, "ground"))
                self.coins.append(Coin(px + 55, y - 75))
            # next chunk's gap is measured from the second stepping stone
            return x + 350, y
        if t == "moving":
            span = 380 + self.diff * 8
            pw = 130
            speed = 1.1 + self.diff * 0.08
            rng_x = span - pw - 100
            P.append(Platform(x + 50, y, pw, 26, "moving", rng_x=rng_x, speed=speed))
            self.coins.append(Coin(x + 50 + rng_x // 2 + pw // 2, y - 70))
            # next chunk adds its own gap measured from the platform's right-most reach
            return x + 50 + rng_x + pw - 40, y
        if t == "bounce":
            gap = g(40)
            P.append(Platform(x + gap, y, 180, 900))
            P.append(Platform(x + gap + 60, y - 18, 60, 18, "bounce"))
            hx = x + gap + 180 + 60
            ny = y - rng.randint(150, 200)
            P.append(Platform(hx, ny, 260, 900))
            self._coins_arc(x + gap + 90, hx + 60, ny + 20, 4, 120)
            return hx + 260, ny
        if t == "crumble":
            # the chain always starts from a solid rest at the same height (a child can stop, watch
            # the cracks and plan) and each crumble is wide enough that a full-speed, full-height
            # jump from the previous one still lands on it instead of overshooting into the gap
            gap = g(60)
            P.append(Platform(x + gap, y, 160, 900))
            x += gap + 160
            n = 3 + (1 if self.diff > 5 else 0)
            for i in range(n):
                x += 70 + min(24, self.diff * 3)
                P.append(Platform(x, y, 130, 30, "crumble"))
                self.coins.append(Coin(x + 65, y - 55))
                x += 130
            return x, y
        if t == "ice":
            gap = g(60)
            w = rng.randint(420, 560)
            P.append(Platform(x + gap, y, w, 900, "ice"))
            self._coins_arc(x + gap + 60, x + gap + w - 60, y, 5, 10)
            return x + gap + w, y
        if t == "mystery":
            gap = g(60)
            w = 380
            P.append(Platform(x + gap, y, w, 900))
            for i in range(2):
                P.append(Platform(x + gap + 90 + i * 150, y - 150, 52, 52, "box"))
            return x + gap + w, y
        return x + 200, y


# ----------------------------------------------------------------------------- player
def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Player:
    """The explorer. Moves: run, jump (UP), climb ladders and vines (UP / DOWN), crawl through low
    tunnels (hold DOWN), drop through thin platforms (DOWN), swim and dive in pools (UP / DOWN)."""

    def __init__(self, x, y):
        self.rect = pygame.Rect(int(x), int(y), 40, STAND_H)
        self.vx = self.vy = 0.0
        self.fx = float(x)
        self.fy = float(y)
        self.on_ground = False
        self.ground = None
        self.facing = 1
        self.coyote = 0
        self.jump_buf = 0
        self.down_buf = 0
        self.sx = self.sy = 1.0
        self.svx = self.svy = 0.0
        self.t = 0.0
        self.run_phase = 0.0
        self.emotion = "normal"
        self.emotion_t = 0
        self.blink = 0.0
        self.next_blink = 2.5
        self.dead_t = 0
        self.land_flag = 0.0
        self.jumped = False
        self.bounced = False
        self.hit_box = None
        self.launched = False
        # new moves
        self.climbing = False
        self.ladder = None
        self.crouch = False
        self.swimming = False
        self.pool = None
        self.drop_t = 0            # frames during which thin platforms let us fall through
        self.water_jump_t = 0      # frames of a jump out of the water (not slowed by the water)
        self.splash = 0.0          # >0 on the frame we enter / leave water (for effects)
        self.dropped = False
        self.started_climb = False

    def place(self, x, y):
        self.climbing = self.crouch = self.swimming = False
        self.ladder = self.pool = None
        self.drop_t = self.water_jump_t = 0
        self.rect.height = STAND_H
        self.rect.topleft = (int(x), int(y))
        self.fx, self.fy = float(x), float(y)
        self.vx = self.vy = 0.0

    def set_emotion(self, e, frames=70):
        self.emotion = e
        self.emotion_t = frames

    def anim(self):
        """Animation state passed to the Avatar renderer."""
        return {"t": self.t, "emotion": self.emotion, "blink": self.blink,
                "look": (gfx.clamp(self.vx / 5, -1, 1) * self.facing, gfx.clamp(self.vy / 10, -1, 1)),
                "moving": abs(self.vx) > 0.6 or (self.climbing and abs(self.vy) > 0.5),
                "airborne": not self.on_ground and not self.climbing, "run_phase": self.run_phase,
                "vx": abs(self.vx), "climbing": self.climbing, "swimming": self.swimming, "crouch": self.crouch}

    # ------------------------------------------------------------------ helpers
    def _set_height(self, h):
        if self.rect.height != h:
            b = self.rect.bottom
            self.rect.height = h
            self.rect.bottom = b
            self.fy = float(self.rect.y)

    @staticmethod
    def _blocked(rect, platforms):
        """Would `rect` overlap something solid? (thin platforms never block)"""
        for p in platforms:
            if p.solid and p.kind != "thin" and rect.colliderect(p.rect):
                return True
        return False

    def _ladder_at(self, zones):
        cx = self.rect.centerx
        for z in zones:
            if z.kind == "ladder" and z.rect.x - LADDER_SLACK <= cx <= z.rect.right + LADDER_SLACK \
                    and self.rect.bottom >= z.rect.top - 2 and self.rect.top <= z.rect.bottom:
                return z
        return None

    def _pool_at(self, zones):
        cx, cy = self.rect.centerx, self.rect.centery
        for z in zones:
            if z.kind == "pool" and z.rect.x <= cx <= z.rect.right and z.rect.top < cy <= z.rect.bottom + 8:
                return z
        return None

    def _bank_ahead(self, platforms):
        """A solid side we could climb out onto, right next to us while swimming at the surface."""
        probe = pygame.Rect(self.rect.right if self.facing > 0 else self.rect.x - 8, self.rect.y - 4, 8,
                            self.rect.h)
        for p in platforms:
            if p.solid and p.kind != "thin" and probe.colliderect(p.rect) \
                    and 0 <= self.rect.bottom - p.rect.top <= 70:
                return True
        return False

    def _start_climb(self, ladder):
        self.climbing = True
        self.ladder = ladder
        self.started_climb = True
        self.vx = self.vy = 0.0
        self.crouch = False
        self._set_height(STAND_H)
        self.jump_buf = 0
        self.coyote = 0
        self.on_ground = False

    # ------------------------------------------------------------------ step
    def update(self, left, right, jump_held, platforms, relaxed=False, zones=(), down=False):
        """One 60 Hz step. jump_held = UP is held, down = DOWN is held; the presses themselves
        arrive through jump_buf / down_buf (set by the scene), which makes them forgiving."""
        self.t += 1 / 60
        self.jumped = self.bounced = self.dropped = self.started_climb = False
        self.hit_box = None
        self.land_flag = 0.0
        self.splash = 0.0
        if self.emotion_t > 0:
            self.emotion_t -= 1
            if self.emotion_t == 0:
                self.emotion = "normal"
        self.next_blink -= 1 / 60
        if self.next_blink <= 0:
            self.blink = min(1.0, self.blink + 0.35)
            if self.blink >= 1.0:
                self.next_blink = 2.5 + (self.t * 7.3 % 2.5)
        else:
            self.blink = max(0.0, self.blink - 0.25)
        down_press = self.down_buf > 0
        if self.down_buf > 0:
            self.down_buf -= 1
        if self.drop_t > 0:
            self.drop_t -= 1
        if self.water_jump_t > 0:
            self.water_jump_t -= 1

        # ---- where are we? (ladders and pools)
        ladder = self._ladder_at(zones)
        if self.climbing and ladder is not self.ladder:
            self.climbing = False                                   # stepped off the side
        pool = None if self.climbing else self._pool_at(zones)
        was_swim = self.swimming
        self.swimming = pool is not None and self.water_jump_t == 0
        self.pool = pool
        if self.swimming and not was_swim:
            self.splash = max(1.0, abs(self.vy))
            self.vy *= 0.3                                          # the water slows a fall gently
            self.vx *= 0.6
            self.crouch = False
            self._set_height(STAND_H)
        elif was_swim and not self.swimming and self.water_jump_t == 0 and pool is None:
            self.splash = 0.5

        if not self.climbing and ladder is not None and not self.swimming:
            feet = self.rect.bottom
            if jump_held and feet > ladder.rect.top + 2:
                self._start_climb(ladder)                           # UP at a ladder: climb, don't jump
            elif (down or down_press) and ladder.rect.top - 6 <= feet < ladder.rect.bottom - 12:
                self._start_climb(ladder)                           # DOWN at the top: climb down
                self.drop_t = DROP_FRAMES                           # through the plank at the top

        ice = self.on_ground and self.ground is not None and self.ground.kind == "ice"
        if self.climbing:
            self._climb_input(left, right, jump_held, down)
        elif self.swimming:
            self._swim_input(left, right, jump_held, down, platforms)
        else:
            self._ground_input(left, right, jump_held, down, down_press, platforms, relaxed, ice)

        # gentle forces: warm updrafts (kites / lanterns) and wind gusts on bridges
        if not self.climbing and not self.swimming:
            for z in zones:
                if z.kind in ("updraft", "gust") and z.active and self.rect.colliderect(z.rect):
                    if z.kind == "updraft":
                        self.vy = max(-5.5, self.vy - 1.5 * z.power)
                        self.launched = True          # releasing jump never cuts the float short
                    else:
                        self.vx -= 0.2 * z.power      # always pushes back towards solid ground

        # carry with moving platforms, lifts and conveyor belts
        if self.on_ground and self.ground is not None:
            gk = self.ground.kind
            if gk in ("moving", "lift"):
                self.fx += self.ground.dx
                self.fy += self.ground.dy
            elif gk == "conveyor":
                self.fx += self.ground.belt

        self._move_x(platforms)
        self._move_y(platforms, relaxed)

        # squash & stretch spring (crouching squashes the explorer down for a crawl)
        tx, ty = (1.22, 0.6) if self.crouch else (1.0, 1.0)
        for attr, vattr, target in (("sx", "svx", tx), ("sy", "svy", ty)):
            v = getattr(self, vattr) + (target - getattr(self, attr)) * 0.28
            v *= 0.62
            setattr(self, vattr, v)
            setattr(self, attr, getattr(self, attr) + v)
        if self.on_ground and abs(self.vx) > 0.6:
            self.run_phase += abs(self.vx) * 0.09

    # ------------------------------------------------------------------ the three ways of moving
    def _ground_input(self, left, right, jump_held, down, down_press, platforms, relaxed, ice):
        ground_thin = self.on_ground and self.ground is not None and self.ground.kind == "thin"
        if ground_thin and down_press:
            self.drop_t = DROP_FRAMES                               # DOWN on a thin platform: drop through
            self.on_ground = False
            self.ground = None
            self.vy = 1.5
            self.dropped = True
            ground_thin = False
        if self.on_ground and down and not ground_thin:
            self.crouch = True
        elif self.crouch:
            stand = pygame.Rect(self.rect.x, self.rect.bottom - STAND_H, self.rect.w, STAND_H)
            if not self._blocked(stand, platforms):
                self.crouch = False                                 # stand up only where there is room
        self._set_height(CROUCH_H if self.crouch else STAND_H)

        acc = ACC_GROUND if self.on_ground else ACC_AIR
        if ice:
            acc *= 0.35
        run_max = (CRAWL_MAX if self.crouch else RUN_MAX) * (0.9 if relaxed else 1.0)
        if left and not right:
            self.vx -= acc
            self.facing = -1
        elif right and not left:
            self.vx += acc
            self.facing = 1
        else:
            fr = 0.97 if ice else (0.78 if self.on_ground else 0.92)
            self.vx *= fr
            if abs(self.vx) < 0.08:
                self.vx = 0.0
        self.vx = _clamp(self.vx, -run_max, run_max)

        # jump (buffer + coyote time make it forgiving for young players)
        if self.jump_buf > 0:
            self.jump_buf -= 1
            if self.on_ground or self.coyote > 0:
                headroom = True
                if self.crouch:
                    stand = pygame.Rect(self.rect.x, self.rect.bottom - STAND_H, self.rect.w, STAND_H)
                    headroom = not self._blocked(stand, platforms)
                if headroom:
                    self.crouch = False
                    self._set_height(STAND_H)
                    self.vy = JUMP_V
                    self.on_ground = False
                    self.coyote = 0
                    self.jump_buf = 0
                    self.sx, self.sy = 0.72, 1.32
                    self.jumped = True
        if self.vy >= 0:
            self.launched = False
        if not jump_held and self.vy < -5 and not self.launched:
            self.vy *= 0.8  # variable jump height (bounce-pad launches are never cut short)
        self.vy = min(MAX_FALL, self.vy + GRAVITY)

    def _climb_input(self, left, right, jump_held, down):
        if self.jump_buf > 0 and (left or right):
            # hop off sideways
            self.climbing = False
            self.jump_buf = 0
            self.vy = JUMP_V * 0.75
            self.vx = (-1 if left else 1) * RUN_MAX * 0.6
            self.facing = -1 if left else 1
            self.jumped = True
            return
        self.jump_buf = 0
        self.vy = -CLIMB_UP if jump_held else (CLIMB_DOWN if down else 0.0)
        self.vx = -CLIMB_SIDE if (left and not right) else (CLIMB_SIDE if (right and not left) else 0.0)
        if self.vx:
            self.facing = 1 if self.vx > 0 else -1
        elif self.vy and self.ladder is not None:                   # slide to the middle of the rungs
            dx = self.ladder.rect.centerx - self.rect.centerx
            self.fx += _clamp(dx * 0.25, -2.0, 2.0)
        if self.vy:
            self.run_phase += 0.22

    def _swim_input(self, left, right, jump_held, down, platforms):
        if left and not right:
            self.vx -= 0.35
            self.facing = -1
        elif right and not left:
            self.vx += 0.35
            self.facing = 1
        else:
            self.vx *= 0.9
        self.vx = _clamp(self.vx, -SWIM_RUN, SWIM_RUN)
        surface = self.pool.rect.top
        if jump_held:
            self.vy -= SWIM_ACC
        elif down:
            self.vy += SWIM_ACC
        else:                                                       # float gently up, head above water
            self.vy += -0.2 if self.rect.centery > surface + 4 else 0.12
        self.vy = _clamp(self.vy * 0.94, -SWIM_MAX, SWIM_MAX)
        at_surface = self.rect.top <= surface + 10
        if at_surface and (self.jump_buf > 0 or (jump_held and self._bank_ahead(platforms))):
            self.vy = WATER_JUMP_V                                  # spring out of the water
            self.water_jump_t = 16
            self.swimming = False
            self.jump_buf = 0
            self.jumped = True
            self.splash = 4.0
        else:
            self.jump_buf = max(0, self.jump_buf - 1)
        self.run_phase += 0.1 + abs(self.vx) * 0.04

    # ------------------------------------------------------------------ collisions
    def _move_x(self, platforms):
        self.fx += self.vx
        self.rect.x = round(self.fx)
        for p in platforms:
            if not p.solid or p.kind == "thin" or not self.rect.colliderect(p.rect):
                continue
            if p.kind == "box" and self.rect.bottom <= p.rect.top + 8:
                continue
            if self.on_ground and 0 <= self.rect.bottom - p.rect.top <= 20:
                # small ledge (e.g. a bounce pad): step up instead of being blocked
                self.rect.bottom = p.rect.top
                self.fy = float(self.rect.y)
                continue
            if self.vx > 0 and self.rect.right - self.vx <= p.rect.left + 2:
                self.rect.right = p.rect.left
                self.vx = 0
            elif self.vx < 0 and self.rect.left - self.vx >= p.rect.right - 2:
                self.rect.left = p.rect.right
                self.vx = 0
            elif self.vx == 0 and self.climbing:
                continue
            else:  # embedded (e.g. moving platform pushed into us): resolve vertically below
                continue
            self.fx = float(self.rect.x)

    def _move_y(self, platforms, relaxed):
        was_ground = self.on_ground
        prev_vy = self.vy
        prev_bottom = self.rect.bottom
        self.fy += self.vy
        self.rect.y = round(self.fy)
        self.on_ground = False
        self.ground = None
        ladder = self.ladder if self.climbing else None
        if ladder is not None and self.vy < 0 and self.rect.bottom <= ladder.rect.top:
            # reached the top of the ladder: step onto the plank / ledge at its top
            self.rect.bottom = ladder.rect.top
            self.fy = float(self.rect.y)
            self.climbing = False
            self.vy = 0.0
        for p in platforms:
            if not p.solid or not self.rect.colliderect(p.rect):
                continue
            if p.kind == "thin":
                # one-way: only from above, never while climbing or dropping through
                if self.climbing or self.drop_t > 0 or self.vy < 0 or prev_bottom > p.rect.top + 4:
                    continue
                self.rect.bottom = p.rect.top
                self.vy = 0
                self.on_ground = True
                self.ground = p
                self.fy = float(self.rect.y)
                continue
            if self.vy >= 0 and self.rect.bottom - self.vy <= p.rect.top + 10:
                self.rect.bottom = p.rect.top
                if p.kind == "bounce" and not self.climbing:
                    self.vy = BOUNCE_V
                    self.launched = True
                    self.bounced = True
                    p.bump = 10
                    self.sx, self.sy = 0.7, 1.35
                else:
                    self.vy = 0
                    self.on_ground = True
                    self.ground = p
                    p.step_on(relaxed)
                    if self.climbing:
                        self.climbing = False                       # climbed down onto the floor
            elif self.vy < 0 and self.rect.top - self.vy >= p.rect.bottom - 10:
                self.rect.top = p.rect.bottom
                self.vy = 1 if not self.climbing and not self.swimming else 0
                if p.kind == "box" and not p.used:
                    p.used = True
                    p.bump = 10
                    self.hit_box = p
            self.fy = float(self.rect.y)
        if self.on_ground and not was_ground:
            self.land_flag = prev_vy
            if prev_vy > 6:
                self.sx, self.sy = 1.3, 0.72
        if was_ground and not self.on_ground and self.vy >= 0 and not self.climbing:
            self.coyote = COYOTE
        elif self.coyote > 0:
            self.coyote -= 1
