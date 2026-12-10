"""Feelings Quest - social-emotional learning (emotion recognition, emotion vocabulary, coping).

Children with epilepsy have higher rates of anxiety and low mood (Caplan et al. 2005; Vega et al.
2011). Naming feelings and practising calm coping choices are core parts of child CBT / SEL
programmes. Items are original, short, read aloud, and never scary. Wrong answers are used as
gentle teaching moments - this exercise never blocks progress.
"""
import math

import pygame

from .. import gfx
from ..art import critters
from ..config import INK, INK_SOFT
from .base import ChoiceExercise, Choice

EMOTIONS = {
    "happy": ((255, 214, 90), "Happy"), "sad": ((130, 176, 240), "Sad"), "angry": ((240, 130, 110), "Cross"),
    "scared": ((190, 160, 240), "Scared"), "surprised": ((255, 184, 110), "Surprised"), "calm": ((130, 210, 180), "Calm"),
    "proud": ((255, 196, 80), "Proud"), "nervous": ((196, 186, 240), "Worried"), "frustrated": ((240, 156, 120), "Frustrated"),
    "excited": ((255, 160, 200), "Excited"), "lonely": ((150, 170, 214), "Lonely"), "confused": ((214, 206, 150), "Confused"),
    "tired": ((186, 186, 206), "Tired"),
}


