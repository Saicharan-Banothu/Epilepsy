"""COGNITIVE KNOWLEDGE BASE - expert rules + rules learned from the child's own data.

Facts are strings such as "attention:low", "lapses:frequent", "mood:tired".
A rule fires when ALL its conditions are present ("a|b" means a OR b). Actions:
  weights  : added to the exercise-family weights of the training plan
  session  : session pacing / presentation parameters
  flags    : behaviour switches used by the game
Every rule carries a plain-language rationale and its evidence (shown to adults).
"""

EXPERT_RULES = [
    {"id": "K1", "if": ["attention:low"],
     "weights": {"lantern_watch": 0.5, "fish_school": 0.35, "shell_game": 0.3, "fog_counter": 0.35, "find_friend": 0.2},
     "session": {"stage_length": 0.85, "break_minutes": 12},
     "plain": "Focus activities come up more often, in shorter stages with regular breaks.",
     "why": "Sustained and selective attention are the most affected skills in childhood absence epilepsy, so focus training gets priority, in short stages with regular breaks.",
     "evidence": "Masur et al. 2013 (Neurology); Cerminara et al. 2019 meta-analysis"},
    {"id": "K2", "if": ["attention:low", "lapses:frequent|spells:many"],
     "session": {"stage_length": 0.7, "break_minutes": 10}, "flags": ["reinstruct_on_lapse"],
     "weights": {"fog_counter": 0.3},
     "plain": "Stages are shorter, instructions repeat after a pause, and missed answers never count against your child.",
     "why": "Frequent attention lapses: stages are shortened, instructions are repeated after a lapse, missed responses are never punished, and 'getting back on track' after an interruption is practised.",
     "evidence": "Response-time variability and lapses as attention markers in childhood epilepsy"},
    {"id": "K3", "if": ["inhibition:low"],
     "weights": {"sun_moon": 0.5, "signal_stop": 0.5, "guide_says": 0.4}, "flags": ["wait_cues"],
     "plain": "More 'stop and think' games: Sun & Moon Swap, Signal Stop and Guide Says.",
     "why": "Impulsive responding: Stroop-like, stop-signal and rule-following games build response inhibition.",
     "evidence": "Inhibitory-control training in children (Diamond & Lee 2011)"},
    {"id": "K4", "if": ["memory:low"],
     "weights": {"backpack": 0.5, "little_chef": 0.5, "postcard": 0.35}, "flags": ["dual_coding", "chunking_hints"],
     "plain": "More memory games, with memory tricks such as grouping things and saying them again in your head.",
     "why": "Working-memory practice with pictures and spoken words together, plus strategy coaching (rehearsal, chunking).",
     "evidence": "Attention -> memory -> executive function pathway in CAE (Masur et al. 2013); memory strategy training in children"},
    {"id": "K5", "if": ["calm:low"],
     "weights": {"thought_detective": 0.4, "brave_steps": 0.4, "body_clues": 0.3, "feelings": 0.2},
     "session": {"no_timers": True, "calm_visuals": True, "target_success": 0.82},
     "flags": ["relaxation_first", "gentle_feedback"],
     "plain": "Calmer play: no visible timers, gentler feedback, easier success, and activities about brave thinking and calming down.",
     "why": "Higher anxiety: no visible timers, calm visuals, a higher success rate, and relaxation-oriented, CBT-based activities (as the patent describes).",
     "evidence": "Elevated anxiety in CAE (Caplan et al. 2005; Vega et al. 2011)"},
    {"id": "K6", "if": ["emotional:low"],
     "weights": {"feelings": 0.4, "body_clues": 0.4, "friendship": 0.3}, "flags": ["coping_prompts"],
     "plain": "Activities about naming feelings, noticing body clues and choosing calm ways to cope.",
     "why": "Emotional-regulation practice: recognising feelings, body awareness and helpful coping choices.",
     "evidence": "Social-emotional learning; depression/anxiety comorbidity in epilepsy"},
    {"id": "K7", "if": ["speed:low"],
     "weights": {"sorting_station": 0.3, "star_trails": 0.2}, "session": {"relaxed_speed": True, "extra_time": 1.4},
     "plain": "More time for every task, relaxed platform speed, and gentle speed practice.",
     "why": "Slower processing speed: more time per item and relaxed platform speed, with gentle speed practice.",
     "evidence": "Processing speed differences in childhood epilepsy"},
    {"id": "K8", "if": ["flexibility:low"],
     "weights": {"star_trails": 0.4, "rule_detective": 0.4, "sun_moon": 0.2},
     "plain": "Games that practise switching between rules and changing plans.",
     "why": "Rule-switching and set-shifting practice for cognitive flexibility.",
     "evidence": "Trail-making / card-sorting paradigms; executive function findings in absence epilepsy"},
    {"id": "K9", "if": ["reading:emergent|reading:with_help"],
     "session": {"read_aloud": True}, "flags": ["picture_items"],
     "plain": "Questions are read aloud and picture answers are used where possible.",
     "why": "Questions are read aloud and picture answers are preferred because the child is still learning to read.",
     "evidence": "Accessibility"},
    {"id": "K10", "if": ["photosensitive:yes|photosensitive:unknown"],
     "session": {"reduce_motion": True},
     "plain": "Extra-calm visuals with reduced motion (the game never flashes).",
     "why": "Possible photosensitivity: reduced motion and extra-calm visuals are switched on (the game never flashes).",
     "evidence": "WCAG 2.3.1 / photosensitive epilepsy guidance"},
    {"id": "K11", "if": ["sleep:poor"],
     "session": {"stage_length": 0.85, "break_minutes": 12},
     "plain": "Shorter sessions with breaks, because tiredness makes focusing harder.",
     "why": "Poor sleep reduces attention and can lower the seizure threshold: shorter sessions with breaks.",
     "evidence": "Sleep deprivation and attention/seizure risk"},
    {"id": "K12", "if": ["mood:tired|mood:worried"],
     "session": {"difficulty_offset": -1, "stage_length": 0.85}, "flags": ["calm_start"],
     "plain": "Today's activities are a little easier, with a calm start.",
     "why": "Tired or worried today: activities are made a little easier and a calm start is offered.",
     "evidence": "Mood-performance mapping (patent: emotion & anxiety mapping)"},
    {"id": "K13", "if": ["profile:strong"],
     "weights": {"rule_detective": 0.3, "tower_planner": 0.3, "pattern_path": 0.3, "math_trail": 0.2},
     "plain": "Extra challenge with puzzles and planning games.",
     "why": "Strong skills: extra challenge on planning, reasoning and flexibility keeps the game engaging.",
     "evidence": "Desirable difficulty / flow"},
    {"id": "K14", "if": ["spells:many|spells:some"],
     "session": {"break_minutes": 10}, "flags": ["share_with_neurologist"],
     "plain": "Staring spells were reported - please share the 'pauses' chart in the report with your child's doctor.",
     "why": "Frequent staring spells were reported: share the game's lapse trend with the child's neurologist.",
     "evidence": "Clinical follow-up recommendation (Masur et al. 2013)"},
    {"id": "K15", "if": ["fatigue:high"],
     "flags": ["suggest_break"],
     "plain": "A calm break is offered when your child seems to be getting tired.",
     "why": "The fatigue model predicts a high chance of an attention lapse: a calm break is suggested.",
     "evidence": "Personalised online model"},
]

