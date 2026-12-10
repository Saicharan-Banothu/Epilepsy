"""Exercise framework.

Every gate challenge in a stage and every baseline task of the Explorer Check-in is an
Exercise: a short activity built on a validated research paradigm (see cognitive/catalog.py).

Lifecycle:  intro (instructions, read aloud) -> play (trials) -> outro (gentle feedback) -> finished

Every exercise produces a STANDARD RESULT dict (CognitiveEngine.ingest_exercise consumes it):
    family, skill, level, mode, score (0..1), passed, rts [ms], targets, hits, omissions,
    nontargets, commissions, trials, correct, lapses, false_starts, duration_s, city, + extras

Child-safety rules built into the framework
    * attention / inhibition / speed / feelings tasks never block progress (always_pass)
    * long pauses may be absence seizures: they are never punished - the task pauses with a
      friendly "Welcome back!" and repeats the item; the pause is logged for the parent report
    * no flashing: stimuli scale/fade in gently, feedback uses soft colours (WCAG 2.3.1)
"""
import math
import random

import pygame

from .. import gfx, host
from ..art import registry, critters
from ..art.pen import mix
from ..cognitive import catalog
from ..config import W, H, SW, OX, WHITE, INK, INK_SOFT, GOLD, STAR, GREEN, PAPER, TEAL, GRAY_DARK
from ..content import places

NAVY = (22, 26, 58)
DT = 1 / 60


# ============================================================================= place context
class Ctx:
    """Where an exercise happens: theme colours, guide animal and local content."""
    _bd_cache = {}

    def __init__(self, cont=None, country=None, stage=None, guide=None):
        self.place = (cont, country, stage)
        self.camp = cont is None
        self.city = (places.city(cont, country, stage) or {}) if not self.camp else {}
        self.ctry = (places.country(cont, country) or {}) if not self.camp else {}
        self.cont = cont
        self.country_idx = country
        self.city_name = self.city.get("name", "Explorer Camp")
        self.country_name = self.ctry.get("name", "")
        self.guide = guide or self.ctry.get("guide", "panda")
        self.guide_name = critters.guide_name(self.guide)
        cols = self.ctry.get("colors", ((80, 130, 230), (250, 196, 70)))
        self.col1, self.col2 = tuple(cols[0]), tuple(cols[1])
        if self.camp:
            self.col1, self.col2 = (70, 140, 230), (120, 90, 210)
        self.landmark = self.city.get("landmark", "hills_green")
        self.scene = list(self.city.get("scene", []))
        self.currency = self.ctry.get("currency", "coins")
        self.hello = self.ctry.get("hello", "Hello!")
        self.accent = self._accent()

    def _accent(self):
        """A bright, readable accent colour from the flag (avoid near-black / near-white)."""
        for c in (self.col1, self.col2):
            lum = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
            if 60 < lum < 215:
                return c
        return (90, 150, 240)

    def landmarks_nearby(self, n=6, rng=None):
        """Other landmark keys from the same continent (distractors for stamps/search)."""
        rng = rng or random
        keys = []
        for (c, k, s), d in places.CITIES.items():
            if (self.camp or c == self.cont) and d.get("landmark") != self.landmark:
                key = d.get("landmark")
                if key and registry.get(key) and key not in keys:
                    keys.append(key)
        rng.shuffle(keys)
        return keys[:n]

    def backdrop(self):
        key = self.place
        s = Ctx._bd_cache.get(key)
        if s is not None:
            return s
        top = mix(self.col1, NAVY, 0.74)
        bot = mix(self.col2, NAVY, 0.82)
        # screen wide (wide phones), the landmarks placed for the 1280 stage in the middle
        s = gfx.vgrad(SW, H, top, bot).copy()
        layer = pygame.Surface((SW, H), pygame.SRCALPHA)
        entry = registry.get(self.landmark)
        if entry:
            _, w, h = entry
            sc = min(620 / w, 440 / h)
            registry.draw(layer, self.landmark, OX + W * 0.74, H + 4, sc, mono=gfx.lighter(top, 0.22))
        for i, k in enumerate(self.scene[:1]):
            e = registry.get(k)
            if e and k != self.landmark:
                registry.draw(layer, k, OX + W * 0.2, H + 4, min(520 / e[1], 260 / e[2]), mono=gfx.lighter(top, 0.14))
        layer.set_alpha(120)
        s.blit(layer, (0, 0))
        # bunting in the country's colours
        pts = [(x, 6 + 10 * math.sin(x / SW * math.pi)) for x in range(0, SW + 1, 40)]
        pygame.draw.lines(s, (220, 220, 230), False, pts, 2)
        for i, (x, y) in enumerate(pts[:-1]):
            col = self.col1 if i % 2 == 0 else self.col2
            pygame.draw.polygon(s, mix(col, top, 0.25), [(x + 6, y + 1), (x + 34, y + 3), (x + 20, y + 24)])
        if pygame.display.get_surface() is not None:
            s = s.convert()
        if len(Ctx._bd_cache) > 6:
            Ctx._bd_cache.clear()
        Ctx._bd_cache[key] = s
        return s


