"""Validate the producer's approval against the successful review before the separate verdict and request commits."""

import hashlib
import re


VERDICT_PATH = "docs/episodes/ep72-level-c.json"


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
    headings = [line.strip() for line in original.splitlines()
                if re.match(r"^#{1,6}\s+최종\s*판정", line.strip())]
    if len(headings) != 1 or not re.fullmatch(r"#{1,6}\s+최종\s*판정\s*[:：]\s*" + re.escape(verdict["verdict"]), headings[0]):
        raise ValueError("Require a unique final decision heading matching the verdict")
    allowed = {"film", "approved_review_run", "approved_review_sha", "res_scale", "samples", "shard"}
    if (set(request) - allowed or request.get("film") is not True
            or changed != "examples/experiments/muffler-film-request.json"):
        raise ValueError("Require explicit level C approval and a dedicated full-film request")
    if (run["conclusion"] != "success" or run["head_branch"] != "ep72-muffler-drain"
            or run["path"] != ".github/workflows/ep72-muffler-film.yml"
            or run["id"] != request["approved_review_run"]
            or not run["head_sha"] == request["approved_review_sha"] == parent
            or not any(a["name"] == "ep72-silent-review" and not a["expired"] for a in artifacts)):
        raise ValueError("Missing successful silent review on this revision")
    samples, shard = request.get("samples", 64), request.get("shard", 12)
    if (frame_count != 1237 or request.get("res_scale", 1) != 1 or type(samples) is not int or samples < 64
            or type(shard) is not int or shard < 1):
        raise ValueError("Require 1237 native 1080x1920 frames with at least 64 samples")
    return dict(film=True, res_scale=1, samples=samples, shard=shard)
