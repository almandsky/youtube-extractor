"""The whole workflow through main(), with YouTube replaced by fixtures and a real ffmpeg on a generated video."""

import json
import subprocess

import imageio_ffmpeg
import pytest

from youtube_extractor import store, youtube
from youtube_extractor.cli import main
from youtube_extractor.errors import RetryLater

VID = "-bc123DEF_-"  # a real ID may start with a dash, which a command line takes for an option
VIDEO_FOLDER = f"Colours/2026-11-14_Red - Blue_{VID}"
SEGMENTS = [
    {"text": "welcome to\nthe red part", "start": 0.4, "duration": 2.1},
    {"text": "now the blue part", "start": 5.25, "duration": 3.0},
]


@pytest.fixture(scope="session")
def red_then_blue(tmp_path_factory):
    """A 10-second video: red for 5 seconds, then blue, with one keyframe so seeking has to be exact."""
    path = tmp_path_factory.mktemp("video") / "video.mp4"
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error",
        "-f", "lavfi", "-i", "color=red:s=320x180:r=10:d=5", "-f", "lavfi", "-i", "color=blue:s=320x180:r=10:d=5",
        "-filter_complex", "concat=n=2:v=1", "-g", "1000", "-pix_fmt", "yuv420p", str(path),
    ], check=True)
    return path


@pytest.fixture
def fake_youtube(monkeypatch, red_then_blue):
    calls = []

    def metadata(vid):
        calls.append("metadata")
        info = {"id": vid, "title": "Red | Blue", "channel": "Colours", "upload_date": "20261114", "duration": 10,
                "tags": ["paint"], "description": "A test"}
        return youtube.select_metadata(info)

    def transcript(vid, wanted, spoken):
        calls.append("transcript")
        return {"video_id": vid, "language": "English", "language_code": "en", "is_generated": False,
                "segments": SEGMENTS}, None

    def download(vid, folder):
        calls.append("download")
        (folder / "video.mp4").write_bytes(red_then_blue.read_bytes())
        return folder / "video.mp4"

    monkeypatch.setattr(youtube, "fetch_metadata", metadata)
    monkeypatch.setattr(youtube, "fetch_transcript", transcript)
    monkeypatch.setattr(youtube, "download_video", download)
    return calls


def colour(image) -> str:
    raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(image), "-vf", "scale=1:1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return "red" if raw[0] > raw[2] else "blue"


def write_moments(videos, *moments):
    (videos / VIDEO_FOLDER / "moments.json").write_text(json.dumps(list(moments)))


def test_fetch_saves_the_video_once_and_keeps_segment_times(videos, fake_youtube, capsys):
    assert main(["fetch", VID]) == 0
    assert json.loads((videos / VIDEO_FOLDER / "transcript.json").read_text())["segments"] == SEGMENTS
    assert "[00:00:05] now the blue part" in (videos / VIDEO_FOLDER / "transcript.md").read_text()
    index = (videos / "INDEX.md").read_text()
    assert "Red \\| Blue" in index and f"](./Colours/2026-11-14_Red%20-%20Blue_{VID}/)" in index

    assert main(["fetch", f"https://youtu.be/{VID}"]) == 0
    assert "Already extracted" in capsys.readouterr().out
    assert fake_youtube == ["metadata", "transcript"]


def test_refused_transcript_is_fetched_again_next_time(videos, fake_youtube, monkeypatch):
    working = youtube.fetch_transcript

    def refused(*args):
        raise RetryLater("blocked")

    monkeypatch.setattr(youtube, "fetch_transcript", refused)
    assert main(["fetch", VID]) == 3
    assert (videos / VIDEO_FOLDER / "metadata.json").is_file()
    monkeypatch.setattr(youtube, "fetch_transcript", working)
    assert main(["fetch", VID]) == 0
    assert (videos / VIDEO_FOLDER / "transcript.json").is_file()


def test_index_migrates_legacy_extract_without_refetching(videos, fake_youtube, capsys):
    assert main(["fetch", VID]) == 0
    folder = videos / VIDEO_FOLDER
    shot = folder / "screenshots" / "frame.jpg"
    shot.parent.mkdir()
    shot.write_bytes(b"saved screenshot")
    write_moments(videos, {"time": 1, "title": "Red", "why": "", "image": "screenshots/frame.jpg"})
    original = {path.relative_to(folder): path.read_bytes() for path in folder.rglob("*") if path.is_file()}
    legacy = videos / VID
    folder.rename(legacy)

    assert main(["find", VID]) == 0
    assert str(legacy) in capsys.readouterr().out
    assert main(["index", "--migrate"]) == 0
    assert "Moved 1 video folder" in capsys.readouterr().out
    assert not legacy.exists()
    assert {path.relative_to(folder): path.read_bytes() for path in folder.rglob("*") if path.is_file()} == original
    assert f"](./Colours/2026-11-14_Red%20-%20Blue_{VID}/)" in (videos / "INDEX.md").read_text()
    assert main(["index", "--migrate"]) == 0
    assert "Moved 0 video folder" in capsys.readouterr().out
    assert main(["fetch", VID]) == 0
    assert fake_youtube == ["metadata", "transcript"]


