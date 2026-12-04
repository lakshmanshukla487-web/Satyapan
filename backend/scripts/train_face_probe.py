"""Train our face deepfake classifier (CLIP features + logistic regression, apps/visual/faceprobe.py) and measure how it generalises.

    python scripts/build_eval_kit.py --train      # test kit + a separate training pool (never the same files)
    python scripts/train_face_probe.py            # -> models/face_probe.json (committed) + docs/eval/face_probe.json

Honesty rules built in:
  * training uses eval_kit/train/* only; the test kit (eval_kit/face/*) is never trained on;
  * the regularisation strength is chosen by leave-one-SOURCE-out cross-validation INSIDE the training pool (test sets play no part);
  * "held-out dataset" results: for each test set, a probe trained WITHOUT that entire source (another generator, other people,
    other cameras) - the honest estimate for a jury's unknown kit. "Held-out files": the shipped probe, trained on all four sources.
Each training/test item is the SAME square face crop the live pipeline uses (apps/biometrics/faces.square_face_crop). Videos: 8
frames per training video, 16 per test video; a test video's score is the mean over its frames."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "satyapan.settings")
import django  # noqa: E402

django.setup()
from apps.biometrics.faces import square_face_crop  # noqa: E402
from apps.core.runtime import get_runtime  # noqa: E402
from apps.devlab.metrics import roc_auc  # noqa: E402
from apps.visual.faceprobe import CLIP_DIR, PROBE_FILE, ClipFeatures, train  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SETS = ("dfd", "dff_swap", "dff_diffusion", "gan140k")
IMAGES, VIDEOS = (".jpg", ".jpeg", ".png", ".webp"), (".mp4", ".mov", ".avi", ".mkv", ".webm")
L2_GRID = (0.1, 0.3, 1.0, 3.0, 10.0)


def frames(path: Path, n: int) -> list[np.ndarray]:
    if path.suffix.lower() in IMAGES:
        from PIL import Image, ImageOps
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        return [np.asarray(im)]
    import cv2
    cap = cv2.VideoCapture(str(path))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    out = []
    for i in np.linspace(total * 0.05, total * 0.95, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, bgr = cap.read()
        if ok:
            h, w = bgr.shape[:2]
            if w > 1280:  # what the spot check keeps
                bgr = cv2.resize(bgr, (1280, round(h * 1280 / w)), interpolation=cv2.INTER_AREA)
            out.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()
    return out


def embed_items(clip: ClipFeatures, cfg, base: Path, n_frames: int, cache: Path) -> list[dict]:
    """[{set, label, file, emb (k,768)}] for every file under base/<set>/{real,fake}; embeddings are cached on disk."""
    items, t0 = [], time.time()
    cache.mkdir(parents=True, exist_ok=True)
    for s in SETS:
        for label in ("real", "fake"):
            d = base / s / label
            for f in sorted(d.iterdir()) if d.is_dir() else []:
                if f.name.endswith(".part") or f.suffix.lower() not in IMAGES + VIDEOS:
                    continue
                key = hashlib.sha1(f"{f.resolve()}|{f.stat().st_size}|{n_frames}|{cfg.video_crop_margin}".encode()).hexdigest()
                cf = cache / f"{key}.npy"
                if cf.exists():
                    e = np.load(cf)
                else:
                    crops = []
                    for rgb in frames(f, n_frames):
                        c, _ = square_face_crop(rgb, cfg.model_dir, cfg.video_crop_margin, cfg.video_min_face_px)
                        if c is not None:
                            crops.append(c)
                    e = clip.embed(crops) if crops else np.zeros((0, 512), np.float32)
                    np.save(cf, e)
                items.append({"set": s, "label": label, "file": f"{s}/{label}/{f.name}", "emb": e})
            print(f"  {base.name}/{s}/{label}: {sum(1 for x in items if x['set'] == s and x['label'] == label)} items ({time.time() - t0:.0f}s)", flush=True)
    return items


def xy(items: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    xs = [x["emb"] for x in items if len(x["emb"])]
    ys = [np.full(len(x["emb"]), int(x["label"] == "fake")) for x in items if len(x["emb"])]
    return np.concatenate(xs), np.concatenate(ys)


def score_items(probe, items: list[dict]) -> list[dict]:
    return [{**{k: x[k] for k in ("set", "label", "file")}, "score": float(np.mean(probe.predict(x["emb"]))) if len(x["emb"]) else None} for x in items]


def metrics(scored: list[dict], thr: float) -> dict:
    ok = [x for x in scored if x["score"] is not None]
    real = [x for x in ok if x["label"] == "real"]
    fake = [x for x in ok if x["label"] == "fake"]
    if not real or not fake:
        return {"n": len(scored)}
    tpr = sum(x["score"] >= thr for x in fake) / len(fake)
    fpr = sum(x["score"] >= thr for x in real) / len(real)
    return {"n": len(scored), "scored": len(ok), "auc": roc_auc([(x["score"], int(x["label"] == "fake")) for x in ok]),
            "tpr": round(tpr, 4), "fpr": round(fpr, 4), "balanced_accuracy": round((tpr + 1 - fpr) / 2, 4)}


def choose_l2(train_items: list[dict]) -> tuple[float, dict]:
    """Leave-one-source-out inside the training pool: the l2 with the best mean AUC on the held-out training source."""
    res = {}
    for l2 in L2_GRID:
        aucs = []
        for s in SETS:
            tr, va = [x for x in train_items if x["set"] != s], [x for x in train_items if x["set"] == s]
            if not va or not tr:
                continue
            p = train(*xy(tr), l2=l2)
            a = metrics(score_items(p, va), 0.5).get("auc")
            if a is not None:
                aucs.append(a)
        res[l2] = round(float(np.mean(aucs)), 4) if aucs else None
    best = max((k for k in res if res[k] is not None), key=lambda k: res[k])
    return best, res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kit", default=str(ROOT / "eval_kit"))
    a = ap.parse_args()
    kit, rt = Path(a.kit), get_runtime()
    cfg = rt.settings
    print("loading CLIP ...", flush=True)
    clip = ClipFeatures(cfg.model_dir)
    tr = embed_items(clip, cfg, kit / "train", 8, kit / "_cache")
    te = embed_items(clip, cfg, kit / "face", 16, kit / "_cache")
    l2, cv = choose_l2(tr)
    print(f"l2 chosen inside the training pool: {l2}  (held-out-source AUC per l2: {cv})", flush=True)
    thr = 0.5  # class-balanced training: 0.5 is the equal-cost point; not tuned on test data
    report = {"clip_model": "openai/clip-vit-base-patch16", "l2": l2, "l2_cv_auc": cv, "threshold": thr, "crop_margin": cfg.video_crop_margin,
              "train_items": {s: {lab: sum(1 for x in tr if x["set"] == s and x["label"] == lab) for lab in ("real", "fake")} for s in SETS},
              "held_out_dataset": {}, "held_out_files": {}}
    for s in SETS:  # a probe that never saw this source at all
        p = train(*xy([x for x in tr if x["set"] != s]), l2=l2)
        report["held_out_dataset"][s] = metrics(score_items(p, [x for x in te if x["set"] == s]), thr)
        print(f"  held-out DATASET {s}: {report['held_out_dataset'][s]}", flush=True)
    final = train(*xy(tr), l2=l2)
    for s in SETS:
        report["held_out_files"][s] = metrics(score_items(final, [x for x in te if x["set"] == s]), thr)
        print(f"  held-out FILES   {s}: {report['held_out_files'][s]}", flush=True)
    final.meta = {k: report[k] for k in ("clip_model", "l2", "threshold", "crop_margin", "train_items")}
    final.meta["trained_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    final.save(ROOT / "backend" / "models" / PROBE_FILE)
    out = ROOT / "docs" / "eval" / "face_probe.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1))
    print(f"wrote models/{PROBE_FILE} and {out}  (CLIP from {Path(cfg.model_dir) / CLIP_DIR})")


if __name__ == "__main__":
    main()
