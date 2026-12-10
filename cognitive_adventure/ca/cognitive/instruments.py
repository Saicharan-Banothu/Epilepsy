"""Assessment instruments: caregiver questionnaire, child self-report, baseline tasks, age norms.

Design notes (see docs/COGNITIVE_DESIGN.md for references)
-----------------------------------------------------------
* The four survey properties come straight from the patent (Fig. 2): Attention Span, Level of
  Anxiety, Emotional Stability/Balance and Memory Capacity. Impulse control is added because
  attention and inhibition problems co-occur in childhood absence epilepsy (CAE).
* Items are ORIGINAL wording written for this game. They cover the same constructs as public
  screening tools (e.g. SCARED for anxiety) but are not copies of any copyrighted instrument.
* This is a screening/personalisation questionnaire, NOT a diagnostic test.
* Age norms for the baseline tasks are approximate developmental expectations compiled from the
  literature (Corsi span: Farrell Pagulayan et al. 2006; Go/No-Go development; RT development).
  They are PROVISIONAL and must be calibrated with clinical data before any clinical use.
"""

DOMAIN_NAMES = {
    "attention": "Attention span",
    "impulsivity": "Impulse control",
    "memory": "Memory capacity",
    "anxiety": "Anxiety level",
    "emotional": "Emotional stability",
}

PARENT_SCALE = ["Never", "Sometimes", "Often", "Very often"]          # scored 0..3
CHILD_SCALE = ["Not like me", "A bit like me", "A lot like me"]        # scored 0..2

# ---------------------------------------------------------------------------- caregiver: background
PARENT_INFO = [
    {"id": "age", "kind": "age", "text": "How old is your child?", "min": 5, "max": 15},
    {"id": "reading", "kind": "choice", "text": "How does your child read?",
     "options": [("independent", "Reads on their own"), ("with_help", "Reads with some help"), ("emergent", "Not reading yet")]},
    {"id": "diagnosis", "kind": "choice", "text": "Which best describes your child's diagnosis?",
     "options": [("cae", "Absence epilepsy"), ("other", "Another type of epilepsy"), ("unsure", "Not sure / being assessed")]},
    {"id": "photosensitive", "kind": "choice", "text": "Has a doctor said your child is sensitive to flashing lights?",
     "options": [("yes", "Yes"), ("no", "No"), ("unknown", "Not sure")]},
    {"id": "spells", "kind": "choice", "text": "On a typical day, how many staring spells or 'blank moments' do you notice?",
     "options": [("none", "None noticed"), ("few", "1 to 5"), ("some", "6 to 20"), ("many", "More than 20"), ("unknown", "Not sure")]},
    {"id": "sleep", "kind": "choice", "text": "How does your child usually sleep?",
     "options": [("good", "Usually well"), ("mixed", "Sometimes poorly"), ("poor", "Often poorly")]},
    {"id": "school_support", "kind": "choice", "text": "Does your child get extra learning support at school?",
     "options": [("yes", "Yes"), ("no", "No")]},
]

# ---------------------------------------------------------------------------- caregiver: ratings
# reverse=True: "Never" is the concern end (positive statements)
PARENT_ITEMS = [
    {"id": "A1", "domain": "attention", "text": "Finds it hard to stay focused on homework or games for more than a few minutes"},
    {"id": "A2", "domain": "attention", "text": "Seems not to hear when spoken to directly"},
    {"id": "A3", "domain": "attention", "text": "Starts tasks but loses track before finishing"},
    {"id": "A4", "domain": "attention", "text": "Is easily pulled away by noises or things happening nearby"},
    {"id": "A5", "domain": "attention", "text": "Has short 'blank' or staring moments during activities"},
    {"id": "I1", "domain": "impulsivity", "text": "Acts or answers before thinking"},
    {"id": "I2", "domain": "impulsivity", "text": "Finds it hard to wait for their turn"},
    {"id": "I3", "domain": "impulsivity", "text": "Fidgets or finds it hard to stay seated"},
    {"id": "M1", "domain": "memory", "text": "Forgets instructions that have two or three steps"},
    {"id": "M2", "domain": "memory", "text": "Forgets what they were about to do"},
    {"id": "M3", "domain": "memory", "text": "Has trouble remembering something learned earlier the same day"},
    {"id": "M4", "domain": "memory", "text": "Remembers details of stories and events well", "reverse": True},
    {"id": "X1", "domain": "anxiety", "text": "Worries about things before they happen"},
    {"id": "X2", "domain": "anxiety", "text": "Gets nervous about trying new things"},
    {"id": "X3", "domain": "anxiety", "text": "Gets tummy aches or headaches when worried"},
    {"id": "X4", "domain": "anxiety", "text": "Is very afraid of making mistakes"},
    {"id": "X5", "domain": "anxiety", "text": "Worries about having a seizure or about being different from other children"},
    {"id": "E1", "domain": "emotional", "text": "Mood changes quickly during the day"},
    {"id": "E2", "domain": "emotional", "text": "Gets very upset over small problems"},
    {"id": "E3", "domain": "emotional", "text": "Calms down soon after being upset", "reverse": True},
    {"id": "E4", "domain": "emotional", "text": "Gives up quickly when something is difficult"},
]

