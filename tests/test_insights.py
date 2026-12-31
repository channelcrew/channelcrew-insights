import random
import time
import zipfile

import pytest

from channelcrew_core.config import load_config, resolve
from channelcrew_core.db import DB
from channelcrew_insights import cli, findings, numbers, page

HEAD = "Content,Video title,Video publish time,Duration,Average percentage viewed (%),Stayed to watch (%),Views,Watch time (hours),Likes\n"
CSV = HEAD + 'Total,,,,60.1,70,"1,500",9.1,40\nabcDEF12345,"Lists, explained",1 Dec 2026,42,61.5,72.1,"1,200",8,30\n' \
    "-_cDEF12345,<b>Tuples</b>?,\"Dec 5, 2026\",0:35,58,68,300,1.1,10\n"


@pytest.fixture
def cfg(tmp_path):
    cfg = load_config(tmp_path)
    cfg["channels"] = {"main": {}}
    return cfg


@pytest.fixture
def db(cfg):
    with DB(resolve(cfg, cfg["paths"]["db"])) as database:
        database.add_schema(numbers.SCHEMA)
        yield database


def write(path, text=CSV):
    path.write_text(text, encoding="utf-8-sig")
    return path


def test_reads_csv_and_zip(tmp_path):
    items = numbers.read_export(write(tmp_path / "a.csv"))
    assert [i["video"] for i in items] == ["abcDEF12345", "-_cDEF12345"]
    assert (items[0]["views"], items[0]["watched"], items[0]["stayed"], items[1]["seconds"]) == (1200, 61.5, 72.1, 35)
    assert items[0]["published"] and items[1]["published"] - items[0]["published"] == 4 * 86400
    with zipfile.ZipFile(tmp_path / "a.zip", "w") as z:
        z.writestr("Chart data.csv", "Date,Views\n2026-12-01,5\n")
        z.writestr("Table data.csv", CSV)
    assert numbers.read_export(tmp_path / "a.zip") == items


def test_other_column_names(tmp_path):
    file = write(tmp_path / "a.csv", CSV.replace("Video title", "Titel").replace(",Views,", ",Aufrufe,"))
    with pytest.raises(ValueError, match="Aufrufe"):
        numbers.read_export(file)
    assert numbers.read_export(file, {"title": "Titel", "views": "Aufrufe"})[0]["views"] == 1200
    with pytest.raises(ValueError, match="no such column"):
        numbers.read_export(file, {"title": "Titel", "views": "x"})


def test_views_is_never_another_column(tmp_path):
    file = write(tmp_path / "a.csv", CSV.replace(",Views,", ",Engaged views,"))
    with pytest.raises(ValueError, match="no table"):
        numbers.read_export(file)


def test_bad_files(tmp_path):
    for data in (b"", b"\xff\xfe\x00rubbish", b"a,b\n1,2\n"):
        (tmp_path / "x.csv").write_bytes(data)
        with pytest.raises(ValueError):
            numbers.read_export(tmp_path / "x.csv")
    with pytest.raises(ValueError, match="not found"):
        numbers.read_export(tmp_path / "none.csv")


def test_import_twice_and_link_to_post(db, cfg, tmp_path):
    db.add_post("lessons", "python-lists", "main", "youtube", "abcDEF12345", "https://youtu.be/abcDEF12345")
    file = write(tmp_path / "a.csv")
    assert numbers.import_youtube(db, cfg, file, "main") == 2
    write(file, CSV.replace('"1,200"', '"1,250"'))
    numbers.import_youtube(db, cfg, file, "main")
    videos = {v["video"]: v for v in numbers.videos(db, "youtube", "main")}
    assert len(videos) == 2 and videos["abcDEF12345"]["views"] == 1250 and videos["abcDEF12345"]["series"] == "python"
    assert db.one("SELECT views FROM posts")["views"] == 1250
    assert numbers.forget(db, "youtube", "main") == 2 and numbers.channels(db) == []


def videos(count, views, title="Plain title that is long enough to be a full one", **extra):
    now = time.time()
    return [{"title": title, "views": views(i), "published": now - 30 * 86400, "ts": now, "seconds": None, "posted_at": None, "series": "",
             "likes": 1, "comments": 0, **extra} for i in range(count)]


def test_clear_difference_is_found_and_luck_is_not():
    rng = random.Random(3)
    strong = videos(15, lambda i: 900 + i) + videos(15, lambda i: 100 + i, "Why does this title ask you something long?")
    found = {x["trait"]: x for x in findings.compare(strong)}
    assert found["question"]["clear"] and not found["question"]["better"]
    assert findings.hints(list(found.values()))[0] == "Do not write the title as a question."
    wrong = 0
    for _ in range(60):
        luck = videos(12, lambda i: rng.lognormvariate(6, 1)) + videos(12, lambda i: rng.lognormvariate(6, 1), "Short? 1")
        wrong += any(x["clear"] for x in findings.compare(luck))
    assert wrong <= 8                                       # about 1 in 20 is expected at most


def test_few_or_young_videos_give_no_answer():
    assert findings.compare(videos(7, lambda i: 900) + videos(20, lambda i: 1, "Short?")) == []
    young = videos(30, lambda i: i, published=time.time() - 86400)
    assert findings.usable(young) == ([], 30) and findings.compare(young) == []
    assert not any(x["clear"] for x in findings.compare(videos(10, lambda i: 5) + videos(10, lambda i: 5, "Short?")))


def test_instagram(db, cfg, monkeypatch):
    db.add_post("manual", "first", "main", "instagram", "17900000000000000", "https://www.instagram.com/reel/x/")
    monkeypatch.setattr(numbers.instagram, "stats", lambda cfg, account, media: {"views": 77, "likes": None, "comments": 2})
    assert numbers.refresh_instagram(db, cfg) == (1, [])
    video = numbers.videos(db, "instagram", "main")[0]
    assert (video["views"], video["likes"], video["title"]) == (77, None, "first")

    def broken(*a):
        raise RuntimeError("sign-in has expired")
    monkeypatch.setattr(numbers.instagram, "stats", broken)
    assert numbers.refresh_instagram(db, cfg)[1] == ["first: sign-in has expired"]


def test_dashboard_is_safe_and_complete(db, cfg, tmp_path):
    numbers.import_youtube(db, cfg, write(tmp_path / "a.csv"), "main")
    text = page.write(db, cfg).read_text(encoding="utf-8")
    assert "<b>Tuples" not in text and "&lt;b&gt;Tuples" in text and "1,200" in text and "Not enough videos yet" in text
    assert "http" not in text and "<script" not in text


def test_commands(cfg, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CHANNELCREW_HOME", cfg["_root"])
    (tmp_path / "config.yaml").write_text("channels: {main: {}}\n")
    file = str(write(tmp_path / "a.csv"))
    assert cli.main(["report"]) == 1 and cli.main(["import", file, "--channel", "x"]) == 1
    assert cli.main(["import", file]) == 0 and cli.main(["report"]) == 0 and cli.main(["apply"]) == 0
    assert "no clear finding" in capsys.readouterr().out
    monkeypatch.setattr(findings, "hints", lambda found: ["Put a number in the title."])
    for answer, saved in (("n", None), ("y", ["Put a number in the title."])):
        monkeypatch.setattr("builtins.input", lambda q: answer)
        assert cli.main(["apply"]) == 0
        with DB(resolve(cfg, cfg["paths"]["db"])) as db:
            assert db.get_state(cli.HINTS) == saved
    assert cli.main(["apply", "--clear"]) == 0 and cli.main(["forget"]) == 0
