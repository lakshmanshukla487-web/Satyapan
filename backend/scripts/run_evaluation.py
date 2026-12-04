"""Measure every detector on the independent test kit (scripts/build_eval_kit.py) through the PRODUCTION code paths, and write
docs/eval/results.json, which the website's Accuracy page shows.

    python scripts/run_evaluation.py [--kit ../eval_kit] [--only face,voice,identity,lipsync] [--per-class N]

  face / voice   every file goes through apps/spotcheck (the same path as a judge's file in the Spot check page)
  identity       start photo -> live frame (face match) and eye scan (iris), through analyse_reference and the live detectors
  lipsync        HDTF clips through apps/avsync: genuine, voice shifted by 320 ms, another speaker's voice dubbed in

Reported for each set, positive class = fake: n, ROC AUC, and at the live threshold: accuracy, TPR (fakes caught), FPR (genuine
items wrongly flagged), the share left inconclusive, and the named failure cases (the worst misses and false alarms)."""
from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import platform
import random
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "satyapan.settings")
import django  # noqa: E402

django.setup()
from apps.core.runtime import get_runtime  # noqa: E402
from apps.devlab.metrics import roc_auc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "eval" / "results.json"
FACE_SETS = {"dfd": "DFD face-swap videos (Google/Jigsaw, FaceForensics++)", "dff_swap": "InsightFace face swaps (DeepFakeFace)",
             "dff_diffusion": "Stable Diffusion faces (DeepFakeFace)", "gan140k": "StyleGAN faces vs FFHQ photos (140k Real and Fake Faces)"}
VOICE_SETS = {"asvspoof2019_la": "ASVspoof 2019 LA evaluation set (13 TTS / voice-conversion attacks)",
              "modern_tts": "ElevenLabs v4 voices vs real speeches (HDTF)"}


def metrics(items: list[dict]) -> dict:
    """items: {label real|fake, state flagged|clear|inconclusive|..., score or None, file}."""
    scored = [x for x in items if x.get("score") is not None]
    decided = [x for x in items if x["state"] in ("flagged", "clear")]
    real = [x for x in decided if x["label"] == "real"]
    fake = [x for x in decided if x["label"] == "fake"]
    out = {"n": len(items), "n_real": sum(1 for x in items if x["label"] == "real"), "n_fake": sum(1 for x in items if x["label"] == "fake"),
           "inconclusive": round(1 - len(decided) / len(items), 4) if items else None,
           "auc": roc_auc([(x["score"], int(x["label"] == "fake")) for x in scored])}
    if real and fake:
        tpr = sum(x["state"] == "flagged" for x in fake) / len(fake)
        fpr = sum(x["state"] == "flagged" for x in real) / len(real)
        out.update(tpr=round(tpr, 4), fpr=round(fpr, 4), accuracy=round((sum(x["state"] == "flagged" for x in fake) + sum(x["state"] == "clear" for x in real)) / len(decided), 4),
                   balanced_accuracy=round((tpr + 1 - fpr) / 2, 4))
    misses = sorted((x for x in fake if x["state"] == "clear"), key=lambda x: x["score"])[:5]
    alarms = sorted((x for x in real if x["state"] == "flagged"), key=lambda x: -x["score"])[:5]
    out["worst_misses"] = [{"file": x["file"], "score": round(x["score"], 3)} for x in misses]
    out["worst_false_alarms"] = [{"file": x["file"], "score": round(x["score"], 3)} for x in alarms]
    return out


def run_files(rt, base: Path, sets: dict, check_id: str, per_class: int) -> dict:
    from apps.spotcheck.services import analyse
    res, t0 = {}, time.time()
    for key, title in sets.items():
        items = []
        for label in ("real", "fake"):
            d = base / key / label
            files = sorted(p for p in d.iterdir() if not p.name.endswith(".part")) if d.is_dir() else []
            for f in random.Random(1).sample(files, min(per_class, len(files))):
                try:
                    r = analyse(rt, f.read_bytes(), f.name)
                    c = next(c for c in r["checks"] if c["id"] == check_id)
                    items.append({"file": f"{label}/{f.name}", "label": label, "state": c["state"], "score": c.get("score")})
                except Exception as e:  # noqa: BLE001 - an undecodable file is reported, not fatal
                    items.append({"file": f"{label}/{f.name}", "label": label, "state": "error", "score": None, "error": type(e).__name__})
        if items:
            res[key] = {"title": title, **metrics(items)}
            m = res[key]
            print(f"  {check_id} {key}: n={m['n']} AUC={m['auc']} TPR={m.get('tpr')} FPR={m.get('fpr')} inconclusive={m['inconclusive']} ({time.time() - t0:.0f}s)", flush=True)
    return res


