"""The still check's sheets and verdict (benchmarks/still_check.py writes DIR/still-check.json and the panels).

For each key frame one sheet, 1080 wide: a header (the frame, its shot, what it is checked for, the clips, the subject's share in the
picture, the part's share in view), then two rows of four 270x480 panels: CAMERA, FRONT, SIDE, TOP solid, then the same four in
wireframe. Drawn on the CAMERA picture: the caption's band (where the words will sit), the subject's box (cyan) and the part's box
(yellow). Also DIR/still-sheet.png (every key frame, one under another), a half-size JPEG of it, DIR/still-check-report.json and
DIR/summary.md. Exits 1 when a check fails: no_clipping, no_floating (benchmarks/part_contact.py: a renderer made after EP.70
without a contact check fails it), opening_hook, part_visible, say_show or realism (from DIR/still-scan.json when the checks ran in a
process of their own, or merged from DIR/still-scan-I.json when they ran in N: a missing one fails no_clipping).

When the key frames were rendered in N jobs (still-check-I.json) they are put together first and judged once, as one board; a missing,
repeated or odd shard fails. --stills-only: the checks without rendering were left out on request, so nothing is judged: the sheets,
and "판정 아님" where a verdict would be. The run also writes appearance.json (benchmarks/appearance_guard.py), which decides nothing.

  python -m benchmarks.still_sheet DIR [--stills-only]"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from benchmarks import appearance_guard
from benchmarks import part_contact as PC
from benchmarks.realism.params import realism_rule
from benchmarks import say_show as SS

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "assets/fonts/InterDisplay-Black.otf"
PANEL = (270, 480)
HEAD = 96
FILM_H = 1920
CAPTION_BAND, CAPTION_BAND_LOW = (880, 1200), (1160, 1480)     # assemble_hydro_film's (tests/test_still_check.py keeps them equal)
ORDER = [("camera_solid", "CAMERA"), ("front_solid", "FRONT"), ("side_solid", "SIDE"), ("top_solid", "TOP"),
         ("camera_wire", "CAMERA wire"), ("front_wire", "FRONT wire"), ("side_wire", "SIDE wire"), ("top_wire", "TOP wire")]
GATES = ("no_clipping", PC.GATE, "opening_hook", "part_visible", SS.GATE)
RED, GREEN, CYAN, YELLOW, WHITE = (255, 70, 60), (90, 220, 120), (60, 230, 255), (255, 214, 0), (240, 240, 240)
ORANGE = (255, 150, 40)
NOT_JUDGED = "판정 아님"
BOARD = "board_shards"
SAME = ("renderer", "size", "fps", "frame_count", "trees", "fx", "realism", "key_all")     # every shard of a board: one scene
MAGENTA = (255, 60, 255)


def font(px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT), px)


def _box(d: ImageDraw.ImageDraw, box, colour, x0: int, y0: int) -> None:
    """A [x0, x1, y0, y1] box in 0..1 view coordinates (y up) on a panel at (x0, y0)."""
    if not box or box == [0.0, 0.0, 0.0, 0.0]:
        return
    bx0, bx1, by0, by1 = box
    xa, xb = x0 + bx0 * PANEL[0], x0 + bx1 * PANEL[0]
    ya, yb = y0 + (1 - by1) * PANEL[1], y0 + (1 - by0) * PANEL[1]
    d.rectangle([max(x0 - 2, xa), max(y0 - 2, ya), min(x0 + PANEL[0] + 1, xb), min(y0 + PANEL[1] + 1, yb)], outline=colour, width=2)


def _box_ok(box) -> bool:
    return bool(box) and box != [0.0, 0.0, 0.0, 0.0]


def under_captions(row: dict) -> tuple[str, float] | None:
    """What the words could hide: the share of the part's box height (a part shot), else of the subject's box, inside the
    caption band of the frame's shot, in the film's pixels (boxes [x0, x1, y0, y1] in 0..1, y up). The band is the most two
    lines take, so this is the worst case; a one-line caption takes its lower half."""
    key, what = ("part_box", "part") if _box_ok(row.get("part_box")) else ("subject_box", "subject")
    box = row.get(key)
    if not _box_ok(box):
        return None
    top, bottom = (1 - box[3]) * FILM_H, (1 - box[2]) * FILM_H
    lo, hi = CAPTION_BAND_LOW if row.get("caption_low") else CAPTION_BAND
    return what, round(max(0.0, min(bottom, hi) - max(top, lo)) / max(bottom - top, 1e-6), 3)


def sheet(row: dict, base: Path) -> Image.Image:
    im = Image.new("RGB", (4 * PANEL[0], HEAD + 2 * PANEL[1]), (12, 12, 14))
    d = ImageDraw.Draw(im, "RGBA")
    big, small = font(26), font(17)
    title = f"frame {row['frame'] + 1} (index {row['frame']})  {row['segment']}  [{row['set']}]"
    if row.get("card"):
        title += f"  card {row['card']}"
    d.text((12, 8), title, font=big, fill=WHITE)
    d.text((12, 40), row["label"], font=small, fill=(200, 200, 200))
    bits = [("no clips" if not row["clips"] else "CLIPS: " + ", ".join(row["clips"][:3]), RED if row["clips"] else GREEN)]
    if row.get("gaps") is not None:
        bits.append(("seated" if not row["gaps"] else "GAPS: " + "; ".join(row["gaps"][:2]), MAGENTA if row["gaps"] else GREEN))
    if row.get("subject_inside") is not None:
        bits.append((f"subject {row['subject_inside']:.0%} in frame, {row['subject_width']:.0%} wide", CYAN))
    if row.get("part_visible") is not None:
        bits.append((f"{row['part']}: {row['part_visible']:.0%} in view", YELLOW))
    uc = under_captions(row)
    if uc and uc[1]:
        bits.append((f"caption band over {uc[1]:.0%} of the {uc[0]}", ORANGE))
    x = 12
    for text, colour in bits:
        d.text((x, 66), text, font=small, fill=colour)
        x += int(d.textlength(text, font=small)) + 24
    for i, (key, name) in enumerate(ORDER):
        px, py = (i % 4) * PANEL[0], HEAD + (i // 4) * PANEL[1]
        path = base / row["panels"][key]
        if path.exists():
            im.paste(Image.open(path).convert("RGB").resize(PANEL), (px, py))
        else:
            d.text((px + 10, py + 200), "missing", font=big, fill=RED)
        if key == "camera_solid":
            lo, hi = CAPTION_BAND_LOW if row.get("caption_low") else CAPTION_BAND
            d.rectangle([px, py + lo * PANEL[1] / FILM_H, px + PANEL[0] - 1, py + hi * PANEL[1] / FILM_H], fill=(255, 255, 255, 46),
                        outline=(255, 255, 255, 150))
            d.text((px + 6, py + lo * PANEL[1] / FILM_H + 2), "captions", font=font(13), fill=(255, 255, 255, 200))
            _box(d, row.get("subject_box"), CYAN, px, py)
            _box(d, row.get("part_box"), YELLOW, px, py)
        d.rectangle([px, py, px + 8 + int(d.textlength(name, font=small)) + 8, py + 24], fill=(0, 0, 0, 150))
        d.text((px + 8, py + 3), name, font=small, fill=WHITE)
        d.line([(px, py), (px, py + PANEL[1])], fill=(12, 12, 14), width=2)
    d.line([(0, HEAD + PANEL[1]), (im.width, HEAD + PANEL[1])], fill=(12, 12, 14), width=2)
    return im


def scan_report(out: Path) -> dict | None:
    """The checks without rendering: DIR/still-scan.json, or its shards DIR/still-scan-I.json merged (clipping over all of them;
    the opening and the parts' views from shard 0); None when the checks ran inside the render's process."""
    shards = sorted(out.glob("still-scan-*.json"))
    if not shards:
        one = out / "still-scan.json"
        return json.loads(one.read_text()) if one.exists() else None
    parts = [json.loads(q.read_text()) for q in shards]
    n = max(int(q.get("shard", [0, 1])[1]) for q in parts)
    got = sorted(int(q.get("shard", [-1])[0]) for q in parts)
    nc = [q["no_clipping"] for q in parts if "no_clipping" in q]
    problems = sorted((x for g in nc for x in g.get("problems", [])),
                      key=lambda x: int(m.group(1)) if (m := re.match(r"frame (\d+)", x)) else -1)
    merged = {"no_clipping": {"status": "FAIL" if any(g.get("status") == "FAIL" for g in nc) else "PASS",
                              "frames_checked": sum(int(g.get("frames_checked", 0)) for g in nc), "every": nc[0].get("every") if nc else None,
                              "left_out_for_time": sum(int(g.get("left_out_for_time", 0)) for g in nc),
                              "cuts_left_out": sum(int(g.get("cuts_left_out", 0)) for g in nc),
                              "budget": nc[0].get("budget") if nc else None, "problems": problems[:20]}}
    if got != list(range(n)):
        merged["no_clipping"]["status"] = "FAIL"
        merged["no_clipping"]["problems"].insert(0, f"scan shards {got} of {n}: one is missing (its Blender failed?)")
    fl = [q[PC.GATE] for q in parts if PC.GATE in q]
    if fl:
        if all(g.get("missing") for g in fl):
            merged[PC.GATE] = fl[0]
        else:
            done = [g for g in fl if not g.get("missing")]
            checked = sum(int(g.get("frames_checked", 0)) for g in done)
            gp = sorted((x for g in done for x in g.get("problems", []) if x.startswith("frame ")),
                        key=lambda x: int(m.group(1)) if (m := re.match(r"frame (\d+)", x)) else -1)
            merged[PC.GATE] = {"status": "FAIL" if any(g.get("status") == "FAIL" for g in done) or got != list(range(n))
                               else "PASS" if checked else "SKIP", "frames_checked": checked,
                               "left_out_for_time": sum(int(g.get("left_out_for_time", 0)) for g in done), "problems": gp[:20]}
            if got != list(range(n)):
                merged[PC.GATE]["problems"].insert(0, f"scan shards {got} of {n}: one is missing (its Blender failed?)")
    for k in ("opening_hook", "part_visible"):
        merged.update({k: q[k] for q in parts if k in q})
    secs = [q.get("seconds", {}).get("total") for q in parts]
    merged["seconds"] = {"total": max((x for x in secs if x is not None), default=None), "shards": secs}
    return merged


def board_report(out: Path) -> tuple[dict, list[str]]:
    """The renders' report and what is wrong with its shards: DIR/still-check.json, or DIR/still-check-I.json put together."""
    shards = sorted((int(m.group(1)), q) for q in out.glob("still-check-*.json") if (m := re.fullmatch(r"still-check-(\d+)\.json", q.name)))
    if not shards:
        return json.loads((out / "still-check.json").read_text()), []
    parts = [json.loads(q.read_text()) for _i, q in shards]
    problems, first = [], parts[0]
    n = max(int(p["key_shard"][1]) for p in parts)
    got = sorted(int(p["key_shard"][0]) for p in parts)
    if got != list(range(n)):
        problems.append(f"board shards {got} of {n}: one is missing or repeated")
    if any(int(p["key_shard"][1]) != n for p in parts):
        problems.append("the shards split the board into different numbers of parts")
    for k in SAME:
        if any(p.get(k) != first.get(k) for p in parts):
            problems.append(f"the shards differ in {k}")
    rows = sorted((r for p in parts for r in p["key_frames"]), key=lambda r: r["frame"])
    frames = [r["frame"] for r in rows]
    if twice := sorted({f for f in frames if frames.count(f) > 1}):
        problems.append(f"key frames rendered twice: {twice[:10]}")
    if lost := sorted(set(first["key_all"]) - set(frames)):
        problems.append(f"key frames missing: {lost[:10]}")
    if odd := sorted(set(frames) - set(first["key_all"])):
        problems.append(f"key frames nobody asked for: {odd[:10]}")
    if gone := [r["frame"] for r in rows if not all((out / q).is_file() for q in r["panels"].values())]:
        problems.append(f"key frames without all their pictures: {gone[:10]}")
    secs = [p.get("seconds", {}).get("total") for p in parts]
    rep = {k: v for k, v in first.items() if k not in ("key_shard", "key_all")}
    rep.update({k: p[k] for k in (SS.GATE,) for p in parts if k in p})
    rep.update(key_frames=rows, seconds={"total": max((s for s in secs if s is not None), default=None), "shards": secs})
    return rep, problems


def not_judged(rep: dict, v: dict) -> dict:
    """A --stills-only run's report: no gate has a status, whatever was measured on the way."""
    why = "stills_only: the checks without rendering were not run"
    return {**v, "status": NOT_JUDGED, "stills_only": True, "failed": [],
            "gates": {k: {"status": NOT_JUDGED, "problems": [], "note": why} for k in v["gates"]},
            "warnings": v["warnings"] + [f"frame {r['frame']} ({r['segment']}): parts clip: {', '.join(r['clips'][:4])}"
                                         for r in rep["key_frames"] if r["clips"]]}


def verdict(rep: dict) -> dict:
    gates = {k: rep.get(k, {"status": "SKIP", "problems": ["not run"]}) for k in GATES}
    gates[PC.GATE] = PC.contact_rule(rep.get("renderer", ""), rep.get(PC.GATE))     # EP.71 on: parts seated, nothing floats
    gates[SS.GATE] = SS.say_show_rule(rep.get("renderer", ""), rep.get(SS.GATE))
    gates["realism"] = realism_rule(rep.get("renderer", ""), rep.get("realism"))     # EP.70 on: built with benchmarks/realism
    failed = [k for k, v in gates.items() if v.get("status") == "FAIL"]
    rows = [{**{k: r.get(k) for k in ("frame", "label", "segment", "clips", "gaps", "subject_inside", "part", "part_visible")},
             "under_captions": under_captions(r)} for r in rep["key_frames"]]
    covered = [f"frame {r['frame'] + 1} (index {r['frame']}, {r['segment']}): the caption band covers {r['under_captions'][1]:.0%} of "
               f"the {r['under_captions'][0]}'s height (two lines' worth; look at the CAMERA panel)"
               for r in rows if r["under_captions"] and r["under_captions"][1]]
    return {"status": "FAIL" if failed else "PASS", "failed": failed, "gates": gates, "seconds": rep.get("seconds"),
            "key_frames": rows, "warnings": rep.get("warnings", []) + covered}


def summary(rep: dict, v: dict) -> str:
    secs = rep.get("seconds") or {}
    scan = secs.get("scan")
    n = len(scan.get("shards") or [None]) if isinstance(scan, dict) else 1
    took = (f"renders {secs['render'].get('total')} s, checks {scan.get('total')} s at the same time"
            + (f" (in {n} processes)" if n > 1 else "")
            if isinstance(secs.get("render"), dict) and isinstance(scan, dict) else f"{secs.get('total')} s")
    lines = [f"## Still check: {v['status']}", "",
             f"{rep['renderer']}: {len(rep['key_frames'])} key frames at {rep['size'][0]}x{rep['size'][1]}; Blender {took}", "",
             "| check | status | problems |", "|---|---|---|"]
    for k, g in v["gates"].items():
        note = f" ({g['note']})" if g.get("note") else ""
        lines.append(f"| {k} | {g.get('status')}{note} | {'; '.join(g.get('problems', [])[:5]) or '-'} |")
    nc = v["gates"].get("no_clipping", {})
    if nc.get("frames_checked") is not None:
        done, left, every = nc["frames_checked"], nc.get("left_out_for_time") or 0, nc.get("every")
        if left:
            cuts = f", {nc['cuts_left_out']} of them shots' first or last frames" if nc.get("cuts_left_out") else ""
            lines += ["", f"Clipping checked on {done} of {done + left} frames (the key frames, each shot's first and last frame, every "
                          f"{every} frames): {left} left out to keep within {nc.get('budget'):g} s{cuts}; the full preview checks "
                          f"every frame."]
        else:
            lines += ["", f"Clipping checked on {done} frames: the key frames, each shot's first and last frame and every {every} frames."]
    lines += ["", "| frame | shot | for | clips | subject in frame | part in view | under the captions |", "|---|---|---|---|---|---|---|"]
    for r, k in zip(rep["key_frames"], v["key_frames"]):
        si = "-" if r.get("subject_inside") is None else f"{r['subject_inside']:.0%}"
        pv = "-" if r.get("part_visible") is None else f"{r['part']}: {r['part_visible']:.0%}"
        uc = f"{k['under_captions'][1]:.0%} of the {k['under_captions'][0]}" if k["under_captions"] and k["under_captions"][1] else "-"
        lines.append(f"| {r['frame']} | {r['segment']} | {r['label']} | {', '.join(r['clips']) or 'none'} | {si} | {pv} | {uc} |")
    for w in v["warnings"]:
        lines += ["", f"warning: {w}"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    out, stills_only = Path(argv[0]), "--stills-only" in argv[1:]
    rep, board_problems = board_report(out)
    sc = scan_report(out)
    if sc is None and "shards" in (rep.get("seconds") or {}) and not stills_only:
        board_problems.append("the checks without rendering are missing (their job failed?)")
    if sc is not None:                                         # the checks without rendering, run beside the renders (CI)
        rep.update({k: sc[k] for k in GATES if k in sc})
        rep["seconds"] = {"render": rep.get("seconds"), "scan": sc.get("seconds")}
    sheets = []
    for r in rep["key_frames"]:
        im = sheet(r, out)
        im.save(out / f"still-sheet-{r['frame']:05d}.png")
        sheets.append(im)
    whole = Image.new("RGB", (sheets[0].width, sum(s.height for s in sheets)), (12, 12, 14))
    y = 0
    for s in sheets:
        whole.paste(s, (0, y))
        y += s.height
    whole.save(out / "still-sheet.png")
    whole.resize((whole.width // 2, whole.height // 2), Image.LANCZOS).save(out / "still-sheet-half.jpg", quality=82)
    v = verdict(rep)
    if stills_only:
        v = not_judged(rep, v)
    if board_problems:                                         # not a board: a failure, also of a run that judges nothing
        v["status"] = "FAIL"
        v["failed"].append(BOARD)
        v["gates"][BOARD] = {"status": "FAIL", "problems": board_problems}
    (out / "still-check-report.json").write_text(json.dumps(v, indent=1))
    (out / "summary.md").write_text(summary(rep, v))
    print(f"STILL_CHECK {v['status']} " + json.dumps({k: g.get("status") for k, g in v["gates"].items()}))
    for k in v["failed"]:
        for p in v["gates"][k].get("problems", [])[:10]:
            print(f"  {k}: {p}")
    appearance_guard.write(({"frame": r["frame"], "segment": r["segment"], "box": r.get("part_box"), "path": out / r["panels"]["camera_solid"]}
                            for r in rep["key_frames"]), out)
    return 1 if v["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
