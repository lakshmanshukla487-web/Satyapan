# What we built ourselves (and what we reused)

Satyapan uses six pretrained models. Everything that turns their raw outputs into a decision a bank officer can act on (signal fusion,
cross-checks, pipelines, the workflow, the safeguards and the measurement) is our own code: about 11,000 lines of backend application
code, 5,700 lines of frontend and 3,900 lines of tests. Every item below names the file to open when a judge asks "show me".

## Off-the-shelf (reused, not trained by us)

| Component | Source | Our work around it |
|---|---|---|
| Face deepfake classifier | `prithivMLmods/Deep-Fake-Detector-v2-Model` (ViT) | square face crop matching its training data, frames without a usable face refused, mirror averaging, load-once + warm-up, measured on 4 unseen sets |
| Lip sync | SyncNet weights (Oxford VGG, research licence) | model re-implemented in PyTorch, our own MFCC front end, face tracking, 25 fps resampling from browser timestamps |
| Face detection and recognition | OpenCV YuNet + SFace | close-up second pass, quality gating, mapping back to original pixels |
| Face landmarks | MediaPipe Face Landmarker | server-side head-pose / blink / mouth measurement used to cross-check the browser |
| Speech-to-text | Whisper base | spoken-words challenge: fuzzy, spelling-tolerant matching of the three words |

## Our own

| What | Where | Why it matters |
|---|---|---|
| **Voice anti-spoof model (fine-tuned by the team)** | `backend/models/audio/` (weights), `apps/voice/detector.py` | wav2vec2 fine-tuned on real vs synthetic speech; scored in 6 s windows (mean + worst window) |
| **Fused decision engine** | `apps/decision_engine/engine_v3.py` | 10 evidence families (voice, face video, lip sync, face match, iris, liveness, camera, network, documents, session pattern) judged over the whole session, not one sample; GREEN needs several independent families to positively agree; missing evidence is GREY, never a pass; every outcome comes with plain-language reasons |
| **Spot check fusion pipeline** | `apps/spotcheck/` | any file: in-memory decoding (PyAV), 16 face frames + voice on the soundtrack + lip sync on the 4 s with the most speech, fused into one verdict with reasons |
| **Liveness cross-check** | `apps/challenges/services.py` (`evaluate`), `apps/biometrics/geometry.py` | the browser measures head turns and blinks, the server re-measures them on its own frames; a browser claim the frames contradict is a tampering indicator |
| **Iris code** | `apps/biometrics/iris.py` | Daugman-style pipeline in numpy/scipy (polar unwrap, log-Gabor phase bits, masked Hamming distance with rotation search); refuses verdicts on irises too small to carry detail |
| **Challenge workflow** | `apps/challenges/` | continuous random challenges for the whole session, officer approval / type choice, server speech-to-text for spoken words |
| **KYC document checks** | `apps/documents/` | PAN / Aadhaar format and checksum, cross-document consistency, face on the document vs the customer |
| **Pipeline integrity** | `apps/integrity/` | virtual-camera and injected-stream probe, VPN / proxy / Tor / data-centre address checks, WebRTC leak and IP-change detection |
| **Pulse (rPPG)** | `apps/pulse/` | POS-algorithm pulse from face colour, supporting evidence only |
| **Tamper-evident evidence log** | `apps/evidence/` | every event hash-chained; any later edit is detectable and re-verified live |
| **Live call and chat** | `apps/realtime/`, `frontend/src/features/call/` | WebRTC officer to customer, signalling relayed and validated by the server, no media through the server |
| **Measurement harness** | `scripts/build_eval_kit.py`, `scripts/run_evaluation.py` | independent test kit and reproducible metrics through the production code paths; results in the app's Accuracy page |

## How the pieces fit (one live session)

```
customer browser                     server (Django + Channels, CPU)                         officer browser
 consent, documents ───────────────▶ document checks ─┐
 start photo ──────────────────────▶ face + iris enrolment (templates only)                 approve request
 camera frames every 3 s ──────────▶ face deepfake, face match, landmarks ─┐                 live video + chat (WebRTC)
 5 s audio clips ──────────────────▶ voice anti-spoof ─────────────────────┤                 approve / choose challenges
 4 s lip clip while speaking ──────▶ SyncNet lip sync ─────────────────────┼─▶ decision engine ─▶ alert with reasons ─▶ act:
 challenge answers (measured in the browser) ─▶ cross-checked on server frames ─┘   (10 families)     call, challenge, end, finish
 camera/IP probe numbers ──────────▶ integrity ───────────────────────────┘          evidence chain + report
```
