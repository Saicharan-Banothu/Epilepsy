"""Cognitive Adventure - entry point (desktop, web/pygbag and Android WebView).

Desktop:  python main.py
Web:      python -m pygbag cognitive_adventure
"""
import asyncio
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if sys.platform != "emscripten":
    os.chdir(HERE)
    sys.path.insert(0, HERE)

import pygame  # noqa: E402

pygame.init()

from ca import host  # noqa: E402
from ca.config import SW, H, FPS  # noqa: E402

STEP = 1.0 / FPS


async def main():
    flags = 0 if host.IS_WEB else (pygame.SCALED | pygame.RESIZABLE)
    screen = pygame.display.set_mode((SW, H), flags)
    pygame.display.set_caption("Cognitive Adventure")
    try:
        pygame.display.set_icon(pygame.image.load(os.path.join("assets", "icon.png")))
    except (pygame.error, FileNotFoundError):
        pass

    from ca.app import App
    from ca.scenes.boot import WelcomeScene

    app = App(screen)
    if app.settings.get("fullscreen") and not host.IS_WEB:
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            pass
    pygame.mouse.set_visible(host.IS_WEB)  # desktop draws its own friendly cursor
    app.switch(WelcomeScene(app), fade=False)

    from ca.perf import FrameStats, Pacer, now

    stats = FrameStats()
    pacer = Pacer(host.IS_WEB)          # web/Android: steady 60 or 30 drawn frames a second
    clock = pygame.time.Clock()
    acc = 0.0
    upd = 0.0                            # simulation time spent since the last drawn frame
    steps_since = 0
    dt_since = 0.0
    while app.running:
        dt = clock.tick(FPS) / 1000.0
        acc += min(dt, 0.1)
        dt_since += dt
        for e in pygame.event.get():
            app.handle_event(e)
        t0 = now()
        steps = 0
        while acc >= STEP and steps < 4:  # fixed-step simulation: same speed on every device
            app.update()
            acc -= STEP
            steps += 1
        if steps == 4:
            acc = 0.0
        t1 = now()
        upd += t1 - t0
        steps_since += steps
        if pacer.due(t1):
            app.fps = pacer.fps if pacer.on else clock.get_fps()
            app.perf_guard(dt_since)
            app.draw()
            t2 = now()
            pygame.display.flip()
            t3 = now()
            stats.frame(t1 - upd, t1, t2, t3, steps_since)
            pacer.drawn(t3, upd + (t3 - t1))
            upd, steps_since, dt_since = 0.0, 0, 0.0
        await asyncio.sleep(0)
    app.shutdown()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
