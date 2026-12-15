"""Where extracted videos live on disk: one folder per video ID, plus INDEX.md rebuilt from those folders."""

import json
import os
import re
from pathlib import Path

from .errors import ExtractorError

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def videos_dir() -> Path:
    """$YOUTUBE_EXTRACTOR_DIR, or videos/ in the checkout this package runs from."""
    if custom := os.environ.get("YOUTUBE_EXTRACTOR_DIR"):
        return Path(custom).expanduser().resolve()
    checkout = Path(__file__).resolve().parents[2]
    if not (checkout / "pyproject.toml").is_file():
        raise ExtractorError(
            "Not running from a checkout, so there is no default output folder. "
            "Set YOUTUBE_EXTRACTOR_DIR to the folder that should hold the extracted videos."
        )
    return checkout / "videos"


def video_dir(video_id: str) -> Path:
    return videos_dir() / video_id


def write_text(path: Path, text: str) -> None:
    """Write through a temporary file, so an interrupted run never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def write_json(path: Path, data) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def read_json(path: Path, default=None):
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ExtractorError(f"{path} is not valid JSON: {e}") from e


def clock(seconds: float) -> str:
    """754.0 -> 00:12:34. A fraction is kept to the millisecond: 754.5 -> 00:12:34.500."""
    ms = round(seconds * 1000)
    text = f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}"
    return f"{text}.{ms % 1000:03d}" if ms % 1000 else text


def parse_time(text: str) -> float:
    """Seconds ("754.5") or a clock time ("12:34", "1:02:03")."""
    if not re.fullmatch(r"(\d+:){0,2}\d+(\.\d+)?", text):
        raise ValueError(f"not a time: {text!r} (use seconds or H:MM:SS)")
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def transcript_markdown(meta: dict, transcript: dict) -> str:
    """The transcript for reading: one line per segment, each with its own start time."""
    lines = [f"# {meta['title']}", "", f"{meta['channel']} · {clock(meta['duration'] or 0)} · {meta['url']}"]
    kind = "auto-generated" if transcript["is_generated"] else "manual"
    lines += [f"Captions: {transcript['language_code']} ({kind})", ""]
    if meta["chapters"]:
        lines += ["## Chapters", ""]
        lines += [f"- [{clock(c['start_time'])}] {c['title']}" for c in meta["chapters"]]
        lines.append("")
    lines += ["## Transcript", ""]
    for s in transcript["segments"]:
        lines.append(f"[{clock(int(s['start']))}] {' '.join(s['text'].split())}")
    return "\n".join(lines) + "\n"


def load_videos() -> list[dict]:
    """Every extracted video, newest extraction first: its metadata, moments and folder."""
    videos = []
    root = videos_dir()
    for path in root.glob("*/metadata.json") if root.is_dir() else []:
        if VIDEO_ID.fullmatch(path.parent.name):
            moments = read_json(path.parent / "moments.json", [])
            videos.append({"meta": read_json(path), "moments": moments, "dir": path.parent})
    return sorted(videos, key=lambda v: v["meta"]["extracted_at"], reverse=True)


def rebuild_index() -> Path:
    def cell(text) -> str:
        return re.sub(r"([\\|\[\]<>*_`])", r"\\\1", " ".join(str(text or "").split()))

    lines = [
        "# Extracted videos",
        "",
        "Generated from the folders here by `youtube-extractor index`. Don't edit it by hand.",
        "",
        "| Extracted | Title | Channel | Published | Length | Captions | Screenshots | Folder |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for v in load_videos():
        m = v["meta"]
        shots = sum(1 for x in v["moments"] if x.get("image"))
        lines.append(
            f"| {m['extracted_at'][:10]} | {cell(m['title'])} | {cell(m['channel'])} | {m['upload_date'] or ''} "
            f"| {clock(m['duration'] or 0)} | {(m['transcript'] or {}).get('language_code', 'none')} | {shots or 'none yet'} "
            f"| [{m['id']}](./{m['id']}/) |"
        )
    path = videos_dir() / "INDEX.md"
    write_text(path, "\n".join(lines) + "\n")
    return path


def find(query: str) -> list[dict]:
    """Videos whose ID, title, channel, tags, description or moment titles contain every word of the query."""
    words = query.casefold().split()
    hits = []
    for v in load_videos():
        m = v["meta"]
        fields = [m["id"], m["title"], m["channel"], *m["tags"], m["description"], *(x["title"] for x in v["moments"])]
        text = "\n".join(f or "" for f in fields).casefold()
        if all(w in text for w in words):
            hits.append(v)
    return hits
