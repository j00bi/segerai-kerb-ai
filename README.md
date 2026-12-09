# SegeraAI — illegal kerb holding at transit bus hubs

**AI NXT 2026 · Challenge 02 · Safer Urban Mobility and Incident Detection · Team 17**

At rail-station bus hubs, private cars, taxis and e-hailing drivers hold bus berths and
no-stopping bay entrances. The next bus cannot dock, so it stops in the live lane,
passengers board on the carriageway, and the buses behind it run late. Today this is
caught only by occasional manual enforcement.

SegeraAI watches a camera feed at the kerb, detects and tracks vehicles, measures how long
each one holds each zone, and decides with a learned verifier whether this is a real
obstruction or normal traffic. The operator gets one card: where, why, the evidence clip
and when it arrived, a suggested response, and a timeline that every action is written into.

---

## Live demo

```
https://cachyos-x8664.taile629ff.ts.net/ainxt/?stage=1&k=ainxt-29057323
```

`?stage=1` is the demo preset: camera-only source, fixed seed, frozen threshold, no
simulator fields on screen. The access token is in the URL; it sets a cookie and expires
in 24 h. Open the URL **without** `&stage=1` to see the developer view with the
simulator-truth panel.

---

## What is real and what is simulated

| Layer | Status |
|---|---|
| Object detection (fine-tuned YOLO11n) | **Real inference** on rendered camera frames, 69–125 ms/frame, mAP50 0.932 |
| Tracking, per-vehicle dwell, zone membership | **Real**, IoU association on detector output |
| Incident verifier (logistic gate, θ 0.80) | **Real model**, trained on labelled runs, F1 0.781, 1 false alarm in 272 windows |
| Traffic, arrivals, bus behaviour | **Simulated** in a Three.js scene |
| 4G / 5G figures | **Modelled** from assumed uplink (50 / 10 Mbps) on a 15 MB clip |
| Hold-unloading action | **Proposed simulation mechanic**, labelled as such in the UI |

The camera-only claim is testable: with `?source=track&mask=1` the simulator state is
poisoned and an incident still opens from tracked dwell. `?source=sim&mask=1` cannot open
one at all, which proves the mask works.

---

## Reading the demo

The left HUD is the live state (clock, long waiters, detector output, bus/doors, exposure,
advisory sign). The incident card holds the cause, evidence, deadline bar and human gate.
Three device panels (warden phone, entrance sign, driver tablet) mirror the same incident.
The network table is modelled, not measured; only camera events are link-agnostic.
Log prefixes mark incident (🔴/🟠/🚨), bus (🚌/🧭), action (🚧/🚛/📞/⏸️) and clearance (✅).
States are `WATCH` → `INCIDENT` → `CRITICAL` → `RECOVERED`; the sign waits for a human.
Full parameter table and screen guide: [docs/DEMO.md](docs/DEMO.md).

---

## Run it locally

```bash
cd prototype
python3 serve.py                 # page + /yolo proxy + PUT /save  -> http://127.0.0.1:8095
docker start yolo-kerb           # detector container on 127.0.0.1:8000 (optional)
```

The page is a single file: `prototype/index.html`. No build step, no CDN, no npm —
`three` and `OrbitControls` are vendored in `prototype/vendor/`.

If the detector is not running the demo still works; the camera panel just reports
`yolo-host offline`.

---

## Demo presets

| URL | Shows |
|---|---|
| `?stage=1` | demo mode, camera-only, no simulator fields |
| `?test=blocked` | car holding the bay mouth, early warning then incident |
| `?test=nogap` | mouth clear but no usable gap, no blame, no redirect |
| `?test=approach` | stopped vehicle vs approaching-on-conflict |
| `?test=occluded` | passenger hidden behind the bus, visibility limited |
| `?test=breakdown` | bus breakdown in lane, priority alert, buses behind held |
| `?script=bus&cause=blocked\|nogap` | deterministic single arrival, seven stages, sim and wall clock |
| `?compare=hold` | matched alerts-only vs alerts+hold |
| `?hold=late` | request after doors open — "too late", no credit |
| `?mode=A\|B\|C` | no intervention / reactive / predictive placeholder |
| `?bench=1&mode=A\|B&seed=N&dur=300` | matched-seed bench, exports `metrics_{MODE}_{SEED}.json` |
| `?source=track&mask=1` | camera-only gate with simulator state masked |
| `?inj=fast` | pacing lever for live demos |

---

## Measured results

Five seeds, 1,799.8 simulated seconds per arm, identical arrivals:

| Metric (mean, range) | A · no intervention | B · reactive | Δ |
|---|---|---|---|
| Kerb obstruction | 360.9 s (211.2–503.8) | 213.1 s (178.8–231.4) | −41.0 % |
| Bus delay | 250.9 s (115.6–317.0) | 279.9 s (115.6–347.6) | +11.6 % (worse) |
| Mean vehicle travel | 159.8 s (142.8–167.9) | 153.4 s (142.8–158.2) | −4.0 % |
| Pedestrian exposure | 343.8 person-s (212.2–449.2) | 408.7 person-s (212.2–470.0) | +18.9 % (worse) |

Reactive intervention alone is a trade-off, not a win. The intervention that changes the
safety outcome is holding unloading: exposure **48.8 → 0 person-seconds**, at a cost of
**+1.0 s** bus delay. Requested after the doors open, it reports *too late to prevent
unloading* and takes no credit.

The 5G claim is measured on the decision deadline, not on speed: early warning fires
**48.6 s** before the doors open; the evidence clip lands **34.2 s before** the doors on 5G
and **23.4 s after** them on 4G.

Method, run data and limits: [`docs/BASELINE.md`](docs/BASELINE.md).
Pitch deck: [`docs/deck.pdf`](docs/deck.pdf). One-page infographic: [`docs/infographic.pdf`](docs/infographic.pdf).

---

## Repository layout

```
prototype/index.html        the whole demo (single file, Three.js, vendored)
prototype/serve.py          static server + /yolo proxy + PUT /save
prototype/serve_public.py   token-gated public wrapper (gzip, throttled detector proxy)
prototype/train_verifier.py logistic-regression trainer -> weights.json
prototype/build_yolo_dataset.py  camera frames -> YOLO dataset
docs/                       deck, infographic, baseline, implementation plan
mvp/                        earlier SUMO/TraCI exploration, kept as the rollout path
```

---

## Build provenance

Built in **CodeBuddy** on `deepseek-v4.1-flash-sg`. The development session ids, prompts and
per-change line ranges are recorded in `docs/BASELINE.md` and in the repository history.
Detector fine-tuning: 300 auto-labelled camera frames from `?gen=300`, 3,416 car + 242 bus
instances, 12 epochs at 384, on top of yolo11n.

## Limits

No station CCTV and no real-world validation yet; the detector runs on rendered frames.
Pedestrians are not detected (2-class model), so the system reports `unknown` for exposure
rather than `safe`. Network figures are placeholders until measured on site. Thresholds are
assumed and configurable, and a human confirms every action — nothing is fined automatically.
