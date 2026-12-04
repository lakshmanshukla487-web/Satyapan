"""Decode an uploaded file entirely in memory (never written to disk): images with Pillow, everything else with PyAV, which bundles
its own FFmpeg decoders (MP4/MOV/WebM/MKV/AVI video with their soundtrack, WAV/FLAC/OGG/MP3/M4A audio)."""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import numpy as np

from apps.core.errors import AppError
from apps.devlab.media import AUDIO, IMAGE, VIDEO, identify

SR = 16_000


@dataclass
class Decoded:
    kind: str                                                 # image | video | audio
    fmt: str
    image: np.ndarray | None = None                           # RGB
    frames: list[tuple[float, np.ndarray]] = field(default_factory=list)  # (time s, RGB): evenly spaced frames of a video
    window: list[tuple[float, np.ndarray]] = field(default_factory=list)  # every frame of the lip-sync window (most speech)
    window_start: float = 0.0
    fps: float = 0.0
    duration_s: float = 0.0
    wave: np.ndarray | None = None                            # mono float32 at 16 kHz (audio, or the video's soundtrack)
    width: int = 0
    height: int = 0


def decode(data: bytes, filename: str, max_seconds: int, max_dim: int, samples: int = 16, window_s: float = 4.0) -> Decoded:
    """Only what the checks need is kept in memory: `samples` evenly spaced frames, and every frame of the `window_s` stretch with
    the most speech (for lip sync). A long video never sits in memory as a whole."""
    kind, fmt = identify(filename, data[:64])
    if kind == IMAGE:
        from apps.core.media import decode_image
        img = np.asarray(decode_image(data, max_dim))
        return Decoded(kind, fmt, image=img, width=img.shape[1], height=img.shape[0])
    import av
    try:
        container = av.open(io.BytesIO(data))
    except Exception:  # noqa: BLE001 - any decoder error is a bad upload, not a server error
        raise AppError("INVALID_MEDIA", "The file could not be decoded.", 422)
    with container:
        dur = float(container.duration / 1e6) if container.duration else 0.0
        if dur > max_seconds:
            raise AppError("MEDIA_TOO_LONG", f"The file is {dur:.0f} s long; spot checks accept at most {max_seconds} s.", 422)
        out = Decoded(kind, fmt, duration_s=round(dur, 2))
        if kind == VIDEO and container.streams.video:
            vs = container.streams.video[0]
            out.fps = float(vs.average_rate or 25)
            out.width, out.height = vs.codec_context.width, vs.codec_context.height
            if max(out.width, out.height) > max_dim:
                raise AppError("IMAGE_TOO_LARGE", f"Video frame dimensions exceed {max_dim}px.", 422)
        if container.streams.audio:
            out.wave = _audio(data)
        if kind == VIDEO:
            span = dur or float(max_seconds)
            if out.wave is not None:
                from apps.avsync.pipeline import best_speech_window
                out.window_start = best_speech_window(out.wave, SR, window_s)
            targets = list(np.linspace(span * 0.05, span * 0.95, samples))
            out.frames, out.window = _frames(data, max_seconds, targets, (out.window_start, out.window_start + window_s) if out.wave is not None else None)
            if not out.frames:
                raise AppError("INVALID_MEDIA", "No frame of the video could be decoded.", 422)
            out.duration_s = out.duration_s or round(out.frames[-1][0], 2)
        elif out.wave is None:
            raise AppError("INVALID_MEDIA", "The audio could not be decoded.", 422)
        else:
            out.duration_s = out.duration_s or round(len(out.wave) / SR, 2)
    return out


def _audio(data: bytes) -> np.ndarray | None:
    import av
    with av.open(io.BytesIO(data)) as c:
        rs = av.AudioResampler(format="flt", layout="mono", rate=SR)
        parts = []
        try:
            for f in c.decode(c.streams.audio[0]):
                for g in rs.resample(f):
                    parts.append(g.to_ndarray().reshape(-1))
            for g in rs.resample(None):  # flush
                parts.append(g.to_ndarray().reshape(-1))
        except Exception:  # noqa: BLE001 - a damaged soundtrack: keep what decoded
            pass
    return np.concatenate(parts).astype(np.float32) if parts else None


def _frames(data: bytes, max_seconds: int, targets: list[float], window: tuple[float, float] | None):
    """One pass over the video. Keeps the first frame at or after each target time (at most 1280 px wide: an uploaded file is often a
    wide shot, and at 640 px its faces are too small to judge) and every frame inside `window` (at most 640 px: SyncNet only needs a
    224 px mouth crop). -> (sampled frames, window frames)."""
    import av
    import cv2

    def small(f, width=640):
        rgb = f.to_ndarray(format="rgb24")
        h, w = rgb.shape[:2]
        return cv2.resize(rgb, (width, round(h * width / w)), interpolation=cv2.INTER_AREA) if w > width else rgb
    sampled, win, ti, last = [], [], 0, None
    with av.open(io.BytesIO(data)) as c:
        vs = c.streams.video[0]
        vs.thread_type = "AUTO"
        try:
            for f in c.decode(vs):
                t = float(f.time or 0.0)
                if t > max_seconds:
                    break
                last = (t, f)
                in_win = window is not None and window[0] <= t < window[1]
                take = ti < len(targets) and t >= targets[ti]
                if take:
                    sampled.append((t, small(f, 1280)))
                    while ti < len(targets) and targets[ti] <= t:
                        ti += 1
                if in_win:
                    win.append((t, small(f)))
                if ti >= len(targets) and (window is None or t >= window[1]):
                    break
        except Exception:  # noqa: BLE001 - a damaged stream: keep the frames that decoded
            pass
    if not sampled and last is not None:  # a very short clip: at least its last frame
        sampled.append((last[0], small(last[1], 1280)))
    return sampled, win


KINDS = (IMAGE, VIDEO, AUDIO)
