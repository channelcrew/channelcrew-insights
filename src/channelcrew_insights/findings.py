"""Which kinds of videos got more views, and how sure that is.

Small channels have few videos, and views jump around by luck. So a difference is only called clear when shuffling the
videos at random would hardly ever give one as big, also after allowing for the number of things that were compared.
"""

from __future__ import annotations

import datetime as dt
import random
import statistics

DAY = 86400
MIN_AGE_DAYS = 7           # younger videos are still collecting views
MIN_GROUP = 8              # videos needed on each side of a comparison
SHUFFLES = 4000
HINTS = {"question": ("Write the title as a question.", "Do not write the title as a question."),
         "number": ("Put a number in the title.", "Leave numbers out of the title."),
         "short_title": ("Keep the title under 45 characters.", "Use a fuller title of 45 characters or more.")}


def _local(ts: float) -> dt.datetime:
    return dt.datetime.fromtimestamp(ts)


def _traits(video: dict) -> dict:
    """name -> True, False, or None when unknown"""
    title, posted = video["title"], video["posted_at"]
    out = {"question": "?" in title, "number": any(c.isdigit() for c in title), "short_title": len(title) < 45,
           "under_30s": video["seconds"] < 30 if video["seconds"] else None,
           "weekend": dt.datetime.fromtimestamp(video["published"], dt.timezone.utc).weekday() >= 5 if video["published"] else None}
    for start in (0, 6, 12, 18):
        out[f"hour_{start}"] = start <= _local(posted).hour < start + 6 if posted else None
    if video["series"]:
        out[f"series_{video['series']}"] = True
    return out


NAMES = {"question": "Title is a question", "number": "Title has a number", "short_title": "Title under 45 characters",
         "under_30s": "Shorter than 30 seconds", "weekend": "Published on a weekend"}


def name(trait: str) -> str:
    if trait.startswith("hour_"):
        start = int(trait[5:])
        return f"Posted between {start:02d}:00 and {start + 6:02d}:00 (your time)"
    return f"Series: {trait[7:]}" if trait.startswith("series_") else NAMES[trait]


def _ranks(values: list[float]) -> list[float]:
    order = sorted(values)
    first, count = {}, {}
    for i, value in enumerate(order):
        first.setdefault(value, i)
        count[value] = count.get(value, 0) + 1
    return [first[v] + (count[v] - 1) / 2 for v in values]


def chance(yes: list[float], no: list[float]) -> float:
    """How often random groups of the same sizes differ at least as much (0 to 1)."""
    ranks, size = _ranks(yes + no), len(yes)
    middle = sum(ranks) / len(ranks)
    seen = abs(sum(ranks[:size]) / size - middle)
    rng, hits = random.Random(1), 0
    for _ in range(SHUFFLES):
        hits += abs(sum(rng.sample(ranks, size)) / size - middle) >= seen - 1e-9
    return (hits + 1) / (SHUFFLES + 1)


def usable(videos: list[dict]) -> tuple[list[dict], int]:
    """Videos old enough to compare, and how many were left out."""
    ok = [v for v in videos if v["views"] is not None and v["published"] and v["ts"] - v["published"] >= MIN_AGE_DAYS * DAY]
    return ok, len(videos) - len(ok)


def compare(videos: list[dict]) -> list[dict]:
    """Every trait with enough videos on both sides, clearest first."""
    old, _ = usable(videos)
    traits = [(v["views"], _traits(v)) for v in old]
    out = []
    for trait in sorted({t for _, ts in traits for t in ts}):
        in_series = trait.startswith("series_")
        yes = [views for views, ts in traits if ts.get(trait)]
        no = [views for views, ts in traits if (ts.get(trait) is False) or (in_series and trait not in ts)]
        if min(len(yes), len(no)) >= MIN_GROUP:
            out.append({"trait": trait, "name": name(trait), "yes": len(yes), "no": len(no), "yes_median": statistics.median(yes),
                        "no_median": statistics.median(no), "chance": chance(yes, no)})
    for item in out:
        item["clear"] = item["chance"] * len(out) < 0.05 and item["yes_median"] != item["no_median"]
        item["better"] = item["yes_median"] > item["no_median"]
    return sorted(out, key=lambda x: x["chance"])


def hints(found: list[dict]) -> list[str]:
    """Only clear findings about titles become advice for new drafts."""
    return [HINTS[x["trait"]][0 if x["better"] else 1] for x in found if x["clear"] and x["trait"] in HINTS]
