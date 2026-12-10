"""Question bank + procedural generators (ages ~7-13), adaptive by difficulty 1..10.

Categories: math, logic, knowledge, attention, geography.
A question is a dict: {q, opts, correct, category, visual?}
"""
import random

from .config import WORLDS_DATA, CONT_DATA

KNOWLEDGE = [
    ("What color is a ripe banana?", ["Yellow", "Purple", "Blue"]),
    ("How many legs does a spider have?", ["8", "6", "10"]),
    ("Which animal says 'moo'?", ["Cow", "Dog", "Duck"]),
    ("What do bees make?", ["Honey", "Milk", "Bread"]),
    ("Which planet do we live on?", ["Earth", "Mars", "Jupiter"]),
    ("How many days are in a week?", ["7", "5", "10"]),
    ("Water freezes into...", ["Ice", "Sand", "Steam"]),
    ("Which is the biggest animal?", ["Blue whale", "Elephant", "Giraffe"]),
    ("What do plants need to grow?", ["Sunlight", "Candy", "Plastic"]),
    ("Which season is the coldest?", ["Winter", "Summer", "Spring"]),
    ("What shape has 3 sides?", ["Triangle", "Square", "Circle"]),
    ("Which one can fly?", ["Eagle", "Penguin", "Fish"]),
    ("How many hours are in a day?", ["24", "12", "60"]),
    ("What is frozen water called?", ["Ice", "Fog", "Rain"]),
    ("Which body part helps you hear?", ["Ears", "Elbows", "Knees"]),
    ("What color do you get mixing blue and yellow?", ["Green", "Orange", "Pink"]),
    ("Which animal has a long trunk?", ["Elephant", "Lion", "Zebra"]),
    ("Where does a fish live?", ["Water", "Trees", "Sand"]),
    ("How many months are in a year?", ["12", "10", "7"]),
    ("Which is the closest star to Earth?", ["The Sun", "The Moon", "Mars"]),
    ("What do caterpillars turn into?", ["Butterflies", "Bees", "Birds"]),
    ("Water boils at how many degrees Celsius?", ["100", "50", "10"]),
    ("Which organ pumps blood?", ["Heart", "Lungs", "Brain"]),
    ("What gas do we breathe in to live?", ["Oxygen", "Smoke", "Helium"]),
    ("Which is a fruit?", ["Apple", "Carrot", "Potato"]),
    ("How many continents are there?", ["7", "5", "9"]),
    ("Which ocean is the largest?", ["Pacific", "Atlantic", "Indian"]),
    ("Penguins mostly live in...", ["Antarctica", "the desert", "the jungle"]),
    ("Kangaroos come from...", ["Australia", "Canada", "Egypt"]),
    ("The pyramids of Giza are in...", ["Egypt", "France", "Japan"]),
    ("Which is the tallest animal?", ["Giraffe", "Horse", "Bear"]),
    ("Rainbows appear when sunlight meets...", ["Raindrops", "Rocks", "Wind"]),
]

LOGIC = [
    ("If A is bigger than B, and B is bigger than C, which is biggest?", ["A", "B", "C"]),
    ("Which weighs more: 1 kg of feathers or 1 kg of rocks?", ["Same", "Feathers", "Rocks"]),
    ("If yesterday was Tuesday, today is...", ["Wednesday", "Monday", "Thursday"]),
    ("Tom is taller than Sam. Sam is taller than Lee. Who is shortest?", ["Lee", "Sam", "Tom"]),
    ("Which one does NOT belong: dog, cat, car, cow?", ["Car", "Dog", "Cow"]),
    ("A farmer has 3 cows and buys 2 more. How many now?", ["5", "6", "3"]),
    ("If all cats have tails, and Tom is a cat, Tom has a...", ["Tail", "Wing", "Shell"]),
    ("What comes next: Monday, Tuesday, ...?", ["Wednesday", "Friday", "Sunday"]),
    ("Which is the odd one: apple, banana, carrot, grape?", ["Carrot", "Apple", "Grape"]),
    ("If you face north and turn around, you face...", ["South", "East", "North"]),
    ("A clock shows 3:00. One hour later it is...", ["4:00", "2:00", "5:00"]),
    ("I have 4 wheels and carry people. I am a...", ["Car", "Boat", "Kite"]),
    ("Which number is the biggest?", ["91", "19", "59"]),
    ("Mia has 2 more apples than Ben. Ben has 3. Mia has...", ["5", "1", "6"]),
    ("Which is lighter: a feather or a brick?", ["Feather", "Brick", "Same"]),
    ("If it is raining, what should you take?", ["Umbrella", "Sunglasses", "Ice cream"]),
    ("What comes next: spring, summer, autumn, ...?", ["Winter", "Spring", "Monday"]),
    ("Which shape has the most sides?", ["Hexagon", "Square", "Triangle"]),
    ("Anna is older than Raj. Who is younger?", ["Raj", "Anna", "Same age"]),
    ("A spider has 8 legs. How many legs do 2 spiders have?", ["16", "10", "8"]),
]