def test_folder_name_handles_missing_date_and_unsafe_metadata(videos):
    folder = store.new_video_dir({"id": VID, "channel": "..", "title": "Live/Now? #1 " + "文" * 100})
    assert folder.parent == videos / "Unknown channel"
    assert folder.name.startswith("undated_Live-Now- #1 ")
    assert folder.name.endswith(f"_{VID}")
    assert len(folder.name.encode("utf-8")) <= 255


def test_frames_then_finish(videos, fake_youtube, capsys):
    main(["fetch", VID])
    assert main(["frames", VID, "0:05", "--offsets", "-1", "0.5"]) == 0
    candidates = videos / VIDEO_FOLDER / "work" / "candidates"
    assert colour(candidates / "00-00-04.jpg") == "red"
    assert colour(candidates / "00-00-05.500.jpg") == "blue"
    assert (candidates / "sheet-00-00-05.jpg").is_file()
    assert main(["frames", VID, "0:09"]) == 0  # the offsets that fall past the end are skipped
    assert "00:00:07  00:00:09\n" in capsys.readouterr().out

    write_moments(videos, {"time": "0:05", "frame": 5.5, "title": "Blue: the end!", "why": "It turns blue"},
                  {"time": 1, "title": "Red", "why": "It starts red"})
    assert main(["finish", VID]) == 0
    saved = json.loads((videos / VIDEO_FOLDER / "moments.json").read_text())
    assert [(m["time"], m["frame"], m["image"]) for m in saved] == [
        (1.0, 1.0, "screenshots/00-00-01-red.jpg"), (5.0, 5.5, "screenshots/00-00-05.500-blue-the-end.jpg")]
    assert [colour(videos / VIDEO_FOLDER / m["image"]) for m in saved] == ["red", "blue"]
    assert not (videos / VIDEO_FOLDER / "work").exists()
    assert "| 2 |" in (videos / "INDEX.md").read_text()

    # A finish that fails leaves the earlier screenshots in place.
    write_moments(videos, {"time": 1, "title": "Red", "why": ""}, {"time": 10, "title": "No picture", "why": ""})
    assert main(["finish", VID]) == 1
    assert "No picture at 00:00:10" in capsys.readouterr().err
    assert len(list((videos / VIDEO_FOLDER / "screenshots").iterdir())) == 2


@pytest.mark.parametrize("moment, message", [
    ({"title": "x", "why": "y"}, "needs time"),
    ({"time": "soon", "title": "x", "why": "y"}, "not a time"),
    ({"time": 11, "title": "x", "why": "y"}, "past the end"),
    ({"time": 1, "title": " ", "why": "y"}, "title is empty"),
])
def test_finish_explains_a_bad_moment(videos, fake_youtube, capsys, moment, message):
    main(["fetch", VID])
    write_moments(videos, moment)
    assert main(["finish", VID]) == 1
    assert message in capsys.readouterr().err
    assert "download" not in fake_youtube


def test_find(videos, fake_youtube, capsys):
    assert main(["find"]) == 1
    main(["fetch", VID])
    write_moments(videos, {"time": 1, "title": "Crimson wall", "why": "", "image": "screenshots/x.jpg"})
    for query in (["PAINT", "blue"], ["crimson"], [VID], [f"https://www.youtube.com/watch?v={VID}"], []):
        capsys.readouterr()
        assert main(["find", *query]) == 0
        assert str(videos / VIDEO_FOLDER) in capsys.readouterr().out
    assert main(["find", "red", "cooking"]) == 1


@pytest.mark.parametrize("text, seconds, shown", [
    ("754", 754, "00:12:34"), ("12:34", 754, "00:12:34"), ("1:02:03.5", 3723.5, "01:02:03.500"), ("0", 0, "00:00:00")])
def test_times(text, seconds, shown):
    assert store.parse_time(text) == seconds
    assert store.clock(seconds) == shown
