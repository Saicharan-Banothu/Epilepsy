"""Family account screens: Google sign-in, consent, cloud backup, explorers (child profiles),
"Who's playing?" picker, restore-after-reinstall, and the two-versions question.

Authorisation: grown-up screens (this account screen, adding/removing explorers, deleting cloud
data) sit behind the parent PIN; the backup itself lives in the hidden app folder of the signed-in
parent's own Google Drive, which only this game (and only with that parent's sign-in) can open.
"""
import contextlib
import math

import pygame

from .. import gfx, items, profiles
from ..app import Scene
from ..cloud.base import ago
from ..config import W, H, WHITE, GOLD, GREEN, BLUE, RED, PANEL, PANEL_EDGE, ORANGE, PURPLE, SKY
from .common import Confirm, menu_bg, showcase

DASH_BG = ((24, 30, 52), (34, 44, 74))
CARD = (40, 50, 84)
CARD_EDGE = (70, 84, 130)
SOFT = (190, 200, 230)
G_COLS = {"blue": (66, 133, 244), "red": (234, 67, 53), "yellow": (251, 188, 5), "green": (52, 168, 83)}
STATUS = {   # explorer backup status -> (label, colour)
    "local": ("On this device", (150, 160, 200)),
    "off": ("Not backed up", (150, 160, 200)),
    "syncing": ("Saving...", SKY),
    "backed_up": ("Backed up", GREEN),
    "pending": ("Waiting to upload", GOLD),
    "not_backed_up": ("Not backed up yet", ORANGE),
    "cloud_only": ("In the cloud", SKY),
}


# ============================================================================= small drawing helpers
_g_cache = {}


def google_g(surf, center, size):
    """The multicolour Google 'G' (anti-aliased, cached per size)."""
    size = int(size)
    img = _g_cache.get(size)
    if img is None:
        k = 4
        big = pygame.Surface((size * k, size * k), pygame.SRCALPHA)
        c = size * k / 2
        r = size * k * 0.46
        th = size * k * 0.19
        box = pygame.Rect(0, 0, 2 * r, 2 * r)
        box.center = (c, c)
        segs = [("red", 40, 145), ("yellow", 140, 220), ("green", 215, 320), ("blue", 315, 362)]
        for col, a0, a1 in segs:
            for i in range(int(th)):
                bb = box.inflate(-2 * i, -2 * i)
                pygame.draw.arc(big, G_COLS[col], bb, math.radians(a0), math.radians(a1), 2)
        pygame.draw.rect(big, G_COLS["blue"], (c - 1, c - th * 0.5, r + 1, th * 0.95))
        img = pygame.transform.smoothscale(big, (size, size))
        _g_cache[size] = img
    surf.blit(img, img.get_rect(center=(int(center[0]), int(center[1]))))


