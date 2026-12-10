"""Gameplay scene + challenge overlays (research-based exercises chosen for this child by the
cognitive engine, City Guardian boss), calm break, pause menu and stage summary."""
import datetime
import math
import random
import time

import pygame

from .. import gfx, host, state, analytics, level as lv
from ..app import Scene
from ..character import draw_pet
from ..config import (W, H, SW, WHITE, INK, GOLD, STAR, GREEN, BLUE, RED, PANEL, PANEL_LIGHT, PANEL_EDGE, ORANGE, PURPLE,
                      TEAL, PINK, SKY, GRAY_DARK, CONT_DATA, WORLDS_DATA, STAGE_TIERS, PAPER, CREAM)
from ..fx import Particles, Camera, FloatText, Ring
from .. import exercises as ex
from ..cognitive import catalog
from ..citybg import CityBackground
from .. import setpieces, moves
from ..art import critters
from .common import pill, Confirm
from ..zdraw import zd, zoom_for

AVATAR_SCALE = 0.625  # 64-unit body -> 40 px hitbox
INTRO_S = 3.6         # city welcome postcard
# mission categories of the activities (daily missions such as "Play 3 focus games") come from the catalogue
CATEGORY = {f: d.get("cat", "focus") for f, d in catalog.FAMILIES.items()}
LEGACY_CAT = {"culture_quest": "geography", "switch_sort": "logic", "n_back": "logic", "math_trail": "math",
              "rule_detective": "logic", "tower_planner": "logic", "pattern_path": "logic", "star_trails": "logic"}
MEMORY_FAMILIES = {"memory_path", "sound_sequence", "backpack", "little_chef", "postcard"}
SPEED_FAMILIES = {"lightning", "sorting_station", "signal_stop"}


