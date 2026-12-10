"""Offline audio generator for Cognitive Adventure.

Synthesises every sound effect, the lobby/calm loops and one music theme per continent
(koto & flute for Asia, accordion waltz for Europe, kalimba & djembe for Africa, folk guitar &
banjo for North America, bossa nova for South America, didgeridoo & ukulele for Oceania, icy
bells for Antarctica) and writes them as OGG Vorbis (small; what browsers/pygbag play best).

Design rules (the players are children with absence epilepsy):
  * no harsh buzzers or distorted sounds - "wrong" is a soft, friendly bwomp
  * gentle attack on everything (no clicks), moderate loudness
  * music is calm, consonant (major pentatonic), and loops seamlessly

Run:  .venv/Scripts/python.exe tools/make_audio.py [all|core|world|calm]
Requires numpy, scipy, soundfile (dev-only; the game itself does not need them).
"""
import os
import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "cognitive_adventure", "assets")
RNG = np.random.default_rng(7)


# --------------------------------------------------------------------------- primitives
def t_axis(dur):
    return np.arange(int(SR * dur)) / SR


def note_hz(name):
    names = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
    n, octv = name[:-1], int(name[-1])
    midi = 12 * (octv + 1) + names[n]
    return 440.0 * 2 ** ((midi - 69) / 12)


def env_adsr(n, a=0.005, d=0.05, s=0.6, r=0.1):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    s_n = max(0, n - a_n - d_n - r_n)
    e = np.concatenate([
        np.linspace(0, 1, max(1, a_n), endpoint=False),
        np.linspace(1, s, max(1, d_n), endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, max(1, r_n)),
    ])
    return np.pad(e, (0, max(0, n - len(e))))[:n]


def env_exp(n, decay, attack=0.004):
    t = np.arange(n) / SR
    e = np.exp(-t / decay)
    a_n = max(1, int(attack * SR))
    e[:a_n] *= np.linspace(0, 1, a_n)
    return e


def sweep_phase(f0, f1, n, curve="exp"):
    if curve == "exp":
        f = f0 * (f1 / f0) ** np.linspace(0, 1, n)
    else:
        f = np.linspace(f0, f1, n)
    return 2 * np.pi * np.cumsum(f) / SR


def bell(freq, dur, decay=0.35, bright=1.0):
    t = t_axis(dur)
    n = len(t)
    partials = [(1.0, 1.0, 1.0), (2.0, 0.45 * bright, 0.6), (3.01, 0.22 * bright, 0.4), (4.2, 0.12 * bright, 0.25)]
    out = np.zeros(n)
    for mult, amp, dmul in partials:
        out += amp * np.sin(2 * np.pi * freq * mult * t) * env_exp(n, decay * dmul)
    return out


def marimba(freq, dur, decay=0.28):
    t = t_axis(dur)
    n = len(t)
    out = np.sin(2 * np.pi * freq * t) * env_exp(n, decay)
    out += 0.35 * np.sin(2 * np.pi * freq * 4.0 * t) * env_exp(n, decay * 0.18)
    out += 0.12 * np.sin(2 * np.pi * freq * 10.0 * t) * env_exp(n, decay * 0.05)
    return out


def soft_pluck(freq, dur, decay=0.5):
    t = t_axis(dur)
    n = len(t)
    out = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t) + 0.1 * np.sin(2 * np.pi * freq * 3 * t)
    return out * env_exp(n, decay, attack=0.006)


def pad(freq, dur, att=0.6, rel=0.8):
    t = t_axis(dur)
    n = len(t)
    out = np.zeros(n)
    for det in (-0.12, 0.0, 0.11):  # gentle chorus of sines + soft 2nd harmonic
        f = freq * 2 ** (det / 12)
        out += np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t + 0.3)
    out /= 3
    return out * env_adsr(n, a=att, d=0.2, s=0.85, r=rel)


def noise(n):
    return RNG.standard_normal(n)


def lowpass(x, cutoff):
    """One-pole low-pass (vectorised via an IIR approximation with scipy)."""
    from scipy.signal import lfilter
    a = np.exp(-2 * np.pi * cutoff / SR)
    return lfilter([1 - a], [1, -a], x)


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


_IR_CACHE = {}


def reverb(x, wet=0.25, length=1.6, damp=3000):
    key = (length, damp)
    if key not in _IR_CACHE:
        n = int(SR * length)
        ir = noise(n) * np.exp(-np.arange(n) / SR / (length / 5.5))
        ir = lowpass(ir, damp)
        ir[: int(0.012 * SR)] = 0  # pre-delay
        ir /= np.sqrt(np.sum(ir ** 2))
        _IR_CACHE[key] = ir
    ir = _IR_CACHE[key]
    tail = np.concatenate([x, np.zeros(len(ir))])
    wet_sig = fftconvolve(tail, ir)[: len(tail)]
    dry = np.concatenate([x, np.zeros(len(ir))])
    return dry * (1 - wet) + wet_sig * wet


def place(buf, sig, at_s):
    i = int(at_s * SR)
    end = min(len(buf), i + len(sig))
    if end > i:
        buf[i:end] += sig[: end - i]


def trim_silence(x, thresh=1e-4):
    idx = np.where(np.abs(x) > thresh)[0]
    return x[: idx[-1] + 1] if len(idx) else x


def normalize(x, peak_db=-3.0):
    pk = np.max(np.abs(x)) or 1.0
    return x / pk * (10 ** (peak_db / 20))


def fade_edges(x, fin=0.002, fout=0.01):
    a, b = int(fin * SR), int(fout * SR)
    if a: x[:a] *= np.linspace(0, 1, a)
    if b: x[-b:] *= np.linspace(1, 0, b)
    return x