def google_button(app, surf, rect, enabled=True, label="Sign in with Google"):
    """White 'Sign in with Google' button (Google branding: white, G logo on the left)."""
    ui = app.ui
    r = pygame.Rect(rect)
    held = enabled and ui.held(r)
    top = r.move(0, 3 if held else 0)
    gfx.shadow(surf, r.move(0, 4), 18, 3, 70)
    pygame.draw.rect(surf, (210, 214, 224), r.move(0, 4), border_radius=18)
    pygame.draw.rect(surf, WHITE if enabled else (210, 212, 220), top, border_radius=18)
    pygame.draw.rect(surf, (116, 119, 117), top, 2, border_radius=18)
    gs = int(r.h * 0.5)
    tw = gfx.measure(label, 24, "title")
    x0 = top.centerx - (gs + 16 + tw) // 2
    google_g(surf, (x0 + gs // 2, top.centery), gs)
    gfx.text(surf, label, 24, (31, 31, 31) if enabled else (130, 130, 140), (x0 + gs + 16, top.centery), "midleft", "title")
    if ui.clicked(r):
        if enabled:
            app.audio.play("click")
            return True
        app.audio.play("denied")
    return False


def spinner(surf, center, t, col=WHITE, r=16, reduce_motion=False):
    """Calm loading indicator: dots that fade around a circle (no flashing)."""
    cx, cy = center
    for i in range(8):
        a = i / 8 * math.tau
        k = 0.35 if reduce_motion else 0.25 + 0.75 * (((i / 8) - t * 0.8) % 1.0)
        dot = gfx.lerp_col(CARD, col, k)
        pygame.draw.circle(surf, dot, (int(cx + math.cos(a) * r), int(cy + math.sin(a) * r)), max(2, r // 5))


def _outfit(info):
    o = dict(items.DEFAULT_OUTFIT)
    for k, v in (info.get("outfit") or {}).items():
        if (k, v) in items.BY_ID or v is None:
            o[k] = v
    return o


def initial_badge(surf, center, r, name, col=(66, 133, 244)):
    pygame.draw.circle(surf, gfx.darker(col, 0.7), (center[0], center[1] + 3), r)
    pygame.draw.circle(surf, col, center, r)
    gfx.text(surf, (name or "?")[:1].upper(), int(r * 1.1), WHITE, center, "center", "title")


def chip(surf, x, y, text, col, anchor="topright"):
    tw = gfx.measure(text, 16, "bold")
    r = pygame.Rect(0, 0, tw + 26, 28)
    setattr(r, anchor, (x, y))
    gfx.panel(surf, r, gfx.darker(col, 0.45), 14, col, 2, drop=False, top_shine=False)
    gfx.text(surf, text, 16, WHITE, r.center, "center", "bold")
    return r


def progress_line(info):
    parts = [f"Level {info.get('level', 1)}", f"{info.get('stars', 0)} stars"]
    if info.get("stages"):
        n = info["stages"]
        parts.append(f"{n} {'city' if n == 1 else 'cities'}")
    return "  -  ".join(parts)


# ============================================================================= consent
class ConsentDialog:
    """Parent/guardian consent before anything is uploaded (DPDP Act 2023 s.9 / COPPA style:
    a clear notice + an affirmative, recorded agreement by the parent; withdrawable any time)."""
    POINTS = [
        ("cloud", "What is saved", "Each explorer's game progress and rewards, Explorer Check-in answers, "
                                   "skill levels and play history (scores, response times, mood check-ins)."),
        ("lock", "Who can see it", "Only someone signed in with {email}. It is kept in a hidden app folder "
                                   "of that Google Drive - not on our servers, and the game cannot see any "
                                   "other file in the Drive."),
        ("shield", "What we never do", "No ads, no selling and no sharing. The learning engine runs on the device."),
        ("trash", "Your choice", "Turn backup off or delete every cloud copy at any time on this screen."),
    ]

    def __init__(self, email):
        self.email = email
        self.ticked = False

    def draw(self, app, surf):
        """Returns "agree", "later" or None."""
        ui = app.ui
        gfx.dim(surf, 180)
        r = pygame.Rect(0, 0, 940, 690)
        r.center = (W // 2, H // 2)
        gfx.panel(surf, r, PANEL, 26, PANEL_EDGE, 4)
        gfx.icon(surf, "shield", (r.x + 52, r.y + 44), 40, SKY)
        gfx.text(surf, "Before we back up your family's progress", 30, WHITE, (r.x + 88, r.y + 44), "midleft", "title")
        y = r.y + 84
        for icon, head, body in self.POINTS:
            gfx.icon(surf, icon, (r.x + 52, y + 14), 28, GOLD)
            gfx.text(surf, head, 24, GOLD, (r.x + 88, y + 2), "topleft", "title")
            h = gfx.text_block(surf, body.format(email=self.email or "this Google account"), 20, (225, 230, 250),
                               (r.x + 88, y + 32, r.w - 128, 80), align="left")
            y += 32 + h + 10
        box = self.box = pygame.Rect(r.x + 40, y + 6, r.w - 80, 64)
        self.agree = pygame.Rect(r.right - 380, r.bottom - 80, 340, 60)
        pygame.draw.rect(surf, (52, 62, 104), box, border_radius=16)
        cb = pygame.Rect(box.x + 18, box.centery - 18, 36, 36)
        pygame.draw.rect(surf, WHITE, cb, border_radius=8)
        pygame.draw.rect(surf, GREEN if self.ticked else (150, 160, 200), cb, 3, border_radius=8)
        if self.ticked:
            gfx.icon(surf, "check", cb.center, 28, GREEN)
        gfx.text_block(surf, "I am the parent or legal guardian of the children on this device, and I agree.", 21,
                       WHITE, (cb.right + 16, box.y + 8, box.w - 90, box.h - 10), align="left")
        if ui.clicked(box):
            self.ticked = not self.ticked
            app.audio.play("tick")
        if ui.button(surf, (r.x + 40, r.bottom - 80, 260, 60), "Not now", (90, 100, 150), size=24, sound="back"):
            return "later"
        if ui.button(surf, (r.right - 380, r.bottom - 80, 340, 60), "Agree & back up", GREEN, icon="cloud_up",
                     size=24, enabled=self.ticked):
            return "agree"
        return None


# ============================================================================= two versions question
def _score(info):
    return (info.get("stages") or 0) * 10 + (info.get("stars") or 0) + (info.get("level") or 0) * 3


def draw_conflict(app, surf):
    """Drawn by App over any menu screen while CloudSync.conflict is set."""
    c = app.cloud.conflict
    ui = app.ui
    gfx.dim(surf, 190)
    r = pygame.Rect(0, 0, 940, 520)
    r.center = (W // 2, H // 2)
    gfx.panel(surf, r, PANEL, 26, PANEL_EDGE, 4)
    loc, rem = c["local"], c["remote_summary"]
    name = loc.get("name") or rem.get("name") or "this explorer"
    gfx.title(surf, f"Two different saves for {name}", 32, (r.centerx, r.y + 44))
    gfx.text_block(surf, "This device and the cloud both have new progress. Which one should we keep?", 23,
                   (220, 226, 250), (r.x + 40, r.y + 74, r.w - 80, 60))
    best = "device" if _score(loc) >= _score(rem) else "cloud"
    choice = None
    for i, (key, title, info, when) in enumerate((("device", "This device", loc, c.get("local_updated")),
                                                  ("cloud", "Cloud backup", rem, c.get("remote_updated")))):
        cr = pygame.Rect(r.x + 40 + i * 440, r.y + 130, 420, 290)
        edge = GOLD if key == best else CARD_EDGE
        gfx.panel(surf, cr, CARD, 20, edge, 3, drop=False)
        gfx.icon(surf, "user" if key == "device" else "cloud", (cr.x + 36, cr.y + 34), 30, SKY)
        gfx.text(surf, title, 26, WHITE, (cr.x + 64, cr.y + 34), "midleft", "title")
        if key == best:
            chip(surf, cr.right - 14, cr.y + 20, "More progress", GOLD)
        showcase(app, surf, (cr.x + 80, cr.y + 206), 1.05, outfit=_outfit(info), t=1.0)
        gfx.text(surf, f"Level {info.get('level', 1)}", 24, WHITE, (cr.x + 160, cr.y + 92), "topleft", "title")
        gfx.text(surf, f"{info.get('stars', 0)} stars", 20, SOFT, (cr.x + 160, cr.y + 126), "topleft", "bold")
        n = info.get('stages', 0) or 0
        gfx.text(surf, f"{n} {'city' if n == 1 else 'cities'} finished", 20, SOFT, (cr.x + 160, cr.y + 154), "topleft", "bold")
        gfx.text(surf, f"{info.get('coins', 0) or 0} coins", 20, SOFT, (cr.x + 160, cr.y + 182), "topleft", "bold")
        if when:
            gfx.text(surf, f"Saved {ago(when)}", 17, (160, 170, 210), (cr.x + 160, cr.y + 212), "topleft", "bold")
        if ui.button(surf, (cr.x + 30, cr.bottom - 74, cr.w - 60, 58), "Keep this one",
                     GREEN if key == best else BLUE, icon="check", size=22):
            choice = key
    gfx.text(surf, "The other version is kept as a backup copy on this device.", 20, (170, 180, 215),
             (r.centerx, r.bottom - 32), "center", "bold")
    if choice:
        app.cloud.resolve(choice)
        app.toasts.push("Saved!", "Both devices will now use the same adventure", "cloud", SKY)


# ============================================================================= account screen
class AccountScene(Scene):
    music = None
    cloud_ok = True

    def __init__(self, app, back_to=None, mode="manage"):
        super().__init__(app)
        self.back_to = back_to
        self.mode = mode              # manage (parents area) / restore (fresh install)
        self.consent = None
        self.confirm = None
        self.confirm_action = None
        self.rows = []
        self.rows_t = 0
        self.restoring = None
        self.asked_consent = False
        cl = app.cloud
        if cl.signed_in:
            cl.refresh()

    # ------------------------------------------------------------------ navigation
    def back(self):
        if self.consent or self.confirm:
            self.consent = self.confirm = None
            return
        if self.back_to:
            self.app.switch(self.back_to())
        else:
            from .lobby import LobbyScene
            self.app.switch(LobbyScene(self.app))

    def continue_to_game(self):
        app = self.app
        from .boot import continue_after_profile
        app.switch(continue_after_profile(app))

    def update(self):
        super().update()
        cl = self.app.cloud
        self.rows_t -= 1
        if self.rows_t <= 0:
            self.rows = cl.explorers()
            self.rows_t = 20
        # first sign-in from this screen: ask for consent once the account info has loaded
        if (self.mode == "manage" and cl.signed_in and not cl.consent and cl.user_doc is not None
                and not self.asked_consent and not cl.jobs and self.consent is None):
            self.asked_consent = True
            self.consent = ConsentDialog(cl.user.get("email", ""))

    # ------------------------------------------------------------------ drawing
    def draw(self, surf):
        app, ui = self.app, self.app.ui
        surf.blit(gfx.vgrad(W, H, *DASH_BG), (0, 0))
        modal = self.consent is not None or self.confirm is not None
        with (ui.frozen() if modal else contextlib.nullcontext()):
            if ui.button(surf, (18, 14, 118, 56), "Back", RED, icon="back", size=22, sound="back"):
                self.back()
                return
            if self.mode == "restore":
                self._restore(surf)
            else:
                gfx.title(surf, "Family Account & Cloud Save", 34, (W // 2 + 40, 42))
                self._account_panel(surf, pygame.Rect(40, 100, 580, 600))
                self._explorers_panel(surf, pygame.Rect(640, 100, 600, 600))
            if app.cloud.test_mode:
                chip(surf, W - 20, 20, "TEST CLOUD - this computer only", ORANGE)
        if self.consent is not None:
            res = self.consent.draw(app, surf)
            if res == "agree":
                self.consent = None
                app.cloud.give_consent()
                app.audio.play("claim")
                app.toasts.push("Backup is on", "Every explorer's progress is now saved in the cloud", "cloud_up", GREEN)
            elif res == "later":
                self.consent = None
        if self.confirm is not None:
            res = self.confirm.draw(app, surf)
            if res is not None:
                act = self.confirm_action
                self.confirm = self.confirm_action = None
                if res and act:
                    act()

    def ask(self, title, body, yes, action, no="Cancel", col=RED):
        self.confirm = Confirm(title, body, yes, no, col)
        self.confirm_action = action

    # ------------------------------------------------------------------ left: the parent's account
    def _account_panel(self, surf, r):
        app, ui, cl = self.app, self.app.ui, self.app.cloud
        gfx.panel(surf, r, CARD, 22, CARD_EDGE, 2)
        kind, text = cl.status()
        if not cl.enabled:
            gfx.icon(surf, "cloud", (r.centerx, r.y + 110), 120, (110, 120, 160))
            gfx.title(surf, "Cloud save is not available yet", 28, (r.centerx, r.y + 210))
            gfx.text_block(surf, f"{text}. Every explorer's progress is safely saved on this device.", 20, SOFT,
                           (r.x + 40, r.y + 250, r.w - 80, 120))
            gfx.text_block(surf, "For the developer: follow SETUP_CLOUD.md to connect Google sign-in, then rebuild.",
                           17, (150, 160, 200), (r.x + 40, r.bottom - 90, r.w - 80, 60))
            return
        if not cl.signed_in:
            gfx.glow(surf, (r.centerx, r.y + 92), 90, (120, 170, 255), 0.35)
            gfx.icon(surf, "cloud_up", (r.centerx, r.y + 92), 116, (200, 225, 255), (40, 70, 140))
            gfx.title(surf, "Keep every adventure safe", 30, (r.centerx, r.y + 182))
            gfx.text_block(surf, "Sign in with a parent's Google account to back up each child's journey. "
                                 "If the game is deleted or you change phones, sign in again and carry on exactly "
                                 "where they stopped - on any phone, tablet or computer.", 19, SOFT,
                           (r.x + 36, r.y + 214, r.w - 72, 140))
            gr = pygame.Rect(0, 0, 430, 74)
            gr.midtop = (r.centerx, r.y + 380)
            if cl.state in ("signing_in", "starting"):
                spinner(surf, (gr.x + 30, gr.centery), self.t, SKY, reduce_motion=app.settings.get("reduce_motion"))
                gfx.text_block(surf, cl.message or "Connecting...", 18, WHITE, (gr.x + 60, gr.y, gr.w - 40, gr.h),
                               align="left")
                if cl.state == "signing_in" and ui.button(surf, (r.centerx - 90, gr.bottom + 16, 180, 50), "Cancel",
                                                         (90, 100, 150), size=20, sound="back"):
                    cl.cancel_sign_in()
            elif google_button(app, surf, gr):
                cl.sign_in()
            if cl.message and cl.state == "signed_out":
                gfx.text_block(surf, cl.message, 18, ORANGE, (r.x + 36, r.y + 470, r.w - 72, 60))
            gfx.text_block(surf, "For parents and guardians. Children never need their own account.", 17,
                           (150, 160, 200), (r.x + 36, r.bottom - 64, r.w - 72, 50))
            return
        # ---- signed in
        u = cl.user
        initial_badge(surf, (r.x + 58, r.y + 58), 30, u.get("name") or u.get("email"))
        gfx.text(surf, u.get("name") or "Parent account", 26, WHITE, (r.x + 102, r.y + 36), "topleft", "title")
        gfx.text(surf, u.get("email", ""), gfx.fit_size(u.get("email", ""), 18, r.w - 130, "bold"), SOFT,
                 (r.x + 102, r.y + 68), "topleft", "bold")
        sr = pygame.Rect(r.x + 24, r.y + 112, r.w - 48, 84)
        col = {"ok": GREEN, "work": SKY, "offline": (150, 160, 200), "error": RED, "consent": GOLD}.get(kind, SOFT)
        gfx.panel(surf, sr, (30, 38, 66), 16, col, 2, drop=False, top_shine=False)
        if kind == "work":
            spinner(surf, (sr.x + 38, sr.centery), self.t, SKY, reduce_motion=app.settings.get("reduce_motion"))
        else:
            gfx.icon(surf, {"ok": "check", "offline": "cloud", "error": "cross", "consent": "shield"}.get(kind, "cloud"),
                     (sr.x + 38, sr.centery), 34, col)
        n_lines = len(gfx.wrap(text, 19, sr.w - 84))
        th = int(gfx.font(19).get_linesize() * 1.15) * n_lines
        gfx.text_block(surf, text, 19, WHITE, (sr.x + 70, sr.centery - th // 2, sr.w - 84, th + 6), align="left")
        y = sr.bottom + 18
        if not cl.consent:
            if ui.button(surf, (r.x + 24, y, r.w - 48, 66), "Turn on backup", GREEN, icon="cloud_up", size=24):
                self.consent = ConsentDialog(u.get("email", ""))
            y += 84
        else:
            busy = bool(cl.syncing) or cl.state == "working"
            if ui.button(surf, (r.x + 24, y, 262, 62), "Back up now", BLUE, icon="cloud_up", size=22, enabled=not busy):
                cl.sync_all()
            if ui.button(surf, (r.right - 286, y, 262, 62), "Sign out", (90, 100, 150), icon="back", size=22):
                self.ask("Sign out?", "Backups stop on this device until you sign in again. Progress stays on this "
                         "device.", "Sign out", cl.sign_out, col=BLUE)
            y += 82
            tr = pygame.Rect(r.x + 24, y, r.w - 48, 56)
            gfx.text(surf, "Back up automatically", 21, WHITE, (tr.x + 4, tr.centery), "midleft", "title")
            v = ui.toggle(surf, pygame.Rect(tr.right - 90, tr.centery - 18, 84, 36), cl.auto)
            if v != cl.auto:
                cl.set_auto(v)
            y += 66
        if not cl.consent:
            if ui.button(surf, (r.x + 24, y, r.w - 48, 58), "Sign out", (90, 100, 150), icon="back", size=22):
                cl.sign_out()
            y += 76
        # ---- privacy
        pr = pygame.Rect(r.x + 24, max(y + 6, r.bottom - 196), r.w - 48, 176)
        pygame.draw.line(surf, CARD_EDGE, (pr.x, pr.y - 8), (pr.right, pr.y - 8), 2)
        gfx.icon(surf, "lock", (pr.x + 16, pr.y + 18), 26, GOLD)
        gfx.text(surf, "Privacy", 22, GOLD, (pr.x + 40, pr.y + 18), "midleft", "title")
        gfx.text_block(surf, "Kept in a hidden folder of this Google account's own Drive. No ads, never "
                             "sold or shared. You can delete every cloud copy at any time.", 19, SOFT,
                       (pr.x, pr.y + 40, pr.w, 70), align="left")
        if ui.button(surf, (pr.x, pr.bottom - 62, pr.w, 56), "Delete cloud data...", (170, 60, 70), icon="trash",
                     size=21, enabled=cl.state not in ("working",)):
            self.ask("Delete all cloud data?", "Every explorer's cloud copy and the consent record will be deleted "
                     "and backup turns off. Progress on this device is kept.", "Delete",
                     lambda: cl.erase_all(lambda ok: app.toasts.push(
                         "Cloud data deleted" if ok else "Could not delete", "Progress on this device is kept" if ok
                         else "Please try again when online", "trash", GREEN if ok else RED)))

    # ------------------------------------------------------------------ right: explorers
    def _explorers_panel(self, surf, r):
        app, ui, cl = self.app, self.app.ui, self.app.cloud
        gfx.panel(surf, r, CARD, 22, CARD_EDGE, 2)
        gfx.text(surf, "Explorers", 28, WHITE, (r.x + 24, r.y + 18), "topleft", "title")
        gfx.text(surf, "Tap Play to switch who is playing", 20, SOFT, (r.x + 24, r.y + 56), "topleft", "bold")
        rows = self.rows or cl.explorers()
        y = r.y + 90
        max_rows = 5
        for row in rows[:max_rows]:
            self._row(surf, pygame.Rect(r.x + 16, y, r.w - 32, 86), row)
            y += 94
        if len(rows) > max_rows:
            gfx.text(surf, f"+ {len(rows) - max_rows} more", 18, SOFT, (r.centerx, y + 4), "midtop", "bold")
        n_local = len(app.profiles.children)
        if ui.button(surf, (r.x + 24, r.bottom - 82, r.w - 48, 62), "Add an explorer", PURPLE, icon="plus", size=24,
                     enabled=n_local < profiles.MAX_PROFILES):
            app.add_profile()
            from .boot import NameScene
            app.switch(NameScene(app, first_run=True))

    def _row(self, surf, rr, row):
        app, ui, cl = self.app, self.app.ui, self.app.cloud
        info = row["info"]
        active = row["local"] and row["id"] == app.pid
        gfx.panel(surf, rr, (48, 60, 100) if active else (34, 42, 72), 16, GOLD if active else CARD_EDGE, 2, drop=False,
                  top_shine=False)
        showcase(app, surf, (rr.x + 48, rr.bottom - 8), 0.72, outfit=_outfit(info), t=1.0)
        name = info.get("name") or "Explorer"
        gfx.text(surf, name, gfx.fit_size(name, 24, 220, "title"), WHITE, (rr.x + 100, rr.y + 14), "topleft", "title")
        gfx.text(surf, progress_line(info), 16, SOFT, (rr.x + 100, rr.y + 50), "topleft", "bold")
        label, col = STATUS.get(row["status"], ("", SOFT))
        if label:
            chip(surf, rr.right - 12, rr.y + 10, label, col)
        bx = rr.right - 12
        if row["local"]:
            # remove from this device
            tr = pygame.Rect(0, 0, 44, 40)
            tr.bottomright = (bx, rr.bottom - 8)
            if ui.button(surf, tr, "", (120, 70, 90), icon="trash", icon_size=22, sound="click"):
                kept = row["status"] in ("backed_up", "pending")
                self.ask(f"Remove {name}?", (f"{name} is removed from this device. The cloud backup is kept, so you "
                                              "can download it again.") if kept else
                         (f"{name}'s progress on this device will be deleted. It is not backed up, so it cannot "
                          "be brought back."), "Remove", lambda pid=row["id"]: self._remove_local(pid))
            bx = tr.x - 10
            if active:
                chip(surf, bx, rr.bottom - 48, "Playing now", GREEN)
            else:
                br = pygame.Rect(0, 0, 120, 40)
                br.bottomright = (bx, rr.bottom - 8)
                if ui.button(surf, br, "Play", GREEN, icon="play", size=20):
                    app.switch_profile(row["id"])
                    app.toasts.push(f"Hi {name}!", "Ready for your adventure", "user", GREEN)
                bx = br.x - 10
            if row["status"] == "off" and cl.signed_in and cl.consent:
                br = pygame.Rect(0, 0, 130, 40)
                br.bottomright = (bx, rr.bottom - 8)
                if ui.button(surf, br, "Back up", BLUE, icon="cloud_up", size=19):
                    cl.enable_backup(row["id"])
        else:
            tr = pygame.Rect(0, 0, 44, 40)
            tr.bottomright = (bx, rr.bottom - 8)
            if ui.button(surf, tr, "", (120, 70, 90), icon="trash", icon_size=22):
                self.ask(f"Delete {name} from the cloud?", f"{name}'s cloud backup will be deleted for good. "
                         "It is not on this device.", "Delete", lambda pid=row["id"]: cl.remove_from_cloud(pid))
            br = pygame.Rect(0, 0, 150, 40)
            br.bottomright = (tr.x - 10, rr.bottom - 8)
            busy = row["id"] in cl.syncing
            if ui.button(surf, br, "Saving..." if busy else "Download", BLUE, icon=None if busy else "download",
                         size=19, enabled=not busy and len(app.profiles.children) < profiles.MAX_PROFILES):
                cl.download(row["id"])

    def _remove_local(self, pid):
        self.app.remove_profile(pid)
        self.rows_t = 0

    # ------------------------------------------------------------------ restore after reinstall / new phone
    def _restore(self, surf):
        app, ui, cl = self.app, self.app.ui, self.app.cloud
        gfx.title(surf, "Welcome back!", 46, (W // 2, 70), GOLD)
        if cl.test_mode:
            pass
        r = pygame.Rect(0, 0, 900, 540)
        r.midtop = (W // 2, 130)
        gfx.panel(surf, r, CARD, 26, CARD_EDGE, 3)
        if not cl.enabled:
            gfx.text_block(surf, "Cloud save is not available in this version, so progress can't be brought back "
                                 "from another device yet.", 22, SOFT, (r.x + 60, r.y + 120, r.w - 120, 120))
            if ui.button(surf, (r.centerx - 210, r.bottom - 110, 420, 76), "Start a new adventure", GREEN,
                         icon="play", size=26):
                self.back()
            return
        if not cl.signed_in:
            gfx.icon(surf, "cloud", (r.centerx, r.y + 90), 110, (200, 225, 255), (40, 70, 140))
            gfx.text_block(surf, "Sign in with the Google account a parent used before, and your explorer's "
                                 "adventure comes back - coins, outfits, cities and all.", 22, WHITE,
                           (r.x + 60, r.y + 160, r.w - 120, 110))
            gr = pygame.Rect(0, 0, 440, 78)
            gr.midtop = (r.centerx, r.y + 290)
            if cl.state in ("signing_in", "starting"):
                spinner(surf, (gr.centerx, gr.centery - 8), self.t, SKY, 22, app.settings.get("reduce_motion"))
                gfx.text_block(surf, cl.message or "Connecting...", 18, SOFT, (r.x + 80, gr.bottom, r.w - 160, 60))
            elif google_button(app, surf, gr):
                cl.sign_in()
            if cl.message and cl.state == "signed_out":
                gfx.text_block(surf, cl.message, 18, ORANGE, (r.x + 60, gr.bottom + 12, r.w - 120, 50))
            if ui.button(surf, (r.centerx - 200, r.bottom - 92, 400, 66), "Start a new adventure instead",
                         (90, 100, 150), size=21, sound="back"):
                self.back()
            return
        kids = cl.cloud_children
        if kids is None or self.restoring:
            spinner(surf, (r.centerx, r.y + 200), self.t, SKY, 26, app.settings.get("reduce_motion"))
            gfx.text(surf, "Bringing your explorer back..." if self.restoring else "Looking for your explorers...",
                     24, WHITE, (r.centerx, r.y + 260), "center", "title")
            return
        if not kids:
            gfx.text_block(surf, f"No saved explorers were found for {cl.user.get('email', 'this account')}.", 22,
                           WHITE, (r.x + 60, r.y + 110, r.w - 120, 80))
            if ui.button(surf, (r.x + 60, r.bottom - 110, 370, 70), "Try another account", BLUE, icon="refresh", size=22):
                cl.sign_out()
                cl.sign_in()
            if ui.button(surf, (r.right - 430, r.bottom - 110, 370, 70), "Start a new adventure", GREEN, icon="play",
                         size=22):
                self.back()
            return
        gfx.text(surf, "Who is coming back?", 28, WHITE, (r.centerx, r.y + 40), "center", "title")
        n = min(4, len(kids))
        cw = 200
        gap = 16
        x0 = r.centerx - (n * cw + (n - 1) * gap) // 2
        for i, b in enumerate(kids[:4]):
            info = b.get("summary") or {}
            cr = pygame.Rect(x0 + i * (cw + gap), r.y + 80, cw, 300)
            hov = ui.hover(cr)
            gfx.panel(surf, cr, (52, 64, 106) if hov else (40, 50, 88), 20, GOLD if hov else CARD_EDGE, 3, drop=False)
            showcase(app, surf, (cr.centerx, cr.y + 190), 1.5, outfit=_outfit(info), t=self.t)
            nm = info.get("name") or "Explorer"
            gfx.text(surf, nm, gfx.fit_size(nm, 26, cw - 20, "title"), WHITE, (cr.centerx, cr.y + 222), "center", "title")
            gfx.text(surf, f"Level {info.get('level', 1)}  -  {info.get('stars', 0)} stars", 16, SOFT,
                     (cr.centerx, cr.y + 252), "center", "bold")
            if b.get("updated"):
                gfx.text(surf, f"saved {ago(b['updated'])}", 15, (150, 160, 200), (cr.centerx, cr.y + 276), "center", "bold")
            if ui.clicked(cr):
                app.audio.play("click")
                self._bring_back(b["id"])
        if ui.button(surf, (r.centerx - 200, r.bottom - 92, 400, 66), "Start a new adventure instead",
                     (90, 100, 150), size=21, sound="back"):
            self.back()

    def _bring_back(self, cid):
        app = self.app
        old = app.pid
        old_pristine = app.profiles.is_pristine(old, app.save)
        self.restoring = cid

        def done(ok):
            self.restoring = None
            if not ok:
                app.toasts.push("Could not bring it back", "Please check the internet and try again", "cross", RED)
                return
            if old_pristine and old != app.pid and app.profiles.get(old) is not None:
                app.remove_profile(old)          # the empty explorer made on first launch
            name = app.save.get("player_name", "Explorer")
            app.audio.play("claim")
            app.overlay_fx.confetti(W // 2, 200, 50)
            app.toasts.push(f"Welcome back, {name}!", "Your adventure continues where you stopped", "star", GOLD)
            self.continue_to_game()

        app.cloud.download(cid, activate=True, on_done=done)


# ============================================================================= who's playing?
class WhoScene(Scene):
    """Shown at start-up when more than one child plays on this device."""
    music = "lobby"
    cloud_ok = True

    def draw(self, surf):
        app, ui = self.app, self.app.ui
        menu_bg(surf, self.t, reduce_motion=app.settings.get("reduce_motion"))
        gfx.title(surf, "Who's playing?", 54, (W // 2, 66), WHITE)
        kids = list(app.profiles.children)
        can_add = len(kids) < profiles.MAX_PROFILES
        cards = kids + (["add"] if can_add else [])
        per_row = 4 if len(cards) > 6 else (3 if len(cards) > 4 else len(cards))
        per_row = max(1, per_row)
        rows = (len(cards) + per_row - 1) // per_row
        cw, ch, gap = 250, 250 if rows > 1 else 300, 22
        y0 = 130 if rows > 1 else 170
        for i, k in enumerate(cards):
            row, col = divmod(i, per_row)
            n_in_row = min(per_row, len(cards) - row * per_row)
            x0 = W // 2 - (n_in_row * cw + (n_in_row - 1) * gap) // 2
            cr = pygame.Rect(x0 + col * (cw + gap), y0 + row * (ch + gap), cw, ch)
            hov = ui.hover(cr)
            if k == "add":
                gfx.panel(surf, cr, (70, 76, 150) if hov else (58, 64, 130), 24, (150, 160, 230), 3, drop=False)
                gfx.icon(surf, "plus", (cr.centerx, cr.centery - 20), 64, WHITE)
                gfx.text(surf, "New explorer", 24, WHITE, (cr.centerx, cr.centery + 44), "center", "title")
                gfx.text(surf, "(grown-ups)", 16, (210, 214, 250), (cr.centerx, cr.centery + 72), "center", "bold")
                if ui.clicked(cr):
                    app.audio.play("click")
                    from .therapist import PinScene

                    def make_new():
                        app.add_profile()
                        from .boot import NameScene
                        return NameScene(app, first_run=True)
                    app.switch(PinScene(app, back_to=lambda: WhoScene(app), then=make_new))
                continue
            last = k["id"] == app.pid
            gfx.panel(surf, cr, PANEL if not hov else gfx.lighter(PANEL, 0.12), 24, GOLD if last else PANEL_EDGE, 4)
            showcase(app, surf, (cr.centerx, cr.y + ch - 96), 1.55 if ch < 300 else 1.8, outfit=_outfit(k), t=self.t)
            nm = k.get("name") or "Explorer"
            gfx.text(surf, nm, gfx.fit_size(nm, 30, cw - 24, "title"), WHITE, (cr.centerx, cr.bottom - 58), "center",
                     "title", shadow=(0, 0, 0))
            gfx.text(surf, f"Level {k.get('level', 1)}  -  {k.get('stars', 0)} stars", 17, (215, 220, 250),
                     (cr.centerx, cr.bottom - 26), "center", "bold")
            if last:
                chip(surf, cr.right - 10, cr.y + 10, "Last played", GOLD)
            if ui.clicked(cr):
                app.audio.play("click")
                app.switch_profile(k["id"])
                from .boot import continue_after_profile
                app.switch(continue_after_profile(app))
        if ui.button(surf, (W - 230, H - 74, 212, 56), "Grown-ups", PURPLE, icon="shield", size=21):
            from .therapist import PinScene
            app.switch(PinScene(app, back_to=lambda: WhoScene(app),
                                then=lambda: AccountScene(app, back_to=lambda: WhoScene(app))))

    def back(self):
        from .boot import WelcomeScene
        self.app.switch(WelcomeScene(self.app))
