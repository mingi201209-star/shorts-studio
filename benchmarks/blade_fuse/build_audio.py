"""EP.72 narration: Andrew's capture (examples/episodes/ep72-audio/capture, recorded on a runner by andrew-narration.yml) built into the
film's narration: the TTS's own silences trimmed, GAP_S between lines, the first word at once (hook rule 4: no lead-in), and TAIL_S at
the end, where the last shot runs into the first frame (the loop).

Each line's first word is timed from its sound (voice_onset): the service puts every line's first word at 0.10 s, but its sound
starts about 0.17 s later (EP.67, measured on all nine lines; the words after it are 0.04-0.10 s late at most). Timed from the
service, the film's first word was heard at 0.23 s while the gate read 0.06 s, and each line's first caption came early. GAP_S
grows by the same 0.17 s, so the lines keep their pace (about 0.45 s of silence between them).

  python3 -m benchmarks.blade_fuse.build_audio"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep72-audio"
GAP_S = 0.25
ONSET_DB = (
    -45.0
)  # a line's sound starts at its first 5 ms frame above this (or 40 dB under its loudest frame)
TAIL_S = 0.14  # (the last shot runs into the first frame)


JOIN = "~"
MAX_PAUSE = 0.16  # a pause inside a line longer than this is cut down to it (as EP.65)
KEEP = {(6, "melt"): 0.26}  # leave space for the punchlines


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

    # The frozen mono master is already PCM. The test runner has no decoder.
    if audio.suffix.lower() == ".wav":
        with wave.open(str(audio), "rb") as stream:
            if (stream.getframerate(), stream.getnchannels(), stream.getsampwidth()) != (
                48000,
                1,
                2,
            ):
                raise ValueError("expected the frozen 48 kHz mono PCM16 master")
            raw = stream.readframes(stream.getnframes())
    else:
        raw = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(audio),
                "-ar",
                "48000",
                "-ac",
                "1",
                "-f",
                "s16le",
                "-",
            ],
            check=True,
            capture_output=True,
        ).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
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


def _joined_capture(dst: Path) -> list[float]:
    """The service can time two words as one ("Same road"); the line's text is joined to match (JOIN, put back as a space in
    the captions after the build), so every caption word keeps the service's own timing."""
    shutil.copytree(OUT / "capture", dst)
    cap = json.loads((dst / "capture.json").read_text())
    for b in cap["beats"]:
        text = b["text"]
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
        cma.build(Path(tmp) / "capture", raw, 60, trim=True, gap_s=GAP_S)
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
                f"apad=pad_dur={TAIL_S}",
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
    d["seconds"] = round(d["seconds"] + TAIL_S, 3)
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