def write(name, x, peak_db=-3.0, folder="sfx", stereo_width=0.0, quality=None):
    if folder == "music":  # loops: keep exact length, no edge fades (seamless)
        x = normalize(x, peak_db) if peak_db is not None else x
    else:
        x = fade_edges(normalize(trim_silence(x), peak_db))
    path = os.path.join(OUT, folder, name + ".ogg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if stereo_width > 0:
        d = int(0.011 * SR)
        r = np.concatenate([np.zeros(d), x])[: len(x)]
        data = np.stack([x, x * (1 - stereo_width) + r * stereo_width], axis=1)
    else:
        data = x
    data = data.astype(np.float32)
    # libsndfile's Vorbis encoder can crash on very large single writes: stream in blocks
    extra = {"compression_level": quality} if quality is not None else {}
    with sf.SoundFile(path, "w", SR, data.shape[1] if data.ndim == 2 else 1, format="OGG", subtype="VORBIS", **extra) as fh:
        for i in range(0, len(data), 4096):
            fh.write(data[i:i + 4096])
    print(f"  {folder}/{name}.ogg  {len(x)/SR:.2f}s")


# --------------------------------------------------------------------------- sound effects
def make_sfx():
    print("SFX")
    # UI click: soft wooden tick
    n = int(0.06 * SR)
    click = np.sin(2 * np.pi * 1500 * t_axis(0.06)) * env_exp(n, 0.012) + 0.25 * lowpass(noise(n), 4000) * env_exp(n, 0.004)
    write("click", click, -8)

    # back / close: lower tick
    back = np.sin(2 * np.pi * 900 * t_axis(0.06)) * env_exp(n, 0.014)
    write("back", back, -9)

    # coin: classic two-step ping with bell timbre
    buf = np.zeros(int(0.45 * SR))
    place(buf, bell(note_hz("B5"), 0.1, 0.05), 0)
    place(buf, bell(note_hz("E6"), 0.4, 0.12), 0.055)
    write("coin", reverb(buf, 0.12, 0.6), -5)

    # coin burst (mystery box / chest)
    buf = np.zeros(int(0.9 * SR))
    for i, nn in enumerate(["E6", "G#6", "B6", "E7"]):
        place(buf, bell(note_hz(nn), 0.4, 0.12), i * 0.06)
    write("coins", reverb(buf, 0.2, 0.8), -5)

    # jump: soft upward whoop
    n = int(0.16 * SR)
    jump = np.sin(sweep_phase(330, 720, n)) * env_adsr(n, 0.01, 0.05, 0.5, 0.08)
    jump += 0.2 * np.sin(2 * sweep_phase(330, 720, n)) * env_exp(n, 0.04)
    write("jump", jump, -9)

    # land: tiny soft thud
    n = int(0.12 * SR)
    land = np.sin(sweep_phase(150, 60, n)) * env_exp(n, 0.03) + 0.3 * lowpass(noise(n), 700) * env_exp(n, 0.02)
    write("land", land, -12)

    # bounce pad: cartoon boing with vibrato
    n = int(0.5 * SR)
    t = t_axis(0.5)
    f = 220 * (3.4 ** np.minimum(1, t / 0.18)) * (1 + 0.04 * np.sin(2 * np.pi * 14 * t))
    boing = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.16)
    write("bounce", reverb(boing, 0.1, 0.5), -6)

    # correct answer: bright major arpeggio
    buf = np.zeros(int(1.3 * SR))
    for i, nn in enumerate(["C5", "E5", "G5", "C6"]):
        place(buf, bell(note_hz(nn), 0.9, 0.3), i * 0.075)
    write("correct", reverb(buf, 0.22, 1.2), -4, stereo_width=0.3)

    # wrong answer: gentle descending "bwomp" (never a harsh buzzer)
    buf = np.zeros(int(0.7 * SR))
    for i, nn in enumerate(["E4", "C4"]):
        nl = int(0.28 * SR)
        tt = t_axis(0.28)
        tri = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * note_hz(nn) * tt * (1 - 0.03 * tt)))
        place(buf, lowpass(tri, 1500) * env_adsr(nl, 0.01, 0.08, 0.6, 0.12), i * 0.18)
    write("wrong", reverb(buf, 0.12, 0.6), -8)

    # fall / respawn poof
    n = int(0.45 * SR)
    poof = lowpass(noise(n), 1200) * env_exp(n, 0.08, 0.01) * 0.7 + 0.5 * np.sin(sweep_phase(500, 140, n)) * env_exp(n, 0.1)
    write("poof", reverb(poof, 0.15, 0.6), -8)

    # respawn sparkle
    buf = np.zeros(int(0.8 * SR))
    for i, nn in enumerate(["G5", "C6", "E6"]):
        place(buf, bell(note_hz(nn), 0.5, 0.15, 0.6), i * 0.05)
    write("respawn", reverb(buf, 0.3, 1.0), -10)

    # gate open: rising shimmer chord
    n = int(1.1 * SR)
    t = t_axis(1.1)
    sh = np.zeros(n)
    for nn in ["C5", "E5", "G5", "B5"]:
        f0 = note_hz(nn)
        sh += np.sin(sweep_phase(f0 * 0.5, f0, n)) * env_adsr(n, 0.05, 0.2, 0.6, 0.6)
    sh += 0.3 * highpass(noise(n), 6000) * env_adsr(n, 0.3, 0.2, 0.3, 0.5)
    write("gate", reverb(sh, 0.3, 1.4), -6, stereo_width=0.4)

    # insight star: sparkling high arpeggio
    buf = np.zeros(int(1.4 * SR))
    for i, nn in enumerate(["G6", "B6", "D7", "G7", "D7", "G7"]):
        place(buf, bell(note_hz(nn), 0.6, 0.18, 0.5), i * 0.055)
    write("star", reverb(buf, 0.35, 1.4), -6, stereo_width=0.5)

    # level up fanfare
    buf = np.zeros(int(2.0 * SR))
    seq = [("C5", 0.0, 0.14), ("E5", 0.13, 0.14), ("G5", 0.26, 0.14), ("C6", 0.39, 0.9)]
    for nn, at, dur in seq:
        f = note_hz(nn)
        tt = t_axis(dur + 0.3)
        nl = len(tt)
        brass = sum((1 / k) * np.sin(2 * np.pi * f * k * tt) for k in range(1, 7))
        brass = lowpass(brass, 2500) * env_adsr(nl, 0.02, 0.08, 0.7, 0.3)
        place(buf, brass * 0.6 + bell(f, dur + 0.3, 0.4) * 0.4, at)
    for nn in ["C4", "G4", "C5"]:
        place(buf, pad(note_hz(nn), 1.4, 0.05, 0.6) * 0.25, 0.39)
    write("levelup", reverb(buf, 0.3, 1.6), -3, stereo_width=0.4)

    # purchase: ka-ching
    buf = np.zeros(int(1.0 * SR))
    nn = int(0.05 * SR)
    place(buf, highpass(noise(nn), 3000) * env_exp(nn, 0.015) * 0.6, 0)
    place(buf, bell(note_hz("A6"), 0.6, 0.2), 0.04)
    place(buf, bell(note_hz("E7"), 0.7, 0.25), 0.1)
    write("purchase", reverb(buf, 0.25, 1.0), -5, stereo_width=0.3)

    # equip: bubbly pop
    n = int(0.16 * SR)
    pop = np.sin(sweep_phase(500, 1100, n)) * env_exp(n, 0.04)
    write("equip", pop, -9)

    # mission complete jingle
    buf = np.zeros(int(1.6 * SR))
    for i, (nn, at) in enumerate([("G5", 0), ("A5", 0.1), ("C6", 0.2), ("E6", 0.32), ("D6", 0.44), ("G6", 0.56)]):
        place(buf, marimba(note_hz(nn), 0.6), at)
    write("mission", reverb(buf, 0.25, 1.2), -4, stereo_width=0.4)

    # chest / reward claim
    buf = np.zeros(int(1.6 * SR))
    nn = int(0.4 * SR)
    place(buf, lowpass(noise(nn), 900) * env_adsr(nn, 0.05, 0.1, 0.5, 0.2) * 0.5, 0)
    for i, n2 in enumerate(["C6", "E6", "G6", "C7"]):
        place(buf, bell(note_hz(n2), 0.8, 0.25, 0.7), 0.3 + i * 0.07)
    write("claim", reverb(buf, 0.3, 1.4), -4, stereo_width=0.4)

    # soft notification
    buf = np.zeros(int(0.8 * SR))
    place(buf, bell(note_hz("E6"), 0.5, 0.15, 0.4), 0)
    place(buf, bell(note_hz("A6"), 0.6, 0.2, 0.4), 0.09)
    write("notify", reverb(buf, 0.25, 0.9), -9)

    # countdown tick
    n = int(0.05 * SR)
    write("tick", marimba(note_hz("A5"), 0.05, 0.015), -10)

    # reaction "go" ping
    write("go", reverb(bell(note_hz("A5"), 0.7, 0.25) + 0.5 * bell(note_hz("E6"), 0.7, 0.2), 0.2, 0.8), -5)

    # locked / not enough
    buf = np.zeros(int(0.3 * SR))
    for i in range(2):
        place(buf, marimba(note_hz("D4"), 0.12, 0.04), i * 0.1)
    write("denied", buf, -10)

    # whoosh for scene transitions
    n = int(0.35 * SR)
    t = np.linspace(0, 1, n)
    wh = noise(n)
    wh = lowpass(wh, 2500) - lowpass(wh, 400)
    wh *= np.sin(np.pi * t) ** 2
    write("whoosh", wh, -14)

    # memory tones (pentatonic, one per symbol) - multimodal memory cue
    for i, nn in enumerate(["C5", "D5", "E5", "G5", "A5", "C6"]):
        write(f"mem{i}", reverb(marimba(note_hz(nn), 0.6, 0.25), 0.2, 0.8), -6)

    # breathing cues
    n = int(2.0 * SR)
    t = t_axis(2.0)
    bi = sum(np.sin(2 * np.pi * note_hz(x) * t) for x in ["C4", "G4", "E5"]) * env_adsr(n, 1.2, 0.2, 0.8, 0.6)
    write("breathe_in", reverb(lowpass(bi, 1800), 0.4, 2.0), -12)
    bo = sum(np.sin(2 * np.pi * note_hz(x) * t) for x in ["A3", "E4", "C5"]) * env_adsr(n, 0.3, 0.3, 0.7, 1.2)
    write("breathe_out", reverb(lowpass(bo, 1500), 0.4, 2.0), -12)


