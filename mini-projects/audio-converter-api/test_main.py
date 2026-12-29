"""Tests for the audio converter API.

Synthetic audio is generated with ffmpeg itself (a 1-second sine tone),
so no binary fixture needs to live in the repo.
"""

import subprocess

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


@pytest.fixture(scope="module")
def tone_wav(tmp_path_factory):
    path = tmp_path_factory.mktemp("audio") / "tone.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
         "-i", "sine=frequency=440:duration=1", str(path)],
        check=True,
    )
    return path.read_bytes()


def convert(data, filename, to):
    return client.post(
        "/convert",
        files={"file": (filename, data, "application/octet-stream")},
        data={"to": to},
    )


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["ffmpeg"] is True


def test_convert_wav_to_mp3(tone_wav):
    r = convert(tone_wav, "tone.wav", "mp3")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("audio/mpeg")
    assert 'filename="tone.mp3"' in r.headers["content-disposition"]
    assert len(r.content) > 1000


def test_convert_wav_to_ogg(tone_wav):
    r = convert(tone_wav, "tone.wav", "ogg")
    assert r.status_code == 200
    assert r.content[:4] == b"OggS"


def test_convert_mp3_back_to_wav(tone_wav):
    mp3 = convert(tone_wav, "tone.wav", "mp3").content
    r = convert(mp3, "tone.mp3", "wav")
    assert r.status_code == 200
    assert r.content[:4] == b"RIFF"


def test_format_is_case_insensitive(tone_wav):
    r = convert(tone_wav, "tone.wav", "MP3")
    assert r.status_code == 200


def test_rejects_format_outside_allowlist(tone_wav):
    r = convert(tone_wav, "tone.wav", "exe")
    assert r.status_code == 422


def test_rejects_shell_injection_format(tone_wav):
    r = convert(tone_wav, "tone.wav", "mp3; rm -rf /")
    assert r.status_code == 422


def test_rejects_empty_file():
    r = convert(b"", "empty.wav", "mp3")
    assert r.status_code == 422


def test_rejects_non_audio_file():
    r = convert(b"ini bukan audio sama sekali", "notes.txt", "mp3")
    assert r.status_code == 422


def test_rejects_oversized_upload(monkeypatch):
    import main

    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    r = convert(b"x" * 100, "big.wav", "mp3")
    assert r.status_code == 413
