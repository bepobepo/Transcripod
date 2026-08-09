"""End-to-end tests for the Transcripod backend.

These exercise the real speech-to-text pipeline against the bundled sample
audio, so a passing run proves the environment can transcribe audio locally.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_model():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["model"]


def test_sample_is_available():
    res = client.get("/api/sample")
    assert res.status_code == 200
    assert res.json()["available"] is True


def test_transcribe_sample_returns_expected_words():
    res = client.post("/api/transcribe/sample")
    assert res.status_code == 200
    body = res.json()
    assert body["language"] == "en"
    assert body["duration"] > 10
    assert len(body["segments"]) >= 1

    text = body["text"].lower()
    # Words the model reliably recognises from the sample intro.
    for word in ("episode", "audio", "text", "listening"):
        assert word in text, f"expected '{word}' in transcript: {text!r}"
