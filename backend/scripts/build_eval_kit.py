"""Download the independent test data used to MEASURE Satyapan's detectors (data none of the models was trained on).

    python scripts/build_eval_kit.py [--out ../eval_kit] [--only face,voice,identity,lipsync] [--per-class 300]

Everything goes to --out (default: eval_kit/ next to backend/, ignored by Git): only small random samples of each public set are
fetched, every download is retried and the script can be re-run to resume. Then:

    python scripts/run_evaluation.py           # scores everything through the production code and writes docs/eval/results.json

Layout and sources (labels are read from each dataset's own definition, never guessed):
  face/dfd/{real,fake}/*.mp4            Google/Jigsaw DeepFakeDetection (part of FaceForensics++): original vs face-swapped videos
  face/dff_swap/{real,fake}/*.jpg       DeepFakeFace (OpenRL): IMDB-WIKI photos vs InsightFace face swaps
  face/dff_diffusion/{real,fake}/*.jpg  DeepFakeFace: IMDB-WIKI photos vs Stable-Diffusion inpainting / text-to-image faces
  face/gan140k/{real,fake}/*.jpg        140k Real and Fake Faces: FFHQ photos vs StyleGAN faces
  voice/asvspoof2019_la/{real,fake}/    ASVspoof 2019 LA evaluation set: bona fide speech vs 13 TTS / voice-conversion attacks
  voice/modern_tts/{real,fake}/         real speeches (HDTF) vs ElevenLabs v4 voices (LAION)
  identity/celeba_pairs/<id>/{1,2}.png  CelebA-HQ: two different photos of the same person (face and iris matching)
  lipsync/hdtf/*.mp4                    HDTF talking-head clips with their own audio (lip sync)
  train/<set>/{real,fake}/              --train: a TRAINING pool for our face classifier (scripts/train_face_probe.py), drawn from the
                                        same sources but never containing a file of the test sets above
Licences differ per source (research / CC-BY / CC-BY-NC): use the kit for evaluation only and do not redistribute it."""
from __future__ import annotations

import argparse
import collections
import io
import os
import random
import sys
import time
import zipfile
from pathlib import Path

os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "60")
from huggingface_hub import HfApi, HfFileSystem, hf_hub_download  # noqa: E402

API, FS = HfApi(), HfFileSystem()


def retry(fn, *a, tries=8, **kw):
    for i in range(tries):
        try:
            return fn(*a, **kw)
        except Exception as e:  # noqa: BLE001 - flaky networks: retry anything, give up loudly
            print(f"    retry {i + 1}/{tries}: {type(e).__name__}", flush=True)
            time.sleep(3 + 3 * i)
    raise RuntimeError("download failed repeatedly")


def save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def count(d: Path) -> int:
    return len([p for p in d.iterdir() if not p.name.endswith(".part")]) if d.is_dir() else 0


def fetch_file(repo: str, name: str, dst: Path, tmp: Path) -> None:
    if dst.exists():
        return
    p = retry(hf_hub_download, repo, name, repo_type="dataset", local_dir=str(tmp))
    dst.parent.mkdir(parents=True, exist_ok=True)
    os.replace(p, dst)


# ---- face deepfake -------------------------------------------------------------------------------------------------------

def dfd(out: Path, n_videos: int) -> None:
    repo = "Hemgg/deep-fake-detection-dfd-entire-original-dataset"
    info = retry(API.dataset_info, repo, files_metadata=True)
    talk = ("talking_against_wall", "podium_speech_happy", "kitchen_still", "talking_angry_couch", "secret_conversation",
            "outside_talking_still_laughing", "outside_talking_pan_laughing", "meeting_serious")  # talking heads: closest to a KYC call
    rnd = random.Random(7)

    def pick(files, n):  # one per actor first, so no single person dominates
        by = collections.defaultdict(list)
        for s in rnd.sample(files, len(files)):
            by[os.path.basename(s.rfilename).split("__")[0]].append(s)
        out_ = []
        while len(out_) < n and any(by.values()):
            for k in list(by):
                if by[k] and len(out_) < n:
                    out_.append(by[k].pop())
        return out_
    real = [s for s in info.siblings if s.rfilename.startswith("DFD_original") and any(t in s.rfilename for t in talk) and (s.size or 0) < 9e6]
    fake = [s for s in info.siblings if "manipulated" in s.rfilename and any(t in s.rfilename for t in talk) and (s.size or 0) < 9e6]
    for label, files in (("real", pick(real, n_videos)), ("fake", pick(fake, n_videos))):
        for s in files:
            fetch_file(repo, s.rfilename, out / "face/dfd" / label / os.path.basename(s.rfilename), out / "_dl")
        print(f"  face/dfd/{label}: {count(out / 'face/dfd' / label)}", flush=True)


