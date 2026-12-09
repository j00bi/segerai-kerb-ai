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
| Kerb obstruction | 504.2 s | 279.8 s | −44.5 % |
| Bus delay | 259.2 s | 216.0 s | −16.7 % |
| Mean vehicle travel | 168.7 s | 156.1 s | −7.5 % |
| Pedestrian exposure | 326.6 person-s | 311.8 person-s | −4.5 % |
| Incidents | 0 | 1 (1 confirm, 1 dispatch, 3 warden moves) | — |

C matches B exactly in all fields (`metrics_C_7.json`).

Percentages are computed from the table: (504.2−279.8)/504.2, (259.2−216.0)/259.2,
(168.7−156.1)/168.7, (326.6−311.8)/326.6.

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
