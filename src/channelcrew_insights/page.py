"""The dashboard: one local file that contacts nothing."""

from __future__ import annotations

import datetime as dt
import html
from pathlib import Path

from channelcrew_core.config import resolve
from channelcrew_core.db import DB

from . import findings, numbers

STYLE = """:root{color-scheme:light dark;--page:#f6f6f6;--card:#fff;--ink:#191919;--soft:#666;--bar:#257de0;--line:#e3e3e3}
@media(prefers-color-scheme:dark){:root{--page:#101010;--card:#191919;--ink:#efefef;--soft:#9c9c9c;--bar:#338ced;--line:#333}}
body{font:16px/1.45 system-ui,sans-serif;margin:0;padding:24px;background:var(--page);color:var(--ink)}main{max-width:980px;margin:auto}
section{background:var(--card);border-radius:12px;padding:20px;margin:0 0 20px}h1{font-size:26px}h2{font-size:21px;margin:0 0 4px}h3{font-size:16px;margin:24px 0 8px}
p{margin:6px 0}.soft{color:var(--soft)}.tiles{display:flex;flex-wrap:wrap;gap:28px;margin:14px 0}.tiles b{display:block;font-size:26px;font-weight:600}
.bars{display:grid;grid-template-columns:minmax(120px,38%) 1fr;gap:8px 12px;align-items:center}.bars span{overflow-wrap:anywhere}
.bar{display:flex;align-items:center;gap:8px}.bar i{height:18px;background:var(--bar);border-radius:0 4px 4px 0;min-width:2px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:7px 12px 7px 0;border-bottom:1px solid var(--line);vertical-align:top}
.n{text-align:right;font-variant-numeric:tabular-nums}summary{cursor:pointer;margin-top:18px}"""


def _num(value, end: str = "") -> str:
    return "–" if value is None else f"{value:,.0f}{end}"


def _row(cells: list, tag: str = "td") -> str:
    return "<tr>" + "".join(f"<{tag}{' class=n' if n else ''}>{html.escape(str(text))}</{tag}>" for text, n in cells) + "</tr>"


def verdict(item: dict) -> str:
    if not item["clear"]:
        return "No clear difference yet"
    return "Clearly more views" if item["better"] else "Clearly fewer views"


def _section(db: DB, platform: str, channel: str) -> str:
    videos = numbers.videos(db, platform, channel)
    old, left_out = findings.usable(videos)
    ordered = sorted(videos, key=lambda v: -(v["views"] or 0))
    skipped = f" {left_out} not compared yet: too new, or without a date or views." if left_out else ""
    newest = max(v["ts"] for v in videos)
    median = sorted(v["views"] for v in old)[len(old) // 2] if old else None
    tiles = [("Videos", _num(len(videos))), ("Typical views (middle video)", _num(median)), ("Most views", _num(ordered[0]["views"]))]
    top = [v for v in ordered[:10] if v["views"]]
    bars = "".join(
        f"<span>{html.escape(v['title'])}</span><div class=bar title=\"{html.escape(v['title'], quote=True)}: {_num(v['views'])} views, "
        f"{_num(v['likes'])} likes\"><i style=\"width:{max(0.5, 80 * v['views'] / top[0]['views']):.1f}%\"></i>{_num(v['views'])}</div>" for v in top)
    found = findings.compare(videos)
    if found:
        body = _row([("Kind of video", 0), ("Views with it", 1), ("Views without", 1), ("Videos", 1), ("Result", 0)], "th") + "".join(
            _row([(x["name"], 0), (_num(x["yes_median"]), 1), (_num(x["no_median"]), 1), (f"{x['yes']} / {x['no']}", 1), (verdict(x), 0)]) for x in found)
        what = f"<div class=scroll><table>{body}</table></div><p class=soft>Views are those of the middle video in each group. A clear difference shows what went together, not what caused it.</p>"
    else:
        what = (f"<p>Not enough videos yet. A comparison needs at least {findings.MIN_GROUP} videos on each side that are "
                f"{findings.MIN_AGE_DAYS} days old. You have {len(old)} that old.</p>")
    table = _row([("Video", 0), ("Published", 0), ("Views", 1), ("Likes", 1), ("Comments", 1), ("Stayed", 1), ("Watched", 1)], "th") + "".join(
        _row([(v["title"], 0), (dt.datetime.fromtimestamp(v["published"], dt.timezone.utc).date() if v["published"] else "–", 0), (_num(v["views"]), 1),
              (_num(v["likes"]), 1), (_num(v["comments"]), 1), (_num(v["stayed"], "%"), 1), (_num(v["watched"], "%"), 1)]) for v in ordered)
    source = "your YouTube Studio export" if platform == "youtube" else "Instagram's official API"
    return (f"<section><h2>{html.escape(channel)} on {'YouTube' if platform == 'youtube' else 'Instagram'}</h2><p class=soft>From {source}, "
            f"{dt.datetime.fromtimestamp(newest):%d %B %Y}.{skipped}</p>"
            f"<div class=tiles>{''.join(f'<div><b>{v}</b>{k}</div>' for k, v in tiles)}</div>"
            + (f"<h3>Most viewed</h3><div class=bars>{bars}</div>" if top else "") + f"<h3>What went together with more views</h3>{what}"
            f"<details><summary>All videos</summary><div class=scroll><table>{table}</table></div></details></section>")


def write(db: DB, cfg: dict) -> Path:
    path = resolve(cfg, cfg["paths"]["reports"]) / "insights.html"
    parts = "".join(_section(db, *c) for c in numbers.channels(db))
    path.write_text("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Your channel numbers</title>"
                    f"<style>{STYLE}</style><main><h1>Your channel numbers</h1>{parts}<p class=soft>The comparisons are worked out by "
                    "channelcrew-insights. They do not come from YouTube or Instagram.</p></main>", encoding="utf-8")
    return path
