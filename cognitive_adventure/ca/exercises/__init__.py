"""Research-based activities: gate quests, City Guardian parts and the Explorer Check-in tasks."""
from .base import Ctx, Exercise, Choice, ChoiceExercise, stamp, speech_bubble
from .attention import FocusWatch, GoNoGo, SpotIt, QuickMatch, Lightning
from .memory import MemoryPath, SoundSequence, NBack
from .executive import SwitchSort
from .feelings import FeelingsQuest, draw_face, EMOTIONS
from .knowledge import CultureQuest, MathTrail
from .quests_attention import LanternWatch, FishSchool, ShellGame, FindFriend, FogCounter
from .quests_control import SunMoon, SignalStop, GuideSays
from .quests_memory import Backpack, LittleChef, PostcardRecall
from .quests_thinking import StarTrails, RuleDetective, TowerPlanner, PatternPuzzles, SortingStation
from .quests_feelings import BodyClues, ThoughtDetective, BraveSteps, Friendship

CLASSES = {
    # check-in tasks (and retired gate games, kept for older saves)
    "focus_watch": FocusWatch, "go_nogo": GoNoGo, "spot_it": SpotIt, "quick_match": QuickMatch,
    "lightning": Lightning, "memory_path": MemoryPath, "sound_sequence": SoundSequence, "n_back": NBack,
    "switch_sort": SwitchSort,
    # quests
    "feelings": FeelingsQuest, "culture_quest": CultureQuest, "math_trail": MathTrail,
    "lantern_watch": LanternWatch, "fish_school": FishSchool, "shell_game": ShellGame, "find_friend": FindFriend,
    "fog_counter": FogCounter, "sun_moon": SunMoon, "signal_stop": SignalStop, "guide_says": GuideSays,
    "backpack": Backpack, "little_chef": LittleChef, "postcard": PostcardRecall,
    "star_trails": StarTrails, "rule_detective": RuleDetective, "tower_planner": TowerPlanner,
    "pattern_path": PatternPuzzles, "sorting_station": SortingStation,
    "body_clues": BodyClues, "thought_detective": ThoughtDetective, "brave_steps": BraveSteps, "friendship": Friendship,
}


def make(app, spec, mode="game", ctx=None, rng=None):
    cls = CLASSES.get(spec.get("family"), CultureQuest)
    return cls(app, spec, mode, ctx, rng)
