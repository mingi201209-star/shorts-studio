"""EP.81 narration: Andrew's capture (examples/episodes/ep81-audio/capture, recorded on a runner by andrew-narration.yml) built into the
film's narration: the service's own silences trimmed, GAP_S between the lines, the first word at once (hook rule 4: no lead-in), and
TAIL_S at the end, where the last shot runs into the first frame (the loop).

What this film adds to EP.79's builder:
- the captions are the script's own chunks (CHUNKS), not worked out from the text;
- the first twist (line 2) has to start 4.0 to 6.0 s into the film. A line keeps its words; only the rest before it can grow (REST), and
  only by what is missing. If line 2 comes too late the line before it is shortened in the script and recorded again.

Each line's first word is timed from its sound (voice_onset): the service puts every line's first word at 0.10 s, but its sound starts
about 0.17 s later (EP.67, measured on all nine lines).

  python3 -m benchmarks.jake_brake.build_audio"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "examples/episodes/ep81-audio"
GAP_S = 0.22
ONSET_DB = -45.0  # a line's sound starts at its first 5 ms frame above this (or 40 dB under its loudest frame)
TAIL_S = 1.15  # (the last line is said, and the last shot turns on into the first frame)
JOIN = "~"
MAX_PAUSE = 0.10  # a pause inside a line longer than this is cut down to it
KEEP: dict = {(9, "out"): 0.25}  # (line, word): a longer breath after this word (the one before the name)
REST: dict = {1: 0.13}  # line: seconds of silence added after it, on top of GAP_S. Without it line 2 starts at 3.937 s (measured, 2026-12-29): the
# line, and the cut that runs 0.06 s ahead of it, both have to lie inside TWIST
TWIST = (4.0, 6.0)  # film seconds: where line 2, the first twist, has to start
CHUNK_PX = 890  # one caption row at the burned size with its widest word popped

# The script's caption chunks (inputs/ep81/script.md, section 1), with its dashes as the comma the captions write; "/" parts two captions, "|"
# the two rows of one. A line may stand here in more than one wording: the script's own cuts for a film over 60 s.
CHUNKS = {
    1: ("A 40-ton truck / rolls down | a mountain, / barely touching | its brakes.", "A 40-ton truck / rolls downhill, / barely touching | its brakes."),
    2: ("Brakes? / Lean on them / and they overheat | and fade.",),
    3: ("They turn speed / into heat. / So the engine | is slowing it, / up to 600 | horsepower.",),
    4: ("Downhill, / the wheels drive | the engine. / Each piston | squeezes / the air in | its cylinder, / squeezing air | takes work.",),
    5: ("Perfect? | Not quite. / Compressed air / is a spring. / On the way back, / it pushes | the piston / and returns | almost all / that work.",
        "Perfect? | Not quite. / Compressed air / is a spring. / It pushes | the piston back / and returns | almost all / that work."),
    6: ("Unless | the exhaust valve / opens at the top / of compression. / That's the | exhaust valve. / The air escapes, / almost none of | that work / comes back.",
        "Unless | the exhaust valve / opens at the top / of compression. / That's the | exhaust valve. / The air escapes, / almost nothing | comes back."),
    7: ("But it normally | opens / after the power | stroke, / not at the top. / The camshaft | gets / an extra lobe. / That's the | dedicated / cam lobe.",),
    8: ("That lobe opens / the valve twice: / pre-charge | on intake, / release at the top, / only when | the brake is on.", "That lobe opens / the valve twice: / pre-charge | on intake, / release at the top, / only with | the brake on."),
    9: ("Exhaust valve. / Extra lobe. / Air out. / That's a | compression-release / engine brake. / It's a Jake Brake. / And it starts / as the piston | reaches...",
        "Valve. | Lobe. / Air out. / That's a | compression-release / engine brake. / It's a Jake Brake. / And it starts / as the piston | reaches..."),
}


def _px(text: str) -> float:
    from benchmarks.hydrolock.assemble_hydro_film import CAPTION_SIZE
    from benchmarks.identity import captions

    keep, captions.SIZE = captions.SIZE, CAPTION_SIZE
    try:
        return captions.line_px(text)
    finally:
        captions.SIZE = keep


def _plain(text: str) -> str:
    return " ".join(text.replace(JOIN, " ").split())


def _wording(text: str) -> str:
    """The row-marked wording of a spoken line."""
    said = _plain(text)
    for cs in CHUNKS.values():
        for c in cs:
            if c.replace(" / ", " ").replace(" | ", " ") == said:
                return c
    raise ValueError(f"no caption chunks are written for the line {said!r}")


def caption_chunks(text: str) -> list[tuple[int, int]]:
    """[(first word, end)] of a line's caption chunks: the script's own. The service may have timed two words as one (joined with JOIN): a
    chunk then has fewer words here, and a chunk's edge never falls inside such a pair."""
    words, out, j = text.split(), [], 0
    for chunk in _wording(text).replace(" | ", " ").split(" / "):
        k, seen = j, ""
        while len(_plain(seen)) < len(chunk):
            seen = f"{seen} {words[k]}"
            k += 1
        if _plain(seen) != chunk:
            raise ValueError(f"the voice's words {_plain(seen)!r} run past the caption {chunk!r}")
        out.append((j, k))
        j = k
    return out