# consequent of a mined pattern -> action template
LEARNED_TEMPLATES = {
    "Attention lapses": {"session": {"stage_length": 0.8, "break_minutes": 10}, "flags": ["reinstruct_on_lapse"]},
    "Accuracy: low": {"session": {"difficulty_offset": -1}},
    "Memory: weak": {"weights": {"backpack": 0.3, "little_chef": 0.3}},
    "Focus task: low": {"weights": {"lantern_watch": 0.3, "fish_school": 0.2}},
    "Needed calm break": {"flags": ["calm_start"], "session": {"break_minutes": 10}},
    "Impulsive taps": {"weights": {"signal_stop": 0.3, "sun_moon": 0.2}},
    "Reaction: slow": {"session": {"extra_time": 1.3}},
}
# plain words for the items of a mined pattern (parents never see the mining vocabulary)
PLAIN_ITEM = {
    "Mood: tired": "feeling tired", "Mood: worried": "feeling worried", "Mood: happy": "feeling happy",
    "Time: morning": "playing in the morning", "Time: afternoon": "playing in the afternoon",
    "Time: evening": "playing in the evening", "Sleep: often poor": "poor sleep",
    "Survey: high anxiety": "worries", "Survey: short attention span": "a short attention span",
    "Survey: low memory capacity": "memory difficulties", "Survey: low emotional stability": "changeable moods",
    "Survey: impulsive": "acting quickly", "Falls: frequent": "many falls in the game", "Response: slow": "slow answers",
    "Attention lapses": "more 'pauses'", "Accuracy: low": "more mistakes", "Memory: weak": "harder memory games",
    "Focus task: low": "harder focus games", "Needed calm break": "needing a calm break",
    "Impulsive taps": "quick, early taps", "Reaction: slow": "slower reactions",
    "No lapses": "no 'pauses'", "Accuracy: high": "high scores", "Response: fast": "quick answers",
    "Memory: strong": "strong memory games", "Reaction: fast": "fast reactions", "Impulsive starts": "early taps",
}
ITEM_TO_FACT = {
    "Mood: tired": "mood:tired", "Mood: worried": "mood:worried", "Mood: happy": "mood:happy",
    "Time: morning": "time:morning", "Time: afternoon": "time:afternoon", "Time: evening": "time:evening",
    "Sleep: often poor": "sleep:poor", "Survey: high anxiety": "calm:low", "Survey: short attention span": "attention:low",
    "Survey: low memory capacity": "memory:low", "Survey: low emotional stability": "emotional:low",
    "Survey: impulsive": "inhibition:low", "Falls: frequent": "falls:frequent", "Response: slow": "response:slow",
}


