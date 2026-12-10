# Cognitive design

This document covers how Cognitive Adventure follows the patented system architecture, what it
measures and trains, and why. It describes version 3 (the quest curriculum, Calm Island and the PDF
reports).

> **Status:** Cognitive Adventure is a practice and personalisation tool, **not** a medical device.
> The check-in is a screening and personalisation questionnaire, not a diagnostic test. The age norms
> in `ca/cognitive/instruments.py` are provisional developmental expectations from the literature.
> They must be calibrated with clinical data before any clinical use.

Technical terms (Elo, Apriori and so on) appear only in this document and in the code. Everything a
child or parent sees in the game and in the reports uses plain words.

---

## 1. Patent architecture in the code

| Patent layer | What it does in the game | Code |
|---|---|---|
| **Data acquisition** | Collects the check-in survey (parent and child), every activity trial (accuracy, response times, lapses), mood check-ins, calm breaks and platforming events. | `cognitive/acquisition.py` (`Telemetry`), `scenes/checkin.py`, `scenes/wellness.py`, `scenes/calm.py`, `scenes/play.py` |
| **Pre-processing** | Cleans response times (outliers), converts raw scores to age-normed z-scores and fuses the parent, child and task sources into one score per domain. | `cognitive/preprocessing.py` |
| **Data mining** | Runs Apriori association rules over fused records (gameplay + survey + mood) and builds summaries for the dashboard. | `cognitive/mining.py`, `analytics.py` |
| **Knowledge base** | Holds expert rules, each with a rationale, research evidence and a plain-language sentence, plus rules learned from *this* child's mined associations. | `cognitive/knowledge.py` |
| **Decision engine** | Builds the cognitive profile and classifies the child against strength-based prototypes. It also detects attention patterns (lapses, consistency, best time of day), maps emotional state, and infers actions from facts and rules. | `cognitive/decision.py`, `cognitive/engine.py` |
| **Recommendation engine** | Writes the personal plan (activity mix, session settings, growth areas), unlocks new activities in the right order and builds each stage's set of gate activities for this child. | `cognitive/recommendation.py` (`build_plan`, `StagePlanner`) |
| **Learner models (AI/ML)** | Elo ability per activity with a level staircase, a learning-progress weighting, an online logistic fatigue model and a soft prototype classifier. | `cognitive/learner.py`, `cognitive/engine.py`, `cognitive/decision.py` |
| **Feedback** | Sets the level and rule changes of every activity, suggests rests when fatigue risk is high, offers Calm Island, and feeds the parent and therapist dashboard and the PDF reports. | `scenes/play.py`, `scenes/therapist.py`, `insights.py`, `reports.py` |

All of this runs on the device. The cloud backup (optional, after parental consent) only stores a copy.

---

## 2. Explorer Check-in (first launch)

The check-in runs at first launch, or whenever a grown-up chooses *Dashboard → Plan → Redo check-in*. It
has four parts:

1. **Parent / caregiver.** Seven background items (age, diagnosis status, medication, sleep and so on)
   and 21 behaviour ratings on a 4-point scale (Never … Very often). The ratings cover the patent's
   survey properties:
   - attention span
   - level of anxiety
   - emotional stability
   - memory capacity

   They add impulse control, because attention and inhibition problems co-occur in childhood absence
   epilepsy (CAE). The wording is original and follows public screening constructs such as SCARED for
   anxiety, without copying any instrument.
2. **Explorer Camp.** Five short baseline tasks at a neutral level: Lightning Reflex (simple reaction
   time), Wake or Sleep (Go/No-Go), Memory Path (Corsi span), Spot It (visual search) and Switch Sort
   (DCCS). Raw results become age-normed z-scores.
3. **Child self-report.** Eight "how much is this like me?" items about feelings and coping (3-point scale).
4. **Analysis and reveal.** The sources are fused into domain scores, then classified into a
   strength-based explorer style. The child sees an Explorer Card with kid-friendly names; parents see a
   plain-language summary.

The five camp tasks are used **only** for the check-in. They never appear as gates in the adventure, so
the child does not meet the same baseline games again and again.

Every source is optional. With fewer sources the fusion simply relies on the ones present, and
gameplay evidence keeps refining the profile.

---

## 3. The quest curriculum (the gate activities)

Each gate in a city opens one activity. There are 23 gate families. 21 of them train a cognitive or
emotional skill; the other two are the Explorer Quiz and Market Maths. Every family has **10 levels**.
At set levels a **twist** changes the rules, and the game announces it with a "New rule!" banner before
the child plays.

### Focus (attention)

