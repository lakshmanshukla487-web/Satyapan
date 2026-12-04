# Delivery against the plan

We did not keep a separate written 48-hour plan. The plan of record is the project README and architecture document as committed at
the start of the finale (commit `dee4686b`, 24 Oct 10:07): what Satyapan would do, how it would run, and the 7-step demo flow. Below,
each promise, what was delivered, and every deliberate change of scope with its reason. Measured numbers are on the app's *Accuracy*
page and in `docs/eval/results.json`.

## Promised at the start, and delivered

| Promise (start-of-finale README / ARCHITECTURE) | Status | Evidence |
|---|---|---|
| One command starts everything (`./start.sh`, `start.ps1`) | delivered | README *Quick start* |
| Models loaded **once, on the CPU, at server start**; afterwards only inference | delivered, and extended to every model | startup log lists each model once; warm-up pass for ViT / probe / SyncNet / Whisper; per-thread inference mode fixed (commits `efe5bde6`, `ca76cfce`) |
| KYC documents checked before the camera starts | delivered | `apps/documents/` (format, checksum, cross-document consistency, face on the document) |
| Officer approves each customer request | delivered | approval queue on the Review console |
| Officer can **watch and talk to the customer live** | delivered after a fix: the WebSocket origin check silently refused HTTPS / LAN pages, so chat and video never connected | commit `ac82b365` |
| Continuous challenges (head turn, blink, spoken words, eye scan) approved by the officer | delivered after two fixes: the spoken-words check never heard anything (now transcribed on the server with Whisper), and the officer's chosen challenge type was ignored on approval | commits `ac82b365`, `38301f7c` |
| Voice anti-spoofing with the team's fine-tuned wav2vec2 | delivered and measured on unseen data | *Accuracy* page |
| Video deepfake detection (`prithivMLmods/Deep-Fake-Detector-v2-Model`) | integrated, measured, then **replaced as the default** (see below) | `docs/eval/baseline_vit_results.json` |
| Lip sync (SyncNet), a placeholder at the start | delivered: every clip was refused by a coverage bug, now fixed and measured | commit `ca76cfce`, *Accuracy* page |
| Face match against the start photo (YuNet + SFace) | delivered after fixes: close-up photos were "no face", and the start photo failed with "database is locked" | commit `9e38b48f`, *Accuracy* page |
| Iris check from the close-up eye scan | delivered, verdicts deliberately limited (see below) | `IRIS_MIN_VERDICT_PX` |
| Officer can end the session at any moment; neutral message to the customer | delivered; the officer now also *finishes* a session (moved from the customer side) | commit `ac82b365` |
| Report with "in plain words" section, PDF / HTML download | delivered | session report page |
| A person makes every decision | delivered and checked live | *Safeguards, checked live* panel |

## Changed on purpose, and why

| Change | Why |
|---|---|
| **Default face deepfake model: our own CLIP-feature classifier instead of the off-the-shelf ViT** | Measured on face-swap videos it never saw, the ViT was close to chance (see `baseline_vit_results.json`). A small classifier on CLIP features generalises better across generators; we trained it on a separate pool and report results on whole datasets it never saw. The ViT remains selectable (`FACE_DEEPFAKE_MODEL=vit`). |
| **Iris gives no match / mismatch verdict at webcam resolution** | On real photo pairs, irises of 40-55 px separated people barely better than chance (AUC about 0.62) and wrongly flagged 1 in 6 genuine people. It now says "inconclusive" below 80 px instead of guessing. |
| **Lip-sync flag threshold left conservative** | Genuine and dubbed speech separate cleanly on studio clips, but webcam calls score lower; we will not raise the threshold until genuine webcam sessions are measured. |
| **Xception model not integrated** | Its weight format and preprocessing could not be verified; it reports "not integrated" instead of producing unverified scores. |
| **No TURN relay configured** | Same-network demo; strict corporate networks need a TURN server (`TURN_URLS`). |

## Added during the finale (not in the plan)

- **Spot check**: any photo, video or voice file a judge picks, through every applicable check, fused into one verdict with reasons and an officer decision (confirm fraud / escalate / false alarm).
- **Measured accuracy**: an independent test kit and a reproducible evaluation through the production code (`scripts/build_eval_kit.py`, `scripts/run_evaluation.py`), shown in the app with false-positive rates and failure cases.
- **Live alert banner** on the officer's session page and the **Safeguards, checked live** panel.
- **Our own face classifier** (`scripts/train_face_probe.py`, `apps/visual/faceprobe.py`).
