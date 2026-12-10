"""Feelings quests: the emotional-wellbeing path of the adventure.

Children with epilepsy have higher rates of worry and low mood (Caplan et al. 2005; Vega et al. 2011).
These activities follow the core skills of child CBT and social-emotional learning programmes, in a
gentle story form:

  BodyClues        notice body signals -> name the feeling -> choose what helps (interoception, coping)
  ThoughtDetective worry thoughts vs helpful thoughts -> a brave thought instead; later the 'worry tricks'
                   (crystal ball, mind reading, all-or-nothing, snowball) - cognitive restructuring
  BraveSteps       a brave ladder from the smallest step to the biggest (graded exposure) + brave self-talk
  Friendship       kind choices in everyday social problems + how the other person might feel

All content is original, read aloud, never scary, and always passes (practice, not a test). A few
stories gently include epilepsy-related situations (medicine at school, a 'blank moment' in class).
"""
import pygame

from .. import gfx
from ..art import things
from ..config import W, WHITE, INK, INK_SOFT, GREEN
from .base import Exercise, ChoiceExercise, Choice, DT
from .feelings import draw_face, EMOTIONS
from . import scenery

FRIEND_CAST = [("panda", "Bao"), ("kiwi", "Kiri"), ("penguin", "Pebble"), ("elephant", "Chang"), ("frog", "Oro"),
               ("llama", "Pacha"), ("tiger", "Horang"), ("bear", "Ukuku"), ("giraffe", "Twiga"), ("macaque", "Momo")]


def _face_opt(emo):
    def paint(surf, rect):
        draw_face(surf, emo, rect.center, min(rect.w, rect.h) * 0.42)
    return (EMOTIONS[emo][1], paint)


