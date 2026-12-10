# Reading the SegeraAI demo

SegeraAI watches one kerb camera. The detector and tracker are real inference on rendered
frames; traffic, arrivals, network rates and the bus-hold mechanic are simulated/modelled.
This page lists every URL parameter the prototype parses, then explains the screen.

Start with the default view, then try the presets:

```
index.html
index.html?stage=1
index.html?auto=1&seed=7
index.html?cam2=1
index.html?split=1
index.html?probe=1
index.html?shift=1
index.html?eta=1
index.html?bench=1&mode=A&seed=7&dur=300
```

## URL parameters

| Parameter | Accepted values | What it changes | What it exposes |
|---|---|---|---|
| `at` | seconds (default 120) | With `export=1`, writes metrics at this sim time | Simulated run metrics |
| `auto` | `1` | Scripted operator: confirm → dispatch → hold → tow → clear, plus banner/strip/summary | Rules (human gate) over simulated traffic |
| `bench` | `1` | Fixed-step matched-seed bench; writes `metrics_<mode>_<seed>.json` | Simulated metrics |
| `cam` | `1` | Opens in full-screen CAM 1 view | Real inference on rendered frames |
| `cam2` | `1` | Adds a second camera at `CAMS[1]` and the occlusion resolver | Detection real; camera geometry simulated |
| `capq` | `high` (default), `low` | `low` captures the CCTV pass at 480x270 instead of 640x360 for slow laptops | Real inference on rendered frames |
| `cause` | `blocked`, `nogap` | Scripted bus-stop cause for `script=bus` | Simulated scenario |
| `compare` | `hold` | Runs the matched alerts-only vs hold pair | Rules + simulated traffic |
| `cycles` | integer (default 2) | Lab dataset cycles | Simulated dataset |
| `dur` | seconds (default 300) | Bench duration | Simulated metrics |
| `embed` | `1` | Hides hint/legend for embedding | Layout only |
| `eta` | `1` | Shows bus-due countdown and the 40 s bus-due rule | Rules + simulated clock |
| `export` | `1` | Writes a metrics JSON file | Simulated metrics |
| `gen` | frame count (default 400) | Generates camera frames + projected labels | Real inference on rendered frames |
| `hold` | `early`, `late` | **Test hook** for hold timing; UI button stays human-gated | Rules |
| `inj` | `fast` | **Test hook** that pre-seeds injected dwell for pacing | Simulated traffic |
| `lab` | `1` | Labelled-dataset generation mode | Simulated + real inference |
| `mask` | `1` | Empties simulator-derived signals to prove the camera-only path | Rules proof |
| `mode` | `A`, `B`, `C` | Policy: no intervention / reactive / placeholder equal to B | Rules over simulated traffic |
| `nodet` | `1` | Disables the detector (used by split panels) | Real inference off |
| `occlude` | `1` | Forces the occlusion test case | Simulated test |
| `perf` | `1` | Shows fps / main ms / cap ms / detections / frames per minute | Real measurement |
| `preroll` | seconds (default 40) | Deterministic pre-roll before the interactive run | Simulated |
| `probe` | `1` | Runs one real photograph through the detector, outside the scene | Real inference; domain gap |
| `script` | `bus` | Scripted one-bus replay | Simulated |
| `seed` | integer | RNG seed for arrivals and scenarios | Simulated |
| `shift` | `1` | Fast-forwards eight simulated hours and shows the summary | Simulated |
| `source` | `sim`, `track` | Signal source: simulator truth or CAM 1 tracker only | Real inference (`track`) vs simulated (`sim`) |
| `split` | `1` | Recorded A/B comparison panel (live split measured 2.2 fps) | Recorded, not live |
| `stage` | `1` | Preset: `source=track`, seed 7, threshold frozen, ETA on | Rules + real inference |
| `test` | `blocked`, `nogap`, `approach`, `occluded`, `breakdown` | Scenario script | Simulated |

## What the screen means

