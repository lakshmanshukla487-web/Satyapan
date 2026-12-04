"""Our own face deepfake classifier: a logistic-regression probe on CLIP ViT-B/16 image features of the square face crop.

Why: a classifier fine-tuned end to end on one deepfake set learns that set's artefacts and fails on new generators (the ViT we tried
scored AUC 0.575 on unseen face-swap video). Features of a large model trained on general images (CLIP, never on deepfakes) plus a
small linear classifier generalise far better across generators (Ojha et al., "Towards Universal Fake Image Detectors", CVPR 2023).
The probe is trained by scripts/train_face_probe.py on public data that never overlaps the test kit; its weights (a few kB) are in
models/face_probe.json, committed to the repository. CLIP itself (openai/clip-vit-base-patch16, MIT; ViT-L/14 was 5x too slow on
a laptop CPU for live frames) is downloaded separately: python scripts/download_models.py --clip.

Used by the server (FaceProbeDetector in apps/visual/detectors.py) and by the training script, so features are computed identically."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

CLIP_DIR = "clip"            # MODEL_DIR/clip: config.json, preprocessor_config.json, model.safetensors
PROBE_FILE = "face_probe.json"


class ClipFeatures:
    """CLIP image tower, CPU, loaded once. embed() -> L2-normalised projected image embeddings (n, 512 for ViT-B/16)."""

    def __init__(self, model_dir: str):
        import torch
        from transformers import CLIPImageProcessor, CLIPVisionModelWithProjection
        src = Path(model_dir) / CLIP_DIR
        if not (src / "model.safetensors").is_file():
            from apps.signals.detector_base import DetectorError
            raise DetectorError("MODEL_NOT_DOWNLOADED")
        self.torch = torch
        self.proc = CLIPImageProcessor.from_pretrained(str(src))
        self.model = CLIPVisionModelWithProjection.from_pretrained(str(src)).to("cpu").eval()

    def embed(self, crops: list[np.ndarray], flip: bool = True, batch: int = 16) -> np.ndarray:
        """One embedding per crop; with flip, the mirrored crop is embedded too and the two are averaged."""
        torch = self.torch
        out = []
        for i in range(0, len(crops), batch):
            ims = [Image.fromarray(np.ascontiguousarray(c)) for c in crops[i:i + batch]]
            views = ims + ([im.transpose(Image.FLIP_LEFT_RIGHT) for im in ims] if flip else [])
            with torch.inference_mode():
                e = self.model(**self.proc(images=views, return_tensors="pt")).image_embeds.numpy()
            e = e / np.linalg.norm(e, axis=1, keepdims=True)
            if flip:
                n = len(ims)
                e = (e[:n] + e[n:]) / 2
                e = e / np.linalg.norm(e, axis=1, keepdims=True)
            out.append(e)
        return np.concatenate(out).astype(np.float32) if out else np.zeros((0, self.model.config.projection_dim), np.float32)


class Probe:
    """p(fake) = sigmoid(w . x + b) on CLIP embeddings."""

    def __init__(self, w: np.ndarray, b: float, meta: dict | None = None):
        self.w, self.b, self.meta = np.asarray(w, np.float64), float(b), meta or {}

    def predict(self, x: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-(np.asarray(x, np.float64) @ self.w + self.b)))

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({**self.meta, "w": [round(float(v), 6) for v in self.w], "b": round(self.b, 6)}, indent=1))

    @classmethod
    def load(cls, path: Path) -> "Probe":
        d = json.loads(path.read_text())
        return cls(np.array(d.pop("w")), d.pop("b"), d)


def train(x: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 50) -> Probe:
    """Class-balanced, L2-regularised logistic regression by Newton's method (768 features: a few seconds)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    n, d = x.shape
    sw = np.where(y == 1, 0.5 / max(1, y.sum()), 0.5 / max(1, n - y.sum())) * n  # each class weighs the same
    xb = np.hstack([x, np.ones((n, 1))])
    w = np.zeros(d + 1)
    reg = np.full(d + 1, l2)
    reg[-1] = 0.0  # no penalty on the bias
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(xb @ w)))
        g = xb.T @ (sw * (p - y)) + reg * w
        h = (xb * (sw * p * (1 - p))[:, None]).T @ xb + np.diag(reg)
        step = np.linalg.solve(h, g)
        w -= step
        if np.abs(step).max() < 1e-8:
            break
    return Probe(w[:-1], w[-1])
