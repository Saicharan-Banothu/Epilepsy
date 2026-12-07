# Viva & Presentation Cheat Sheet — Cognitive Adventure

---

## 🎯 1. Project At A Glance

- **Project Title**: Cognitive Adventure
- **Core Concept**: A 2D educational platformer integrating cognitive tasks (math, memory, reaction, attention) into platforming gameplay.
- **Language & Framework**: Python 3.x with Pygame 2.x.
- **Target Demographic**: Children ages 7–9.
- **Key Highlight**: Procedural platform generator with adaptive difficulty engine and 32-column behavioral data logger for educational/research tracking.

---

## 🏗️ 2. Core Architecture Highlights

```
                    ┌─────────────────────────┐
                    │     Game Main Loop      │
                    │      (game.py: 60FPS)   │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         ▼                       ▼                       ▼
 ┌───────────────┐       ┌───────────────┐       ┌───────────────┐
 │ State Manager │       │ Render System │       │ Data Logger   │
 │ (15 States)   │       │ (Pygame/HUD)  │       │ (CSV & JSON)  │
 └───────────────┘       └───────────────┘       └───────────────┘
```

1. **Monolithic Architecture**: Unified engine in `game.py` handling game loop, rendering, entity physics, audio generation, and state transitions.
2. **State Management**: Finite State Machine using string states (`disclaimer`, `lobby`, `playing`, `question`, `memory_task`, `reaction_task`, `therapist_dashboard`, etc.).
3. **Procedural Waveform Synthesizer**: Generates missing `.wav` sound files programmatically on startup using standard library `wave` and `struct` modules (no external audio assets required).
4. **Adaptive Difficulty Engine**: Calculates performance score `perf = (acc * 0.5) + ((1.0 / rt_s) * 0.3) + ((1.0 - fail_rate) * 0.2)` to adjust difficulty levels between 1 and 10.

---

## 📊 3. Key Metrics & Data Logging

- **Research CSV Log (`research_log.csv`)**: 32 distinct attributes recorded per session (Response times, Accuracy per category, Absence/attention lapses >8s, Platform falls, Bounce pad uses, Memory score, Reaction time).
- **Parent Report (`parent_report.txt`)**: High-level progress text export.
- **Therapist Dashboard (`therapist_report.txt`)**: PIN-protected (`1234`) longitudinal summary with accuracy and response-time graphs.

---

## 💡 4. Top 10 Viva Questions & Winning Answers

1. **Q: Why was Pygame chosen over Unity or Unreal?**
   - *A: Pygame provides complete low-level control over frame loops, event queues, and custom drawing routines without heavy runtime overhead. It allows lightweight deployment and seamless Python integration for data analytics.*

2. **Q: How does the game detect attention lapses or absences?**
   - *A: If a player remains stationary for >15 seconds during gameplay or takes >8 seconds to answer a question, an absence event is flagged in the metric log.*

3. **Q: How does the Audio Synthesizer work without external MP3/WAV files?**
   - *A: The `generate_tone` function uses math trigonometric wave formulas (sine, saw, square) packed into 16-bit PCM bytes via Python's `struct` module and written directly to disk using `wave`.*

4. **Q: What physics model is implemented for the player?**
   - *A: A custom AABB (Axis-Aligned Bounding Box) 2D gravity physics engine with variable jump height, coyote time (5 frames), jump buffering (5 frames), and squash-and-stretch scale modifications.*

5. **Q: How is adaptive difficulty computed?**
   - *A: It evaluates accuracy (50%), inverse response time (30%), and inverse fail rate (20%). Scores >0.75 increase difficulty; scores <0.40 decrease difficulty.*

6. **Q: Is the Therapist PIN secure?**
   - *A: In the current prototype, the PIN (`1234`) is hard-coded for demonstration purposes. Future scope includes salted cryptographic hashing.*

7. **Q: How are procedural levels generated?**
   - *A: The `build_logical_stage` method combines modular platform chunks (`flat`, `steps_up`, `hazard_pit`, `moving_gap`, `bounce`, `mystery`) with gates at fixed intervals.*

8. **Q: Are the cognitive metrics medically diagnostic?**
   - *A: No. They are observational gameplay performance indicators designed for prototype tracking and research visualization.*

9. **Q: How does the Text-to-Speech system function?**
   - *A: It spawns a background daemon thread calling Windows SAPI via `win32com.client.Dispatch("SAPI.SpVoice")`. If unavailable, it falls back to a standard print message.*

10. **Q: What happens if save files are corrupted or missing?**
    - *A: The `load_save` function wraps JSON parsing in a try-except block and generates a default schema fallback automatically.*
