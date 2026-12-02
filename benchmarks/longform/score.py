"""Long-form score (pure numpy, deterministic): a music bed under the narration, as the long-form explainers use one.
Warm pads (additive: a few harmonics per note, slow swells), a soft plucked pulse in the tense chapters, a low swell into the reveals,
and silence right before a twist. One section per chapter: (seconds from, seconds to, chord list, tension 0..1, mode).
It is a bed: quiet, no melody to fight the voice."""
from __future__ import annotations

import math

import numpy as np

SR = 48_000
A4 = 440.0
NOTE = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def hz(name: str, octave: int) -> float:
    return A4 * 2 ** ((NOTE[name] + 12 * (octave - 4)) / 12)


CHORDS = {                          # root, third, fifth (and a colour tone), voiced around octave 3-4
    "Dm": [("D", 3), ("A", 3), ("F", 4), ("A", 4)], "Bb": [("A#", 2), ("F", 3), ("D", 4), ("F", 4)], "F": [("F", 3), ("C", 4), ("A", 4), ("C", 5)],
    "C": [("C", 3), ("G", 3), ("E", 4), ("G", 4)], "Gm": [("G", 2), ("D", 3), ("A#", 3), ("D", 4)], "A": [("A", 2), ("E", 3), ("C#", 4), ("E", 4)],
    "Am": [("A", 2), ("E", 3), ("C", 4), ("E", 4)], "G": [("G", 2), ("D", 3), ("B", 3), ("D", 4)], "Em": [("E", 3), ("B", 3), ("G", 4), ("B", 4)],
    "D": [("D", 3), ("A", 3), ("F#", 4), ("A", 4)], "Bm": [("B", 2), ("F#", 3), ("D", 4), ("F#", 4)],
}


def _pad(t: np.ndarray, chord: str, rng) -> np.ndarray:
    out = np.zeros_like(t)
    for (n, o) in CHORDS[chord]:
        f = hz(n, o)
        for h in range(1, 6):
            det = 1.0 + rng.uniform(-0.0015, 0.0015)
            out += (1.0 / h ** 1.6) * np.sin(2 * np.pi * f * h * det * t + rng.uniform(0, 2 * np.pi))
    return out / 6.0


def _pluck(n: int, f: float) -> np.ndarray:
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)) * np.exp(-t / 0.18) * (1 - np.exp(-t / 0.004))


def render(n_samples: int, sections: list[tuple], drops: list[float] = (), swells: list[float] = (), seed: int = 7) -> np.ndarray:
    """sections: (t0, t1, [chords], tension, bpm); drops: times of silence (1.2 s before, back 0.4 s after); swells: low risers ending
    at those times."""
    rng = np.random.default_rng(seed)
    out = np.zeros(n_samples)
    for (t0, t1, chords, tension, bpm) in sections:
        i0, i1 = int(t0 * SR), min(n_samples, int(t1 * SR))
        if i1 <= i0:
            continue
        dur = (i1 - i0) / SR
        per = dur / len(chords)
        for k, ch in enumerate(chords):
            a, b = i0 + int(k * per * SR), min(i1, i0 + int((k + 1) * per * SR) + int(1.5 * SR))
            t = np.arange(b - a) / SR
            env = np.minimum(1.0, t / 1.8) * np.minimum(1.0, (t[-1] - t) / 1.5 + 1e-9)
            out[a:b] += 0.5 * _pad(t, ch, rng) * env * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t))
            if tension >= 0.55:                                      # a soft plucked pulse: the chord's notes in turn
                step = 60.0 / bpm / 2
                notes = [hz(n, o + 1) for n, o in CHORDS[ch]]
                m, j = 0, 0
                while k * per + m * step < (k + 1) * per and a + int(m * step * SR) < i1:
                    p = _pluck(int(0.6 * SR), notes[j % len(notes)])
                    s0 = a + int(m * step * SR)
                    e0 = min(n_samples, s0 + len(p))
                    out[s0:e0] += 0.16 * tension * p[:e0 - s0]
                    m, j = m + 1, j + 1
        lo = np.arange(i1 - i0) / SR                                  # a low drone under the whole section
        root = hz(CHORDS[chords[0]][0][0], 1)
        out[i0:i1] += 0.18 * tension * np.sin(2 * np.pi * root * lo) * np.minimum(1.0, lo / 3.0) * np.minimum(1.0, (lo[-1] - lo) / 3.0 + 1e-9)
    for tsw in swells:                                                # a riser into a reveal
        n = int(4.0 * SR)
        s0 = int(tsw * SR) - n
        if s0 < 0:
            continue
        t = np.arange(n) / SR
        r = (np.sin(2 * np.pi * (40 + 25 * t / 4.0) * t) + 0.5 * rng.standard_normal(n) * 0.15) * (t / 4.0) ** 2
        out[s0:s0 + n] += 0.35 * r[:max(0, min(n, n_samples - s0))]
    for td in drops:                                                  # silence before a twist
        a, b = int((td - 1.2) * SR), int((td + 0.4) * SR)
        a, b = max(0, a), min(n_samples, b)
        g = np.ones(b - a)
        k = min(len(g) // 2, int(0.25 * SR))
        g[:k] = np.linspace(1, 0, k)
        g[k:-k or None] = 0.0
        if k:
            g[-k:] = np.linspace(0, 1, k)
        out[a:b] *= g
    peak = np.max(np.abs(out)) + 1e-9
    return out / peak * 0.7
