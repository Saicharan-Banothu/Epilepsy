# COMPREHENSIVE TECHNICAL & PRODUCT DOCUMENTATION
## COGNITIVE ADVENTURE: AN ADAPTIVE 2D PLATFORMER INTEGRATING COGNITIVE TRAINING & BEHAVIORAL LOGGING

---

## 1. COVER PAGE

```
========================================================================================
                               ACADEMIC PROJECT REPORT
                                         ON
                                 COGNITIVE ADVENTURE
           AN ADAPTIVE 2D PLATFORMER INTEGRATING COGNITIVE TRAINING & BEHAVIORAL LOGGING
========================================================================================

Project Title:        COGNITIVE ADVENTURE
Project Type:         Academic Capstone / Serious Game Prototype
Platform:             Desktop (Windows / Cross-Platform Python Execution)
Technology Stack:     Python 3.x, Pygame 2.x, Win32Com SAPI TTS, Waveform Synthesizer
Version:              1.0.0 (Production Prototype)

----------------------------------------------------------------------------------------
Developed By:         [PLACEHOLDER — Student Name / Team Details]
Roll / ID Number:     [PLACEHOLDER — Student Registration ID]
Department:           Department of Computer Science & Engineering / Information Technology
Institution:          [PLACEHOLDER — University / College Name]
Academic Year:        2025–2026
Project Guide/Mentor: [PLACEHOLDER — Guide Name & Designation]
Documentation Date:   July 22, 2026
----------------------------------------------------------------------------------------
```

---

## 2. DOCUMENT CONTROL

### 2.1 Document Information

| Field | Details |
| :--- | :--- |
| **Document Title** | Technical & Product Specification for Cognitive Adventure |
| **Project Name** | Cognitive Adventure |
| **Document Version** | 1.0.0 |
| **Date of Issue** | July 22, 2026 |
| **Document Status** | Final Submission-Ready |
| **Prepared By** | Senior Technical Documentation Specialist & Engineering Team |
| **Intended Audience** | Academic Evaluators, Faculty Reviewers, Project Viva Board, Software Engineers |

### 2.2 Revision History

| Version | Date | Author / Role | Key Changes / Remarks |
| :---: | :---: | :--- | :--- |
| **0.1.0** | 2026-04-20 | Lead Developer | Initial prototype implementation & basic platformer architecture. |
| **0.5.0** | 2026-06-15 | Game Designer | Added continent/country progression hierarchy & shop marketplace. |
| **0.8.0** | 2026-06-21 | Data Engineer | Implemented 32-column CSV research logger & longitudinal dashboard. |
| **1.0.0** | 2026-07-22 | Documentation Engineer | Complete codebase inspection, audit, and generation of master project documentation. |

---

## 3. TABLE OF CONTENTS