# ============================================================================= drawing helpers
_stamp_cache = {}


def stamp(surf, key, center, size, frame=(250, 248, 240), tint=None):
    """Postage-stamp card with a landmark (cached)."""
    size = int(size)
    ck = (key, size, frame, tint)
    s = _stamp_cache.get(ck)
    if s is None:
        top = tint or (150, 196, 245)
        s = registry.postcard(key, size, top, gfx.lighter(top, 0.6))
        if frame != (250, 248, 240):
            edge = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            pygame.draw.rect(edge, frame, edge.get_rect(), max(4, size // 14), border_radius=size // 10)
            s = s.copy()
            s.blit(edge, (0, 0))
        if len(_stamp_cache) > 160:
            _stamp_cache.clear()
        _stamp_cache[ck] = s
    surf.blit(s, s.get_rect(center=(int(center[0]), int(center[1]))))


def soft_ring(surf, center, r, col, width=5):
    pygame.draw.circle(surf, col, (int(center[0]), int(center[1])), int(r), width)


def speech_bubble(surf, text, anchor, size=25, max_w=360, col=(255, 255, 255)):
    lines = gfx.wrap(text, size, max_w, "bold")
    lh = int(gfx.font(size, "bold").get_linesize() * 1.02)
    w = max(gfx.measure(ln, size, "bold") for ln in lines) + 32
    h = lh * len(lines) + 20
    x, y = anchor
    r = pygame.Rect(0, 0, w, h)
    r.midbottom = (x, y - 14)
    r.x = max(8, min(W - w - 8, r.x))
    pygame.draw.polygon(surf, col, [(x - 12, r.bottom - 2), (x + 12, r.bottom - 2), (x, y)])
    pygame.draw.rect(surf, col, r, border_radius=16)
    pygame.draw.rect(surf, (200, 206, 230), r, 2, border_radius=16)
    for i, ln in enumerate(lines):
        gfx.text(surf, ln, size, INK, (r.centerx, r.y + 10 + i * lh), "midtop", "bold")
    return r


# ============================================================================= base exercise
class Exercise:
    family = "base"
    show_guide = True          # small guide animal in the corner during play
    intro_size = (1100, 560)
    TWISTS = {}                # level -> what changes there (announced the first time a child gets there)

    def __init__(self, app, spec, mode="game", ctx=None, rng=None):
        self.app = app
        self.spec = dict(spec or {})
        self.mode = mode                       # game / assess / practice
        self.ctx = ctx or Ctx()
        self.rng = rng or random.Random()
        self.fam = catalog.FAMILIES.get(self.family, {"name": "Challenge", "kid": "", "skill": "general",
                                                      "icon": "star", "color": (120, 140, 240), "always_pass": True})
        self.always_pass = bool(self.fam.get("always_pass"))
        self.level = int(max(1, min(10, round(self.spec.get("level", 3)))))
        cog = getattr(app, "cog", None)
        self.age = cog.age if cog else 9
        self.t = 0.0
        self.pt = 0.0
        self.phase = "intro"
        self.finished = False
        self.result = None
        self.start_ms = pygame.time.get_ticks()
        self.r = {"family": self.family, "skill": self.fam.get("skill"), "level": self.level, "mode": mode,
                  "rts": [], "targets": 0, "hits": 0, "omissions": 0, "nontargets": 0, "commissions": 0,
                  "trials": 0, "correct": 0, "lapses": 0, "false_starts": 0, "city": self.ctx.city_name}
        self.paused = 0.0
        self.banner = None
        self.happy_t = 0.0
        self.no_tap = []
        seen = len(cog.bandit.store.get(self.family, [])) if cog else 0
        self.short_intro = mode == "game" and seen >= 3
        self.reduce_motion = app.settings.get("reduce_motion", False)
        # discovery: a brand-new activity or a new twist (rule change) always gets the full intro
        self.new_activity = False
        self.twist = None
        if mode == "game" and cog is not None:
            met = cog.store.setdefault("met", [])
            self.new_activity = self.family not in met and seen == 0
            tw = [lv for lv in sorted(self.TWISTS) if lv <= self.level]
            if tw and not self.new_activity and tw[-1] > cog.store.setdefault("twists_seen", {}).get(self.family, 0):
                self.twist = (tw[-1], self.TWISTS[tw[-1]])
            if self.new_activity or self.twist:
                self.short_intro = False
        self.setup()
        self.speak(self.intro_speech())

    # ------------------------------------------------------------------ subclass hooks
    def setup(self):
        pass

    def instructions(self):
        return self.fam.get("kid", "")

    def intro_speech(self):
        if self.twist:
            return "New twist! " + self.twist[1] + " " + self.instructions()
        return self.instructions()

    def bot(self, ok, rng):
        """Test hook: one 'correct' (ok) or 'mistaken' action for the automatic player, as
        ("press", (x, y), wait_frames) / ("key", key, wait_frames), or None to wait."""
        return None

    def title(self):
        return self.fam.get("name", "Challenge")

    def current_prompt(self):
        return self.instructions()

    def on_begin(self):
        pass

    def step(self):
        pass

    def draw_play(self, surf):
        pass

    def draw_example(self, surf, rect):
        pass

    def on_press(self, pos):
        pass

    def on_key(self, key):
        pass

    def progress(self):
        return None

    def outro_text(self, score, passed):
        if not passed:
            return "Good try! Let's practise this one again."
        return "Amazing focus!" if score >= 0.85 else ("Great job!" if score >= 0.6 else "Well done - you kept going!")

    # ------------------------------------------------------------------ helpers
    @property
    def now(self):
        return pygame.time.get_ticks()

    def speak(self, text, force=False):
        if not text:
            return
        voice = self.app.settings.get("voice", True)
        if voice:
            host.speak(text)
        elif force:
            host.set_tts(True)
            host.speak(text)
            host.set_tts(False)

    def show_banner(self, text, col=TEAL, secs=1.6):
        self.banner = (text, col, self.t + secs)

    def cheer(self, pos=None, sound="correct", col=GOLD):
        self.happy_t = 1.0
        if sound:
            self.app.audio.play(sound)
        if pos is not None:
            self.app.overlay_fx.sparkle(pos[0], pos[1], col, 8, screen=True)

    def oops(self, text=None, sound="denied"):
        if sound:
            self.app.audio.play(sound, 0.6)
        if text:
            self.show_banner(text, (240, 160, 90), 1.2)

    def lapse(self, ms=0, context=None, msg="Welcome back! Let's keep going."):
        """A long pause / several misses in a row: never punished, the task pauses kindly."""
        self.r["lapses"] += 1
        self.paused = 1.8
        self.show_banner(msg, TEAL, 2.0)
        cog = getattr(self.app, "cog", None)
        if cog:
            cog.log_lapse(context or self.family, ms)

    # ------------------------------------------------------------------ lifecycle
    def begin(self):
        if self.phase != "intro":
            return
        self.phase = "play"
        self.pt = 0.0
        self.start_ms = self.now
        self.app.audio.play("go", 0.6)
        cog = getattr(self.app, "cog", None)
        if self.mode == "game" and cog is not None:
            met = cog.store.setdefault("met", [])
            if self.family not in met:
                met.append(self.family)
            tw = [lv for lv in sorted(self.TWISTS) if lv <= self.level]
            seen = cog.store.setdefault("twists_seen", {})
            if tw and tw[-1] > seen.get(self.family, 0):
                seen[self.family] = tw[-1]
        self.on_begin()

    def finish(self, score, passed=None, **extra):
        if self.phase == "outro":
            return
        score = gfx.clamp(score, 0.0, 1.0)
        if passed is None:
            passed = score >= 0.5
        if self.always_pass:
            passed = True
        r = self.r
        r["score"] = round(score, 3)
        r["passed"] = bool(passed)
        r["duration_s"] = round((self.now - self.start_ms) / 1000.0, 1)
        r["rts"] = [int(x) for x in r["rts"]][-60:]
        r.update(extra)
        self.result = r
        self.phase = "outro"
        self.pt = 0.0
        self.stars = 3 if score >= 0.85 else (2 if score >= 0.6 else 1)
        if passed:
            self.happy_t = 2.0
            self.app.audio.play("star" if self.stars == 3 else "correct")
            if self.stars >= 2:
                self.app.overlay_fx.confetti(W // 2, 300, 24)
        else:
            self.app.audio.play("whoosh", 0.6)

    def update(self):
        self.t += DT
        self.pt += DT
        if self.happy_t > 0:
            self.happy_t -= DT
        if self.phase == "intro":
            if self.short_intro and self.pt > 2.4:
                self.begin()
        elif self.phase == "play":
            if self.paused > 0:
                self.paused -= DT
                return
            self.step()
        elif self.phase == "outro":
            if self.pt > 2.1:
                self.finished = True

    def on_event(self, e):
        if e.type != pygame.KEYDOWN:
            return
        if self.phase == "intro" and e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.begin()
        elif self.phase == "play" and self.paused <= 0:
            self.on_key(e.key)
        elif self.phase == "outro" and self.pt > 0.8 and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.finished = True

    # ------------------------------------------------------------------ drawing
    def backdrop(self):
        """Full-screen picture behind the activity (subclasses paint their own scene)."""
        return self.ctx.backdrop()

    def draw(self, surf):
        gfx.paint_full(surf, self.backdrop())
        if self.phase == "intro" and not self.short_intro:
            self.draw_header(surf, False)
            self.draw_intro(surf)
        else:
            self.draw_header(surf, self.phase != "intro")
            self.draw_play(surf)
            if self.phase == "intro":
                self.draw_get_ready(surf)
            if self.show_guide:
                self.draw_guide(surf)
            self._capture_input()
        self.draw_banner(surf)
        if self.phase == "outro":
            self.draw_outro(surf)

    def _capture_input(self):
        ui = self.app.ui
        if not (ui.pressed and ui.press_pos is not None and ui.active):
            return
        pos = ui.press_pos
        if any(pygame.Rect(r).collidepoint(pos) for r in self.no_tap):
            return
        if self.phase == "intro":
            self.begin()
        elif self.phase == "play" and self.paused <= 0:
            self.on_press(pos)

    def draw_header(self, surf, show_progress=True):
        col = self.fam["color"]
        name = self.title()
        size = gfx.fit_size(name, 34, 420, "title")
        w = max(300, gfx.measure(name, size, "title") + 110)
        r = pygame.Rect(16, 26, w, 74)
        gfx.panel(surf, r, gfx.darker(col, 0.5), 37, col, 3)
        pygame.draw.circle(surf, gfx.darker(col, 0.7), (r.x + 38, r.centery + 2), 29)
        pygame.draw.circle(surf, col, (r.x + 38, r.centery), 29)
        gfx.icon(surf, self.fam["icon"], (r.x + 38, r.centery), 34, WHITE)
        gfx.text(surf, name, size, WHITE, (r.x + 78, r.centery), "midleft", "title")
        p = self.progress() if show_progress else None
        if p is not None:
            pr = pygame.Rect(W - 440, 50, 320, 26)
            gfx.progress_bar(surf, pr, p, col, (20, 24, 50), border=WHITE)
        elif not self.ctx.camp:
            place = f"{self.ctx.city_name}, {self.ctx.country_name}"
            gfx.text(surf, place, gfx.fit_size(place, 25, W - 150 - r.right - 20, "bold"), (232, 236, 252),
                     (r.right + 18, r.centery), "midleft", "bold", shadow=(0, 0, 0))
        c = (W - 60, 62)
        if self.app.ui.round_button(surf, c, 38, "speaker", TEAL):
            self.speak(self.current_prompt(), force=True)
        self.no_tap = [pygame.Rect(c[0] - 44, c[1] - 44, 88, 92)]

    def guide_state(self):
        if self.happy_t > 0:
            return "happy"
        return "awake"

    def draw_guide(self, surf):
        critters.draw_critter(surf, self.ctx.guide, (84, H - 78), 104, self.guide_state(), self.t)

    def draw_intro(self, surf):
        ui = self.app.ui
        iw, ih = self.intro_size
        r = pygame.Rect(0, 0, iw, ih)
        r.center = (W // 2, H // 2 + 44)
        k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, self.pt / 0.35))
        gfx.panel(surf, r.inflate(-(1 - k) * 220, -(1 - k) * 160), PAPER, 34, self.fam["color"], 6)
        if k < 0.99:
            return
        gx = r.x + 160
        critters.draw_critter(surf, self.ctx.guide, (gx, r.y + 330), 220, "happy" if (self.t % 4) < 0.8 else "awake",
                              self.t, wave=True)
        hello = f"{self.ctx.hello} I'm {self.ctx.guide_name}!" if not self.ctx.camp else f"Hi! I'm {self.ctx.guide_name}!"
        speech_bubble(surf, hello, (gx + 10, r.y + 170), 24, 270)
        tx = r.x + 316
        tw = r.right - tx - 36
        ty = r.y + 30
        if self.new_activity or self.twist:
            lab = "NEW ACTIVITY!" if self.new_activity else "NEW TWIST!"
            rib = pygame.Rect(0, 0, gfx.measure(lab, 26, "title") + 56, 48)
            rib.midtop = (r.centerx, r.y - 24)
            gfx.panel(surf, rib, GOLD, 24, (200, 130, 20), 3)
            gfx.icon(surf, "sparkle", (rib.x + 26, rib.centery), 26, WHITE)
            gfx.text(surf, lab, 26, INK, (rib.x + 46, rib.centery), "midleft", "title")
            ty += 10
        gfx.text(surf, self.title(), gfx.fit_size(self.title(), 46, tw, "title"), INK, (tx, ty + 24), "midleft", "title")
        y = ty + 62
        if self.twist:
            tr = pygame.Rect(tx, y, tw, 10)
            lines = gfx.wrap(self.twist[1], 28, tw - 70, "title")
            tr.h = 22 + len(lines) * 34
            gfx.panel(surf, tr, (255, 240, 200), 18, (240, 180, 60), 3, drop=False)
            gfx.icon(surf, "sparkle", (tr.x + 32, tr.y + 32), 32, (230, 150, 30))
            gfx.text_block(surf, self.twist[1], 28, INK, (tr.x + 60, tr.y + 10, tw - 70, tr.h), "title", align="left")
            y = tr.bottom + 12
        hh = gfx.text_block(surf, self.instructions(), 31, INK_SOFT, (tx, y, tw, 170), "title", align="left")
        ex = pygame.Rect(tx, y + hh + 14, tw, r.bottom - 124 - (y + hh + 14))
        if ex.h > 70:
            gfx.panel(surf, ex, (232, 236, 252), 22, (200, 206, 236), 2, drop=False)
            self.draw_example(surf, ex)
        if ui.button(surf, (r.right - 330, r.bottom - 104, 300, 86), "Let's go!", GREEN, icon="play", size=36):
            self.begin()

    def draw_get_ready(self, surf):
        txt = self.instructions()
        lines = gfx.wrap(txt, 34, 1000, "title")
        r = pygame.Rect(0, 0, min(1100, max(gfx.measure(ln, 34, "title") for ln in lines) + 90), 30 + 42 * len(lines))
        r.midtop = (W // 2, 118)
        gfx.panel(surf, r, (255, 255, 255), 30, self.fam["color"], 4)
        gfx.text_block(surf, txt, 34, INK, r.inflate(-50, -20), "title", valign="center")
        k = min(1.0, self.pt / 2.4)
        cy = r.bottom + 50
        pygame.draw.arc(surf, self.fam["color"], (W // 2 - 30, cy - 30, 60, 60), math.pi / 2, math.pi / 2 + k * 2 * math.pi, 7)
        gfx.text(surf, "Tap to start", 25, WHITE, (W // 2, cy + 52), "center", "bold", shadow=(0, 0, 0))

    def draw_banner(self, surf):
        if not self.banner:
            return
        text, col, until = self.banner
        if self.t > until:
            self.banner = None
            return
        a = int(255 * gfx.clamp((until - self.t) / 0.3, 0, 1))
        size = gfx.fit_size(text, 36, 1000, "title")
        r = pygame.Rect(0, 0, gfx.measure(text, size, "title") + 70, 76)
        r.center = (W // 2, 140)
        gfx.fill_alpha(surf, r, (*gfx.darker(col, 0.55), int(225 * a / 255)), 36)
        gfx.text(surf, text, size, WHITE, r.center, "center", "title", alpha=a)

    def draw_outro(self, surf):
        res = self.result or {}
        k = 1.0 if self.reduce_motion else gfx.ease_out_back(min(1, self.pt / 0.35))
        r = pygame.Rect(0, 0, int(760 * k), int(320 * k))
        r.center = (W // 2, H // 2)
        if r.w < 40:
            return
        gfx.panel(surf, r, PAPER, 34, GOLD if res.get("passed") else (170, 180, 220), 6)
        if k < 0.99:
            return
        passed = res.get("passed", True)
        n = self.stars if passed else 0
        for i in range(3):
            cx = W // 2 - 104 + i * 104
            cy = r.y + 80 - (12 if i == 1 else 0)
            pts = gfx.star_points(cx, cy, 42, 19)
            pygame.draw.polygon(surf, (210, 214, 232), pts)
            if i < n and self.pt > 0.25 + i * 0.25:
                pygame.draw.polygon(surf, (220, 150, 30), gfx.star_points(cx, cy + 3, 42, 19))
                pygame.draw.polygon(surf, STAR, pts)
        msg = self.outro_text(res.get("score", 0), passed)
        gfx.text(surf, msg, gfx.fit_size(msg, 38, r.w - 60, "title"), INK, (W // 2, r.y + 182), "center", "title")
        sub = self.outro_detail()
        if sub:
            gfx.text_block(surf, sub, gfx.fit_size(sub, 27, 2 * (r.w - 70), "bold"), INK_SOFT,
                           (r.x + 35, r.y + 216, r.w - 70, 90), "bold", valign="center")

    def outro_detail(self):
        return ""


# ============================================================================= multiple-choice base
class Choice:
    """One multiple-choice item. options: list of labels or (label, painter(surf, rect)) pairs."""

    def __init__(self, prompt, options, correct, picture=None, explain=None, say=None, pic_options=False, pic_h=None,
                 key=None):
        self.prompt = prompt
        self.options = options
        self.correct = correct
        self.picture = picture
        self.explain = explain
        self.say = say or prompt
        self.pic_options = pic_options
        self.pic_h = pic_h          # taller picture area (e.g. pattern grids)
        self.key = key              # stable id (lets the game avoid repeating a question)


class ChoiceExercise(Exercise):
    """Question-style exercises (knowledge, maths, feelings). Untimed - children can take their time."""
    n_items = 2
    show_guide = True

    def setup(self):
        self.items = self.make_items() or []
        self.i = 0
        self.state = "ask"
        self.st = 0.0
        self.picked = None
        self.ask_ms = None
        self.slow_flag = False
        self.shake = 0

    def make_items(self):
        return []

    @property
    def item(self):
        return self.items[min(self.i, len(self.items) - 1)]

    def current_prompt(self):
        return self.item.say if self.items else self.instructions()

    def progress(self):
        return (self.i + (1 if self.state != "ask" else 0)) / max(1, len(self.items))

    def on_begin(self):
        if not self.items:
            self.finish(1.0, True)
            return
        self._present()

    def _present(self):
        self.state = "ask"
        self.st = 0.0
        self.picked = None
        self.ask_ms = None
        self.slow_flag = False
        self.speak(self.item.say)

    def on_key(self, key):
        if self.state == "ask" and pygame.K_1 <= key <= pygame.K_4:
            i = key - pygame.K_1
            if i < len(self.item.options):
                self.answer(i)

    def answer(self, i):
        if self.state != "ask":
            return
        rt = self.now - (self.ask_ms or self.now)
        self.picked = i
        it = self.item
        ok = i == it.correct
        r = self.r
        r["trials"] += 1
        r["rts"].append(rt)
        if ok:
            r["correct"] += 1
            self.state = "right"
            self.praise_msg = self._pick_praise(rt)      # chosen ONCE per answer, then shown steadily
            self.streak = getattr(self, "streak", 0) + 1
            self.cheer(None, "correct")
            self.app.overlay_fx.confetti(W // 2, 260, 16)
        else:
            self.state = "wrong"
            self.streak = 0
            self.missed = True
            self.shake = 20
            self.app.audio.play("wrong", 0.7)
        self.st = 0.0
        self.after_answer(ok)
        if it.explain:
            self.speak(it.explain)

    def after_answer(self, ok):
        pass

    def step(self):
        if self.state == "ask":
            if self.ask_ms and not self.slow_flag and self.now - self.ask_ms > 20000:
                self.slow_flag = True       # long think or a possible absence - just a kind nudge
                self.r["lapses"] += 1
                cog = getattr(self.app, "cog", None)
                if cog:
                    cog.log_lapse(self.family, self.now - self.ask_ms)
            return
        self.st += DT
        if self.shake > 0:
            self.shake -= 1
        wait = 2.0 if self.state == "right" else 3.2
        if self.item.explain:
            wait += 1.2
        if self.st > wait:
            self.i += 1
            if self.i >= len(self.items):
                self.i = len(self.items) - 1
                self.finish(self.r["correct"] / max(1, self.r["trials"]))
            else:
                self._present()

    @staticmethod
    def _label(opt):
        return opt[0] if isinstance(opt, tuple) else opt

    def _long(self, it):
        return not it.pic_options and any(len(self._label(o)) > 24 for o in it.options)

    def option_rects(self, top, n, bottom=None):
        it = self.item
        if it.pic_options:
            bw, bh = (250, 196) if n <= 3 else (214, 184)
            if bottom is not None and top + bh > bottom:      # tall picture above: smaller answer tiles
                bh = max(120, bottom - top)
                bw = int(bh * (1.28 if n <= 3 else 1.16))
            gap = 30
            total = n * bw + (n - 1) * gap
            x0 = W // 2 - total // 2
            return [pygame.Rect(x0 + i * (bw + gap), top, bw, bh) for i in range(n)]
        if self._long(it):                       # sentence answers: one per row, full width
            bh = 74 if n >= 3 else 84
            return [pygame.Rect(W // 2 - 470, top + i * (bh + 12), 940, bh) for i in range(n)]
        cols = 2 if n == 4 else n
        rows = (n + cols - 1) // cols
        bw = (940 - (cols - 1) * 24) // cols
        bh = 88 if rows > 1 else 106
        x0 = W // 2 - 470
        return [pygame.Rect(x0 + (i % cols) * (bw + 24), top + (i // cols) * (bh + 18), bw, bh) for i in range(n)]

    def _explain_box(self, surf, rect, text):
        gfx.panel(surf, rect, (255, 246, 214), 22, (240, 200, 110), 3, drop=False)
        gfx.icon(surf, "bulb", (rect.x + 40, rect.centery), 38, (230, 160, 30))
        size = gfx.fit_size(text, 28, 2 * (rect.w - 100), "bold", 18)
        gfx.text_block(surf, text, size, INK, (rect.x + 76, rect.y + 8, rect.w - 96, rect.h - 16), "bold", align="left",
                       valign="center")

    def draw_play(self, surf):
        if not self.items:
            return
        ui = self.app.ui
        it = self.item
        if self.ask_ms is None and self.phase == "play":
            self.ask_ms = self.now
        sx = int(math.sin(self.shake * 1.3) * 7) if self.shake else 0
        panel = pygame.Rect(W // 2 - 540 + sx, 112, 1080, 592)
        gfx.panel(surf, panel, (255, 255, 255, 238), 32, None)
        pygame.draw.rect(surf, self.fam["color"], panel, 5, border_radius=32)
        qsize = 37 if len(it.prompt) < 70 else 33
        qh = gfx.text_block(surf, it.prompt, qsize, INK, (panel.x + 50, panel.y + 24, panel.w - 100, 140), "title")
        y = panel.y + 36 + qh
        n = len(it.options)
        show_explain = self.state != "ask" and bool(it.explain)
        info = None
        if it.picture:
            ph = it.pic_h or (150 if not it.pic_options else 124)
            if self._long(it) and n >= 3:
                ph = min(ph, 120)
            info = pygame.Rect(panel.x + 90, y, panel.w - 180, ph)
            if show_explain:
                self._explain_box(surf, info.inflate(0, -max(0, ph - 110)), it.explain)
            else:
                it.picture(surf, info)
            y = info.bottom + 14
        rects = self.option_rects(y + 6, n, panel.bottom - 70)
        if not it.picture:                       # centre the answers in the free space
            free = (panel.bottom - 76) - rects[-1].bottom
            if free > 20:
                rects = [r.move(0, free // 2) for r in rects]
            gap_top = rects[0].top - y
            if show_explain and gap_top >= 76:
                self._explain_box(surf, pygame.Rect(panel.x + 90, y, panel.w - 180, min(104, gap_top - 10)), it.explain)
        for i, (opt, br) in enumerate(zip(it.options, rects)):
            label, painter = (opt if isinstance(opt, tuple) else (opt, None))
            col = self.fam["color"]
            if self.state != "ask":
                col = GREEN if i == it.correct else ((200, 110, 120) if i == self.picked else GRAY_DARK)
            if painter:
                held = ui.held(br) and self.state == "ask"
                rr = br.move(0, 4 if held else 0)
                gfx.panel(surf, rr, (246, 248, 255), 22, col, 5)
                painter(surf, pygame.Rect(rr.x + 10, rr.y + 8, rr.w - 20, rr.h - (48 if label else 16)))
                if label:
                    gfx.text(surf, label, gfx.fit_size(label, 27, rr.w - 16, "title"), INK, (rr.centerx, rr.bottom - 26),
                             "center", "title")
                clicked = ui.clicked(br)
            else:
                size = 34 if len(label) < 14 else (30 if len(label) < 24 else 28)
                size = gfx.fit_size(label, size, br.w - 40, "title", 20)
                clicked = ui.button(surf, br, label, col, size=size, sound=None)
            if not self.app.touch.enabled and self.state == "ask":
                gfx.text(surf, str(i + 1), 18, (230, 236, 255) if not painter else INK_SOFT, (br.x + 14, br.y + 10),
                         "topleft", "bold")
            if clicked and self.state == "ask" and self.phase == "play" and self.paused <= 0:
                self.answer(i)
        fy = panel.bottom - 36
        if self.state == "right":
            msg = getattr(self, "praise_msg", None) or "Well done!"
            gfx.text(surf, msg, gfx.fit_size(msg, 33, panel.w - 80, "title"), (40, 150, 84), (W // 2, fy), "center",
                     "title")
        elif self.state == "wrong":
            lab = self._label(it.options[it.correct])
            msg = f"Good try! The answer is: {lab}" if lab else "Good try! Look at the green one."
            gfx.text(surf, msg, gfx.fit_size(msg, 31, panel.w - 80, "title"), (170, 80, 100), (W // 2, fy), "center", "title")
        elif self.slow_flag:
            gfx.text(surf, "Take your time - there's no rush!", 29, (80, 120, 200), (W // 2, fy), "center", "title")

    def praise(self):
        return self.rng.choice(["Brilliant!", "You got it!", "Super!", "Well done!", "Great thinking!"])

    def _pick_praise(self, rt):
        """One praise that fits what just happened: right after a miss, a streak, a quick or a patient
        answer - otherwise the activity's own words. Never the same words twice in a row."""
        streak = getattr(self, "streak", 0) + 1
        if getattr(self, "missed", False):
            self.missed = False
            opts = ["You got it this time!", "That's it - well done!", "Yes! You worked it out!"]
        elif streak >= 3 and streak % 3 == 0:
            opts = [f"{streak} in a row - fantastic!", f"Wow, {streak} in a row!"]
        elif rt and rt < 2500:
            opts = ["Quick thinking!", "Speedy and right!"]
        elif rt and rt > 12000:
            opts = ["You took your time and got it!", "Careful thinking - well done!"]
        else:
            opts = [self.praise() for _ in range(3)]
        last = getattr(self, "_last_praise", None)
        choices = [o for o in opts if o != last] or opts
        msg = self.rng.choice(choices)
        self._last_praise = msg
        return msg

    def bot(self, ok, rng):
        if self.state != "ask" or self.ask_ms is None or self.now - self.ask_ms < 600 or not self.items:
            return None
        it = self.item
        i = it.correct if ok else (it.correct + 1) % len(it.options)
        return ("key", pygame.K_1 + i, 10)
