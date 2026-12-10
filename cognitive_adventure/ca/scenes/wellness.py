"""Wellness: mood check-in (emotional-state survey), guided breathing, squeeze & relax and the Calm Island hub."""
import datetime
import math

import pygame

from .. import gfx, host
from ..app import Scene
from ..config import W, H, WHITE, INK, GREEN, TEAL, PANEL, ORANGE, GRAY_DARK
from .common import menu_bg, showcase

MOODS = [
    ("happy", "Happy", (120, 220, 120)),
    ("okay", "Okay", (255, 210, 90)),
    ("tired", "Tired", (140, 170, 255)),
    ("worried", "Worried", (210, 150, 240)),
]


def draw_face(surf, mood, center, r, col):
    cx, cy = center
    pygame.draw.circle(surf, gfx.darker(col, 0.7), (cx, cy + 5), r)
    pygame.draw.circle(surf, col, (cx, cy), r)
    pygame.draw.circle(surf, gfx.lighter(col, 0.35), (cx - r // 3, cy - r // 3), r // 5)
    ey = cy - r * 0.18
    for sx in (-1, 1):
        ex = cx + sx * r * 0.34
        if mood == "tired":
            pygame.draw.arc(surf, INK, (ex - r * 0.16, ey - r * 0.05, r * 0.32, r * 0.2), math.pi, 2 * math.pi, max(2, r // 14))
        elif mood == "happy":
            pygame.draw.arc(surf, INK, (ex - r * 0.16, ey - r * 0.12, r * 0.32, r * 0.26), 0.2, math.pi - 0.2, max(2, r // 12))
        else:
            pygame.draw.circle(surf, INK, (int(ex), int(ey)), max(3, r // 9))
        if mood == "worried":
            pygame.draw.line(surf, INK, (ex - sx * r * 0.18, ey - r * 0.3), (ex + sx * r * 0.08, ey - r * 0.22), max(2, r // 16))
    my = cy + r * 0.32
    if mood == "happy":
        pygame.draw.arc(surf, INK, (cx - r * 0.36, my - r * 0.3, r * 0.72, r * 0.5), math.pi + 0.2, 2 * math.pi - 0.2, max(3, r // 10))
    elif mood == "okay":
        pygame.draw.line(surf, INK, (cx - r * 0.25, my), (cx + r * 0.25, my), max(3, r // 10))
    elif mood == "tired":
        pygame.draw.ellipse(surf, INK, (cx - r * 0.12, my - r * 0.06, r * 0.24, r * 0.16))
        gfx.text(surf, "z", int(r * 0.4), INK, (cx + r * 0.62, cy - r * 0.6), "center", "title")
    else:
        pts = [(cx - r * 0.3 + i * r * 0.1, my + (r * 0.06 if i % 2 else -r * 0.04)) for i in range(7)]
        pygame.draw.lines(surf, INK, False, pts, max(3, r // 12))


class MoodScene(Scene):
    music = "lobby"

    def __init__(self, app, dest=None):
        super().__init__(app)
        self.dest = dest
        self.picked = None
        self.ask_breath = False

    def enter(self):
        super().enter()
        host.speak("How are you feeling today?")

    def back(self):
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    def go_on(self):
        app = self.app
        if self.dest:
            from .play import PlayScene
            app.switch(PlayScene(app, *self.dest))
        else:
            from .worldmap import WorldMapScene
            app.switch(WorldMapScene(app))

    def pick(self, mood):
        app = self.app
        app.session_mood = mood
        app.save["moods"].append({"date": datetime.date.today().isoformat(),
                                  "time": datetime.datetime.now().strftime("%H:%M"), "mood": mood})
        app.cog.ingest_mood(mood)          # emotional-state input of the analytical engine
        app.mark_dirty()
        app.audio.play("equip")
        self.picked = mood
        if mood in ("tired", "worried"):
            self.ask_breath = True
            host.speak("Thanks for telling me. Want to take some calm breaths first?")
        else:
            self.go_on()

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, (70, 80, 170), (120, 170, 220), app.settings.get("reduce_motion"))
        gfx.title(surf, "How are you feeling today?", 50, (W // 2, 90))
        if not self.ask_breath:
            gfx.text(surf, "There is no wrong answer!", 30, WHITE, (W // 2, 148), "center", "bold", shadow=(0, 0, 0))
            for i, (mid, label, col) in enumerate(MOODS):
                cx = W // 2 - 3 * 140 + i * 280
                r = pygame.Rect(cx - 120, 220, 240, 300)
                held = ui.held(r)
                gfx.panel(surf, r.move(0, 4 if held else 0), PANEL, 28, col, 4)
                bob = math.sin(self.t * 2 + i) * 4
                draw_face(surf, mid, (cx, int(340 + bob + (4 if held else 0))), 80, col)
                gfx.text(surf, label, 32, WHITE, (cx, 476 + (4 if held else 0)), "center", "title")
                if ui.clicked(r):
                    self.pick(mid)
            if ui.button(surf, (W // 2 - 120, H - 112, 240, 80), "Skip", GRAY_DARK, size=30):
                app.session_mood = "skipped"
                self.go_on()
        else:
            col = dict((m, c) for m, _, c in MOODS)[self.picked]
            draw_face(surf, self.picked, (W // 2, 300), 100, col)
            ask = "Thanks for telling me. Want to take some calm breaths first?"
            gfx.text(surf, ask, gfx.fit_size(ask, 34, W - 80, "title"), WHITE, (W // 2, 446), "center", "title",
                     shadow=(0, 0, 0))
            gfx.text(surf, "We'll also make today's adventure a little gentler.", 27, (220, 226, 250), (W // 2, 498),
                     "center", "bold")
            if ui.button(surf, (W // 2 - 330, 560, 310, 80), "Yes, breathe", TEAL, icon="wind", size=30):
                app.switch(BreathingScene(app, dest=self.dest, after="play"))
            if ui.button(surf, (W // 2 + 20, 560, 310, 80), "Let's play", GREEN, icon="play", size=30):
                self.go_on()


class BreathingScene(Scene):
    """Guided breathing: 4 s in, 4 s out, 3 cycles. Slow, smooth, no flashing.

    Safety: over-breathing (hyperventilation) can provoke absence seizures, so the guidance is always
    GENTLE, normal-depth breaths at a slow pace - never "big" or "deep" breaths."""
    music = "calm"
    CYCLE = 8.0
    CYCLES = 3

    def __init__(self, app, voluntary=False, dest=None, after="lobby", resume=None):
        super().__init__(app)
        self.voluntary = voluntary
        self.dest = dest
        self.after = after
        self.resume = resume  # an existing PlayScene to return to
        self.last_phase = None
        self.done = False

    def enter(self):
        super().enter()
        host.speak("Let's breathe gently together. Soft, normal breaths - not big ones.")

    def back(self):
        self.finish(completed=False)

    def finish(self, completed=True):
        app = self.app
        if completed and not self.done:
            self.done = True
            app.save["stats"]["breathing_done"] += 1
            app.missions.emit("breathing")
            app.cog.log_calm("breathing")   # resets the fatigue model's time-since-break
            app.toasts.push("Calm and ready!", "Breathing break complete", "wind", TEAL, "mission")
            app.play_seconds = 0.0
        if self.resume is not None:
            app.switch(self.resume)
        elif self.after == "play":
            if self.dest:
                from .play import PlayScene
                app.switch(PlayScene(app, *self.dest))
            else:
                from .worldmap import WorldMapScene
                app.switch(WorldMapScene(app))
        elif self.after == "calm":
            app.switch(CalmCornerScene(app))
        else:
            from .lobby import LobbyScene
            app.switch(LobbyScene(app))

    def update(self):
        super().update()
        ph = "in" if (self.t % self.CYCLE) < self.CYCLE / 2 else "out"
        if ph != self.last_phase:
            self.last_phase = ph
            self.app.audio.play("breathe_in" if ph == "in" else "breathe_out", 0.9)
        if self.t >= self.CYCLE * self.CYCLES and not self.done:
            self.finish(True)

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        gfx.paint_full(surf, gfx.vgrad(gfx.root(surf).get_width(), H, (18, 36, 78), (40, 96, 128)))
        half = self.CYCLE / 2
        cyc = self.t % self.CYCLE
        k = gfx.ease_in_out(cyc / half if cyc < half else 2 - cyc / half)
        cx, cy = W // 2, H // 2 + 16
        r = 120 + 76 * k                  # a modest swell: models gentle, not deep, breathing
        gfx.glow(surf, (cx, cy), int(r + 110), (70, 170, 210), 0.3 + 0.15 * k)
        lotus(surf, (cx, cy), r, k, self.t)
        showcase(app, surf, (cx, cy + 92), 1.7, t=self.t, emotion="normal", pedestal=False)
        word = "Breathe in gently..." if cyc < half else "Breathe out slowly..."
        gfx.title(surf, word, 56, (cx, 64))
        secs = int(half - (cyc % half)) + 1
        gfx.text(surf, str(secs), 48, WHITE, (cx, 128), "center", "title", shadow=(20, 40, 80))
        gfx.text(surf, "Soft, normal breaths - not big ones", 28, (210, 236, 250), (cx, H - 146), "center", "bold",
                 shadow=(10, 30, 60))
        done = min(self.CYCLES, int(self.t // self.CYCLE))
        for i in range(self.CYCLES):
            gfx.aacircle(surf, TEAL if i < done else (50, 74, 116), (cx - 50 + i * 50, H - 92), 15)
        if self.t > 3 and ui.button(surf, (W - 262, H - 104, 238, 80), "Skip", GRAY_DARK, size=30):
            self.finish(False)


def _petal(cx, cy, a, r0, r1, wdt, steps=12):
    """A leaf/petal shape from radius r0 to r1 along angle a."""
    ca, sa = math.cos(a), math.sin(a)
    side = []
    for i in range(steps + 1):
        f = i / steps
        rr = r0 + (r1 - r0) * f
        w = math.sin(f * math.pi) * wdt
        side.append((rr, w))
    pts = [(cx + ca * rr - sa * w, cy + sa * rr + ca * w) for rr, w in side]
    pts += [(cx + ca * rr + sa * w, cy + sa * rr - ca * w) for rr, w in reversed(side)]
    return pts


def lotus(surf, c, r, k, t):
    """Soft petals that open and close with the breath (slow and smooth - nothing flashes)."""
    cx, cy = c
    n = 10
    for col, scale, off, wd in (((70, 140, 200), 1.0, 0.0, 0.2), ((112, 182, 232), 0.84, math.pi / n, 0.18),
                                ((168, 222, 246), 0.62, 0.0, 0.16)):
        rr = r * scale
        for i in range(n):
            a = i * 2 * math.pi / n + off + t * 0.04
            gfx.aapoly(surf, col, _petal(cx, cy, a, rr * 0.2, rr, rr * (wd + 0.08 * k)))
    gfx.aacircle(surf, (222, 248, 255), (cx, cy), r * 0.3)


# ============================================================================= Calm Corner
CALM_ACTIVITIES = [
    ("sand", "Sand Garden", "Rake calm patterns", "leaf", (222, 178, 104)),
    ("mandala", "Mandala Colours", "Colour a calm pattern", "palette", (186, 132, 238)),
    ("harp", "Star Harp", "Make star music", "music", (122, 140, 250)),
    ("koi", "Koi Pond", "Feed the fish", "heart", (240, 140, 84)),
    ("clouds", "Cloud Shapes", "What can you see?", "cloud", (96, 176, 246)),
    ("jar", "Happy Jar", "Save a happy thought", "star", (238, 186, 60)),
    ("breathe", "Gentle Breathing", "Soft, slow breaths", "wind", TEAL),
    ("squeeze", "Squeeze & Relax", "Tense, then let go", "hand", ORANGE),
]


def _calm_done(app, kind, title):
    """A finished calm activity counts as a calm break for the engine and the missions."""
    app.save["stats"]["breathing_done"] += 1
    app.missions.emit("breathing")
    app.cog.log_calm(kind)
    app.play_seconds = 0.0
    app.mark_dirty()
    app.toasts.push(title, "Calm and ready!", "heart", TEAL, "chime")


_HUB_BG = {}


def _hub_bg(width):
    """Calm Island backdrop for the whole (possibly wide) screen: evening sky and soft hills."""
    s = _HUB_BG.get(width)
    if s is None:
        s = gfx.vgrad(width, H, (22, 46, 92), (52, 118, 138)).copy()
        for i in range(width // 300 + 3):
            gfx.aacircle(s, (44, 104, 108), (i * 300 - 60, H + 170), 260)
        _HUB_BG[width] = s
    return s


class CalmCornerScene(Scene):
    """Calm Island: eight calm things to do - raking a sand garden, colouring a mandala, playing a star
    harp, feeding koi, finding cloud shapes, a happy-thoughts jar, gentle breathing and squeeze & relax.
    No timers to beat and nothing to get wrong."""
    music = "calm"
    cloud_ok = True

    def enter(self):
        super().enter()
        host.speak("Welcome to Calm Island. What would you like to do?")

    def back(self):
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    def open(self, kind):
        app = self.app
        from . import calm
        scenes = {"sand": calm.SandGarden, "mandala": calm.MandalaColours, "harp": calm.StarHarp,
                  "koi": calm.KoiPond, "clouds": calm.CloudShapes, "jar": calm.HappyJar}
        if kind == "breathe":
            app.switch(BreathingScene(app, voluntary=True, after="calm"))
        elif kind == "squeeze":
            app.switch(SqueezeScene(app))
        elif kind in scenes:
            app.switch(scenes[kind](app))

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        gfx.paint_full(surf, _hub_bg(gfx.root(surf).get_width()))
        if ui.button(surf, (14, 12, 156, 72), "Back", (200, 90, 110), icon="back", size=30, sound="back"):
            self.back()
            return
        gfx.title(surf, "Calm Island", 52, (W // 2, 48))
        gfx.text(surf, "Pick something calm to do", 27, (215, 235, 252), (W // 2, 104), "center", "bold")
        for i, (kind, title, sub, icon, col) in enumerate(CALM_ACTIVITIES):
            r = pygame.Rect(36 + (i % 4) * 306, 140 + (i // 4) * 284, 288, 268)
            held = ui.held(r)
            rr = r.move(0, 4 if held else 0)
            gfx.panel(surf, rr, (34, 48, 92), 30, col, 4)
            gfx.glow(surf, (rr.centerx, rr.y + 92), 80, col, 0.35)
            gfx.aacircle(surf, gfx.darker(col, 0.6), (rr.centerx, rr.y + 98), 62)
            gfx.aacircle(surf, col, (rr.centerx, rr.y + 92), 62)
            gfx.icon(surf, icon, (rr.centerx, rr.y + 92), 70, WHITE)
            gfx.text(surf, title, gfx.fit_size(title, 32, rr.w - 24, "title"), WHITE, (rr.centerx, rr.y + 190),
                     "center", "title")
            gfx.text(surf, sub, gfx.fit_size(sub, 24, rr.w - 24, "bold"), (215, 225, 250), (rr.centerx, rr.y + 232),
                     "center", "bold")
            if ui.clicked(r):
                app.audio.play("click")
                self.open(kind)


class SqueezeScene(Scene):
    """Progressive muscle relaxation for children: tighten a body part for 4 s, let go for 6 s."""
    music = "calm"
    SQUEEZE, RELAX = 4.0, 6.0
    STEPS = [
        ("lemon", "Squeeze a lemon!", "Make tight fists, like squeezing a juicy lemon...",
         "...and let go. Your hands feel soft and floppy."),
        ("turtle", "Turtle shell", "Lift your shoulders up to your ears, like a turtle hiding...",
         "...and drop them down. Nice and loose."),
        ("face", "Scrunchy face", "Scrunch up your face, like you smelled something funny...",
         "...and let it go smooth. Ahh."),
        ("mud", "Muddy toes", "Squish your toes down into pretend mud...",
         "...and relax them. Your toes feel warm and calm."),
    ]

    def __init__(self, app):
        super().__init__(app)
        self.i = 0
        self.st = 0.0
        self.phase = None
        self.done = False

    def back(self):
        self.app.switch(CalmCornerScene(self.app))

    def update(self):
        super().update()
        if self.done:
            return
        self.st += 1 / 60
        ph = "squeeze" if self.st < self.SQUEEZE else "relax"
        if ph != self.phase:
            self.phase = ph
            step = self.STEPS[self.i]
            host.speak(step[2] if ph == "squeeze" else step[3])
            self.app.audio.play("breathe_in" if ph == "squeeze" else "breathe_out", 0.7)
        if self.st >= self.SQUEEZE + self.RELAX:
            self.st = 0.0
            self.phase = None
            self.i += 1
            if self.i >= len(self.STEPS):
                self.done = True
                self.i = len(self.STEPS) - 1
                _calm_done(self.app, "squeeze_relax", "Squeeze & relax complete")
                host.speak("Well done! Your whole body feels calm.")

    def draw(self, surf):
        ui = self.app.ui
        gfx.paint_full(surf, gfx.vgrad(gfx.root(surf).get_width(), H, (28, 48, 96), (58, 108, 140)))
        step = self.STEPS[self.i]
        if self.done:
            k = 0.0
        elif self.phase == "squeeze":
            k = gfx.ease_in_out(min(1.0, self.st / 1.0))
        else:
            k = 1.0 - gfx.ease_in_out(min(1.0, (self.st - self.SQUEEZE) / 1.5))
        gfx.title(surf, "All done - so calm!" if self.done else step[1], 52, (W // 2, 62))
        gfx.glow(surf, (W // 2, 330), 200, (255, 230, 170) if k > 0.5 else (140, 210, 240), 0.3)
        spr = pmr_sprite(step[0], int(round(k * 10)))
        surf.blit(spr, spr.get_rect(center=(W // 2, 328)))
        if not self.done:
            msg = step[2] if self.phase == "squeeze" else step[3]
            gfx.text_block(surf, msg, 32, WHITE, (W // 2 - 500, 494, 1000, 96), shadow=(10, 30, 60))
            left = (self.SQUEEZE - self.st) if self.phase == "squeeze" else (self.SQUEEZE + self.RELAX - self.st)
            lab = "Squeeze..." if self.phase == "squeeze" else "Let go..."
            gfx.text(surf, f"{lab} {max(1, int(left) + 1)}", 36, (255, 226, 150), (W // 2, 126), "center", "title",
                     shadow=(20, 30, 60))
        for j in range(len(self.STEPS)):
            gfx.aacircle(surf, TEAL if j < self.i or self.done else (60, 80, 120), (W // 2 - 75 + j * 50, H - 120), 14)
        if self.done:
            if ui.button(surf, (W // 2 - 200, H - 100, 400, 80), "Back to Calm Island", GREEN, icon="heart", size=30):
                self.back()
        elif self.t > 3 and ui.button(surf, (W - 262, H - 102, 238, 80), "Skip", GRAY_DARK, size=30):
            self.back()


def pmr_sprite(kind, q):
    """Smooth (supersampled) art for squeeze & relax. q: 0 = relaxed .. 10 = squeezed."""
    k = q / 10.0

    def paint(s, f):
        def R(x, y, w, h):
            return pygame.Rect(round(x * f), round(y * f), max(1, round(w * f)), max(1, round(h * f)))

        def E(col, x, y, w, h, width=0):
            pygame.draw.ellipse(s, col, R(x - w / 2, y - h / 2, w, h), round(width * f) if width else 0)

        def C(col, x, y, r, width=0):
            pygame.draw.circle(s, col, (x * f, y * f), r * f, round(width * f) if width else 0)

        def L(col, pts, width):
            pygame.draw.lines(s, col, False, [(x * f, y * f) for x, y in pts], max(1, round(width * f)))

        def A(col, x, y, w, h, a0, a1, width):
            pygame.draw.arc(s, col, R(x - w / 2, y - h / 2, w, h), a0, a1, max(1, round(width * f)))

        cx, cy = 220, 160
        if kind == "lemon":
            w, h = 240 - 70 * k, 164 - 36 * k
            E((0, 0, 0, 50), cx, cy + h / 2 + 18, w * 0.8, 24)
            E((206, 168, 24), cx + 2, cy + 7, w, h)
            E((255, 220, 64), cx, cy, w, h)
            E((255, 220, 64), cx - w / 2 + 6, cy, 30, 26)
            E((255, 220, 64), cx + w / 2 - 6, cy, 30, 26)
            E((255, 244, 172), cx - w * 0.16, cy - h * 0.22, w * 0.34, h * 0.22)
            for dx, dy in ((-0.25, 0.12), (0.05, 0.22), (0.25, 0.02), (-0.05, -0.05), (0.18, -0.2)):
                C((240, 200, 52), cx + dx * w, cy + dy * h, 4)
            E((92, 172, 82), cx + w / 2 - 34, cy - h / 2 - 12, 56, 26)
            L((70, 130, 60), [(cx + w / 2 - 58, cy - h / 2 - 12), (cx + w / 2 - 12, cy - h / 2 - 12)], 3)
            if k > 0.5:                                       # a few gentle drops of juice
                for i, dx in enumerate((-46, 0, 46)):
                    yy = cy + h / 2 + 34 + (i % 2) * 14
                    pygame.draw.polygon(s, (255, 236, 120), [((cx + dx) * f, (yy - 14) * f),
                                                             ((cx + dx - 8) * f, yy * f), ((cx + dx + 8) * f, yy * f)])
                    C((255, 236, 120), cx + dx, yy, 8)
        elif kind == "turtle":
            hx = cx - 150 + 64 * k                           # the head slides into the shell
            for lx, ly in ((-96, 52), (96, 52), (-60, 64), (60, 64)):
                E((96, 168, 100), cx + lx, cy + ly - 12 * k, 52 - 18 * k, 38 - 10 * k)
            E((0, 0, 0, 45), cx, cy + 84, 300, 30)
            E((110, 186, 116), hx, cy + 6, 92 - 20 * k, 80 - 16 * k)
            if k < 0.7:
                C((30, 34, 50), hx - 14, cy - 4, 6)
                A((30, 34, 50), hx - 6, cy + 18, 30, 16, math.pi + 0.4, 2 * math.pi - 0.4, 3)
            E((92, 64, 34), cx, cy + 14, 270, 170)
            E((136, 98, 54), cx, cy + 4, 252, 150)
            E((166, 124, 70), cx, cy - 4, 200, 104)
            for dx, dy in ((-62, 6), (0, -14), (62, 6), (-32, 40), (32, 40)):
                C((118, 84, 46), cx + dx, cy + dy, 26, 5)
            E((198, 156, 96), cx - 40, cy - 40, 70, 22)
        elif kind == "face":
            C((0, 0, 0, 40), cx, cy + 112, 0.1)
            E((0, 0, 0, 40), cx, cy + 120, 190, 26)
            C((236, 180, 136), cx, cy + 5, 112)
            C((255, 214, 170), cx, cy, 110)
            C((255, 230, 196), cx - 36, cy - 44, 26)
            for sx in (-1, 1):
                ex = cx + sx * 40
                if k > 0.4:                                   # scrunched: > <
                    L((40, 36, 52), [(ex - 20 * sx, cy - 34), (ex + 6 * sx, cy - 20 - 6 * k), (ex - 20 * sx, cy - 8)], 6)
                else:
                    A((40, 36, 52), ex, cy - 20, 40, 28, 0.3, math.pi - 0.3, 6)
                C((250, 164, 164), cx + sx * 66, cy + 26, 17)
            if k > 0.4:
                L((214, 160, 120), [(cx - 12, cy - 4), (cx, cy - 10), (cx + 12, cy - 4)], 4)
                L((214, 160, 120), [(cx - 12, cy + 4), (cx, cy - 2), (cx + 12, cy + 4)], 4)
            mw = 70 - 36 * k
            A((40, 36, 52), cx, cy + 34, mw, 44 - 20 * k, math.pi + 0.3, 2 * math.pi - 0.3, 6)
        else:                                                 # muddy toes
            E((92, 64, 40), cx, cy + 92, 380, 96)
            E((126, 92, 58), cx, cy + 84, 350, 76)
            for bx, by, br in ((-130, 84, 12), (120, 96, 9), (40, 110, 7)):
                C((150, 112, 72), cx + bx, cy + by, br)
            for sx in (-1, 1):
                fx = cx + sx * 76
                curl = 18 * k
                E((236, 182, 140), fx + 2, cy - 2 + curl, 92, 150 - curl)
                E((255, 208, 166), fx, cy - 8 + curl, 88, 146 - curl)
                for t in range(5):
                    tx = fx - sx * 30 + sx * t * 15
                    C((255, 194, 154), tx, cy - 76 + curl * 1.6 + abs(t - 1) * 2, 11 - t // 2)
                E((255, 226, 196), fx - 14, cy - 30 + curl, 24, 40)
            if k > 0.5:                                       # a little squish of mud
                for bx in (-150, -40, 50, 150):
                    E((110, 80, 50), cx + bx, cy + 60, 34, 16)

    return gfx.ss_sprite(("pmr", kind, q), 440, 340, paint)