**Left HUD** — sim clock (×6), next train, bus-due ETA when enabled, cars in the no-waiting
zone, long waiters (≥ 120 s), model score, YOLO detections on CAM 1, bus/doors state,
exposure/conflict, visibility, bus-stop cause, recommended action, advisory sign.
In `?stage=1`, these fields split by what CAM 1 can actually observe:
- Camera-derived: tracked vehicles in the bay mouth, their longest dwell, whether the kerb zone is occupied, whether a tracked bus is stopped in the lane, and visibility (`limited`/`clear`).
- Not observable: door state — this camera cannot resolve doors at this distance and resolution.
- Not measurable: pedestrian exposure, conflict and people on the carriageway — the detector has two classes (car, bus), so the HUD prints one line, `Pedestrians: not measured — 2-class detector (car, bus)`.
- Stage never reads the simulator's decision or cause; bus-stop cause and the recommended action are rules over `TRACKS` + `ZQ` only.

**Incident card** — id, source, cause, evidence, decision-deadline bar, timeline, and the
human gate (`INCIDENT · awaiting warden` until confirmed). The sign is held until a human
confirms.

**Three devices** — warden phone, entrance sign, driver tablet, all driven from the same
incident id; labelled simulated.

**Network table** — 5G/4G figures are modelled placeholders (15 MB clip at 50/10 Mbps);
events and telemetry are fine on either link. Camera events are not a network measurement.

**Log prefixes** — 🔴 incident raised, 🟠 warning/confirmation, 🚨 escalation, 🚌 bus/alighting,
🧭 bus-stop cause, 🚧 barrier, 🚛 tow, 📞 ops, ⏸️ hold, ✅ cleared, ⏩ shift complete.

**States** — `WATCH` (yellow), `INCIDENT` (red), `CRITICAL` (red: bus in lane with doors open),
`RECOVERED` (green after clearance).

**Detector vs simulator** — YOLO boxes, track ids and dwell are detector-derived; clock,
arrivals, bus behaviour, exposure and network rates are simulated/modelled. In `?stage=1`
no simulator field is shown in the HUD or card; simulator truth lives only in the separate
evaluation panel when enabled.

**What the bus does at the kerb** — a bus that cannot dock stops in the live lane. Passengers
alight (`alight_count`) and, from the station side, board (`board_count`); when the bus is in the
lane both flows cross the carriageway and accrue exposure. An accepted hold before the doors open
suppresses both, which is why the hold is the intervention worth arguing about.

**Coordinator actions** — `Redirect pick-ups → Gate B` sends only as many cars as Gate B has
**free slots** (`free = 4 − occupied − inbound`); passengers walk to Gate B from the station in
about 14–16 sim-seconds, a car takes a slot only once its passenger is within ~20 s, the zebra is
kept clear, and overflow stays at Gate A. The log names the arithmetic (`Redirected 4 of 9 · Gate B
has 4 free`) and refuses outright when there is nowhere to send them (`Gate B full — redirect
held`), leaving the recommendation at `Dispatch warden`. Retries drain the leftover cars one at a
time as slots free; every click is a fresh attempt (`Redirected 2 of 3 · Gate B has 2 free`), and a
separate `Stop redirect` toggle halts the retries. If the hub is genuinely overloaded — many cars,
no free slot — the log still says `Redirect not effective` rather than pretending the queue was
solved. Cars that drive the loop re-enter the Gate A approach and **are counted** in its queue
figure; that number is honest, not a bug. `Dispatch warden`, `Request tow` and `Reopen lane` change
the scene; the barrier and ops-desk buttons are audit-only stubs and are labelled as such when
pressed.

**Zebra accounting** — `zebra_blocked` counts only cars **stopped** in the 18 ± 1.3 m band; cars
driving across it are counted separately in `zebra_drive_through`, so "the zebra is clear" and
"cars crossed the zebra" are different statements and never get conflated.

**Video** — `demo.mp4` predates the capacity-aware redirect and the zebra keep-clear rule: it shows
an instant `LOST → open` redirect with no queue behind it. The screenshots in `submission/` are
current; treat the video as a walkthrough of the flow, not of Gate B behaviour.