| Family | Name in game | Research basis | Twists |
|---|---|---|---|
| `lantern_watch` | Lantern Festival | Continuous performance test; AX version from level 4 | L4 tap gold only after blue; L7 orange lures |
| `fish_school` | Fish School | Child flanker task (ANT for children, Rueda et al. 2004) | L3 incongruent flankers; L6 spatial cue; L8 brief display |
| `shell_game` | Hide & Seek Shells | Multiple object tracking | L5 two pearls; L8 three pearls, double swaps |
| `find_friend` | Find My Friend | Conjunction visual search | L3 two features; L7 three features; L9 moving crowd |
| `fog_counter` | Count Through the Fog (6+) | Counting span with interruptions (attention recovery) | L3 fog interruption; L7 two interruptions; L9 two counts |

### Stop and think (inhibition)

| Family | Name in game | Research basis | Twists |
|---|---|---|---|
| `sun_moon` | Sun & Moon Swap | Day-Night Stroop (Gerstadt, Hong & Diamond 1994) | L4 reminder hides; L6 mixed rule by border colour; L8 faster |
| `signal_stop` | Signal Stop | Stop-signal task with adaptive stop delay | L4 more stop trials; L6 blue "keep going" distractor |
| `guide_says` | Guide Says | "Simon says" rule following | L4 colour commands; L6 "everything except"; L8 vanishing words |

### Memory

| Family | Name in game | Research basis | Twists |
|---|---|---|---|
| `backpack` | Pack the Backpack | Picture span with strategy coaching (rehearsal, chunking) | L5 serial order; L7 interference task; L9 "everything except food" |
| `little_chef` | Little Chef | Following multi-step instructions | L6 reverse order; L8 quantities |
| `postcard` | Postcard Memory | Delayed recall: learned at the start of the stage, recalled at the end | L8 recall in order |

### Thinking (flexibility, planning, reasoning)

| Family | Name in game | Research basis | Twists |
|---|---|---|---|
| `star_trails` | Star Trails | Trail making (A and B) | L3 alternate colours; L5 numbers and letters; L9 backwards |
| `rule_detective` | Rule Detective (7+) | Card sorting with a hidden, changing rule (Wisconsin-style) | L4 number dimension; L7 unannounced rule changes |
| `tower_planner` | Tower Planner | Tower of London-style planning | L5 four-move problems; L9 six-move problems |
| `pattern_path` | Pattern Puzzles | Sequence and matrix completion (fluid reasoning) | L4 growing patterns; L7 number rules; L8 grids |
| `sorting_station` | Sorting Station | Speeded categorisation (processing speed) | L5 the bin signs switch; L8 three bins |

### Feelings (emotional and calm skills)

| Family | Name in game | Research basis | Twists |
|---|---|---|---|
| `feelings` | Feelings Quest | Emotion recognition and coping choices (SEL) | graded stories |
| `body_clues` | Body Clues | Body awareness and coping plans (child CBT) | L4 similar body clues; L7 mixed feelings |
| `thought_detective` | Thought Detective (6+) | Cognitive restructuring for children | L4 brave replacement thoughts; L7 name the worry trick |
| `brave_steps` | Brave Steps | Graded exposure ladder (child anxiety programmes) | L4 four steps; L7 five steps and a reward |
| `friendship` | Friendship Choices | Social problem solving and perspective taking | L5 "how might they feel?" |

### Explore

| Family | Name in game | Notes |
|---|---|---|
| `culture_quest` | Explorer Quiz | About the city and country being visited. Many formats: city facts, greetings, landmarks and animals (with look-different picture choices), money, continents, odd-one-out and languages. Questions never repeat (the last 600 seen are remembered). |
| `math_trail` | Market Maths (6+) | Adaptive arithmetic with local money; the problem types mix by level band. |

Rules that apply to every activity:

- **Attention and feelings activities always count as passed.** Their purpose is measurement and
  practice, and a child should never be stopped by an attention task.
- **The other families have a pass mark,** with replays and second chances.
- **Lapses are never punished.** A lapse is a response time over max(2.5 s, 3 × the child's median),
  or a missed stimulus. It is recorded, and the child is welcomed back gently.

---

## 4. Personalisation

- **Unlocking in the right order.** A child starts with six activities and unlocks one more after every
  finished stage. The child's growth areas unlock first (the feelings activities first when the check-in
  flagged worries or emotional difficulty), so the curriculum follows the opening analysis.
- **Stage planner.** Each stage's gates are built from slots:
  1. *discovery* – a newly unlocked activity, shown with a "NEW!" tag on its gate;
  2. *growth* – an activity for one of the child's growth areas;
  3. *feelings* – when the plan asks for calm or coping practice;
  4. *Explorer Quiz* – about a third of stages, never twice in a row;
  5. *variety* – the rest.

  No activity repeats from the previous stage. Postcard Memory is always the last gate, because its
  pictures are shown at the start of the stage. The five check-in tasks are never used as gates.