def plain_pattern(ante, cons, confidence=None):
    """'When playing in the evening, harder focus games followed (7 of 10 times).'"""
    a = " and ".join(PLAIN_ITEM.get(x, x.split(": ")[-1].lower()) for x in ante)
    c = " and ".join(PLAIN_ITEM.get(x, x.split(": ")[-1].lower()) for x in cons)
    s = f"When {a}: {c}"
    if confidence is not None:
        s += f" ({int(round(confidence * 10))} out of 10 times)"
    return s + "."


def learn_rules(mined):
    """Turn reliable mined association rules into knowledge-base rules."""
    learned = []
    for r in mined:
        if r["confidence"] < 0.7 or r["lift"] < 1.2 or r.get("count", 0) < 3:
            continue
        cons = [c for c in r["cons"] if c in LEARNED_TEMPLATES]
        conds = [ITEM_TO_FACT[a] for a in r["ante"] if a in ITEM_TO_FACT]
        if not cons or not conds or len(conds) != len(r["ante"]):
            continue
        act = LEARNED_TEMPLATES[cons[0]]
        learned.append({"id": "L:" + "+".join(r["ante"]) + ">" + cons[0], "if": conds, **act,
                        "plain": "Learned from your child's own play: " + plain_pattern(r["ante"], [cons[0]], r["confidence"]),
                        "why": f"Learned from this child's data: when {' + '.join(r['ante'])}, "
                               f"'{cons[0]}' followed {int(r['confidence'] * 100)}% of the time (lift {r['lift']}).",
                        "evidence": "Association rule mined from this child's sessions", "learned": True})
    return learned[:6]


def _holds(cond, facts):
    return any(c in facts for c in cond.split("|"))


def infer(facts, rules):
    """Forward-chaining over the rules. Returns (actions, fired_rules)."""
    weights, session, flags, fired = {}, {}, set(), []
    for r in rules:
        if all(_holds(c, facts) for c in r["if"]):
            fired.append(r)
            for f, w in r.get("weights", {}).items():
                weights[f] = weights.get(f, 0.0) + w
            for k, v in r.get("session", {}).items():
                if k in ("stage_length", "extra_time", "target_success", "break_minutes"):
                    # most protective value wins
                    if k == "stage_length" or k == "break_minutes":
                        session[k] = min(session.get(k, v), v)
                    else:
                        session[k] = max(session.get(k, v), v)
                elif k == "difficulty_offset":
                    session[k] = min(session.get(k, 0), v)
                else:
                    session[k] = v
            flags.update(r.get("flags", []))
    return {"weights": weights, "session": session, "flags": sorted(flags)}, fired
