"""Collects the numbers of the user's own videos.

YouTube: from the file the user exports in YouTube Studio. The YouTube Data API is not used on purpose: its policies do not
allow working out new figures from its data, and that is exactly what this project does.
Instagram: from the official API, through the connection made with channelcrew-core.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import time
import zipfile
from pathlib import Path

from channelcrew_core import instagram
from channelcrew_core.db import DB
from channelcrew_core.limits import account
from channelcrew_core.safety import clean_text

SCHEMA = """
CREATE TABLE IF NOT EXISTS insight_videos (
  platform TEXT NOT NULL, channel TEXT NOT NULL, video TEXT NOT NULL, title TEXT NOT NULL, published REAL, seconds REAL,
  PRIMARY KEY (platform, channel, video)
);
CREATE TABLE IF NOT EXISTS insight_numbers (
  platform TEXT NOT NULL, channel TEXT NOT NULL, video TEXT NOT NULL, ts REAL NOT NULL, views INTEGER,
  likes INTEGER, comments INTEGER, watched REAL, stayed REAL
);
CREATE INDEX IF NOT EXISTS insight_numbers_video ON insight_numbers(platform, channel, video, ts);
"""
MAX_BYTES = 20_000_000
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
# how a column is recognised, in small letters; the first match wins
COLUMNS = {"title": ["video title", "title"], "published": ["video publish time", "publish"], "seconds": ["duration"],
           "views": ["views"], "likes": ["likes"], "comments": ["comments added", "comments"],
           "watched": ["average percentage viewed (%)", "average percentage viewed"],
           "stayed": ["stayed to watch (%)", "stayed to watch"]}
NOT_THESE = ("average", "watch time", "per ", "engaged", "unique", "co-viewed")


def _tables(path: Path) -> list[list[list[str]]]:
    path = Path(path).expanduser()
    if not path.is_file():
        raise ValueError(f"file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("this file is too big to be a YouTube Studio export")
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:            # read in memory; nothing is unpacked to the disk
            infos = [i for i in archive.infolist() if i.filename.lower().endswith(".csv")]
            if sum(i.file_size for i in infos) > MAX_BYTES:
                raise ValueError("this file is too big to be a YouTube Studio export")
            texts = [archive.read(i) for i in infos]
    else:
        texts = [path.read_bytes()]
    try:
        return [list(csv.reader(io.StringIO(t.decode("utf-8-sig")))) for t in texts]
    except (UnicodeDecodeError, csv.Error):
        raise ValueError("this is not a CSV file. In YouTube Studio, choose the comma-separated (.csv) format") from None


def _find(names: list[str], field: str, own: dict) -> int | None:
    if own.get(field):
        wanted = str(own[field]).strip().lower()
        if wanted not in names:
            raise ValueError(f"insights.columns.{field} is '{own[field]}', but the file has no such column")
        return names.index(wanted)
    for alias in COLUMNS[field]:
        if alias in names:
            return names.index(alias)
    for alias in COLUMNS[field]:
        for i, name in enumerate(names):
            if alias in name and (field in ("watched", "stayed") or not any(x in name for x in NOT_THESE)):
                return i
    return None


def number(text: str) -> float | None:
    text = text.strip().replace(",", "").rstrip("%").strip()
    if re.fullmatch(r"\d+(:\d{1,2}){1,2}", text):
        total = 0
        for part in text.split(":"):
            total = total * 60 + int(part)
        return float(total)
    return float(text) if re.fullmatch(r"\d+(\.\d+)?", text) else None


def day(text: str) -> float | None:
    for shape in ("%b %d, %Y", "%B %d, %Y", "%Y-%m-%d", "%d %b %Y"):
        try:
            return dt.datetime.strptime(text.strip(), shape).replace(tzinfo=dt.timezone.utc).timestamp()
        except ValueError:
            continue
    return None


def read_export(path: Path, own_columns: dict | None = None) -> list[dict]:
    seen = []
    for rows in _tables(path):
        if len(rows) < 2:
            continue
        names = [name.strip().lower() for name in rows[0]]
        seen.append(", ".join(rows[0]))
        body = [row for row in rows[1:] if len(row) == len(names)]
        # the column with the video ids is recognised by what is in it, whatever it is called
        ids = next((i for i in range(len(names)) if sum(bool(VIDEO_ID.fullmatch(r[i].strip())) for r in body) > len(body) / 2
                    and any(not r[i].strip().isalpha() or not r[i].strip().islower() for r in body)), None)
        columns = {field: _find(names, field, own_columns or {}) for field in COLUMNS}
        if ids is None or columns["views"] is None or columns["title"] is None:
            continue
        out = {}
        for row in body:
            video = row[ids].strip()
            values = {f: number(row[i]) if i is not None else None for f, i in columns.items() if f not in ("title", "published")}
            if VIDEO_ID.fullmatch(video) and values["views"] is not None and row[columns["title"]].strip():
                out[video] = {"video": video, "title": clean_text(row[columns["title"]], 200), **values,
                              "published": day(row[columns["published"]]) if columns["published"] is not None else None}
        if out:
            return list(out.values())
    raise ValueError("no table with videos, titles and views found. Export the 'Content' table (see docs/daily-use.md). "
                     f"Columns in this file: {clean_text(' | '.join(seen), 400) or 'none'}")


def save(db: DB, platform: str, channel: str, item: dict, ts: float) -> None:
    key = (platform, channel, item["video"])
    with db.tx() as conn:
        conn.execute("INSERT INTO insight_videos VALUES (?,?,?,?,?,?) ON CONFLICT(platform,channel,video) DO UPDATE SET "
                     "title=excluded.title, published=COALESCE(excluded.published,published), seconds=COALESCE(excluded.seconds,seconds)",
                     (*key, item["title"], item.get("published"), item.get("seconds")))
        conn.execute("INSERT INTO insight_numbers VALUES (?,?,?,?,?,?,?,?,?)",
                     (*key, ts, item.get("views"), item.get("likes"), item.get("comments"), item.get("watched"), item.get("stayed")))
        conn.execute("UPDATE posts SET views=COALESCE(?,views), likes=COALESCE(?,likes), comments=COALESCE(?,comments), metrics_at=? "
                     "WHERE platform=? AND channel=? AND remote_id=?", (item.get("views"), item.get("likes"), item.get("comments"), ts, *key))


def import_youtube(db: DB, cfg: dict, path: Path, channel: str) -> int:
    items = read_export(path, (cfg.get("insights") or {}).get("columns"))
    now = time.time()
    for item in items:
        save(db, "youtube", channel, item, now)
    return len(items)


def about(db: DB, project: str, item_id: str) -> dict:
    """Title and series of a video made with channelcrew-lessons or channelcrew-clips."""
    def rows(sql):
        try:
            return db.one(sql, (item_id,))
        except Exception:                      # that project was never used here
            return None
    if project == "lessons":
        row = rows("SELECT texts, seconds FROM lessons WHERE id=?")
        return {"title": json.loads(row["texts"])["title"], "seconds": row["seconds"]} if row else {}
    if project == "clips":
        row = rows("SELECT texts, end_s - start_s AS seconds, game FROM clips WHERE id=?")
        return {"title": json.loads(row["texts"]).get("title", ""), "seconds": row["seconds"], "series": row["game"]} if row else {}
    return {}


def refresh_instagram(db: DB, cfg: dict) -> tuple[int, list[str]]:
    """Reads the numbers of Reels posted with ChannelCrew."""
    done, errors = 0, []
    for post in db.q("SELECT * FROM posts WHERE platform='instagram' AND COALESCE(remote_id,'')<>'' ORDER BY posted_at DESC LIMIT 200"):
        try:
            stats = instagram.stats(cfg, account(cfg, post["channel"], "instagram"), post["remote_id"])
        except (RuntimeError, ValueError, OSError, KeyError) as exc:
            errors.append(f"{post['item_id']}: {exc}")
            if len(errors) >= 3 and not done:
                break                            # the connection itself is broken: stop asking
            continue
        info = about(db, post["project"], post["item_id"])
        save(db, "instagram", post["channel"], {"video": post["remote_id"], "title": info.get("title") or post["item_id"],
                                                "published": post["posted_at"], "seconds": info.get("seconds"), **stats}, time.time())
        done += 1
    return done, errors


def channels(db: DB) -> list[tuple[str, str]]:
    return [(r["platform"], r["channel"]) for r in db.q("SELECT DISTINCT platform, channel FROM insight_videos ORDER BY platform, channel")]


def videos(db: DB, platform: str, channel: str) -> list[dict]:
    """Each video with its newest numbers and what ChannelCrew knows about it."""
    out = []
    for row in db.q("""SELECT v.*, n.ts, n.views, n.likes, n.comments, n.watched, n.stayed FROM insight_videos v
                       JOIN insight_numbers n ON n.platform=v.platform AND n.channel=v.channel AND n.video=v.video
                       WHERE v.platform=? AND v.channel=? AND n.rowid=(SELECT rowid FROM insight_numbers m WHERE m.platform=v.platform
                       AND m.channel=v.channel AND m.video=v.video ORDER BY m.ts DESC, m.rowid DESC LIMIT 1)""", (platform, channel)):
        post = db.one("SELECT project, item_id, posted_at FROM posts WHERE platform=? AND channel=? AND remote_id=?", (platform, channel, row["video"]))
        item = {**dict(row), "series": "", "posted_at": None}
        if post:
            info = about(db, post["project"], post["item_id"])
            item.update(posted_at=post["posted_at"], published=row["published"] or post["posted_at"], series=info.get("series", ""))
            if post["project"] == "lessons":
                item["series"] = post["item_id"].split("-")[0]
        out.append(item)
    return out


def forget(db: DB, platform: str, channel: str) -> int:
    count = len(videos(db, platform, channel))
    for table in ("insight_numbers", "insight_videos"):
        db.x(f"DELETE FROM {table} WHERE platform=? AND channel=?", (platform, channel))
    return count
