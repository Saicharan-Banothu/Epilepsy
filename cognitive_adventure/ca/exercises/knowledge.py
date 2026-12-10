"""Place-based learning: Explorer Quiz (culture & geography) and Market Maths (local currency).

Questions are generated from the authentic content of the city/country being explored
(content/places.py) so children learn about the place they are travelling through.
"""
import pygame

from .. import gfx
from ..art import critters, registry
from ..config import INK, INK_SOFT
from ..content import places
from .base import ChoiceExercise, Choice, stamp

# animals with small home ranges -> safe "does NOT live here" distractors (continent ids)
SAFE_ANIMALS = {"kangaroo": {6}, "kiwi": {6}, "panda": {1}, "llama": {5}, "giraffe": {3}, "axolotl": {4},
                "springbok": {3}, "tocororo": {4}, "birdofparadise": {6}, "hornero": {5}, "penguin": {7, 5, 3, 6},
                "macaque": {1, 3}, "manumea": {6}}
SYMBOL_ONLY = {"tiger", "frog", "rooster"}     # national symbols rather than common wild animals today
# languages that are not widely spoken outside their home country (safe distractors)
SAFE_LANGS = ["Japanese", "Korean", "Thai", "Italian", "German", "Swahili", "Samoan", "Mandarin Chinese"]


def _critter_painter(species):
    def paint(surf, rect):
        critters.draw_critter(surf, species, (rect.centerx, rect.centery + 4), min(rect.w, rect.h) * 0.85, "awake", 0.0)
    return paint


def _stamp_painter(key):
    def paint(surf, rect):
        stamp(surf, key, rect.center, min(rect.w, rect.h) - 6)
    return paint


_sig_cache = {}


def _signature(key):
    """Tiny grey thumbnail of a landmark: used to keep picture choices from looking alike."""
    sig = _sig_cache.get(key)
    if sig is None:
        try:
            ic = registry.icon(key, 48)
            small = pygame.transform.smoothscale(ic, (8, 8))
            sig = [small.get_at((x, y)).a for y in range(8) for x in range(8)]
        except Exception:
            sig = [0] * 64
        _sig_cache[key] = sig
    return sig


def _look_distance(a, b):
    return sum(abs(x - y) for x, y in zip(_signature(a), _signature(b)))


def _blank_city(text, city):
    return text.replace(city, "This city") if city in text else None


CONTINENTS = {1: "Asia", 2: "Europe", 3: "Africa", 4: "North America", 5: "South America", 6: "Oceania", 7: "Antarctica"}


