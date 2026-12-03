"""Long-form 2 (Artemis I's return): the claims model, the timeline (every line shown, eight minutes or more), the sound."""
from benchmarks.lf02_moon import model as m
from benchmarks.lf02_moon import shield_maps as sm
from benchmarks.lf02_moon import timeline as tl


def test_claims_model_passes():
    r = m.reentry_gate()
    assert r["status"] == "PASS", r["problems"]
    assert m.skip_altitude_ft(0.0) == m.EI_FT and m.skip_altitude_ft(0.45) > m.skip_altitude_ft(0.18)   # it dives, then climbs


def test_timeline():
    assert tl.check() == []
    assert tl.total_seconds() >= 480.0                         # mid-roll ads need eight minutes
    segs = tl.segments()
    assert segs[0]["t0"] == 0.0 and abs(segs[-1]["t1"] - tl.total_seconds()) < 1e-6
    assert all(a["t1"] == b["t0"] for a, b in zip(segs, segs[1:]))


def test_char_loss_counts():
    assert len(sm.spots(103, 103)) == 103 and len(sm.spots(9, 9)) == 9
    assert all(x * x + y * y <= sm.RIM ** 2 for x, y, _ in sm.spots(103, 103))


def test_sound_renders():
    import numpy as np
    from benchmarks.lf02_moon import sfx
    s = tl.segments()[0]
    x, ev = sfx.segment_sound(s, np.random.default_rng(0))
    assert len(x) == int(round((s["t1"] - s["t0"]) * sfx.SR)) and np.isfinite(x).all()


def test_footage_manifest_and_graphics():
    from PIL import Image
    from benchmarks.lf02_moon import footage
    from benchmarks.longform import archive, graphics
    assert all(c["asset"] in footage.ASSETS and len(footage.ASSETS[c["asset"]]["sha256"]) == 64 for c in footage.CLIPS.values())
    used = {s["kind"] for s in tl.segments() if s["set"] == "nasa"}
    assert used <= set(footage.CLIPS)
    x, y, w, h = archive._crop_px((1280, 720), (0.1, 0.2, 0.9, 1.0))
    assert abs(w / h - 16 / 9) < 0.01 and x >= 0 and y >= 0 and x + w <= 1280 and y + h <= 720
    im = Image.new("RGB", (480, 270), (30, 40, 50))
    out = graphics.draw(im, [{"type": "label", "text": "Heat shield", "at": (0.5, 0.5), "box": (0.7, 0.3), "t0": 0.0},
                             {"type": "hud", "mph": (24600, 24500), "alt_ft": (400000, 390000), "t0": 0.0}], 1.0, 3.0)
    assert out.size == im.size and out.tobytes() != im.tobytes()


def test_score():
    import numpy as np
    from benchmarks.longform import score
    m = score.render(48000 * 8, [(0.0, 8.0, ["Dm", "Bb"], 0.7, 90)], drops=[6.0], swells=[5.0])
    assert np.isfinite(m).all() and np.max(np.abs(m)) <= 0.71
    assert np.max(np.abs(m[int(5.2 * 48000):int(6.1 * 48000)])) < 1e-6          # silent before the twist


def test_accepted_renderer_versions_match_their_commits():
    """Every earlier renderer version the assembler accepts is the hash of the sources at its commit, and only the declared files
    changed since (so frames of shots not rendered again are what the current sources would draw)."""
    import hashlib
    import json
    import subprocess
    from pathlib import Path
    here = Path(__file__).resolve().parents[1] / "benchmarks/lf02_moon"
    vers = json.loads((here / "renderer-versions.json").read_text())
    for sha, commit in vers["accepted_commit"].items():
        assert sha in vers["accepted"]
        try:
            names = subprocess.run(["git", "ls-tree", "--name-only", commit, "benchmarks/lf02_moon/"], capture_output=True, text=True, check=True).stdout.split()
        except (subprocess.CalledProcessError, FileNotFoundError):
            import pytest
            pytest.skip("the commit is not in this checkout's history")
        names = sorted(n.split("/")[-1] for n in names if n.endswith(".py"))
        h = hashlib.sha256()
        for n in names:
            h.update(n.encode() + subprocess.run(["git", "show", f"{commit}:benchmarks/lf02_moon/{n}"], capture_output=True, check=True).stdout)
        assert h.hexdigest() == sha
        now = sorted(f.name for f in here.glob("*.py"))
        changed = [n for n in sorted(set(names) | set(now)) if n not in names or n not in now
                   or subprocess.run(["git", "show", f"{commit}:benchmarks/lf02_moon/{n}"], capture_output=True).stdout != (here / n).read_bytes()]
        assert set(changed) <= set(vers["changed_since"]), changed
