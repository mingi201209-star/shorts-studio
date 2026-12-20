"""Validate the producer's approval against the successful review on the parent revision."""


def delivery_request(request, parent, changed, run, artifacts, frame_count):
    allowed = {"film", "level_c", "approved_review_run", "approved_review_sha", "res_scale", "samples", "shard"}
    if (set(request) - allowed or request.get("film") is not True or request.get("level_c") != "approved"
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
