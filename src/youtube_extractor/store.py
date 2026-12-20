"""Organize extracted videos by channel and rebuild INDEX.md from their folders."""

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote

from .errors import ExtractorError

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
VIDEO_FOLDER = re.compile(rf".+_{VIDEO_ID.pattern}")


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


def legacy_folders(root: Path) -> Iterator[Path]:
    for path in root.glob("*/metadata.json"):
        if VIDEO_ID.fullmatch(path.parent.name):
            yield path.parent


def video_dir(video_id: str) -> Path | None:
    """Find an existing extract by ID, including folders from before channel grouping."""
    root = videos_dir()
    folders = [path.parent for path in root.glob(f"*/*_{video_id}/metadata.json")]
    legacy = root / video_id
    if (legacy / "metadata.json").is_file():
        folders.append(legacy)
    if len(folders) > 1:
        raise ExtractorError(f"Multiple folders for {video_id}: {', '.join(map(str, sorted(folders)))}")
    return folders[0] if folders else None


def folder_name(value: str | None, fallback: str, max_bytes: int) -> str:
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f]+', "-", value or "")
    safe = " ".join(safe.split()).strip(" .")
    if re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?", safe, re.IGNORECASE):
        safe = f"_{safe}"
    return safe.encode("utf-8")[:max_bytes].decode("utf-8", errors="ignore").rstrip(" .") or fallback


def new_video_dir(meta: dict) -> Path:
    root = videos_dir()
    channel = folder_name(meta.get("channel"), "Unknown channel", 120)
    alternate = root / f"{channel} (channel)"
    if channel.casefold() == "index.md" or (
        VIDEO_ID.fullmatch(channel) and ((root / channel / "metadata.json").is_file() or alternate.is_dir())
    ):
        channel = alternate.name
    title = folder_name(meta.get("title"), "Untitled", 200)
    day = meta.get("upload_date") or "undated"
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        day = "undated"
    return root / channel / f"{day}_{title}_{meta['id']}"


def migrate_videos() -> int:
    """Move complete legacy folders using their saved metadata. Preserve all their contents."""
    moves = []
    for folder in sorted(legacy_folders(videos_dir())):
        meta = read_json(folder / "metadata.json")
        if not isinstance(meta, dict) or meta.get("id") != folder.name:
            raise ExtractorError(f"Metadata ID does not match the folder {folder}")
        video_dir(meta["id"])  # Detect an existing extract with the same ID before moving anything.
        destination = new_video_dir(meta)
        if destination.exists() or destination.is_symlink():
            raise ExtractorError(f"Cannot move {folder} to {destination}: path already in use")
        if destination.parent.exists() and not destination.parent.is_dir():
            raise ExtractorError(f"Cannot create channel folder {destination.parent}: path already in use")
        moves.append((folder, destination))
    for folder, destination in moves:
        destination.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(destination)
    return len(moves)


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
    folders = list(legacy_folders(root))
    folders.extend(path.parent for path in root.glob("*/*_*/metadata.json")
                   if VIDEO_FOLDER.fullmatch(path.parent.name))
    for folder in folders:
        meta = read_json(folder / "metadata.json")
        moments = read_json(folder / "moments.json", [])
        videos.append({"meta": meta, "moments": moments, "dir": folder})
    return sorted(videos, key=lambda v: v["meta"]["extracted_at"], reverse=True)


def rebuild_index() -> Path:
    def cell(text) -> str:
        return re.sub(r"([\\|\[\]<>*_`])", r"\\\1", " ".join(str(text or "").split()))

    root = videos_dir()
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
        link = quote(v["dir"].relative_to(root).as_posix())
        lines.append(
            f"| {m['extracted_at'][:10]} | {cell(m['title'])} | {cell(m['channel'])} | {m['upload_date'] or ''} "
            f"| {clock(m['duration'] or 0)} | {(m['transcript'] or {}).get('language_code', 'none')} | {shots or 'none yet'} "
            f"| [{m['id']}](./{link}/) |"
        )
    path = root / "INDEX.md"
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
