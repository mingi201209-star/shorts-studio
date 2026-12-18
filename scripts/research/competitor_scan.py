"""Competitor Shorts scan (YouTube Data API v3): what is taking off in our niche, and against whose usual.

The metrics follow two public tools the owner pointed at (2026-12-18), re-written here so nothing of theirs runs:
- ericosiu/ai-marketing-skills yt-competitive-analysis/analyze.py: each Short against its channel's average (x2 = outlier), and
  the words that keep coming back in the outliers' titles;
- disit-tech/viral-scout: views a day since upload, each post against its creator's MEDIAN (x3 = outlier, sturdier than the mean
  when one video dominates a channel), and the creator's percentile.

Searches are keyword searches for Shorts (videoDuration=short, the last DAYS days, by views). Each hit's channel gets its recent
uploads read for the baseline (its own median Short). The key: the session's network proxy adds it to requests to
www.googleapis.com (X-Goog-Api-Key); with YOUTUBE_API_KEY set it is sent as that header instead. Nothing is posted anywhere.

  python3 scripts/research/competitor_scan.py --out DIR [--days 365] [--query "why trucks have" ...]"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
QUERIES = [
    "why trucks have", "why cars have", "why do trucks", "how air brakes work", "truck air brakes", "hidden car feature",
    "car part you didn't know", "how car parts work animation", "how it works car 3d animation", "car engineering explained",
    "why semi trucks", "mud flaps truck", "truck wheel", "brake explained", "car mechanism", "engine explained 3d",
]
STOP = {"the", "a", "an", "i", "you", "my", "your", "this", "that", "it", "is", "are", "was", "were", "to", "in", "for", "on", "of",
        "and", "or", "how", "with", "do", "not", "dont", "can", "will", "just", "all", "but", "be", "have", "has", "from", "at", "by",
        "if", "so", "no", "what", "when", "why", "who", "which", "their", "they", "them", "me", "we", "us", "its", "been", "had",
        "did", "get", "got", "than", "into", "these", "those", "very", "more", "most", "about", "up", "out", "one", "also", "even",
        "shorts", "short", "s", "t"}


def get(endpoint: str, params: dict) -> dict:
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "competitor-scan/1.0"}
    if os.environ.get("YOUTUBE_API_KEY"):
        headers["X-Goog-Api-Key"] = os.environ["YOUTUBE_API_KEY"]
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (403, 400):
                raise SystemExit(f"YouTube API refused {endpoint}: {e.code} {e.read()[:300]!r}")
            time.sleep(2 * (i + 1))
        except urllib.error.URLError:
            time.sleep(2 * (i + 1))
    raise SystemExit(f"YouTube API {endpoint}: no answer")


def seconds(iso: str) -> int:
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def videos(ids: list[str]) -> list[dict]:
    out = []
    for i in range(0, len(ids), 50):
        out += get("videos", {"id": ",".join(ids[i:i + 50]), "part": "snippet,statistics,contentDetails"}).get("items", [])
    return out


def row(v: dict, now: datetime) -> dict:
    pub = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
    age = max((now - pub).total_seconds() / 86400, 0.5)
    st = v.get("statistics", {})
    views = int(st.get("viewCount", 0))
    return {"id": v["id"], "title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"], "channel_id": v["snippet"]["channelId"],
            "published": v["snippet"]["publishedAt"][:10], "age_days": round(age, 1), "seconds": seconds(v.get("contentDetails", {}).get("duration", "")),
            "views": views, "likes": int(st.get("likeCount", 0)), "comments": int(st.get("commentCount", 0)),
            "views_per_day": round(views / age), "url": f"https://www.youtube.com/shorts/{v['id']}"}


def baseline(channel_id: str, now: datetime) -> dict:
    """The channel's recent Shorts (up to its last 50 uploads): mean and median views, and its subscribers."""
    ch = get("channels", {"id": channel_id, "part": "contentDetails,statistics"}).get("items", [])
    if not ch:
        return {}
    up = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = get("playlistItems", {"playlistId": up, "part": "contentDetails", "maxResults": 50}).get("items", [])
    vs = [row(v, now) for v in videos([i["contentDetails"]["videoId"] for i in items])]
    shorts = [v["views"] for v in vs if 0 < v["seconds"] <= 180]
    if not shorts:
        return {}
    return {"subs": int(ch[0]["statistics"].get("subscriberCount", 0) or 0), "n_shorts": len(shorts),
            "median": statistics.median(shorts), "mean": statistics.fmean(shorts), "views": sorted(shorts)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--days", type=int, default=365)
    ap.add_argument("--per-query", type=int, default=50)
    ap.add_argument("--query", action="append")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    after = datetime.fromtimestamp(now.timestamp() - a.days * 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    found: dict[str, set] = {}
    for q in a.query or QUERIES:
        r = get("search", {"q": q, "type": "video", "videoDuration": "short", "order": "viewCount", "publishedAfter": after,
                           "part": "id", "maxResults": a.per_query, "relevanceLanguage": "en"})
        for it in r.get("items", []):
            found.setdefault(it["id"]["videoId"], set()).add(q)
        print(f"search {q!r}: {len(r.get('items', []))}", file=sys.stderr)
    rows = [row(v, now) for v in videos(sorted(found))]
    rows = [dict(r, queries=sorted(found[r["id"]])) for r in rows if 0 < r["seconds"] <= 180]
    bases = {}
    for cid in sorted({r["channel_id"] for r in rows}):
        try:
            bases[cid] = baseline(cid, now)
        except SystemExit as e:
            print(e, file=sys.stderr)
            bases[cid] = {}
    for r in rows:
        b = bases.get(r["channel_id"]) or {}
        r["channel_subs"] = b.get("subs")
        r["channel_median"] = round(b["median"]) if b else None
        r["x_median"] = round(r["views"] / b["median"], 1) if b and b["median"] else None          # viral-scout: x3 = outlier
        r["x_mean"] = round(r["views"] / b["mean"], 1) if b and b["mean"] else None                # analyze.py: x2 = outlier
        r["percentile"] = (round(100 * sum(v <= r["views"] for v in b["views"]) / len(b["views"])) if b else None)
        r["like_rate"] = round(100 * r["likes"] / r["views"], 2) if r["views"] else None
        r["outlier"] = bool(r["x_median"] and r["x_median"] >= 3.0) or bool(r["x_mean"] and r["x_mean"] >= 2.0)
    rows.sort(key=lambda r: -r["views_per_day"])
    outl = sorted([r for r in rows if r["outlier"]], key=lambda r: -(r["x_median"] or 0))
    words = Counter(w for r in outl for w in re.findall(r"[a-z']+", r["title"].lower()) if w not in STOP and len(w) > 2)
    starts = Counter(" ".join(re.findall(r"[a-z']+", r["title"].lower())[:2]) for r in outl)
    emoji = Counter(c for r in outl for c in r["title"] if ord(c) > 0x2600)
    secs = [r["seconds"] for r in outl]
    summary = {"made": now.isoformat(timespec="seconds"), "days": a.days, "queries": a.query or QUERIES, "shorts": len(rows),
               "channels": len(bases), "outliers": len(outl),
               "outlier_seconds": {"median": statistics.median(secs) if secs else None,
                                   "share_45_60": round(sum(45 <= s <= 60 for s in secs) / len(secs), 2) if secs else None},
               "title_words": words.most_common(25), "title_starts": starts.most_common(12), "title_emoji": emoji.most_common(10)}
    (a.out / "shorts.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    (a.out / "outliers.json").write_text(json.dumps(outl, indent=1, ensure_ascii=False))
    (a.out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
