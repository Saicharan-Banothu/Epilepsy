"""Pre-render the procedural parallax backgrounds to PNG (fast loading on phones/web).
Run after changing ca/world.py:  .venv/Scripts/python.exe tools/make_backgrounds.py
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cognitive_adventure")
sys.path.insert(0, ROOT)
import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((8, 8))
from ca import world  # noqa: E402
from ca.config import CONT_DATA  # noqa: E402

out = os.path.join(ROOT, "assets", "bg")
os.makedirs(out, exist_ok=True)
total = 0
for c in CONT_DATA:
    for which in ("far", "near", "sky"):
        surf = world._sky(c, generate=True) if which == "sky" else world._layer(c, which, generate=True)
        path = os.path.join(out, f"{c}_{which}.png")
        pygame.image.save(surf, path)
        total += os.path.getsize(path)
print(f"saved {len(CONT_DATA) * 3} backgrounds, {total / 1024:.0f} KB -> {out}")
