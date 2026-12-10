# Cognitive Adventure 🎮🧠

**Cognitive Adventure** is a 2D platformer and cognitive-training game for children with absence epilepsy
(ages about 5–13). Children travel the world: 7 continents, 31 countries and 93 cities, each with its own
scene, music and something special to do there. Gates along the way open with short, research-based
quest activities that grow harder level by level. A first-launch **Explorer Check-in** and an on-device
AI engine tailor every stage to the individual child, following the patented system architecture
(acquisition → pre-processing → mining → knowledge base → decision → recommendation → feedback).

It runs as a **desktop app** (Windows/macOS/Linux), in a **web browser**, and on **Android phones**
(as an installable, fully offline APK, or in the phone's browser). All of them use the same Python code.

> A practice and personalisation tool, **not** a medical device.

---

## Play it

| Where | How |
|---|---|
| **Desktop** | `.venv\Scripts\python.exe cognitive_adventure\main.py` |
| **Web (this PC)** | `build_web.bat`, then `.venv\Scripts\python.exe serve_web.py`, and open http://localhost:8000 |
| **Android app (APK)** | `.venv\Scripts\python.exe tools\build_apk.py` builds `dist\CognitiveAdventure-<version>.apk`: a fully offline, installable app. See [ANDROID.md](ANDROID.md) for installing on phones. |
| **Android phone browser (testing)** | Same as Web. On the phone (same Wi-Fi) open the **Phone** address that `serve_web.py` prints, tap to start, and hold the phone sideways. If it cannot connect, allow Python through Windows Firewall (Private networks). |

**First-time setup:**

1. `python -m venv .venv`
2. `.venv\Scripts\python.exe -m pip install -r requirements.txt`

The first web load downloads the Python runtime (~10 MB) from the pygbag CDN.

**Controls**
- **Desktop:** ← → or A / D to walk; ↑ / W / Space to jump, climb up and swim up; ↓ / S to crawl, climb
  down, drop through thin planks and dive; Esc to pause; 1–4 to answer.
- **Phones:** four on-screen arrow buttons: ◀ ▶ on the left, **UP** and **DOWN** on the right. Button
  size and a left-handed layout (UP / DOWN on the left) are in Settings.
- **Grown-ups area:** the default PIN is `1234`. The dashboard reminds you to change it
  (*Dashboard → Account → Change PIN*).

---

## What's inside

**Built for each child (the patent's analytical engine, `ca/cognitive/`)**
- **Explorer Check-in.** Runs at first launch and can be retaken from the dashboard. It has three
  parts:
  - a parent/caregiver questionnaire: 7 background items and 21 ratings covering attention, impulse
    control, memory, anxiety and emotional stability
  - five short baseline games
  - a child "how much is this like me?" self-report

  The results are fused into a cognitive profile with a strength-based learner type.
- **Learner models:**
  - Elo ability per activity plus a level staircase, which sets each activity's level 1–10
  - unlocking and stage planning: a new activity after every stage, growth areas first, no repeats
    from the previous stage
  - knowledge-base rules with research evidence, plus Apriori rules learned from the child's own data
  - an online fatigue model that suggests rests before tiredness turns into absences
- **23 quest activities in five groups**, each based on a research paradigm, each with 10 levels and
  announced rule changes ("twists") at higher levels:
  - **Focus:** Lantern Festival (CPT / AX-CPT), Fish School (child flanker), Hide & Seek Shells
    (object tracking), Find My Friend (conjunction search), Count Through the Fog (attention recovery)
  - **Stop and think:** Sun & Moon Swap (Day-Night Stroop), Signal Stop (stop-signal), Guide Says
  - **Memory:** Pack the Backpack (span with memory tricks), Little Chef (multi-step instructions),
    Postcard Memory (delayed recall across the stage)
  - **Thinking:** Star Trails (trail making), Rule Detective (card sorting), Tower Planner (Tower of
    London), Pattern Puzzles (reasoning), Sorting Station (processing speed)
  - **Feelings:** Feelings Quest, Body Clues, Thought Detective, Brave Steps, Friendship Choices
  - plus the Explorer Quiz (no repeated questions) and Market Maths
- The five check-in games are used only for the check-in, never as gates.
- **Quest Book:** an album of every activity met, with Bronze to Diamond ranks and a peek at the next
  twist.
- **Parent and therapist dashboard** in plain words: Summary, Progress, Skills, Plan, Patterns,
  Check-in, Reports and Account. **Reports download as PDF files** (a parent report and a fuller
  therapist report); a CSV is kept for researchers.

**A world to explore**
- **Five stage styles,** so consecutive stages play differently: *Run & jump*, *Ladder climb* (ladders
  up tall walls, jump-through planks, trapdoor shafts), *Cave crawl* (low tunnels you crawl through),
  *Lagoon swim* (pools with rock walls to dive under) and *Sky steps* (cloud planks). Signposts show
  which button a place needs, and a tip card explains each new move until the child has done it twice.
- **An illustrated world map** with every city at its real coordinates and the travel route.
  Countries appear as postcards in their flag colours with landmark stamps; each city card shows its
  own scene.
- **A scene per city:** sky and time of day, weather, landmarks and skyline, water, and a welcome
  postcard from a local guide.
- **22 signature set pieces.** Examples include Tokyo's bullet train, London's double-decker,
  Venice's gondola, Cape Town's cable car, Chiang Mai's lantern updraft and Paris rooftops. Each is
  fall-safe, with respawn points.
- **A music theme per continent:**

  | Continent | Theme |
  |---|---|
  | Asia | koto and bamboo flute |
  | Europe | accordion waltz |
  | Africa | kalimba and djembe |
  | North America | folk guitar and banjo |
  | South America | bossa nova |
  | Oceania | didgeridoo, ukulele and slide guitar |
  | Antarctica | icy bells |

  The set pieces have their own sounds too: the ferry hoots, trams ding, stations chime, lifts
  clank, and lanterns whoosh.
- The lobby and welcome screen show the child's next-stop city.

**Family accounts and cloud save** (see [SETUP_CLOUD.md](SETUP_CLOUD.md))
- **Explorers:** one profile per child, each with its own progress and skill model. *Who's playing?*
  appears at start-up.
- **Sign-in and consent:** a parent signs in with Google, and nothing uploads until they give
  explicit consent.
- **Restore:** after a reinstall or on a new phone, tap *I already play here* to bring a child back
  exactly where they stopped.
- **Sync rules:** the game is offline-first. If two devices both have new progress, a grown-up picks
  which to keep, and the other copy is kept as a backup.
- **Privacy:** *Delete cloud data* erases every cloud copy. Security rules keep each family's space
  private.

**Also**
- **Wardrobe:** 72 cosmetics in 7 slots, drawn in the body's own coordinate frame so they always fit.
- **Missions:** journey, daily and badges, tracked live in the HUD. Daily missions are always
  achievable at the child's age.
- **Calm Island** (the *Relax* button): Sand Garden, Mandala Colours, Star Harp, Koi Pond, Cloud
  Shapes, Happy Jar, Gentle Breathing and Squeeze & Relax. No timers, no scores, nothing to get wrong.
- **Wellness:**
  - a mood check-in, which feeds the engine
  - calm breaks after tricky moments
  - fatigue-based rests
  - break reminders
- **Settings**, grouped into five tabs:
  - sound and voice
  - comfort and safety (reduce motion, effect amount, break reminders)
  - controls
  - screen, including *Game view size* (the world is zoomed on phones so nothing is tiny)
  - family and data

---

## Safety design (children with epilepsy)
- **No flashing:** nothing flickers faster than 3 Hz and there is no strobing (WCAG 2.3.1). Weather
  and ambient motion are slow. *Reduce motion* turns them off.
- **Gentle breathing only:** hyperventilation can provoke absence seizures, so breaks ask for soft,
  normal breaths at a slow pace, never "big" ones.
- **Lapses are never punished:** possible absences are recorded, and the child is welcomed back
  gently.
- **Fair levels:** every jump is proven reachable (`tools/reach_check.py`). Set pieces are fall-safe,
  and there's no fall into a hazard without a respawn point nearby.
- **Calm audio:** loudness-matched, gently filtered music and no harsh buzzers.

More detail, with research references: [docs/COGNITIVE_DESIGN.md](docs/COGNITIVE_DESIGN.md).

---

## Project layout

```
Epilepsy/
├── cognitive_adventure/          # the game (desktop + web + Android share this folder)
│   ├── main.py                   # async entry point (required by pygbag)
│   ├── cloud_config.json         # cloud backend: "mock" (test cloud) / "firebase" / "off"
│   └── ca/
│       ├── app.py                # scenes, profiles, saving, rewards, cloud hook
│       ├── profiles.py           # several children per device (index + one save each)
│       ├── cloud/                # Google sign-in + Firebase sync (web/APK bridge, desktop REST, test cloud)
│       ├── cognitive/            # the analytical engine (patent architecture)
│       ├── exercises/            # quest activities (quests_*.py), check-in games, quiz, maths
│       ├── content/places.py     # 93 cities: coordinates, landmarks, scenes, facts, set pieces
│       ├── citybg.py             # per-city parallax scenes
│       ├── setpieces.py          # 22 city set pieces (rides, lifts, updrafts, bridges ...)
│       ├── level.py              # platforms, physics, level generation
│       ├── reports.py, pdf.py    # parent + therapist PDF reports (pure-Python PDF writer)
│       └── scenes/               # boot, account, lobby, world map, play, check-in, dashboard, calm ...
├── tools/                        # tests + asset generators
├── firestore.rules               # cloud security rules
├── SETUP_CLOUD.md                # connect your Firebase project
├── docs/COGNITIVE_DESIGN.md      # patent mapping, instruments, exercises, safety, references
├── serve_web.py / build_web.bat  # web build + LAN server for phone testing
└── game.py                       # original v1 game (kept for reference)
```

The first launch of this version moves an existing save into the first explorer profile, along with
its PIN.

## Quality checks

| Tool | What it proves |
|---|---|
| `tools/smoke_test.py` | Every scene and overlay. Plays six stages end-to-end with a bot and an "oracle" child that answers the exercises, and saves screenshots. |
| `tools/quest_test.py` | Every quest activity at every level (1–10) with a good and a weak bot: no errors, always finishes, complete results. |
| `tools/planner_test.py` | Simulated play: unlock order, growth areas first, no repeats between stages, levels climb. |
| `tools/report_test.py` | Builds the parent and therapist PDFs and checks their structure. |
| `tools/calm_test.py` | Opens every Calm Island activity, plays it with taps and drags, and checks calm-break counting. |
| `tools/exercise_test.py` | The check-in games and older families at several levels, in game and assessment modes. |
| `tools/account_test.py` | Profiles, sign-in + consent, reinstall restore, two devices, both conflict answers, offline recovery and cloud deletion, on simulated devices with the test cloud. |
| `tools/setpiece_test.py` | Each of the 22 city set pieces is built, screenshotted and played through. |
| `tools/reach_check.py` | A static proof that every jump in 1,488 generated stages is inside the safe jump envelope. |
| `tools/chunk_test.py`, `tools/level_sweep.py` | Level-chunk types at every difficulty. |

Regenerate assets with:
- `tools/make_audio.py [all|core|world|calm]` (sounds and music)
- `tools/make_backgrounds.py`