def summary(sets: dict) -> dict:
    ok = [m for m in sets.values() if m.get("tpr") is not None]
    if not ok:
        return {}
    w = [m["n"] for m in ok]
    return {"sets": len(ok), "items": sum(w), "tpr": round(float(np.average([m["tpr"] for m in ok], weights=w)), 4),
            "fpr": round(float(np.average([m["fpr"] for m in ok], weights=w)), 4),
            "auc_range": [min(m["auc"] for m in ok if m["auc"] is not None), max(m["auc"] for m in ok if m["auc"] is not None)]}


def identity(rt, base: Path) -> dict:
    from PIL import Image
    from apps.biometrics.services import analyse_reference
    fm, es = rt.registry.get("facematch"), rt.registry.get("eyescan")
    if not (fm and fm.ensure_loaded() and es and es.ensure_loaded()):
        return {"error": "face or eye models unavailable"}

    def jpeg(p, width, q):
        im = Image.open(p).convert("RGB")
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q)
        return np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGB"))
    ids = sorted(p.name for p in (base / "celeba_pairs").iterdir() if p.is_dir())
    refs = {}
    for i in ids:
        a = analyse_reference(rt, jpeg(base / "celeba_pairs" / i / "1.png", 1280, 92))
        if a["accepted"]:
            refs[i] = a
    rnd, sims, verdicts = random.Random(1), {"genuine": [], "impostor": []}, {"genuine": {}, "impostor": {}}
    for i, a in refs.items():
        for o in [i] + rnd.sample([x for x in ids if x != i], 12):
            k = "genuine" if o == i else "impostor"
            if a["_embedding"]:
                r = fm.analyze({"img": jpeg(base / "celeba_pairs" / o / "2.png", 640, 85), "ref": a["_embedding"]})
                if r["status"] == "ok":
                    sims[k].append(r["details"]["similarity"])
            if a["iris_check"] == "ok":
                r = es.analyze({"frames": [jpeg(base / "celeba_pairs" / o / "2.png", 1280, 92)], "ref": a["_iris"]})
                v = (r.get("details") or {}).get("verdict") or r.get("error_code") or r["status"]
                verdicts[k][v] = verdicts[k].get(v, 0) + 1
    thr = rt.settings.face_cosine_threshold
    g, m = np.array(sims["genuine"]), np.array(sims["impostor"])
    return {"face_match": {"title": "CelebA-HQ: two different photos of the same person vs other people", "people": len(ids), "start_photos_accepted": len(refs),
                           "genuine_pairs": int(len(g)), "impostor_pairs": int(len(m)), "threshold": thr,
                           "genuine_accepted": round(float(np.mean(g >= thr)), 4) if len(g) else None,
                           "impostors_accepted": round(float(np.mean(m >= thr)), 4) if len(m) else None,
                           "auc": roc_auc([(float(s), 1) for s in g] + [(float(s), 0) for s in m])},
            "iris": {"title": "Same pairs, close-up eye comparison", "verdicts": verdicts,
                     "note": "Below IRIS_MIN_VERDICT_PX the iris gives 'uncertain' on purpose: at webcam resolution it barely separates people."}}


