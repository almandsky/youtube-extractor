import socket

import pytest


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Tests never reach YouTube (AGENTS.md rule 3): any connection attempt fails the test."""

    def refuse(*args):
        raise AssertionError(f"a test tried to open a network connection: {args[1:]}")

    monkeypatch.setattr(socket.socket, "connect", refuse)


@pytest.fixture(autouse=True)
def videos(tmp_path, monkeypatch):
    """Each test gets its own empty videos folder."""
    monkeypatch.setenv("YOUTUBE_EXTRACTOR_DIR", str(tmp_path / "videos"))
    return tmp_path / "videos"