# ---------------------------------------------------------------------------- child self-report
# Pictorial 3-point scale, read aloud. Children aged ~7+ can self-report reliably with pictorial
# formats; for younger children the caregiver report carries more weight in data fusion.
CHILD_ITEMS = [
    {"id": "C1", "domain": "anxiety", "text": "I feel calm most of the time", "reverse": True},
    {"id": "C2", "domain": "anxiety", "text": "I worry about lots of things"},
    {"id": "C3", "domain": "emotional", "text": "When I get upset, I can calm myself down", "reverse": True},
    {"id": "C4", "domain": "emotional", "text": "Little things make me cross or sad"},
    {"id": "C5", "domain": "attention", "text": "I can keep my mind on a game until it is finished", "reverse": True},
    {"id": "C6", "domain": "memory", "text": "I forget what I was doing"},
    {"id": "C7", "domain": "anxiety", "text": "I like trying new things", "reverse": True},
    {"id": "C8", "domain": "energy", "text": "I feel tired a lot"},
]

# ---------------------------------------------------------------------------- baseline tasks
BASELINE_TASKS = [
    {"id": "lightning", "name": "Lightning Reflex", "measures": "processing speed & alertness", "min_age": 5},
    {"id": "star_watch", "name": "Star Watch", "measures": "sustained attention & impulse control", "min_age": 5},
    {"id": "memory_path", "name": "Memory Path", "measures": "visual-spatial working memory", "min_age": 5},
    {"id": "spot_it", "name": "Spot It", "measures": "selective attention", "min_age": 5},
    {"id": "switch_sort", "name": "Switch Sort", "measures": "cognitive flexibility", "min_age": 6},
]

# ---------------------------------------------------------------------------- provisional age norms
# value: {age: (mean, sd)} - linear interpolation between anchor ages
NORMS = {
    "simple_rt_ms": {5: (690, 160), 6: (620, 140), 8: (510, 115), 10: (440, 95), 12: (390, 85), 14: (350, 75), 16: (330, 70)},
    "gng_omission": {5: (0.13, 0.08), 6: (0.10, 0.07), 8: (0.06, 0.05), 10: (0.04, 0.04), 12: (0.03, 0.03), 14: (0.02, 0.03), 16: (0.02, 0.03)},
    "gng_commission": {5: (0.36, 0.15), 6: (0.32, 0.14), 8: (0.24, 0.12), 10: (0.18, 0.10), 12: (0.14, 0.09), 14: (0.11, 0.08), 16: (0.10, 0.08)},
    "rt_cv": {5: (0.35, 0.08), 6: (0.33, 0.08), 8: (0.29, 0.07), 10: (0.26, 0.07), 12: (0.23, 0.06), 14: (0.21, 0.06), 16: (0.20, 0.06)},
    "corsi_span": {5: (3.8, 1.0), 6: (4.2, 1.0), 8: (5.0, 1.0), 10: (5.6, 1.0), 12: (6.3, 1.0), 14: (6.9, 1.0), 16: (7.0, 1.0)},
    "search_s_per_item": {5: (0.70, 0.20), 6: (0.60, 0.18), 8: (0.48, 0.14), 10: (0.40, 0.12), 12: (0.34, 0.10), 14: (0.30, 0.09), 16: (0.28, 0.08)},
    "dccs_mixed_acc": {5: (0.70, 0.16), 6: (0.76, 0.14), 8: (0.85, 0.10), 10: (0.90, 0.08), 12: (0.93, 0.06), 14: (0.95, 0.05), 16: (0.95, 0.05)},
}


def norm(name, age):
    """(mean, sd) for a measure at a (possibly fractional) age, linearly interpolated."""
    table = NORMS[name]
    ages = sorted(table)
    age = max(ages[0], min(ages[-1], age))
    for a0, a1 in zip(ages, ages[1:]):
        if a0 <= age <= a1:
            t = (age - a0) / (a1 - a0)
            m0, s0 = table[a0]
            m1, s1 = table[a1]
            return m0 + (m1 - m0) * t, s0 + (s1 - s0) * t
    return table[ages[-1]]