def lipsync(rt, base: Path) -> dict:
    import av
    import soundfile as sf
    from PIL import Image
    from apps.avsync import pipeline
    from apps.biometrics import faces
    from apps.core.media import decode_audio, decode_image, resample
    det, eng = rt.registry.get("syncnet"), faces.engine_or_none(rt.settings.model_dir)
    if not (det and det.ensure_loaded() and eng):
        return {"error": "SyncNet or face detector unavailable"}

    def load(p):
        c = av.open(str(p))
        frames = [(float(f.time), f.to_ndarray(format="rgb24")) for f in c.decode(c.streams.video[0])]
        c = av.open(str(p))
        rs = av.AudioResampler(format="s16", layout="mono", rate=48000)
        pcm = np.concatenate([g.to_ndarray().reshape(-1) for f in c.decode(c.streams.audio[0]) for g in rs.resample(f)])
        return frames, pcm.astype(np.float32) / 32768.0

    def run(frames, audio, start, audio_start):  # what the browser uploads (4 s, 480 px JPEG q70 + WAV), then the view's steps
        jpgs, times = [], []
        for t, rgb in frames:
            if start <= t < start + 4.0 and len(jpgs) < 90:
                im = Image.fromarray(rgb)
                im = im.resize((480, round(im.height * 480 / im.width)))
                b = io.BytesIO()
                im.save(b, "JPEG", quality=70)
                jpgs.append(b.getvalue())
                times.append(round(t - start, 3))
        w = io.BytesIO()
        sf.write(w, audio[int(audio_start * 48000): int((audio_start + 4.2) * 48000)], 48000, format="WAV", subtype="PCM_16")
        wave, sr = decode_audio(w.getvalue(), 15)
        wave16 = resample(wave, sr, 16000)
        fr = [np.asarray(decode_image(j, 4096)) for j in jpgs]
        duration = min(len(wave16) / 16000.0, times[-1])
        crops, _ = pipeline.crop_faces([fr[i] for i in pipeline.resample_to_grid(times, len(fr), duration)], eng.detect)
        return None if crops is None else det.analyze({"frames": crops, "wave": wave16[: int(len(crops) * 640)]})
    clips = sorted((base / "hdtf").glob("*.mp4"))
    data = {c: load(c) for c in clips}
    out = {k: {"verdicts": {}, "confidence": [], "flagged": 0, "n": 0} for k in ("genuine", "shifted_320ms", "dubbed_other_voice")}
    for i, c in enumerate(clips):
        frames, audio = data[c]
        other = data[clips[(i + 7) % len(clips)]][1]
        for k, aud, ast in (("genuine", audio, 3.0), ("shifted_320ms", audio, 2.68), ("dubbed_other_voice", other, 3.0)):
            r = run(frames, aud, 3.0, ast)
            o = out[k]
            o["n"] += 1
            v = "NO_FACE" if r is None else (r["details"]["verdict"] if r["status"] == "ok" else r.get("error_code"))
            o["verdicts"][v] = o["verdicts"].get(v, 0) + 1
            if r is not None and r["status"] == "ok":
                o["confidence"].append(r["details"]["confidence"])
                o["flagged"] += int(r["score"] >= det.threshold)
    for o in out.values():
        cf = o.pop("confidence")
        o["confidence_median"] = round(float(np.median(cf)), 2) if cf else None
        o["confidence_range"] = [round(min(cf), 2), round(max(cf), 2)] if cf else None
        o["flagged_rate"] = round(o["flagged"] / o["n"], 4) if o["n"] else None
    return {"title": "HDTF talking-head clips (one per speaker), sent the way the browser sends them", "clips": len(clips), "conditions": out}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit", default=str(ROOT / "eval_kit"))
    ap.add_argument("--only", default="face,voice,identity,lipsync")
    ap.add_argument("--per-class", type=int, default=300)
    a = ap.parse_args()
    kit, only, rt = Path(a.kit), set(a.only.split(",")), get_runtime()
    cfg = rt.settings
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    except OSError:
        commit = ""
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    det = dict(old.get("detectors") or {})
    if "face" in only:
        sets = run_files(rt, kit / "face", FACE_SETS, "face_deepfake", a.per_class)
        fd = rt.registry.get("vit")
        probe = cfg.face_deepfake_model == "probe"
        det["face_deepfake"] = {"model": (fd.model_id if fd else "") if probe else cfg.video_model_repo, "threshold": fd.threshold if fd else None,
                                "trained_on": "our probe: the training pool of scripts/build_eval_kit.py --train (same four sources, never the test files)"
                                if probe else "prithivMLmods' own set (OpenForensics-based 'Deepfake and real images'): all four test sets are unseen",
                                "sets": sets, "summary": summary(sets)}
        pj = ROOT / "docs" / "eval" / "face_probe.json"
        if probe and pj.exists():
            det["face_deepfake"]["held_out_dataset"] = json.loads(pj.read_text()).get("held_out_dataset")
    if "voice" in only:
        sets = run_files(rt, kit / "voice", VOICE_SETS, "voice", a.per_class)
        det["voice"] = {"model": "fine-tuned wav2vec2 (team's own)", "threshold": cfg.audio_flag_threshold,
                        "trained_on": "garystafford/deepfake-audio-detection (1,866 clips); both test sets are unseen", "sets": sets, "summary": summary(sets)}
    if "identity" in only and (kit / "identity/celeba_pairs").is_dir():
        det.update(identity(rt, kit / "identity"))
    if "lipsync" in only and (kit / "lipsync/hdtf").is_dir():
        det["lipsync"] = {"threshold": None, **lipsync(rt, kit / "lipsync")}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "code_commit": commit,
                               "machine": f"{platform.machine()} {platform.system()}, CPU only", "detectors": det}, indent=1))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
