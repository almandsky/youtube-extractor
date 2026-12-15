"""Everything that talks to YouTube: metadata and video through yt-dlp, transcripts through youtube-transcript-api."""

from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import imageio_ffmpeg
import requests
import yt_dlp
import youtube_transcript_api as yta

from .errors import ExtractorError, RetryLater
from .store import VIDEO_ID

# The video itself has no usable transcript. Any other failure means YouTube refused the request.
ABOUT_THE_VIDEO = (
    yta.TranscriptsDisabled,
    yta.NoTranscriptFound,
    yta.VideoUnavailable,
    yta.InvalidVideoId,
    yta.AgeRestricted,
    yta.VideoUnplayable,
)
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "www.youtube-nocookie.com"}
MAX_HEIGHT = 1080


def video_id(url_or_id: str) -> str:
    """The 11-character ID from an ID or a watch, youtu.be, shorts, embed or live URL."""
    text = url_or_id.strip()
    if VIDEO_ID.fullmatch(text):
        return text
    url = urlparse(text if "://" in text else f"https://{text}")
    parts = [p for p in url.path.split("/") if p]
    found = ""
    if url.hostname == "youtu.be" and parts:
        found = parts[0]
    elif url.hostname in HOSTS:
        if parts == ["watch"]:
            found = parse_qs(url.query).get("v", [""])[0]
        elif len(parts) >= 2 and parts[0] in ("shorts", "embed", "live"):
            found = parts[1]
    if not VIDEO_ID.fullmatch(found):
        raise ExtractorError(f"No YouTube video ID in {url_or_id!r}")
    return found


def watch_url(vid: str) -> str:
    return f"https://www.youtube.com/watch?v={vid}"


def _yt_dlp(**options) -> yt_dlp.YoutubeDL:
    return yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, **options})


def fetch_metadata(vid: str) -> dict:
    try:
        with _yt_dlp() as ydl:
            info = ydl.extract_info(watch_url(vid), download=False)
    except yt_dlp.utils.DownloadError as e:
        raise ExtractorError(f"yt-dlp could not read {vid}: {e.msg}") from e
    return select_metadata(info)


def spoken_language(info: dict) -> str | None:
    """The language of the original audio. info["language"] can be the language of an AI dub instead."""
    audio = [f for f in info.get("formats") or [] if f.get("acodec") not in (None, "none") and f.get("language")]
    original = max(audio, key=lambda f: f.get("language_preference") or -1, default=info)
    return original.get("language")


def select_metadata(info: dict) -> dict:
    """The lasting facts from yt-dlp's info dict, without its hundreds of expiring stream URLs."""
    day = info.get("upload_date")
    return {
        "id": info["id"],
        "url": watch_url(info["id"]),
        "title": info.get("title"),
        "channel": info.get("channel") or info.get("uploader"),
        "channel_id": info.get("channel_id"),
        "channel_url": info.get("channel_url"),
        "channel_follower_count": info.get("channel_follower_count"),
        "upload_date": date(int(day[:4]), int(day[4:6]), int(day[6:])).isoformat() if day else None,
        "duration": info.get("duration"),
        "language": spoken_language(info),
        "view_count": info.get("view_count"),
        "like_count": info.get("like_count"),
        "comment_count": info.get("comment_count"),
        "categories": info.get("categories") or [],
        "tags": info.get("tags") or [],
        "chapters": info.get("chapters") or [],
        "thumbnail": info.get("thumbnail"),
        "live_status": info.get("live_status"),
        "availability": info.get("availability"),
        "age_limit": info.get("age_limit"),
        "description": info.get("description") or "",
        "extracted_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def choose_transcript(available, wanted: list[str], spoken: str | None):
    """The best caption track: a wanted language first, then the spoken one, then any. Manual beats auto-generated."""

    def base(code: str) -> str:
        return code.split("-")[0].lower()

    order = [base(code) for code in [*wanted, *([spoken] if spoken else [])]]

    def rank(t):
        code = base(t.language_code)
        return (order.index(code) if code in order else len(order), t.is_generated)

    return min(available, key=rank, default=None)


def fetch_transcript(vid: str, wanted: list[str], spoken: str | None) -> tuple[dict | None, str | None]:
    """(transcript, None), or (None, reason) when the video has no usable captions. Raises RetryLater if refused."""
    try:
        track = choose_transcript(yta.YouTubeTranscriptApi().list(vid), wanted, spoken)
        if track is None:
            return None, "NoTranscriptFound"
        fetched = track.fetch()
    except ABOUT_THE_VIDEO as e:
        return None, type(e).__name__
    except (yta.CouldNotRetrieveTranscript, requests.RequestException) as e:
        raise RetryLater(f"YouTube refused the transcript request ({type(e).__name__}). Try again later.") from e
    return {
        "video_id": vid,
        "language": fetched.language,
        "language_code": fetched.language_code,
        "is_generated": fetched.is_generated,
        "segments": fetched.to_raw_data(),
    }, None


def download_video(vid: str, folder: Path) -> Path:
    """Download the picture only (no sound), at most 1080p. Reuses a finished download."""
    if done := [p for p in folder.glob("video.*") if p.suffix not in (".part", ".ytdl")]:
        return done[0]
    height = f"[height<={MAX_HEIGHT}]"
    options = {
        "format": f"bv{height}[ext=mp4]/bv{height}/b{height}/bv/b",
        "outtmpl": str(folder / "video.%(ext)s"),
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
    }
    try:
        with _yt_dlp(**options) as ydl:
            info = ydl.extract_info(watch_url(vid), download=True)
    except yt_dlp.utils.DownloadError as e:
        raise ExtractorError(f"yt-dlp could not download {vid}: {e.msg}") from e
    return Path(info["requested_downloads"][0]["filepath"])
