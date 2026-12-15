from types import SimpleNamespace

import pytest
import youtube_transcript_api as yta

from youtube_extractor import youtube
from youtube_extractor.errors import ExtractorError, RetryLater

VID = "abc123DEF_-"


@pytest.mark.parametrize("text", [
    VID,
    f"https://www.youtube.com/watch?v={VID}",
    f"https://www.youtube.com/watch?app=desktop&v={VID}&list=PL123&t=42s",
    f"youtube.com/watch?v={VID}",
    f"https://youtu.be/{VID}?t=3",
    f"https://m.youtube.com/shorts/{VID}",
    f"https://www.youtube.com/embed/{VID}",
    f"https://www.youtube.com/live/{VID}?feature=share",
])
def test_video_id(text):
    assert youtube.video_id(text) == VID


@pytest.mark.parametrize("text", [
    "", "short", f"https://example.com/watch?v={VID}", "https://www.youtube.com/@channel",
    "https://www.youtube.com/watch?v=../../../etc", f"https://youtu.be/{VID}extra",
])
def test_video_id_rejects(text):
    with pytest.raises(ExtractorError):
        youtube.video_id(text)


def test_spoken_language_is_the_original_audio_not_a_dub():
    # As YouTube returned it on 2026-12-14 for an English talk with AI dubs: info["language"] was "ar".
    info = {"language": "ar", "formats": [
        {"acodec": "none", "language": None},
        {"acodec": "mp4a", "language": "ar", "language_preference": -1},
        {"acodec": "mp4a", "language": "en-US", "language_preference": 10},
    ]}
    assert youtube.spoken_language(info) == "en-US"
    assert youtube.spoken_language({"language": "de"}) == "de"
    assert youtube.spoken_language({}) is None


def track(code, generated):
    return SimpleNamespace(language_code=code, is_generated=generated)


@pytest.mark.parametrize("available, spoken, expected", [
    ([("en", True), ("en-GB", False)], "en", ("en-GB", False)),  # manual beats auto-generated, any English variant
    ([("de", False), ("en", True)], "de", ("en", True)),         # the wanted language comes first
    ([("ar", True), ("ja", True)], "ja", ("ja", True)),          # no English: the spoken language, not a dub
    ([("fr", True), ("ko", False)], None, ("ko", False)),        # nothing known: any manual track
])
def test_choose_transcript(available, spoken, expected):
    chosen = youtube.choose_transcript([track(*t) for t in available], ["en"], spoken)
    assert (chosen.language_code, chosen.is_generated) == expected


def test_transcript_failures_about_the_video_differ_from_refusals(monkeypatch):
    def fail_with(error):
        def fail(self, vid):
            raise error
        monkeypatch.setattr(yta.YouTubeTranscriptApi, "list", fail)

    fail_with(yta.TranscriptsDisabled(VID))
    assert youtube.fetch_transcript(VID, ["en"], "en") == (None, "TranscriptsDisabled")
    fail_with(yta.IpBlocked(VID))
    with pytest.raises(RetryLater, match="IpBlocked"):
        youtube.fetch_transcript(VID, ["en"], "en")