class PlayScene(Scene):
    music = "play"
    show_cursor = False
    toast_y = 92

    @property
    def hold_toasts(self):
        return isinstance(self.overlay, (ExerciseOverlay, BossOverlay, CalmOverlay))

    def __init__(self, app, cont, country, stage):
        super().__init__(app)
        self.cont, self.country, self.stage = cont, country, stage
        self.music = f"play_{cont}"      # each continent has its own theme (see tools/make_audio.py)
        self.built = False
        self.overlay = None
        self._last_ground = None
        self._in_updraft = False

    # ------------------------------------------------------------------ setup
    def enter(self):
        super().enter()
        self.app.audio.set_duck(1.0)
        if not self.built:
            self.build()

    def build(self):
        app = self.app
        self.built = True
        cog = app.cog
        self.diff = app.effective_difficulty()
        self.relaxed = app.settings.get("game_speed") == "relaxed"
        self.ctx = ex.Ctx(self.cont, self.country, self.stage)
        # the recommendation engine picks this stage's exercises for THIS child (Elo-levelled);
        # the last city of every country ends with a City Guardian built from growth areas
        self.specs = cog.plan_stage(self.cont, self.country, self.stage, boss=self.stage == 2)
        length = cog.session_param("stage_length") or 1.0
        self.level = lv.Level(self.cont, self.country, self.stage, self.diff, self.relaxed, self.specs, length,
                              self.ctx.landmark)
        self.player = lv.Player(*self.level.start)
        self.checkpoint = self.level.start
        # bigger view on phones: the camera shows less of the world, everything is drawn larger
        self.zoom = zoom_for(app.settings, app.touch.enabled or host.IS_APP)
        self.cam = Camera(app.settings, self.zoom)
        lowest = max(pl.rect.y for pl in self.level.platforms if pl.kind not in ("spike",) and pl.rect.h > 100)
        self.cam_max_y = lowest - int(H / self.zoom * 0.42)
        self.cam.snap(self.player.rect)
        self.fx = Particles(app.settings)
        self.bg = CityBackground(self.cont, self.country, self.stage, app.settings)   # this city's own scene
        self.floats = []
        self.rings = []
        self.pet_pos = [self.player.rect.centerx - 60, self.player.rect.centery - 60]
        self.dead_t = 0
        self.coin_pop = 0
        self.idle_t = 0.0
        self.idle_flagged = False
        self.still_there = 0.0
        self.keys_jump = False
        self.start_time = time.time()
        self.finished = False
        self.city = WORLDS_DATA[self.cont][self.country]["cities"][self.stage]
        self.country_name = WORLDS_DATA[self.cont][self.country]["name"]
        self.intro_t = INTRO_S
        app.audio.play("welcome")
        host.speak(f"{self.ctx.hello} Welcome to {self.city}! I'm {self.ctx.guide_name}.")
        self.pending_calm = False
        self.first_time = state.stage_key(self.cont, self.country, self.stage) not in app.save["stage_stars"]
        self.show_tutorial = not app.save["stats"].get("stages_completed")
        # metrics (one research record per stage)
        self.m = {"cat": {}, "rts": [], "lapses": 0, "falls": 0, "bounces": 0, "max_wrong": 0, "cur_wrong": 0,
                  "first_try": 0, "asked": 0, "correct": 0, "mem_tasks": 0, "mem_scores": [], "mem_len": 0,
                  "react": [], "false_starts": 0, "calm": 0, "coins": 0, "gates": 0, "wrong": 0,
                  "ex": [], "surprise": []}

    # ------------------------------------------------------------------ metrics helpers
    def cat_add(self, cat, correct):
        a = self.m["cat"].setdefault(cat, [0, 0])
        a[0] += 1
        a[1] += 1 if correct else 0

    def note_fail(self):
        self.m["cur_wrong"] += 1
        self.m["max_wrong"] = max(self.m["max_wrong"], self.m["cur_wrong"])
        if self.m["cur_wrong"] >= 4:
            # deferred: the calm break opens once the current feedback/animation has finished
            self.m["cur_wrong"] = 0
            self.m["calm"] += 1
            self.app.save["stats"]["calm_breaks"] += 1
            self.pending_calm = True

    def note_success(self):
        self.m["cur_wrong"] = 0

    FATIGUE_RISK = 0.75        # personalised lapse/fatigue probability that earns a rest
    FATIGUE_GAP_MIN = 8.0      # never suggest rests more often than this

    def _maybe_fatigue_break(self):
        """Decision engine -> feedback: the online fatigue model (learned from this child's own
        lapses) suggests a short rest before tiredness turns into absences or frustration."""
        cog = self.app.cog
        if len(cog.session_results) < 4 or self.pending_calm:
            return
        since = (datetime.datetime.now() - cog.last_break).total_seconds() / 60
        if since < self.FATIGUE_GAP_MIN:
            return
        if cog.fatigue_risk() >= self.FATIGUE_RISK:
            self.calm_reason = "fatigue"
            self.m["calm"] += 1
            self.app.save["stats"]["calm_breaks"] += 1
            self.pending_calm = True
            cog.last_break = datetime.datetime.now()      # counts from the suggestion, even if skipped

    # ------------------------------------------------------------------ input
    def on_event(self, e):
        if self.overlay:
            self.overlay.on_event(e)
            return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self.player.jump_buf = lv.JUMP_BUFFER
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.player.down_buf = lv.DOWN_BUFFER
            elif e.key == pygame.K_p:
                self.pause()

    def back(self):
        if self.overlay:
            self.overlay.back()
        else:
            self.pause()

    def pause(self):
        if not self.finished and self.overlay is None:
            self.app.audio.play("click")
            self.overlay = PauseOverlay(self)

    def read_input(self):
        """(left, right, up_held, down_held) from the keyboard and the four touch buttons."""
        k = pygame.key.get_pressed()
        left = k[pygame.K_LEFT] or k[pygame.K_a]
        right = k[pygame.K_RIGHT] or k[pygame.K_d]
        up = k[pygame.K_SPACE] or k[pygame.K_UP] or k[pygame.K_w]
        down = k[pygame.K_DOWN] or k[pygame.K_s]
        tl, tr, tu, tu_edge, td, td_edge = self.app.touch.state()
        if tu_edge:
            self.player.jump_buf = lv.JUMP_BUFFER
        if td_edge:
            self.player.down_buf = lv.DOWN_BUFFER
        return left or tl, right or tr, up or tu, down or td

    # ------------------------------------------------------------------ update
    def update(self):
        super().update()
        app = self.app
        if self.overlay:
            self.overlay.update()
            self.fx.update()
            return
        if self.intro_t > 0:
            self.intro_t -= 1 / 60
            if self.intro_t <= 0:
                card = next((g for g in self.level.gates if g.spec.get("family") == "postcard"
                             and not g.spec.get("encoded")), None)
                if card is not None:            # delayed recall: learn the postcard now, recall at the last gate
                    self.overlay = PostcardOverlay(self, card)
                    return
        if self.pending_calm and self.dead_t == 0 and not self.finished:
            self.pending_calm = False
            self.overlay = CalmOverlay(self, getattr(self, "calm_reason", "tricky"))
            self.calm_reason = "tricky"
            return
        p = self.player
        speed_mult = 0.75 if self.relaxed else 1.0
        for plat in self.level.platforms:
            plat.update(speed_mult)
        for z in self.level.zones:
            z.update()
        for g in self.level.gates:
            g.update()

        if self.dead_t > 0:
            self.dead_t -= 1
            if self.dead_t == 0:
                self.respawn()
            self.fx.update()
            return

        inp = self.read_input()
        left, right, jump_held = inp[0], inp[1], inp[2]
        down = inp[3] if len(inp) > 3 else False
        any_input = left or right or jump_held or down or p.jump_buf > 0 or p.down_buf > 0
        # only platforms near the player can touch it this frame (long levels have 100+)
        px = p.rect.centerx
        near = [pl for pl in self.level.platforms if pl.rect.right > px - 700 and pl.rect.x < px + 700]
        p.update(left, right, jump_held, near, self.relaxed, self.level.zones, down)
        self._move_events(p)
        app.play_seconds += 1 / 60
        app.save["stats"]["play_seconds"] = app.save["stats"].get("play_seconds", 0) + 1 / 60

        # idle / possible lapse detection (recorded, never punished)
        if any_input or abs(p.vx) > 0.5:
            self.idle_t = 0.0
            self.idle_flagged = False
        else:
            self.idle_t += 1 / 60
            if self.idle_t > 15 and not self.idle_flagged:
                self.idle_flagged = True
                self.m["lapses"] += 1
                self.still_there = 4.0
        if self.still_there > 0:
            self.still_there -= 1 / 60

        # player events -> juice
        if p.jumped:
            app.audio.play("jump")
            self.fx.dust(p.rect.centerx, p.rect.bottom, 6)
            app.save["stats"]["jumps"] += 1
        if p.land_flag > 6:
            app.audio.play("land", min(1.0, p.land_flag / 14))
            self.fx.dust(p.rect.centerx, p.rect.bottom, int(4 + p.land_flag / 2), strength=p.land_flag / 10)
            if p.land_flag > 13:
                self.cam.shake(2)
        if p.bounced:
            app.audio.play("bounce")
            self.rings.append(Ring(p.rect.centerx, p.rect.bottom, PINK, 80))
            self.fx.burst(p.rect.centerx, p.rect.bottom, PINK, 12, 4)
            self.m["bounces"] += 1
            app.save["stats"]["bounces"] += 1
            app.missions.emit("bounce")
        self._setpiece_sounds(p)
        if p.hit_box is not None:
            b = p.hit_box
            app.audio.play("coins")
            self.add_coins(5, b.rect.centerx, b.rect.top - 10)
            self.fx.sparkle(b.rect.centerx, b.rect.top, GOLD, 14)
            app.save["stats"]["mystery_boxes"] += 1
            app.missions.emit("mystery_box")

        # trail
        trail = app.save["outfit"].get("trail")
        if trail and (abs(p.vx) > 1.5 or not p.on_ground):
            self.fx.trail(trail, p.rect.centerx - p.facing * 14, p.rect.centery + 4, p.vx)

        # coins (the ones far off screen just wait: nothing to see or collect there)
        reach = SW + 200
        for c in self.level.coins:
            if c.taken or abs(c.x - px) > reach:
                continue
            c.update(p.rect)
            if c.rect.colliderect(p.rect):
                c.taken = True
                app.audio.play("coin")
                self.add_coins(1, c.x, c.y)
                self.fx.sparkle(c.x, c.y, GOLD, 5)

        # hazards
        body = p.rect.inflate(-10, -6)
        for plat in near:
            if plat.kind == "spike" and body.colliderect(plat.rect):
                self.die()
                return
        if p.rect.top > self.level.fall_y:
            self.die()
            return
        for z in self.level.zones:
            if z.kind == "water" and z.rect.collidepoint(p.rect.centerx, p.rect.centery - 6):
                app.audio.play("splash")
                self.fx.burst(p.rect.centerx, z.rect.y, (200, 230, 255), 18, 6, "soft", (6, 12), (24, 44), 0.25)
                self.die()
                return

        # checkpoints
        for cp in self.level.checkpoints:
            if not cp.active and p.rect.colliderect(cp.rect):
                cp.active = True
                self.checkpoint = (cp.x - 20, cp.y - 60)
                app.audio.play("notify")
                self.fx.sparkle(cp.x, cp.y - 80, GREEN, 10)

        # gates
        for g in self.level.gates:
            if not g.open and p.rect.colliderect(g.rect.inflate(-20, 0)):
                p.rect.right = g.rect.x + 8
                p.fx = float(p.rect.x)
                p.vx = 0
                self.start_challenge(g)
                break

        # pet follows with lag
        tx = p.rect.centerx - p.facing * 52
        ty = p.rect.centery - 58
        self.pet_pos[0] += (tx - self.pet_pos[0]) * 0.08
        self.pet_pos[1] += (ty - self.pet_pos[1]) * 0.08

        self.cam.update(p.rect, p.facing, p.vx, max_y=self.cam_max_y, max_x=self.level.end_x)
        self.fx.update()
        self.floats = [f for f in self.floats if f.update()]
        self.rings = [r for r in self.rings if r.update()]
        if self.coin_pop > 0:
            self.coin_pop -= 1

    def add_coins(self, n, x, y):
        app = self.app
        self.m["coins"] += n
        app.save["coins"] += n
        app.save["stats"]["coins_collected"] += n
        self.coin_pop = 10
        self.floats.append(FloatText(x, y - 10, f"+{n}", GOLD, 24 if n == 1 else 32, icon="coin" if n > 1 else None))
        app.missions.emit("coin", n)

    VEHICLE_SFX = {"train": ("whistle", 0.8), "bus": ("ding", 0.8), "tram": ("ding", 0.8), "ferry": ("horn", 0.8),
                   "longtail": ("horn", 0.55), "gondola": ("splash", 0.4), "felucca": ("splash", 0.4),
                   "outrigger": ("splash", 0.4), "floe": ("splash", 0.4)}
    LIFT_SKINS = ("cabin", "cablecar", "crane", "lock", "gear", "wood")

    def _setpiece_sounds(self, p):
        """City set pieces sound like what they are: the ferry hoots, the tram dings, the train
        station chimes, a lift clanks, a lantern updraft whooshes, a bridge gust blows."""
        audio = self.app.audio
        g = p.ground if p.on_ground else None
        if g is not None and g is not self._last_ground:
            skin = getattr(g, "skin", None)
            if skin in self.VEHICLE_SFX:
                audio.play(*self.VEHICLE_SFX[skin])
            elif skin in self.LIFT_SKINS:
                audio.play("clank", 0.8)
        if g is not None:
            self._last_ground = g
        inside = any(z.kind == "updraft" and z.rect.colliderect(p.rect) for z in self.level.zones)
        if inside and not self._in_updraft:
            audio.play("updraft")
        self._in_updraft = inside
        for z in self.level.zones:
            if z.kind == "gust":
                act = z.active
                if act and not getattr(z, "was_active", False) and abs(z.rect.centerx - p.rect.centerx) < 700:
                    audio.play("wind")
                z.was_active = act

    def die(self):
        if self.dead_t > 0:
            return
        app = self.app
        p = self.player
        self.death_x = p.rect.centerx
        self.dead_t = 42
        p.set_emotion("sad", 60)
        app.audio.play("poof")
        self.fx.burst(p.rect.centerx, p.rect.centery, (240, 240, 255), 16, 5, "soft", (6, 12), (20, 40), 0.02)
        self.cam.shake(5)
        self.m["falls"] += 1
        self.note_fail()

    def _move_events(self, p):
        """Sounds and little effects for the new moves, and counting moves for the first-time tips."""
        app = self.app
        if p.splash > 0:
            app.audio.play("drop" if p.splash < 3 else "splash", 0.5 if p.splash < 3 else 0.35)
            if p.pool is not None or p.splash >= 3:
                sy = p.pool.rect.top if p.pool is not None else p.rect.bottom
                self.fx.burst(p.rect.centerx, sy, (200, 230, 255), 10, 3.5, "soft", (5, 9), (18, 30), 0.2)
        if p.swimming and self.t % 0.5 < 1 / 60:
            self.fx.add(p.rect.centerx + p.facing * 10, p.rect.top + 6, (220, 240, 255), 0, -0.8, 50, 4,
                        "bubble", -0.01)
        if p.started_climb or (p.climbing and abs(p.vy) > 0.5 and int(p.t * 60) % 16 == 0):
            app.audio.play("tick", 0.25)
        if p.dropped:
            app.audio.play("whoosh", 0.25)
        # a move is "done" once the explorer has passed the place that needed it
        done = app.save.setdefault("moves_done", {})
        for h in self.level.hints:
            if not h.get("passed") and p.rect.x > h["rect"].right:
                h["passed"] = True
                done[h["move"]] = done.get(h["move"], 0) + 1
                app.mark_dirty()

    def current_tip(self):
        """The first-time tip for a move needed just ahead (until the child has done it twice)."""
        p = self.player
        done = self.app.save.get("moves_done", {})
        near = p.rect.inflate(260, 160)
        for h in self.level.hints:
            if not h.get("passed") and done.get(h["move"], 0) < 2 and h["rect"].colliderect(near):
                return h["move"]
        return None

    def respawn(self):
        p = self.player
        spot = self.checkpoint
        dx = getattr(self, "death_x", None)
        if dx is not None:
            # a fall inside a city set piece restarts at the start of that piece, not far back
            near = [sp for sp in self.level.safe_points if self.checkpoint[0] < sp[0] <= dx]
            if near:
                spot = max(near)
        self.death_x = None
        p.place(*spot)
        p.set_emotion("normal", 1)
        self.cam.snap(p.rect)
        self.app.audio.play("respawn")
        self.fx.sparkle(p.rect.centerx, p.rect.centery, (200, 230, 255), 12)
        self.rings.append(Ring(p.rect.centerx, p.rect.centery, (200, 230, 255), 60))

    def send_to_checkpoint(self):
        """Wrong answer: gentle trip back to the checkpoint (no death animation)."""
        p = self.player
        self.fx.burst(p.rect.centerx, p.rect.centery, (200, 220, 255), 10, 3, "soft", (6, 10), (20, 30), 0)
        self.respawn()

    def open_gate(self, g):
        app = self.app
        g.open = True
        self.m["gates"] += 1
        app.audio.play("gate")
        col = lv.gate_style(g.kind)[1]
        self.fx.sparkle(g.rect.centerx, g.rect.centery, gfx.lighter(col, 0.3), 22)
        self.rings.append(Ring(g.rect.centerx, g.rect.centery, col, 120, 30, 6))
        app.save["stats"]["gates_opened"] += 1
        app.missions.emit("gate")
        self.checkpoint = (g.rect.right + 30, g.rect.bottom - 60)
        if g.final:
            self.complete()

    def start_challenge(self, g):
        if g.kind == "boss":
            self.overlay = BossOverlay(self, g)
        else:
            self.overlay = ExerciseOverlay(self, g, g.spec)

    def retry_spec(self, spec):
        """After a failed gate the child meets a fresh exercise at the level the Elo model now
        recommends (usually a little easier) - never the exact same item again."""
        cog = self.app.cog
        fam = catalog.FAMILIES.get(spec.get("family"))
        if not fam:
            return spec
        lvl = cog.level_for(spec["family"])
        out = dict(spec, level=lvl, new=False)
        if spec.get("family") == "postcard":
            out["encoded"] = False          # a fresh card is shown inside the activity itself
            out.pop("items", None)
        return out

    def record_exercise(self, res):
        """One finished exercise -> engine (Elo, bandit, fatigue, telemetry) + stage metrics + missions."""
        app, m = self.app, self.m
        info = app.cog.ingest_exercise(res) or {}
        m["surprise"].append(info.get("surprise", 0.0))
        self._maybe_fatigue_break()
        m["ex"].append(res)
        m["asked"] += 1
        fam = res["family"]
        passed = res.get("passed", True)
        self.cat_add(fam, passed)
        if passed:
            m["correct"] += 1
            if res.get("score", 0) >= 0.99:
                m["first_try"] += 1
        else:
            m["wrong"] += 1
        m["lapses"] += res.get("lapses", 0)
        m["false_starts"] += res.get("false_starts", 0)
        st = app.save["stats"]
        st["questions_answered"] += 1
        st["false_starts"] += res.get("false_starts", 0)
        cat = CATEGORY.get(fam, "focus")
        if passed:
            st["correct_answers"] += 1
            if fam == "culture_quest":
                st["geo_correct"] += 1
            elif fam == "math_trail":
                st["math_correct"] += 1
            elif fam in ("switch_sort", "n_back"):
                st["logic_correct"] += 1
            app.missions.emit("correct", category=LEGACY_CAT.get(fam), first_try=res.get("score", 0) >= 0.99)
        app.missions.emit("exercise", family=fam, category=cat, passed=passed)
        if fam in MEMORY_FAMILIES and res.get("score", 0) >= 0.99:
            st["memory_perfect"] += 1
            app.missions.emit("memory_perfect")
        if fam in MEMORY_FAMILIES:
            m["mem_tasks"] += 1
            m["mem_scores"].append(int(100 * res.get("score", 0)))
            ln = res.get("span") or res.get("length") or 0
            m["mem_len"] = max(m["mem_len"], ln)
            st["best_memory_len"] = max(st.get("best_memory_len", 0), ln)
        if fam in SPEED_FAMILIES:
            for rt in res.get("rts", []):
                m["react"].append(rt)
                app.missions.emit("reaction", ms=rt)
                if rt < 700:
                    st["fast_reactions"] += 1
                if rt >= 150 and (not st.get("best_reaction_ms") or rt < st["best_reaction_ms"]):
                    st["best_reaction_ms"] = rt
        if passed:
            self.note_success()
        else:
            self.note_fail()

    # ------------------------------------------------------------------ completion
    def complete(self):
        if self.finished:
            return
        self.finished = True
        app, sv, m = self.app, self.app.save, self.m
        exs = m["ex"]
        asked, correct = len(exs), sum(1 for r in exs if r.get("passed"))
        acc = round(100.0 * sum(r.get("score", 0) for r in exs) / asked, 1) if asked else 100.0
        falls = m["falls"]
        if acc >= 85 and falls <= 2:
            stars = 3
        elif acc >= 60 or falls <= 4:
            stars = 2
        else:
            stars = 1
        key = state.stage_key(self.cont, self.country, self.stage)
        prev = sv["stage_stars"].get(key, 0)
        first = prev == 0
        sv["stage_stars"][key] = max(prev, stars)
        unlocked = state.unlock_after(sv, self.cont, self.country, self.stage)
        bonus = 10 + self.stage * 5 + (20 if first else 0)
        app.grant(bonus, 0)
        st = sv["stats"]
        st["stages_completed"] += 1
        if stars == 3:
            st["three_star_stages"] += 1
        if falls == 0:
            st["no_fall_stages"] += 1
        xp = 40 + self.stage * 15 + stars * 10

        def mean(v):
            return sum(v) / len(v) if v else 0
        choice_fams = {"culture_quest", "math_trail", "feelings", "body_clues", "thought_detective", "friendship",
                       "pattern_path"}
        choice_rts = [x for r in exs if r["family"] in choice_fams for x in r.get("rts", [])]
        react = [x for r in exs if r["family"] in SPEED_FAMILIES | {"go_nogo", "focus_watch", "lantern_watch", "fish_school"}
                 for x in r.get("rts", []) if x >= 150]
        mem = [r for r in exs if r["family"] in MEMORY_FAMILIES | {"n_back"}]
        att = [r for r in exs if CATEGORY.get(r["family"]) in ("focus", "control")]
        cat_scores = {}
        for r in exs:
            cat_scores.setdefault(CATEGORY.get(r["family"], "focus"), []).append(r.get("score", 0))
        com = [r["commission_rate"] for r in exs if r.get("commission_rate") is not None]
        sur = mean(m["surprise"])
        diff_msg = None
        if asked >= 2 and sur > 0.15:
            diff_msg = "Great focus! Your challenges will grow with you."
        elif asked >= 2 and sur < -0.2:
            diff_msg = "Challenges will be a little gentler next time."
        now = datetime.datetime.now()
        rec = {
            "ts": now.strftime("%Y-%m-%d %H:%M:%S"), "date": now.date().isoformat(), "session_id": app.session_id,
            "session_no": sv.get("session_number", 1), "player": sv.get("player_name", ""),
            "age": app.cog.age, "profile": app.cog.plan.get("archetype", ""),
            "mood": app.session_mood or "unknown", "difficulty": self.diff,
            "continent": self.cont, "country": self.country, "stage": self.stage,
            "continent_name": CONT_DATA[self.cont]["name"], "country_name": self.country_name, "city": self.city,
            "cat": m["cat"], "asked": asked, "correct": correct, "acc": acc,
            "first_try_pct": round(100.0 * m["first_try"] / asked, 1) if asked else 0,
            "avg_rt_ms": int(mean(choice_rts)), "min_rt_ms": int(min(choice_rts)) if choice_rts else 0,
            "max_rt_ms": int(max(choice_rts)) if choice_rts else 0,
            "lapses": m["lapses"], "falls": falls, "bounces": m["bounces"], "max_wrong": m["max_wrong"],
            "time_s": int(time.time() - self.start_time), "fails": (asked - correct) + falls, "coins": m["coins"],
            "memory_tasks": len(mem), "memory_score": int(100 * mean([r.get("score", 0) for r in mem])) if mem else 0,
            "memory_len": m["mem_len"], "reaction_trials": len(react), "reaction_ms": int(mean(react)),
            "false_starts": m["false_starts"], "calm_breaks": m["calm"], "stars": stars,
            "attention_score": round(mean([r.get("score", 0) for r in att]), 3) if att else None,
            "commission_rate": round(mean(com), 3) if com else None,
            "cat_scores": {k: round(mean(v), 3) for k, v in cat_scores.items()},
            "exercises": [{"f": r["family"], "lv": r.get("level"), "s": r.get("score"), "p": r.get("passed"),
                           "lp": r.get("lapses", 0)} for r in exs],
        }
        sv["sessions"].append(rec)
        sv["sessions"] = sv["sessions"][-300:]
        sv["history_log"].append({"w": self.cont, "c": self.country, "s": self.stage, "acc": acc, "coins": m["coins"],
                                  "sess": rec["session_no"], "date": rec["date"], "avg_rt": round(rec["avg_rt_ms"] / 1000, 1),
                                  "absences": m["lapses"], "falls": falls})
        sv["history_log"] = sv["history_log"][-300:]
        try:
            analytics.log_session(rec)
        except OSError as e:
            print("research log failed:", e)
        app.missions.emit("stage_complete", stars=stars, falls=falls, acc=acc)
        app.add_xp(xp)
        app.cog.refresh()          # feedback loop: mining -> knowledge base -> decision -> new plan
        app.save_now()
        self.overlay = SummaryOverlay(self, rec, bonus, xp, first, unlocked, diff_msg)

    # ------------------------------------------------------------------ draw
    def draw(self, surf):
        app = self.app
        # the game world fills the whole screen (wide phones see more of the city); the HUD and the
        # windows stay on the 1280x720 stage `surf` in the middle
        world = gfx.root(surf)
        gfx.full_bleed[0] = True
        cx, cy = self.cam.ix, self.cam.iy
        z = self.zoom
        zd.z = z                      # world drawing below is zoomed; HUD and windows are not
        try:
            self.bg.draw(world, int(cx * z), int(cy * z), self.t)
            setpieces.draw_back(world, self.level, cx, cy, self.t)
            scheme = self.level.scheme
            for plat in self.level.platforms:
                plat.draw(world, cx, cy, scheme)
            moves.draw_zones_back(world, self.level, cx, cy, self.t)
            for cp in self.level.checkpoints:
                cp.draw(world, cx, cy)
            for g in self.level.gates:
                g.draw(world, cx, cy)
            for c in self.level.coins:
                c.draw(world, cx, cy)
            for r in self.rings:
                r.draw(world, cx, cy)
            self.fx.draw(world, cx, cy)
            self._draw_player(world, cx, cy)
            moves.draw_zones_front(world, self.level, cx, cy, self.t)
            for f in self.floats:
                if not f.screen:
                    f.draw(world, cx, cy)
        finally:
            zd.z = 1.0
        for f in self.floats:
            if f.screen:
                f.draw(surf, cx, cy)
        tip = self.current_tip() if not self.overlay and self.intro_t <= 0 else None
        if tip:
            moves.draw_hint_card(surf, tip, self.app.touch.enabled)
        elif self.show_tutorial and not self.level.gates[0].open:
            self._tutorial(surf, cx, cy)
        self._hud(surf)
        if self.overlay:
            self.overlay.draw(surf)
        else:
            app.touch.draw(world)

    def _postcard(self, surf):
        ctx = self.ctx
        el = INTRO_S - self.intro_t
        k = gfx.ease_out_back(min(1.0, el / 0.45))
        fade = gfx.clamp(self.intro_t / 0.45, 0, 1)
        card = pygame.Rect(0, 0, 780, 210)
        card.center = (W // 2 + 40, int(-130 + (H // 2 - 70 + 130) * k))
        if fade < 1:
            card.y -= int((1 - fade) * 60)
        layer = getattr(self, "_card_cache", None)
        if layer is None:
            layer = pygame.Surface((card.w + 40, card.h + 40), pygame.SRCALPHA)
            r = pygame.Rect(20, 20, card.w, card.h)
            pygame.draw.rect(layer, (0, 0, 0, 60), r.move(0, 8), border_radius=26)
            pygame.draw.rect(layer, (252, 249, 240), r, border_radius=26)
            pygame.draw.rect(layer, ctx.col1, r, 6, border_radius=26)
            for i in range(0, r.w - 40, 28):                # airmail stripe
                col = ctx.col1 if (i // 28) % 2 == 0 else ctx.col2
                pygame.draw.polygon(layer, col, [(r.x + 24 + i, r.bottom - 14), (r.x + 38 + i, r.bottom - 14),
                                                 (r.x + 30 + i, r.bottom - 6), (r.x + 16 + i, r.bottom - 6)])
            ex.stamp(layer, ctx.landmark, (r.x + 104, r.centery - 4), 160, tint=None)
            gfx.text(layer, f"Welcome to {self.city}!", gfx.fit_size(f"Welcome to {self.city}!", 46, 520, "title"), INK,
                     (r.x + 206, r.y + 52), "midleft", "title")
            gfx.text(layer, f"{self.country_name}  -  {CONT_DATA[self.cont]['name']}", 24, (110, 100, 140),
                     (r.x + 208, r.y + 98), "midleft", "bold")
            line = f"{ctx.hello} I'm {ctx.guide_name}, your guide!"
            acc = ctx.accent
            if 0.3 * acc[0] + 0.59 * acc[1] + 0.11 * acc[2] > 140:      # keep it readable on the cream card
                acc = gfx.darker(acc, 0.6)
            gfx.text(layer, line, gfx.fit_size(line, 26, 420, "title"), acc, (r.x + 208, r.y + 142), "midleft", "title")
            self._card_cache = layer
        layer.set_alpha(int(255 * fade))
        surf.blit(layer, (card.x - 20, card.y - 20))
        label = moves.STYLES.get(self.level.style, {}).get("name", "")
        if label and k > 0.98 and fade > 0.98:          # what kind of stage this is: ladders, caves, pools...
            text = f"Today: {label}"
            chip = pygame.Rect(0, 0, gfx.measure(text, 26, "title") + 44, 48)
            chip.midtop = (card.x + 250, card.bottom + 14)
            gfx.panel(surf, chip, ctx.col1, 24, WHITE, 3)
            gfx.text(surf, text, 26, WHITE, chip.center, "center", "title", shadow=gfx.darker(ctx.col1, 0.55))
        critters.draw_critter(surf, ctx.guide, (card.right - 40, card.bottom + 6), 150, "happy" if el > 0.6 else "awake",
                              self.t, wave=True)

    def _draw_player(self, surf, cx, cy):
        app, p = self.app, self.player
        outfit = app.save["outfit"]
        z = zd.z
        if outfit.get("pet"):
            draw_pet(surf, outfit["pet"], (int((self.pet_pos[0] - cx) * z), int((self.pet_pos[1] - cy) * z)), 0.9 * z,
                     self.t, p.facing)
        pos = (int((p.rect.centerx - cx) * z), int((p.rect.bottom - cy) * z))
        if self.dead_t > 0:
            k = 1 - self.dead_t / 42
            app.avatar.draw(surf, (pos[0], pos[1] - 40 * z * gfx.ease_out_cubic(k)), AVATAR_SCALE * z * (1 - 0.6 * k),
                            outfit, p.anim(), 1, 1, p.facing, angle=k * 360 * p.facing, alpha=int(255 * (1 - k)))
            return
        # soft ground shadow
        if p.on_ground:
            sh = getattr(self, "_shadow", None)
            if sh is None or sh.get_width() != int(44 * z):
                sh = pygame.Surface((int(44 * z), max(4, int(10 * z))), pygame.SRCALPHA)
                pygame.draw.ellipse(sh, (0, 0, 0, 55), sh.get_rect())
                self._shadow = sh
            surf.blit(sh, (pos[0] - sh.get_width() // 2, pos[1] - sh.get_height() // 2))
        app.avatar.draw(surf, pos, AVATAR_SCALE * z, outfit, p.anim(), p.sx, p.sy, p.facing)

    def _tutorial(self, surf, cx, cy):
        if self.player.rect.x > 1400 or self.intro_t > 0.4:
            return
        touch = self.app.touch.enabled
        lines = (["LEFT / RIGHT buttons: walk", "UP: jump and climb", "DOWN: crawl and climb down"] if touch else
                 ["Walk: Left / Right arrows (A / D)", "Jump and climb: Up arrow (W / Space)",
                  "Crawl and climb down: Down arrow (S)"])
        r = pygame.Rect(0, 0, 600, 166)
        r.midtop = (W // 2 + 60, 110)
        gfx.panel(surf, r, (255, 255, 255), 24, None, 0)
        for i, ln in enumerate(lines):
            gfx.text(surf, ln, gfx.fit_size(ln, 29, r.w - 52, "title"), INK, (r.x + 26, r.y + 20 + i * 44), "topleft",
                     "title")

    def _gate_markers(self, pr):
        key = tuple(g.open for g in self.level.gates)
        cached = getattr(self, "_markers", None)
        if cached and cached[0] == key:
            return cached[1]
        img = pygame.Surface((pr.w + 44, pr.h + 22))
        if pygame.display.get_surface() is not None:
            img = img.convert()
        img.fill((255, 0, 255))
        cy = pr.h // 2 + 11
        for g in self.level.gates:
            gx = 22 + pr.w * gfx.clamp((g.rect.x - 100) / max(1, self.level.end_x - 500), 0, 1)
            ic, gc = lv.gate_style(g.kind)
            col = GREEN if g.open else gc
            gfx.aacircle(img, INK, (int(gx), cy), 19)
            gfx.aacircle(img, col, (int(gx), cy), 16)
            gfx.icon(img, "check" if g.open else ic, (int(gx), cy), 20, WHITE)
        img.set_colorkey((255, 0, 255), pygame.RLEACCEL)
        self._markers = (key, img)
        return img

    def _tracker_image(self, tracked):
        app = self.app
        key = tuple((e["key"], e["text"], e["progress"], e["target"], bool(app.missions.pulse.get(e["key"], 0)))
                    for e in tracked)
        cached = getattr(self, "_tracker", None)
        if cached and cached[0] == key:
            return cached[1]
        img = None
        if tracked:
            img = pygame.Surface((372, 80 * len(tracked) - 8), pygame.SRCALPHA)
            y = 0
            for e in tracked:
                tr = pygame.Rect(0, y, 372, 72)
                pulse = app.missions.pulse.get(e["key"], 0)
                gfx.fill_alpha(img, tr, (20, 24, 56, 180), 20)
                pygame.draw.rect(img, e["col"] if pulse else (90, 100, 160), tr, 3, border_radius=20)
                done = e["progress"] >= e["target"]
                gfx.icon(img, "check" if done else e["icon"], (tr.x + 32, tr.centery), 34, GREEN if done else e["col"])
                gfx.text(img, e["text"], gfx.fit_size(e["text"], 23, 300, "title", 17), WHITE, (tr.x + 62, tr.y + 8),
                         "topleft", "title")
                gfx.progress_bar(img, (tr.x + 62, tr.y + 46, 226, 14), e["progress"] / e["target"], e["col"])
                gfx.text(img, f"{e['progress']}/{e['target']}", 21, WHITE, (tr.right - 14, tr.y + 53), "midright", "title")
                y += 80
        self._tracker = (key, img)
        return img

    def _hud(self, surf):
        app, sv = self.app, self.app.save
        edge = gfx.root(surf)          # coins, missions and pause sit at the real screen edges
        ew = edge.get_width()
        # coins
        pop = 1 + self.coin_pop / 30
        r = pygame.Rect(16, 12, 196, 64)
        gfx.panel(edge, r, (24, 28, 62), 32, GOLD, 3, drop=False, top_shine=False)
        gfx.icon(edge, "coin", (r.x + 34, r.centery), int(42 * pop))
        t = gfx.render_text(str(sv["coins"]), 34, WHITE, "title")
        if pop > 1.01:
            t = pygame.transform.smoothscale(t, (int(t.get_width() * pop), int(t.get_height() * pop)))
        edge.blit(t, t.get_rect(midleft=(r.x + 66, r.centery)))
        # progress bar with gate markers (the markers change only when a gate opens: drawn once)
        pr = pygame.Rect(W // 2 - 250, 24, 500, 22)
        frac = gfx.clamp((self.player.rect.x - 100) / max(1, self.level.end_x - 500), 0, 1)
        gfx.progress_bar(surf, pr, frac, GREEN, (24, 28, 62), border=WHITE)
        surf.blit(self._gate_markers(pr), (pr.x - 22, pr.y - 11))
        gfx.aacircle(surf, WHITE, (int(pr.x + pr.w * frac), pr.centery), 10)
        gfx.text(surf, f"{self.city}  -  {STAGE_TIERS[self.stage]}", 27, WHITE, (W // 2, 62), "midtop", "title",
                 shadow=(0, 0, 0), outline=2)
        # pause
        if not self.overlay and app.ui.round_button(edge, (ew - 56, 54), 40, "pause", (90, 100, 150)):
            self.pause()
        # mission tracker (redrawn only when a mission changes)
        if app.settings.get("show_tracker", True) and not self.overlay:
            img = self._tracker_image(app.missions.tracked())
            if img is not None:
                gfx.put(edge, img, (16, 92))
        # city welcome postcard: landmark stamp, local greeting and the country's guide animal
        if self.intro_t > 0:
            self._postcard(surf)
        if self.still_there > 0:
            gfx.text(surf, "Still there? Let's keep going!", 34, WHITE, (W // 2, 140), "center", "title", shadow=(0, 0, 0),
                     outline=3)


# ============================================================================= overlays
class Overlay:
    def __init__(self, scene):
        self.scene = scene
        self.app = scene.app
        self.t = 0.0

    def update(self):
        self.t += 1 / 60

    def draw(self, surf):
        pass

    def on_event(self, e):
        pass

    def back(self):
        pass

    def close(self):
        self.scene.overlay = None
        self.app.audio.set_duck(1.0)
        self.app.touch.reset()


class PauseOverlay(Overlay):
    def __init__(self, scene):
        super().__init__(scene)
        self.confirm = None

    def back(self):
        self.close()

    def draw(self, surf):
        app, ui, sc = self.app, self.app.ui, self.scene
        gfx.dim(surf, 170)
        r = pygame.Rect(0, 0, 560, 624)
        r.center = (W // 2 - 190, H // 2 + 14)
        modal = self.confirm is not None
        import contextlib
        with (ui.frozen() if modal else contextlib.nullcontext()):
            gfx.panel(surf, r, PANEL, 30, PANEL_EDGE, 4)
            gfx.title(surf, "Paused", 52, (r.centerx, r.y + 52))
            bx, bw = r.x + 50, r.w - 100
            if ui.button(surf, (bx, r.y + 100, bw, 86), "Resume", GREEN, icon="play", size=36):
                self.close()
            if ui.button(surf, (bx, r.y + 202, bw, 74), "Calm break", TEAL, icon="wind", size=30):
                from .wellness import BreathingScene
                self.close()
                app.switch(BreathingScene(app, resume=sc))
            if ui.button(surf, (bx, r.y + 290, bw, 74), "Settings", BLUE, icon="gear", size=30):
                from .settings import SettingsScene
                self.close()
                app.switch(SettingsScene(app, back_to=lambda: sc))
            if ui.button(surf, (bx, r.y + 378, bw, 74), "Restart stage", ORANGE, icon="refresh", size=30):
                self.confirm = ("restart", Confirm("Restart this stage?", "You will start again from the beginning.", "Restart", "Cancel", ORANGE))
            if ui.button(surf, (bx, r.y + 466, bw, 74), "Exit to map", RED, icon="map", size=30):
                self.confirm = ("exit", Confirm("Leave this stage?", "Coins you collected are kept, but the stage won't be finished.", "Leave", "Stay"))
            # side card: missions
            mr = pygame.Rect(r.right + 24, r.y + 30, 452, 560)
            gfx.panel(surf, mr, PANEL, 26, PANEL_EDGE, 3)
            gfx.text(surf, "Missions", 34, WHITE, (mr.x + 26, mr.y + 36), "midleft", "title")
            y = mr.y + 76
            entries = [app.missions.story()] + [app.missions._daily_entry(i) for i in range(len(app.missions.daily()))]
            for e in entries:
                done = e["progress"] >= e["target"]
                gfx.icon(surf, "check" if done else e["icon"], (mr.x + 38, y + 20), 34, GREEN if done else e["col"])
                gfx.text(surf, e["text"], gfx.fit_size(e["text"], 25, 350, "title", 18), WHITE, (mr.x + 70, y + 2), "topleft",
                         "title")
                gfx.progress_bar(surf, (mr.x + 70, y + 40, 290, 16), e["progress"] / e["target"], e["col"])
                gfx.text(surf, f"{e['progress']}/{e['target']}", 23, WHITE, (mr.right - 22, y + 48), "midright", "title")
                y += 86
            m = sc.m
            gfx.text(surf, f"This stage: {m['gates']}/{len(sc.level.gates)} gates, {m['coins']} coins", 24,
                     (210, 216, 245), (mr.x + 26, mr.bottom - 42), "topleft", "bold")
        if modal:
            what, dlg = self.confirm
            res = dlg.draw(app, surf)
            if res is not None:
                self.confirm = None
                if res and what == "restart":
                    app.switch(PlayScene(app, sc.cont, sc.country, sc.stage))
                elif res and what == "exit":
                    from .worldmap import WorldMapScene
                    app.switch(WorldMapScene(app, sc.cont, sc.country))


class ExerciseOverlay(Overlay):
    """Runs one research-based exercise at a gate. Passing opens the gate; for knowledge/memory/
    flexibility families a fail sends the child back to the flag (patent Fig. 14) and the gate
    re-rolls a fresh exercise at the level the learner model now recommends."""

    def __init__(self, scene, gate, spec):
        super().__init__(scene)
        self.gate = gate
        self.app.audio.set_duck(0.35)
        self.ex = ex.make(self.app, spec, "game", scene.ctx)
        self.done = False
        self.confirm = None

    def back(self):
        if self.confirm is None:
            self.confirm = Confirm("Need a break?", "You can come back to this challenge any time.", "Leave stage",
                                   "Keep playing", ORANGE)

    def on_event(self, e):
        if self.confirm is None:
            self.ex.on_event(e)

    def update(self):
        super().update()
        if self.confirm is not None or self.done:
            return
        self.ex.update()
        if self.ex.finished:
            self.done = True
            sc, app = self.scene, self.app
            res = self.ex.result
            sc.record_exercise(res)
            stars = getattr(self.ex, "stars", 1)
            if res.get("passed"):
                app.grant(0, 1 + (1 if stars == 3 else 0))
                app.add_xp(10 + 5 * stars)
                sc.player.set_emotion("happy", 90)
                self.close()
                sc.open_gate(self.gate)
            else:
                app.add_xp(5)
                self.gate.spec = sc.retry_spec(self.gate.spec)
                self.close()
                sc.send_to_checkpoint()

    def draw(self, surf):
        import contextlib
        with (self.app.ui.frozen() if self.confirm else contextlib.nullcontext()):
            self.ex.draw(surf)
        if self.confirm:
            res = self.confirm.draw(self.app, surf)
            if res is not None:
                self.confirm = None
                if res:
                    from .worldmap import WorldMapScene
                    sc = self.scene
                    self.app.switch(WorldMapScene(self.app, sc.cont, sc.country))


class PostcardOverlay(Overlay):
    """Postcard Memory, part 1: at the start of the stage the guide shows a postcard with a few
    things to remember. They are recalled at the last gate of the stage (delayed recall)."""

    SHOW_S = 2.2

    def __init__(self, scene, gate):
        super().__init__(scene)
        self.gate = gate
        self.items = list(gate.spec.get("items") or [])
        self.st = 0.0
        self.app.audio.set_duck(0.5)
        names = ", ".join(_things_label(x) for x in self.items)
        host.speak(f"Postcard from {scene.ctx.guide_name}! Remember these for later: {names}.")

    def back(self):
        self.done()

    def on_event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.st > 2.0:
            self.done()

    def done(self):
        self.gate.spec["encoded"] = True
        self.app.audio.set_duck(1.0)
        self.close()

    def update(self):
        super().update()
        self.st += 1 / 60
        if self.st > self.SHOW_S * len(self.items) + 4.0:
            self.done()

    def draw(self, surf):
        from ..art import things
        sc = self.scene
        gfx.dim(surf, 140)
        card = pygame.Rect(0, 0, 900, 460)
        card.center = (W // 2, H // 2 + 10)
        gfx.panel(surf, card, (252, 249, 240), 34, sc.ctx.col1, 8)
        for i in range(0, card.w - 60, 34):
            col = sc.ctx.col1 if (i // 34) % 2 == 0 else sc.ctx.col2
            pygame.draw.polygon(surf, col, [(card.x + 30 + i, card.bottom - 24), (card.x + 46 + i, card.bottom - 24),
                                            (card.x + 38 + i, card.bottom - 14), (card.x + 22 + i, card.bottom - 14)])
        gfx.text(surf, f"Postcard from {sc.ctx.guide_name}", 40, INK, (card.centerx, card.y + 50), "center", "title")
        gfx.text(surf, "Remember these - I'll ask you at the end of the city!", 28, (110, 100, 140),
                 (card.centerx, card.y + 96), "center", "title")
        n = len(self.items)
        shown = min(n, int(self.st / self.SHOW_S) + 1)
        for j in range(shown):
            x = card.centerx + (j - (n - 1) / 2) * min(190, 780 / max(1, n))
            things.draw(surf, self.items[j], (x, card.centery + 20), 140)
            lab = _things_label(self.items[j])
            gfx.text(surf, lab, gfx.fit_size(lab, 30, 180, "title"), INK, (x, card.centery + 120), "center", "title")
        critters.draw_critter(surf, sc.ctx.guide, (card.x + 20, card.bottom + 10), 140, "happy", self.t, wave=True)
        if self.st > 2.0 and self.app.ui.button(surf, (card.right - 300, card.bottom - 40, 270, 78), "Got it!", GREEN,
                                                icon="check", size=32):
            self.done()


def _things_label(name):
    from ..art import things
    return things.label(name)


class BossOverlay(Overlay):
    """City Guardian: a friendly multi-part challenge built from this child's growth areas.
    Every completed part counts (effort is celebrated); the parts still feed the learner model."""

    def __init__(self, scene, gate):
        super().__init__(scene)
        self.gate = gate
        self.parts = gate.spec.get("parts") or [{"family": "culture_quest", "level": 3}]
        if gate.max_hp != len(self.parts):
            gate.max_hp = gate.hp = len(self.parts)
        self.state = "intro"
        self.st = 0.0
        self.ex = None
        self.app.audio.set_duck(0.35)
        city = scene.ctx.city_name
        host.speak(f"I am the {city} Guardian! Show me {gate.hp} of your skills to pass!")

    def back(self):
        pass

    def on_event(self, e):
        if self.state == "part" and self.ex:
            self.ex.on_event(e)
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE) and self.state == "intro":
            self.start_part()

    def start_part(self):
        i = self.gate.max_hp - self.gate.hp
        spec = dict(self.parts[min(i, len(self.parts) - 1)])
        spec["level"] = max(1, spec.get("level", 3) - 1)    # boss parts are a celebration, a notch easier
        self.ex = ex.make(self.app, spec, "game", self.scene.ctx)
        self.state = "part"
        self.st = 0.0

    def update(self):
        super().update()
        self.st += 1 / 60
        sc, app = self.scene, self.app
        if self.state == "part":
            self.ex.update()
            if self.ex.finished:
                res = self.ex.result
                res["boss"] = True
                sc.record_exercise(res)
                self.gate.hp -= 1
                app.audio.play("star")
                app.overlay_fx.sparkle(W // 2, 300, GOLD, 24, screen=True)
                self.state = "hit"
                self.st = 0.0
                self.ex = None
        elif self.state == "hit" and self.st > 1.8:
            if self.gate.hp <= 0:
                self.state = "win"
                self.st = 0.0
                app.audio.play("levelup")
                app.overlay_fx.rain_confetti(80)
                app.grant(30, 3)
                app.add_xp(40)
            else:
                self.state = "intro"
                self.st = 0.0
        elif self.state == "win" and self.st > 2.6:
            self.close()
            sc.open_gate(self.gate)

    def draw(self, surf):
        if self.state == "part" and self.ex:
            self.ex.draw(surf)
            return
        sc, ui = self.scene, self.app.ui
        gfx.paint_full(surf, sc.ctx.backdrop())
        g = self.gate
        lv.draw_guardian(surf, sc.ctx.landmark, (W // 2, 560), g.hp, g.max_hp, self.t, self.state == "win", 1.9)
        city = sc.ctx.city_name
        if self.state == "intro":
            i = g.max_hp - g.hp
            fam = catalog.FAMILIES.get(self.parts[min(i, len(self.parts) - 1)]["family"], {})
            msg = (f"I am the {city} Guardian! Show me {g.hp} skills to pass!" if i == 0
                   else f"Wow! {g.hp} more to go!")
            from ..exercises.base import speech_bubble
            speech_bubble(surf, msg, (W // 2, 170), 28, 700)
            card = pygame.Rect(0, 0, 520, 74)
            card.midtop = (W // 2, 590)
            gfx.panel(surf, card, (255, 255, 255), 30, fam.get("color", GOLD), 4)
            gfx.icon(surf, fam.get("icon", "star"), (card.x + 44, card.centery), 40, fam.get("color", GOLD))
            gfx.text(surf, f"Next: {fam.get('name', 'Challenge')}", 30, INK, (card.x + 80, card.centery), "midleft", "title")
            if ui.button(surf, (W - 330, H - 104, 290, 80), "Ready!", GREEN, icon="play", size=30):
                self.start_part()
        elif self.state == "hit":
            gfx.title(surf, "Great job!", 54, (W // 2, 150), GOLD)
        else:
            gfx.title(surf, "You did it! The way is open!", 50, (W // 2, 150), GOLD)


class CalmOverlay(Overlay):
    """A short, gentle breathing pause: after 4 tricky moments in a row, or when the engine's
    fatigue model says this child is getting tired (reason="fatigue"). Gentle, normal-depth
    breathing only - over-breathing can provoke absence seizures."""

    def __init__(self, scene, reason="tricky"):
        super().__init__(scene)
        self.reason = reason
        self.app.audio.music("calm")
        self.last = None
        self.logged = False

    def back(self):
        if self.t > 3:
            self.finish()

    def finish(self):
        if not self.logged:
            self.logged = True
            self.app.cog.log_calm("fatigue_break" if self.reason == "fatigue" else "calm_break")
        self.app.audio.music(self.scene.music)
        self.close()

    def update(self):
        super().update()
        ph = "in" if (self.t % 8) < 4 else "out"
        if ph != self.last:
            self.last = ph
            self.app.audio.play("breathe_in" if ph == "in" else "breathe_out", 0.8)
        if self.t > 16:
            self.app.save["stats"]["breathing_done"] += 1
            self.app.missions.emit("breathing")
            self.finish()

    def draw(self, surf):
        ui = self.app.ui
        gfx.fill_alpha(surf, surf.get_rect(), (16, 30, 60, 225))
        cyc = self.t % 8
        k = gfx.ease_in_out(cyc / 4 if cyc < 4 else 2 - cyc / 4)
        r = int(100 + 70 * k)
        gfx.glow(surf, (W // 2, H // 2 + 20), r + 70, (90, 200, 230), 0.35)
        gfx.disc(surf, (W // 2, H // 2 + 20), r, (130, 220, 240, 110), (220, 250, 255, 200))
        gfx.title(surf, "Let's rest our brains for a moment" if self.reason == "fatigue" else "Let's take a calm breath",
                  44, (W // 2, 90))
        gfx.text(surf, "Breathe in gently..." if cyc < 4 else "Breathe out slowly...", 32, WHITE, (W // 2, H // 2 + 20),
                 "center", "title")
        gfx.text(surf, "Soft, normal breaths - not big ones", 27, (190, 220, 240), (W // 2, H // 2 + 66), "center", "bold")
        msg = ("You've been working hard. A short rest helps your brain grow!" if self.reason == "fatigue"
               else "Tricky moments are how brains grow. You're doing great!")
        gfx.text(surf, msg, gfx.fit_size(msg, 28, W - 80, "bold"), (210, 230, 250), (W // 2, H - 124), "center", "bold")
        if self.t > 3 and ui.button(surf, (W // 2 - 160, H - 92, 320, 76), "I'm ready", GREEN, icon="play", size=32):
            self.finish()


class SummaryOverlay(Overlay):
    def __init__(self, scene, rec, bonus, xp, first, unlocked, diff_msg):
        super().__init__(scene)
        self.rec, self.bonus, self.xp, self.first, self.unlocked, self.diff_msg = rec, bonus, xp, first, unlocked, diff_msg
        self.star_shown = 0
        self.export_msg = ""
        self.app.audio.play("levelup")
        self.app.overlay_fx.rain_confetti(70)
        self.break_due = self.app.needs_break()

    def update(self):
        super().update()
        target = self.rec["stars"]
        if self.star_shown < target and self.t > 0.6 + self.star_shown * 0.45:
            self.star_shown += 1
            self.app.audio.play("star")
            self.app.overlay_fx.sparkle(W // 2 - 110 + (self.star_shown - 1) * 110, 200, STAR, 16, screen=True)

    def back(self):
        self.to_map()

    def to_map(self):
        from .worldmap import WorldMapScene
        sc = self.scene
        self.app.switch(WorldMapScene(self.app, sc.cont, sc.country))

    def next_stage(self):
        app = self.app
        c, k, s = state.next_stage(app.save)
        app.switch(PlayScene(app, c, k, s))

    def draw(self, surf):
        app, ui, rec = self.app, self.app.ui, self.rec
        gfx.dim(surf, 175)
        r = pygame.Rect(0, 0, 940, 640)
        r.center = (W // 2, H // 2 + 10)
        k = gfx.ease_out_back(min(1, self.t / 0.4))
        gfx.panel(surf, r.inflate(-(1 - k) * 300, -(1 - k) * 300), PANEL, 32, GOLD, 5)
        if k < 0.99:
            return
        gfx.title(surf, f"{rec['city']} complete!", 48, (W // 2, r.y + 54), GOLD)
        for i in range(3):
            cx = W // 2 - 110 + i * 110
            filled = i < self.star_shown
            size = 46 if i == 1 else 40
            pygame.draw.polygon(surf, (40, 44, 80), gfx.star_points(cx, 170 + (0 if i == 1 else 10), size, size * 0.45))
            if filled:
                pygame.draw.polygon(surf, (200, 140, 20), gfx.star_points(cx, 174 + (0 if i == 1 else 10), size, size * 0.45))
                pygame.draw.polygon(surf, STAR, gfx.star_points(cx, 170 + (0 if i == 1 else 10), size, size * 0.45))
        # stats row
        stats = [("target", "Score", f"{rec['acc']:.0f}%" if rec["asked"] else "-", BLUE),
                 ("clock", "Answer time", f"{rec['avg_rt_ms'] / 1000:.1f}s" if rec["avg_rt_ms"] else "-", ORANGE),
                 ("coin", "Coins", f"+{rec['coins'] + self.bonus}", GOLD),
                 ("sparkle", "XP", f"+{self.xp}", GREEN)]
        for i, (ic, lab, val, col) in enumerate(stats):
            sr = pygame.Rect(r.x + 40 + i * 218, 238, 204, 104)
            gfx.panel(surf, sr, (44, 50, 96), 18, gfx.darker(col, 0.8), 2, drop=False)
            gfx.icon(surf, ic, (sr.x + 34, sr.y + 36), 36, col)
            gfx.text(surf, val, 36, WHITE, (sr.x + 64, sr.y + 36), "midleft", "title")
            gfx.text(surf, lab, 24, (200, 208, 240), (sr.x + 20, sr.y + 80), "midleft", "bold")
        y = 362
        msgs = []
        if self.unlocked:
            kind, c, kk, s = self.unlocked
            if kind == "stage":
                msgs.append(("flag", f"New city unlocked: {WORLDS_DATA[c][kk]['cities'][s]}!", GREEN))
            elif kind == "country":
                msgs.append(("map", f"New country unlocked: {WORLDS_DATA[c][kk]['name']}!", GREEN))
            else:
                msgs.append(("globe", f"New continent unlocked: {CONT_DATA[c]['name']}!", GOLD))
        if self.diff_msg:
            msgs.append(("brain", self.diff_msg, SKY))
        tip = self._tip()
        if tip:
            msgs.append(("bulb", tip, (255, 220, 140)))
        for ic, m, col in msgs[:3]:
            gfx.icon(surf, ic, (r.x + 70, y + 16), 34, col)
            gfx.text(surf, m, gfx.fit_size(m, 28, 780, "title"), WHITE, (r.x + 104, y + 16), "midleft", "title")
            y += 48
        if self.break_due:
            br = pygame.Rect(r.x + 40, 504, r.w - 80, 60)
            gfx.panel(surf, br, (40, 90, 110), 18, TEAL, 2, drop=False)
            gfx.icon(surf, "wind", (br.x + 36, br.centery), 32, TEAL)
            msg = "You've played a while - great time for a short break!"
            gfx.text(surf, msg, gfx.fit_size(msg, 27, br.w - 90, "title"), WHITE, (br.x + 66, br.centery), "midleft", "title")
        by = r.bottom - 100
        if self.break_due:
            if ui.button(surf, (r.x + 36, by, 280, 80), "Take a break", TEAL, icon="wind", size=30):
                from .wellness import BreathingScene
                app.switch(BreathingScene(app, voluntary=True))
        else:
            if ui.button(surf, (r.x + 36, by, 280, 80), "Next stage", GREEN, icon="play", size=32):
                self.next_stage()
        if ui.button(surf, (r.x + 332, by, 270, 80), "World map", BLUE, icon="map", size=30):
            self.to_map()
        if ui.button(surf, (r.x + 618, by, 286, 80), "Grown-ups report", PURPLE, icon="heart", size=26):
            try:
                from .. import reports
                path = reports.export_parent(app)
                self.export_msg = f"Saved: {path}"
                app.audio.play("claim")
            except Exception as e:                   # a report problem must never end the game
                self.export_msg = f"Could not save: {e}"
        if self.export_msg:
            gfx.text(surf, self.export_msg, gfx.fit_size(self.export_msg, 22, r.w - 60, "bold"), (180, 240, 190),
                     (W // 2, r.bottom + 22), "center", "bold")

    def _tip(self):
        rec = self.rec
        if rec["stars"] == 3:
            return "Perfect run! Your focus is getting stronger."
        if rec["asked"] and rec["acc"] < 60:
            return "Tip: read each question slowly - there's no timer!"
        if rec["falls"] > 4:
            return "Tip: hold the jump button longer to jump higher."
        if rec["memory_tasks"] and rec["memory_score"] < 60:
            return "Tip: say the shapes out loud to remember them."
        return "Great job! Keep exploring the world."
