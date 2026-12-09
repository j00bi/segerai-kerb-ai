# Baseline — A/B/C matched-seed runs

Date: 2026-12-09. Source: `prototype/index.html?bench=1&mode=A|B|C&seed=7&dur=300`.
Traffic is simulated. Bench runs the engine on simulator-derived signals (`source=sim`);
the camera-only path is verified separately (see below) but is not part of these numbers.
Mode C is a placeholder: it is byte-identical in behaviour to B.

## Method

- Fixed step 1/30; 300 s of run time = **1,799.8 sim-s** per run (traffic clock ×6).
- Identical scenario in every mode: up to 3 pick-up cars injected at the bay mouth at t = 1 min.
- Mode A: detection runs, no alert, no intervention.
- Modes B/C: incident opens from the learned verifier; auto-confirm at t0 + 2 s,
  dispatch at t0 + 4 s; warden moves long waiters along.
- Metrics are exported by the page to `prototype/metrics_{A,B,C}_7.json`.

## Results (seeds 1–5, mean with min–max range)

| Metric | A · no intervention | B · reactive | Δ mean |
|---|---|---|---|
| Kerb obstruction | 360.9 s (211.2–503.8) | 213.1 s (178.8–231.4) | −41.0 % |
| Bus delay | 250.9 s (115.6–317.0) | 279.9 s (115.6–347.6) | +11.6 % (worse) |
| Mean vehicle travel | 159.8 s (142.8–167.9) | 153.4 s (142.8–158.2) | −4.0 % |
| Pedestrian exposure | 343.8 person-s (212.2–449.2) | 408.7 person-s (212.2–470.0) | +18.9 % (worse) |
| Incidents | 0 in 5 seeds | 1 in 4 of 5 seeds (seed 3: 0) | — |

B reduces obstruction but increases bus delay and pedestrian exposure on the mean;
seed 3 produced no incident in B, so that pair is identical. Mode C matches B exactly
(`metrics_C_7.json`).

Appendix — single-seed detail (seed 7): obstruction 451.4 / 125.2 s, bus delay
375.6 / 264.0 s, travel 164.1 / 146.3 s, pax 558.8 / 387.4 person-s.

**2026-12-09:** the earlier 504.2 s / 279.8 s figures were measured before the
pedestrian-spawn change and are superseded.

## Other measured observations (browser runs, 2026-12-09)

- Genuine obstruction: incident card read “4 car(s) waiting ≥ 120 s (longest 144 s)”;
  time from raise to warden confirm: **2.5 s**.
- Detector latency on the final build: 69–125 ms/frame (8 samples, warm).
- Evidence clip: delivered to the warden **+2.4 s** after raise (15 MB at modelled 50 Mbps;
  the 10 Mbps profile would take 12 s).
- Drop-off decoy: “up to 3 cars at the kerb, longest stop 20 s, under the 120 s limit.
  No alert raised.”
- Camera-only gate (`?source=track&mask=1`, seed 7): incident opened from tracked dwell,
  score 0.82, 2 tracks ≥ 120 s (longest 145.2 s), simulator state masked.
- Mode A with injection: no incident after a 45-s wait, score 0.30, response controls disabled.
- `?source=sim&mask=1`: no incident, score 0.00 — confirms the mask empties sim signals.

## Limits

- Single seed (7). Not a distribution; no confidence interval.
- Bench uses simulator-derived detection. The tracker gate was verified interactively,
  not benchmarked over many runs.
- 4G/5G rates are assumed placeholders (5G 50 Mbps, 4G 10 Mbps).
- Barrier and ops-desk actions are audit-timeline stubs; only tow and reopen change traffic state.
- The detector has two classes (car, bus); pedestrians are not detected.
- Mode C is not predictive yet; no predictive benefit is claimed.

## Intervention: hold unloading, matched seed

Run: `?compare=hold&test=blocked&seed=7` (2026-12-09). Same scripted arrival twice,
fixed 1/30 step, identical initial conditions. Arrival checksum identical
(`same_arrivals: true`), export: `prototype/compare_hold_7.json`.

