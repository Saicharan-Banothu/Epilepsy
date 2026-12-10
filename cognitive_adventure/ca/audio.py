"""Sound effects + music manager.

Desktop: pygame.mixer (SDL_mixer).
Web build and Android app: the browser's own Web Audio engine (window.caSnd in the page). Mixing
music and effects in WebAssembly runs on the game's main thread, so every slow frame starved the
sound card and the music crackled/"vibrated"; Web Audio decodes and mixes on its own real-time
thread, so sound stays clean whatever the frame rate - and the game loop gets that CPU time back.
"""
import json
import os

import pygame

from . import host

SFX_NAMES = [
    "click", "back", "coin", "coins", "jump", "land", "bounce", "correct", "wrong", "poof", "respawn",
    "gate", "star", "levelup", "purchase", "equip", "mission", "claim", "notify", "tick", "go",
    "denied", "whoosh", "mem0", "mem1", "mem2", "mem3", "mem4", "mem5", "breathe_in", "breathe_out",
    # city set pieces
    "splash", "horn", "ding", "whistle", "wind", "clank", "updraft", "welcome",
    # Calm Island and activities: pentatonic harp, soft pop, wind chime, sand rake, water drop
    *[f"harp{i}" for i in range(12)], "pop", "chime", "rake", "drop",
]
# minimum ms between two plays of the same sound (prevents ear-fatiguing spam)
COOLDOWN = {"coin": 45, "land": 120, "click": 40, "tick": 80, "pop": 50, "rake": 250, "drop": 70, "jump": 60,
            "splash": 400, "horn": 4000,
            "ding": 2000, "whistle": 4000, "wind": 2500, "clank": 700, "updraft": 900, "welcome": 3000}
# per-sound mix level
LEVEL = {"coin": 0.55, "land": 0.5, "jump": 0.55, "click": 0.7, "whoosh": 0.5, "tick": 0.6, "poof": 0.8,
         "pop": 0.7, "chime": 0.75, "rake": 0.6, "drop": 0.6,
         "horn": 0.7, "wind": 0.6, "updraft": 0.7, "clank": 0.75, "welcome": 0.85}
MUSIC_GAIN = 0.6


def _music_path(name):
    path = os.path.join(host.BASE_DIR, "assets", "music", name + ".ogg")
    if not os.path.exists(path) and name.startswith("play_"):
        name = "play"                     # continent theme missing: the general adventure music
        path = os.path.join(host.BASE_DIR, "assets", "music", "play.ogg")
    return name, path


class Audio:
    def __init__(self, settings):
        self.settings = settings
        self.ok = False
        self.web = False
        self.sfx = {}
        self.last_play = {}
        self.music_name = None
        self.duck = 1.0
        if host.IS_WEB and self._init_web():
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 1024)
            pygame.mixer.set_num_channels(24)
            self.ok = True
        except pygame.error as e:
            print("audio disabled:", e)
            return
        base = os.path.join(host.BASE_DIR, "assets", "sfx")
        for n in SFX_NAMES:
            p = os.path.join(base, n + ".ogg")
            try:
                self.sfx[n] = pygame.mixer.Sound(p)
            except (pygame.error, FileNotFoundError) as e:
                print("missing sfx", n, e)

    # ------------------------------------------------------------------ web audio
    def _init_web(self):
        if str(host._js_eval("(window.caSnd && window.caSnd.init()) ? 1 : 0")) != "1":
            return False
        try:
            if pygame.mixer.get_init():
                pygame.mixer.quit()       # no WebAssembly mixing on the main thread
        except pygame.error:
            pass
        base = os.path.join(host.BASE_DIR, "assets", "sfx")
        files = {n: os.path.join(base, n + ".ogg") for n in SFX_NAMES}
        files = {n: p for n, p in files.items() if os.path.exists(p)}
        host._js_eval("caSnd.preload(%s)" % json.dumps(files))
        self.web = True
        self.ok = True
        return True

    # ------------------------------------------------------------------ effects
    def play(self, name, vol=1.0):
        if not self.ok:
            return
        if not self.web and name not in self.sfx:
            return
        now = pygame.time.get_ticks()
        cd = COOLDOWN.get(name, 0)
        if cd and now - self.last_play.get(name, -99999) < cd:
            return
        self.last_play[name] = now
        v = self.settings.get("sfx_vol", 0.8) * LEVEL.get(name, 1.0) * vol
        if v <= 0.001:
            return
        if self.web:
            host._js_eval("caSnd.play(%s,%.3f)" % (json.dumps(name), min(1.0, v)))
            return
        ch = self.sfx[name].play()
        if ch:
            ch.set_volume(min(1.0, v))

    # ------------------------------------------------------------------ music
    def music(self, name, fade_ms=900):
        if not self.ok:
            return
        name, path = _music_path(name)
        if name == self.music_name:
            return
        self.music_name = name
        if self.web:
            host._js_eval("caSnd.music(%s,%s,%.3f,%d)" % (json.dumps(name), json.dumps(path), self._music_volume(),
                                                         int(fade_ms)))
            return
        try:
            # stop() (not fadeout) before load: freeing music that is still fading blocks inside
            # SDL_mixer until the fade ends - which deadlocks the single-threaded web build.
            pygame.mixer.music.stop()
            pygame.mixer.music.load(path)
            self._apply_music_volume()
            pygame.mixer.music.play(-1, fade_ms=fade_ms)
        except pygame.error as e:
            print("music error:", e)

    def stop_music(self):
        if self.ok:
            if self.web:
                host._js_eval("caSnd.stopMusic(400)")
            else:
                pygame.mixer.music.stop()
        self.music_name = None

    def set_duck(self, factor):
        """Lower music while the child is reading a question (helps focus)."""
        if abs(factor - self.duck) > 0.01:
            self.duck = factor
            self._apply_music_volume()

    def _music_volume(self):
        return self.settings.get("music_vol", 0.5) * MUSIC_GAIN * self.duck

    def _apply_music_volume(self):
        if not self.ok:
            return
        if self.web:
            host._js_eval("caSnd.musicVolume(%.3f)" % self._music_volume())
            return
        try:
            pygame.mixer.music.set_volume(self._music_volume())
        except pygame.error:
            pass

    def refresh_volumes(self):
        self._apply_music_volume()
