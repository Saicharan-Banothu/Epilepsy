"""Activity catalogue: what every in-game activity trains, for whom, and when it unlocks.

Two groups of activities exist:
  * CHECK-IN tasks - the short baseline games of the Explorer Check-in (and later check-ups).
    They stay the same every time so progress can be measured fairly, and they are NOT used at
    the gates of the adventure (children should not meet the test again and again).
  * QUESTS - the activities behind the gates. A new quest unlocks as the child travels (one per
    finished stage), growth areas from the check-in unlock first, and every quest has 10 levels
    with new twists (rule changes) at higher levels, so the journey keeps getting fresh and harder.

Field guide
    name     adult-facing name            kid      what the child is told
    skill    skill trained (SKILLS)       domain   profile domain it feeds (decision.DOMAINS)
    trains   plain-language purpose (parents)        basis   research basis (therapist report)
    cat      mission category             unlock   position in the discovery order
    gate     can appear at a gate         min_age  youngest age it suits
    always_pass  measurement/practice tasks never block the way forward
"""

FAMILIES = {
    # --------------------------------------------------------------------------- check-in tasks
    "lightning": {
        "name": "Lightning Reflex", "kid": "Tap when the star pops!", "skill": "alertness", "domain": "speed",
        "icon": "bolt", "color": (255, 160, 70), "min_age": 5, "always_pass": True, "gate": False, "cat": "speed",
        "trains": "How quickly your child reacts when something appears",
        "basis": "Simple reaction time with a variable wait (alertness)",
    },
    "go_nogo": {
        "name": "Wake or Sleep", "kid": "Wave when awake, wait when asleep!", "skill": "inhibition",
        "domain": "inhibition", "icon": "hand", "color": (240, 150, 60), "min_age": 5, "always_pass": True,
        "gate": False, "cat": "control",
        "trains": "Waiting instead of acting on the first impulse",
        "basis": "Go/No-Go task (response inhibition)",
    },
    "memory_path": {
        "name": "Memory Path", "kid": "Follow the path!", "skill": "wm_spatial", "domain": "memory", "icon": "map",
        "color": (60, 190, 170), "min_age": 5, "always_pass": False, "gate": False, "cat": "memory",
        "trains": "Holding places and their order in mind",
        "basis": "Corsi block-tapping span (visual-spatial working memory)",
    },
    "spot_it": {
        "name": "Spot It", "kid": "Find them all!", "skill": "selective_attention", "domain": "attention",
        "icon": "target", "color": (230, 100, 140), "min_age": 5, "always_pass": True, "gate": False, "cat": "focus",
        "trains": "Finding what matters among distractions",
        "basis": "Visual search (feature and conjunction search)",
    },
    "switch_sort": {
        "name": "Switch Sort", "kid": "Sort by the rule!", "skill": "flexibility", "domain": "flexibility",
        "icon": "refresh", "color": (90, 200, 110), "min_age": 6, "always_pass": False, "gate": False, "cat": "thinking",
        "trains": "Switching between rules",
        "basis": "Dimensional Change Card Sort (Zelazo 2006)",
    },
    # --------------------------------------------------------------------------- retired from the gates
    # (kept so older saves, reports and missions still understand them)
    "focus_watch": {
        "name": "Focus Watch", "kid": "Spot the stamp!", "skill": "sustained_attention", "domain": "attention",
        "icon": "eye", "color": (66, 170, 230), "min_age": 5, "always_pass": True, "gate": False, "cat": "focus",
        "trains": "Keeping attention steady over time", "basis": "Continuous performance test",
    },
    "sound_sequence": {
        "name": "Song of Shapes", "kid": "Watch, listen, repeat!", "skill": "wm_audiovisual", "domain": "memory",
        "icon": "music", "color": (150, 110, 240), "min_age": 5, "always_pass": False, "gate": False, "cat": "memory",
        "trains": "Remembering sequences using sight and sound", "basis": "Serial recall with sight and sound",
    },
    "n_back": {
        "name": "Same as Before?", "kid": "Is it the same?", "skill": "wm_updating", "domain": "memory",
        "icon": "cards", "color": (110, 130, 240), "min_age": 7, "always_pass": True, "gate": False, "cat": "memory",
        "trains": "Updating memory moment by moment", "basis": "N-back task",
    },
    "quick_match": {
        "name": "Quick Match", "kid": "Find the twin!", "skill": "processing_speed", "domain": "speed",
        "icon": "bolt", "color": (250, 190, 60), "min_age": 5, "always_pass": True, "gate": False, "cat": "speed",
        "trains": "Seeing and deciding quickly", "basis": "Symbol matching",
    },
    # --------------------------------------------------------------------------- QUESTS: attention
    "lantern_watch": {
        "name": "Lantern Festival", "kid": "Catch the golden lanterns!", "skill": "sustained_attention",
        "domain": "attention", "icon": "eye", "color": (250, 176, 60), "min_age": 5, "always_pass": True,
        "gate": True, "cat": "focus", "unlock": 1,
        "trains": "Keeping attention steady for longer, and noticing the moment that matters",
        "basis": "Continuous performance test; AX version (context rule) from level 4",
    },
    "fish_school": {
        "name": "Fish School", "kid": "Which way is the middle fish swimming?", "skill": "selective_attention",
        "domain": "attention", "icon": "target", "color": (60, 180, 220), "min_age": 5, "always_pass": True,
        "gate": True, "cat": "focus", "unlock": 6,
        "trains": "Focusing on one thing while ignoring distractions around it",
        "basis": "Child flanker task (Attention Network Test for children, Rueda et al. 2004)",
    },
    "shell_game": {
        "name": "Hide & Seek Shells", "kid": "Keep your eyes on the pearl!", "skill": "tracking",
        "domain": "attention", "icon": "eye", "color": (90, 160, 230), "min_age": 5, "always_pass": True,
        "gate": True, "cat": "focus", "unlock": 9,
        "trains": "Following moving things with the eyes and mind",
        "basis": "Multiple object tracking (sustained, spatial attention)",
    },
    "find_friend": {
        "name": "Find My Friend", "kid": "Find the friend in the crowd!", "skill": "selective_attention",
        "domain": "attention", "icon": "target", "color": (230, 110, 150), "min_age": 5, "always_pass": True,
        "gate": True, "cat": "focus", "unlock": 14,
        "trains": "Searching carefully and checking details",
        "basis": "Conjunction visual search in a busy scene",
    },
    "fog_counter": {
        "name": "Count Through the Fog", "kid": "Keep counting, even when fog rolls in!", "skill": "focus_recovery",
        "domain": "attention", "icon": "cloud", "color": (120, 150, 200), "min_age": 6, "always_pass": True,
        "gate": True, "cat": "focus", "unlock": 20,
        "trains": "Picking up where you left off after an interruption or a 'blank' moment",
        "basis": "Counting span with interruptions (attention recovery, working-memory updating)",
    },
    # --------------------------------------------------------------------------- QUESTS: self-control
    "sun_moon": {
        "name": "Sun & Moon Swap", "kid": "Say the opposite!", "skill": "inhibition", "domain": "inhibition",
        "icon": "swap", "color": (250, 160, 90), "min_age": 5, "always_pass": True, "gate": True, "cat": "control",
        "unlock": 4,
        "trains": "Stopping the first answer that comes to mind and choosing the right one",
        "basis": "Day-Night Stroop (Gerstadt, Hong & Diamond 1994)",
    },
    "signal_stop": {
        "name": "Signal Stop", "kid": "Go on green, stop on red!", "skill": "inhibition", "domain": "inhibition",
        "icon": "hand", "color": (230, 90, 90), "min_age": 5, "always_pass": True, "gate": True, "cat": "control",
        "unlock": 11,
        "trains": "Stopping an action that has already started",
        "basis": "Stop-signal task with an adaptive stop delay",
    },
    "guide_says": {
        "name": "Guide Says", "kid": "Only move when the guide says so!", "skill": "inhibition",
        "domain": "inhibition", "icon": "speaker", "color": (170, 120, 230), "min_age": 5, "always_pass": True,
        "gate": True, "cat": "control", "unlock": 18,
        "trains": "Listening carefully and following the real rule",
        "basis": "'Simon says' rule-following (inhibitory control, auditory attention)",
    },
    # --------------------------------------------------------------------------- QUESTS: memory
    "backpack": {
        "name": "Pack the Backpack", "kid": "Remember what to pack!", "skill": "wm_verbal", "domain": "memory",
        "icon": "shirt", "color": (80, 190, 150), "min_age": 5, "always_pass": False, "gate": True, "cat": "memory",
        "unlock": 2,
        "trains": "Remembering a list - and using tricks like grouping and saying it in your head",
        "basis": "Word/picture span with strategy coaching (rehearsal, chunking)",
    },
    "little_chef": {
        "name": "Little Chef", "kid": "Cook it step by step!", "skill": "following_steps", "domain": "memory",
        "icon": "flame", "color": (240, 130, 80), "min_age": 5, "always_pass": False, "gate": True, "cat": "memory",
        "unlock": 7,
        "trains": "Remembering and following instructions with several steps",
        "basis": "Following multi-step instructions (working memory in everyday tasks)",
    },
    "postcard": {
        "name": "Postcard Memory", "kid": "What was on the postcard?", "skill": "recall", "domain": "memory",
        "icon": "scroll", "color": (200, 140, 220), "min_age": 5, "always_pass": False, "gate": True, "cat": "memory",
        "unlock": 15,
        "trains": "Remembering things for longer, minutes later",
        "basis": "Delayed recall (pictures learned at the start of the stage, recalled at the end)",
    },
    # --------------------------------------------------------------------------- QUESTS: thinking
    "star_trails": {
        "name": "Star Trails", "kid": "Join the stars in order!", "skill": "flexibility", "domain": "flexibility",
        "icon": "star", "color": (120, 140, 250), "min_age": 5, "always_pass": False, "gate": True, "cat": "thinking",
        "unlock": 8,
        "trains": "Switching back and forth between two orders, and scanning quickly",
        "basis": "Trail-making (number order, then alternating colours / numbers and letters)",
    },
    "rule_detective": {
        "name": "Rule Detective", "kid": "Find the secret rule!", "skill": "flexibility", "domain": "flexibility",
        "icon": "question", "color": (110, 170, 120), "min_age": 7, "always_pass": False, "gate": True,
        "cat": "thinking", "unlock": 21,
        "trains": "Working out a rule from clues and changing course when the rule changes",
        "basis": "Card sorting with a hidden, changing rule (Wisconsin-style set shifting)",
    },
    "tower_planner": {
        "name": "Tower Planner", "kid": "Copy the picture in few moves!", "skill": "planning",
        "domain": "flexibility", "icon": "crown", "color": (230, 170, 60), "min_age": 5, "always_pass": False,
        "gate": True, "cat": "thinking", "unlock": 17,
        "trains": "Thinking a few steps ahead before acting",
        "basis": "Tower of London-style planning problems",
    },
    "pattern_path": {
        "name": "Pattern Puzzles", "kid": "What comes next?", "skill": "reasoning", "domain": "flexibility",
        "icon": "bulb", "color": (240, 120, 170), "min_age": 5, "always_pass": False, "gate": True, "cat": "thinking",
        "unlock": 12,
        "trains": "Spotting patterns and rules",
        "basis": "Sequence and matrix completion (fluid reasoning)",
    },
    # --------------------------------------------------------------------------- QUESTS: speed
    "sorting_station": {
        "name": "Sorting Station", "kid": "Sort them fast - left or right?", "skill": "processing_speed",
        "domain": "speed", "icon": "bolt", "color": (250, 190, 60), "min_age": 5, "always_pass": True, "gate": True,
        "cat": "speed", "unlock": 19,
        "trains": "Deciding quickly and accurately",
        "basis": "Speeded categorisation (processing speed)",
    },
    # --------------------------------------------------------------------------- QUESTS: feelings
    "feelings": {
        "name": "Feelings Quest", "kid": "How do they feel?", "skill": "emotion", "domain": "emotional",
        "icon": "heart", "color": (255, 120, 170), "min_age": 5, "always_pass": True, "gate": True, "cat": "feelings",
        "unlock": 5,
        "trains": "Naming feelings and choosing calm ways to cope",
        "basis": "Emotion recognition and coping choices (social-emotional learning)",
    },
    "body_clues": {
        "name": "Body Clues", "kid": "What is your body telling you?", "skill": "coping", "domain": "emotional",
        "icon": "heart", "color": (240, 110, 120), "min_age": 5, "always_pass": True, "gate": True, "cat": "feelings",
        "unlock": 10,
        "trains": "Noticing how feelings show up in the body, and what helps",
        "basis": "Body awareness and coping plans (child CBT)",
    },
    "thought_detective": {
        "name": "Thought Detective", "kid": "Catch the worry thoughts!", "skill": "brave_thinking", "domain": "calm",
        "icon": "bulb", "color": (130, 120, 230), "min_age": 6, "always_pass": True, "gate": True, "cat": "feelings",
        "unlock": 16,
        "trains": "Telling worry thoughts from helpful thoughts, and finding a brave thought",
        "basis": "Cognitive restructuring for children (identify and replace unhelpful thoughts)",
    },
    "brave_steps": {
        "name": "Brave Steps", "kid": "Help a friend be brave, step by step!", "skill": "brave_thinking",
        "domain": "calm", "icon": "flag", "color": (90, 190, 200), "min_age": 5, "always_pass": True, "gate": True,
        "cat": "feelings", "unlock": 22,
        "trains": "Facing small worries one small step at a time",
        "basis": "Graded exposure ladder (child anxiety programmes)",
    },
    "friendship": {
        "name": "Friendship Choices", "kid": "What would a good friend do?", "skill": "social", "domain": "emotional",
        "icon": "user", "color": (250, 140, 110), "min_age": 5, "always_pass": True, "gate": True, "cat": "feelings",
        "unlock": 23,
        "trains": "Solving everyday social problems kindly",
        "basis": "Social problem solving and perspective taking",
    },
    # --------------------------------------------------------------------------- QUESTS: learning
    "culture_quest": {
        "name": "Explorer Quiz", "kid": "What do you know?", "skill": "knowledge", "domain": None, "icon": "globe",
        "color": (70, 150, 240), "min_age": 5, "always_pass": False, "gate": True, "cat": "explore", "unlock": 3,
        "trains": "Learning about the places your child visits",
        "basis": "Place-based learning with retrieval practice",
    },
    "math_trail": {
        "name": "Market Maths", "kid": "Count it up!", "skill": "math", "domain": None, "icon": "coin",
        "color": (240, 180, 40), "min_age": 6, "always_pass": False, "gate": True, "cat": "maths", "unlock": 13,
        "trains": "Number sense and money problems",
        "basis": "Adaptive arithmetic practice",
    },
}

