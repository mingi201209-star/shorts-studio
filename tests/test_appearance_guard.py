"""benchmarks/appearance_guard.py records how pictures look and never decides or stops anything."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks import appearance_guard as A  # noqa: E402


def _save(path, a):
    Image.fromarray(np.uint8(a)).save(path)
    return path


def test_measures_the_extremes():
    white = A.measure(Image.new("RGB", (64, 64), "white"))
    assert white["bright_share"] == white["clipped_share"] == white["one_colour_share"] == 1.0
    assert white["grain"] == {"on": "picture", "strength": 0.0, "direction": 0.0}
    bright = A.measure(Image.new("RGB", (64, 64), (200, 200, 200)))
    assert bright["bright_share"] == 1.0 and bright["clipped_share"] == 0.0                  # bright is not clipped
    assert A.measure(Image.new("RGB", (64, 64), (150,) * 3))["bright_share"] == 0.0
    assert A.measure(Image.new("RGB", (64, 64), (250,) * 3))["clipped_share"] == 1.0
    assert A.measure(Image.new("RGB", (64, 64), "black"))["luma_mean"] == 0.0


def test_grain_tells_brushed_from_even_and_reads_the_part():
    rng = np.random.default_rng(0)
    lines = np.repeat(rng.integers(60, 120, (1, 200, 1)), 200, axis=0).repeat(3, axis=2)
    noise = np.repeat(rng.integers(60, 120, (200, 200, 1)), 3, axis=2)
    brushed, even = (A.measure(Image.fromarray(np.uint8(a)))["grain"] for a in (lines, noise))
    assert brushed["direction"] > 0.95 and even["direction"] < 0.15 and even["strength"] > 5
    half = np.full((200, 200, 3), 80)
    half[:100] = lines[:100]                                                                  # the top half: y 0.5 to 1
    im = Image.fromarray(np.uint8(half))
    assert A.measure(im, [0, 1, 0.55, 1.0])["grain"]["strength"] > 5
    assert A.measure(im, [0, 1, 0.0, 0.45])["grain"] == {"on": "part", "strength": 0.0, "direction": 0.0}
    assert A.measure(im, [0, 0.01, 0, 0.01])["grain"]["on"] == "picture"


def test_errors_and_nothing_to_measure_are_written_down(tmp_path):
    good = _save(tmp_path / "good.png", np.full((40, 40, 3), 30))
    (tmp_path / "bad.png").write_text("not a picture")
    items = [{"frame": 1, "path": good, "night": True}, {"frame": 2, "path": tmp_path / "bad.png"}, {"frame": 3, "path": tmp_path / "gone.png"},
             {"frame": 4}, {"frame": 5, "path": good, "box": "abcd"}]
    A.write(items, tmp_path)
    r = json.loads((tmp_path / A.NAME).read_text())
    assert r["status"] == "ERROR" and r["frames_measured"] == 1 and [x["status"] for x in r["frames"][1:]] == ["ERROR"] * 4
    assert r["night_luma_mean_lowest"] == 30.0 and r["report_only"] is True
    A.write([], tmp_path)
    r = json.loads((tmp_path / A.NAME).read_text())
    assert r["status"] == r["night_luma_mean_lowest"] == r["highest"]["clipped_share"] == "미측정"

    def breaks():
        yield items[0]
        raise RuntimeError("no more")
    A.write(breaks(), tmp_path)
    assert json.loads((tmp_path / A.NAME).read_text())["status"] == "ERROR"
    A.write(items, tmp_path / "no-such-folder")                                               # says so and goes on
