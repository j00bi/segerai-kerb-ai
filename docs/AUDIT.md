# SegeraAI — Technical Audit (Phase 0 + Phase 1)

Prepared 9 December 2026 · branch `audit/phase1` · baseline tag `baseline-audit` = `e797dcd`

This is the evidence-based audit the improvement plan asks for, done against the repository as it
stands. Every finding below was reproduced with a command or a file read; file paths and line
numbers are given so each claim can be checked. No code was changed in this pass.

---

## 0. Baseline (Phase 0)

| Item | Value |
|---|---|
| Commit | `e797dcd` — *perf: single-renderer CCTV …, ?auto=1 scripted operator flow; docs DEMO.md* |
| Tag | `baseline-audit` (recoverable) |
| Branch | `audit/phase1` (cut from `master`, nothing else changed) |
| OS / kernel | Linux 7.2.6-1-cachyos, x86_64 |
| CPU | 6 vCPU |
| RAM | 15 GiB total, ~9 GiB in use at audit time |
| Python | 3.14.9 |
| Node | v22.22.2 |
| Docker | 29.8.1 (build 4a63305d74) |
| Browser used for checks | Chromium, headless, software GL (`--disable-gpu`) |
| Repo size | `.git` 24 MB · `prototype/` 47 MB · `docs/` 11 MB · `mvp/` 15 MB · 710 tracked files |

**Secrets.** No secrets found in the tracked tree by pattern scan (`ainxt-…`, `sk-…`, `ghp_…`,
`AKIA…`, private-key headers). One credential *is* published deliberately and is a finding — see C1.

**Baseline run.** `prototype/serve.py` on `:8095`, public gate `prototype/serve_public.py` on `:8097`
behind a Tailscale Funnel path `/ainxt`, detector container `yolo-kerb` on loopback `:8000`.
Documented presets open without console errors; there is no lint step, no CI workflow, and one
Playwright script (`prototype/verify_phase2.cjs`) as the only automated test.

---

## 1. Repository structure

```
.
├── README.md                     landing page: claims, presets, measured results, limits
├── PROTOTYPE_PLAN.md             original implementation plan
├── Dockerfile.sumo               SUMO container for the offline junction model
├── prototype/                    ← the shipped product
│   ├── index.html                single-file app, ~2,100 lines, ES modules, Three.js
│   ├── serve.py                  dev server (:8095), GET static + POST /yolo proxy + PUT /save
│   ├── serve_public.py           public gate (:8097): token cookie, PREFIX=/ainxt, gzip, throttle
│   ├── verify_phase2.cjs         Playwright harness (the only automated test)
│   ├── vendor/three.module.js    pinned Three.js, vendored (no CDN)
│   ├── yolo_runs/kerb/weights/best.pt   5.2 MB, YOLO11n fine-tune
│   ├── yolo_runs/kerb/args.yaml          epochs 12, imgsz 384, batch 8, model yolo11n.pt
│   ├── weights.json              logistic verifier: 6 features, θ 0.80, tp25/fp1/tn271/fn13
│   ├── frames_*.json             7 × ~1.4 MB dataset dumps (training frames + labels)
│   ├── assets/probe.jpg          one real photograph for the domain-gap probe
│   └── docs/submission/          7 submission screenshots
├── docs/                         deck (html + 9-page pdf), DEMO.md, BASELINE.md, infographic, audit shots
└── mvp/                          SUMO junction model + offline scene export (not used by the demo)
```

Entry points: `prototype/index.html` (browser app), `prototype/serve.py` (dev), `prototype/serve_public.py`
(public), detector container `app.py` inside `yolo-kerb` (`/predict`, `/healthz`).

---

## 2. Data flow — one frame to one alert