- **Elo ability per activity.** After every activity its ability updates. Steps are large early on and
  shrink as evidence grows. The next level is chosen so the expected success matches the plan's target
  (about 75–85%, the desirable-difficulty zone).
- **Level staircase.** On top of the ability estimate, a result of 85% or more moves one level up, 60%
  or more holds, and less than 45% moves one level down. The child keeps climbing through the levels and
  their twists instead of staying on one level.
- **Knowledge-base rules.** Facts (profile, attention patterns, emotional state, today's mood) fire
  rules such as:
  - *higher anxiety:* no visible timers, calmer visuals, an easier success target, more feelings activities
  - *inhibition weak:* more stop-and-think activities

  Each rule has a rationale and evidence (therapist view) and a plain sentence (parent view).
- **Learned rules.** Apriori associations found in the child's own data (support, confidence and lift
  thresholds) become extra rules marked *learned*. Reports describe them in words: "When X: Y (7 out of
  10 times)".
- **Fatigue model.** An online logistic regression predicts the risk that the next activity contains
  a lapse. Its inputs are minutes in session, accuracy drop, response-time rise, tired or worried
  mood, and minutes since the last break. It is trained on the child's own lapses. When the risk
  reaches 0.75, it suggests a short gentle rest, at most once every 8 minutes.
- **Mood.** "Tired" or "worried" lowers difficulty by one step for the session and offers a calm
  breathing break first.
- **Organic missions.** Daily missions are only chosen if the child's age gives access to the
  activities that complete them. While a mission is unfinished, the planner offers those activities
  more often.
- **Quest Book.** Every activity the child has met appears in an album with a rank (Bronze, Silver,
  Gold, Diamond) and a preview of its next twist, which builds curiosity about the next level.

---

## 5. Calm Island (self-regulation)

Calm Island offers eight calm activities. None of them has a timer, a score or a wrong answer.

| Activity | What the child does | Why |
|---|---|---|
| Sand Garden | Rakes slow lines in sand around stones | Rhythmic, tactile focus (mindful drawing) |
| Mandala Colours | Colours a symmetrical mandala (mirror fill) | Calming, focused colouring |
| Star Harp | Touches stars to play pentatonic notes; lines join into constellations | Every note sounds consonant: music without failure |
| Koi Pond | Feeds slow koi fish; ripples spread where they tap | Slow visual tracking and calm attention |
| Cloud Shapes | Taps a cloud and watches it turn into an animal or object | Imagination; slow drifting motion |
| Happy Jar | Saves up to three happy thoughts a day as stars in a jar | Gratitude practice |
| Gentle Breathing | Breathes with a slowly opening lotus, 4 s in and 4 s out | Paced, normal-depth breathing |
| Squeeze & Relax | Tenses and relaxes hands, shoulders, face and toes | Child-friendly progressive muscle relaxation |

Spending at least 35 seconds in an activity (or finishing breathing, squeeze & relax or a Happy Jar
thought) counts as a calm break: it is logged for the engine, resets the fatigue model's
time-since-break and counts towards the calm missions and badge.

---

## 6. Safety rules (children with epilepsy)

- **No flashing or strobing.** Nothing flickers faster than 3 Hz, there are no saturated red flashes and
  no high-contrast patterns (WCAG 2.3.1). Weather particles and ambient motion are slow, and *Reduce
  motion* turns them off. Calm Island motion is slow by design.
- **Breathing is gentle and normal-depth.** Over-breathing (hyperventilation) provokes absence seizures
  and is used to trigger them during EEG recordings. The breaks therefore say "soft, normal breaths, not
  big ones" at a slow 4 s in / 4 s out pace. The lotus only opens a little, so it never models deep
  breathing.
- **Falls are safe.** Set pieces start and end on solid ground, land rides have a safe road below, and
  gusts only push back toward solid ground. Respawn points sit at the start of each set piece.
  `tools/reach_check.py` proves that every jump in 1,488 generated stages is within the safe jump
  envelope, and checks the geometry of every UP / DOWN piece: both ends of each ladder, crawl-tunnel
  clearance (a crouching explorer fits, a standing one cannot), the swim passage under each rock wall,
  bank heights a jump out of the water can clear, and plank steps a jump can reach. Pools are calm
  swimming water: nobody can drown, and the water is see-through.
- **Calm audio.** Music is consonant, and all seven continent themes are loudness-matched and gently
  low-passed. There are no harsh buzzers: a wrong answer is a soft "bwomp". The harp, chime and pop
  sounds are pentatonic and quiet.
