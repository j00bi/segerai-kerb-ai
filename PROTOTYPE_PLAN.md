# AI NXT 2026 — Challenge 02: Safer Urban Mobility
# Prototype-based implementation plan (supersedes SUMO runtime)

DECISION (2026-12-08): the SUMO engine is parked. The Three.js station-kerb
prototype is the demo runtime. Everything below is scoped to it.
SUMO work (klsentral net, runner, zones) is archived in mvp/ as "real-topology
rollout path" — a slide, not a dependency.

======================================================================
1. RUNTIME
======================================================================
- prototype/index.html — single-file Three.js demo (this is THE build).
  Hand-written traffic sim (demand, pickup/dropoff/bus/pedestrian logic),
  incident engine, warden actions, decoys, 5G/4G panel. No backend required
  on stage. Serving: any static server; opened from file is blocked only by
  ES-module CDN — vendor three.js locally before the finale.
- The SUMO engine/mvp work stays as the "production rollout" story:
  same event schema, same zone contract — the prototype is the demo,
  SUMO/TraCI is the integration path. One sentence in the deck.

======================================================================
2. WHERE THE AI IS  (the judge question we must answer cold)
======================================================================
a. Learned verifier (replaces the raw LONG_S threshold as the incident gate):
   - LAB recorder mode (?lab=1): auto-replays scenarios headless
     (normal / injected long-wait / decoy rush / mixed), samples feature
     vectors + labels to a dataset JSON.
   - Offline trainer (python): logistic regression -> weights + threshold
     chosen on F1 -> confusion matrix.
   - Embedded weights in the page: per-tick score, incident opens when
     score >= theta for 3 ticks. HUD shows live score; confusion matrix
     mini-panel answers "minimise false alarms" with numbers.
   Features: dwell, #long-waiters, kerb queue, bus-in-lane, pax-on-road,
   bay-mouth obstruction.
b. Adaptive thresholds: warden confirm lowers LONG_S 5%, false alarm raises
   10% (exists) — persisted to localStorage so tuning survives reloads.
c. YOLO camera seam (SHIPPED 2026-12-08): CAM 1 fixed POV + picture-in-picture
   feed in the prototype. COCO yolo11n detects nothing in the toy render
   (gate test: 0 cars at conf 0.01), so the detector was domain-adapted:
   - ?gen=300 renders 300 camera frames with labels auto-projected from the
     3D vehicle boxes (3,416 car / 242 bus instances)
   - yolo11n fine-tuned 12 epochs @384 (freeze 10): mAP50 0.932,
     car 0.901 / bus 0.964
   - served by yolo-host (docker, CPU) -> POST /predict -> boxes drawn on
     the CAM 1 feed; caption shows count + inference ms (~50 ms warm)
   The seam is real: the engine's camera adapter consumes the same events
   whether they come from the sim or the detector.

======================================================================
3. COORDINATE RESPONSE  (weakest pillar — fix it)
======================================================================
Coordinator pane next to the incident card:
- escalation actions: Request tow / Close Gate A barrier / Notify ops desk /
  Reopen lane — each appends to the incident timeline with actor + ts.
- incident history: closed incidents kept (id, cause, duration, outcome).
- redirect-to-Gate-B already guarded by the zebra check — keep.

======================================================================
4. 5G
======================================================================
- Keep the modelled table (events/text = 4G fine; clip + uncabled streams =
  5G) — honest and defensible.
- Evidence clip: MediaRecorder captures a real 15 MB clip on incident;
  upload timing still modelled from UL table until measured on phones.
- nettest harness (later): measure 5G vs 4G upload + push latency, swap
  placeholders for measured numbers, publish null result if none.

======================================================================
5. DEMO SCRIPT (3 min, adapted)
======================================================================
0:00  Baseline, decoy rush runs silently — no alarm. "This is Q2."
0:35  Judge injects waiters at bay mouth. WATCH amber at LONG_S.
      Score climbs in HUD. "The score, not the threshold, opens the incident."
1:00  Score >= theta for 3 ticks -> incident card + evidence clip upload.
      Confusion-matrix panel: "trained on N labelled runs, F1 = x."
1:40  Warden confirm on phone -> sign ON; redirect check passes/blocks.
      Coordinator escalations logged in timeline.
2:20  Clear -> auto-close; history shows the incident with duration.
2:40  Numbers slide: score/threshold, confusion matrix, 5G table.
3:00  Stop.

======================================================================
6. BUILD ORDER
======================================================================
[x] 1. LAB recorder + dataset export            (?lab=1&cycles=N -> PUT /save)
[x] 2. Trainer -> weights + confusion matrix    (train_verifier.py, numpy)
[x] 3. Verifier embedded + HUD score + matrix panel
[x] 4. Coordinator pane + history
[x] 5. localStorage persistence for tuned thresholds
[x] 6. Vendor three.js locally (offline demo)   (vendor/)
[x] 7. YOLO camera seam: CAM 1 POV + PiP feed + fine-tuned detector
       - COCO yolo11n sees 0 cars in the toy render (gate test, conf 0.01)
       - domain adaptation: 300 auto-labelled frames (?gen=300, 3D boxes
         projected to 2D), fine-tune yolo11n (car/bus), served via yolo-host
[ ] 8. Pitch deck + demo rehearsal

TRAINED 2026-12-08: 1548 rows (191 pos), theta=0.80, F1=0.781,
tp25 fp1 tn271 fn13 on held-out runs — one false alarm in 272
normal/decoy windows. Weights embedded in prototype/index.html (VERIFIER).
