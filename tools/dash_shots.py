"""Screenshots of every parent dashboard tab (and the Quest Book) with a simulated history."""
import os
import sys

import pygame

from testkit import app, screen, frames  # noqa: E402
from sim_history import simulate  # noqa: E402
from ca.scenes.therapist import TherapistScene, TABS, PinScene  # noqa: E402
from ca.scenes.questbook import QuestBookScene  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
simulate(app)
for i, (name, _) in enumerate(TABS):
    app.switch(TherapistScene(app, tab=i), fade=False)
    frames(20)
    pygame.image.save(screen, os.path.join(out, f"dash_{i}_{name}.png"))
app.switch(PinScene(app), fade=False)
frames(10)
pygame.image.save(screen, os.path.join(out, "pin.png"))
app.switch(QuestBookScene(app), fade=False)
frames(20)
pygame.image.save(screen, os.path.join(out, "questbook.png"))
qb = app.scene
qb.open = "lantern_watch"
frames(5)
pygame.image.save(screen, os.path.join(out, "questbook_detail.png"))
print("done")
