"""EP.55 subscribe tail (owner, 2026-12-08: "add a subscribe prompt"). Appends a short end card to the finished film: the hero truck
from the opening (a clean render of its frame, no captions), pushing in slowly and dimmed a little; a red SUBSCRIBE button with a bell pops up below the captions, is tapped
(it dips, a click) and turns grey, SUBSCRIBED. Andrew says the subscribe line (recorded on its own), captioned in the film's style,
word by word. The film itself is not re-rendered: its frames and mix are kept as they are; the tail is joined after them.

  python -m benchmarks.pedal.subscribe_tail --film FILM.mp4 --mix MIX.wav --voice-dir CAPTURE_DIR --out DIR"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from benchmarks.guardrail_end.terminal_sfx import SR, _band_noise, _env, db, limit, lufs, read_wav, write_wav
from benchmarks.identity import captions
from benchmarks.pedal import pedal_timeline as tl

W, H, FPS = 1080, 1920, tl.FPS
LEAD, HOLD = 0.15, 0.7                       # silence before the line; the button's hold after it
HERO_FRAME = 150                             # A1-truck (v2: 4.46-6.64 s), late in its push-in
CAPTION_SIZE, CAPTION_BOTTOM = 92, 1180      # the film's caption look (assemble_pedal_film.caption_style)
YELLOW = (255, 214, 0)
RED = (230, 33, 23)


def _ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def _back(u):
    """Ease-out with a little overshoot: the button pops."""
    u = min(1.0, max(0.0, u))
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def button(im: Image.Image, t: float, tap_t: float) -> Image.Image:
    """The red SUBSCRIBE pill with a bell; it pops in, dips when tapped and turns grey: SUBSCRIBED."""
    pop = _back(t / 0.35)
    if pop <= 0.01:
        return im
    tapped = t >= tap_t
    dip = 1.0 - 0.08 * math.sin(math.pi * min(1.0, max(0.0, (t - tap_t) / 0.18))) if t >= tap_t else 1.0
    s = pop * dip
    font = ImageFont.truetype(str(captions.FONT_FILE), int(78 * s))
    label = "SUBSCRIBED" if tapped else "SUBSCRIBE"
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    tw = d.textlength(label, font=font)
    bell = 70 * s
    pw, ph = tw + bell + 150 * s, 150 * s
    cx, cy = W / 2, 1440
    box = [cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2]
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([box[0], box[1] + 14 * s, box[2], box[3] + 14 * s], radius=ph / 2, fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(18)))
    d.rounded_rectangle(box, radius=ph / 2, fill=((90, 90, 90) if tapped else RED) + (255,))
    # the bell
    bx, by = box[0] + 60 * s + bell / 2, cy
    d.pieslice([bx - bell / 2, by - bell / 2, bx + bell / 2, by + bell / 2 + 10 * s], 180, 360, fill=(255, 255, 255, 255))
    d.rectangle([bx - bell / 2, by + 2 * s, bx + bell / 2, by + 16 * s], fill=(255, 255, 255, 255))
    d.ellipse([bx - 9 * s, by + 14 * s, bx + 9 * s, by + 30 * s], fill=(255, 255, 255, 255))
    d.text((bx + bell / 2 + 30 * s, cy - 78 * s * 0.62), label, font=font, fill=(255, 255, 255, 255))
    im = Image.alpha_composite(im, layer)
    k = (t - tap_t) / 0.4
    if 0.0 <= k < 1.0:                                                # a soft ring where it was tapped (its own layer)
        ring = Image.new("RGBA", im.size, (0, 0, 0, 0))
        r = 60 + 120 * k
        ImageDraw.Draw(ring).ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, int(200 * (1 - k))), width=8)
        im = Image.alpha_composite(im, ring)
    return im


def caption(im: Image.Image, text: str) -> Image.Image:
    """One caption cue in the film's look: heavy white text, black outline, bottom at 1180 px."""
    if not text:
        return im
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(captions.FONT_FILE), CAPTION_SIZE)
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, CAPTION_BOTTOM - CAPTION_SIZE * 1.15), text, font=font, fill=(255, 255, 255, 255), stroke_width=8,
           stroke_fill=(0, 0, 0, 255))
    return im


def cues(words: list[dict], per: int = 2) -> list[tuple]:
    out = []
    for i in range(0, len(words), per):
        g = words[i:i + per]
        nxt = words[i + per]["start"] if i + per < len(words) else g[-1]["end"] + HOLD
        out.append((LEAD + g[0]["start"], LEAD + nxt, " ".join(w["text"] for w in g)))
    return out