| Metric | alerts-only | alerts + hold | change |
|---|---|---|---|
| Warning lead to doors (sim s) | 48.6 | 48.6 | 0 |
| Person-seconds in live lane | 48.8 | 0 | −48.8 |
| Unloading prevented | false | true | — |
| Bus delay (sim s) | 57.8 | 58.8 | +1.0 (worse) |
| Gate B queue max | 0 | 0 | — |
| 5G evidence before doors | true, +34.2 s | true, +34.2 s | — |
| 4G evidence before doors | false, −23.4 s | false, −23.4 s | — |

Too-late request (`?test=blocked&seed=7&hold=late`): log "too late to prevent unloading",
`unloading_prevented=false`, person-seconds 48.9, `hold_too_late=1` — no credit given.

Scripted tests (seed 7):

| Test | Doors→first pax (sim s) | Warning lead (sim s) | Outcome |
|---|---|---|---|
| blocked | 5.0 | 48.6 | mouth_blocked; redirect recommended; 48.8 person-s |
| nogap | 5.1 | 16.7 | no_gap; no redirect; 49.0 person-s |
| approach | 5.1 | 48.5 | stopped vehicle conflict=false (11 samples); approaching conflict=true; urgent logged |
| occluded | 5.1 | 48.7 | visibility limited; WATCH stays; CAM 2 has no feed |

Gate B trade-off (default run, redirect accepted): `gateB_queue_max = 5`.

Camera path: `?source=track&script=bus` exposes
`KERB_BUS_DECISION = {cause:'unknown', source:'scripted_sim'}` and no `sim_truth` string in the DOM.

The current bench table at the top of this file already reflects the pedestrian-spawn change
(A 451.4 s / B 125.2 s); `docs/deck.html` slide 6 and the new intervention slide were refreshed
to match on 2026-12-09.

## Stage preset (`?stage=1`), 2026-12-09

- Preset: `source=track`, seed 7 (unless `seed=` given), threshold frozen at 120 s.
- `document.body.innerText` contains no `sim_truth`; HUD pedestrians read
  `unknown (no pedestrian class)`, visibility `limited — no pedestrian class` when a bus
  is stopped in lane. Simulator data lives only in the separate panel headed
  `simulator truth (evaluation only)`.
- Early warning (scripted blocked arrival): WATCH at 17:30:38 (sim 38.1 s), before the
  bus stopped at 17:31:18 (sim 78.0 s) — lead 53.1 sim-s to the stop, 40.7 sim-s to doors.
  At warning time the bus was not yet in CAM 1 view; the warning is the tracked bay-mouth
  blockage, not a tracked approaching bus.
- Escalation, sim mode: passenger entered the lane during an open incident → logged
  `CRITICAL: passenger in lane during incident`, closed as `cleared after escalation`
  (never `unverified`).
- Escalation, stage mode (`?stage=1&inj=fast&seed=7`): incident opened, escalated on
  tracked bus stopped in lane with visibility limited, closed as `cleared after escalation`.
- Log filter: default shows incident/AI/action lines only; `full log` expands the rest.
- Legend: `Real AI = YOLO + tracker + verifier · Rules = zones/dwell · Simulated = traffic, network, bus-hold mechanic`.

## Locked decisions (2026-12-09)

- One threshold policy: **20 s** early warning on tracked bay-mouth dwell, **120 s** incident.
- **Gate B only** in the running app; Gate C is roadmap text only.
- Evidence wording: `snapshot and clip captured, faces not identifiable at this resolution`.
  No face/plate detector, no implied AI blurring.
- Levels: **WATCH / INCIDENT / CRITICAL** (yellow / red / red), CRITICAL reserved for
  bus in lane with doors open.
- Layers: **SENSE → JUDGE → GATE (human) → ACT**. One camera source; no multi-sensor
  agreement or freshness claims.
- New demo features: `?test=breakdown` (hazard lights, no boarding, priority alert,
  buses behind alerted, recovery state) and one alert pushed to warden phone, entrance
  sign and driver tablet (all simulated).
- Name: **SegeraAI** on the page, deck, infographic and footers.



