# Settings

You normally need none. If your YouTube Studio is in another language, tell the tool your column names in `config.yaml`:

```yaml
insights:
  columns:
    title: "Videotitel"
    views: "Aufrufe"
    published: "Veröffentlichungszeit"
    seconds: "Dauer"
    likes: "..."
    comments: "..."
    watched: "..."       # average percentage viewed
    stayed: "..."        # stayed to watch
```

Only `title` and `views` are required, and `published` for comparisons. Dates must look like `Dec 5, 2026`, `5 Dec 2026` or
`2026-12-05`. The easiest way is to switch Studio to English before the export.

Channels are [core settings](https://github.com/channelcrew/channelcrew-core/blob/main/docs/config.md).
