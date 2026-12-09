STATION KERB SAFETY
PRIORITIZED IMPLEMENTATION PLAN
Project: AI NXT 2026 Hackathon

OBJECTIVE
Develop an AI-assisted traffic monitoring and intervention system that detects, predicts, and helps prevent congestion and safety incidents around public transport stations.

1. PROJECT DIRECTION
Workflow: Observe -> Track -> Predict -> Recommend -> Verify -> Intervene -> Measure.
- Observe: YOLO detects vehicles, buses, pedestrians and traffic conditions.
- Track: Monitor movement, waiting durations and occupied zones.
- Predict: Estimate whether conditions may cause congestion or safety incidents.
- Recommend: Identify suitable interventions based on likely consequences.
- Verify: Upload relevant footage via simulated 4G/5G for human review.
- Intervene: Warden approves and carries out a response.
- Measure: Compare outcomes against a controlled baseline.

Principles: Retain existing simulator/UI; separate AI inference from rules and simulation truth; use observable inputs; require human approval for consequential actions; prioritize measurable results.

PHASE 1: ESTABLISH A RELIABLE BASELINE [P0 - CRITICAL]
Objective: Measure whether the system improves traffic outcomes.
Tasks:
1. Create three modes:
   A. No intervention: traffic runs without alerts or warden action.
   B. Reactive detection: YOLO detects existing obstructions; footage uploads; warden responds.
   C. Predictive AI: AI forecasts incidents and recommends preventive actions; warden approves.
   Mode C may initially be a placeholder.
2. Standardize vehicle arrivals, bus schedules, train arrivals, pedestrian demand, initial conditions and random seeds across modes.
3. Record bus delay, obstruction duration, vehicle travel time, incident count, pedestrian exposure proxy, warden interventions, detection/response time and false alerts.
4. Automate repeated scenario runs and save results.
Deliverables: Three modes, reproducible scenarios, metric logging, comparison dashboard.
Done when: Identical scenarios can be compared fairly across intervention policies.

PHASE 2: VERIFY GENUINE YOLO-BASED DETECTION [P0 - CRITICAL]
Objective: Ensure incident detection uses actual camera-derived inference.
Tasks:
1. Verify YOLO runs on rendered camera frames; show boxes, labels, confidence and inference time.
2. Track objects across frames with persistent IDs; estimate dwell time, direction and movement.
3. Define bus-bay, pickup/drop-off, traffic-lane, pedestrian-conflict and alternative pickup zones.
4. Trigger obstruction candidates from tracked objects and zone/dwell rules, not hidden simulator flags.
5. Separate simulation ground truth (evaluation only) from AI observations (decision inputs).
Deliverables: Verifiable inference, tracking, zones, camera-derived alerts, accuracy comparison.
Done when: A simulated obstruction can be detected without reading its internal incident state.

PHASE 3: DEVELOP PREDICTIVE TRAFFIC INTELLIGENCE [P1 - HIGH]
Objective: Predict bus-bay obstruction or bus delay within the next 60 seconds.
Tasks:
1. Define one initial prediction target and its time horizon.
2. Collect observable features: vehicle counts, dwell times, bay occupancy, approaching buses, pedestrian activity, density, train timing and Gate B occupancy.
3. Generate labeled scenarios with varied demand, arrival patterns and illegal waiting behavior.
4. Benchmark logistic regression, then test random forest or gradient-boosted trees.
5. Evaluate precision, recall, F1, false positives, calibration and useful warning lead time on held-out scenarios.
6. Display predicted risk with observed supporting evidence; distinguish prediction from fact.
Deliverables: Dataset, model, evaluation report, real-time risk panel.
Done when: The model predicts usefully on unseen scenarios with actionable lead time.

PHASE 4: INTELLIGENT INTERVENTION RECOMMENDATIONS [P1 - HIGH]
Objective: Recommend context-sensitive responses rather than generic alerts.
Tasks:
1. Define actions: monitor, notify warden, clear bay, redirect incoming pickups, activate advisory signs, escalate.
2. Enforce constraints: no diversion to congested Gate B; no routing through pedestrian conflict zones; human approval for consequential changes.
3. Start with transparent rules using AI risk estimates. Label this accurately as rule-based decision support informed by AI.
4. Later, estimate likely outcomes for each allowed action and recommend the best safe option.
5. Display evidence, predicted consequence, recommendation, explanation and approve/reject controls; log decisions and outcomes.
Deliverables: Recommendation engine, constraints, human workflow, outcome log.
Done when: Different conditions lead to appropriately different, explainable recommendations.

