"""The `channelcrew-insights` command."""

from __future__ import annotations

import argparse
import sys

from channelcrew_core.config import load_config, resolve
from channelcrew_core.db import DB
from channelcrew_core.safety import redact

from . import __version__, findings, numbers, page

HINTS = "insights:hints"          # read by channelcrew-lessons when it asks the AI for a draft


def _ask(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def _import(args, cfg, db) -> None:
    if args.channel not in cfg["channels"]:
        raise ValueError(f"channel '{args.channel}' is not in config.yaml. Run `channelcrew init` first")
    count = numbers.import_youtube(db, cfg, args.file, args.channel)
    print(f"Saved the numbers of {count} videos.")
    if count >= 499:
        print("! YouTube exports at most 500 videos at a time, so some may be missing.")
    print("Next: channelcrew-insights report")


def _refresh(args, cfg, db) -> int:
    done, errors = numbers.refresh_instagram(db, cfg)
    for error in errors[:5]:
        print(f"PROBLEM: {error}")
    print(f"Updated {done} Reels." if done or errors else "No Reels posted with ChannelCrew yet.")
    return 1 if errors and not done else 0


def _report(args, cfg, db) -> None:
    if not numbers.channels(db):
        raise ValueError("no numbers yet. Start with: channelcrew-insights import FILE, or channelcrew-insights refresh")
    for platform, channel in numbers.channels(db):
        videos = numbers.videos(db, platform, channel)
        found = findings.compare(videos)
        print(f"\n{channel} on {platform}: {len(videos)} videos, {len(findings.usable(videos)[0])} old enough to compare")
        for item in found:
            print(f"  {page.verdict(item)}: {item['name']} ({item['yes_median']:,.0f} views with, {item['no_median']:,.0f} without; "
                  f"{item['yes']} and {item['no']} videos)")
        if not found:
            print(f"  Too few videos to compare: at least {findings.MIN_GROUP} are needed on each side. Keep posting.")
    print(f"\nDashboard: {page.write(db, cfg)}")


def _apply(args, cfg, db) -> None:
    if args.clear:
        db.set_state(HINTS, None)
        print("Cleared. New AI drafts get no advice from your numbers.")
        return
    if (args.platform, args.channel) not in numbers.channels(db):
        raise ValueError(f"no numbers for '{args.channel}' on {args.platform}")
    advice = findings.hints(findings.compare(numbers.videos(db, args.platform, args.channel)))
    if not advice:
        print("Nothing to apply: no clear finding about titles yet. Guessing would not help you.")
        return
    print("Advice from your own numbers:\n" + "\n".join(f"- {x}" for x in advice))
    if _ask("Use this for new AI lesson drafts? It is sent to Google with each draft."):
        db.set_state(HINTS, advice)
        print("Saved. Undo it with: channelcrew-insights apply --clear")
    else:
        print("Nothing was changed.")


def _forget(args, cfg, db) -> None:
    if _ask(f"Delete the saved numbers of '{args.channel}' on {args.platform} from this computer?"):
        print(f"Deleted the numbers of {numbers.forget(db, args.platform, args.channel)} videos. Nothing changed on {args.platform} itself.")
    else:
        print("Nothing was changed.")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="channelcrew-insights", description="Learn what works on your own channel.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(required=True, metavar="command")

    def command(name, func, text, where=False):
        item = sub.add_parser(name, help=text, description=text)
        item.set_defaults(func=func)
        if where:
            item.add_argument("--channel", default="main")
            item.add_argument("--platform", default="youtube", choices=("youtube", "instagram"))
        return item

    item = command("import", _import, "read a file you exported from YouTube Studio")
    item.add_argument("file")
    item.add_argument("--channel", default="main")
    command("refresh", _refresh, "read the numbers of your Reels from Instagram")
    command("report", _report, "show what works and write the dashboard")
    command("apply", _apply, "use clear findings for new AI lesson drafts (asks first)", True).add_argument("--clear", action="store_true", help="stop using them")
    command("forget", _forget, "delete the saved numbers of a channel (asks first)", True)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = _parser().parse_args(argv)
    try:
        cfg = load_config()
        with DB(resolve(cfg, cfg["paths"]["db"])) as db:
            db.add_schema(numbers.SCHEMA)
            return args.func(args, cfg, db) or 0
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.", file=sys.stderr)
        return 130
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"Error: {redact(str(exc))}", file=sys.stderr)
        return 1
