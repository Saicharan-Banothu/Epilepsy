"""Application core: scene manager, profiles + save/autosave, cloud sync, rewards, daily streak, break timer."""
import contextlib
import datetime
import time
import uuid

import pygame

from . import host, state, gfx, analytics, profiles
from .audio import Audio
from .character import Avatar
from .config import W, H, SW, OX, FPS, WHITE, INK, GOLD, STAR, GREEN
from .fx import Toasts, Particles
from .missions import Missions
from .touch import TouchControls
from .ui import UI


# daily login treasure: (coins, stars) for day 1..7 of a streak (then repeats)
DAY_REWARDS = [(40, 0), (50, 0), (60, 1), (70, 0), (80, 1), (90, 0), (100, 2)]


class Scene:
    music = None
    show_cursor = True
    cloud_ok = False      # menu screens: cloud sync may run and may ask a grown-up a question here

    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def enter(self):
        if self.music:
            self.app.audio.music(self.music)

    def exit(self):
        pass

    def update(self):
        self.t += 1 / FPS

    def draw(self, surf):
        pass

    def on_event(self, e):
        pass

    def back(self):
        pass


class App:
    def __init__(self, screen):
        self.screen = screen
        # menus/dialogs/HUD are laid out on the 1280x720 stage in the middle of a wider phone screen;
        # backgrounds and the game world use the whole screen (see config.SW)
        self.stage = screen.subsurface((OX, 0, W, H)) if screen.get_width() > W else screen
        self._side_l = self._side_r = None
        self.profiles = profiles.ProfileStore()      # the children on this device
        self.pid = self.profiles.active
        self.save = self.profiles.load_save(self.pid)
        self.settings = self.save["settings"]       # one dict object for the app's lifetime
        host.set_tts(self.settings.get("voice", True))
        self.is_touch = host.is_touch_device()
        self.audio = Audio(self.settings)
        self.ui = UI(self.audio)
        self.toasts = Toasts(self.audio)
        self.missions = Missions(self)
        self.avatar = Avatar()
        self.overlay_fx = Particles(self.settings)  # screen-space confetti etc.
        self.touch = TouchControls(self)
        from .cognitive.engine import CognitiveEngine
        self.cog = CognitiveEngine(self)   # the patent's analytical engine (assessment -> plan)
        self.scene = None
        self._next = None
        self._fade = 0.0
        self._fade_dir = 0
        self.dirty = False
        self._autosave = 0
        self.running = True
        self.fps = 0.0
        self._analytics = None
        self._start_session()
        self.mark_dirty()
        from .cloud import CloudSync
        self.cloud = CloudSync(self)     # family account + cloud save (offline-first)

    def _start_session(self):
        self.session_id = uuid.uuid4().hex[:8]
        self.session_mood = None
        self.play_seconds = 0.0          # continuous play time for the break reminder
        self.save["session_number"] = self.save.get("session_number", 0) + 1
        self.daily_reward = self._daily_login()
        self.missions.ensure_daily()

    # ------------------------------------------------------------------ persistence
    def mark_dirty(self):
        self.dirty = True

    def save_now(self):
        state.save(self.save, profiles.save_key(self.pid))
        self.profiles.note_saved(self.pid, self.save)
        self.dirty = False

    # ------------------------------------------------------------------ profiles
    def _bind_save(self, data):
        """Make `data` the active save. The settings dict object is kept (audio, particles and touch
        controls hold a reference to it); its contents come from the new save."""
        new_settings = dict(data.get("settings") or {})
        for k, v in state.DEFAULT_SETTINGS.items():
            new_settings.setdefault(k, v)
        self.settings.clear()
        self.settings.update(new_settings)
        data["settings"] = self.settings
        self.save = data
        self.cog.bind(data)
        self._analytics = None
        self.missions.pulse = {}
        host.set_tts(self.settings.get("voice", True))
        self.audio.refresh_volumes()

    def switch_profile(self, pid, sync=True):
        """Another child is playing now."""
        if pid == self.pid or self.profiles.get(pid) is None:
            return
        old = self.pid
        self.save_now()
        data = self.profiles.load_save(pid)
        self.pid = pid
        self.profiles.set_active(pid)
        self._bind_save(data)
        self._start_session()
        self.save_now()
        if sync:
            self.cloud.on_profile_switch(old)

    def add_profile(self):
        pid = self.profiles.create()
        self.switch_profile(pid)
        return pid

    def remove_profile(self, pid):
        was_active = pid == self.pid
        self.profiles.remove(pid)
        if was_active:
            self.pid = self.profiles.active
            self._bind_save(self.profiles.load_save(self.pid))
            self._start_session()
            self.save_now()

    def adopt_save(self, data, new_session=False):
        """The active child's newest progress came from the cloud: use it (this device keeps its own
        settings such as volume, full screen and button size)."""
        data = state.normalize(data)
        data["settings"] = dict(self.settings)
        data = self.profiles.replace_save(self.pid, data)
        self._bind_save(data)
        if new_session:
            self._start_session()
        else:
            self.missions.ensure_daily()
        self.save_now()

    def replace_save(self, data):
        """Start over (settings > reset) with a fresh save for the active child."""
        self._bind_save(state.normalize(data))
        self.missions.ensure_daily()
        self.save_now()

    def _daily_login(self):
        today = datetime.date.today()
        last = self.save.get("last_play_date", "")
        if last == today.isoformat():
            if not self.save.get("play_streak"):
                self.save["play_streak"] = 1     # played today (e.g. a save restored from the cloud): at least 1
            return None
        streak = self.save.get("play_streak", 0)
        try:
            delta = (today - datetime.date.fromisoformat(last)).days if last else None
        except ValueError:
            delta = None
        streak = streak + 1 if delta == 1 else 1
        self.save["play_streak"] = streak
        self.save["last_play_date"] = today.isoformat()
        st = self.save["stats"]
        st["best_streak"] = max(st.get("best_streak", 0), streak)
        coins, stars = DAY_REWARDS[(streak - 1) % 7]
        return {"streak": streak, "coins": coins, "stars": stars}

    # ------------------------------------------------------------------ economy
    def grant(self, coins=0, stars=0):
        self.save["coins"] += int(coins)
        self.save["stars"] += int(stars)
        self.mark_dirty()

    def add_xp(self, amount):
        self.save["xp"] += int(amount)
        leveled = False
        while self.save["xp"] >= state.xp_needed(self.save["level"]):
            self.save["xp"] -= state.xp_needed(self.save["level"])
            self.save["level"] += 1
            leveled = True
            lv = self.save["level"]
            self.toasts.push(f"Level up! You are level {lv}", state.level_title(lv), "crown", GOLD, "levelup")
            self.overlay_fx.confetti(W // 2, 120, 50)
        self.mark_dirty()
        return leveled

    # ------------------------------------------------------------------ analytics (cached)
    def analytics(self, refresh=False):
        if self._analytics is None or refresh:
            rules, n = analytics.mine_rules(self.save)
            advice, adapt = analytics.recommendations(self.save, rules)
            self._analytics = {"rules": rules, "n": n, "advice": advice, "adapt": adapt}
        return self._analytics

    def effective_difficulty(self):
        """Platforming difficulty (gap widths, movers). Exercise difficulty is set per skill by the
        Elo learner model; this follows the child's average exercise level + today's mood."""
        cog = self.cog
        target = cog.session_param("target_success")
        played = [f for f in cog.store.get("met", []) if (cog.elo.get(f) or {}).get("n", 0) > 0]
        if played:
            lv = [cog.elo.recommend_level(f, target) for f in played]
        else:
            from .cognitive import learner
            lv = [learner.age_base_level(cog.age)]
        d = round(sum(lv) / len(lv)) + cog.session_param("difficulty_offset") + cog.today_offset()
        return int(gfx.clamp(d, 1, 10))

    def needs_break(self):
        m = self.settings.get("break_minutes", 20)
        return m and self.play_seconds >= m * 60

    # ------------------------------------------------------------------ scenes
    def switch(self, scene, fade=True):
        if not fade or self.scene is None:
            self._set(scene)
            return
        if self._next is not None:
            return
        self._next = scene
        self._fade_dir = 1

    def _set(self, scene):
        was_menu = getattr(self.scene, "cloud_ok", False)
        if self.scene:
            self.scene.exit()
        self.scene = scene
        self.touch.reset()
        scene.enter()
        if self.dirty:
            self.save_now()
        if scene.cloud_ok and not was_menu:
            self.cloud.request_sync()      # back on a menu after a stage / check-in: upload soon

    @property
    def cloud_modal(self):
        return (self.cloud.conflict is not None and getattr(self.scene, "cloud_ok", False)
                and self._fade_dir == 0 and self._next is None)

    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.running = False
            return
        self.ui.feed(e)
        if e.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
            self.touch.feed(e)
        if e.type == pygame.KEYDOWN and e.key == pygame.K_F11 and not host.IS_WEB:
            self.toggle_fullscreen()
        if self.scene and self._fade_dir != 1 and not self.cloud_modal:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_AC_BACK):
                self.scene.back()
            else:
                self.scene.on_event(e)

    def perf_guard(self, dt):
        """Budget phones/tablets: when the frame rate stays low, use lighter sparkle effects (one step
        at a time, with a short note; parents can turn them up again in Settings)."""
        if not host.IS_WEB or self.fps <= 0 or self._fade_dir:
            return
        # the frame pacer already settles slow phones on a steady 30 fps; effects are only lowered
        # when even that cannot be kept
        slow = getattr(self, "_slow_t", 0.0)
        slow = slow + dt if self.fps < 26 else max(0.0, slow - dt * 2)
        self._slow_t = slow
        if slow < 6.0:
            return
        self._slow_t = 0.0
        new = {"high": "medium", "medium": "low"}.get(self.settings.get("particles", "high"))
        if new:
            self.settings["particles"] = new
            self.mark_dirty()
            self.toasts.push("Smoother play", "Sparkle effects lowered for this device", "bolt", GOLD, None)

    def android_back(self):
        """Android Back button: the same as Esc (close a window, pause, go back a screen); on the
        first screens it leaves the app (everything is saved first)."""
        if self.cloud_modal or self._fade_dir or self.scene is None:
            return
        from .scenes.boot import WelcomeScene
        from .scenes.lobby import LobbyScene
        if isinstance(self.scene, (WelcomeScene, LobbyScene)):
            self.save_now()
            host.exit_app()
            return
        self.scene.back()

    def toggle_fullscreen(self):
        self.settings["fullscreen"] = not self.settings.get("fullscreen")
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass
        self.mark_dirty()

    def update(self):
        if self._fade_dir:
            self._fade += self._fade_dir * 0.09
            if self._fade >= 1.0:
                self._fade = 1.0
                self._set(self._next)
                self._next = None
                self._fade_dir = -1
            elif self._fade <= 0:
                self._fade = 0.0
                self._fade_dir = 0
        if self.scene and self._fade_dir != 1:
            self.scene.update()
        if not getattr(self.scene, "hold_toasts", False):
            self.toasts.update()  # notifications wait while a child is answering a challenge
        self.missions.tick()
        self.overlay_fx.update()
        self.cloud.update(menu=getattr(self.scene, "cloud_ok", False) and self._fade_dir == 0)
        if host.IS_APP and host.poll_back():
            self.android_back()
        self._autosave += 1
        if self._autosave >= FPS * (5 if host.IS_WEB else 15):    # a phone/tab can close any moment
            self._autosave = 0
            if self.dirty:
                self.save_now()

    def draw(self):
        self.frame = getattr(self, "frame", 0) + 1
        surf = self.stage
        modal = self.cloud_modal
        gfx.full_bleed[0] = False
        if self.scene:
            with (self.ui.frozen() if modal else contextlib.nullcontext()):
                self.scene.draw(surf)
        if surf is not self.screen and not gfx.full_bleed[0]:
            self._extend_sides()
        self.overlay_fx.draw(surf, screen_layer=True)
        if not getattr(self.scene, "hold_toasts", False):
            self.toasts.draw(surf, getattr(self.scene, "toast_y", 16))
        if modal:
            from .scenes.account import draw_conflict
            draw_conflict(self, surf)
        if self._fade > 0:
            gfx.fill_alpha(self.screen, self.screen.get_rect(), (16, 18, 40, int(255 * gfx.ease_in_out(self._fade))))
        if self.settings.get("show_fps"):
            gfx.text(surf, f"{self.fps:.0f} fps", 16, WHITE, (W - 8, H - 8), "bottomright", "bold", shadow=(0, 0, 0))
        if not self.ui.finger_mode and not host.IS_WEB and pygame.mouse.get_focused():
            mx, my = self.ui.pos
            pts = [(mx, my), (mx + 18, my + 7), (mx + 8, my + 10), (mx + 6, my + 19)]
            pygame.draw.polygon(surf, INK, [(p[0] + 1, p[1] + 2) for p in pts])
            pygame.draw.polygon(surf, WHITE, pts)
            pygame.draw.polygon(surf, INK, pts, 2)
        self.ui.end_frame()

    def _extend_sides(self):
        """A screen that painted only the stage: continue its left/right edge colours to the screen
        edges (gradients and solid backgrounds carry on seamlessly; no black bars)."""
        ws = self.screen.get_width()
        right_w = ws - OX - W
        if self._side_l is None or self._side_l.get_size() != (OX, H):
            self._side_l = pygame.Surface((OX, H)).convert()
            self._side_r = pygame.Surface((right_w, H)).convert()
        st = self.stage
        pygame.transform.scale(st.subsurface((0, 0, 1, H)), (OX, H), self._side_l)
        pygame.transform.scale(st.subsurface((W - 1, 0, 1, H)), (right_w, H), self._side_r)
        self.screen.blit(self._side_l, (0, 0))
        self.screen.blit(self._side_r, (OX + W, 0))

    def quit(self):
        self.running = False

    def shutdown(self):
        self.save_now()
        try:
            self.cloud.flush()       # desktop: upload the last progress before closing
        except Exception as e:  # pragma: no cover - never block closing the game
            print("cloud flush failed:", e)