def _zip_sample(zname: str, n: int, dst: Path, seed: int, exclude: set[str] | None = None) -> None:
    """DeepFakeFace ships one zip per class (1-2 GB). Only the zip's index is read through the filesystem layer; then the chosen
    members are fetched 16 at a time with HTTP range requests and unpacked locally, so a few hundred images take minutes, not hours."""
    import struct
    import zlib
    from concurrent.futures import ThreadPoolExecutor

    import requests
    from huggingface_hub import hf_hub_url
    if count(dst) >= n:
        return
    f = retry(FS.open, f"datasets/OpenRL/DeepFakeFace/{zname}", "rb", block_size=2**16)
    z = retry(zipfile.ZipFile, f)
    infos = sorted((i for i in z.infolist() if i.filename.lower().endswith((".jpg", ".jpeg", ".png")) and i.filename.replace("/", "_") not in (exclude or set())),
                   key=lambda i: i.filename)
    url = hf_hub_url("OpenRL/DeepFakeFace", zname, repo_type="dataset")
    session = requests.Session()

    def one(info) -> None:
        p = dst / info.filename.replace("/", "_")
        if p.exists():
            return
        start = info.header_offset
        end = start + 30 + len(info.filename.encode()) + 1024 + info.compress_size  # local header + name + extra (bounded) + data
        r = retry(session.get, url, headers={"Range": f"bytes={start}-{end}"}, timeout=60, allow_redirects=True)
        raw = r.content
        if raw[:4] != b"PK\x03\x04":
            raise ValueError("not a local file header")
        name_len, extra_len = struct.unpack("<HH", raw[26:30])
        data = raw[30 + name_len + extra_len: 30 + name_len + extra_len + info.compress_size]
        data = zlib.decompress(data, -15) if info.compress_type == zipfile.ZIP_DEFLATED else data
        save(p, data)
    need = n - count(dst)
    chosen = [i for i in random.Random(seed).sample(infos, min(len(infos), n * 2)) if not (dst / i.filename.replace("/", "_")).exists()][:need]
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(one, chosen))