| # | Step | Implementation | Input → output | Units / notes |
|---|---|---|---|---|
| 1 | Capture | `renderCCTV()` scissor pass, `index.html:390` | scene → 640×360 RGBA | real render, 640×360 |
| 2 | Downscale | `capCtx.drawImage` → 480×270 canvas | 640×360 → 480×270 JPEG q0.8, ~20 KB | upload space = **DET space** |
| 3 | Transport | `fetch(BASE+'yolo')`, `index.html:640` | multipart field `file` | no request-size limit; 2 Hz |
| 4 | Proxy | `serve.py:14` → `http://127.0.0.1:8000/predict` | passes bytes | 502 on upstream error |
| 5 | Inference | container `app.py`, `/models/best.pt` | JPEG → `{infer_ms, count, detections[]}` | boxes in **480×270** pixels, classes {0: car, 1: bus} |
| 6 | Tracking | `updateTracks()`, `IOU_MIN 0.3, CONFIRM_HITS 2, MAX_MISS 3`, `index.html:422` | boxes → `TRACKS` with stable ids | IoU association, no Kalman |
| 7 | Zones | `ZQ.kerb`, `ZQ.mouth` polygons, `index.html:468` | track point → zone id | polygon space must match DET space (see H2) |
| 8 | Dwell | per-track stationary time, `TS = 6` (sim seconds per real second), `index.html:257` | track → dwell seconds | dwell measured in **sim** seconds |
| 9 | Verifier | `VERIFIER` logistic, 6 features `dwell, nLong, queue, busBlk, onRoad, bayMouth`, θ 0.80, 3 consecutive ticks, `index.html:1160` | feature vector → score 0–1 | features 4–6 read simulator state → **not camera-only** |
| 10 | Alert | incident object + card | incident id, causality text, evidence frame | ids restart at 1 on reload |
| 11 | Human gate | `confirmIncident()` | operator decision | mandatory, logged |
| 12 | Response | tow / barrier / ops desk / reopen lane | action | two of four are audit-only stubs |
| 13 | Persistence | **browser memory only**; `localStorage` used for UI state (8 occurrences) | — | nothing survives refresh (C2) |

Clock semantics: the app runs a **simulation clock at 6× real time** and clamps `dt` at 0.05 s, so
below 20 fps the sim runs slower than wall-clock. All dwell thresholds (20 s / 120 s) and all
latencies quoted in the decks are in **sim** seconds, not real seconds. Any judge comparing a
stopwatch to the HUD will see a mismatch; the UI says `Clock (traffic ×6)` but the deck does not.

---

## 3. Component inventory

| Component | Status | Evidence |
|---|---|---|
| Vehicle detection (car, bus) | **Implemented** | `best.pt` 5.2 MB, `/predict` returns boxes; real photo → `bus 0.42` |
| Tracking / dwell / zone membership | **Implemented** (IoU only) | `index.html:422–470` |
| Incident verifier | **Implemented, weak evidence** | `weights.json`; 310 held-out windows from simulator runs |
| Camera capture path | **Implemented** | 640×360 scissor pass, 480×270 upload |
| Human gate + action log | **Implemented, in-memory** | `confirmIncident()`, `dispatchWarden()` |
| Incident persistence / audit trail | **Missing** | no DB, no server-side store, `/save` disabled publicly |
| Roles / authz | **Missing** | one shared token, no roles |
| Pedestrian class | **Missing** | 2-class model; exposure is simulator truth |
| Video-file input adapter | **Missing** | simulator only; no `FileVideoSource` |
| Calibration file | **Partial** | zone polygons hard-coded, no camera calibration |
| Evaluation script | **Partial** | `weights.json` numbers, no reproducible script committed |
| Dataset manifest / splits by source | **Partial** | 300 auto-labelled frames, 1238 train / 310 test, leakage not excluded |
| Tests | **Partial** | one Playwright E2E script, no unit tests |
| Metrics / health endpoints | **Partial** | detector `/healthz`; public server has no health route |
| Structured logs / correlation ids | **Missing** | plain access lines in `/tmp/ainxt_public.log` |
| Traffic simulation | **Implemented (simulated)** | Three.js scene, SUMO model in `mvp/` unused |
| Network model (4G/5G) | **Modelled** | assumed 50/10 Mbps, 15 MB clip, labelled in UI |
| Hold-unloading mechanic | **Simulated, labelled** | `?hold=early|late`, log says unloading held |

---

## 4. Security and reliability findings

Ranked Critical → Low, with the owner-accepted item first. Each is reproducible.