ATTENTION = [
    ("Which platform looks icy and slippery?", ["Blue with a snowflake", "Orange with arrows", "Pink pad"]),
    ("What does a pink bounce pad do?", ["Launches you up", "Slows you down", "Nothing"]),
    ("Cracked platforms do what after you step on them?", ["Crumble away", "Grow bigger", "Turn into coins"]),
    ("What opens a glowing gate?", ["A brain challenge", "Jumping on it", "Waiting"]),
    ("Where do you return after falling?", ["The last checkpoint", "The start of the world", "The shop"]),
    ("Which blocks give you bonus coins?", ["Mystery boxes", "Spikes", "Clouds"]),
    ("What are the sharp triangles on the ground?", ["Spikes to avoid", "Coins", "Doors"]),
    ("Orange platforms with arrows...", ["Move side to side", "Disappear", "Are slippery"]),
]


def _shuffle_opts(opts, correct_idx=0):
    pairs = list(enumerate(opts))
    random.shuffle(pairs)
    new_opts = [o for _, o in pairs]
    return new_opts, [i for i, (orig, _) in enumerate(pairs) if orig == correct_idx][0]


def _num_opts(ans, n_opts, spread):
    s = {ans}
    tries = 0
    while len(s) < n_opts and tries < 50:
        tries += 1
        d = random.randint(1, max(2, spread))
        cand = ans + d if random.random() < 0.5 else ans - d
        if cand >= 0:
            s.add(cand)
    opts = [str(x) for x in s]
    random.shuffle(opts)
    return opts, opts.index(str(ans))


