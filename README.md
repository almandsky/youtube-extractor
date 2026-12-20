# youtube-extractor

Give a coding agent a YouTube link, and it saves the video's timestamped transcript, its metadata, and screenshots of the
key moments. The agent reads the transcript to choose the moments, then looks at frames around each one and keeps the best.

It works with Claude Code, Codex, Antigravity, and any other agent that reads `SKILL.md` files. It needs no API key.

## Install

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and git. Python, `ffmpeg`, and the JavaScript runtime
that `yt-dlp` needs are installed for you, inside the project.

```bash
git clone https://github.com/almandsky/youtube-extractor.git
cd youtube-extractor
uv sync
```

Open your agent in this folder and ask for what you want:

> Extract https://www.youtube.com/watch?v=O_zcc6Xl12g

> Find the talk I saved about lint rules

### Use it from any folder (optional)

Run this inside the clone. It puts `youtube-extractor` on your PATH and links the two skills into each agent's personal
skills folder. Drop the folders of agents you don't use.

```bash
uv tool install --editable .
for dir in ~/.claude/skills ~/.agents/skills ~/.gemini/config/skills; do  # Claude Code, Codex, Antigravity
  mkdir -p "$dir"
  ln -sfn "$PWD/.agents/skills/youtube-extract" "$dir/youtube-extract"
  ln -sfn "$PWD/.agents/skills/youtube-find" "$dir/youtube-find"
done
```

Videos still go to `videos/` in the clone, so there is one library however you start. To keep it elsewhere, set
`YOUTUBE_EXTRACTOR_DIR`. The links point into the clone, so don't delete it; `git pull` updates the skills.

To uninstall, run `uv tool uninstall youtube-extractor` and delete those links.

## What you get

```
videos/
  INDEX.md                  every extracted video: date, title, channel, length, link to its folder
  <channel>/
    <date>_<title>_<video-id>/
      metadata.json         title, channel, dates, counts, tags, chapters, description
      transcript.md         for reading, with a time on each line
      transcript.json       every caption segment with its start and duration
      moments.json          the key moments: time, title, why it matters, image
      screenshots/          one image per moment, up to 1080p, named by its time
```

The date is the YouTube upload date (`YYYY-MM-DD`, or `undated` if unavailable). Folder names keep spaces and Unicode and
replace characters that are unsafe in paths. `fetch` and `find` print the actual folder. A forced refresh keeps the
existing folder path even if the video's title or channel name has changed.

`videos/` is gitignored, because the content belongs to the people who made it. `INDEX.md` is rebuilt from the folders, so
you can delete a video's folder and run `youtube-extractor index`.

Older `videos/<video-id>/` folders still work. Run `youtube-extractor index --migrate` to move them into channel folders
from their saved metadata and refresh the index. This works offline and preserves transcripts and screenshots.

## Commands

The skills run these for you. Inside the clone, put `uv run` in front.

| Command | What it does |
|---|---|
| `youtube-extractor fetch <url>` | Save the metadata and transcript. `--lang de,en` sets the caption languages to prefer; `--force` fetches again. |
| `youtube-extractor frames <id> 2:03 12:11` | Cut frames around some times to look at. `--offsets -5 0 5` changes where it looks. |
| `youtube-extractor finish <id>` | Save the screenshots listed in `moments.json`, then delete the downloaded video. `--keep-video` keeps it. |
| `youtube-extractor find <words or url>` | Look up extracted videos. With no words, list them all. |
| `youtube-extractor index` | Rebuild `INDEX.md`. `--migrate` moves older ID-only folders first. |

## Troubleshooting

- **Every video fails:** YouTube changes often, and `yt-dlp` follows. Update it with `uv sync --upgrade-package yt-dlp`, and
  `uv tool upgrade youtube-extractor` if you installed the command.
- **"YouTube refused the transcript request":** YouTube limits addresses that send many requests, and often blocks cloud
  servers. Wait, or run it from a home connection.

## Development

`uv run pytest` runs the tests. They never contact YouTube. Agents and contributors start with [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE). It covers this project's code, not the videos, transcripts or screenshots you extract: those belong to the
people who made them.