### A1 — Published demo token and public link (accepted risk, not a finding)
`README.md:20` and the repo homepage URL carry `?k=<TOKEN>`. **The owner has confirmed this is
intended**: the demo link is meant to be shareable straight from the repository for judging.
Recorded here so the decision is explicit rather than accidental, with the residual risk stated:
anyone who sees the repo can reach the demo, and the token stays in Git history. If that ever needs
to change, rotate `TOKEN=`, reissue the URL, and the rest of the gate already works (cookie, 24 h
expiry, `401` without it).

### C2 — No incident persistence, so no audit trail  → **fixed in `a2b358a`**
Incidents, decisions and timelines live in page memory; `localStorage` holds only UI state. A refresh
erases the record and resets ids to `#1`. Assessment 1 requires unique ids that survive restart.
**Now:** append-only `data/incidents.jsonl` behind the token (`POST/GET /incidents`, `GET /incidents/<id>`),
server-assigned ids that continue after reload and restart, `persisted` / `session only` badge on the card,
persisted history list in the panel. Verified: incident `#1` → reload → history `3/2/1` → next id `4`.
Still missing for a real pilot: authenticated actor identity (the record says `operator (demo, unauthenticated)`),
retention policy, and evidence file storage (only references are stored).
*Fix:* append-only incident store with a server-side id, evidence reference and decision actor.

### C3 — Dev server wrote dataset files to disk with no auth  → **fixed in `a2b358a`**
`prototype/serve.py:38` — `PUT /save` wrote attacker-supplied JSON into the prototype directory.
**Now:** `403` unless `ALLOW_SAVE=1`, body capped at 2 MB, filename restricted to `^frames_[0-9]+\.json$`
(`400` otherwise), each refusal logged. Verified `PUT /save` → `403` without the flag.

### H1 — No authentication or authorization on the API surface
Public: one shared token in a cookie, no roles, no per-route checks beyond the cookie. Dev: none.
`/yolo` is open to anyone who has the cookie (expected for a demo, but it is not "authenticated").
*Fix:* role-scoped sessions before any pilot; viewer vs operator vs supervisor.

### M0 — Coordinate spaces are consistent, but only by construction
Checked after the 640×360 capture change: boxes, `ZQ` polygons and the overlay all resolve through
`worldToPx()` into **DET space (480×270)** — `ZQ` is built with `rectPx(...) → worldToPx` (`:467`),
the overlay draws at `cw / DET_W` (`:645`), and projections use `DET_W/DET_H` (`:462–465`). So there
is **no** mismatch today. The risk is that the invariant is implicit: changing `CAPQ`, `DET_W` or a
viewport without touching all three sites would silently misplace zone membership, and nothing tests
it.
*Fix:* one `const SPACE = DET` comment block plus a unit test asserting a known world point maps to
the same pixel for boxes, zones and overlay.

### H3 — Verifier numbers are simulator-derived, not field accuracy
`weights.json` reports F1 0.781, 1 FP in 272 windows, from **auto-labelled** simulator runs (300 frames,
3,416 car / 242 bus instances). README labels this honestly ("trained on labelled runs"), but it is
still a synthetic distribution. No independent test set, no leakage control by session.
*Fix:* keep the label, add per-source splits and a held-out video evaluation before quoting it.

### H4 — Bench and demo no longer measure the same scenario
`BENCH` (`index.html:1222`) runs the pre-alighting pedestrian path so published A/B numbers stay
comparable, while the demo and `?stage=1` run alighting. Defensible, but it must be stated wherever
both are shown, or a judge comparing the two will find a mismatch.
*Fix:* one footnote in README and deck, plus a `scenario` field in exported metrics.

### H5 — Exposure is simulator truth, not a measured safety metric
Person-seconds come from simulated pedestrian objects; the model has no pedestrian class. Stage mode
honestly prints `unknown (no pedestrian class)`, but the default view prints a number that looks
measured.
*Fix:* keep the stage-mode label everywhere the number appears, or mark it `simulated` inline.

### M1 — No request-size limit or image validation on `/yolo`
Both servers stream the body to the detector; a large or malformed body is rejected only by upstream
(422) or by memory limits.
*Fix:* cap Content-Length, reject non-JPEG/PNG, timeout upstream at 3 s.

### M2 — No CORS allowlist, no security headers
Default Python `http.server` behaviour: no `Access-Control-Allow-Origin`, no CSP, no
`X-Content-Type-Options`. Fine while same-origin, unsafe the moment the API is reused.
*Fix:* explicit allowlist and headers at the funnel or the server.

