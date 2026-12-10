"""On-screen multi-touch controls for phones/tablets: four arrow buttons.

    left thumb:  LEFT  RIGHT        (walk / run)
    right thumb: UP    (top)        jump, climb up, swim up
                 DOWN  (bottom)     crawl, climb down, drop through thin platforms, dive

Positions are whole-screen coordinates: on wide phones the buttons sit at the real screen edges
(under the thumbs), outside the 1280x720 stage the rest of the UI uses. "Left-handed layout"
mirrors the two pairs."""
import pygame

from . import gfx
from .config import H, SW, OX, WHITE

SIZE = {"small": 0.8, "medium": 1.0, "large": 1.2}
NAMES = ("left", "right", "up", "down")
_pads = {}


def _pad(r, pressed):
    """The translucent round button behind an arrow (drawn once per size/state, then reused)."""
    key = (r, pressed)
    s = _pads.get(key)
    if s is None:
        ss = 3                                         # supersampled: smooth edges
        big = pygame.Surface(((r * 2 + 8) * ss, (r * 2 + 8) * ss), pygame.SRCALPHA)
        c = ((r + 4) * ss, (r + 4) * ss)
        pygame.draw.circle(big, (20, 24, 50, 130 if pressed else 85), c, r * ss)
        pygame.draw.circle(big, (255, 255, 255, 210 if pressed else 130), c, r * ss, 4 * ss)
        s = pygame.transform.smoothscale(big, (r * 2 + 8, r * 2 + 8))
        _pads[key] = s
    return s


def _arrow(surf, name, c, r):
    """A bold chevron pointing left / right / up / down."""
    cx, cy = c
    k = r / 70
    a, b = 24 * k, 14 * k
    pts = {"left": [(cx + b, cy - a), (cx - b, cy), (cx + b, cy + a)],
           "right": [(cx - b, cy - a), (cx + b, cy), (cx - b, cy + a)],
           "up": [(cx - a, cy + b), (cx, cy - b), (cx + a, cy + b)],
           "down": [(cx - a, cy - b), (cx, cy + b), (cx + a, cy - b)]}[name]
    w = max(4, int(10 * k))
    pygame.draw.lines(surf, WHITE, False, pts, w)
    for p in (pts[0], pts[1], pts[2]):                # round the line joints and ends
        gfx.aacircle(surf, WHITE, p, w / 2)


class TouchControls:
    def __init__(self, app):
        self.app = app
        self.fingers = {}
        self.edges = {"up": False, "down": False}
        self.seen_touch = False

    @property
    def enabled(self):
        mode = self.app.settings.get("touch_controls", "auto")
        if mode == "on":
            return True
        if mode == "off":
            return False
        return self.seen_touch or self.app.is_touch

    def layout(self):
        k = SIZE.get(self.app.settings.get("button_size", "medium"), 1.0)
        r_move, r_up, r_down = int(64 * k), int(72 * k), int(64 * k)
        m = 24
        left_c = (m + r_move + 8, H - m - r_move - 10)
        right_c = (left_c[0] + r_move * 2 + 28, left_c[1])
        vx = SW - m - r_up - 10
        down_c = (vx, H - m - r_down - 8)
        up_c = (vx, down_c[1] - r_down - r_up - 20)
        if self.app.settings.get("left_handed"):
            up_c, down_c = (SW - up_c[0], up_c[1]), (SW - down_c[0], down_c[1])
            right_c = (SW - left_c[0], left_c[1])
            left_c = (right_c[0] - r_move * 2 - 28, right_c[1])
        return {"left": (left_c, r_move), "right": (right_c, r_move), "up": (up_c, r_up), "down": (down_c, r_down)}

    def feed(self, e):
        if e.type == pygame.FINGERDOWN:
            self.seen_touch = True
            p = (e.x * SW, e.y * H)
            self.fingers[e.finger_id] = p
            for n in ("up", "down"):
                if self._in(n, p):
                    self.edges[n] = True
        elif e.type == pygame.FINGERMOTION:
            if e.finger_id in self.fingers:
                p = (e.x * SW, e.y * H)
                old = self.fingers[e.finger_id]
                for n in ("up", "down"):                # sliding a thumb onto UP / DOWN also counts
                    if self._in(n, p) and not self._in(n, old):
                        self.edges[n] = True
                self.fingers[e.finger_id] = p
        elif e.type == pygame.FINGERUP:
            self.fingers.pop(e.finger_id, None)

    def _in(self, name, p, slack=1.2):
        (cx, cy), r = self.layout()[name]
        return (p[0] - cx) ** 2 + (p[1] - cy) ** 2 <= (r * slack) ** 2

    def _points(self):
        pts = list(self.fingers.values())
        ui = self.app.ui
        if not self.seen_touch and ui.down and not ui.finger_mode:  # desktop testing with a mouse
            pts.append((ui.pos[0] + OX, ui.pos[1]))
        return pts

    def state(self):
        """(left, right, up_held, up_pressed_now, down_held, down_pressed_now)"""
        if not self.enabled:
            self.edges = {"up": False, "down": False}
            return False, False, False, False, False, False
        pts = self._points()
        held = {n: any(self._in(n, p) for p in pts) for n in NAMES}
        ui = self.app.ui
        if not self.seen_touch and ui.pressed:
            mp = (ui.pos[0] + OX, ui.pos[1])
            for n in ("up", "down"):
                if self._in(n, mp):
                    self.edges[n] = True
        up_e, down_e = self.edges["up"], self.edges["down"]
        self.edges = {"up": False, "down": False}
        return held["left"], held["right"], held["up"], up_e, held["down"], down_e

    def blocks(self, pos):
        """True if a stage position is covered by a control (so taps there aren't UI clicks)."""
        pos = (pos[0] + OX, pos[1])
        return self.enabled and any(self._in(n, pos, 1.0) for n in NAMES)

    def reset(self):
        self.fingers.clear()
        self.edges = {"up": False, "down": False}

    def draw(self, surf):
        if not self.enabled:
            return
        pts = self._points()
        lay = self.layout()
        for name in NAMES:
            (cx, cy), r = lay[name]
            pressed = any(self._in(name, p) for p in pts)
            gfx.put(surf, _pad(r, pressed), (cx - r - 4, cy - r - 4))
            if name in ("up", "down"):
                _arrow(surf, name, (cx, cy - 10 * r / 70), r)
                gfx.text(surf, "UP" if name == "up" else "DOWN", max(19, int(19 * r / 64)), WHITE,
                         (cx, cy + 30 * r / 70), "center", "title")
            else:
                _arrow(surf, name, (cx, cy), r)
