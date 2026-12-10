"""Wardrobe (inventory + shop) with live try-on preview."""
import contextlib
import math
import random

import pygame

from .. import gfx, items
from ..app import Scene
from ..character import draw_pet
from ..config import (W, H, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, RARITY,
                      ORANGE, PURPLE, GRAY_DARK, PINK)
from ..missions import ACH_BY_ID, TIER_NAMES
from ..ui import Scroll
from .common import menu_bg, header, showcase, Confirm

COLS = 4
CARD_W, CARD_H = 180, 196
GRID = pygame.Rect(462, 168, 800, 400)


class WardrobeScene(Scene):
    music = "lobby"
    cloud_ok = True

    def __init__(self, app):
        super().__init__(app)
        self.tab = 0
        self.sel = None
        self.preview = dict(app.save["outfit"])
        self.scroll = Scroll(GRID)
        self.thumbs = {}
        self.owned_only = False
        self.confirm = None
        self.pending = None
        self.pop_t = 0.0

    def back(self):
        from .lobby import LobbyScene
        self.app.switch(LobbyScene(self.app))

    # ------------------------------------------------------------------ helpers
    @property
    def slot(self):
        return items.SLOTS[self.tab][0]

    def owned(self, it):
        return items.item_key(it["slot"], it["id"]) in self.app.save["owned"]

    def equipped(self, it):
        return self.app.save["outfit"].get(it["slot"]) == it["id"]

    def lock_reason(self, it):
        if self.owned(it):
            return None
        if it["unlock"]:
            a = ACH_BY_ID.get(it["unlock"]["ach"])
            return f"Earn badge: {a['name']} ({TIER_NAMES[it['unlock']['tier'] - 1]})" if a else "Special reward"
        if self.app.save["level"] < it["min_level"]:
            return f"Reach level {it['min_level']}"
        return None

    def thumb(self, it):
        key = (it["slot"], it["id"])
        s = self.thumbs.get(key)
        if s is not None:
            return s
        s = pygame.Surface((CARD_W - 20, 112), pygame.SRCALPHA)
        o = dict(items.DEFAULT_OUTFIT)
        sl = it["slot"]
        if sl == "pet":
            draw_pet(s, it["id"], (s.get_width() // 2, 56), 1.9, 1.0)
        elif sl == "trail":
            self.app.avatar.draw(s, (s.get_width() // 2 + 24, 104), 1.05, o, {"t": 1.0})
            for i in range(6):
                x, y = 30 + i * 9, 60 + math.sin(i) * 14
                _trail_glyph(s, it["id"], x, y, 7 - i * 0.6)
        else:
            if sl == "skin":
                o["skin"] = it["id"]
            else:
                o[sl] = it["id"]
            sc = 1.12 if sl in ("hat", "back") else 1.35
            yb = 108 if sl in ("hat",) else (104 if sl == "back" else 112 + (12 if sl in ("eyes", "neck") else 0))
            self.app.avatar.draw(s, (s.get_width() // 2 + (10 if sl == "back" else 0), yb), sc, o, {"t": 1.0, "airborne": sl == "back"})
        self.thumbs[key] = s
        return s

    # ------------------------------------------------------------------ actions
    def select(self, it):
        self.sel = it
        sl = it["slot"]
        self.preview = dict(self.app.save["outfit"])
        self.preview[sl] = it["id"]
        self.pop_t = 0.35
        self.app.audio.play("equip")
        seen = self.app.save.setdefault("seen_items", [])
        k = items.item_key(sl, it["id"])
        if k not in seen:
            seen.append(k)

    def equip(self, it):
        sv = self.app.save
        sl = it["slot"]
        if sv["outfit"].get(sl) == it["id"] and sl != "skin":
            sv["outfit"][sl] = None
        else:
            sv["outfit"][sl] = it["id"]
        self.preview = dict(sv["outfit"])
        self.app.audio.play("equip")
        self.app.overlay_fx.sparkle(210, 300, (255, 230, 150), 6, screen=True)
        self.app.mark_dirty()

    def buy(self, it):
        sv = self.app.save
        bal = sv["coins"] if it["cur"] == "coins" else sv["stars"]
        if bal < it["price"]:
            self.app.audio.play("denied")
            self.app.toasts.push("Not enough " + ("coins" if it["cur"] == "coins" else "stars") + " yet!",
                                 "Play stages and finish missions to earn more", "coin" if it["cur"] == "coins" else "star",
                                 GOLD, None)
            return
        if it["cur"] == "coins":
            sv["coins"] -= it["price"]
        else:
            sv["stars"] -= it["price"]
        sv["owned"].append(items.item_key(it["slot"], it["id"]))
        sv["stats"]["items_owned"] = len(sv["owned"])
        self.app.audio.play("purchase")
        self.app.overlay_fx.confetti(230, 300, 40)
        self.app.missions.emit("purchase")
        self.equip(it)

    def randomize(self):
        sv = self.app.save
        for sl, _, _ in items.SLOTS:
            opts = [i["id"] for i in items.items_for(sl) if self.owned(i)]
            if sl != "skin":
                opts.append(None)
            if opts:
                sv["outfit"][sl] = random.choice(opts)
        self.preview = dict(sv["outfit"])
        self.app.audio.play("equip")
        self.app.overlay_fx.sparkle(230, 380, (200, 180, 255), 16, screen=True)
        self.app.mark_dirty()

    # ------------------------------------------------------------------ draw
    def draw(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        modal = self.confirm is not None
        menu_bg(surf, self.t, (70, 60, 160), (190, 100, 170), app.settings.get("reduce_motion"))
        ctx = ui.frozen() if modal else contextlib.nullcontext()
        with ctx:
            if header(app, surf, "Wardrobe", "shirt"):
                self.back()
            self._draw_preview(surf)
            self._draw_grid(surf)
            self._draw_detail(surf)
        if modal:
            r = self.confirm.draw(app, surf)
            if r is not None:
                if r:
                    self.buy(self.pending)
                self.confirm = None
                self.pending = None

    def _draw_preview(self, surf):
        app, ui = self.app, self.app.ui
        pr = pygame.Rect(18, 100, 424, 520)
        gfx.panel(surf, pr, PANEL, 26, PANEL_EDGE, 3)
        gfx.glow(surf, (pr.centerx, 330), 170, (120, 110, 220), 0.25)
        self.pop_t = max(0.0, self.pop_t - 1 / 60)
        pop = 1 + 0.08 * math.sin(self.pop_t / 0.35 * math.pi) if self.pop_t > 0 else 1
        clip = surf.get_clip()
        surf.set_clip(pr.inflate(-6, -6))
        showcase(app, surf, (pr.centerx - 24, 440), 2.75 * pop, self.preview, self.t, "happy" if self.pop_t > 0 else "normal")
        surf.set_clip(clip)
        trying = self.preview != app.save["outfit"]
        gfx.text(surf, "Trying on..." if trying else "Your look", 24, (255, 230, 150) if trying else WHITE,
                 (pr.centerx, pr.y + 26), "center", "title")
        # equipped slots summary (tap to jump to that tab)
        n = len(items.SLOTS)
        for i, (sl, name, icon) in enumerate(items.SLOTS):
            cx = pr.x + 38 + i * ((pr.w - 76) / (n - 1))
            cy = pr.bottom - 108
            on = app.save["outfit"].get(sl) is not None
            col = GREEN if on else (70, 76, 130)
            pygame.draw.circle(surf, gfx.darker(col, 0.7), (int(cx), cy + 3), 24)
            pygame.draw.circle(surf, col, (int(cx), cy), 24)
            gfx.icon(surf, icon, (int(cx), cy), 26, WHITE)
            if ui.clicked(pygame.Rect(cx - 26, cy - 26, 52, 52)):
                app.audio.play("click")
                self.tab = i
                self.scroll.offset = 0
        if trying:
            if ui.button(surf, (pr.x + 24, pr.bottom - 70, 180, 54), "Undo", GRAY_DARK, icon="refresh", size=22):
                self.preview = dict(app.save["outfit"])
                self.sel = None
        if ui.button(surf, (pr.right - 204, pr.bottom - 70, 180, 54), "Surprise", ORANGE, icon="sparkle", size=22):
            self.randomize()

    def _draw_grid(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        labels = [(name, icon) for _, name, icon in items.SLOTS]
        tr = pygame.Rect(458, 100, 808, 56)
        # tabs (icon only on narrow buttons, name for the selected one)
        n = len(labels)
        w = tr.w / n
        for i, (name, icon) in enumerate(labels):
            r = pygame.Rect(int(tr.x + i * w) + 3, tr.y, int(w) - 6, tr.h)
            sel = i == self.tab
            if ui.button(surf, r, name if sel else "", PINK if sel else (80, 88, 150), icon=icon, size=18, icon_size=26, sound="click"):
                self.tab = i
                self.scroll.offset = 0
        lst = items.items_for(self.slot)
        if self.owned_only:
            lst = [i for i in lst if self.owned(i)]
        rows = (len(lst) + COLS - 1) // COLS
        self.scroll.content_h = rows * (CARD_H + 14) + 10
        self.scroll.update(ui)
        gfx.fill_alpha(surf, GRID.inflate(8, 8), (14, 16, 40, 110), 18)
        self.scroll.begin(surf)
        seen = set(sv.get("seen_items", []))
        for idx, it in enumerate(lst):
            col_i, row = idx % COLS, idx // COLS
            r = pygame.Rect(GRID.x + 8 + col_i * (CARD_W + 16), GRID.y + 8 + row * (CARD_H + 14) - self.scroll.y, CARD_W, CARD_H)
            if r.bottom < GRID.y or r.y > GRID.bottom:
                continue
            self._card(surf, r, it, items.item_key(it["slot"], it["id"]) not in seen)
            if ui.clicked(r, clip=GRID):
                self.select(it)
        self.scroll.end(surf)
        if not lst:
            gfx.text(surf, "Nothing here yet - visit the shop tab!", 24, WHITE, GRID.center, "center", "title")
        # owned filter
        fr = pygame.Rect(GRID.right - 196, GRID.bottom + 14, 30, 30)
        val = ui.toggle(surf, pygame.Rect(fr.x, fr.y, 60, 32), self.owned_only)
        if val != self.owned_only:
            self.owned_only = val
            self.scroll.offset = 0
        gfx.text(surf, "Owned only", 20, WHITE, (fr.x + 72, fr.y + 16), "midleft", "bold")
        owned_n = sum(1 for i in items.items_for(self.slot) if self.owned(i))
        gfx.text(surf, f"{owned_n}/{len(items.items_for(self.slot))} collected", 20, (200, 206, 240),
                 (GRID.x + 4, GRID.bottom + 30), "midleft", "bold")

    def _card(self, surf, r, it, is_new):
        rar = RARITY[it["rarity"]]["col"]
        sel = self.sel is it
        own, eq = self.owned(it), self.equipped(it)
        lock = self.lock_reason(it)
        base = gfx.lerp_col((44, 50, 96), rar, 0.18)
        gfx.panel(surf, r, base, 18, WHITE if sel else rar, 4 if sel else 3, drop=True)
        # rarity glow band
        gfx.fill_alpha(surf, (r.x + 4, r.y + 4, r.w - 8, 118), (*rar, 40), 14)
        th = self.thumb(it)
        surf.blit(th, (r.x + 10, r.y + 8))
        name = it["name"]
        gfx.text(surf, name, gfx.fit_size(name, 20, r.w - 14, "title"), WHITE, (r.centerx, r.y + 136), "center", "title")
        tag = pygame.Rect(r.x + 10, r.bottom - 42, r.w - 20, 32)
        if eq:
            pygame.draw.rect(surf, GREEN, tag, border_radius=12)
            gfx.text(surf, "Wearing", 18, WHITE, tag.center, "center", "title")
        elif own:
            pygame.draw.rect(surf, BLUE, tag, border_radius=12)
            gfx.text(surf, "Owned", 18, WHITE, tag.center, "center", "title")
        elif lock:
            pygame.draw.rect(surf, (60, 64, 96), tag, border_radius=12)
            gfx.icon(surf, "lock", (tag.x + 18, tag.centery), 20, (200, 200, 220))
            lab = "Reward" if it["unlock"] else f"Level {it['min_level']}"
            gfx.text(surf, lab, 17, (220, 220, 235), (tag.x + 34, tag.centery), "midleft", "title")
        else:
            pygame.draw.rect(surf, (30, 32, 62), tag, border_radius=12)
            ic = "coin" if it["cur"] == "coins" else "star"
            gfx.icon(surf, ic, (tag.x + 20, tag.centery), 22, STAR)
            gfx.text(surf, str(it["price"]), 20, WHITE, (tag.x + 38, tag.centery), "midleft", "title")
        if is_new and not own:
            nr = pygame.Rect(r.right - 54, r.y + 6, 48, 22)
            pygame.draw.rect(surf, PINK, nr, border_radius=10)
            gfx.text(surf, "NEW", 15, WHITE, nr.center, "center", "title")

    def _draw_detail(self, surf):
        app, ui, sv = self.app, self.app.ui, self.app.save
        dr = pygame.Rect(458, 628, 808, 84)
        gfx.panel(surf, dr, PANEL, 20, PANEL_EDGE, 3)
        it = self.sel
        if it is None or it["slot"] != self.slot:
            gfx.text(surf, "Tap an item to try it on!", 24, WHITE, (dr.x + 24, dr.centery), "midleft", "title")
            return
        rar = RARITY[it["rarity"]]
        gfx.text(surf, it["name"], 26, WHITE, (dr.x + 22, dr.y + 12), "topleft", "title")
        rr = pygame.Rect(dr.x + 22, dr.y + 48, 108, 26)
        pygame.draw.rect(surf, rar["col"], rr, border_radius=13)
        gfx.text(surf, rar["name"], 16, INK, rr.center, "center", "title")
        desc = self.lock_reason(it) or it["desc"] or items.SLOT_NAMES[it["slot"]]
        gfx.text(surf, desc, gfx.fit_size(desc, 19, 360, "bold"), (210, 216, 245), (dr.x + 142, dr.y + 61), "midleft", "bold")
        br = pygame.Rect(dr.right - 230, dr.y + 12, 210, 60)
        if self.owned(it):
            if self.equipped(it):
                if it["slot"] != "skin":
                    if ui.button(surf, br, "Take off", GRAY_DARK, icon="cross", size=22):
                        self.equip(it)
                else:
                    ui.button(surf, br, "Wearing", GREEN, icon="check", size=22, enabled=False)
            elif ui.button(surf, br, "Wear it!", GREEN, icon="check", size=24):
                self.equip(it)
        elif self.lock_reason(it):
            ui.button(surf, br, "Locked", GRAY_DARK, icon="lock", size=22, enabled=False)
        else:
            cur_icon = "coin" if it["cur"] == "coins" else "star"
            afford = (sv["coins"] if it["cur"] == "coins" else sv["stars"]) >= it["price"]
            if ui.button(surf, br, f"Buy {it['price']}", ORANGE if afford else GRAY_DARK, icon=cur_icon, size=24):
                if afford:
                    self.pending = it
                    unit = "coins" if it["cur"] == "coins" else "stars"
                    self.confirm = Confirm("Buy this item?", f"{it['name']} for {it['price']} {unit}.", "Buy!", "Not now", GREEN)
                else:
                    self.buy(it)


def _trail_glyph(s, kind, x, y, r):
    if kind in ("sparkle", "bolts"):
        gfx.glow(s, (x, y), int(r * 1.6), (255, 230, 140), 0.9)
    elif kind == "bubbles":
        pygame.draw.circle(s, (170, 220, 255), (int(x), int(y)), int(r), 2)
    elif kind == "hearts":
        pygame.draw.polygon(s, (255, 130, 180), gfx.heart_points(x, y, r * 2))
    elif kind == "leaves":
        pygame.draw.ellipse(s, (120, 200, 90), (x - r, y - r / 2, r * 2, r))
    elif kind == "snow":
        for i in range(3):
            a = i * math.pi / 3
            pygame.draw.line(s, WHITE, (x - math.cos(a) * r, y - math.sin(a) * r), (x + math.cos(a) * r, y + math.sin(a) * r), 2)
    elif kind == "rainbow":
        c = pygame.Color(0)
        c.hsva = ((x * 6) % 360, 45, 100, 100)
        gfx.glow(s, (x, y), int(r * 1.5), (c.r, c.g, c.b), 1.0, add=False)
    elif kind == "stars":
        pygame.draw.polygon(s, (255, 220, 120), gfx.star_points(x, y, r, r * 0.45))
