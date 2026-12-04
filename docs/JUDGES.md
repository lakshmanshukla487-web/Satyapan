# Satyapan for the jury: Stage 1 in ten minutes

Sign in as the officer (`officer` / `officer-pass-123`, development only) at https://localhost:5173. A second browser profile signed in
as `customer` / `customer-pass-123` plays the customer.

## 1. Working prototype, live on inputs you pick (25)

**Your own files.** *Spot check* (top menu) takes any photo, video or voice recording you hand us, several at once:
input → every applicable detector → a verdict with its reasons → an alert you can act on. Nothing is mocked: the same models as the
live session, on the CPU, in 1–30 s per file.

| You drop in | What runs |
|---|---|
| a photo | face deepfake model (on the face, square crop) |
| a voice recording (WAV, MP3, M4A, FLAC, OGG) | voice-clone model (team's fine-tuned wav2vec2) |
| a video (MP4, MOV, WebM, MKV, AVI) | face model on 16 frames + voice model on the soundtrack + lip sync on the 4 s with the most speech |

**Yourself, live.** As the customer: request a verification → the officer approves → documents → start photo → *Start camera*. The
officer sees the live video and chat, approves or picks challenges (head turns, blinks, three spoken words, close-up eye scan), and
the risk colour updates as evidence arrives. Use a printed photo, a phone video or a different person to see the alerts fire.

## 2. Spot-check results and measured accuracy (30)

*Accuracy* (top menu) shows every detector measured **through the live code on public data none of the models was trained on**:
real-vs-fake sets for the face model and the voice model (AUC, fakes caught, **false alarms**, inconclusive share), face-match
genuine/impostor rates, lip-sync results for genuine, shifted and dubbed speech, and the iris check. Each table names its failure
cases (the worst misses and false alarms by file). Every Spot-check result also shows how reliable that check measured.

Reproduce it: `python scripts/build_eval_kit.py` (downloads small samples of the public sets) then `python scripts/run_evaluation.py`
(writes `docs/eval/results.json`, which the page shows). Sources and licences are listed in `scripts/build_eval_kit.py`.

## 3. Own engineering contribution (15)

See [ENGINEERING.md](ENGINEERING.md): the fused 10-family decision engine, the spot-check fusion pipeline, the server-side liveness
cross-check, our own iris code, MFCC front end and SyncNet re-implementation, the team's fine-tuned voice model, document checks,
camera/network integrity and the tamper-evident evidence chain. Each row names the file to open.

## 4. Alert and response flow, as built (15)

- **Spot check:** a red *ALERT: likely manipulated* box says which check fired and why. The officer then **confirms fraud (block and
  report), escalates, or marks a false alarm**; the decision is written to the audit log with who and when.
- **Live session:** when the evidence turns AMBER or RED, an alert at the top of the session says why it fired, with one-click actions:
  see and talk to the customer, send a challenge, end the session. The customer never sees a score, and only the officer can end or
  finish a session.
- **Safeguards, running:** the *Safeguards, checked live* panel (Spot check and every session page) asks the server at that moment:
  no raw media stored (the server refuses to start otherwise; zero database columns can hold a file), uploads analysed in memory,
  head turns and blinks measured on the customer's device, a person makes every decision, the evidence hash chain re-verified, audit
  entries counted.

## 5. Delivery against the Round 1 plan (15)

See [PLAN_DELIVERY.md](PLAN_DELIVERY.md): each promise of the 48-hour plan, what was built, and what was cut on purpose and why.