def gen_math(diff):
    n_opts = 3 if diff <= 4 else 4
    if diff <= 2:
        if random.random() < 0.6:
            a, b = random.randint(1, 10), random.randint(1, 9)
            q, ans = f"{a} + {b} = ?", a + b
        else:
            a = random.randint(5, 18)
            b = random.randint(1, a - 1)
            q, ans = f"{a} - {b} = ?", a - b
    elif diff <= 4:
        if random.random() < 0.55:
            a, b = random.randint(10, 60), random.randint(5, 39)
            q, ans = f"{a} + {b} = ?", a + b
        else:
            a = random.randint(20, 90)
            b = random.randint(5, a - 5)
            q, ans = f"{a} - {b} = ?", a - b
    elif diff <= 6:
        r = random.random()
        if r < 0.5:
            a, b = random.randint(2, 5), random.randint(2, 10)
            q, ans = f"{a} × {b} = ?", a * b
        else:
            a, b = random.randint(50, 150), random.randint(20, 80)
            q, ans = f"{a} + {b} = ?", a + b
    elif diff <= 8:
        if random.random() < 0.55:
            a, b = random.randint(3, 10), random.randint(3, 10)
            q, ans = f"{a} × {b} = ?", a * b
        else:
            b = random.randint(2, 9)
            ans = random.randint(2, 10)
            q = f"{ans * b} ÷ {b} = ?"
    else:
        a, b, c = random.randint(2, 9), random.randint(2, 9), random.randint(1, 20)
        q, ans = f"{a} × {b} + {c} = ?", a * b + c
    opts, idx = _num_opts(ans, n_opts, max(3, ans // 5))
    return {"q": q, "opts": opts, "correct": idx, "category": "math"}


def gen_sequence(diff):
    if diff <= 3:
        step, start = random.randint(1, 3), random.randint(1, 10)
        seq = [start + step * i for i in range(4)]
    elif diff <= 7:
        step, start = random.randint(2, 10), random.randint(1, 30)
        seq = [start + step * i for i in range(4)]
    else:
        if random.random() < 0.5:
            start = random.randint(1, 5)
            seq = [start * 2 ** i for i in range(4)]
        else:
            step, start = random.randint(3, 12), random.randint(40, 90)
            seq = [start - step * i for i in range(4)]
    ans = seq[3]
    opts, idx = _num_opts(ans, 3 if diff <= 4 else 4, 4)
    return {"q": f"What comes next?  {seq[0]}, {seq[1]}, {seq[2]}, ...", "opts": opts, "correct": idx, "category": "logic"}


def gen_odd_one_out(diff):
    groups = [
        ("animals", ["Dog", "Cat", "Horse", "Rabbit", "Tiger", "Sheep"]),
        ("fruits", ["Apple", "Banana", "Mango", "Grape", "Orange", "Pear"]),
        ("colors", ["Red", "Blue", "Green", "Yellow", "Purple", "Pink"]),
        ("vehicles", ["Car", "Bus", "Train", "Bike", "Truck", "Boat"]),
        ("shapes", ["Circle", "Square", "Triangle", "Star", "Oval", "Heart"]),
    ]
    g1, g2 = random.sample(groups, 2)
    same = random.sample(g1[1], 2)
    odd = random.choice(g2[1])
    opts = same + [odd]
    random.shuffle(opts)
    return {"q": f"Which one does NOT belong?", "opts": opts, "correct": opts.index(odd), "category": "logic"}


def gen_geography(continent):
    countries = WORLDS_DATA.get(continent, WORLDS_DATA[1])
    all_countries = [(c, k) for c in WORLDS_DATA for k in range(len(WORLDS_DATA[c]))]
    r = random.random()
    if r < 0.5 and len(countries) > 1:
        k = random.randrange(len(countries))
        city = random.choice(countries[k]["cities"])
        others = [x["name"] for i, x in enumerate(countries) if i != k]
        random.shuffle(others)
        opts, idx = _shuffle_opts([countries[k]["name"]] + others[:2])
        return {"q": f"Which country is {city} in?", "opts": opts, "correct": idx, "category": "geography"}
    if r < 0.8:
        c, k = random.choice(all_countries)
        name = WORLDS_DATA[c][k]["name"]
        others = [CONT_DATA[x]["name"] for x in CONT_DATA if x != c]
        random.shuffle(others)
        opts, idx = _shuffle_opts([CONT_DATA[c]["name"]] + others[:2])
        return {"q": f"{name} is on which continent?", "opts": opts, "correct": idx, "category": "geography"}
    k = random.randrange(len(countries))
    city = random.choice(countries[k]["cities"])
    wrong = []
    for c2, k2 in random.sample(all_countries, len(all_countries)):
        if (c2, k2) != (continent, k):
            wrong.append(random.choice(WORLDS_DATA[c2][k2]["cities"]))
        if len(wrong) == 2:
            break
    opts, idx = _shuffle_opts([city] + wrong)
    return {"q": f"Which city is in {countries[k]['name']}?", "opts": opts, "correct": idx, "category": "geography"}


def gen_count(diff):
    """Visual attention task: count the target shapes among distractors."""
    n = random.randint(3, 5 if diff <= 3 else 8)
    distract = 0 if diff <= 2 else random.randint(2, 3 + diff // 2)
    target = random.choice(["star", "heart", "circle"])
    dshape = random.choice([s for s in ("square", "triangle", "diamond") if s != target])
    opts, idx = _num_opts(n, 3 if diff <= 4 else 4, 2)
    name = {"star": "stars", "heart": "hearts", "circle": "circles"}[target]
    return {"q": f"How many {name} can you see?", "opts": opts, "correct": idx, "category": "attention",
            "visual": {"type": "count", "target": target, "n": n, "distract": dshape, "dn": distract,
                       "seed": random.randint(0, 99999)}}


class QuestionPicker:
    def __init__(self, save):
        self.save = save

    def _from_bank(self, bank, category):
        seen = set(self.save.setdefault("seen_questions", []))
        pool = [b for b in bank if b[0] not in seen]
        if not pool:
            # everything seen: forget this category's history
            self.save["seen_questions"] = [s for s in self.save["seen_questions"] if s not in {b[0] for b in bank}]
            pool = list(bank)
        q, opts = random.choice(pool)
        self.save["seen_questions"].append(q)
        o, idx = _shuffle_opts(list(opts), 0)
        return {"q": q, "opts": o, "correct": idx, "category": category}

    def pick(self, diff, continent, weights=None):
        """weights: dict category -> weight (from the recommendation engine)."""
        w = {"math": 1.0, "logic": 1.0, "knowledge": 0.8, "attention": 0.7, "geography": 0.9}
        if weights:
            for k, v in weights.items():
                if k in w:
                    w[k] = v
        cats = list(w)
        cat = random.choices(cats, [w[c] for c in cats])[0]
        if cat == "math":
            return gen_math(diff)
        if cat == "logic":
            r = random.random()
            if r < 0.4:
                return self._from_bank(LOGIC, "logic")
            return gen_sequence(diff) if r < 0.75 else gen_odd_one_out(diff)
        if cat == "knowledge":
            return self._from_bank(KNOWLEDGE, "knowledge")
        if cat == "attention":
            return gen_count(diff) if random.random() < 0.65 else self._from_bank(ATTENTION, "attention")
        return gen_geography(continent)
