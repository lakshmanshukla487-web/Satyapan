"""Spot check: a judge's / officer's own file through every applicable detector, a fused verdict, the person's decision, and the live
safeguards report. Stand-in detectors, no model weights needed."""
import pytest

from apps.spotcheck.services import fuse
from tests.conftest import MockDetector, png_bytes, wav_bytes

S = "/api/v1/spot-check"


def _c(state):
    return {"id": state, "label": state, "state": state, "why": f"because {state}"}


@pytest.mark.parametrize("states, verdict", [
    (["flagged", "clear", "inconclusive"], "LIKELY_FAKE"),            # one flag is enough: an alert with its reason
    (["clear", "inconclusive", "not_applicable"], "NO_SIGN_OF_MANIPULATION"),
    (["inconclusive", "unavailable", "not_applicable"], "INCONCLUSIVE"),  # nothing could judge: never called genuine
])
def test_fusion(states, verdict):
    v, reasons = fuse([_c(s) for s in states])
    assert v == verdict and reasons


def _client(make_client, vit=0.1, audio=0.1):
    return make_client(lambda s: {"vit": MockDetector(s, "vit", "visual_deepfake", vit), "audio": MockDetector(s, "audio", "audio_spoof", audio)})


def test_only_officers_can_spot_check(make_client):
    c = _client(make_client)
    assert c.post(S, files={"file": ("x.png", png_bytes(), "image/png")}).status_code == 403
    assert c.post(S).status_code == 403


@pytest.mark.parametrize("score, verdict", [(0.95, "LIKELY_FAKE"), (0.1, "NO_SIGN_OF_MANIPULATION")])
def test_image_through_the_face_model(make_client, score, verdict):
    c = _client(make_client, vit=score)
    r = c.officer.post(S, files={"file": ("judge.png", png_bytes((256, 256)), "image/png")})
    assert r.status_code == 200, r.content
    body = r.json()
    assert body["verdict"] == verdict and body["media"]["kind"] == "image" and len(body["sha256"]) == 64
    assert [x["id"] for x in body["checks"]] == ["face_deepfake"] and body["reasons"]


def _speechy_wav(seconds=3.0, sr=16000):
    """Bursts of sound with pauses (syllable rhythm), so the speech check counts it as speech; a constant tone is not speech."""
    import io
    import numpy as np
    import soundfile as sf
    t = np.arange(int(sr * seconds)) / sr
    env = (np.sin(2 * np.pi * 3 * t) > 0).astype(np.float32)
    b = io.BytesIO()
    sf.write(b, (0.3 * env * np.sin(2 * np.pi * 220 * t)).astype(np.float32), sr, format="WAV", subtype="PCM_16")
    return b.getvalue()


def test_audio_through_the_voice_model(make_client):
    c = _client(make_client, audio=0.92)
    body = c.officer.post(S, files={"file": ("call.wav", _speechy_wav(), "audio/wav")}).json()
    assert body["verdict"] == "LIKELY_FAKE" and body["checks"][0]["id"] == "voice" and body["checks"][0]["state"] == "flagged"
    assert "fake probability 0.92" in body["checks"][0]["why"]


def test_silence_is_inconclusive_not_genuine(make_client):
    c = _client(make_client, audio=0.01)
    body = c.officer.post(S, files={"file": ("quiet.wav", wav_bytes(3.0, silent=True), "audio/wav")}).json()
    assert body["verdict"] == "INCONCLUSIVE" and "speech" in body["checks"][0]["why"]


def test_unsupported_file_is_refused_clearly(make_client):
    c = _client(make_client)
    r = c.officer.post(S, files={"file": ("notes.txt", b"hello there, not media", "text/plain")})
    assert r.status_code == 415 and r.json()["error"]["code"] == "UNSUPPORTED_MEDIA"


def test_spot_check_and_decision_are_audited_without_the_media(make_client):
    from apps.core.models import AuditLog
    c = _client(make_client, vit=0.95)
    body = c.officer.post(S, files={"file": ("judge.png", png_bytes((256, 256)), "image/png")}).json()
    d = c.officer.post(f"{S}/decision", json={"sha256": body["sha256"], "decision": "confirmed_fraud", "note": "kit sample 7"})
    assert d.status_code == 200 and d.json()["recorded"] is True
    rows = {a.action: a.detail for a in AuditLog.objects.filter(action__startswith="officer.spot_check")}
    assert rows["officer.spot_check"]["sha256"] == body["sha256"] and rows["officer.spot_check"]["verdict"] == "LIKELY_FAKE"
    assert rows["officer.spot_check_decision"]["decision"] == "confirmed_fraud"
    assert c.officer.post(f"{S}/decision", json={"sha256": "x", "decision": "genuine"}).status_code == 422


def test_safeguards_are_checked_live(make_client):
    c = _client(make_client)
    from tests.conftest import running_session
    running_session(c)
    r = c.officer.get("/api/v1/safeguards").json()
    by = {i["id"]: i for i in r["items"]}
    assert by["no_raw_media"]["ok"] and "columns able to hold a file: 0" in by["no_raw_media"]["evidence"]
    assert by["in_memory"]["ok"] and by["tamper_evident"]["ok"] and "1 intact" in by["tamper_evident"]["evidence"]
    assert c.get("/api/v1/safeguards").status_code == 403