def tighten_words(line: int, words: list[dict]) -> tuple[list[dict], list[tuple[float, float]], float]:
    """The pause cuts of one line (pure: the timeline reads the words' film times from it): the words' new timings, the spans of
    silence cut out (capture seconds) and the time they add up to. Only silence between two words is cut (the middle of the gap)."""
    new_words, cuts, shift = [], [], 0.0
    for j, w in enumerate(words):
        new_words.append(dict(w, start=round(w["start"] - shift, 6), end=round(w["end"] - shift, 6)))
        if j + 1 < len(words):
            gap = words[j + 1]["start"] - w["end"]
            cap_s = KEEP.get((line, w["text"].strip(".,!?:").lower()), MAX_PAUSE)
            if gap > cap_s:
                a, bb = w["end"] + cap_s / 2, words[j + 1]["start"] - cap_s / 2
                cuts.append((a, bb))
                shift += bb - a
    return new_words, cuts, shift


def _tighten(cap_dir: Path) -> None:
    """Cut the voice's long pauses inside a line (after a full stop or comma) down to MAX_PAUSE. Only silence between two words is
    removed (the middle of the gap), so every word keeps its own sound; the word timings move with the cut."""
    cap = json.loads((cap_dir / "capture.json").read_text())
    for i, b in enumerate(cap["beats"], 1):
        mp3 = cap_dir / f"beat_{i:02}.mp3"
        new_words, cuts, shift = tighten_words(i, b["words"])
        if cuts:
            edges = [0.0] + [x for ab in cuts for x in ab] + [b["duration"]]
            sel = "+".join(f"between(t,{x:.4f},{y:.4f})" for x, y in zip(edges[::2], edges[1::2]))
            tmp = mp3.with_suffix(".tmp.mp3")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-af", f"aselect='{sel}',asetpts=N/SR/TB", "-c:a", "libmp3lame", "-b:a", "192k", str(tmp)], check=True)
            tmp.replace(mp3)
            b["duration"] = round(b["duration"] - shift, 3)
            b["words"] = new_words
            b["audio_sha256"] = hashlib.sha256(mp3.read_bytes()).hexdigest()
            b["tightened_pauses_s"] = round(shift, 3)
    (cap_dir / "capture.json").write_text(json.dumps(cap, indent=1))


def voice_onset(audio: Path) -> float:
    """Seconds to the first 5 ms frame of the recording louder than ONSET_DB (or 40 dB under its loudest frame, if that is louder)."""
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ar", "48000", "-ac", "1", "-f", "s16le", "-"], check=True, capture_output=True).stdout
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
    """The service can time two words as one ("600 horsepower"); the line's text is joined to match (JOIN, put back as a space in the
    captions after the build), so every caption word keeps the service's own timing."""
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


def _rows(d: dict) -> None:
    """Each caption's rows as CHUNKS breaks them (the shared builder halves a long chunk by its words)."""
    chunks = [c for b in d["beats"] for c in _wording(b["narration_en"]).split(" / ")]
    if [c.replace(" | ", " ") for c in chunks] != [c["text"].replace(r"\N", " ") for c in d["cues"]]:
        raise ValueError("the captions built are not the script's chunks")
    for cue, c in zip(d["cues"], chunks):
        cue["text"] = c.replace(" | ", r"\N")