def draw_face(surf, emo, center, r):
    """Friendly emotion face (emoji-like, soft colours)."""
    col = EMOTIONS.get(emo, EMOTIONS["happy"])[0]
    cx, cy = int(center[0]), int(center[1])
    r = int(r)
    pygame.draw.circle(surf, gfx.darker(col, 0.75), (cx, cy + max(2, r // 14)), r)
    pygame.draw.circle(surf, col, (cx, cy), r)
    pygame.draw.circle(surf, gfx.lighter(col, 0.4), (cx - r // 3, cy - r // 3), max(2, r // 6))
    ex, ey, er = r * 0.36, cy - r * 0.12, max(2, r // 9)
    w = max(2, r // 14)
    # eyes
    if emo in ("happy", "proud", "calm", "excited"):
        for sx in (-1, 1):
            pygame.draw.arc(surf, INK, (cx + sx * ex - er * 1.4, ey - er, er * 2.8, er * 2.4), 0.2, math.pi - 0.2, w + 1)
    elif emo in ("scared", "surprised"):
        for sx in (-1, 1):
            pygame.draw.circle(surf, (255, 255, 255), (int(cx + sx * ex), int(ey)), int(er * 1.6))
            pygame.draw.circle(surf, INK, (int(cx + sx * ex), int(ey)), int(er * 0.9))
    elif emo == "tired":
        for sx in (-1, 1):
            pygame.draw.line(surf, INK, (cx + sx * ex - er * 1.2, ey + er * 0.4), (cx + sx * ex + er * 1.2, ey + er * 0.4), w + 1)
    else:
        for sx in (-1, 1):
            pygame.draw.circle(surf, INK, (int(cx + sx * ex), int(ey)), er)
    # eyebrows
    by = ey - r * 0.26
    if emo in ("angry", "frustrated"):
        for sx in (-1, 1):
            pygame.draw.line(surf, INK, (cx + sx * ex * 0.4, by + r * 0.1), (cx + sx * ex * 1.5, by - r * 0.06), w + 1)
    elif emo in ("sad", "nervous", "lonely", "scared"):
        for sx in (-1, 1):
            pygame.draw.line(surf, INK, (cx + sx * ex * 0.4, by - r * 0.06), (cx + sx * ex * 1.5, by + r * 0.06), w)
    elif emo in ("surprised",):
        for sx in (-1, 1):
            pygame.draw.arc(surf, INK, (cx + sx * ex - er * 1.6, by - r * 0.16, er * 3.2, r * 0.2), 0.3, math.pi - 0.3, w)
    elif emo == "confused":
        pygame.draw.line(surf, INK, (cx - ex * 1.4, by), (cx - ex * 0.4, by - r * 0.08), w)
        pygame.draw.line(surf, INK, (cx + ex * 0.4, by + r * 0.04), (cx + ex * 1.4, by + r * 0.04), w)
    # mouth
    my = cy + r * 0.36
    mw = r * 0.5
    if emo in ("happy", "excited", "proud"):
        rect = (cx - mw, my - r * 0.3, mw * 2, r * 0.46)
        if emo == "excited":
            pygame.draw.ellipse(surf, (120, 50, 60), (cx - mw * 0.7, my - r * 0.12, mw * 1.4, r * 0.3))
        else:
            pygame.draw.arc(surf, INK, rect, math.pi + 0.35, 2 * math.pi - 0.35, w + 1)
    elif emo == "calm":
        pygame.draw.arc(surf, INK, (cx - mw * 0.7, my - r * 0.22, mw * 1.4, r * 0.3), math.pi + 0.4, 2 * math.pi - 0.4, w)
    elif emo in ("sad", "lonely"):
        pygame.draw.arc(surf, INK, (cx - mw * 0.8, my - r * 0.02, mw * 1.6, r * 0.34), 0.35, math.pi - 0.35, w + 1)
    elif emo in ("surprised", "scared"):
        pygame.draw.ellipse(surf, (120, 50, 60), (cx - r * 0.14, my - r * 0.14, r * 0.28, r * (0.3 if emo == "surprised" else 0.2)))
    elif emo in ("angry", "frustrated"):
        pygame.draw.rect(surf, (255, 255, 255), (cx - mw * 0.7, my - r * 0.08, mw * 1.4, r * 0.18), border_radius=4)
        pygame.draw.rect(surf, INK, (cx - mw * 0.7, my - r * 0.08, mw * 1.4, r * 0.18), w, border_radius=4)
    elif emo in ("nervous", "confused"):
        pts = [(cx - mw * 0.8 + i * mw * 0.4, my + (math.sin(i * 2.2) * r * 0.05)) for i in range(5)]
        pygame.draw.lines(surf, INK, False, pts, w)
    elif emo == "tired":
        pygame.draw.ellipse(surf, (120, 50, 60), (cx - r * 0.1, my - r * 0.06, r * 0.2, r * 0.2))
    # extras
    if emo == "sad":
        pygame.draw.circle(surf, (120, 190, 250), (int(cx + ex + r * 0.05), int(ey + r * 0.28)), max(2, r // 10))
    if emo == "nervous":
        pygame.draw.circle(surf, (150, 210, 250), (int(cx + r * 0.72), int(cy - r * 0.4)), max(2, r // 10))
    if emo in ("proud", "excited"):
        for sx in (-1, 1):
            pygame.draw.circle(surf, (255, 150, 150), (int(cx + sx * r * 0.58), int(my - r * 0.18)), max(2, r // 8))
    if emo == "confused":
        gfx.text(surf, "?", max(12, int(r * 0.6)), INK, (cx + r * 0.85, cy - r * 0.8), "center", "title")


def _face_painter(emo):
    def paint(surf, rect):
        draw_face(surf, emo, rect.center, min(rect.w, rect.h) * 0.42)
    return paint


# ----------------------------------------------------------------------------- content
# (level band, scenario, answer, [distractors], teaching line). {g} = guide's name
EMOTION_ITEMS = [
    (1, "{g} got a big hug from a friend. How does {g} feel?", "happy", ["sad", "angry", "scared"],
     "A hug from a friend can make us feel happy and loved."),
    (1, "{g}'s ice cream fell on the ground. How does {g} feel?", "sad", ["happy", "surprised", "proud"],
     "Losing something we like can make us sad. It's okay to feel sad - a hug or a kind word helps."),
    (1, "Someone took {g}'s toy without asking. How might {g} feel?", "angry", ["happy", "calm", "proud"],
     "Feeling cross is normal. A slow breath helps us calm down before we talk about it."),
    (1, "{g} heard a loud thunder boom at night. How might {g} feel?", "scared", ["happy", "proud", "excited"],
     "Loud noises can feel scary. Being close to a grown-up helps us feel safe."),
    (1, "{g} opened a box and a little puppy jumped out! How does {g} feel?", "surprised", ["sad", "angry", "tired"],
     "Surprise! Our eyes go wide and our mouth opens."),
    (1, "{g} is lying in the grass, watching the clouds float by. How does {g} feel?", "calm", ["angry", "scared", "frustrated"],
     "Calm feels slow and peaceful - like a quiet lake."),
    (2, "{g} has a spelling test tomorrow and keeps thinking about it. How might {g} feel?", "nervous", ["proud", "excited", "happy"],
     "Lots of people feel worried before a test. Practising and slow breaths can help."),
    (2, "{g} practised and practised, and finally rode a bike alone! How does {g} feel?", "proud", ["lonely", "scared", "sad"],
     "When we work hard, we can feel proud. You can be proud of trying, too!"),
    (2, "{g}'s block tower fell down for the third time. How might {g} feel?", "frustrated", ["calm", "excited", "proud"],
     "Frustrated means 'I'm trying, but it's hard'. A short break helps us try again."),
    (2, "Tomorrow {g} is going on a trip to the beach! How does {g} feel?", "excited", ["sad", "angry", "lonely"],
     "Excited is a bubbly, can't-wait feeling!"),
    (2, "All of {g}'s friends are playing together, and {g} is sitting alone. How might {g} feel?", "lonely", ["proud", "excited", "calm"],
     "Feeling left out hurts. Asking to join in - or inviting someone - can help."),
    (2, "{g} missed what the teacher said and isn't sure what to do. How might {g} feel?", "confused", ["happy", "proud", "excited"],
     "Feeling confused is okay! Asking the teacher to say it again is a smart idea."),
    (3, "{g} sometimes has 'blank moments' and worries about them at school. How might {g} feel?", "nervous", ["proud", "excited", "angry"],
     "Many children feel worried about that. It's not your fault - and telling a grown-up you trust really helps."),
    (3, "{g} played all afternoon and could hardly keep their eyes open. How does {g} feel?", "tired", ["excited", "angry", "surprised"],
     "When we're tired, it's harder to focus. Rest and sleep help our brains."),
    (3, "{g} gave a talk in front of the class. Afterwards, everyone clapped! How does {g} feel?", "proud", ["lonely", "angry", "scared"],
     "Doing something brave, even when we feel nervous, can make us proud."),
]

COPING_ITEMS = [
    ("{g} feels worried before a big test. What could help?",
     ["Take slow, gentle breaths", "Worry about it all day", "Hide the test"],
     "Slow, gentle breathing tells our body it's safe."),
    ("{g} is cross because they lost a game. What could help?",
     ["Take a short break, then try again", "Throw the game pieces", "Never play again"],
     "A short break lets the cross feeling pass - then we can try again."),
    ("{g} missed what the teacher said. What could help?",
     ["Ask the teacher to say it again", "Just guess and hope", "Stop listening"],
     "Asking again is smart - teachers are happy to help."),
    ("{g} feels lonely at break time. What could help?",
     ["Ask someone: 'Can I play too?'", "Stay alone and say nothing", "Grab someone's ball"],
     "Asking to join in is brave - most kids say yes!"),
    ("{g} feels worried about having a seizure at school. What could help?",
     ["Talk to a grown-up you trust", "Keep it a secret forever", "Stay home every day"],
     "Talking about worries makes them smaller. Grown-ups can help make a plan."),
    ("{g} feels very tired and can't focus. What could help?",
     ["Rest, drink water and take a break", "Keep going without stopping", "Play games all night"],
     "Rest helps our brains recharge."),
    ("{g} made a mistake on their homework. What could help?",
     ["Say 'Mistakes help me learn!' and fix it", "Rip up the paper", "Give up"],
     "Mistakes are how our brains grow."),
    ("{g}'s friend looks sad. What could {g} do?",
     ["Ask 'Are you okay?' and listen", "Laugh at them", "Walk away"],
     "Listening is one of the kindest things we can do."),
    ("{g} feels happy AND nervous on the first day at a new school. Can we feel two feelings at once?",
     ["Yes - two feelings at once!", "No, only one at a time", "Only grown-ups can"],
     "Yes! We can feel more than one feeling at the same time."),
]


class FeelingsQuest(ChoiceExercise):
    family = "feelings"
    n_items = 3

    def instructions(self):
        return f"Help {self.ctx.guide_name} understand feelings! Listen to the story and choose."

    def make_items(self):
        lv = self.level
        g = self.ctx.guide_name
        rng = self.rng
        band = 1 if lv <= 3 else (2 if lv <= 6 else 3)
        n_opts = 3 if lv <= 5 else 4
        emo_pool = [it for it in EMOTION_ITEMS if it[0] <= band]
        hi = [it for it in emo_pool if it[0] == band] or emo_pool
        items = []
        n_cope = 0 if lv <= 3 else (1 if lv <= 6 else 2)
        picks = rng.sample(hi, min(len(hi), 3 - n_cope))
        while len(picks) < 3 - n_cope:
            extra = rng.choice(emo_pool)
            if extra not in picks:
                picks.append(extra)
        for _, txt, ans, wrong, explain in picks:
            opts = [ans] + rng.sample(wrong, min(len(wrong), n_opts - 1))
            rng.shuffle(opts)
            q = txt.format(g=g)
            items.append(Choice(q, [(EMOTIONS[e][1], _face_painter(e)) for e in opts], opts.index(ans),
                                picture=self._guide_pic("awake"), explain=explain, pic_options=True))
        for txt, opts, explain in rng.sample(COPING_ITEMS, n_cope):
            good = opts[0]
            o = list(opts)
            rng.shuffle(o)
            items.append(Choice(txt.format(g=g), o, o.index(good), picture=self._guide_pic("awake"), explain=explain))
        rng.shuffle(items)
        return items

    def _guide_pic(self, state):
        def paint(surf, rect):
            critters.draw_critter(surf, self.ctx.guide, (rect.centerx, rect.centery + 6), min(rect.h, 140) * 0.95,
                                  "happy" if self.state == "right" else state, self.t)
        return paint

    def praise(self):
        return self.rng.choice(["That's right!", "Great feelings detective!", "Yes!", "You understand feelings!"])

    def outro_text(self, score, passed):
        return "Feelings detective badge!" if score >= 0.66 else "Thanks for helping with feelings!"

    def draw_example(self, surf, r):
        for j, e in enumerate(("happy", "sad", "angry", "calm")):
            x = r.x + 70 + j * (r.w - 140) / 3
            draw_face(surf, e, (x, r.centery - 10), 34)
            gfx.text(surf, EMOTIONS[e][1], 18, INK_SOFT, (x, r.centery + 40), "center", "bold")