def story_picture(species, bubble=None, thought=False, state="awake", prop=None):
    """Character + optional speech/thought bubble (painted inside the question's picture area)."""
    def paint(surf, rect):
        spr = scenery.critter(species, int(min(rect.h, 170) * 0.92), state)
        cr = spr.get_rect(midbottom=(rect.x + 120, rect.bottom))
        surf.blit(spr, cr)
        if prop:
            things.draw(surf, prop, (cr.right + 10, rect.bottom - 40), 76)
        if bubble:
            bx = rect.x + 250 + (60 if prop else 0)
            br = pygame.Rect(bx, rect.y + 6, rect.right - bx - 10, rect.h - 30)
            lines = gfx.wrap(bubble, 28, br.w - 50, "title")
            br.h = min(rect.h - 12, 28 + len(lines) * 34)
            br.y = rect.y + max(4, (rect.h - br.h) // 2 - 8)
            col = (255, 255, 255) if not thought else (244, 244, 255)
            if thought:
                for k, (dx, dy, r) in enumerate(((-26, br.bottom - 10, 9), (-46, br.bottom + 8, 6))):
                    gfx.aacircle(surf, (200, 204, 230), (br.x + dx, dy), r + 2)
                    gfx.aacircle(surf, col, (br.x + dx, dy), r)
            else:
                pygame.draw.polygon(surf, col, [(br.x + 4, br.centery - 12), (br.x - 22, br.centery + 6),
                                                (br.x + 4, br.centery + 12)])
            gfx.panel(surf, br, col, 26, (200, 204, 230), 3, drop=False)
            gfx.text_block(surf, bubble, 28, INK, br.inflate(-40, -16), "title", valign="center")
    return paint


# ============================================================================= Body Clues
# band, character, story, feeling, wrong feelings, body question, body answer, body wrongs,
# helper question answer, helper wrongs, teaching line
BODY_STORIES = [
    (1, 0, "It's sports day. Before the race, {n}'s heart is beating fast and their tummy feels wobbly.",
     "nervous", ["happy", "tired"], "What else might {n}'s body do when nervous?", "Get sweaty hands",
     ["Grow longer ears", "Turn purple"], "Take slow, gentle breaths", ["Run away from the race", "Shout at the others"],
     "A fast heart and a wobbly tummy are body clues for 'nervous'. Gentle breaths help them settle."),
    (1, 1, "Someone knocked over {n}'s sandcastle. {n}'s face feels hot and their hands squeeze into fists.",
     "angry", ["calm", "proud"], "What else can our body do when we feel cross?", "Breathe fast and feel tight",
     ["Feel floppy and sleepy", "Start to giggle"], "Count to ten and take a break", ["Kick the sand at them", "Break their bucket"],
     "Hot face, tight fists - those are 'cross' clues. A pause gives the cross feeling time to shrink."),
    (1, 2, "{n}'s best friend moved away. {n}'s eyes feel teary and their body feels heavy.",
     "sad", ["excited", "angry"], "What else might {n}'s body feel when sad?", "Tired and slow",
     ["Bouncy and jumpy", "Super strong"], "Talk to someone and get a hug", ["Keep it all inside", "Pretend nothing happened"],
     "Teary eyes and a heavy body can mean sad. Sharing a sad feeling makes it lighter."),
    (2, 3, "Tomorrow {n} goes to the beach! {n} can't sit still and has a big smile.",
     "excited", ["nervous", "sad"], "Excited and nervous can feel alike. What's the difference?",
     "Excited feels like 'I can't wait!'", ["There is no difference", "Nervous is always better"],
     "Share the plan with a grown-up", ["Stay up all night", "Run around the house shouting"],
     "Excited and nervous both make our heart go fast - excited feels like 'I can't wait!'"),
    (2, 4, "{n} tried the puzzle again and again, but the pieces won't fit. {n}'s shoulders feel tight.",
     "frustrated", ["calm", "proud"], "What is {n}'s body telling them?", "I need a short break",
     ["I need to try harder and faster", "Puzzles are bad"], "Take a short break, then try again",
     ["Throw the puzzle", "Never try puzzles again"],
     "Tight shoulders are a clue that frustration is growing. A break helps the brain reset."),
    (2, 5, "At break time, all the other kids are playing and {n} is sitting alone. {n}'s chest feels empty.",
     "lonely", ["excited", "angry"], "What might help {n}'s body feel better?", "Being with a friend",
     ["Sitting alone longer", "Eating lots of sweets"], "Ask someone: 'Can I play too?'",
     ["Wait for someone to notice", "Grab someone's ball"],
     "Feeling left out hurts. Asking to join in is brave - most kids say yes!"),
    (3, 6, "Tomorrow {n} has a check-up at the doctor's. At bedtime {n}'s thoughts keep spinning and sleep won't come.",
     "nervous", ["excited", "angry", "proud"], "Where do busy worry thoughts often show up?", "In our head - thoughts spin around",
     ["In our toes", "In our hair"], "Ask a grown-up what will happen tomorrow",
     ["Keep the worry secret", "Imagine everything going wrong"],
     "Knowing what will happen makes worries smaller. Grown-ups can explain and stay close."),
    (3, 7, "{n} had a little 'blank moment' in class and missed the teacher's words. {n}'s cheeks feel warm.",
     "confused", ["proud", "excited", "calm"], "What could {n}'s warm cheeks mean?", "Feeling a bit embarrassed",
     ["Being too hot from the sun", "Being very sleepy"], "Ask the teacher to say it again",
     ["Pretend to understand", "Hide under the desk"],
     "Blank moments are not your fault. Asking the teacher again is a smart, brave thing to do."),
    (3, 8, "{n} is starting at a new school. {n}'s heart is fast and {n} feels happy and worried at the same time.",
     "nervous", ["sad", "angry", "tired"], "Can we feel two feelings at once?", "Yes - happy AND worried together",
     ["No, only one feeling", "Only grown-ups can"], "Think: 'New things get easier every day'",
     ["Think: 'Everything will go wrong'", "Stay home forever"],
     "Mixed feelings are normal. A brave thought helps the worried part feel smaller."),
    (3, 9, "{n} feels very tired after a long day and can't focus on homework. {n}'s eyes feel heavy.",
     "tired", ["excited", "angry", "surprised"], "What are heavy eyes telling {n}?", "My brain needs rest",
     ["I need more sweets", "I should play games all night"], "Rest, drink water and take a break",
     ["Keep going without a break", "Stay up very late"],
     "Rest helps our brains recharge - focus comes back after a break."),
]


class BodyClues(ChoiceExercise):
    family = "body_clues"
    n_items = 3
    TWISTS = {4: "Trickier feelings now - some feelings have similar body clues!",
              7: "Detective level: mixed feelings and choosing the best helper for each one."}

    def instructions(self):
        return "Our bodies give clues about feelings! Listen to the story, spot the clues, and find what helps."

    def make_items(self):
        lv, rng = self.level, self.rng
        band = 1 if lv <= 3 else (2 if lv <= 6 else 3)
        pool = [s for s in BODY_STORIES if s[0] == band] or BODY_STORIES
        st = rng.choice(pool)
        _, ci, story, feel, fwrong, bq, ba, bw, ha, hw, teach = st
        species, name = FRIEND_CAST[ci % len(FRIEND_CAST)]
        n_opts = 3 if lv <= 5 else 4
        opts = [feel] + rng.sample(fwrong, min(len(fwrong), n_opts - 1))
        rng.shuffle(opts)
        items = [Choice(story.format(n=name) + " How might " + name + " feel?", [_face_opt(e) for e in opts],
                        opts.index(feel), picture=story_picture(species, None, state="awake"), pic_options=True,
                        say=story.format(n=name) + f" How might {name} feel?")]
        b = [ba] + list(bw)
        rng.shuffle(b)
        items.append(Choice(bq.format(n=name), b, b.index(ba), picture=story_picture(species, None)))
        h = [ha] + list(hw)
        rng.shuffle(h)
        items.append(Choice(f"What could help {name}?", h, h.index(ha), picture=story_picture(species, None, state="happy"),
                            explain=teach.format(n=name)))
        return items

    def praise(self):
        return self.rng.choice(["Great body detective!", "Yes - you read the clues!", "That's it!"])

    def outro_text(self, score, passed):
        return "Body clue expert!" if score >= 0.66 else "Thanks for helping a friend!"

    def outro_detail(self):
        return "Noticing body clues early helps us calm down sooner."

    def draw_example(self, surf, r):
        draw_face(surf, "nervous", (r.x + r.w * 0.25, r.centery - 8), 44)
        gfx.icon(surf, "heart", (r.centerx, r.centery - 8), 50, (240, 110, 120))
        gfx.text(surf, "clue", 24, INK_SOFT, (r.centerx, r.bottom - 20), "center", "title")
        gfx.icon(surf, "wind", (r.x + r.w * 0.75, r.centery - 8), 56, (80, 170, 200))


# ============================================================================= Thought Detective
# situation, thought, worry?, brave thought, other replies, worry trick
THOUGHTS = [
    ("{n} has a spelling test tomorrow.", "I'll get every word wrong!", True, "I practised. I'll try my best.",
     ["I won't go to school.", "Tests are silly anyway."], "crystal"),
    ("{n}'s friend didn't say hello today.", "She doesn't like me any more.", True,
     "Maybe she didn't see me. I'll say hi tomorrow.", ["I'll never talk to her again.", "Nobody likes me."], "mind"),
    ("{n} dropped an ice cream on the ground.", "Oh well - accidents happen!", False, "", [], ""),
    ("{n} made one mistake in the school play.", "I ruined the whole play!", True,
     "One mistake is OK. Most of it went really well!", ["I'll never act again.", "Everyone hates me now."], "allnone"),
    ("{n} is starting a new swimming class.", "It might be fun - and I can ask the teacher for help.", False, "", [], ""),
    ("{n} can't solve a tricky puzzle.", "I'm bad at everything.", True,
     "This one is tricky. I can take a break and try again.", ["I'll throw the puzzle away.", "Puzzles are for babies."],
     "allnone"),
    ("{n} had a little pause in class and missed what the teacher said.", "Everyone will laugh at me forever.", True,
     "I can ask the teacher to say it again. My friends still like me.",
     ["I'll pretend I heard it.", "I'll never go back to school."], "snowball"),
    ("{n} lost a board game.", "Next time I might win. It was still fun!", False, "", [], ""),
    ("{n} has to read out loud to the class.", "My voice will shake and everyone will stare.", True,
     "Lots of people feel nervous. I can take a slow breath and start.", ["I'll pretend I'm sick.", "I'll read super fast."],
     "crystal"),
    ("{n} wasn't picked first for the team.", "Nobody will EVER pick me.", True,
     "I wasn't first today, but I can still play my best.", ["I'll quit the team.", "The game is stupid."], "snowball"),
    ("{n}'s mum is a little late to pick {n} up.", "Something terrible must have happened!", True,
     "She's probably stuck in traffic. I'll wait with my teacher.", ["I'll run home alone.", "I'll cry until she comes."],
     "snowball"),
    ("{n} takes medicine at school every day.", "My medicine helps my brain. It's just part of my day.", False, "", [], ""),
    ("{n}'s drawing didn't come out right.", "I'm the worst drawer in the world.", True,
     "I can try again - every drawing helps me get better.", ["I'll never draw again.", "I'll scribble on it."],
     "allnone"),
    ("{n} is going to a friend's party where {n} doesn't know many kids.", "Maybe I'll make a new friend!", False, "", [], ""),
]
TRICKS = {"crystal": ("Crystal ball", "guessing something bad will happen"),
          "mind": ("Mind reading", "guessing what others think"),
          "allnone": ("All or nothing", "one bad thing means everything is bad"),
          "snowball": ("Snowball", "a small worry rolling into a giant one")}


class ThoughtDetective(ChoiceExercise):
    family = "thought_detective"
    n_items = 4
    TWISTS = {4: "Now help swap each worry thought for a BRAVE thought!",
              7: "Expert detective: name the WORRY TRICK - crystal ball, mind reading, all-or-nothing or snowball!"}

    def instructions(self):
        return "Some thoughts are worry thoughts, some are helpful thoughts. Be a detective and tell them apart!"

    def make_items(self):
        lv, rng = self.level, self.rng
        worry = [t for t in THOUGHTS if t[2]]
        helpful = [t for t in THOUGHTS if not t[2]]
        n_cases = 3 if lv <= 3 else 2
        picks = rng.sample(worry, n_cases - 1) + rng.sample(helpful, 1)
        rng.shuffle(picks)
        items = []
        for ci, (sit, thought, is_worry, brave, others, trick) in enumerate(picks):
            species, name = FRIEND_CAST[(ci * 3 + rng.randrange(4)) % len(FRIEND_CAST)]
            sit_t = sit.format(n=name)
            pic = story_picture(species, thought, thought=True)
            opts = ["Worry thought", "Helpful thought"]
            items.append(Choice(f"{sit_t} {name} thinks...", opts, 0 if is_worry else 1, picture=pic,
                                say=f"{sit_t} {name} thinks: {thought} Is that a worry thought or a helpful thought?",
                                explain=("Worry thoughts make feelings bigger. We can swap them!" if is_worry else
                                         "Helpful thoughts are kind and calm - great thinking!")))
            if is_worry and lv >= 4:
                o = [brave] + list(others)
                rng.shuffle(o)
                items.append(Choice(f"Which BRAVE thought could {name} think instead?", o, o.index(brave),
                                    picture=story_picture(species, None, state="happy"),
                                    explain="Brave thoughts are true, kind and helpful."))
            if is_worry and lv >= 7 and trick:
                names = list(TRICKS)
                rng.shuffle(names)
                names = [trick] + [x for x in names if x != trick][:2]
                rng.shuffle(names)
                items.append(Choice(f"'{thought}' Which worry trick is this?", [TRICKS[x][0] for x in names],
                                    names.index(trick), picture=None,
                                    explain=f"{TRICKS[trick][0]}: {TRICKS[trick][1]}."))
        return items[:6]

    def praise(self):
        return self.rng.choice(["Great detective work!", "You spotted it!", "Brilliant thinking!"])

    def outro_text(self, score, passed):
        return "Thought detective badge!" if score >= 0.66 else "Great thinking practice!"

    def outro_detail(self):
        return "When a worry thought comes, we can catch it and swap it for a brave one."

    def draw_example(self, surf, r):
        gfx.icon(surf, "cloud", (r.x + r.w * 0.27, r.centery - 10), 70, (150, 160, 200))
        gfx.text(surf, "worry", 26, (120, 120, 200), (int(r.x + r.w * 0.27), r.bottom - 22), "center", "title")
        things.draw(surf, "sun", (r.x + r.w * 0.73, r.centery - 10), 76)
        gfx.text(surf, "helpful", 26, (40, 150, 84), (int(r.x + r.w * 0.73), r.bottom - 22), "center", "title")


# ============================================================================= Brave Steps
LADDERS = [
    ("big dogs", "ball", ["Look at a picture of a dog", "Watch a dog from across the park",
                         "Stand near a friendly dog with a grown-up", "Gently pat a calm dog (with the owner's OK)",
                         "Walk next to a friendly dog"]),
    ("the dark", "moon", ["Sleep with a night light", "Switch the big light off with a torch nearby",
                          "Sleep with the door a little open", "Sleep with just the night light",
                          "Fetch a toy from a dark room with a torch"]),
    ("talking in class", "book", ["Tell the answer to a friend", "Tell the answer to the teacher alone",
                                  "Answer in a small group", "Put your hand up once in class",
                                  "Read one sentence to the class"]),
    ("swimming", "shell", ["Splash your hands in the water", "Sit on the pool steps", "Stand in the shallow end",
                           "Put your face in the water", "Swim a little with a float"]),
    ("new food", "apple", ["Look at the new food", "Smell it", "Touch it", "Lick it", "Take a tiny bite"]),
    ("a doctor's check-up", "bell", ["Read a story about doctors", "Play doctors with your toys",
                                     "Visit the waiting room", "Let the doctor listen to your heart",
                                     "Have the whole check-up with a grown-up near"]),
    ("the big slide", "star", ["Watch others go down", "Climb a few steps up", "Sit at the top with a grown-up near",
                               "Go down the small slide", "Go down the big slide"]),
    ("a sleepover", "teddy", ["Talk about it with a grown-up", "Visit your friend's house for an afternoon",
                              "Stay for dinner", "Stay until bedtime", "Sleep over (and call home if you like)"]),
]
SELF_TALK = ("I can do hard things, one small step at a time.", ["I can't do anything.", "Being scared means I should give up."])


class BraveSteps(Exercise):
    family = "brave_steps"
    show_guide = False
    TWISTS = {4: "Bigger ladders - four brave steps to put in order!",
              7: "Five steps! And choose how to celebrate being brave."}

    def setup(self):
        lv = self.level
        self.n_steps = 3 if lv <= 3 else (4 if lv <= 6 else 5)
        fear, prop, steps = self.rng.choice(LADDERS)
        idx = sorted(self.rng.sample(range(5), self.n_steps)) if self.n_steps < 5 else list(range(5))
        self.fear, self.prop = fear, prop
        self.steps = [steps[k] for k in idx]
        self.cards = list(range(self.n_steps))
        while self.cards == sorted(self.cards):
            self.rng.shuffle(self.cards)
        self.placed = []
        self.i = 0
        self.state = "story"
        self.st = 0.0
        self.mistakes = 0
        self.climb = 0.0
        self.talk_opts = [SELF_TALK[0]] + list(SELF_TALK[1])
        self.rng.shuffle(self.talk_opts)
        self.fb = None
        self.on_ms = None
        self.talk_off = set()

    def backdrop(self):
        def deco(s):
            w, h = s.get_size()
            for x, r in ((w * 0.1, 140), (w * 0.5, 180), (w * 0.9, 150)):
                gfx.aacircle(s, (200, 236, 220), (x, h + 40), r)
            pygame.draw.rect(s, (150, 210, 160), (0, h - 60, w, 60))
        return scenery.gradient_scene(("brave",), (180, 226, 250), (236, 250, 246), deco)

    def instructions(self):
        g = self.ctx.guide_name
        return f"{g} feels scared of {self.fear}. Help build a brave ladder: tap the steps from the SMALLEST to the BIGGEST!"

    def progress(self):
        return {"story": 0.05, "order": 0.1 + 0.6 * len(self.placed) / self.n_steps, "climb": 0.75,
                "talk": 0.85, "done": 1.0}.get(self.state, 0.0)

    def on_begin(self):
        self.state = "order"
        self.on_ms = self.now

    def _card_rects(self):
        n = self.n_steps
        rows = []
        for j in range(n):
            rows.append(pygame.Rect(620, 130 + j * (560 // n), 620, 560 // n - 14))
        return rows

    def _talk_rects(self):
        return [pygame.Rect(W // 2 - 470, 330 + j * 116, 940, 100) for j in range(3)]

    def step(self):
        self.st += DT
        if self.state == "climb":
            self.climb = min(float(self.n_steps), self.st * 1.2)
            if self.st >= self.n_steps / 1.2 + 1.0:
                self.state = "talk"
                self.st = 0.0
                self.on_ms = self.now
                self.speak(f"What can {self.ctx.guide_name} say to feel brave?")
        elif self.state == "done" and self.st >= 2.2:
            n = self.n_steps
            sc = max(0.3, 1 - 0.12 * self.mistakes)
            self.r["targets"] = n
            self.finish(sc, True, ladder=self.fear, order_mistakes=self.mistakes)

    def on_press(self, pos):
        if self.state == "order":
            for slot, r in enumerate(self._card_rects()):
                if r.collidepoint(pos):
                    k = self.cards[slot]
                    if k in self.placed:
                        return
                    self._place(k)
                    return
        elif self.state == "talk":
            for j, r in enumerate(self._talk_rects()):
                if r.collidepoint(pos):
                    self._talk(j)
                    return

    def _place(self, k):
        want = min(x for x in range(self.n_steps) if x not in self.placed)
        self.r["rts"].append(self.now - (self.on_ms or self.now))
        if k == want:
            self.placed.append(k)
            self.r["hits"] += 1
            self.r["correct"] += 1
            self.r["trials"] += 1
            self.app.audio.play("pop", 0.6)
            self.fb = None
            if len(self.placed) == self.n_steps:
                self.state = "climb"
                self.st = 0.0
                self.app.audio.play("levelup", 0.6)
                self.speak(f"Up we go! {self.ctx.guide_name} climbs one step at a time.")
        else:
            self.mistakes += 1
            self.r["commissions"] += 1
            self.r["trials"] += 1
            self.fb = ("Hmm - is there a smaller step?", self.t)
            self.app.audio.play("denied", 0.3)

    def _talk(self, j):
        if j in self.talk_off:
            return
        ok = self.talk_opts[j] == SELF_TALK[0]
        self.r["trials"] += 1
        if ok:
            self.r["correct"] += 1
            self.cheer(None, "star")
            self.show_banner("Brave words!", (60, 170, 100), 1.8)
            self.state = "done"
            self.st = 0.0
        else:
            self.mistakes += 1
            self.talk_off.add(j)            # the unhelpful thought is crossed out - never stuck
            self.fb = ("That thought makes the fear bigger - try another!", self.t)
            self.app.audio.play("denied", 0.3)

    def outro_text(self, score, passed):
        return "Brave ladder builder!"

    def outro_detail(self):
        return "Big fears get smaller one small step at a time - you can make a ladder for your own worries too."

    def _ladder(self, surf, x, base_y, n, climb):
        step_h = 440 / max(3, n)
        top = base_y - n * step_h
        for sx in (x - 90, x + 90):
            pygame.draw.rect(surf, (150, 104, 70), (sx - 8, top - 20, 16, base_y - top + 20), border_radius=6)
        for j in range(n):
            y = base_y - (j + 0.5) * step_h
            done = j < len(self.placed)
            pygame.draw.rect(surf, (186, 136, 92) if done else (200, 190, 176), (x - 90, y - 7, 180, 14), border_radius=6)
            if done:
                gfx.text(surf, str(j + 1), 26, WHITE, (x - 118, y), "center", "title", shadow=(80, 60, 40))
        cy = base_y - climb * step_h
        spr = scenery.critter(self.ctx.guide, 130, "happy" if climb >= n - 0.01 else "awake")
        surf.blit(spr, spr.get_rect(midbottom=(x, int(cy - 4))))
        if climb >= n - 0.01:
            things.draw(surf, self.prop, (x + 130, top + 10), 90)
            gfx.glow(surf, (x, int(top)), 110, (120, 110, 40), 0.6)

    def draw_play(self, surf):
        ui = self.app.ui
        self._ladder(surf, 300, 690, self.n_steps, self.climb if self.state in ("climb", "talk", "done") else 0)
        if self.state == "order":
            gfx.text(surf, "Smallest step first!", 34, INK, (930, 104), "center", "title")
            for slot, r in enumerate(self._card_rects()):
                k = self.cards[slot]
                used = k in self.placed
                held = ui.held(r) and not used
                rr = r.move(0, 4 if held else 0)
                gfx.panel(surf, rr, (236, 240, 246) if used else (255, 255, 255), 24,
                          (190, 196, 214) if used else (90, 190, 200), 5)
                txt = self.steps[k]
                gfx.text_block(surf, txt, gfx.fit_size(txt, 30, 2 * (rr.w - 90), "title", 20),
                               INK_SOFT if used else INK, (rr.x + 70, rr.y + 6, rr.w - 90, rr.h - 12), "title",
                               align="left", valign="center")
                if used:
                    gfx.text(surf, str(self.placed.index(k) + 1), 34, GREEN, (rr.x + 36, rr.centery), "center", "title")
                else:
                    gfx.icon(surf, "flag", (rr.x + 36, rr.centery), 34, (90, 190, 200))
        elif self.state == "talk":
            gfx.text(surf, f"What can {self.ctx.guide_name} say to feel brave?", 38, INK, (W // 2, 270), "center", "title")
            for j, (opt, r) in enumerate(zip(self.talk_opts, self._talk_rects())):
                self.app.ui.button(surf, r, opt, (90, 170, 200), size=gfx.fit_size(opt, 32, r.w - 40, "title"),
                                   sound=None, enabled=j not in self.talk_off)
        if self.fb and self.t - self.fb[1] < 1.6:
            gfx.text(surf, self.fb[0], 32, WHITE, (W // 2 + 200, 680), "center", "title", shadow=(80, 60, 120), outline=2)

    def draw_example(self, surf, r):
        for j in range(3):
            y = r.bottom - 26 - j * 40
            pygame.draw.rect(surf, (186, 136, 92), (r.x + 60, y - 5, 110, 10), border_radius=4)
            gfx.text(surf, ["small", "bigger", "biggest"][j], 22, INK, (r.x + 190, y), "midleft", "title")
        spr = scenery.critter(self.ctx.guide, 70)
        surf.blit(spr, spr.get_rect(midbottom=(r.x + 115, r.bottom - 26)))

    def bot(self, ok, rng):
        if self.state == "order":
            want = min(x for x in range(self.n_steps) if x not in self.placed)
            k = want if ok else rng.choice([x for x in range(self.n_steps) if x not in self.placed])
            return ("press", self._card_rects()[self.cards.index(k)].center, 14)
        if self.state == "talk" and self.now - (self.on_ms or self.now) > 600:
            right = self.talk_opts.index(SELF_TALK[0])
            wrong = [j for j in range(3) if j != right and j not in self.talk_off]
            j = right if (ok or not wrong) else wrong[0]
            return ("press", self._talk_rects()[j].center, 20)
        return None


# ============================================================================= Friendship Choices
SOCIAL = [
    ("A new kid is sitting alone at lunch.", "Say hello and ask them to join you", ["Ignore them", "Laugh at them"],
     "lonely", ["happy", "angry"]),
    ("{f}'s kite just broke, and {f} is crying.", "Ask if {f} is OK and offer to help fix it",
     ["Say crying is silly", "Fly your own kite and leave"], "sad", ["proud", "excited"]),
    ("You and {f} want to play different games.", "Take turns - one game first, then the other",
     ["Shout until {f} plays your game", "Go home in a huff"], "frustrated", ["happy", "proud"]),
    ("Someone asks why you take medicine.", "Say: 'It helps my brain stay calm - like glasses help eyes.'",
     ["Run away and hide", "Shout 'Mind your own business!'"], "confused", ["angry", "scared"]),
    ("You lost a board game against {f}.", "Say 'Good game!' and ask to play again",
     ["Throw the game pieces", "Say {f} cheated"], "happy", ["angry", "sad"]),
    ("{f} said something that hurt your feelings.", "Calmly tell {f} how it made you feel",
     ["Say something mean back", "Never talk to {f} again"], "confused", ["happy", "proud"]),
    ("Some kids are teasing {f} about wearing glasses.", "Stand with {f} and tell a grown-up",
     ["Join in the teasing", "Pretend you didn't see"], "sad", ["happy", "excited"]),
    ("{f} had a staring moment and missed the game rules.", "Kindly explain the rules again",
     ["Say '{f} never listens'", "Leave {f} out of the game"], "confused", ["angry", "proud"]),
    ("You bumped into {f} and {f}'s books fell down.", "Say sorry and help pick them up",
     ["Keep walking", "Say it was {f}'s fault"], "surprised", ["happy", "proud"]),
    ("{f} won the prize you wanted.", "Say 'Well done!' - you can try again next time",
     ["Say it's not fair and sulk", "Hide {f}'s prize"], "proud", ["sad", "scared"]),
]


class Friendship(ChoiceExercise):
    family = "friendship"
    n_items = 3
    TWISTS = {5: "Now also think: how might the other person FEEL?"}

    def instructions(self):
        return "Friendship stories! Choose what a kind, brave friend would do."

    def make_items(self):
        lv, rng = self.level, self.rng
        picks = rng.sample(SOCIAL, 2 if lv >= 5 else 3)
        items = []
        for ci, (sit, best, bad, feel, fwrong) in enumerate(picks):
            species, name = FRIEND_CAST[(ci * 4 + rng.randrange(3)) % len(FRIEND_CAST)]
            s = sit.format(f=name)
            o = [best.format(f=name)] + [b.format(f=name) for b in bad]
            rng.shuffle(o)
            items.append(Choice(s + " What could you do?", o, o.index(best.format(f=name)),
                                picture=story_picture(species, None), explain="Kind choices help everyone feel better."))
            if lv >= 5:
                who = name if "{f}" in sit else ("the new kid" if "new kid" in sit else "you")
                fo = [feel] + fwrong
                rng.shuffle(fo)
                items.append(Choice(f"How might {who} feel?", [_face_opt(e) for e in fo], fo.index(feel),
                                    picture=story_picture(species, None), pic_options=True,
                                    explain="Thinking about how others feel is called empathy - a superpower!"))
        return items

    def praise(self):
        return self.rng.choice(["What a kind friend!", "That's a great choice!", "Super kind!"])

    def outro_text(self, score, passed):
        return "Kind friend badge!" if score >= 0.66 else "Thanks for thinking about friends!"

    def outro_detail(self):
        return "Kind words and asking 'Are you OK?' make friendships strong."

    def draw_example(self, surf, r):
        a = scenery.critter("panda", 90)
        b = scenery.critter("kiwi", 90)
        surf.blit(a, a.get_rect(midbottom=(r.x + r.w * 0.35, r.bottom - 8)))
        surf.blit(b, b.get_rect(midbottom=(r.x + r.w * 0.62, r.bottom - 8)))
        gfx.icon(surf, "heart", (r.centerx, r.y + 30), 40, (240, 110, 140))