def _rested(d: dict, raw: Path) -> None:
    """The silence REST adds after a line: put into its own recording, and into everything timed after it. The shared builder knows one gap
    for the whole film, so this is done to what it wrote; the voice itself is not touched."""
    cuts = [(d["beats"][line - 1]["end"], extra) for line, extra in sorted(REST.items())]  # (where each silence goes in, in the film's old time)
    if not cuts:
        return

    def moved(t: float, closing: bool = False) -> float:
        return round(t + sum(extra for at, extra in cuts if (t >= at - 1e-6 if closing else t > at + 1e-6)), 6)

    edges = [0.0] + [at for at, _ in cuts] + [d["seconds"]]
    graph = [f"[0:a]asplit={len(cuts) + 1}" + "".join(f"[s{i}]" for i in range(len(cuts) + 1))]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        pad = f",apad=pad_dur={cuts[i][1]}" if i < len(cuts) else ""
        graph.append(f"[s{i}]atrim={a:.6f}:{b:.6f},asetpts=PTS-STARTPTS{pad}[p{i}]")
    graph.append("".join(f"[p{i}]" for i in range(len(edges) - 1)) + f"concat=n={len(edges) - 1}:v=0:a=1[out]")
    longer = raw / "rested.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw / "narration.wav"), "-filter_complex", ";".join(graph), "-map", "[out]", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(longer)], check=True)
    longer.replace(raw / "narration.wav")
    for line, extra in REST.items():
        voice, tmp = raw / f"voice_{line:02}.wav", raw / "padded.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice), "-af", f"apad=pad_dur={extra}", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp)], check=True)
        tmp.replace(voice)
    for c in d["cues"]:
        c.update(start=moved(c["start"]), end=moved(c["end"]))
    for i, b in enumerate(d["beats"]):  # (a line's silence is its own: the line ends later, the next one starts there)
        b.update(start=moved(b["start"], True) if i else b["start"], end=moved(b["end"], True))
    d["seconds"] = round(d["seconds"] + sum(REST.values()), 3)
    d["rest_s"] = {str(line): extra for line, extra in REST.items()}


def twist_problems(line2_start: float) -> list[str]:
    """Line 2 is the first twist: 4.0 to 6.0 s into the film (owner's Studio, 2026-12-29)."""
    if line2_start < TWIST[0] - 1e-6:
        return [f"the first twist starts at {line2_start:.2f} s: too early (from {TWIST[0]:.1f} s; let the rest after line 1 grow by {TWIST[0] - line2_start:.2f} s, no more words)"]
    if line2_start > TWIST[1] + 1e-6:
        return [f"the first twist starts at {line2_start:.2f} s: too late (by {TWIST[1]:.1f} s; shorten line 1 and record it again)"]
    return []


def main() -> dict:
    from benchmarks.road_safety import curious_mechanics_audio as cma
    from benchmarks.road_safety.episode2_film import stamp

    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw"
        onsets = _joined_capture(Path(tmp) / "capture")
        cma.build(Path(tmp) / "capture", raw, 90, grouper=caption_chunks, trim=True, gap_s=GAP_S)  # (trim: the length is the voice's own)
        for f in (raw / "audio-validation.json", raw / "film.ass"):
            f.write_text(f.read_text().replace(JOIN, " "))
        d = json.loads((raw / "audio-validation.json").read_text())
        _rows(d)
        _rested(d, raw)
        for f in raw.glob("voice_*.wav"):
            shutil.copy(f, OUT / f.name)
        head = (raw / "film.ass").read_text().split("Dialogue:")[0]  # (the caption look is applied in assembly)
        (OUT / "film.ass").write_text(head + "".join(f"Dialogue: 0,{stamp(c['start'])},{stamp(c['end'])},Caption,,0,0,0,,{c['text']}\n" for c in d["cues"]))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw / "narration.wav"), "-af", f"apad=pad_dur={TAIL_S}", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(OUT / "narration.wav")], check=True)
    d["seconds"] = round(d["seconds"] + TAIL_S, 3)
    d["first_word_onsets"] = onsets  # (capture seconds: each line's first word, timed from its sound)
    d["voice_onset_s"] = voice_onset(OUT / "narration.wav")  # (film seconds: when the narration's sound starts)
    d["tail_hold_s"] = TAIL_S
    d["rate"] = json.loads((OUT / "capture/capture.json").read_text())["beats"][0]["rate"]  # (the shared builder labels every film "+5%")
    d["narration_sha256"] = hashlib.sha256((OUT / "narration.wav").read_bytes()).hexdigest()
    problems = twist_problems(d["beats"][1]["start"])
    d["first_twist"] = {"line2_start": round(d["beats"][1]["start"], 3), "window": list(TWIST), "status": "FAIL" if problems else "PASS"}
    (OUT / "audio-validation.json").write_text(json.dumps(d, indent=1))
    n = sum(len(b["narration_en"].split()) for b in d["beats"])
    return {"seconds": d["seconds"], "wpm": round(60 * n / d["seconds"], 1), "starts": [round(b["start"], 3) for b in d["beats"]], "status": d["status"], "voice_onset_s": d["voice_onset_s"],
            "first_word_onsets": onsets, "first_twist": d["first_twist"], "problems": problems}


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