def deepfakeface(out: Path, n: int) -> None:
    _zip_sample("wiki.zip", n, out / "face/dff_swap/real", 1)
    _zip_sample("insight.zip", n, out / "face/dff_swap/fake", 2)
    _zip_sample("wiki.zip", n, out / "face/dff_diffusion/real", 3)
    _zip_sample("inpainting.zip", n // 2, out / "face/dff_diffusion/fake", 4)
    _zip_sample("text2img.zip", n, out / "face/dff_diffusion/fake", 5)  # tops the folder up to n
    for s in ("dff_swap", "dff_diffusion"):
        print(f"  face/{s}: real {count(out / 'face' / s / 'real')}, fake {count(out / 'face' / s / 'fake')}", flush=True)


def gan140k(out: Path, n: int) -> None:
    import pyarrow.parquet as pq
    d = out / "face/gan140k"
    if count(d / "real") >= n and count(d / "fake") >= n:
        return
    p = retry(hf_hub_download, "TheKernel01/140k-Real-and-Fake-Faces", "data/test-00000-of-00002.parquet", repo_type="dataset", local_dir=str(out / "_dl"))
    rows = pq.read_table(p).to_pylist()
    random.Random(9).shuffle(rows)
    got = {"real": count(d / "real"), "fake": count(d / "fake")}
    for i, r in enumerate(rows):
        label = {0: "real", 1: "fake"}[r["label"]]  # dataset card: class_label 0 = real (FFHQ), 1 = fake (StyleGAN)
        assert (r["generator"] == 0) == (label == "real"), "label and generator columns disagree"
        if got[label] >= n:
            continue
        save(d / label / f"{i}.jpg", r["image"]["bytes"])
        got[label] += 1
        if min(got.values()) >= n:
            break
    print(f"  face/gan140k: {got}", flush=True)


def train_pool(out: Path, n: int) -> None:
    """Training data for our own face classifier: same four sources, different files (every test file is excluded by name)."""
    import pyarrow.parquet as pq
    t = out / "train"
    test_names = {p.name for p in (out / "face").rglob("*") if p.is_file()}
    _zip_sample("wiki.zip", n, t / "dff_swap/real", 101, test_names)
    _zip_sample("insight.zip", n, t / "dff_swap/fake", 102, test_names)
    _zip_sample("wiki.zip", n, t / "dff_diffusion/real", 103, test_names)
    _zip_sample("inpainting.zip", n // 2, t / "dff_diffusion/fake", 104, test_names)
    _zip_sample("text2img.zip", n, t / "dff_diffusion/fake", 105, test_names)
    d = t / "gan140k"
    if count(d / "real") < n or count(d / "fake") < n:  # the OTHER test shard of the 140k set: no overlap with the test kit's shard
        p = retry(hf_hub_download, "TheKernel01/140k-Real-and-Fake-Faces", "data/test-00001-of-00002.parquet", repo_type="dataset", local_dir=str(out / "_dl"))
        rows = pq.read_table(p).to_pylist()
        random.Random(19).shuffle(rows)
        got = {"real": count(d / "real"), "fake": count(d / "fake")}
        for i, r in enumerate(rows):
            label = {0: "real", 1: "fake"}[r["label"]]
            if got[label] < n:
                save(d / label / f"t{i}.jpg", r["image"]["bytes"])
                got[label] += 1
            if min(got.values()) >= n:
                break
    repo = "Hemgg/deep-fake-detection-dfd-entire-original-dataset"  # DFD videos that are not in the test kit
    info = retry(API.dataset_info, repo, files_metadata=True)
    for label, cond in (("real", lambda f: f.startswith("DFD_original")), ("fake", lambda f: "manipulated" in f)):
        files = [s.rfilename for s in info.siblings if cond(s.rfilename) and s.rfilename.endswith(".mp4") and (s.size or 0) < 6e6
                 and os.path.basename(s.rfilename) not in test_names]
        for f in random.Random(23).sample(files, min(40, len(files))):
            fetch_file(repo, f, t / "dfd" / label / os.path.basename(f), out / "_dl")
    for s in ("dff_swap", "dff_diffusion", "gan140k", "dfd"):
        print(f"  train/{s}: real {count(t / s / 'real')}, fake {count(t / s / 'fake')}", flush=True)


# ---- voice ---------------------------------------------------------------------------------------------------------------

def asvspoof(out: Path, n: int) -> None:
    import pyarrow.parquet as pq
    import soundfile as sf
    d = out / "voice/asvspoof2019_la"
    if count(d / "real") >= n and count(d / "fake") >= n:
        return
    f = retry(FS.open, "datasets/SpeechAntiSpoofingBenchmarks/ASVspoof2019_LA/data/test-00008-of-00009.parquet", "rb", block_size=2**22)
    pf = pq.ParquetFile(f)
    got = {"real": count(d / "real"), "fake": count(d / "fake")}
    for g in random.Random(11).sample(range(pf.num_row_groups), pf.num_row_groups):
        for r in retry(pf.read_row_group, g).to_pylist():
            label = {0: "real", 1: "fake"}[r["label"]]  # dataset card: 0 = "bonafide", 1 = "spoof"
            if got[label] >= n:
                continue
            a = r["audio"]
            data = a["bytes"] if isinstance(a, dict) else a
            if not isinstance(data, (bytes, bytearray)):  # decoded array form: write it as WAV
                buf = io.BytesIO()
                sf.write(buf, a["array"], a["sampling_rate"], format="WAV")
                data = buf.getvalue()
            save(d / label / Path(r["path"]).name, data)
            got[label] += 1
        if min(got.values()) >= n:
            break
    print(f"  voice/asvspoof2019_la: {got}", flush=True)


def _hdtf_clips(out: Path, n: int, dst: Path, seed: int) -> list[Path]:
    repo = "saeed-5959/hdtf"
    info = retry(API.dataset_info, repo, files_metadata=True)
    by = collections.defaultdict(list)
    for s in info.siblings:
        if s.rfilename.endswith(".mp4"):
            by[os.path.basename(s.rfilename).rsplit("_", 1)[0]].append(s.rfilename)
    rnd = random.Random(seed)
    for sp in rnd.sample(sorted(by), min(n, len(by))):  # one clip per speaker
        f = rnd.choice(by[sp])
        fetch_file(repo, f, dst / os.path.basename(f), out / "_dl")
    return sorted(dst.glob("*.mp4"))


def modern_tts(out: Path, n: int) -> None:
    import tarfile
    d = out / "voice/modern_tts"
    if count(d / "fake") < n:
        p = retry(hf_hub_download, "laion/elevenlabs-v4-five-language-voice-acting", "data/train/part-r02-00001.tar", repo_type="dataset", local_dir=str(out / "_dl"))
        with tarfile.open(p) as t:
            members = [m for m in t.getmembers() if m.name.endswith((".wav", ".mp3", ".flac", ".ogg"))]
            for m in random.Random(13).sample(members, len(members)):
                if count(d / "fake") >= n:
                    break
                save(d / "fake" / Path(m.name).name, t.extractfile(m).read())
    if count(d / "real") < n:  # real people speaking: the soundtrack of HDTF speech videos, cut into 4 s pieces
        import av
        import numpy as np
        import soundfile as sf
        for clip in _hdtf_clips(out, max(1, n // 2), out / "_dl/hdtf_voice", 21):
            c = av.open(str(clip))
            rs = av.AudioResampler(format="s16", layout="mono", rate=16000)
            pcm = np.concatenate([g.to_ndarray().reshape(-1) for f in c.decode(c.streams.audio[0]) for g in rs.resample(f)])
            for k, start in enumerate(range(0, len(pcm) - 64000, 64000)):
                if count(d / "real") >= n:
                    break
                buf = io.BytesIO()
                sf.write(buf, pcm[start:start + 64000], 16000, format="WAV", subtype="PCM_16")
                save(d / "real" / f"{clip.stem}_{k}.wav", buf.getvalue())
    print(f"  voice/modern_tts: real {count(d / 'real')}, fake {count(d / 'fake')}", flush=True)


# ---- identity and lip sync -----------------------------------------------------------------------------------------------------

def celeba_pairs(out: Path, n: int) -> None:
    repo = "lsmpp/HQ_celebA_identity_clustered"
    d = out / "identity/celeba_pairs"
    if count(d) >= n:
        return
    by = collections.defaultdict(set)
    for f in retry(API.list_repo_files, repo, repo_type="dataset"):
        if f.count("/") == 1 and f.endswith(".png"):
            by[f.split("/")[0]].add(f.split("/")[1])
    ids = sorted(k for k, v in by.items() if {"1.png", "2.png"} <= v)  # two different real photos of the same person
    for i in random.Random(3).sample(ids, n):
        for name in ("1.png", "2.png"):
            fetch_file(repo, f"{i}/{name}", d / i / name, out / "_dl")
    print(f"  identity/celeba_pairs: {count(d)} people", flush=True)


def lipsync(out: Path, n: int) -> None:
    clips = _hdtf_clips(out, n, out / "lipsync/hdtf", 5)
    print(f"  lipsync/hdtf: {len(clips)} clips", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[2] / "eval_kit"))
    ap.add_argument("--only", default="face,voice,identity,lipsync")
    ap.add_argument("--per-class", type=int, default=300)
    ap.add_argument("--train", action="store_true", help="also build the training pool for scripts/train_face_probe.py")
    a = ap.parse_args()
    out, only, n = Path(a.out), set(a.only.split(",")), a.per_class
    steps = [("face", lambda: dfd(out, 40)), ("face", lambda: deepfakeface(out, n)), ("face", lambda: gan140k(out, n)),
             ("voice", lambda: asvspoof(out, n)), ("voice", lambda: modern_tts(out, min(n, 200))),
             ("identity", lambda: celeba_pairs(out, 60)), ("lipsync", lambda: lipsync(out, 30))]
    if a.train:
        steps.append(("face", lambda: train_pool(out, n)))
    failed = []
    for group, fn in steps:
        if group in only:
            try:
                fn()
            except Exception as e:  # noqa: BLE001 - one unreachable source must not stop the others
                failed.append(f"{group}: {type(e).__name__}: {e}")
                print(f"  FAILED {failed[-1]}", flush=True)
    print("KIT DONE" + (f" with {len(failed)} failure(s): {failed}" if failed else ""), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