def _click():
    n = int(0.08 * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 2200 * t) * 0.5 + 0.5 * np.sin(2 * np.pi * 1300 * t)) * np.exp(-t / 0.012)


def build(film: Path, mix: Path, voice_dir: Path, out: Path, hero_png: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    cap = json.loads((voice_dir / "capture.json").read_text())
    beat = cap["beats"][0]
    voice_mp3 = voice_dir / "beat_01.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(voice_mp3), "-ac", "1", "-ar", str(SR), str(out / "voice.wav")], check=True)
    voice = read_wav(out / "voice.wav")
    secs = LEAD + len(voice) / SR + HOLD
    n = int(round(secs * FPS))
    secs = n / FPS
    words = beat["words"]
    tap_t = LEAD + words[0]["end"] + 0.15                              # tapped right after "Subscribe"
    pop_t = LEAD
    # the picture: the hero frame from the film, pushing in, dimmed a little
    hero = Image.open(hero_png).convert("RGB").resize((W, H), Image.LANCZOS)
    frames = out / "tail-frames"
    frames.mkdir(exist_ok=True)
    cs = cues(words)
    for i in range(n):
        t = i / FPS
        z = 1.0 + 0.06 * t / secs
        im = hero.resize((round(W * z), round(H * z)), Image.LANCZOS)
        im = im.crop(((im.width - W) // 2, (im.height - H) // 2, (im.width - W) // 2 + W, (im.height - H) // 2 + H))
        im = Image.blend(im, Image.new("RGB", (W, H)), 0.25).convert("RGBA")
        im = button(im, t - pop_t, tap_t - pop_t)
        txt = next((c[2] for c in cs if c[0] <= t < c[1]), "")
        im = caption(im, txt)
        im.convert("RGB").save(frames / f"f_{i:04d}.png")
    # the sound: the line, the click at the tap, a soft whoosh as the button pops, the film's drone fading out
    a = np.zeros(int(round(secs * SR)))
    i0 = int(LEAD * SR)
    a[i0:i0 + len(voice)] += voice[: len(a) - i0]
    k = int(0.25 * SR)
    j = int(pop_t * SR)
    a[j:j + k] += db(-24) * _band_noise(k, 400, 4000, np.random.default_rng(55)) * _env(k, 0.03, 0.1)
    c = _click()
    j = int(tap_t * SR)
    a[j:j + len(c)] += db(-14) * c[: len(a) - j]
    t = np.arange(len(a)) / SR
    a += db(-36) * (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t + 0.5)) * np.clip(1 - t / secs, 0, 1)
    film_mix = read_wav(mix)
    v_lufs, _ = lufs(mix)
    write_wav(out / "tail.wav", limit(a))
    t_lufs, _ = lufs(out / "tail.wav")
    a = limit(a * db(v_lufs - t_lufs), ceiling_db=-2.0)                # the tail as loud as the film
    film_n = int(round(tl.frame_count() / FPS * SR))
    full = np.concatenate([np.pad(film_mix, (0, max(0, film_n - len(film_mix))))[:film_n], a])
    write_wav(out / "mix-with-tail.wav", full)
    video = out / "pedal-film-subscribe-1080x1920.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(film), "-framerate", str(FPS), "-i", str(frames / "f_%04d.png"),
                    "-i", str(out / "mix-with-tail.wav"),
                    "-filter_complex", "[0:v]setpts=PTS-STARTPTS[a];[1:v]format=yuv420p,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]",
                    "-map", "[v]", "-map", "2:a", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(video)], check=True)
    probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(video)],
                                      capture_output=True, text=True, check=True).stdout)
    vs = next(s for s in probe["streams"] if s["codec_type"] == "video")
    m_lufs, tp = lufs(out / "mix-with-tail.wav")
    report = {"tail_seconds": round(secs, 3), "tail_frames": n, "film_frames": tl.frame_count(), "frames": int(vs["nb_read_frames"]),
              "seconds": round((tl.frame_count() + n) / FPS, 3), "line": beat["text"], "tap_s": round(tap_t, 3), "mix_lufs": m_lufs,
              "mix_true_peak_dbfs": tp, "status": "PASS" if int(vs["nb_read_frames"]) == tl.frame_count() + n and (tl.frame_count() + n) / FPS <= 45.0 else "FAIL"}
    (out / "subscribe-tail-report.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--film", type=Path, required=True)
    p.add_argument("--mix", type=Path, required=True)
    p.add_argument("--voice-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--hero", type=Path, required=True, help="render_pedal_film.py's frame HERO_FRAME, clean (no captions or overlay)")
    a = p.parse_args()
    print(json.dumps(build(a.film, a.mix, a.voice_dir, a.out, a.hero)))
