"""EP.84 narration: Andrew's capture (examples/episodes/ep84-audio/capture, recorded on a runner by andrew-narration.yml) built into the
film's narration: the TTS's own silences trimmed, GAP_S between lines, the first word at once (hook rule 4: no lead-in), and TAIL_S at
the end, where the last shot runs into the first frame (the loop).

Each line's first word is timed from its sound (voice_onset): the service puts every line's first word at 0.10 s, but its sound
starts about 0.17 s later (EP.67, measured on all nine lines; the words after it are 0.04-0.10 s late at most). Timed from the
service, the film's first word was heard at 0.23 s while the gate read 0.06 s, and each line's first caption came early. GAP_S
grows by the same 0.17 s, so the lines keep their pace (0.42 s between a line's last caption and the next one's first, as on EP.82 and EP.83).

The captions' chunks are the script's own (script.md, section 1): CHUNKS. A line that is not in the table falls back to EP.79's search.

  python3 -m benchmarks.rain_sensor.build_audio"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep84-audio"
GAP_S = 0.22
ONSET_DB = (
    -45.0
)  # a line's sound starts at its first 5 ms frame above this (or 40 dB under its loudest frame)
AFTER_WORD_S = 0.14  # what the shared builder keeps of a line after its last word
TAIL_S = 1.56  # from the last word to the film's end, as on EP.82 and EP.83: the line trails off and the rain runs on into the first frame

CHUNKS = (  # the script's own captions, line by line; a dash is a breath for the voice and a comma on the screen
    ("On a rainy day,", "these wipers", "sweep by themselves.", "What's behind", "the mirror?"),
    ("It's not a camera.", "It fires", "infrared light", "into the glass", "at 45 degrees."),
    ("Dry, the glass", "mirrors it straight", "back to a photodiode."),
    ("Rain breaks it:", "water bends light", "like glass,", "pushing the", "trapping angle", "from 41 to 62,", "45 no longer works."),
    ("Less light returns:", "more drops,", "faster wipers."),
    ("Sunlight?", "Nine in ten photons", "hitting the detector", "can be sunlight.", "So the LED pulses,", "and the chip listens", "only for its own pulse."),
    ("Air is the last trap:", "a gel pad", "presses every", "bubble out."),
    ("That's total internal", "reflection.", "That's the optical", "rain sensor."),
    ("After a new", "windshield,", "a trapped bubble", "fakes rain,", "wipers sweep", "on a dry day,", "just like on", "a rainy day\u2026"),
)


JOIN = "~"
MAX_PAUSE = 0.10  # a pause inside a line longer than this is cut down to it
KEEP = {(9, "rain"): 0.06}  # (line, word): this word's own breath: a little shorter here, so that the side effect is told within the plan's 3.6 s


WEAK = {"a", "an", "the", "to", "of", "at", "by", "in", "on", "and", "its", "it's", "that's", "than", "like", "so", "but", "up", "this", "these", "one", "each", "no", "as", "it", "through", "more", "can", "and", "from", "about", "around", "with", "into", "a", "had", "got", "two"}
UNITS = {"degrees", "percent", "times"}
NAMES = {("rainy", "day"), ("dry", "day"), ("infrared", "light"), ("gel", "pad"), ("total", "internal"), ("rain", "sensor"), ("own", "pulse"), ("trapping", "angle")}  # two words a cut between captions must not part
CHUNK_PX = 890  # a caption chunk's width at the burned size with its widest word popped: one row


def _px(text: str) -> float:
    from benchmarks.hydrolock.assemble_hydro_film import CAPTION_SIZE
    from benchmarks.identity import captions

    keep, captions.SIZE = captions.SIZE, CAPTION_SIZE
    try:
        return captions.line_px(text)
    finally:
        captions.SIZE = keep


def caption_chunks(text: str) -> list[tuple[int, int]]:
    """[(first word, end)] of the caption chunks: two to four words that belong together. A chunk ends at a comma or a full stop when it
    can, never parts a number from its unit when it need not, does not end on a small word that leans on the next, and fits one row (or, a short sentence of its own, two).
    A line of the script has its chunks in CHUNKS."""
    w = text.split()
    for row in CHUNKS:
        if " ".join(row) == text.replace(JOIN, " "):
            out, k = [], 0
            for chunk in row:  # (words the service timed as one count as one)
                n = len(chunk.split()) - sum(chunk.count(t.replace(JOIN, " ")) * t.count(JOIN) for t in {t.strip(".,:!?") for t in w if JOIN in t})
                out.append((k, k + n))
                k += n
            return out
    core = [t.lower().strip(".,:!?") for t in w]
    best = {0: (0.0, None)}
    for k in range(1, len(w) + 1):
        for j in range(max(0, k - 4), k):
            if j not in best:
                continue
            chunk = " ".join(w[j:k])
            if len(chunk) > 24:
                continue
            two_rows = k - j > 1 and _px(chunk.replace(JOIN, " ")) + 0.14 * max(map(_px, w[j:k])) > CHUNK_PX
            cost = 0.8 * two_rows + 1.0 + {1: 1.6, 2: 0.25, 3: 0.0, 4: 0.2}[k - j]
            cost += 4.0 * sum(t[-1] in ".!?" for t in w[j:k - 1]) + 1.5 * sum(t[-1] in ",:" for t in w[j:k - 1])
            if k < len(w) and w[k - 1][-1] not in ".,:!?":
                cost += 0.6 + (1.6 if core[k - 1] in WEAK else 0.0) + (2.5 if core[k] in UNITS else 0.0) + (4.0 if (core[k - 1], core[k]) in NAMES else 0.0)
            if best[j][0] + cost < best.get(k, (1e9,))[0]:
                best[k] = (best[j][0] + cost, j)
    out, k = [], len(w)
    while k:
        out.append((best[k][1], k))
        k = best[k][1]
    return out[::-1]


def tighten_words(
    line: int, words: list[dict]
) -> tuple[list[dict], list[tuple[float, float]], float]:
    """The pause cuts of one line (pure: the timeline reads the words' film times from it): the words' new timings, the spans of
    silence cut out (capture seconds) and the time they add up to. Only silence between two words is cut (the middle of the gap)."""
    new_words, cuts, shift = [], [], 0.0
    for j, w in enumerate(words):
        new_words.append(
            dict(w, start=round(w["start"] - shift, 6), end=round(w["end"] - shift, 6))
        )
        if j + 1 < len(words):
            gap = words[j + 1]["start"] - w["end"]
            cap_s = KEEP.get((line, w["text"].strip(".,!?:").lower()), MAX_PAUSE)
            if gap > cap_s:
                a, bb = w["end"] + cap_s / 2, words[j + 1]["start"] - cap_s / 2
                cuts.append((a, bb))
                shift += bb - a
    return new_words, cuts, shift


def _tighten(cap_dir: Path) -> None:
    """Cut the TTS's long pauses inside a line (after a full stop or comma) down to MAX_PAUSE. Only silence between two words is
    removed (the middle of the gap), so every word keeps its own sound; the word timings move with the cut."""
    cap = json.loads((cap_dir / "capture.json").read_text())
    for i, b in enumerate(cap["beats"], 1):
        mp3 = cap_dir / f"beat_{i:02}.mp3"
        new_words, cuts, shift = tighten_words(i, b["words"])
        if cuts:
            edges = [0.0] + [x for ab in cuts for x in ab] + [b["duration"]]
            keep = list(zip(edges[::2], edges[1::2]))
            sel = "+".join(f"between(t,{x:.4f},{y:.4f})" for x, y in keep)
            tmp = mp3.with_suffix(".tmp.mp3")
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-i",
                    str(mp3),
                    "-af",
                    f"aselect='{sel}',asetpts=N/SR/TB",
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    "192k",
                    str(tmp),
                ],
                check=True,
            )
            tmp.replace(mp3)
            b["duration"] = round(b["duration"] - shift, 3)
            b["words"] = new_words
            b["audio_sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
            b["tightened_pauses_s"] = round(shift, 3)
    (cap_dir / "capture.json").write_text(json.dumps(cap, indent=1))


def voice_onset(audio: Path) -> float:
    """Seconds to the first 5 ms frame of the recording louder than ONSET_DB (or 40 dB under its loudest frame, if that is louder)."""
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(audio), "-ar", "48000", "-ac", "1", "-f", "s16le", "-"],
        check=True,
        capture_output=True,
    ).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float64) / 32768.0
    hop = 240
    m = len(x) // hop
    lv = 10 * np.log10(np.mean(x[: m * hop].reshape(m, hop) ** 2, axis=1) + 1e-12)
    thr = max(ONSET_DB, float(lv.max()) - 40.0)
    return round(int(np.argmax(lv > thr)) * hop / 48000.0, 4)


def onset_words(words: list[dict], onset: float | None) -> list[dict]:
    """The line's words with the first one starting at its sound (pure: the timeline times the words with it too). A short first word
    ("A") can be timed as over before its sound starts: it then ends at the next word's start (or 60 ms after its sound starts)."""
    if onset is None or not words or not (words[0]["start"] < onset < words[0]["end"] + 0.30):
        return list(words)
    end = words[0]["end"]
    if onset >= end:
        end = min(onset + 0.06, words[1]["start"]) if len(words) > 1 else onset + 0.06
        end = max(end, onset + 0.005)
    return [dict(words[0], start=onset, end=round(end, 6))] + list(words[1:])


def spoken_text(text: str) -> str:
    """A line as the captions write it. The script's dashes are breaths for the voice; burned in, a dash stood alone at a row's end or
    start, so the captions have a comma there."""
    return text.replace(" \u2014 ", ", ").replace(" \u2013 ", ", ")


def _joined_capture(dst: Path) -> list[float]:
    """The service can time two words as one ("Same road"); the line's text is joined to match (JOIN, put back as a space in
    the captions after the build), so every caption word keeps the service's own timing."""
    shutil.copytree(OUT / "capture", dst)
    cap = json.loads((dst / "capture.json").read_text())
    for b in cap["beats"]:
        text = spoken_text(b["text"])
        for w in b["words"]:
            if " " in w["text"].strip():
                text = text.replace(w["text"].strip(), w["text"].strip().replace(" ", JOIN), 1)
        b["text"] = text
    (dst / "capture.json").write_text(json.dumps(cap, indent=1))
    _tighten(dst)
    cap = json.loads((dst / "capture.json").read_text())
    onsets = []
    for i, b in enumerate(cap["beats"], 1):
        onsets.append(voice_onset(dst / f"beat_{i:02}.mp3"))
        b["words"] = onset_words(b["words"], onsets[-1])
    (dst / "capture.json").write_text(json.dumps(cap, indent=1))
    return onsets


def main() -> dict:
    from benchmarks.road_safety import curious_mechanics_audio as cma

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        onsets = _joined_capture(Path(tmp) / "capture")
        cma.build(Path(tmp) / "capture", raw, 90, grouper=caption_chunks, trim=True, gap_s=GAP_S)  # (trim: the length is the voice's own)
        for f in (raw / "audio-validation.json", raw / "film.ass"):
            f.write_text(f.read_text().replace(JOIN, " "))
        lead = raw
        for f in lead.glob("voice_*.wav"):
            shutil.copy(f, OUT / f.name)
        shutil.copy(
            lead / "film.ass", OUT / "film.ass"
        )  # (the caption look is applied in assembly)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                str(lead / "narration.wav"),
                "-af",
                f"apad=pad_dur={TAIL_S - AFTER_WORD_S - GAP_S:.3f}",  # (the last line already has its own gap behind it)
                "-ar",
                "48000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(OUT / "narration.wav"),
            ],
            check=True,
        )
        d = json.loads((lead / "audio-validation.json").read_text())
    d["seconds"] = round(d["seconds"] + TAIL_S - AFTER_WORD_S - GAP_S, 3)
    d["first_word_onsets"] = (
        onsets  # (capture seconds: each line's first word, timed from its sound)
    )
    d["voice_onset_s"] = voice_onset(
        OUT / "narration.wav"
    )  # (film seconds: when the narration's sound starts)
    d["tail_hold_s"] = TAIL_S
    d["rate"] = json.loads((OUT / "capture/capture.json").read_text())["beats"][0][
        "rate"
    ]  # (the shared builder labels every film "+5%")
    d["narration_sha256"] = hashlib.sha256((OUT / "narration.wav").read_bytes()).hexdigest()
    (OUT / "audio-validation.json").write_text(json.dumps(d, indent=1))
    words = sum(len(b["narration_en"].split()) for b in d["beats"])
    return {
        "seconds": d["seconds"],
        "wpm": round(60 * words / d["seconds"], 1),
        "starts": [round(b["start"], 3) for b in d["beats"]],
        "status": d["status"],
        "voice_onset_s": d["voice_onset_s"],
        "first_word_onsets": onsets,
    }


if __name__ == "__main__":
    print(main())