PHASE 5: STRENGTHEN 4G/5G DEMONSTRATION [P1 - HIGH]
Objective: Show whether network differences affect operational outcomes.
Tasks:
1. Retain YOLO-triggered incident footage capture and upload.
2. Make throughput, latency, congestion, packet loss and evidence size configurable; label profiles as assumptions.
3. Timestamp detection, capture, upload, receipt, notification, warden decision, intervention and outcome.
4. Compare intervention timing and bus/obstruction outcomes under identical 4G and 5G scenarios.
5. Distinguish lightweight alerts (often fine on 4G) from large clips and simultaneous camera streams.
Deliverables: Network simulator, evidence timeline, response-time and outcome comparison.
Done when: Any claimed 5G benefit is linked to measured response or traffic effects, not speed alone.

PHASE 6: VALIDATE SYSTEM IMPACT [P1 - HIGH]
Objective: Determine whether predictive intervention beats reactive detection.
Tasks:
1. Run A/B/C modes on matched scenarios across multiple random seeds.
2. Compare A vs B (reactive monitoring value), B vs C (incremental prediction value), A vs C (overall impact).
3. Stress-test simultaneous obstructions, Gate B congestion, train surges, pedestrian demand, missed detections, false alerts and delayed uploads.
4. Check tradeoffs: bus delays, obstruction time, pedestrian exposure proxy, false alerts, warden workload and displaced congestion.
5. Report absolute differences, percentages and variation across runs; clearly label all results simulated.
Deliverables: Reproducible test results, comparison report, limitations.
Done when: Evidence supports or rejects the incremental benefit of predictive AI.

PHASE 7: IMPROVE HACKATHON DEMONSTRATION [P2 - MEDIUM]
Objective: Make the value clear to judges quickly.
Tasks:
1. Keep the main screen focused on simulation, camera detections, risk, recommendation, warden action and impact.
2. Put diagnostics behind expandable sections.
3. Guide demo: start scenario -> YOLO detects -> AI predicts -> footage uploads -> warden approves -> traffic responds -> baseline comparison.
4. Show no-intervention, reactive and predictive results side by side.
5. Add an AI transparency panel: observed, predicted, recommended, actual outcome.
6. Label real inference, rules, simulated traffic, simulated network and experimental measurements.
Deliverables: Simplified UI, guided demo, impact dashboard, explanation panel.
Done when: Judges can identify AI's role and measurable impact without a long explanation.

IMPLEMENTATION ORDER AND DEPENDENCIES
1. Baseline simulation [P0] - Existing simulator.
2. YOLO verification [P0] - Camera rendering.
3. Predictive model [P1] - Tracking and training data.
4. Recommendations [P1] - Risk estimates and safety constraints.
5. 4G/5G operational comparison [P1] - Existing evidence workflow; can run in parallel with 3-4.
6. Impact validation [P1] - All operating modes; begin baseline measurements early.
7. Demo polish [P2] - Working core system.

MINIMUM VIABLE PROTOTYPE
- Actual YOLO inference on camera frames, with object tracking and zone-based obstruction detection.
- Trained model predicting potential disruption, tested on held-out scenarios.
- Explainable recommendations with mandatory human approval.
- Event-triggered evidence upload and measurable 4G/5G differences.
- Matched scenario comparisons showing whether the system improves outcomes.

DEFER UNTIL CORE IS VALIDATED
Reinforcement-learning control; autonomous rerouting; LLM-based safety decisions; extra camera locations; complex multi-agent coordination; real CCTV integration; production infrastructure; advanced model complexity.

FINAL SUCCESS QUESTIONS
1. Can AI accurately observe traffic conditions?
2. Can it predict developing incidents with useful lead time?
3. Can the system recommend an appropriate intervention?
4. Does faster evidence delivery improve operational response?
5. Does the full system measurably improve simulated traffic outcomes?

IMMEDIATE NEXT STEPS
1. Build reproducible baseline modes and metric logging.
2. Verify YOLO uses camera frames, not simulator incident flags.
3. Collect training data and build a simple prediction benchmark.
4. Connect predictions to safe, human-approved recommendations.
5. Compare against reactive monitoring and assess 5G's operational value.
6. Polish the judge-facing demonstration.

KEY DECISION
Do not invest heavily in predictive modeling until baseline measurements are trustworthy and AI observations are separated from simulation ground truth. Build evidence of impact before adding features.
