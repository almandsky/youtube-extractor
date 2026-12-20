"""youtube-extractor: fetch a video, look at frames around its key moments, save the good ones, find it again."""

import argparse
import re
import shutil
import sys
from pathlib import Path

from . import frames, store, youtube
from .errors import ExtractorError, RetryLater
from .store import clock, parse_time

# Speech and picture rarely change together: look a little before the moment, and further after it.
OFFSETS = [-2.0, 0.0, 3.0, 6.0]


def load_metadata(vid: str) -> tuple[Path, dict]:
    folder = store.video_dir(vid)
    if folder is None or (meta := store.read_json(folder / "metadata.json")) is None:
        raise ExtractorError(f"{vid} has not been extracted yet. Run: youtube-extractor fetch {youtube.watch_url(vid)}")
    return folder, meta


def describe(meta: dict, folder: Path) -> None:
    shots = sum(1 for m in store.read_json(folder / "moments.json", []) if m.get("image"))
    print(f"{meta['id']}  {meta['title']}")
    print(f"  channel:     {meta['channel']}   published: {meta['upload_date']}   length: {clock(meta['duration'] or 0)}")
    if t := meta["transcript"]:
        kind = "auto-generated" if t["is_generated"] else "manual"
        print(f"  transcript:  {t['language_code']} ({kind}), {t['segments']} segments, {len(meta['chapters'])} chapters")
    else:
        print(f"  transcript:  none ({meta['transcript_error']}), {len(meta['chapters'])} chapters")
    print(f"  screenshots: {shots or 'none yet'}")
    print(f"  folder:      {folder}")


def fetch(args) -> None:
    vid = youtube.video_id(args.video)
    folder = store.video_dir(vid)
    old = store.read_json(folder / "metadata.json") if folder is not None else None
    if old and not args.force and old["transcript_error"] != "refused":
        print(f"Already extracted on {old['extracted_at'][:10]}; nothing fetched. --force fetches it again.")
        describe(old, folder)
        return

    meta = youtube.fetch_metadata(vid)
    folder = folder or store.new_video_dir(meta)
    meta["transcript"], meta["transcript_error"] = None, "refused"
    try:
        transcript, reason = youtube.fetch_transcript(vid, args.lang.split(","), meta["language"])
    except RetryLater:
        if not old:
            store.write_json(folder / "metadata.json", meta)
            store.rebuild_index()
        raise
    meta["transcript_error"] = reason
    if transcript:
        meta["transcript"] = {k: transcript[k] for k in ("language", "language_code", "is_generated")}
        meta["transcript"]["segments"] = len(transcript["segments"])
        store.write_json(folder / "transcript.json", transcript)
        store.write_text(folder / "transcript.md", store.transcript_markdown(meta, transcript))
    elif old and old["transcript"]:
        meta["transcript"] = old["transcript"]  # the captions are gone from YouTube; keep the copy we have
    store.write_json(folder / "metadata.json", meta)
    store.rebuild_index()
    describe(meta, folder)


def get_video(vid: str, folder: Path) -> Path:
    work = folder / "work"
    work.mkdir(parents=True, exist_ok=True)
    if not any(work.glob("video.*")):
        print("Downloading the video (once; `finish` deletes it)...", file=sys.stderr)
    return youtube.download_video(vid, work)


def cut_candidates(args) -> None:
    vid = youtube.video_id(args.video)
    folder, meta = load_metadata(vid)
    duration = meta["duration"]
    for t in args.times:
        if duration and t > duration:
            raise ExtractorError(f"{clock(t)} is past the end of the video ({clock(duration)})")
    video = get_video(vid, folder)
    folder = video.parent / "candidates"
    for t in args.times:
        shots = []
        for at in sorted({max(0.0, t + offset) for offset in args.offsets}):
            image = folder / f"{clock(at).replace(':', '-')}.jpg"
            if frames.cut(video, at, image):
                shots.append((at, image))
        if not shots:
            raise ExtractorError(f"No picture at {clock(t)}; the video stream ends before it")
        sheet = folder / f"sheet-{clock(t).replace(':', '-')}.jpg"
        frames.sheet([image for _, image in shots], sheet)
        print(f"{clock(t)}  {sheet}")
        print(f"  left to right, top to bottom: {'  '.join(clock(at) for at, _ in shots)}")


