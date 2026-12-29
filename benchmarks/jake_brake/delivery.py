"""EP.81. Validate the producer's approval against the successful review before the separate verdict and request commits. Asked only by a run
someone started by hand (workflow_dispatch with film_request): pushing the verdict or the request starts nothing (EP.78 and EP.79 each ran
hours of full-size frames on the CPU runners because the approval's push woke the film's workflow)."""

import hashlib
import re


VERDICT_PATH = "docs/episodes/ep81-level-c.json"


def _report_lines(text):
    """Only prose and headings outside Markdown code examples can carry a decision."""
    fence = None
    comment = False
    for line in text.expandtabs(4).splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = None
            continue
        # Hidden text cannot grant permission or close a visible code fence.
        if comment:
            _, end, line = line.partition("-->")
            if not end:
                continue
            comment = False
        while "<!--" in line:
            before, _, rest = line.partition("<!--")
            _, end, after = rest.partition("-->")
            comment = not end
            line = before + " " + after
        start = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if start:
            fence = start[1]
        elif not line.startswith("    ") and line.strip():
            yield line.strip()


def _check_permission(lines):
    """Require a separate, unambiguous permission section in the visible review."""
    sections = [i for i, line in enumerate(lines) if re.fullmatch(
        r"#{1,6}\s+(?:1080\s*[x×]\s*1920\s*)?본\s*렌더(?:\s*\(1080\s*[x×]\s*1920\))?"
        r"\s*(?:허락|허용|승인|판정|여부)(?:\s*여부)?", line)]
    if len(sections) != 1:
        raise ValueError("Require one full-render permission section alongside the decision heading")
    i = sections[0]
    stop = next((k for k in range(i + 1, len(lines)) if re.match(r"^#{1,6}\s", lines[k])), len(lines))
    body = " ".join(lines[i + 1:stop]).replace("*", "")
    allow = re.match(r"^(?:본\s*렌더(?:를)?\s*)?(?:허락|허용|승인)(?:합니다|됩니다)?(?:[.!。]|\s+[—–-]\s+|$)", body)
    veto = (r"불허|조건부|반려|보류|금지|(?:허락|허용|승인|시작|진행)\s*하지|"
            r"(?:시작|진행)\s*(?:할\s*수\s*없|하면\s*안|불가)")
    # Check outside the section too, including unresolved tasks in a later checklist.
    prose = "\n".join(lines).replace("*", "")
    blocked = re.search(r"본\s*렌더[^.。\n]*(?:" + veto + r")", prose)
    pending = re.search(r"필수\s*[:：]\s*(?!없음|없습니다|0건)\S|\[ \]\s*\(?필수", prose)
    # A task table names the priority in a cell of its own: "| 필수 | ... |", "| 필수(본 렌더 전) | ... |", "| 필수 1 | ... |" or
    # "| 필수 수정 | ... |". Every cell that starts with the word blocks, unless it says there is none.
    row = any(line.startswith("|") and any(re.match(r"필수(?!\s*(?:없음|0건)\s*$)(?![가-힣])", cell.strip(" *_`~"))
                                          for cell in line.strip("|").split("|"))
              for line in prose.splitlines())
    if not allow or re.search(veto, body) or blocked or pending or row:
        raise ValueError("Full-render permission must agree with the decision heading")


def delivery_request(request, parent, changed, run, artifacts, frame_count, verdict, verdict_changed):
    # Only a separately recorded decision on the exact review qualifies. Do not accept
    # a self-declared approval field, extra source changes, or a stale decision.
    if (verdict_changed != VERDICT_PATH or not isinstance(verdict, dict)
            or verdict.get("verdict") != "승인" or verdict.get("review_sha") != parent
            or verdict.get("review_run") != run["id"]):
        raise ValueError("Require an approval verdict on the reviewed SHA and run")
    # Bind the recorded decision to the exact UTF-8 review, including its original line breaks.
    # This detects a stale/mistyped digest. It is not an identity check on the writer.
    original = verdict.get("review_text")
    if (not isinstance(original, str) or not original.strip()
            or hashlib.sha256(original.encode("utf-8")).hexdigest() != verdict.get("review_sha256")):
        raise ValueError("Require the original review and matching SHA-256")
    # Require one unambiguous ATX decision heading in the original Korean report.
    lines = list(_report_lines(original))
    headings = [line for line in lines
                if re.match(r"^#{1,6}\s+최종\s*판정", line)]
    if len(headings) != 1 or not re.fullmatch(r"#{1,6}\s+최종\s*판정\s*[:：]\s*" + re.escape(verdict["verdict"]), headings[0]):
        raise ValueError("Require a unique final decision heading matching the verdict")
    _check_permission(lines)
    allowed = {"film", "approved_review_run", "approved_review_sha", "res_scale", "samples", "shard"}
    if (set(request) - allowed or request.get("film") is not True
            or changed != "examples/experiments/jake-brake-film-request.json"):
        raise ValueError("Require explicit level C approval and a dedicated full-film request")
    if (run["conclusion"] != "success" or run["head_branch"] != "ep81-jake-brake"
            or run["path"] != ".github/workflows/ep81-jake-brake-film.yml"
            or run["id"] != request["approved_review_run"]
            or not run["head_sha"] == request["approved_review_sha"] == parent
            or not any(a["name"] == "ep81-silent-review" and not a["expired"] for a in artifacts)):
        raise ValueError("Missing successful silent review on this revision")
    samples, shard = request.get("samples", 64), request.get("shard", 12)
    from benchmarks.jake_brake import jake_brake_timeline as tl

    if tl.estimated():
        raise ValueError("Require the recorded narration: the cut is still timed from the plan's estimate")
    if (frame_count != tl.frame_count() or request.get("res_scale", 1) != 1 or type(samples) is not int or samples < 64
            or type(shard) is not int or shard < 1):
        raise ValueError(f"Require {tl.frame_count()} native 1080x1920 frames with at least 64 samples")
    return dict(film=True, res_scale=1, samples=samples, shard=shard)