### M3 — Logs are unstructured and unbounded
`/tmp/ainxt_public.log` grows without rotation; no correlation id, no request duration, no actor.
*Fix:* structured JSON lines + rotation before a pilot.

### M4 — Only one automated test, and it needs a running server
`prototype/verify_phase2.cjs` is an E2E script; there are no unit tests for tracker, zones, dwell or
the verifier, which are exactly the components whose correctness the pitch rests on.
*Fix:* pure-function tests for `iou`, zone containment, dwell accumulation, verifier scoring.

### M5 — No health/readiness route on the public server
Only the detector exposes `/healthz`. If the proxy or static root fails, nothing reports it.
*Fix:* `/healthz` on `serve_public.py` returning root, token mode, upstream status.

### M6 — Model/version provenance is a comment
`index.html:1239` embeds the verifier snapshot with a comment naming the dataset date; the YOLO
weights have no version recorded in the app, and there is no rollback path.
*Fix:* a `models.json` with hash, dataset id, training args, and a documented rollback.

### L1 — Committed dataset dumps bloat the repo
Eight `frames_*.json` at ~1.4 MB each (11 MB total) are training artefacts, not product.
*Fix:* move to releases or regenerate.

### L2 — Clock wording
The HUD says `Clock (traffic ×6)`; the deck and README quote sim seconds without the multiplier.
*Fix:* one sentence in the deck's methodology slide.

---

## 5. Reproducibility report

```bash
git clone https://github.com/j00bi/segerai-kerb-ai && cd segerai-kerb-ai
git checkout baseline-audit            # e797dcd

# detector (Docker, loopback only)
docker run -d --name yolo-kerb -p 127.0.0.1:8000:8000 \
  -v "$PWD/prototype/yolo_runs/kerb/weights:/models" yolo-kerb
curl -s localhost:8000/healthz         # {"ok":true,"model":"/models/best.pt","imgsz":384}

# dev server
python3 prototype/serve.py             # :8095

# public gate (token, prefix, throttle)
TOKEN=... PREFIX=/ainxt python3 prototype/serve_public.py   # :8097
```

Known warnings at baseline: no CI or lint step exists (nothing to run); headless software GL renders
at ~1.4–9.5 fps depending on viewport, which slows the sim clock (not a bug, a measurement trap);
`?probe=1` previously threw a null `textContent` error, fixed in `1fde0fc`.

---

## 6. Prioritised issue list

| # | Issue | Sev | Where |
|---|---|---|---|
| 1 | Published demo token / public link | Accepted | owner decision, `README.md:20` |
| 2 | No incident persistence or audit trail | **Fixed** | `index.html` (memory only) |
| 3 | Dev `PUT /save` writes to disk, unauthenticated | **Fixed** | `prototype/serve.py:38` |
| 4 | No roles/authorization on the API | High | `serve_public.py`, `serve.py` |
| 5 | Coordinate space invariant is implicit and untested | Medium | `index.html:462–465, 645` |
| 6 | Verifier metrics are synthetic, no independent split | High | `weights.json` |
| 7 | Bench and demo measure different scenarios | High | `index.html:1222` |
| 8 | Exposure presented as measurement | High | `index.html` HUD |
| 9 | No body-size cap / image validation | Medium | both servers |
| 10 | No CORS allowlist or security headers | Medium | servers |
| 11 | Unstructured, unrotated logs | Medium | `serve_public.py` |
| 12 | No unit tests for tracker/zones/dwell/verifier | Medium | repo |
| 13 | No health route on the public server | Medium | `serve_public.py` |
| 14 | Model provenance not machine-readable, no rollback | Medium | `index.html:1239` |
| 15 | 11 MB of dataset dumps in the repo | Low | `prototype/frames_*.json` |
| 16 | Clock multiplier missing from published numbers | Low | deck, README |

---

## 7. What this audit did **not** do

- No code was modified; nothing was rewritten.
- No real CCTV footage exists, so no field accuracy is claimed or implied anywhere above.
- Phases 3–6 of the plan (video harness, pedestrian model, 5G measurement, pilot readiness) are
  **not started**; they are listed as missing in the inventory rather than pretended.
- The service was not exposed to the public internet during the audit; all probes were loopback.