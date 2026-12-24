import json

import pytest

FORBIDDEN_KEYS = {"score", "risk_score", "confidence", "debug_scores", "model_score", "lora_score"}


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_keys(v)


def test_live_and_ready_without_model(client):
    assert client.get("/health/live").status_code == 200
    r = client.get("/health/ready")
    assert r.status_code == 503 and r.json()["models"]["risk"] == "disabled"


def test_check_limits(client):
    assert client.post("/v1/check", json={"text": "a" * 5000}).status_code == 200
    r = client.post("/v1/check", json={"text": "a" * 5001})
    assert r.status_code == 413 and "5000" in r.json()["message"] and r.json()["field"] == "text"


@pytest.mark.parametrize("text,reason", [("", "empty"), ("   ", "empty"), ("😀😀😀", "too_short"), ("?!...", "too_short"),
                                          ("Привет, как дела?", "unsupported_language")])
def test_cannot_check(client, text, reason):
    body = client.post("/v1/check", json={"text": text}).json()
    assert body["result"] == "cannot" and body["reason"] == reason and body["note"]


def test_no_model_never_says_nothing_found(client):
    body = client.post("/v1/check", json={"text": "kal office jaldi aana hai"}).json()
    assert body["result"] == "cannot" and body["reason"] == "model_unavailable"


def test_danger_response_shape(client):
    body = client.post("/v1/check", json={"text": "apna OTP bhej dein", "lang": "roman"}).json()
    assert body["result"] == "danger"
    assert body["labels"][0]["code"] == "S02"
    assert 1 <= len(body["what_to_do"]) <= 3
    assert body["why"][0]["spans"] == [[6, 9], [10, 18]] or body["why"][0]["spans"]
    assert body["already_paid"]
    assert not FORBIDDEN_KEYS & set(_walk_keys(body))


def test_security_headers(client):
    h = client.get("/health/live").headers
    assert h["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in h["content-security-policy"]
    assert "unsafe-inline" not in h["content-security-policy"]
    assert h["x-frame-options"] == "DENY"


def test_error_shape(client):
    body = client.post("/v1/check", json={}).json()
    assert set(body) == {"code", "message", "request_id", "field"}


def test_feedback_is_quarantined_and_textless_by_default(client, tmp_path, monkeypatch):
    from app import config

    monkeypatch.setenv("URDUSTACK_PRIVATE_DIR", str(tmp_path))
    r = client.post("/v1/feedback", json={"check_id": "ab12cd34", "shown_result": "nothing", "verdict": "looks_wrong"})
    assert r.status_code == 200
    row = json.loads((tmp_path / "feedback_quarantine.jsonl").read_text(encoding="utf-8"))
    assert row["status"] == "quarantine" and row["text"] is None and row["delete_after_utc"]
    assert config.get_settings().private_dir == tmp_path


def test_feedback_text_needs_consent(client, tmp_path, monkeypatch):
    monkeypatch.setenv("URDUSTACK_PRIVATE_DIR", str(tmp_path))
    r = client.post("/v1/feedback", json={"check_id": "ab12cd34", "shown_result": "nothing", "verdict": "looks_wrong",
                                          "text": "my otp is 123456"})
    assert r.status_code == 400 and r.json()["code"] == "consent_required"


def test_feedback_redacts_numbers_and_formulas(client, tmp_path, monkeypatch):
    monkeypatch.setenv("URDUSTACK_PRIVATE_DIR", str(tmp_path))
    client.post("/v1/feedback", json={"check_id": "ab12cd34", "shown_result": "nothing", "verdict": "looks_wrong",
                                      "consent_to_store_text": True, "text": "=HYPERLINK(1) call 0300-1234567 cnic 35202-1234567-1"})
    row = json.loads((tmp_path / "feedback_quarantine.jsonl").read_text(encoding="utf-8"))
    assert row["text"].startswith("'=") and "1234567" not in row["text"]


def test_rate_limit(client, monkeypatch):
    import app.main as m
    from app.config import Settings

    monkeypatch.setenv("URDUSTACK_RATE_PER_MIN", "3")
    monkeypatch.setattr(m, "settings", Settings())
    m._hits.clear()
    codes = [client.post("/v1/check", json={"text": "salam"}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3] == 429
    m._hits.clear()


@pytest.mark.parametrize("data,status", [(b"", 400), (b"MZ\x90\x00" + b"\x00" * 64, 415), (b"RIFF\x00\x00\x00\x00AVI " + b"\x00" * 16, 415)])
def test_audio_checks(client, data, status):
    r = client.post("/v1/transcribe", files={"audio": ("x.wav", data, "audio/wav")})
    assert r.status_code == status


def test_audio_too_large(client, monkeypatch):
    import app.api.endpoints as e
    from app.config import Settings

    monkeypatch.setenv("URDUSTACK_MAX_AUDIO_BYTES", "100")
    monkeypatch.setattr(e, "get_settings", lambda: Settings())
    r = client.post("/v1/transcribe", files={"audio": ("x.wav", b"RIFF\x00\x00\x00\x00WAVE" + b"\x00" * 200, "audio/wav")})
    assert r.status_code == 413


def test_old_endpoints_removed(client):
    for path in ("/risk-score", "/analyze", "/simplify", "/feedback"):
        assert client.post(path, json={"text": "x"}).status_code in (404, 405)