def make_calm_sfx():
    """Calm Island and activity sounds: a pentatonic harp, a soft pop, a wind chime, sand raking and
    a water drop. All gentle (slow attack or soft transient, quiet peaks, consonant notes)."""
    print("CALM SFX")
    for i, nn in enumerate(["C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6", "D6"]):
        f = note_hz(nn)
        pl = ks_pluck(f, 1.9, decay=0.9985, bright=0.32, seed=40 + i)
        warm = np.sin(2 * np.pi * f * t_axis(1.9)) * env_exp(int(1.9 * SR), 0.55, attack=0.006)
        x = reverb(0.75 * pl + 0.35 * warm, 0.32, 1.8)[: int(2.2 * SR)]
        x[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR)) ** 2      # short, soft tail (small files)
        write(f"harp{i}", x, -9)

    n = int(0.12 * SR)                                    # soft bubble pop
    pop = np.sin(sweep_phase(380, 1250, n)) * env_exp(n, 0.024, attack=0.002)
    k = int(0.003 * SR)
    pop[:k] += highpass(noise(k), 2500) * 0.08
    write("pop", pop, -11)

    buf = np.zeros(int(2.2 * SR))                         # wind chime (major pentatonic, soft)
    for i, (nn, at) in enumerate([("G6", 0.0), ("D7", 0.09), ("B6", 0.2), ("E7", 0.33)]):
        place(buf, bell(note_hz(nn), 1.4, 0.45, 0.5) * (0.9 - 0.12 * i), at)
    x = reverb(buf, 0.38, 1.8)[: int(2.4 * SR)]
    x[-int(0.6 * SR):] *= np.linspace(1, 0, int(0.6 * SR)) ** 2
    write("chime", x, -12)

    n = int(0.55 * SR)                                    # rake through sand: a soft, grainy brush
    tt = np.linspace(0, 1, n)
    br = noise(n)
    br = lowpass(br, 2200) - lowpass(br, 350)
    grain = 0.75 + 0.25 * np.sin(2 * np.pi * 23 * tt * 0.55 + 2 * np.sin(2 * np.pi * 3 * tt))
    write("rake", br * grain * np.sin(np.pi * tt) ** 2, -19)

    n = int(0.16 * SR)                                    # water drop (koi pond)
    drop = np.sin(sweep_phase(1300, 560, n)) * env_exp(n, 0.035, attack=0.002)
    write("drop", reverb(drop, 0.25, 0.7), -12)


# --------------------------------------------------------------------------- music
def chord_notes(root, kind="maj"):
    base = {"maj": [0, 4, 7], "min": [0, 3, 7], "sus2": [0, 2, 7], "maj7": [0, 4, 7, 11], "add9": [0, 4, 7, 14]}[kind]
    f = note_hz(root)
    return [f * 2 ** (s / 12) for s in base]