- [1. Cover Page](#1-cover-page)
- [2. Document Control](#2-document-control)
- [3. Table of Contents](#3-table-of-contents)
- [4. Executive Summary](#4-executive-summary)
- [5. Project Introduction](#5-project-introduction)
  - [5.1 Background](#51-background)
  - [5.2 Problem Statement](#52-problem-statement)
  - [5.3 Proposed Solution](#53-proposed-solution)
  - [5.4 Project Objectives](#54-project-objectives)
  - [5.5 Scope](#55-scope)
  - [5.6 Target Users](#56-target-users)
  - [5.7 Key Value Proposition](#57-key-value-proposition)
- [6. Game Overview](#6-game-overview)
- [7. Core Gameplay Loop](#7-core-gameplay-loop)
- [8. Complete Screen and Game-State Documentation](#8-complete-screen-and-game-state-documentation)
- [9. Controls and Player Interaction](#9-controls-and-player-interaction)
- [10. Player Character System](#10-player-character-system)
- [11. World, Continent, Country, Level, and Stage Structure](#11-world-continent-country-level-and-stage-structure)
- [12. Level Generation and Environment Design](#12-level-generation-and-environment-design)
- [13. Question and Cognitive Challenge System](#13-question-and-cognitive-challenge-system)
- [14. Memory Task System](#14-memory-task-system)
- [15. Reaction-Time Task](#15-reaction-time-task)
- [16. Attention and Behavioral Metrics](#16-attention-and-behavioral-metrics)
- [17. Adaptive Difficulty System](#17-adaptive-difficulty-system)
- [18. Mood Check and Wellness Features](#18-mood-check-and-wellness-features)
- [19. Rewards, Economy, and Progression](#19-rewards-economy-and-progression)
- [20. Mission System](#20-mission-system)
- [21. Shop and Character Customization](#21-shop-and-character-customization)
- [22. Audio System](#22-audio-system)
- [23. Text-to-Speech and Accessibility](#23-text-to-speech-and-accessibility)
- [24. UI/UX Design](#24-uiux-design)
- [25. Graphics and Animation System](#25-graphics-and-animation-system)
- [26. Camera System](#26-camera-system)
- [27. Save and Persistence System](#27-save-and-persistence-system)
- [28. Research Data Logging](#28-research-data-logging)
- [29. Parent/Guardian Report](#29-parentguardian-report)
- [30. Therapist/Research Dashboard](#30-therapistresearch-dashboard)
- [31. Cognitive Profile and Longitudinal Tracking](#31-cognitive-profile-and-longitudinal-tracking)
- [32. Software Requirements](#32-software-requirements)
- [33. Technology Stack](#33-technology-stack)
- [34. Installation Guide](#34-installation-guide)
- [35. How to Run the Game](#35-how-to-run-the-game)
- [36. Project Directory Structure](#36-project-directory-structure)
- [37. System Architecture](#37-system-architecture)
- [38. Class Documentation](#38-class-documentation)
- [39. Major Function Documentation](#40-major-function-documentation)
- [40. Data Structures and Constants](#40-data-structures-and-constants)
- [41. Event Handling and Main Game Loop](#41-event-handling-and-main-game-loop)
- [42. Collision and Physics System](#42-collision-and-physics-system)
- [43. Performance Optimizations](#43-performance-optimizations)
- [44. Error Handling and Fault Tolerance](#44-error-handling-and-fault-tolerance)
- [45. Security, Privacy, and Ethical Considerations](#45-security-privacy-and-ethical-considerations)
- [46. Testing Strategy](#46-testing-strategy)
- [47. Traceability Matrix](#47-traceability-matrix)
- [48. Known Issues and Technical Limitations](#48-known-issues-and-technical-limitations)
- [49. Future Enhancements](#49-future-enhancements)
- [50. Advantages of the System](#50-advantages-of-the-system)
- [51. Limitations](#51-limitations)
- [52. Conclusion](#52-conclusion)
- [53. Viva / Presentation Quick Reference](#53-viva--presentation-quick-reference)
- [54. Glossary](#54-glossary)
- [55. Appendix](#55-appendix)

---

## 4. EXECUTIVE SUMMARY

**Cognitive Adventure** is a serious game prototype designed to blend 2D platforming mechanics with cognitive training tasks (arithmetic, spatial memory, visual reaction time, and observational attention) alongside granular behavioral telemetry. Built entirely in Python using the Pygame framework, the software targets school-aged children (primary demographic: 7–9 years old) and provides an engaging, gamified environment while collecting observational gameplay metrics for educational and research analysis.

The system features a 7-continent global progression hierarchy comprising 31 countries and 93 stages, ending in a final Antarctica boss stage. Gameplay incorporates responsive physics, coyote jumping, jump buffering, coin magnetics, and procedural platform chunk generation. Interspersed across stages are interactive barrier gates that require players to complete cognitive challenges to proceed. An internal **Adaptive Difficulty Engine** dynamically scales challenge levels (1–10) based on real-time performance indicators including accuracy, response times, and failure rates.

In addition to core gameplay, the software integrates wellness features such as pre-session mood check-ins and guided breathing breaks for fatigue management. Data persistence is handled via JSON local storage, while session telemetry is exported into a 32-column research CSV file (`research_log.csv`). A PIN-protected Therapist/Research Longitudinal Dashboard provides visual trend graphs and text export functionality (`therapist_report.txt`). Audio is generated programmatically on launch using native binary wave synthesis to eliminate external asset dependencies, complemented by Windows SAPI Text-to-Speech support.

> [!NOTE]
> All metrics logged by Cognitive Adventure are gameplay-based observational indicators and do NOT constitute clinical diagnostic measurements.

---

## 5. PROJECT INTRODUCTION

### 5.1 Background
Conventional educational software often fails to sustain child engagement due to repetitive drills lacking immersion. Conversely, standard commercial entertainment games excel at engagement but offer minimal structured educational or cognitive assessment value. **Cognitive Adventure** bridges this gap by merging active 2D platforming with cognitive challenges, creating an environment where learning and performance tracking occur naturally within gameplay.

### 5.2 Problem Statement
Developing software that maintains high player engagement while accurately capturing cognitive performance metrics presents several technical and design challenges:
1. **Engagement Fatigue**: Static quiz applications cause rapid loss of interest in young learners.
2. **Context Switching**: Abruptly halting gameplay for tests disrupts user flow and alters attention metrics.
3. **Lack of Adaptive Scaling**: Fixed-difficulty questions lead to frustration in struggling players or boredom in advanced players.
4. **Data Fragmentation**: Educational tools rarely log physical gameplay telemetry (e.g., motor control lapses, platform falls, reaction times) alongside cognitive accuracy.

### 5.3 Proposed Solution
Cognitive Adventure resolves these challenges by embedding cognitive task gates directly into procedural platforming stages. As players navigate hazards and collect rewards, their progress is conditionally gated by math, memory, reaction, and logic tasks. An adaptive engine adjusts difficulty based on live performance, while background algorithms capture 32 distinct behavioral metrics into a structured CSV database.

### 5.4 Project Objectives

#### Primary Objectives
- Build a responsive 2D platformer engine in Python/Pygame operating at 60 FPS.
- Implement procedural platform generation across a 7-continent, 93-stage world hierarchy.
- Design multimodal cognitive task modules (Focus Math, Visual Memory, Reaction Time, Trivia/Logic).
- Create a real-time Adaptive Difficulty Engine scaling levels 1–10.

#### Secondary Objectives
- Build a dual-currency shop marketplace for player cosmetic customization.
- Integrate wellness modules (Mood check-in, guided breathing, automatic calm breaks).
- Implement a PIN-protected longitudinal research dashboard with report export capabilities.
- Develop a self-contained audio synthesis system that constructs WAV audio files programmatically on startup.

### 5.5 Scope

#### Included in Current Scope
- Complete 2D platforming physics engine (gravity, collision, jump buffering, coyote time).
- 15 distinct game states/screens.
- 7 Continents, 31 Countries, 93 Cities/Stages.
- JSON save system, CSV research logging, Parent/Therapist text reports.
- Synthesized WAV sound effects and SAPI Text-to-Speech integration.

#### Outside Current Scope
- Multiplayer or network-based online gameplay.
- Clinically validated diagnostic medical assessments.
- Encrypted cloud database synchronization.
- Native mobile (iOS/Android) builds.

### 5.6 Target Users
- **Primary Players**: Children aged 7–9 years seeking engaging gameplay.
- **Secondary Users (Educators/Parents)**: Individuals monitoring summary progress via the Parent Report.
- **Tertiary Users (Researchers/Therapists)**: Practitioners reviewing longitudinal telemetry via the Therapist Dashboard.

### 5.7 Key Value Proposition
Cognitive Adventure provides an all-in-one, zero-dependency educational platformer that converts raw gameplay interactions into structured, readable research telemetry without sacrificing visual aesthetics or player retention.

---

## 6. GAME OVERVIEW

### 6.1 Game Summary Table ("Game at a Glance")

| Attribute | Specification |
| :--- | :--- |
| **Official Title** | Cognitive Adventure |
| **Genre** | 2D Platformer / Serious Educational Game |
| **Platform** | Windows PC (Python runtime environment) |
| **Target Frame Rate** | 60 FPS |
| **Target Resolution** | 1000 × 660 pixels (Fixed Windowed Mode) |
| **Visual Style** | Stylized Vector Geometry, Parallax Gradients & Particle Effects |
| **Core Objective** | Traverse continent stages, collect coins/stars, answer cognitive gates, and defeat Antarctica Boss |
| **Currencies** | Coins (Common) and Insight Stars (Premium/Achievement) |
| **Primary Data Output** | `research_log.csv` (32 Columns), `parent_report.txt`, `therapist_report.txt` |

---

## 7. CORE GAMEPLAY LOOP

The player follows a structured progression loop from session launch to stage summary:

```mermaid
flowchart TD
    A[Launch Game] --> B[Medical Disclaimer]
    B -->|Check Date| C{Daily Chest?}
    C -->|Yes| D[Daily Bonus Screen +50 Coins]
    C -->|No| E[Main Lobby]
    D --> E
    E --> F[Select Mood: Happy / Neutral / Tired]
    F -->|If Tired| G[Guided Breathing Exercise]
    G --> H[World & Continent Selection]
    F -->|Happy/Neutral| H
    H --> I[Country & Stage Selection]
    I --> J[Generating Stage Screen]
    J --> K[Platforming Gameplay]
    K --> L{Encounter Gate?}
    L -->|Platform Gate| M[Cognitive Question / Memory Task / Reaction Test]
    M -->|Correct| N[Unlock Gate + Award EXP/Stars]
    M -->|Incorrect / 4 Fails| O[Calm Break / Respawn Checkpoint]
    N --> P{Final Gate / Boss?}
    P -->|No| K
    P -->|Yes| Q[Complete Stage & Record CSV Telemetry]
    Q --> R[Stage Summary Screen & Report Export]
    R --> E
```

1. **Launch**: Application boots, synth audio initializes, save file loaded.
2. **Disclaimer & Daily Check**: User acknowledges disclaimer; daily reward chest triggers if new calendar day.
3. **Lobby Navigation**: User checks profile, shop, missions, or clicks PLAY.
4. **Mood Check**: User selects state of mind (Happy, Neutral, Tired).
5. **Stage Generation**: Level chunks procedurally generated based on active continent and country.
6. **Platforming**: Player moves, jumps, avoids hazards, and collects coins.
7. **Cognitive Gating**: Player encounters gates requiring Math, Memory, or Reaction challenges.
8. **Progression**: Stage completion updates EXP, unlocks next stage/country, and writes detailed CSV logs.

---

## 8. COMPLETE SCREEN AND GAME-STATE DOCUMENTATION

Search of the codebase confirms **15 distinct game states** managed by `Game._state` and `Game._lobby_ui_state`.

### 8.1 State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> disclaimer
    disclaimer --> therapist_login: Click 'T' Button
    disclaimer --> daily_chest: Click 'I Understand' (Daily)
    disclaimer --> lobby: Click 'I Understand' (Regular)
    daily_chest --> lobby: Click Chest
    
    state lobby {
        [*] --> base
        base --> profile: Click Profile
        base --> inventory: Click Inventory
        base --> missions: Click Missions
        base --> levels: Click PLAY
        base --> settings: Click Settings
        profile --> base: Click Back
        inventory --> base: Click Back
        missions --> base: Click Back
        levels --> base: Click Back
        settings --> base: Click Back
    }
    
    lobby --> mood_check: Click PLAY -> Select Stage
    lobby --> therapist_login: Click Therapist Button
    therapist_login --> therapist_dashboard: Enter PIN '1234'
    therapist_login --> lobby: Click Back
    therapist_dashboard --> lobby: Click Back
    
    mood_check --> breathing_exercise: Select 'Tired'
    mood_check --> generating: Select 'Happy' / 'Neutral'
    breathing_exercise --> generating: Finish Breathing
    
    generating --> playing: Chunk Build Complete
    playing --> paused: Press ESC / Click Pause
    paused --> playing: Click Resume
    paused --> lobby: Click Exit
    
    playing --> question: Touch Gate
    playing --> memory_task: Touch 3rd Gate
    playing --> reaction_task: Random Gate Trigger (15%)
    playing --> calm_break: 4 Consecutive Failures
    
    question --> playing: Correct Answer / Respawn
    question --> calm_break: 4 Consecutive Failures
    memory_task --> playing: Sequence Match / Fail
    reaction_task --> playing: Button Press / Timeout
    calm_break --> playing: 5 Seconds Elapse
    
    playing --> stage_summary: Touch Final Gate / Defeat Boss
    stage_summary --> lobby: Click Continue
```

### 8.2 Game State Transition Table

| State Name (`self.state`) | Purpose | User Entry Condition | Display Elements | Exit / Transition Trigger |
| :--- | :--- | :--- | :--- | :--- |
| `disclaimer` | Health/Medical notice | Application launch | Red warning text, "I Understand" button, 'T' shortcut | Click button -> `daily_chest`, `lobby`, or `therapist_login` |
| `daily_chest` | Daily login streak reward | New calendar day detected | Dark overlay, chest graphic, "+50 Coins" text | Click anywhere -> `lobby` |
| `lobby` | Primary hub interface | Post-disclaimer / return from level | Player avatar, currency HUD, streak indicator, nav buttons | Nav button clicks -> sub-states or `mood_check` |
| `mood_check` | Emotional check-in | Click PLAY in lobby | 3 color circles (Happy, Neutral, Tired) | Click circle -> `breathing_exercise` or `generating` |
| `breathing_exercise` | Fatigue management | Selecting "Tired" mood | Pulsing Cyan circle with breathing prompts | 5 seconds elapse -> `generating` |
| `generating` | Stage loading transition | Stage selected | Dark sky, loading tips, spinning arc graphic | Timer expires (120 frames) -> `playing` |
| `playing` | Core 2D platforming | Level generation finishes | Player, platforms, coins, gates, signs, HUD | Collide gate -> `question`/`memory`/`reaction`; ESC -> `paused` |
| `paused` | In-game pause menu | ESC key or Pause button | Dark overlay, "Resume" & "Exit to Lobby" buttons | Click Resume -> `playing`; Click Exit -> `lobby` |
| `question` | Multiple-choice challenge | Touching gate | Question panel, 3 answer buttons, shake animation | Correct -> `playing`; Incorrect -> retry/respawn; 4 fails -> `calm_break` |
| `memory_task` | Shape sequence recall | Every 3rd gate encounter | Shape sequence display phase -> recall choice buttons | Complete recall -> `playing` |
| `reaction_task` | Response time test | 15% gate chance | Black overlay -> flashing circle + "PRESS SPACE!" | Press SPACE -> `playing` |
| `calm_break` | Stress reduction | 4 consecutive fails | Pulsing light blue circle, reassuring text | 5 seconds elapse or Spacebar -> `playing` |
| `therapist_login` | Access control | Click Therapist button | Numeric 3x3 PIN keypad, PIN dots | Enter PIN "1234" -> `therapist_dashboard` |
| `therapist_dashboard` | Longitudinal analytics | Valid PIN entry | Accuracy line graph, response bar chart, export button | Click Back -> `lobby`; Click Export -> write `therapist_report.txt` |
| `stage_summary` | End-of-level report | Defeating final gate/boss | Stars earned, accuracy %, avg response time, parent share | Click Continue -> `lobby`; Click Share -> write `parent_report.txt` |

---

## 9. CONTROLS AND PLAYER INTERACTION

### 9.1 Controls Reference Table

| Action | Keyboard / Mouse Input | Context | Description |
| :--- | :--- | :--- | :--- |
| **Move Left** | `A` or `Left Arrow` | Playing | Accelerates player leftward (max speed 6.5 px/frame). |
| **Move Right** | `D` or `Right Arrow` | Playing | Accelerates player rightward (max speed 6.5 px/frame). |
| **Jump** | `Spacebar` / `W` / `Up Arrow` | Playing / Lobby Base | Applies jump impulse (-15.5 px/frame). Supports 5-frame coyote time & buffer. |
| **Reaction Input** | `Spacebar` | Reaction Task | Captures high-precision reaction latency (ms). |
| **Pause Game** | `ESC` Key / Pause Icon | Playing | Suspends game updates and opens pause modal. |
| **Select / Interact** | `Mouse Left Click` | All Menus / Modals | Triggers button actions, purchases, answer choices, and keypad inputs. |
| **Custom Cursor** | System Mouse Position | Global | Rendered vector polygon cursor overlaying standard OS mouse pointer. |

---

## 10. PLAYER CHARACTER SYSTEM

The player entity is represented by the `Player` class in `game.py`.

```
       [ Custom Hat (Cap / Crown) ]
        ┌────────────────────────┐
        │  O                 O   │  <- Animated Eyes (Normal/Happy/Sad)
        │       ( Body )         │  <- Custom Skin Color (Ruby/Sapphire/Gold)
        │                        │
        └────────────────────────┘
       [ Glasses (Sun / Nerd) ]
        (/\)                  (/\) <- Running Legs / Trail Effect
```

- **Physics & Motion**: Acceleration = 1.2 (ground) / 0.65 (air); Gravity = 1.05; Jump Power = -15.5; Terminal Velocity = 15.0 px/frame.
- **Jump Buffer & Coyote Time**: Retains jump input for 5 frames before landing (`jump_buffer`); allows jumping 5 frames after leaving platform edge (`coyote_timer`).
- **Squash & Stretch**: Dynamic width/height scaling upon landing (`squash = 1.3`) or jumping (`squash = 0.4`), interpolating smoothly back to 1.0.
- **Emotions**: Emotional expressions (`normal`, `happy`, `sad`) adjust eye size and draw brow lines based on question feedback.
- **Cosmetics**: Custom colors, hats, and glasses rendered dynamically over body bounding box (`draw_cosmetics`).

---

## 11. WORLD, CONTINENT, COUNTRY, LEVEL, AND STAGE STRUCTURE

The game features a strict hierarchical progression model:

```
World (7 Continents) ──> Country (5 per Continent) ──> Stage (3 per Country: Bronze, Silver, Gold)
```

```mermaid
graph TD
    W1[World 1: Asia] --> C1_1[Japan] & C1_2[India] & C1_3[China] & C1_4[S.Korea] & C1_5[Thailand]
    W2[World 2: Europe] --> C2_1[UK] & C2_2[France] & C2_3[Germany] & C2_4[Italy] & C2_5[Spain]
    W3[World 3: Africa] --> C3_1[Egypt] & C3_2[S.Africa] & C3_3[Nigeria] & C3_4[Kenya] & C3_5[Morocco]
    W4[World 4: N.America] --> C4_1[USA] & C4_2[Canada] & C4_3[Mexico] & C4_4[Cuba] & C4_5[Panama]
    W5[World 5: S.America] --> C5_1[Brazil] & C5_2[Argentina] & C5_3[Chile] & C5_4[Colombia] & C5_5[Peru]
    W6[World 6: Australia] --> C6_1[Australia] & C6_2[N.Zealand] & C6_3[Fiji] & C6_4[PNG] & C6_5[Samoa]
    W7[World 7: Antarctica] --> C7_1[Antarctica Boss Stage]
```

Each country comprises 3 stages (Bronze = 0, Silver = 1, Gold = 2), mapped to actual major cities (e.g., Japan: Tokyo, Kyoto, Osaka). World 7 (Antarctica) culminates in a high-HP Boss Gate requiring 10 consecutive correct answers.

---

## 12. LEVEL GENERATION AND ENVIRONMENT DESIGN

Levels are created procedurally via `Game.build_logical_stage()` by stitching together discrete platform chunks (`gen_chunk`):

### 12.1 Platform Types & Characteristics Table

| Platform Type | Internal Identifier | Visual Cue | Behavior & Gameplay Effect |
| :--- | :--- | :--- | :--- |
| **Normal** | `"normal"` | Theme-colored top grass | Solid static platform. |
| **Moving** | `"moving"` | Orange block with `>>` arrows | Oscillates horizontally across specified limit range. |
| **Disappearing** | `"disappearing"` | Cyan block with `⚡` lightning | Flickers and disintegrates after player steps on it. |
| **Slippery** | `"slippery"` | Purple block with `❄` snowflake | Reduces friction coefficient (`vel_x * 0.98`), causing sliding. |
| **Bounce Pad** | `"bounce_pad"` | Pink top pad | Launches player upward at 1.6× jump power (`vel_y = -24.8`). |
| **Spike Hazard** | `"spike"` | Red glowing triangular spikes | Triggers immediate player death and checkpoint respawn. |
| **Mystery Box** | `"mystery_box"` | Floating box | Hitting from below awards +5 bonus coins. |

---

## 13. QUESTION AND COGNITIVE CHALLENGE SYSTEM

Gating barriers trigger cognitive questions stored in `world_pool` or generated procedurally:

### 13.1 Question Pool Categories
- **Focus Math**: Procedural arithmetic (`a + b`, `a - b`, `a * b`, `a / b`), scaling numbers according to current difficulty level (1–10).
- **Spatial / Memory**: Visual shape and color sequence recall.
- **Attention / Observation**: Questions testing player memory of game mechanics (e.g., *"What symbol warns of slipperiness?"* -> `SNOWFLAKE`).
- **Logic**: Sequence and comparative problems (e.g., *"If A > B and B > C, which is biggest?"* -> `A`).
- **General Knowledge**: Fundamental trivia (e.g., *"Water boils at how many degrees Celsius?"* -> `100`).

---

## 14. MEMORY TASK SYSTEM

Triggered automatically at **every 3rd gate encounter**:

```mermaid
sequenceDiagram
    participant P as Player
    participant M as Memory UI
    P->>M: Touch 3rd Gate
    M->>M: Generate Sequence (3-5 Symbols & Colors)
    M->>P: Display Phase (2000ms - Show Symbols)
    M->>P: Recall Phase (Render Choice Buttons)
    P->>M: Click Symbol Option
    alt Correct Symbol
        M->>P: Increment Progress -> Complete -> Award 1-2 Insight Stars
    else Incorrect Symbol
        M->>P: Trigger Flash + Camera Shake -> Respawn Checkpoint
    end
```

---

## 15. REACTION-TIME TASK

Triggered randomly (15% probability) at gate encounters:
1. Screen transitions to solid black.
2. A random delay (1000–3000 ms) elapses.
3. A glowing yellow visual stimulus flashes in screen center with prompt **"PRESS SPACE!"**.
4. The exact latency from stimulus display to Spacebar press is recorded in milliseconds (`reaction_time_ms`).
5. Latencies < 500 ms award **+1 Insight Star**. Response times > 3000 ms increment absence lapse events.

---

## 16. ATTENTION AND BEHAVIORAL METRICS

The software records granular telemetry to assess focus, motor control, and performance:

> [!IMPORTANT]
> Behavioral metrics are non-clinical observational game indicators.

- **Response Times (`avg_rt`, `min_rt`, `max_rt`)**: Exact millisecond measurements from question prompt to click.
- **Possible Absence Events (`abs_events`)**: Incremented when a player remains stationary >15 seconds or takes >8 seconds to answer a question.
- **First-Try Success Rate (`first_try_pct`)**: Percentage of questions answered correctly on initial attempt without retries.
- **Consecutive Wrong Answers (`consecutive_wrong_max`)**: Tracks maximum failure streak per session.
- **Motor Control Events**: Logged counts of platform falls (`falls`) and bounce pad uses (`bounces`).

---

## 17. ADAPTIVE DIFFICULTY SYSTEM

After each stage, the **Adaptive Difficulty Engine** computes a overall performance score (`perf`):

$$\text{perf} = (\text{accuracy} \times 0.5) + \left(\frac{1.0}{\text{rt\_s}} \times 0.3\right) + ((1.0 - \text{fail\_rate}) \times 0.2)$$

Where:
- $\text{accuracy} = \frac{\text{Correct Answers}}{\text{Total Asked}}$
- $\text{rt\_s} = \text{Average Response Time in Seconds}$
- $\text{fail\_rate} = \frac{\text{Retries}}{\text{Total Asked}}$

**Adaptation Rules**:
- If $\text{perf} > 0.75$ and level $< 10$: Increase difficulty level by $+1$.
- If $\text{perf} < 0.40$ and level $> 1$: Decrease difficulty level by $-1$.

---

## 18. MOOD CHECK AND WELLNESS FEATURES

- **Pre-Session Check-in**: Prompts user to select `Happy`, `Neutral`, or `Tired`.
- **Guided Breathing Module**: Selecting `Tired` triggers a 5-second expanding/contracting Cyan circle animation guiding breathing rhythms before gameplay.
- **Automatic Calm Break**: Triggered automatically if a player makes **4 consecutive incorrect attempts**, pausing gameplay for 5 seconds with soothing visual feedback to prevent frustration.

---

## 19. REWARDS, ECONOMY, AND PROGRESSION

### 19.1 Economy Summary Table

| Currency / Metric | How Earned | Purpose / Spending |
| :--- | :--- | :--- |
| **Coins** | Collected in levels (+1), Mystery boxes (+5), Daily chest (+50), Missions (+100) | Purchase cosmetic colors, hats, and glasses in Marketplace. |
| **Insight Stars** | First-try question success (+1), Perfect memory task (+2), Fast reaction (+1) | Purchase premium cosmetics (Gold Slime skin, Crown hat). |
| **Experience (EXP)** | Answering questions (+10), Stage completion (+50+) | Increases Player Tier/Level (`needed = level * 100`). |
| **Play Streak** | Logging in on consecutive calendar days | Builds streak counter and fulfills streak missions. |

---

## 20. MISSION SYSTEM

The game includes active missions persisted in save data:
- **Coins Mission**: Target 50 coins (Reward: +100 coins).
- **Stars Mission**: Target 2 stars (Reward: +5 stars).
- **Questions Mission**: Target 8 correct questions (Reward: +50 coins, +2 stars).
- **Streak Mission**: Target 5-day play streak (Reward: +5 stars).

---

## 21. SHOP AND CHARACTER CUSTOMIZATION

### 21.1 Catalog Reference Table

| Category | Item Key | Name | Cost & Currency | Effect / Visual Render |
| :--- | :--- | :--- | :--- | :--- |
| **Color** | `ruby` | Ruby Skin | 50 Coins | Changes body color to Red `(220, 50, 50)`. |
| **Color** | `sapphire` | Sapphire Skin | 50 Coins | Changes body color to Blue `(50, 100, 250)`. |
| **Color** | `gold_slime` | Gold Slime | 5 Stars | Premium glowing Gold body color `(255, 215, 0)`. |
| **Hat** | `cap` | Baseball Cap | 100 Coins | Renders Red cap with visor on player head. |
| **Hat** | `crown` | Royal Crown | 10 Stars | Renders 5-point Gold crown on player head. |
| **Glasses** | `sun` | Sunglasses | 150 Coins | Renders solid black sunglasses over eyes. |
| **Glasses** | `nerd` | Nerd Glasses | 80 Coins | Renders clear glasses with dark rim & bridge. |

---

## 22. AUDIO SYSTEM

To eliminate external WAV file dependencies, `game.py` contains a **Native Waveform Synthesizer** (`generate_tone`):
- Generates 44.1 kHz, 16-bit mono WAV files programmatically on launch.
- Uses sine, saw, and square wave algorithms with frequency sweeps (e.g., Jump: 300Hz -> 600Hz sweep).
- Synthesizes 8 core sound assets: `chime.wav`, `buzzer.wav`, `jump.wav`, `coin.wav`, `hit.wav`, `wrong.wav`, `bounce.wav`, and `star.wav`.

---

## 23. TEXT-TO-SPEECH AND ACCESSIBILITY

- **Windows SAPI Integration**: Spawns background daemon thread using `win32com.client.Dispatch("SAPI.SpVoice")` to read speech dialogs.
- **Fallback**: Gracefully falls back to standard console output if SAPI is unavailable.
- **Visual Accessibility**: Text outlined with dark borders (`draw_text_outlined`) for legibility against dynamic background gradients.

---

## 24. UI/UX DESIGN

- **Screen Canvas**: Fixed 1000 × 660 resolution.
- **Typography**: Arial system fonts (`FONT_LARGE`: 40pt bold, `FONT_MED`: 28pt bold, `FONT_SMALL`: 22pt) plus Segoe UI Symbol (`FONT_SYMBOL`: 28pt) for icons.
- **Glassmorphism & Gradients**: Dynamic two-tone sky gradients calculated per continent, glassmorphism semi-transparent card panels.
- **Custom Cursor**: Interactive vector polygon rendered over software coordinates.

---

## 25. GRAPHICS AND ANIMATION SYSTEM

- Procedural shape drawing using Pygame primitives (`rect`, `circle`, `ellipse`, `polygon`).
- Particle system (`ParticleManager`) handling up to 250 active particles (circles, stars, squares, dust, confetti bursts).
- Squash-and-stretch player body deformation during jump/landing events.
- Multilayered parallax background scrolling driven by camera offset.

---

## 26. CAMERA SYSTEM

Managed by the `Camera` class:
- **Smoothing / Interpolation**: Follows player position with lerp factor `0.1`.
- **Vertical Clamping**: Restricts vertical offset between `-1000` and `200` pixels.
- **Screen Shake**: Dynamic camera shake (`camera.shake(amount)`) triggered during wrong answers or player death events.

---

## 27. SAVE AND PERSISTENCE SYSTEM

Data is persisted locally in `save_data.json`:
- Schema fields: `total_coins`, `insight_stars`, `exp`, `level`, `unlocked_worlds`, `unlocked_stages`, `owned_items`, `equipped_color`, `equipped_hat`, `equipped_glasses`, `history_log`, `vol_music`, `vol_sfx`, `missions`, `difficulty_level`, `session_number`, `last_play_date`, `play_streak`, `seen_questions`, `cognitive_profile`.
- Auto-save logic triggers every 1800 frames (30 seconds) if state is dirty, or upon state transition.

---

## 28. RESEARCH DATA LOGGING

Appends session record rows to `research_log.csv`.

### 28.1 CSV Data Dictionary Table (32 Columns)

| Column Index | Field Header | Data Type | Source / Calculation | Interpretation |
| :---: | :--- | :--- | :--- | :--- |
| **1** | Timestamp | String | `datetime.now()` | Date & time of stage completion. |
| **2** | Session ID | String | `uuid.uuid4()[:8]` | Unique 8-character session identifier. |
| **3** | Age Group | String | Default `"7-9"` | Demographic grouping. |
| **4** | Session Mood | String | User selection | Checked mood (`happy`/`neutral`/`tired`). |
| **5** | Difficulty Level | Integer | `save_data["difficulty_level"]` | Active difficulty level (1–10). |
| **6** | Continent | String | Continent name lookup | Active continent name. |
| **7** | Country | String | Country name lookup | Active country name. |
| **8** | Stage | Integer | Stage index (0–2) | Active stage tier. |
| **9** | City | String | City name lookup | Active city name. |
| **10** | Questions Math | Integer | Math count | Number of math questions asked. |
| **11** | Questions Memory | Integer | Memory count | Number of memory questions asked. |
| **12** | Questions Factual | Integer | Trivia count | Number of trivia questions asked. |
| **13** | Math Acc (%) | Float | Correct / Total * 100 | Math category accuracy percentage. |
| **14** | Memory Acc (%) | Float | Correct / Total * 100 | Memory category accuracy percentage. |
| **15** | Factual Acc (%) | Float | Correct / Total * 100 | Trivia category accuracy percentage. |
| **16** | Avg Response (ms) | Integer | Mean response time | Average question response latency in ms. |
| **17** | Min Response (ms) | Integer | Minimum response time | Fastest question response latency in ms. |
| **18** | Max Response (ms) | Integer | Maximum response time | Slowest question response latency in ms. |
| **19** | Possible Absences | Integer | Lapse count | Count of stationary/delay events >8s/15s. |
| **20** | Platform Falls | Integer | Death counter | Count of deaths by falling or spikes. |
| **21** | Bounce Pad Uses | Integer | Bounce counter | Total bounce pad activations. |
| **22** | Max Consec Wrong | Integer | Failure streak | Maximum consecutive wrong answers. |
| **23** | First Try (%) | Float | First try / Asked * 100 | Percentage solved on initial attempt. |
| **24** | Session Number | Integer | Accumulated count | Total historical session index. |
| **25** | Time Taken (s) | Integer | Stage duration | Elapsed seconds to clear stage. |
| **26** | Total Asked | Integer | Question count | Total questions presented in stage. |
| **27** | Total Fails | Integer | Retry counter | Total retries during stage. |
| **28** | Total Acc (%) | Float | Correct / Total * 100 | Overall stage accuracy percentage. |
| **29** | Coins Collected | Integer | Stage coin counter | Coins collected in stage. |
| **30** | Memory Score | Integer | Score % | Visual memory sequence score %. |
| **31** | Reaction Time (ms) | Integer | Measured latency | Visual reaction test latency in ms (-1 if none). |
| **32** | Calm Breaks Triggered | Integer | Calm break counter | Total automatic calm breaks activated. |

---

## 29. PARENT/GUARDIAN REPORT

Clicking **"Share with Parent"** on the Stage Summary screen exports `parent_report.txt`:
```
Cognitive Adventure - Parent Report
=================================
Date: 2026-07-22 12:50
Accuracy: 100.0%
Avg Response Time: 4.5s
Total Coins: 831
Insight Stars: 9
Level Reached: 7
```

---

## 30. THERAPIST/RESEARCH DASHBOARD

Accessing the Therapist module requires entering PIN **`1234`** on the 3x3 numeric keypad:
- Displays longitudinal accuracy line graph (last 10 sessions) and average response time bar chart.
- Exporting writes `therapist_report.txt` documenting session-by-session accuracy, response latencies, absence counts, and platform falls.

> [!CAUTION]
> The hard-coded PIN `1234` is a prototype access control mechanism and must be replaced with salted cryptographic authentication before production deployment.

---

## 31. COGNITIVE PROFILE AND LONGITUDINAL TRACKING

Session results accumulate inside `save_data["history_log"]` and `save_data["cognitive_profile"]`, allowing historical trend evaluation over time.

---

## 32. SOFTWARE REQUIREMENTS

### 32.1 Hardware Requirements

| Component | Minimum | Recommended |
| :--- | :--- | :--- |
| **Processor** | Dual-core 2.0 GHz x86/x64 | Quad-core 2.5 GHz or higher |
| **RAM** | 2 GB | 4 GB |
| **Graphics** | Integrated Graphics (OpenGL 2.1 support) | Dedicated GPU / Modern Integrated Graphics |
| **Storage** | 100 MB available space | 500 MB available space |

### 32.2 Software Requirements
- Operating System: Windows 10 / 11 (Recommended for SAPI TTS) or Linux / macOS.
- Python Version: Python 3.8 to 3.12.
- Dependencies: `pygame>=2.5.0`, `pywin32>=306` (Windows only).

---

## 33. TECHNOLOGY STACK

| Technology / Library | Purpose | Source / Type |
| :--- | :--- | :--- |
| **Python** | Primary programming language | Language Runtime |
| **Pygame** | 2D Graphics rendering, event queue, window management | Third-Party Package (`pip install pygame`) |
| **pywin32 (win32com)** | Windows SAPI Text-to-Speech integration | Third-Party Package (`pip install pywin32`) |
| **wave & struct** | Programmatic binary WAV audio generation | Python Standard Library |
| **json & csv** | Data persistence & research telemetry logging | Python Standard Library |
| **math & random** | Trigonometric rendering math & procedural level generation | Python Standard Library |

---

## 34. INSTALLATION GUIDE

1. Extract project files into directory:
   ```bash
   cd Epilepsy
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## 35. HOW TO RUN THE GAME

Run the main script from terminal:
```bash
python game.py
```
Expected behavior: The game window launches at 1000×660 resolution displaying the Medical Disclaimer screen. Audio wave files are synthesized automatically if not present.

---

## 36. PROJECT DIRECTORY STRUCTURE

```
Epilepsy/
├── game.py                  # Primary Application & Engine Architecture (2,323 lines)
├── save_data.json           # Local JSON Save File
├── research_log.csv         # Session Research & Metric Log (32 Columns)
├── parent_report.txt        # Exported Parent Summary Report
├── therapist_report.txt     # Exported Therapist Longitudinal Report
├── requirements.txt         # Project Dependencies
├── README.md                # Repository README
├── VIVA_CHEAT_SHEET.md      # Viva & Presentation Guide
├── SCREENSHOT_CHECKLIST.md  # Screenshot Guide
├── chime.wav                # Synthesized Audio Asset
├── buzzer.wav               # Synthesized Audio Asset
├── jump.wav                 # Synthesized Audio Asset
├── coin.wav                 # Synthesized Audio Asset
├── hit.wav                  # Synthesized Audio Asset
├── wrong.wav                # Synthesized Audio Asset
├── bounce.wav               # Synthesized Audio Asset
└── star.wav                 # Synthesized Audio Asset
```

---

## 37. SYSTEM ARCHITECTURE

```mermaid
graph TD
    SubMain[game.py Entry Point] --> GameClass[Game Engine Class]
    GameClass --> Init[__init__ Initialization]
    GameClass --> Loop[run Main Loop]
    
    Loop --> EventProc[process_click & KEYDOWN Events]
    Loop --> UpdateState[update State Logic]
    Loop --> RenderState[draw Rendering Engine]
    
    UpdateState --> PhysEngine[Player Physics & Collision]
    UpdateState --> AdaptiveEngine[Adaptive Difficulty Evaluation]
    UpdateState --> DataPersist[save_game JSON / save_research_data CSV]
    
    RenderState --> Parallax[draw_parallax_bg]
    RenderState --> Entities[Player, Platform, Coin, Gate Draw]
    RenderState --> UI[HUD & Outlined Text Cache]
```

---

## 38. CLASS DOCUMENTATION

- **`RingPulse`**: Renders expanding semi-transparent circular pulse rings on bounce pad impact.
- **`FloatText`**: Displays floating animated damage/coin indicator text floating upward.
- **`ParticleManager`**: Pre-allocated array slot particle engine managing up to 250 active particles.
- **`Camera`**: Smooth target-tracking camera with lerp smoothing and screen shake capabilities.
- **`Player`**: Player entity managing movement, collision bounding boxes, squash deformation, eyes, emotions, and cosmetic rendering.
- **`Platform`**: Environment platform entity handling static, moving, disappearing, slippery, bounce pad, and spike behaviors.
- **`Coin`**: Collectible coin entity supporting magnetic attraction toward player.
- **`Sign`**: Informational world signpost entity.
- **`Gate`**: Gating barrier requiring cognitive question completion to unlock.
- **`BossGate`**: Subclass of Gate representing multi-HP Boss barriers.
- **`Game`**: Core application controller managing game loop, states, question pools, UI, audio, persistence, and telemetry.

---

## 39. MAJOR FUNCTION DOCUMENTATION

- `generate_tone(filepath, freq_start, duration, volume, wave_type, freq_end)`: Synthesizes PCM wave files binary on disk.
- `save_research_data(...)`: Writes 32-column telemetry rows into `research_log.csv`.
- `load_save()` / `save_game(data)`: JSON persistence handlers.
- `get_gradient_surface(w, h, top_color, bottom_color)`: Precomputes background gradients.
- `get_cached_text(text, font, color, outline_col)`: Caches rendered text surfaces for performance.
- `draw_cosmetics(...)`: Renders equipped hats, colors, and glasses onto player rect.

---

## 40. DATA STRUCTURES AND CONSTANTS

- `SHOP_ITEMS`: Nested dictionary defining cosmetic items, types, costs, and currencies.
- `CONT_DATA`: Mapping of continent indices (1–7) to names and background sky gradient colors.
- `WORLDS_DATA`: Mapping of continent indices to lists of 5 country dictionaries containing stage city names and platform color palettes.
- `SCREEN_WIDTH`, `SCREEN_HEIGHT`: Set to `1000` and `660`. `FPS`: Set to `60`.

---

## 41. EVENT HANDLING AND MAIN GAME LOOP

The main loop runs at 60 FPS in `Game.run()`:
```python
def run(self):
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            elif event.type == pygame.KEYDOWN: ...
            elif event.type == pygame.MOUSEBUTTONDOWN: self.process_click(event.pos)
        self.update()
        self.draw()
        self.clock.tick(FPS)
```

---

## 42. COLLISION AND PHYSICS SYSTEM

Horizontal and vertical movement are processed separately to resolve Axis-Aligned Bounding Box (AABB) collisions cleanly:
1. Apply gravity (`vel_y += 1.05`, terminal velocity `15`).
2. Move `player.rect.x += vel_x`; check platform colliderects; resolve horizontal overlap.
3. Move `player.rect.y += vel_y`; check platform colliderects; resolve vertical overlap.
4. Detect special platform surface flags (`slippery`, `bounce_pad`, `disappearing`, `spike`).

---

## 43. PERFORMANCE OPTIMIZATIONS

1. **Text Surface Caching**: `TEXT_CACHE` dict caches rendered outlined text surfaces to avoid repeated font allocation.
2. **Precomputed Gradients**: Background sky gradients pre-rendered at startup.
3. **Particle Slot Pooling**: Fixed 250-element array slot pool prevents dynamic garbage collection spikes.
4. **Deferred File Writes**: JSON save operations flag `save_dirty` and save periodically (every 1800 frames) rather than blocking on every coin collect.

---

## 44. ERROR HANDLING AND FAULT TOLERANCE

- **Audio Fallback**: Mixer initialization and sound playback wrapped in `try-except` blocks to prevent crashes on systems lacking audio drivers.
- **TTS Fallback**: `win32com` SAPI initialization wrapped in exception handler fallback printing speech text to stdout.
- **Save Integrity**: `load_save()` catches corrupted JSON files and reinstantiates default save schemas automatically.

---

## 45. SECURITY, PRIVACY, AND ETHICAL CONSIDERATIONS

- **Child Privacy**: Collects pseudo-anonymized local telemetry without external network transmission.
- **Prototype Credentials**: Hard-coded PIN `1234` is flagged as a prototype limitation requiring replacement with secure user authentication prior to deployment.
- **Ethical Metrics**: All cognitive metrics represent observational gameplay indicators and must not be presented as medical diagnoses.

---

## 46. TESTING STRATEGY

### 46.1 Test Case Matrix Table

| Test ID | Feature | Test Scenario | Expected Result | Status |
| :---: | :--- | :--- | :--- | :---: |
| **TC-01** | Application Boot | Run `python game.py` | Game window opens at 1000x660; sound files generate cleanly. | To be verified |
| **TC-02** | Physics Controls | Press `A`/`D`/`Spacebar` | Player moves smoothly, jumps with coyote time & buffer. | To be verified |
| **TC-03** | Gate Collision | Walk into platform gate | Question modal opens; background game logic pauses. | To be verified |
| **TC-04** | Question Correct | Click correct answer | Gate unlocks, particle explosion triggers, EXP awarded. | To be verified |
| **TC-05** | Question Fail | Click wrong answer | Screen flashes red, camera shakes, retries incremented. | To be verified |
| **TC-06** | Calm Break | Fail 4 consecutive times | 5-second breathing break triggers automatically. | To be verified |
| **TC-07** | Shop Purchase | Buy Ruby color for 50 coins | Coins decrement by 50, item unlocks and equips on avatar. | To be verified |
| **TC-08** | Therapist PIN | Enter PIN `1234` | Therapist dashboard opens showing trend charts. | To be verified |
| **TC-09** | CSV Data Logging | Complete a level stage | New 32-column record row appended to `research_log.csv`. | To be verified |
| **TC-10** | Save Persistence | Exit and relaunch game | Saved coins, unlocked levels, and equipped items persist. | To be verified |

---

## 47. TRACEABILITY MATRIX

| Requirement / Feature | Implementation Component (`game.py`) | Stored Data / Output File | Test Case |
| :--- | :--- | :--- | :--- |
| **2D Platforming Physics** | `Player`, `Platform`, `check_collisions()` | `save_data.json` | TC-02 |
| **Cognitive Gate System** | `Gate`, `trigger_question()`, `question_ui` | `research_log.csv` | TC-03, TC-04 |
| **Adaptive Difficulty** | `complete_stage()` adaptive formula | `save_data["difficulty_level"]` | TC-04 |
| **Therapist Dashboard** | `therapist_login`, `therapist_dashboard` | `therapist_report.txt` | TC-08 |
| **Data Telemetry Logging** | `save_research_data()` | `research_log.csv` (32 Cols) | TC-09 |

---

## 48. KNOWN ISSUES AND TECHNICAL LIMITATIONS

1. **Monolithic Single-File Architecture**: Entire 2,323 line application resides in `game.py`, reducing modularity.
2. **Hard-Coded Therapist PIN**: Credentials stored in plaintext (`1234`).
3. **Platform-Specific TTS**: SAPI Text-to-Speech depends on Windows COM libraries (`win32com`).
4. **Plaintext Local Storage**: Save data and CSV research logs stored unencrypted on disk.
5. **Fixed Window Resolution**: Screen canvas locked to 1000×660 pixels without full-screen dynamic scaling.

---

## 49. FUTURE ENHANCEMENTS

- **Modular Refactoring**: Split `game.py` into separate package modules (`engine`, `entities`, `ui`, `data`).
- **Cloud Analytics Sync**: Integrate secure REST API endpoint for remote telemetry uploading.
- **Cross-Platform TTS**: Replace SAPI with `pyttsx3` for Linux/macOS compatibility.
- **Clinically Standardized Protocols**: Align cognitive task modules with validated neuropsychological benchmarks.

---

## 50. ADVANTAGES OF THE SYSTEM

- Highly engaging integration of educational challenges within platformer mechanics.
- Zero external asset dependency via programmatic waveform audio synthesis.
- Rich 32-column behavioral data logging covering response times, attention lapses, and motor control events.
- Built-in wellness tools (mood check, breathing exercises, calm breaks).

---

## 51. LIMITATIONS

- Prototype status; lacks formal clinical validation.
- Hard-coded authentication credentials.
- Unencrypted local data persistence.

---

## 52. CONCLUSION

**Cognitive Adventure** demonstrates a successful integration of 2D game design, cognitive training, and research telemetry within a Python/Pygame implementation. By combining responsive platforming physics with adaptive challenge gating and granular behavioral logging, the project delivers a functional prototype suitable for academic evaluation, demonstration, and future clinical/educational research expansion.

---

## 53. VIVA / PRESENTATION QUICK REFERENCE

See dedicated companion file [`VIVA_CHEAT_SHEET.md`](file:///c:/Users/sai%20charan/OneDrive/Epilepsy/VIVA_CHEAT_SHEET.md) for top project summaries and winning viva question-and-answer pairs.

---

## 54. GLOSSARY

- **Pygame**: Python library designed for writing 2D video games.
- **AABB**: Axis-Aligned Bounding Box collision detection method.
- **Coyote Time**: Grace period allowing players to jump briefly after walking off a platform ledge.
- **Jump Buffering**: Retaining jump key presses shortly before landing to execute immediate jumps upon grounding.
- **SAPI**: Speech Application Programming Interface (Microsoft Windows TTS engine).

---

## 55. APPENDIX

### Appendix A — Controls Reference
- Left/Right: Move (`A`/`D` or `Arrow Keys`)
- Jump: Spacebar / `W` / `Up Arrow`
- Pause: `ESC`

### Appendix B — Game States List
`disclaimer`, `daily_chest`, `lobby`, `mood_check`, `breathing_exercise`, `generating`, `playing`, `paused`, `question`, `memory_task`, `reaction_task`, `calm_break`, `therapist_login`, `therapist_dashboard`, `stage_summary`.

### Appendix C — Save Data Schema Example
```json
{
  "total_coins": 831,
  "insight_stars": 9,
  "level": 7,
  "equipped_color": "sapphire",
  "equipped_hat": "none",
  "equipped_glasses": "nerd"
}
```

### Appendix D — Research CSV Schema (32 Columns)
`Timestamp`, `Session ID`, `Age Group`, `Session Mood`, `Difficulty Level`, `Continent`, `Country`, `Stage`, `City`, `Questions Math`, `Questions Memory`, `Questions Factual`, `Math Acc (%)`, `Memory Acc (%)`, `Factual Acc (%)`, `Avg Response (ms)`, `Min Response (ms)`, `Max Response (ms)`, `Possible Absences`, `Platform Falls`, `Bounce Pad Uses`, `Max Consec Wrong`, `First Try (%)`, `Session Number`, `Time Taken (s)`, `Total Asked`, `Total Fails`, `Total Acc (%)`, `Coins Collected`, `Memory Score`, `Reaction Time (ms)`, `Calm Breaks Triggered`.

### Appendix E — Continent & Country Hierarchy
7 Continents (Asia, Europe, Africa, North America, South America, Australia, Antarctica), 31 Countries, 93 Stages.

### Appendix F — Shop Catalog Reference
Colors (Ruby, Sapphire, Gold Slime), Hats (Cap, Crown), Glasses (Sun, Nerd).

### Appendix G — Generated Runtime Files
- `save_data.json`
- `research_log.csv`
- `parent_report.txt`
- `therapist_report.txt`
- Sound WAVs (`chime.wav`, `buzzer.wav`, `jump.wav`, `coin.wav`, `hit.wav`, `wrong.wav`, `bounce.wav`, `star.wav`)
