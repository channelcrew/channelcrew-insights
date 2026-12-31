# channelcrew-insights

Shows what works on **your own** YouTube and Instagram channel, from your own numbers. When there isn't enough data to
know, it says so instead of guessing.

**Read [WARNINGS.md](WARNINGS.md) first.** Status: early version. It works, but expect rough edges.

Start here: [set it up](docs/setup.md), then [your first report](docs/daily-use.md).

| Works today | Planned |
|---|---|
| Reads the file you export from YouTube Studio (tested with invented files, not yet with a real export) | Growth over time |
| Reads your Reels' numbers through Instagram's official API, for Reels posted with ChannelCrew | More things to compare |
| Compares titles, length, day, time of day and series, and only calls a difference clear when luck is unlikely | |
| A dashboard: one file on your computer that contacts nothing | |
| Can use clear findings about titles in [channelcrew-lessons](https://github.com/channelcrew/channelcrew-lessons) AI drafts, after you say yes | |

**No key is needed for YouTube.** Instagram uses the connection you make with
[this guide](https://github.com/channelcrew/channelcrew-core/blob/main/docs/keys/instagram.md).

## Commands

| Command | What it does |
|---|---|
| `channelcrew-insights import FILE` | Reads a file you exported from YouTube Studio |
| `channelcrew-insights refresh` | Reads the numbers of your Reels |
| `channelcrew-insights report` | Shows what works and writes the dashboard |
| `channelcrew-insights apply` | Uses clear findings for new AI lesson drafts; asks first |
| `channelcrew-insights forget` | Deletes a channel's saved numbers from your computer; asks first |

## Guides

[Set up](docs/setup.md) | [Daily use](docs/daily-use.md) | [Settings](docs/config.md) | [Troubleshooting](docs/troubleshooting.md) |
[Questions](FAQ.md) | [Limitations](LIMITATIONS.md) | [Security](SECURITY.md) | [Contributing](CONTRIBUTING.md)

Built on the [shared core](https://github.com/channelcrew/channelcrew-core); add the other projects any time.
Not affiliated with YouTube or Instagram.

Licence: MIT.