def render_loop(bars, bpm, beats_per_bar, voices_fn, reverb_wet=0.28, rev_len=2.2):
    beat = 60.0 / bpm
    total = bars * beats_per_bar * beat
    n = int(total * SR)
    tail = int(3.0 * SR)
    buf = np.zeros(n + tail)
    voices_fn(buf, beat)
    buf = reverb(buf, reverb_wet, rev_len)[: n + tail]
    # wrap the tail around so the loop is seamless
    loop = buf[:n].copy()
    loop[: len(buf) - n] += buf[n:]
    return loop


def music_lobby():
    prog = [("C4", "add9"), ("G3", "maj"), ("A3", "min"), ("F3", "maj7")] * 4
    penta = ["C5", "D5", "E5", "G5", "A5", "C6"]
    rng = np.random.default_rng(3)
    motif = [0, 2, 3, 2, 4, 3, 2, 1]

    def voices(buf, beat):
        for bar, (root, kind) in enumerate(prog):
            t0 = bar * 4 * beat
            for f in chord_notes(root, kind):
                place(buf, pad(f, 4 * beat + 0.4, 0.5, 0.9) * 0.10, t0)
            # bass
            fb = note_hz(root) / 2
            place(buf, soft_pluck(fb, 2 * beat, 0.6) * 0.35, t0)
            place(buf, soft_pluck(fb * 1.5, beat, 0.4) * 0.2, t0 + 2 * beat)
            place(buf, soft_pluck(fb, beat, 0.4) * 0.25, t0 + 3 * beat)
            # melody (motif varied per phrase)
            if bar % 4 != 3:
                for i in range(8):
                    if rng.random() < 0.25 and i % 2:
                        continue
                    idx = (motif[i] + (bar % 4)) % len(penta)
                    place(buf, marimba(note_hz(penta[idx]), 0.6, 0.22) * 0.22, t0 + i * beat / 2)
            else:
                for i, idx in enumerate([4, 3, 1]):
                    place(buf, marimba(note_hz(penta[idx]), 1.0, 0.3) * 0.22, t0 + i * beat)
            # soft shaker
            for i in range(8):
                nn = int(0.04 * SR)
                place(buf, highpass(noise(nn), 7000) * env_exp(nn, 0.012) * (0.05 if i % 2 else 0.03), t0 + i * beat / 2)
    return render_loop(16, 92, 4, voices)


def music_play():
    prog = [("F3", "maj7"), ("G3", "maj"), ("E3", "min"), ("A3", "min"), ("D3", "min"), ("G3", "sus2"), ("C4", "maj"), ("C4", "add9")] * 2
    penta = ["C5", "D5", "E5", "G5", "A5", "C6", "D6"]
    rng = np.random.default_rng(11)

    def voices(buf, beat):
        for bar, (root, kind) in enumerate(prog):
            t0 = bar * 4 * beat
            # arpeggiated chord
            cn = chord_notes(root, kind)
            for i in range(8):
                f = cn[i % len(cn)] * (2 if i >= 4 else 1)
                place(buf, soft_pluck(f, 0.5, 0.18) * 0.12, t0 + i * beat / 2)
            # bass on beats
            fb = note_hz(root) / 2
            for b in range(4):
                place(buf, soft_pluck(fb if b % 2 == 0 else fb * 1.5, beat * 0.9, 0.25) * 0.3, t0 + b * beat)
            # melody
            pos = 0.0
            while pos < 4:
                dur = rng.choice([0.5, 0.5, 1.0, 1.5])
                if rng.random() > 0.2:
                    nn = penta[rng.integers(0, len(penta))]
                    place(buf, marimba(note_hz(nn), dur * beat + 0.4, 0.25) * 0.2, t0 + pos * beat)
                pos += dur
            # light kick + hat
            for b in range(4):
                nk = int(0.12 * SR)
                kick = np.sin(sweep_phase(120, 45, nk)) * env_exp(nk, 0.035)
                place(buf, kick * 0.28, t0 + b * beat)
                nh = int(0.03 * SR)
                place(buf, highpass(noise(nh), 8000) * env_exp(nh, 0.008) * 0.06, t0 + b * beat + beat / 2)
    return render_loop(16, 104, 4, voices, 0.2, 1.6)


def music_calm():
    prog = [("C4", "maj7"), ("A3", "min"), ("F3", "maj7"), ("G3", "sus2")] * 2
    bells = ["E5", "G5", "C6", "A5", "D6", "E6"]
    rng = np.random.default_rng(5)

    def voices(buf, beat):
        for bar, (root, kind) in enumerate(prog):
            t0 = bar * 4 * beat
            for f in chord_notes(root, kind):
                place(buf, pad(f, 4 * beat + 1.0, 1.5, 2.0) * 0.12, t0)
            place(buf, pad(note_hz(root) / 2, 4 * beat + 1.0, 1.5, 2.0) * 0.1, t0)
            for i in range(2):
                if rng.random() < 0.8:
                    place(buf, bell(note_hz(bells[rng.integers(0, len(bells))]), 3.0, 0.9, 0.4) * 0.1, t0 + i * 2 * beat + rng.random() * 0.3)
    return render_loop(8, 60, 4, voices, 0.45, 3.5)


# --------------------------------------------------------------------------- world instruments
def chord_tones(root, kind):
    base = {"maj": [0, 4, 7], "min": [0, 3, 7], "sus2": [0, 2, 7], "sus4": [0, 5, 7], "maj7": [0, 4, 7, 11],
            "min7": [0, 3, 7, 10], "dom7": [0, 4, 7, 10], "add9": [0, 4, 7, 14]}[kind]
    f = note_hz(root)
    return [f * 2 ** (x / 12) for x in base]


