# Baseline — A/B/C matched-seed runs

Date: 2026-12-09. Source: `prototype/index.html?bench=1&mode=A|B|C&seed=7&dur=300`.
Traffic is simulated. Bench runs the engine on simulator-derived signals (`source=sim`);
the camera-only path is verified separately (see below) but is not part of these numbers.
Mode C is a placeholder: it is byte-identical in behaviour to B.

## Method

- Fixed step 1/30; 300 s of run time = **1,799.8 sim-s** per run (traffic clock ×6).
- Identical scenario in every mode: up to 3 pick-up cars injected at the bay mouth at t = 60 s.
- Mode A: detection runs, no alert, no intervention.
- Modes B/C: incident opens from the learned verifier; auto-confirm at t0 + 2 s,
  dispatch at t0 + 4 s; warden moves long waiters along.
- Metrics are exported by the page to `prototype/metrics_{A,B,C}_7.json`.

## Results (seed 7)

| Metric | A · no intervention | B · reactive | Δ (A→B) |
|---|---|---|---|
| Kerb obstruction | 451.4 s | 125.2 s | −72.3 % |
| Bus delay | 375.6 s | 264.0 s | −29.7 % |
| Mean vehicle travel | 164.1 s | 146.3 s | −10.8 % |
| Pedestrian exposure | 558.8 person-s | 387.4 person-s | −30.7 % |
| Incidents | 0 | 1 (1 confirm, 1 dispatch, 3 warden moves) | — |

C matches B exactly in all fields (`metrics_C_7.json`).

Percentages are computed from the table: (451.4−125.2)/451.4, (375.6−264.0)/375.6,
(164.1−146.3)/164.1, (558.8−387.4)/558.8.

**2026-12-09, later:** the earlier 504.2 s / 279.8 s figures were measured before the
pedestrian-spawn change (passengers now start on the pavement and walk into the lane).
They are superseded by the table above; re-run with the same command.

## Other measured observations (browser runs, 2026-12-09)

- Genuine obstruction: incident card read “5 car(s) waiting ≥ 114 s (longest 155 s)”;
  time from raise to warden confirm: **2.9 s**.
- Evidence clip: delivered to the warden **+2.4 s** after raise (15 MB at modelled 50 Mbps;
  the 10 Mbps profile would take 12 s).
- Drop-off decoy: “up to 3 cars at the kerb, longest stop 20 s, under the 120 s limit.
  No alert raised.”
- Camera-only gate (`?source=track&mask=1`, seed 7): incident opened from tracked dwell,
  score 0.82, 2 tracks ≥ 120 s (longest 145.2 s), simulator state masked.
- Mode A with injection: no incident after 45 s, score 0.30, response controls disabled.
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