CHECKIN_FAMILIES = ("lightning", "go_nogo", "memory_path", "spot_it", "switch_sort")

SKILLS = {
    "sustained_attention": "Staying focused", "selective_attention": "Spotting what matters",
    "tracking": "Following moving things", "focus_recovery": "Getting back on track",
    "inhibition": "Stop and think", "wm_spatial": "Remembering places", "wm_audiovisual": "Remembering sequences",
    "wm_updating": "Updating memory", "wm_verbal": "Remembering lists", "following_steps": "Following steps",
    "recall": "Remembering for longer", "flexibility": "Switching rules", "planning": "Planning ahead",
    "reasoning": "Spotting patterns", "processing_speed": "Quick thinking", "alertness": "Reaction speed",
    "emotion": "Understanding feelings", "coping": "Calming strategies", "brave_thinking": "Brave thinking",
    "social": "Friendship skills", "knowledge": "World knowledge", "math": "Maths",
}

# which fused profile domain informs each skill's starting level
SKILL_DOMAIN = {
    "sustained_attention": "attention", "selective_attention": "attention", "tracking": "attention",
    "focus_recovery": "attention", "inhibition": "inhibition", "wm_spatial": "memory", "wm_audiovisual": "memory",
    "wm_updating": "memory", "wm_verbal": "memory", "following_steps": "memory", "recall": "memory",
    "flexibility": "flexibility", "planning": "flexibility", "reasoning": "flexibility",
    "processing_speed": "speed", "alertness": "speed", "emotion": "emotional", "coping": "emotional",
    "social": "emotional", "brave_thinking": "calm", "knowledge": None, "math": None,
}

# plain-language names of the profile domains (parents)
DOMAIN_PLAIN = {
    "attention": "Focus", "inhibition": "Self-control", "memory": "Memory", "speed": "Speed",
    "flexibility": "Flexible thinking", "emotional": "Feelings", "calm": "Calm & confidence",
}

CATEGORY_LABEL = {"focus": "Focus", "control": "Self-control", "memory": "Memory", "thinking": "Thinking",
                  "speed": "Speed", "feelings": "Feelings", "explore": "World", "maths": "Maths"}


def families_for_age(age, gates_only=False):
    return [f for f, d in FAMILIES.items() if age >= d["min_age"] and (d.get("gate") or not gates_only)]


def quest_order():
    """Gate activities in their base discovery order."""
    q = [(d.get("unlock", 99), f) for f, d in FAMILIES.items() if d.get("gate")]
    return [f for _, f in sorted(q)]


def name(family):
    return FAMILIES.get(family, {}).get("name", family)