def ks_pluck(freq, dur, decay=0.996, bright=0.5, seed=0):
    """Karplus-Strong plucked string (koto, guitar, banjo, ukulele). Vectorised one period at a time."""
    n = int(SR * dur)
    N = max(2, int(round(SR / freq - 0.5)))
    rng = np.random.default_rng(seed + int(freq * 10))
    exc = rng.uniform(-1, 1, N)
    exc = lowpass(exc, 700 + 9000 * bright) if bright < 1 else exc
    out = np.zeros(n + N + 2)
    out[:N] = exc
    i = N
    while i < n:
        j = min(n, i + N)
        prev = out[i - N:j - N]
        prev2 = out[i - N - 1:j - N - 1] if i - N - 1 >= 0 else np.concatenate([[0.0], out[0:j - N - 1]])
        out[i:j] = 0.5 * decay * (prev + prev2)
        i = j
    y = out[:n]
    a = int(0.002 * SR)
    y[:a] *= np.linspace(0, 1, a)
    y = y * env_adsr(n, 0.001, 0.0, 1.0, min(0.08, dur / 3))
    return y / (np.max(np.abs(y)) or 1.0)


def strum(freqs, dur, at_gap=0.012, up=False, **kw):
    order = list(reversed(freqs)) if up else list(freqs)
    n = int(SR * (dur + at_gap * len(order)))
    buf = np.zeros(n)
    for i, f in enumerate(order):
        place(buf, ks_pluck(f, dur, seed=i, **kw) * (0.8 if up else 1.0), i * at_gap)
    return buf


def flute(freq, dur, vib=0.010, breath=0.10):
    t = t_axis(dur)
    n = len(t)
    vib_env = np.clip((t - 0.2) / 0.4, 0, 1)
    f = freq * (1 + vib * vib_env * np.sin(2 * np.pi * 5.0 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.16 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)
    br = noise(n)
    br = lowpass(br, freq * 3) - lowpass(br, freq * 0.8)
    return (tone + breath * br) * env_adsr(n, 0.07, 0.1, 0.85, 0.22)


def reed(freq, dur, detune=0.09, vib=0.0, bright=2600):
    """Accordion / harmonica: two slightly detuned sawtooth-like reeds (the 'musette' shimmer)."""
    t = t_axis(dur)
    n = len(t)
    out = np.zeros(n)
    for d in ((-detune, detune) if detune else (0.0,)):
        f = freq * 2 ** (d / 12) * (1 + vib * np.sin(2 * np.pi * 5.5 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        out += sum((0.85 ** k) / k * np.sin(k * ph) for k in range(1, 9))
    return lowpass(out, bright) * env_adsr(n, 0.025, 0.08, 0.8, 0.1)


def kalimba(freq, dur=0.9):
    t = t_axis(dur)
    n = len(t)
    out = np.sin(2 * np.pi * freq * t) * env_exp(n, 0.42)
    out += 0.22 * np.sin(2 * np.pi * freq * 5.93 * t) * env_exp(n, 0.03)
    out += 0.10 * np.sin(2 * np.pi * freq * 2.0 * t) * env_exp(n, 0.18)
    k = int(0.004 * SR)
    out[:k] += highpass(noise(k), 3000) * 0.12
    return out


def drum_low(f0=110, f1=48, decay=0.16, dur=0.5):
    n = int(SR * dur)
    return np.sin(sweep_phase(f0, f1, n)) * env_exp(n, decay) + 0.35 * lowpass(noise(n), 280) * env_exp(n, 0.03)


def slap(f=420):
    n = int(0.12 * SR)
    x = noise(n)
    return (lowpass(x, 4000) - lowpass(x, 700)) * env_exp(n, 0.022) + 0.45 * np.sin(2 * np.pi * f * t_axis(0.12)) * env_exp(n, 0.035)


def wood(freq=2300, dur=0.07):
    n = int(SR * dur)
    t = t_axis(dur)
    return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.7 * t)) * env_exp(n, 0.012)


def shaker(dur=0.05):
    n = int(SR * dur)
    return highpass(noise(n), 6500) * env_exp(n, 0.012)


def brush(dur=0.2):
    n = int(SR * dur)
    x = noise(n)
    return (lowpass(x, 7000) - lowpass(x, 1500)) * env_adsr(n, 0.008, 0.05, 0.3, 0.12)


def didge(freq, dur):
    """Didgeridoo-like drone: harmonics shaped by a slowly moving formant (the 'wah' of the voice)."""
    t = t_axis(dur)
    n = len(t)
    F = 430 + 200 * np.sin(2 * np.pi * 0.31 * t) + 110 * np.sin(2 * np.pi * 0.83 * t + 1.0)
    out = np.zeros(n)
    for k in range(1, 16):
        fk = freq * k
        out += (np.exp(-((fk - F) / 170.0) ** 2) * 0.8 + 0.5 / k) * np.sin(2 * np.pi * fk * t)
    out *= 1 + 0.12 * np.sin(2 * np.pi * 1.6 * t)
    return lowpass(out, 1400) * env_adsr(n, 0.8, 0.2, 0.9, 1.0)


def steel(f_from, f_to, dur, glide=0.09):
    """Hawaiian steel / slide guitar: a short glide into the note, then gentle vibrato."""
    t = t_axis(dur)
    n = len(t)
    g = np.clip(t / glide, 0, 1)
    f = (f_from + (f_to - f_from) * (1 - (1 - g) ** 2)) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.25) / 0.3, 0, 1))
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph) + 0.06 * np.sin(4 * ph)
    return lowpass(tone, 3000) * env_adsr(n, 0.01, 0.15, 0.6, 0.25)


def wind_bed(n, cycles=3):
    x = noise(n)
    x = lowpass(x, 850) - lowpass(x, 140)
    t = np.arange(n) / n
    return x * (0.55 + 0.45 * np.sin(np.pi * t * cycles) ** 2)


def melody(buf, beat, t0, notes, inst, vol):
    """notes: (start_beat, length_beats, note_name)"""
    for st, ln, nn in notes:
        place(buf, inst(note_hz(nn), ln * beat + 0.35) * vol, t0 + st * beat)