- **Breaks.** There are break reminders, calm breaks after four tricky moments in a row, and
  fatigue-based rests.

---

## 7. Movement, controls and stage styles

The explorer can run, jump (UP), climb ladders and vines (UP / DOWN), crawl through low tunnels (hold
DOWN), drop through thin planks (DOWN) and swim or dive (UP / DOWN). Phones show four arrow buttons:
LEFT / RIGHT under the left thumb and UP / DOWN under the right thumb. Each stage has one of five styles
(Run & jump, Ladder climb, Cave crawl, Lagoon swim, Sky steps), chosen so that consecutive stages differ;
the very first stage is a gentle Run & jump stage with a single crawl tunnel. All physics run at a fixed
60 Hz step with the constants in `ca/level.py` (jump apex ~120 px, flat jump ~198 px, crouch 24 px,
tunnel 32 px, a jump out of water ~93 px).

## 8. Readability and graphics

- The game view is zoomed on phones (Settings → Screen → Game view size; *Auto* is 1.45× on touch
  screens), so the world, the player and the coins are large without holding the phone close.
- Text never renders below 19 px on the 1280×720 stage, and the main buttons are about 70–80 px tall.
- Shapes are drawn anti-aliased: rounded panels and buttons, icons, coins, the avatar and particles are
  supersampled or use smooth primitives, so nothing looks pixelated when the stage is scaled up.

---

## 9. Data, reports and privacy

- Everything is saved on the device first. Each child has their own profile and save, and a parent PIN
  protects the adult areas.
- **Reports are PDF files.** The parent report (about 4 pages) uses plain words: at a glance, skill
  stars, progress charts, what the game is doing and ideas for home. The therapist report (about 8 pages)
  adds the check-in details, measures per activity, pauses, mood, patterns, the plan with its reasons, a
  session log and how each activity works. A CSV export with one row per stage remains available for
  researchers.
- The cloud backup is optional. It needs:
  - a parent's Google sign-in
  - an explicit consent record before any upload (Indian DPDP Act 2023: verifiable parental consent for
    children's data)
  - per-family access only, enforced by `firestore.rules`

  Erasure ("Delete cloud data") removes every cloud copy and withdraws consent. Other devices notice and
  stop syncing. See `SETUP_CLOUD.md`.

---

## 10. Known limitations / next research steps

1. Age norms are provisional. Calibrate them with a clinical sample, including typically developing
   controls.
2. Validate the questionnaire's internal consistency and its agreement with established instruments
   in a pilot study.
3. The fatigue model starts from expert priors and personalises with use. Evaluate its calibration
   against clinician-observed absences or EEG in a supervised study.
4. Apriori needs at least 5 varied sessions before rules appear, so early plans rely on expert rules.
5. The level and twist structure of the quest activities is based on the cited paradigms but has not yet
   been validated as a training programme. A pilot should measure transfer to the check-in measures.

---

## References

The knowledge base and instruments cite the works below. Check each against the original source
before any publication. In particular, confirm the full details of the 2019 meta-analysis cited as
"Cerminara et al.".

- Masur D. et al. (2013). Pretreatment cognitive deficits and treatment effects on attention in
  childhood absence epilepsy. *Neurology*.
- Cerminara C. et al. (2019). Meta-analysis cited in `knowledge.py`; full reference to be confirmed.
- Caplan R. et al. (2005). Depression and anxiety disorders in pediatric epilepsy. *Epilepsia*.
- Vega C. et al. (2011). Symptoms of anxiety and depression in childhood absence epilepsy. *Epilepsia*.
- Zelazo P. D. (2006). The Dimensional Change Card Sort (DCCS): a method of assessing executive
  function in children. *Nature Protocols*.
- Farrell Pagulayan K. et al. (2006). Developmental normative data for the Corsi Block-Tapping task.
  *Journal of Clinical and Experimental Neuropsychology*.
- Rueda M. R. et al. (2004). Development of attentional networks in childhood. *Neuropsychologia*.
- Gerstadt C. L., Hong Y. J., Diamond A. (1994). The relationship between cognition and action:
  performance of children 3½–7 years old on a Stroop-like day-night test. *Cognition*.
- Clement B., Roy D., Oudeyer P.-Y., Lopes M. (2015). Multi-armed bandits for intelligent tutoring
  systems. *Journal of Educational Data Mining*.
- Klinkenberg S., Straatemeier M., van der Maas H. (2011). Computer adaptive practice of maths ability
  using a new item response model for on the fly ability and difficulty estimation. *Computers &
  Education* (Math Garden / Elo).
- W3C WCAG 2.x, Success Criterion 2.3.1, Three Flashes or Below Threshold.