class CultureQuest(ChoiceExercise):
    """Explorer Quiz: learning about the place being visited. Questions never repeat (the game
    remembers what each child was asked) and come in several formats: picture questions, guess
    the city from a fact, greetings, money, languages, continents, odd-one-out - plus a science and
    nature bank when a city's questions are used up."""
    family = "culture_quest"
    n_items = 2

    def instructions(self):
        return f"Explorer Quiz! What do you know about {self.ctx.city_name}?"

    def _band(self):
        return 1 if self.level <= 3 else (2 if self.level <= 6 else 3)

    def make_items(self):
        ctx, rng = self.ctx, self.rng
        if ctx.camp:
            return []
        self.n_items = 2 if self.level <= 6 else 3
        band = self._band()
        n_opts = 3 if self.level <= 6 else 4
        cands = []
        city = ctx.city
        for qi, (q, a, w1, w2, lvl) in enumerate(city.get("quiz", [])):
            opts = [a, w1, w2]
            rng.shuffle(opts)
            cands.append((lvl, 0, Choice(q, opts, opts.index(a), explain=city.get("fact"),
                                         key=f"q:{ctx.place}:{qi}")))
        for lvl, pri, ch in self._generated(n_opts):
            cands.append((lvl, pri, ch))
        cog = getattr(self.app, "cog", None)
        seen = set(cog.store.get("quiz_seen", [])) if cog else set()
        fresh = [c for c in cands if c[2].key not in seen]
        if len(fresh) < self.n_items:
            fresh += self._general(seen, self.n_items - len(fresh) + 2)
        if len(fresh) < self.n_items:              # everything seen: the least recent ones come back
            order = list(cog.store.get("quiz_seen", [])) if cog else []
            rest = [c for c in cands if c not in fresh]
            rest.sort(key=lambda c: order.index(c[2].key) if c[2].key in order else -1)
            fresh += rest
        rng.shuffle(fresh)
        # closest to this child's band first, place questions before general ones
        fresh.sort(key=lambda c: (abs(c[0] - band) + (0.6 if c[0] > band else 0), c[1]))
        items = [c[2] for c in fresh[:self.n_items]]
        rng.shuffle(items)
        return items

    def answer(self, i):
        cog = getattr(self.app, "cog", None)
        if cog is not None and self.items and self.item.key:
            seen = cog.store.setdefault("quiz_seen", [])
            if self.item.key in seen:
                seen.remove(self.item.key)
            seen.append(self.item.key)
            del seen[:-600]
        super().answer(i)

    def _general(self, seen, n):
        """Science & nature questions (never repeated) when the place questions are used up."""
        from ..questions import KNOWLEDGE, LOGIC
        out = []
        bank = [(f"gk:{i}", q, opts) for i, (q, opts) in enumerate(KNOWLEDGE)]
        if self.level >= 5:
            bank += [(f"lg:{i}", q, opts) for i, (q, opts) in enumerate(LOGIC)]
        self.rng.shuffle(bank)
        for key, q, opts in bank:
            if key in seen:
                continue
            o = list(opts)
            self.rng.shuffle(o)
            out.append((2, 2, Choice(q, o, o.index(opts[0]), key=key)))
            if len(out) >= n:
                break
        return out

    def _generated(self, n_opts):
        """(level band, priority, Choice) - place questions with stable keys."""
        ctx, rng = self.ctx, self.rng
        out = []
        c, k = ctx.cont, ctx.country_idx
        cn = ctx.country_name
        others = [d for (cc, kk), d in places.COUNTRIES.items() if (cc, kk) != (c, k)]
        # greeting
        hellos = list({d["hello"] for d in others if d["hello"] != ctx.hello and len(d["hello"]) < 18})
        if len(hellos) >= n_opts - 1:
            opts = [ctx.hello] + rng.sample(hellos, n_opts - 1)
            rng.shuffle(opts)
            out.append((1, 1, Choice(f"How do people say hello in {cn}?", opts, opts.index(ctx.hello),
                                     explain=f"In {cn}, people say '{ctx.hello}' - try saying it!", key=f"hello:{c},{k}")))
        # which country is the city in
        if cn != "Antarctica":
            same = [d["name"] for (cc, kk), d in places.COUNTRIES.items() if cc == c and kk != k]
            far = [d["name"] for d in others if d["name"] not in same]
            pool = same if len(same) >= n_opts - 1 else same + far
            opts = [cn] + rng.sample(pool, n_opts - 1)
            rng.shuffle(opts)
            out.append((1, 0, Choice(f"{ctx.city_name} is a city in which country?", opts, opts.index(cn),
                                     key=f"incountry:{ctx.place}")))
        # animal of the country (pictures)
        guide = ctx.guide
        dis = [a for a, homes in SAFE_ANIMALS.items() if c not in homes and a != guide]
        if len(dis) >= 2:
            opts = [guide] + rng.sample(dis, min(len(dis), 2))
            rng.shuffle(opts)
            nm = critters.NAMES.get(guide, guide)
            q = (f"Which animal is a famous symbol of {cn}?" if guide in SYMBOL_ONLY
                 else f"Which of these animals lives in {cn}?")
            out.append((1, 1, Choice(q, [(critters.NAMES.get(o, o).capitalize(), _critter_painter(o)) for o in opts],
                                     opts.index(guide), explain=f"The {nm} belongs to {cn}'s wildlife and culture.",
                                     pic_options=True, key=f"animal:{c},{k}")))
        # the city's landmark (pictures that do NOT look alike)
        if registry.get(ctx.landmark):
            far_keys = []
            for (cc, kk, ss), d in places.CITIES.items():
                lk = d.get("landmark")
                if cc != c and lk and registry.get(lk) and lk not in far_keys and lk != ctx.landmark:
                    far_keys.append(lk)
            if len(far_keys) >= 2:
                far_keys.sort(key=lambda kk: -_look_distance(ctx.landmark, kk))
                pool = far_keys[:max(4, len(far_keys) // 3)]
                opts = [ctx.landmark] + rng.sample(pool, 2)
                rng.shuffle(opts)
                out.append((2, 0, Choice(f"Which picture shows something you can see in {ctx.city_name}?",
                                         [("", _stamp_painter(o)) for o in opts], opts.index(ctx.landmark),
                                         explain=ctx.city.get("fact"), pic_options=True, key=f"landmark:{ctx.place}")))
        # guess the city from its fact
        fact = ctx.city.get("fact", "")
        blank = _blank_city(fact, ctx.city_name)
        if blank:
            far_cities = [d["name"] for (cc, kk, ss), d in places.CITIES.items() if cc != c]
            opts = [ctx.city_name] + rng.sample(far_cities, n_opts - 1)
            rng.shuffle(opts)
            out.append((2, 0, Choice(f"Which city is this? \"{blank}\"", opts, opts.index(ctx.city_name),
                                     key=f"whichcity:{ctx.place}", say=f"Which city is this? {blank}")))
        # money
        curs = list({d["currency"] for d in others if d["currency"] not in (ctx.currency, "coins")})
        if ctx.currency != "coins" and len(curs) >= n_opts - 1:
            opts = [ctx.currency] + rng.sample(curs, n_opts - 1)
            rng.shuffle(opts)
            out.append((2, 1, Choice(f"Which money do people use in {cn}?", [o.capitalize() for o in opts],
                                     opts.index(ctx.currency), key=f"money:{c},{k}")))
        # continent
        if c in CONTINENTS and cn != "Antarctica":
            opts = [CONTINENTS[c]] + rng.sample([v for kk, v in CONTINENTS.items() if kk != c], n_opts - 1)
            rng.shuffle(opts)
            out.append((2, 1, Choice(f"Which continent is {cn} in?", opts, opts.index(CONTINENTS[c]),
                                     key=f"cont:{c},{k}")))
        # odd one out: which city is NOT in this country
        mine = [d["name"] for (cc, kk, ss), d in places.CITIES.items() if (cc, kk) == (c, k)]
        if len(mine) >= 2 and cn != "Antarctica":
            odd = rng.choice([d["name"] for (cc, kk, ss), d in places.CITIES.items() if cc != c])
            opts = rng.sample(mine, 2) + [odd]
            rng.shuffle(opts)
            out.append((3, 1, Choice(f"Which city is NOT in {cn}?", opts, opts.index(odd), key=f"odd:{c},{k}",
                                     explain=f"{odd} is in a different country.")))
        # language (only simple single-language answers)
        lang = ctx.ctry.get("lang", "")
        if lang in SAFE_LANGS + ["Hindi (and many more)", "French", "Spanish", "Portuguese", "English", "Arabic"]:
            pool = [l for l in SAFE_LANGS if l != lang]
            opts = [lang] + rng.sample(pool, n_opts - 1)
            rng.shuffle(opts)
            out.append((3, 1, Choice(f"Which language do many people speak in {cn}?", opts, opts.index(lang),
                                     key=f"lang:{c},{k}")))
        return out

    def praise(self):
        return self.rng.choice(["Brilliant explorer!", "You got it!", "Super smart!", "Well done!"])


# ============================================================================= Market Maths
MARKET = {
    1: [("mango", "mangoes"), ("dumpling", "dumplings"), ("lantern", "lanterns")],
    2: [("apple", "apples"), ("croissant", "croissants"), ("pretzel", "pretzels")],
    3: [("orange", "oranges"), ("date", "dates"), ("coconut", "coconuts")],
    4: [("apple", "apples"), ("corn cob", "corn cobs"), ("cookie", "cookies")],
    5: [("banana", "bananas"), ("orange", "oranges"), ("empanada", "empanadas")],
    6: [("coconut", "coconuts"), ("pineapple", "pineapples"), ("mango", "mangoes")],
    7: [("fish", "fish"), ("snowball", "snowballs"), ("fish", "fish")],
}
ITEM_COL = {"mango": (255, 176, 60), "dumpling": (246, 236, 220), "lantern": (226, 70, 60), "apple": (220, 64, 64),
            "croissant": (230, 170, 90), "pretzel": (190, 122, 62), "orange": (250, 150, 40), "date": (130, 72, 40),
            "coconut": (140, 100, 62), "corn cob": (250, 210, 70), "cookie": (210, 160, 100), "banana": (250, 220, 80),
            "empanada": (226, 170, 90), "pineapple": (240, 196, 60), "fish": (110, 160, 220), "snowball": (240, 248, 255)}


def draw_item(surf, kind, center, size):
    cx, cy = int(center[0]), int(center[1])
    r = int(size / 2)
    col = ITEM_COL.get(kind, (240, 180, 80))
    dark = gfx.darker(col, 0.7)
    if kind == "lantern":
        pygame.draw.rect(surf, (230, 180, 60), (cx - r * 0.5, cy - r, r, r * 0.25))
        pygame.draw.ellipse(surf, col, (cx - r * 0.8, cy - r * 0.8, r * 1.6, r * 1.6))
        pygame.draw.line(surf, dark, (cx, cy - r * 0.8), (cx, cy + r * 0.8), 2)
        pygame.draw.rect(surf, (230, 180, 60), (cx - r * 0.5, cy + r * 0.75, r, r * 0.25))
    elif kind == "banana":
        pygame.draw.arc(surf, col, (cx - r, cy - r, r * 2, r * 2), 3.5, 6.0, max(4, r // 2))
    elif kind == "fish":
        pygame.draw.polygon(surf, dark, [(cx + r * 0.5, cy), (cx + r, cy - r * 0.5), (cx + r, cy + r * 0.5)])
        pygame.draw.ellipse(surf, col, (cx - r, cy - r * 0.45, r * 1.6, r * 0.9))
        pygame.draw.circle(surf, INK, (int(cx - r * 0.55), int(cy - r * 0.1)), max(2, r // 8))
    elif kind == "corn cob":
        pygame.draw.ellipse(surf, col, (cx - r * 0.4, cy - r, r * 0.8, r * 2))
        pygame.draw.polygon(surf, (100, 170, 80), [(cx - r * 0.5, cy + r), (cx, cy - r * 0.2), (cx - r * 0.1, cy + r)])
    elif kind in ("croissant", "dumpling", "empanada"):
        pygame.draw.ellipse(surf, dark, (cx - r, cy - r * 0.5 + 3, r * 2, r * 1.1))
        pygame.draw.ellipse(surf, col, (cx - r, cy - r * 0.5, r * 2, r * 1.1))
        for i in range(3):
            pygame.draw.arc(surf, dark, (cx - r * 0.7 + i * r * 0.45, cy - r * 0.4, r * 0.5, r * 0.8), 0.5, 2.6, 2)
    elif kind == "pretzel":
        for sx in (-1, 1):
            pygame.draw.circle(surf, col, (int(cx + sx * r * 0.38), int(cy)), int(r * 0.5), max(3, r // 4))
    elif kind == "pineapple":
        pygame.draw.ellipse(surf, col, (cx - r * 0.6, cy - r * 0.6, r * 1.2, r * 1.6))
        for i in range(3):
            pygame.draw.polygon(surf, (80, 160, 70), [(cx - r * 0.3 + i * r * 0.3, cy - r * 0.55), (cx - r * 0.15 + i * r * 0.3, cy - r * 1.1),
                                                      (cx + i * r * 0.3, cy - r * 0.55)])
    else:  # round fruit / ball
        pygame.draw.circle(surf, dark, (cx, cy + 2), r)
        pygame.draw.circle(surf, col, (cx, cy), r)
        pygame.draw.circle(surf, gfx.lighter(col, 0.45), (int(cx - r * 0.35), int(cy - r * 0.35)), max(2, r // 4))
        if kind in ("mango", "apple", "orange"):
            pygame.draw.ellipse(surf, (90, 170, 80), (cx, cy - r - r * 0.25, r * 0.6, r * 0.35))


class MathTrail(ChoiceExercise):
    family = "math_trail"
    n_items = 2

    def instructions(self):
        return f"Market Maths! Help {self.ctx.guide_name} shop at the {self.ctx.city_name} market."

    def make_items(self):
        return [self._problem() for _ in range(self.n_items)]

    def _goods(self):
        lst = MARKET.get(self.ctx.cont or 2, MARKET[2])
        return self.rng.choice(lst)

    def _opts(self, ans, spread=3):
        rng = self.rng
        opts = {ans}
        cands = [ans + d for d in range(-spread, spread + 1) if d and ans + d >= 0]
        rng.shuffle(cands)
        for c in cands:
            if len(opts) >= (3 if self.level <= 4 else 4):
                break
            opts.add(c)
        o = sorted(opts)              # numbers in order: easier to scan for young children
        return [str(x) for x in o], o.index(ans)

    def _count_pic(self, kind, groups):
        def paint(surf, rect):
            n_groups = len(groups)
            gw = rect.w / max(1, n_groups)
            for gi, n in enumerate(groups):
                cols = min(5, n)
                size = min(44, gw / (cols + 1))
                rows = (n + cols - 1) // cols
                for j in range(n):
                    x = rect.x + gi * gw + gw / 2 + (j % cols - (cols - 1) / 2) * size * 1.1
                    y = rect.centery + (j // cols - (rows - 1) / 2) * size * 1.15
                    draw_item(surf, kind, (x, y), size)
                if n_groups > 1 and gi < n_groups - 1:
                    gfx.text(surf, "+", 40, INK, (rect.x + (gi + 1) * gw, rect.centery), "center", "title")
        return paint

    def _problem(self):
        """A shopping problem. Every level band mixes two or three kinds of problem, so the maths
        trail never feels the same twice."""
        lv, rng = self.level, self.rng
        cur = self.ctx.currency if not self.ctx.camp else "coins"
        one, many = self._goods()
        band = 1 if lv <= 2 else (2 if lv <= 4 else (3 if lv <= 6 else (4 if lv <= 8 else 5)))
        kind = rng.choice({1: ["count", "count", "count_more"], 2: ["add_pic", "add_price", "how_many_more"],
                           3: ["left", "add_big", "compare"], 4: ["groups", "price_n", "double"],
                           5: ["share", "change", "two_step"]}[band])
        if kind == "count":
            n = rng.randint(2, 5) if lv == 1 else rng.randint(4, 9)
            opts, ci = self._opts(n, 2)
            return Choice(f"How many {many} can you count?", opts, ci, picture=self._count_pic(one, [n]))
        if kind == "count_more":
            a, b = rng.randint(1, 4), rng.randint(1, 3)
            opts, ci = self._opts(a + b, 2)
            return Choice(f"There {'is' if a == 1 else 'are'} {a} {one if a == 1 else many}. {b} more come. How many now?",
                          opts, ci, picture=self._count_pic(one, [a, b]))
        if kind == "add_pic":
            a, b = rng.randint(1, 5), rng.randint(1, 4)
            opts, ci = self._opts(a + b, 2)
            return Choice(f"{a} {many if a > 1 else one} and {b} more. How many altogether?", opts, ci,
                          picture=self._count_pic(one, [a, b]))
        if kind == "add_price":
            a, b = rng.randint(3, 9), rng.randint(2, 9)
            opts, ci = self._opts(a + b)
            return Choice(f"A {one} costs {a} {cur} and another costs {b} {cur}. How much is that together?", opts, ci,
                          picture=self._count_pic(one, [1, 1]))
        if kind == "how_many_more":
            a = rng.randint(5, 10)
            b = rng.randint(1, a - 2)
            opts, ci = self._opts(a - b, 2)
            return Choice(f"Ana has {a} {many}. Ben has {b}. How many more does Ana have?", opts, ci,
                          picture=self._count_pic(one, [a, b]))
        if kind == "left":
            have = rng.randint(10, 20)
            cost = rng.randint(2, have - 2)
            opts, ci = self._opts(have - cost)
            return Choice(f"You have {have} {cur}. You buy a {one} for {cost} {cur}. How much is left?", opts, ci,
                          picture=self._count_pic(one, [1]))
        if kind == "add_big":
            a, b = rng.randint(2, 6) * 10, rng.randint(1, 9) + rng.randint(1, 3) * 10
            opts, ci = self._opts(a + b, 10 if rng.random() < 0.5 else 2)
            return Choice(f"The market sells {a} {many} in the morning and {b} in the afternoon. How many in all?", opts, ci)
        if kind == "compare":
            a = rng.randint(6, 15)
            b = rng.randint(2, a - 2)
            opts, ci = self._opts(a - b, 3)
            return Choice(f"A big {one} costs {a} {cur}. A small one costs {b} {cur}. How much more is the big one?",
                          opts, ci, picture=self._count_pic(one, [1, 1]))
        if kind == "groups":
            g, n = rng.randint(2, 5), rng.randint(2, 5)
            opts, ci = self._opts(g * n)
            return Choice(f"There are {g} baskets with {n} {many} in each. How many {many}?", opts, ci,
                          picture=self._count_pic(one, [n] * g))
        if kind == "price_n":
            n, price = rng.randint(3, 9), rng.randint(2, 9)
            opts, ci = self._opts(n * price, 4)
            return Choice(f"Each {one} costs {price} {cur}. How much do {n} {many} cost?", opts, ci)
        if kind == "double":
            n = rng.randint(3, 12)
            if rng.random() < 0.5:
                opts, ci = self._opts(n * 2, 3)
                return Choice(f"One basket holds {n} {many}. How many in TWO baskets?", opts, ci)
            opts, ci = self._opts(n, 2)
            return Choice(f"Half of {n * 2} {many} are sold. How many are sold?", opts, ci)
        if kind == "share":
            per, k = rng.randint(2, 8), rng.choice([2, 3, 4, 5])
            opts, ci = self._opts(per, 2)
            return Choice(f"{per * k} {many} are shared equally between {k} friends. How many does each friend get?",
                          opts, ci)
        if kind == "two_step":
            n, price = rng.randint(2, 4), rng.randint(2, 6)
            have = n * price + rng.randint(2, 12)
            opts, ci = self._opts(have - n * price, 3)
            return Choice(f"You have {have} {cur}. You buy {n} {many} at {price} {cur} each. How much is left?",
                          opts, ci)
        n, price = rng.randint(2, 4), rng.randint(2, 5)
        pay = ((n * price) // 10 + 1) * 10
        opts, ci = self._opts(pay - n * price, 3)
        return Choice(f"You buy {n} {many} at {price} {cur} each and pay with {pay} {cur}. How much change do you get?",
                      opts, ci)

    def praise(self):
        return self.rng.choice(["Maths star!", "Correct!", "Great counting!", "You're a market master!"])

    def draw_example(self, surf, r):
        one, _ = MARKET.get(self.ctx.cont or 2, MARKET[2])[0]
        for j in range(3):
            draw_item(surf, one, (r.x + 80 + j * 70, r.centery), 50)
        gfx.text(surf, "= 3", 40, INK, (r.x + 330, r.centery), "center", "title")