def check_moments(moments, duration: float | None) -> list[dict]:
    """The agent's moments.json with times as seconds, in order. Raises on anything `finish` can't use."""
    if not isinstance(moments, list) or not moments:
        raise ExtractorError("moments.json must be a non-empty list of moments")
    checked = []
    for i, m in enumerate(moments, 1):
        try:
            time = parse_time(str(m["time"]))
            frame = parse_time(str(m.get("frame", m["time"])))
            title, why = m["title"].strip(), m["why"].strip()
        except (KeyError, TypeError, AttributeError, ValueError) as e:
            raise ExtractorError(f"moments.json, moment {i}: needs time, title and why (frame is optional): {e!r}") from e
        if not title:
            raise ExtractorError(f"moments.json, moment {i}: the title is empty")
        if duration and max(time, frame) > duration:
            raise ExtractorError(f"moments.json, moment {i}: {clock(max(time, frame))} is past the end ({clock(duration)})")
        checked.append({"time": time, "frame": frame, "title": title, "why": why})
    return sorted(checked, key=lambda m: m["time"])


def finish(args) -> None:
    vid = youtube.video_id(args.video)
    folder, meta = load_metadata(vid)
    path = folder / "moments.json"
    if not path.is_file():
        raise ExtractorError(f"Write the chosen moments to {path} first")
    moments = check_moments(store.read_json(path), meta["duration"])

    video = get_video(vid, folder)
    fresh = video.parent / "screenshots"
    shutil.rmtree(fresh, ignore_errors=True)
    for m in moments:
        slug = re.sub(r"\W+", "-", m["title"].lower()).strip("-")[:50].strip("-")
        name = f"{clock(m['frame']).replace(':', '-')}-{slug}.jpg"
        if not frames.cut(video, m["frame"], fresh / name):
            raise ExtractorError(f"No picture at {clock(m['frame'])} for {m['title']!r}; choose an earlier frame")
        m["image"] = f"screenshots/{name}"
    # Replace the old screenshots only now that every new one exists.
    shutil.rmtree(folder / "screenshots", ignore_errors=True)
    fresh.rename(folder / "screenshots")
    store.write_json(path, moments)
    if not args.keep_video:
        shutil.rmtree(folder / "work")
    store.rebuild_index()
    describe(meta, folder)


def find(args) -> None:
    query = " ".join(args.query)
    if "/" in query:
        try:
            query = youtube.video_id(query)
        except ExtractorError:
            pass  # ordinary text with a slash in it
    hits = store.find(query)
    for v in hits:
        describe(v["meta"], v["dir"])
    if not hits:
        what = f"No extracted video matches {query!r}" if query else "No videos extracted yet"
        raise ExtractorError(f"{what} in {store.videos_dir()}")


def index(args) -> None:
    if args.migrate:
        count = store.migrate_videos()
        print(f"Moved {count} video folder(s).")
    print(store.rebuild_index())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="youtube-extractor", description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="command")

    p = commands.add_parser("fetch", help="save a video's metadata and timestamped transcript")
    p.add_argument("video", help="YouTube URL or video ID")
    p.add_argument("--lang", default="en", help="caption languages to prefer, comma-separated (default: en)")
    p.add_argument("--force", action="store_true", help="fetch again even if the video is already extracted")
    p.set_defaults(run=fetch)

    p = commands.add_parser("frames", help="cut candidate frames around some times, to look at before choosing")
    p.add_argument("video", help="YouTube URL or video ID")
    p.add_argument("times", nargs="+", type=parse_time, help="seconds or H:MM:SS")
    p.add_argument("--offsets", nargs="+", type=float, default=OFFSETS, metavar="SECONDS",
                   help="where to look relative to each time (default: -2 0 3 6)")
    p.set_defaults(run=cut_candidates)

    p = commands.add_parser("finish", help="save the screenshots listed in moments.json and delete the video file")
    p.add_argument("video", help="YouTube URL or video ID")
    p.add_argument("--keep-video", action="store_true", help="keep the downloaded video and candidate frames")
    p.set_defaults(run=finish)

    p = commands.add_parser("find", help="look up extracted videos; with no words, list them all")
    p.add_argument("query", nargs="*", help="URL, video ID, or words from the title, channel, tags or moments")
    p.set_defaults(run=find)

    p = commands.add_parser("index", help="rebuild INDEX.md from the video folders")
    p.add_argument("--migrate", action="store_true", help="move old ID-only folders into channel folders first")
    p.set_defaults(run=index)

    argv = sys.argv[1:] if argv is None else argv
    # An ID may start with "-", which argparse would take for an option. No option here is 11 characters long.
    argv = [youtube.watch_url(a) if re.fullmatch(r"-[A-Za-z0-9_-]{10}", a) else a for a in argv]
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except RetryLater as e:
        print(f"error: {e}", file=sys.stderr)
        return 3
    except ExtractorError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
