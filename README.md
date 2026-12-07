# Cognitive Adventure 🎮🧠

**Cognitive Adventure** is a 2D platformer and interactive cognitive-training prototype developed in Python using Pygame. Designed for children (ages 7–9 target demographic), it seamlessly integrates fast-paced platforming gameplay with educational questions, memory tasks, reaction tests, emotional check-ins, and longitudinal behavioral logging.

---

## 🌟 Key Features

- **🎮 2D Physics Platforming**: Fluid controls featuring jump buffering (5 frames), coyote time (5 frames), squash-and-stretch animations, moving platforms, disappearing platforms, bounce pads, and slippery surfaces.
- **🗺️ Global World Progression**: 7 Continents, 31 Countries, and 93 Cities/Stages, culminating in an Antarctica Boss Stage.
- **🧠 Multimodal Cognitive Challenges**:
  - **Focus Math**: Procedurally generated arithmetic problems adapted to player performance.
  - **Memory Task**: Multi-symbol visual sequence recall module.
  - **Reaction Task**: High-precision visual stimulus response timer.
  - **Factual, Logic & Attention Questions**: Interactive multiple-choice trivia and observation checks.
- **📈 Adaptive Difficulty Engine**: Dynamically scales challenge levels (1–10) based on accuracy, response time, and retry frequency.
- **💖 Mood Check & Wellness**:
  - Pre-session emotional check-ins (Happy, Neutral, Tired).
  - Guided breathing exercises for fatigue and calm breaks triggered after consecutive failures.
- **🛒 Economy & Customization**:
  - Dual-currency system (**Coins** & **Insight Stars**).
  - Cosmetic marketplace featuring custom player colors (Ruby, Sapphire, Gold Slime), hats (Cap, Crown), and glasses (Sun, Nerd).
  - Active mission progression and daily login reward streak logic.
- **📊 Comprehensive Data & Reporting**:
  - 32-column detailed CSV research log (`research_log.csv`).
  - Printable Parent Report (`parent_report.txt`).
  - PIN-protected Therapist/Research Longitudinal Dashboard (PIN: `1234`) with text export (`therapist_report.txt`).
- **🔊 Audio & Accessibility**:
  - Programmatic Waveform Synthesizer (generates missing sound effects on launch without external WAV dependencies).
  - Windows SAPI Text-to-Speech integration (with graceful console fallback).
  - High-contrast text outlining and visual particle cues.

---

## 🛠️ Technology Stack

- **Language**: Python 3.x
- **Graphics & Game Engine**: Pygame 2.x
- **Audio Synthesizer**: Native `wave` and `struct` modules
- **Text-to-Speech**: `win32com.client` / `pythoncom` (SAPI.SpVoice)
- **Data Persistence**: JSON (`save_data.json`) & CSV (`research_log.csv`)

---

## 🚀 Installation & Running

### Prerequisites
- Python 3.8+ installed on your system.
- Windows OS (recommended for SAPI Text-to-Speech support).

### Setup Instructions

1. **Clone or Extract the Repository**:
   ```bash
   cd Epilepsy
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Launch the Game**:
   ```bash
   python game.py
   ```

---

## 🎮 Game Controls

| Action | Control | Context |
| :--- | :--- | :--- |
| **Move Left / Right** | `A` / `D` or `Left Arrow` / `Right Arrow` | Platforming Gameplay |
| **Jump** | `Spacebar` / `W` / `Up Arrow` | Platforming Gameplay / Lobby |
| **Reaction Stimulus Response** | `Spacebar` | Reaction Task Screen |
| **Pause Game** | `ESC` or Click Pause Icon (top-right) | In-Game |
| **Interact / Select** | `Mouse Left Click` | Menus, Shop, Keypad, Question UI |

---

## 📂 Project Directory Structure

```
Epilepsy/
├── game.py                  # Primary Game Engine & Application Logic (2,323 lines)
├── save_data.json           # Local JSON Save File
├── research_log.csv         # Session Research & Performance Metric Log (32 Columns)
├── parent_report.txt        # Exported Parent/Guardian Progress Summary
├── therapist_report.txt     # Exported Therapist Longitudinal Performance Report
├── requirements.txt         # Project Dependencies
├── README.md                # Project Overview & Guide
├── chime.wav                # Generated Audio Asset (Chime)
├── buzzer.wav               # Generated Audio Asset (Buzzer)
├── jump.wav                 # Generated Audio Asset (Jump)
├── coin.wav                 # Generated Audio Asset (Coin)
├── hit.wav                  # Generated Audio Asset (Hit)
├── wrong.wav                # Generated Audio Asset (Wrong Answer)
├── bounce.wav               # Generated Audio Asset (Bounce Pad)
└── star.wav                 # Generated Audio Asset (Insight Star)
```

---

## ⚠️ Prototype Limitations & Ethical Notes

1. **Observational Metrics Only**: Cognitive indicators (accuracy, response times, lapse count) are gameplay performance metrics and **do not constitute clinical diagnostic measurements**.
2. **Hard-Coded PIN Security**: The therapist dashboard uses a fixed PIN (`1234`) intended for demonstration purposes.
3. **Local Unencrypted Storage**: Progress and research logs are saved in plain-text JSON/CSV files.

---

## 🔮 Future Scope

- Dedicated SQLite / Cloud Database Sync for multi-user authentication.
- Standardized clinical protocol alignment for cognitive assessment modules.
- Cross-platform TTS backend support (e.g., `pyttsx3`).
- Full gamepad/controller input mapping.