# --------------------------------------------------------------------------- continent themes
def music_asia():
    """Koto arpeggios + bamboo flute in D major pentatonic, soft taiko - Japan / China / Korea flavour."""
    prog = [["D4", "E4", "A4", "D5"], ["B3", "D4", "F#4", "B4"], ["E4", "A4", "B4", "E5"], ["A3", "D4", "E4", "A4"]] * 4
    pat = [0, 2, 1, 3, 2, 1, 3, 2]
    phrases = [
        [(0, 1.5, "A5"), (1.5, 0.5, "B5"), (2, 1, "A5"), (3, 1, "F#5"), (4, 2, "E5"), (6, 2, "D5")],
        [(0, 1, "F#5"), (1, 1, "A5"), (2, 1.5, "B5"), (3.5, 0.5, "D6"), (4, 3, "B5")],
        [(0, 1.5, "E6"), (1.5, 0.5, "D6"), (2, 1, "B5"), (3, 1, "A5"), (4, 1.5, "F#5"), (5.5, 0.5, "E5"), (6, 2, "F#5")],
        [(0, 1, "A5"), (1, 1, "F#5"), (2, 1, "E5"), (3, 1, "D5"), (4, 4, "D5")],
    ]

    def voices(buf, beat):
        for bar, notes in enumerate(prog):
            t0 = bar * 4 * beat
            for i in range(8):
                f = note_hz(notes[pat[i]])
                place(buf, ks_pluck(f, 1.3, 0.995, 0.75, seed=bar * 8 + i) * (0.16 if i % 2 == 0 else 0.11), t0 + i * beat / 2)
            place(buf, ks_pluck(note_hz(notes[0]) / 2, 2.4, 0.997, 0.35) * 0.2, t0)
            place(buf, drum_low(95, 50, 0.2, 0.6) * (0.42 if bar % 2 == 0 else 0.28), t0)
            if bar % 4 == 3:
                place(buf, drum_low(100, 55, 0.14) * 0.26, t0 + 2.5 * beat)
                place(buf, drum_low(100, 55, 0.14) * 0.3, t0 + 3 * beat)
            if bar % 4 == 0:
                melody(buf, beat, t0, phrases[(bar // 4) % 4], flute, 0.2)
            if bar % 8 == 0:
                place(buf, bell(note_hz("D6"), 3.0, 0.9, 0.5) * 0.07, t0)
    return render_loop(16, 84, 4, voices, 0.3, 2.4)


def music_europe():
    """Accordion musette waltz in F major (3/4): oom-pah-pah under a lilting reed melody."""
    prog = ["F", "F", "C7", "C7", "C7", "C7", "F", "F", "F", "F", "Bb", "Bb", "F", "C7", "F", "F",
            "F", "F", "C7", "C7", "Bb", "C7", "F", "F"]
    chords = {"F": ("F3", "maj"), "C7": ("C3", "dom7"), "Bb": ("A#2", "maj")}
    tune = {"F": ["A4", "C5", "F5", "C5", "A4", "G4"], "C7": ["G4", "A#4", "E5", "C5", "G4", "E4"],
            "Bb": ["D5", "F5", "A#4", "D5", "F5", "D5"]}
    rhythms = [[(0, 1), (1, 1), (2, 1)], [(0, 2), (2, 1)], [(0, 1), (1, 1), (2, 1)], [(0, 3)]]

    def voices(buf, beat):
        for bar, ch in enumerate(prog):
            t0 = bar * 3 * beat
            root, kind = chords[ch]
            tones = chord_tones(root, kind)
            bass = tones[0] / 2 if bar % 2 == 0 else tones[2] / 4
            place(buf, ks_pluck(bass, 1.0, 0.993, 0.4) * 0.34, t0)
            for b in (1, 2):
                for f in tones[1:]:
                    place(buf, reed(f, beat * 0.42, 0.06, bright=2000) * 0.045, t0 + b * beat)
            notes = tune[ch]
            for k, (st, ln) in enumerate(rhythms[bar % 4]):
                nn = notes[(bar + k * 2) % len(notes)]
                place(buf, reed(note_hz(nn), ln * beat + 0.12, 0.10) * 0.15, t0 + st * beat)
            if bar % 8 == 7:
                place(buf, bell(note_hz("F6"), 1.2, 0.35, 0.5) * 0.05, t0 + 2 * beat)
    return render_loop(24, 150, 3, voices, 0.22, 1.8)


def music_africa():
    """Interlocking kalimba (mbira) patterns over djembe and shaker in a 12/8 feel - C major pentatonic."""
    sets = {"C": (["C5", "G4", "E5", "G4"], ["A4", "D5", "C5", "E5"]),
            "F": (["C5", "A4", "D5", "A4"], ["G4", "C5", "A4", "D5"]),
            "G": (["D5", "G4", "E5", "G4"], ["A4", "D5", "G4", "E5"])}
    prog = ["C", "F", "G", "F"] * 4
    roots = {"C": "C3", "F": "F2", "G": "G2"}
    call = [(0, 0.67, "E5"), (0.67, 0.67, "G5"), (1.33, 0.67, "A5"), (2, 1, "G5"), (3, 1, "E5"),
            (4, 0.67, "D5"), (4.67, 0.67, "E5"), (5.33, 0.67, "D5"), (6, 2, "C5")]

    def voices(buf, beat):
        p = beat / 3                                    # triplet pulse
        for bar, ch in enumerate(prog):
            t0 = bar * 4 * beat
            a, b = sets[ch]
            for i in range(4):
                place(buf, kalimba(note_hz(a[i])) * 0.2, t0 + (i * 3) * p)
                place(buf, kalimba(note_hz(b[i])) * 0.13, t0 + (i * 3 + 2) * p)
            fb = note_hz(roots[ch])
            place(buf, ks_pluck(fb, 1.2, 0.994, 0.3) * 0.3, t0)
            place(buf, ks_pluck(fb * 1.5, 0.8, 0.994, 0.3) * 0.2, t0 + 7 * p)
            place(buf, drum_low(90, 58, 0.12, 0.4) * 0.42, t0)
            place(buf, drum_low(90, 58, 0.12, 0.4) * 0.3, t0 + 6 * p)
            for k in (3, 9):
                place(buf, slap(330) * 0.14, t0 + k * p)
            if bar % 2:
                for k in (10, 11):
                    place(buf, slap(520) * 0.11, t0 + k * p)
            for k in range(12):
                place(buf, shaker() * (0.05 if k % 3 == 0 else 0.028), t0 + k * p)
            if bar % 8 == 4:
                melody(buf, beat, t0, call, lambda f, d: marimba(f, d, 0.3), 0.2)
    return render_loop(16, 100, 4, voices, 0.2, 1.6)


def music_north_america():
    """Folk 'boom-chick' guitar, banjo rolls, harmonica tune, brushed snare - G major."""
    prog = ["G", "G", "C", "G", "G", "D", "D", "G"] * 2
    chords = {"G": ("G3", "maj"), "C": ("C3", "maj"), "D": ("D3", "maj")}
    lead = [(0, 1, "B4"), (1, 1, "D5"), (2, 2, "E5"), (4, 1, "D5"), (5, 1, "B4"), (6, 2, "G4"),
            (8, 1, "A4"), (9, 1, "B4"), (10, 1, "D5"), (11, 1, "B4"), (12, 2, "A4"), (14, 2, "G4")]

    def voices(buf, beat):
        for bar, ch in enumerate(prog):
            t0 = bar * 4 * beat
            root, kind = chords[ch]
            tones = chord_tones(root, kind)
            place(buf, ks_pluck(tones[0] / 2, 0.9, 0.993, 0.45) * 0.34, t0)
            place(buf, ks_pluck(tones[2] / 2, 0.9, 0.993, 0.45) * 0.28, t0 + 2 * beat)
            for b in (1, 3):
                place(buf, strum([f for f in tones] + [tones[0] * 2], 0.7, 0.01, decay=0.991, bright=0.38) * 0.07,
                      t0 + b * beat)
                place(buf, lowpass(brush(), 4500) * 0.08, t0 + b * beat)
            if bar >= 4:
                roll = [tones[0] * 2, tones[1] * 2, tones[2] * 2]
                for i, k in enumerate([0, 1, 2, 0, 1, 2, 0, 1]):
                    place(buf, ks_pluck(roll[k], 0.4, 0.985, 0.6, seed=i) * 0.06, t0 + i * beat / 2)
            if bar == 8:
                melody(buf, beat, t0, lead, lambda f, d: reed(f, d, 0.0, vib=0.004, bright=2200), 0.13)
    return render_loop(16, 112, 4, voices, 0.18, 1.4)


def music_south_america():
    """Bossa nova: nylon-guitar comping, clave, shaker and a syncopated marimba tune - C major."""
    prog = [("C3", "maj7"), ("A2", "min7"), ("D3", "min7"), ("G2", "dom7")] * 4
    tune = [(0, 1.5, "E5"), (1.5, 1, "G5"), (2.5, 1.5, "A5"), (4, 1, "G5"), (5, 1.5, "E5"), (6.5, 1.5, "D5"),
            (8, 1, "C5"), (9, 1.5, "D5"), (10.5, 1, "E5"), (11.5, 0.5, "G5"), (12, 4, "E5")]

    def voices(buf, beat):
        for bar, (root, kind) in enumerate(prog):
            t0 = bar * 4 * beat
            tones = chord_tones(root, kind)
            place(buf, ks_pluck(tones[0], 1.4, 0.994, 0.3) * 0.32, t0)
            place(buf, ks_pluck(tones[2] / 2 * 2 if tones[2] < 200 else tones[2] / 2, 1.2, 0.994, 0.3) * 0.26, t0 + 2 * beat)
            hits = [0, 1.5, 3.0] if bar % 2 == 0 else [1.0, 2.5]
            upper = [f * 2 for f in tones[1:]]
            for h in hits:
                place(buf, strum(upper, 0.6, 0.007, decay=0.99, bright=0.35) * 0.06, t0 + h * beat)
            clave = [0, 1.5, 3.0] if bar % 2 == 0 else [1.0, 2.0]
            for h in clave:
                place(buf, wood(2500) * 0.09, t0 + h * beat)
            for k in range(16):
                place(buf, shaker(0.04) * (0.035 if k % 2 == 0 else 0.018), t0 + k * beat / 4)
            place(buf, drum_low(80, 52, 0.2, 0.6) * 0.22, t0 + 2 * beat)
            if bar % 8 == 0:
                melody(buf, beat, t0, tune, lambda f, d: marimba(f, d, 0.32), 0.2)
    return render_loop(16, 120, 4, voices, 0.2, 1.6)


def music_oceania():
    """Didgeridoo drone and clapsticks (Australia) with ukulele strums and slide guitar (Pacific islands)."""
    prog = ["D", "D", "G", "G", "A", "A", "D", "D"] * 2
    chords = {"D": ("D4", "maj"), "G": ("G3", "maj"), "A": ("A3", "maj")}
    slide = [(0, 2, "F#5", "E5"), (2, 2, "A5", "F#5"), (4, 3, "B5", "A5"), (8, 2, "A5", "B5"), (10, 2, "F#5", "A5"),
             (12, 4, "D5", "E5")]
    strum_pat = [(0, False), (1, False), (1.5, True), (2.5, True), (3, False), (3.5, True)]

    def voices(buf, beat):
        bar_s = 4 * beat
        for seg in range(4):
            place(buf, didge(note_hz("D2"), 4 * bar_s + 1.2) * 0.13, seg * 4 * bar_s - 0.4 if seg else 0)
        for bar, ch in enumerate(prog):
            t0 = bar * bar_s
            root, kind = chords[ch]
            tones = chord_tones(root, kind)
            uke = sorted(tones + [tones[0] * 2])
            for st, up in strum_pat:
                place(buf, strum(uke, 0.5, 0.009, up=up, decay=0.99, bright=0.85) * (0.05 if up else 0.07), t0 + st * beat)
            for k in (0, 1, 2, 3):
                place(buf, wood(1900, 0.06) * 0.1, t0 + k * beat)
            if bar % 2:
                place(buf, wood(2100, 0.05) * 0.07, t0 + 3.5 * beat)
            if bar in (4, 12):
                for st, ln, nn, frm in slide:
                    place(buf, steel(note_hz(frm), note_hz(nn), ln * beat + 0.3) * 0.12, t0 + st * beat)
    return render_loop(16, 96, 4, voices, 0.25, 2.0)


def music_antarctica():
    """Icy ambient: slow pads, glass bells, a little music box and soft polar wind - A major."""
    prog = [("A3", "maj7"), ("F#3", "min7"), ("D3", "maj7"), ("E3", "sus2")] * 3
    glass = ["A5", "B5", "C#6", "E6", "F#6", "A6"]
    box = ["A5", "C#6", "E6", "A6", "E6", "C#6", "B5", "E6"]
    rng = np.random.default_rng(17)

    def voices(buf, beat):
        bar_s = 4 * beat
        n = int(len(prog) * bar_s * SR)
        place(buf, wind_bed(n, 4) * 0.05, 0)
        for bar, (root, kind) in enumerate(prog):
            t0 = bar * bar_s
            for f in chord_tones(root, kind):
                place(buf, pad(f, bar_s + 1.2, 1.6, 2.0) * 0.1, t0)
            for i in range(2):
                if rng.random() < 0.85:
                    place(buf, bell(note_hz(glass[rng.integers(0, len(glass))]), 3.0, 1.0, 0.9) * 0.08,
                          t0 + i * 2 * beat + rng.random() * 0.4)
            if bar % 4 == 2:
                for i, nn in enumerate(box):
                    place(buf, bell(note_hz(nn) * 2, 0.8, 0.25, 0.3) * 0.04, t0 + i * beat / 2)
    return render_loop(12, 66, 4, voices, 0.45, 3.5)


CONTINENT_MUSIC = [(1, music_asia), (2, music_europe), (3, music_africa), (4, music_north_america),
                   (5, music_south_america), (6, music_oceania), (7, music_antarctica)]


def warm_level(x, target_rms_db=-22.5, max_peak_db=-4.0):
    """Children's ears: remove DC, soften the very top (gentle 1-pole low-pass) and give every
    continent the same loudness, so travelling between continents never jumps in volume."""
    pad = int(2.0 * SR)                      # filter "around the loop" so the seam stays seamless
    ext = np.concatenate([x[-pad:], x])
    x = lowpass(highpass(ext, 25), 5200)[pad:]
    rms = np.sqrt(np.mean(x ** 2)) or 1.0
    x = x * (10 ** (target_rms_db / 20) / rms)
    pk = np.max(np.abs(x))
    lim = 10 ** (max_peak_db / 20)
    return x * (lim / pk) if pk > lim else x


def make_continent_music():
    print("CONTINENT MUSIC")
    for cont, fn in CONTINENT_MUSIC:
        x = warm_level(fn())
        write(f"play_{cont}", x, None, folder="music", quality=0.72)


# --------------------------------------------------------------------------- city set-piece sounds
def make_city_sfx():
    print("CITY SFX")
    # splash: a soft plunge + bubbles (falling into water)
    n = int(0.9 * SR)
    sp = lowpass(noise(n), 2000) * env_exp(n, 0.12, 0.006) * 0.8 + highpass(noise(n), 3000) * env_exp(n, 0.05) * 0.22
    buf = np.zeros(int(1.2 * SR))
    place(buf, sp, 0)
    for i in range(6):
        nb = int(0.08 * SR)
        f0 = 480 + 130 * i
        place(buf, np.sin(sweep_phase(f0, f0 * 2.1, nb)) * env_exp(nb, 0.025) * 0.25, 0.14 + i * 0.07)
    write("splash", reverb(buf, 0.2, 0.8), -8)

    # ferry / boat horn: two soft low tones (never loud or harsh)
    n = int(1.4 * SR)
    t = t_axis(1.4)
    horn = np.zeros(n)
    for f in (note_hz("A2"), note_hz("E3")):
        horn += sum((0.8 ** k) / k * np.sin(2 * np.pi * f * k * t) for k in range(1, 9))
    write("horn", reverb(lowpass(horn, 850) * env_adsr(n, 0.14, 0.1, 0.85, 0.45), 0.25, 1.4), -10)

    # tram / bus bell: ding-ding
    buf = np.zeros(int(1.0 * SR))
    for i in range(2):
        place(buf, bell(1250, 0.6, 0.22, 0.8), i * 0.17)
    write("ding", reverb(buf, 0.18, 0.8), -9)

    # station chime ("bing-bong") for trains
    buf = np.zeros(int(1.5 * SR))
    place(buf, bell(note_hz("E5"), 1.0, 0.45, 0.5), 0)
    place(buf, bell(note_hz("C5"), 1.1, 0.45, 0.5), 0.34)
    write("whistle", reverb(buf, 0.25, 1.2), -9)

    # gust of wind (windy bridge)
    n = int(1.5 * SR)
    x = noise(n)
    x = (lowpass(x, 1300) - lowpass(x, 240)) * np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    write("wind", reverb(x, 0.2, 1.0), -12)

    # lift / crane / cable-car clank (soft metallic)
    n = int(0.45 * SR)
    t = t_axis(0.45)
    cl = sum(a * np.sin(2 * np.pi * f * t) * env_exp(n, d) for f, a, d in
             ((523, 1.0, 0.08), (1187, 0.6, 0.05), (1873, 0.4, 0.03), (2711, 0.25, 0.02)))
    cl += np.sin(sweep_phase(140, 60, n)) * env_exp(n, 0.06) * 0.8
    write("clank", reverb(cl, 0.15, 0.6), -11)

    # updraft (lantern rise / kite flight): airy rising whoosh with a shimmer
    n = int(1.0 * SR)
    x = noise(n)
    out = np.zeros(n)
    segs = 12
    for i in range(segs):
        a, b = i * n // segs, (i + 1) * n // segs
        lo = 260 * (1.22 ** i)
        out[a:b] = (lowpass(x, lo * 3) - lowpass(x, lo))[a:b]
    out *= np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    for i, nn in enumerate(["C6", "E6", "G6"]):
        place(out, bell(note_hz(nn), 0.5, 0.15, 0.5) * 0.15, 0.3 + i * 0.08)
    write("updraft", reverb(out, 0.25, 1.0), -10)

    # arriving in a new city: a short, warm welcome jingle
    buf = np.zeros(int(2.0 * SR))
    for nn, at in [("G5", 0), ("C6", 0.12), ("E6", 0.24), ("G6", 0.36), ("E6", 0.6), ("C7", 0.72)]:
        place(buf, marimba(note_hz(nn), 0.7, 0.3) * 0.9, at)
    place(buf, bell(note_hz("C6"), 1.0, 0.5, 0.5) * 0.4, 0.72)
    write("welcome", reverb(buf, 0.3, 1.4), -7, stereo_width=0.4)


def make_music():
    print("MUSIC")
    write("lobby", music_lobby(), -6, folder="music", stereo_width=0.35)
    write("play", music_play(), -6, folder="music", stereo_width=0.35)
    write("calm", music_calm(), -8, folder="music", stereo_width=0.45)


if __name__ == "__main__":
    import sys
    only = sys.argv[1] if len(sys.argv) > 1 else "all"
    if only in ("all", "core"):
        make_sfx()
        make_music()
    if only in ("all", "world"):
        make_city_sfx()
        make_continent_music()
    if only in ("all", "calm"):
        make_calm_sfx()
    print("done ->", os.path.abspath(OUT))
