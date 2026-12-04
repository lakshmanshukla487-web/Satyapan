"""Spot check: one file through every detector that applies to it, fused into one verdict a person can act on.

  image  -> face deepfake (ViT)
  audio  -> voice clone / synthetic speech (fine-tuned wav2vec2)
  video  -> face deepfake on 16 frames + voice on the soundtrack + lip sync (SyncNet) on the 4 s with the most speech

Each check ends as flagged / clear / inconclusive (with the reason). The verdict: LIKELY_FAKE when any check is flagged,
NO_SIGN_OF_MANIPULATION when at least one check is clear and none is flagged, INCONCLUSIVE otherwise. Thresholds are the live
pipeline's own settings, so a spot check judges a file exactly the way a live session would. Nothing is stored except the file's
SHA-256 fingerprint and the outcome (audit log)."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from apps.avsync import pipeline
from apps.biometrics import faces
from apps.spotcheck.media import AUDIO, IMAGE, SR, VIDEO, decode

MIN_FRAMES = 3          # scored video frames needed for a face verdict
MIN_SPEECH_S = 1.0      # seconds of speech needed for a voice verdict
RESULTS = Path(__file__).resolve().parents[3] / "docs" / "eval" / "results.json"
VERDICT_TEXT = {
    "LIKELY_FAKE": "Likely manipulated: at least one independent check found signs of a deepfake.",
    "NO_SIGN_OF_MANIPULATION": "No sign of manipulation found by the checks that could run. This is not proof that the file is genuine.",
    "INCONCLUSIVE": "Inconclusive: no check could give a clear answer for this file (see each check for why).",
}


def _check(cid: str, label: str, state: str, why: str, **extra) -> dict:
    return {"id": cid, "label": label, "state": state, "why": why, **extra}


def reliability() -> dict:
    """Measured accuracy per check (docs/eval/results.json, written by scripts/run_evaluation.py), shown next to every result."""
    try:
        r = json.loads(RESULTS.read_text())
    except (OSError, ValueError):
        return {}
    return {k: v.get("summary") for k, v in (r.get("detectors") or {}).items() if isinstance(v, dict)}


def _face(rt, frames: list[np.ndarray]) -> dict:
    det = rt.registry.get("vit")
    if det is None or not det.ensure_loaded():
        return _check("face_deepfake", "Face deepfake model", "unavailable", f"Model not available ({getattr(det, '_error', 'disabled')}).")
    scores, skipped = [], {}
    for rgb in frames:
        r = det.analyze(Image.fromarray(rgb))
        if r["status"] == "ok" and r["score"] is not None:
            scores.append(float(r["score"]))
        else:
            skipped[r.get("error_code") or r["status"]] = skipped.get(r.get("error_code") or r["status"], 0) + 1
    thr = det.threshold
    base = {"threshold": thr, "frames_scored": len(scores), "frames_skipped": skipped}
    need = 1 if len(frames) == 1 else MIN_FRAMES
    if len(scores) < need:
        reason = ", ".join(f"{v} x {k.replace('_', ' ').lower()}" for k, v in skipped.items()) or "nothing scored"
        return _check("face_deepfake", "Face deepfake model", "inconclusive", f"Not enough usable face images ({reason}).", **base)
    mean = float(np.mean(scores))
    flagged_frac = float(np.mean([s >= thr for s in scores]))
    base.update(score=round(mean, 4), flagged_fraction=round(flagged_frac, 3), frame_scores=[round(s, 3) for s in scores[:16]])
    if mean >= thr:
        return _check("face_deepfake", "Face deepfake model", "flagged",
                      f"The face looked generated or swapped: average fake probability {mean:.2f} (threshold {thr:.2f})"
                      + (f", {flagged_frac:.0%} of {len(scores)} frames above it." if len(scores) > 1 else "."), **base)
    return _check("face_deepfake", "Face deepfake model", "clear",
                  f"The face looked like a real camera picture: average fake probability {mean:.2f} (threshold {thr:.2f}).", **base)


def _voice(rt, wave: np.ndarray | None) -> dict:
    label = "Voice clone / synthetic speech model"
    det = rt.registry.get("audio")
    if wave is None:
        return _check("voice", label, "not_applicable", "The file has no sound.")
    if det is None or not det.ensure_loaded():
        return _check("voice", label, "unavailable", f"Model not available ({getattr(det, '_error', 'disabled')}).")
    speech_s = pipeline.speech_fraction(wave) * len(wave) / SR
    if speech_s < MIN_SPEECH_S:
        return _check("voice", label, "inconclusive", f"Not enough speech to judge ({speech_s:.1f} s; at least {MIN_SPEECH_S:.0f} s needed).")
    r = det.analyze((wave, SR))
    if r["status"] != "ok" or r["score"] is None:
        return _check("voice", label, "inconclusive", f"The voice could not be scored ({r.get('error_code') or r['status']}).")
    s, thr = float(r["score"]), det.threshold
    d = r.get("details") or {}
    base = {"score": round(s, 4), "threshold": thr, "worst_window": d.get("worst_window"), "windows": d.get("windows")}
    if s >= thr:
        return _check("voice", label, "flagged", f"The voice sounded synthetic or cloned: fake probability {s:.2f} (threshold {thr:.2f}).", **base)
    return _check("voice", label, "clear", f"The voice sounded like a real person speaking: fake probability {s:.2f} (threshold {thr:.2f}).", **base)


def _lipsync(rt, window: list[tuple[float, np.ndarray]], wave: np.ndarray | None, start: float) -> dict:
    label = "Lip sync (voice matches the lips, SyncNet)"
    det = rt.registry.get("syncnet")
    if wave is None:
        return _check("lipsync", label, "not_applicable", "The video has no sound.")
    if det is None or not det.ensure_loaded():
        return _check("lipsync", label, "unavailable", f"Model not available ({getattr(det, '_error', 'disabled')}).")
    seg = wave[int(start * SR): int((start + 4.0) * SR)]
    if len(window) < 20 or pipeline.speech_fraction(seg) < 0.25:
        return _check("lipsync", label, "inconclusive", "No stretch with enough speech and video to compare lips and voice.")
    eng = faces.engine_or_none(rt.settings.model_dir)
    if eng is None:
        return _check("lipsync", label, "unavailable", "Face detector not available.")
    times = [t - start for t, _ in window]
    duration = min(len(seg) / SR, times[-1])
    idx = pipeline.resample_to_grid(times, len(window), duration)
    crops, info = pipeline.crop_faces([window[i][1] for i in idx], eng.detect)
    if crops is None:
        return _check("lipsync", label, "inconclusive", f"No steady face in the speaking part (face found in {info['face_coverage']:.0%} of checked frames).")
    r = det.analyze({"frames": crops, "wave": seg[: int(len(crops) * 640)]})
    if r["status"] != "ok":
        return _check("lipsync", label, "inconclusive", f"Lip sync could not be measured ({r.get('error_code') or r['status']}).")
    d = r["details"]
    base = {"score": r["score"], "threshold": det.threshold, "confidence": d["confidence"], "offset_ms": d["offset_ms"], "verdict": d["verdict"],
            "window": [round(start, 2), round(start + 4.0, 2)]}
    if r["score"] >= det.threshold:
        why = (f"Voice and lips are out of step by {abs(d['offset_ms'])} ms, typical of a separately injected voice or video."
               if d["verdict"] == "shifted" else f"The voice does not belong to these lip movements (sync confidence {d['confidence']:.1f}).")
        return _check("lipsync", label, "flagged", why, **base)
    if d["verdict"] == "in_sync":
        return _check("lipsync", label, "clear", f"Voice and lip movements match (sync confidence {d['confidence']:.1f}).", **base)
    return _check("lipsync", label, "inconclusive", f"Weak relation between voice and lips (sync confidence {d['confidence']:.1f}): neither confirmed nor ruled out.", **base)


def fuse(checks: list[dict]) -> tuple[str, list[str]]:
    flagged = [c for c in checks if c["state"] == "flagged"]
    clear = [c for c in checks if c["state"] == "clear"]
    if flagged:
        return "LIKELY_FAKE", [c["why"] for c in flagged]
    if clear:
        return "NO_SIGN_OF_MANIPULATION", [c["why"] for c in clear]
    return "INCONCLUSIVE", [c["why"] for c in checks if c["state"] in ("inconclusive", "unavailable")]


def analyse(rt, data: bytes, filename: str) -> dict:
    """PURE computation (models only, no database): runs in the inference worker pool."""
    t0 = time.perf_counter()
    cfg = rt.settings
    m = decode(data, filename, cfg.spotcheck_max_seconds, cfg.max_image_dimension)
    if m.kind == IMAGE:
        checks = [_face(rt, [m.image])]
    elif m.kind == AUDIO:
        checks = [_voice(rt, m.wave)]
    else:
        checks = [_face(rt, [f for _, f in m.frames]), _voice(rt, m.wave), _lipsync(rt, m.window, m.wave, m.window_start)]
    verdict, reasons = fuse(checks)
    return {"sha256": hashlib.sha256(data).hexdigest(), "media": {"kind": m.kind, "format": m.fmt, "duration_s": m.duration_s or None,
            "width": m.width or None, "height": m.height or None, "has_audio": m.wave is not None},
            "verdict": verdict, "verdict_text": VERDICT_TEXT[verdict], "reasons": reasons, "checks": checks,
            "reliability": {c["id"]: reliability().get(c["id"]) for c in checks},
            "elapsed_s": round(time.perf_counter() - t0, 2),
            "privacy": "Analysed in memory and discarded. Only the SHA-256 fingerprint and this outcome are kept (audit log)."}


__all__ = ["analyse", "fuse", "VIDEO", "IMAGE", "AUDIO"]
