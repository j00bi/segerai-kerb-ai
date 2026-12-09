"""TraCI runner (plan §8): dilation, event emission, injection hooks.

Runs INSIDE the sumo:bookworm image:
  docker run --rm -u 1000:1000 -v $(pwd)/..:/work sumo:bookworm \
      python3 sim/runner.py --inject stall@60 --unblock@300 --end 400

Emits Events (schema) per tick -> detect -> threshold incident state machine
(the GBM verifier replaces the thresholds later; interface stays the same).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time

import traci

sys.path.insert(0, "/work")
from engine.schema import Event, Zone, Incident
from engine.detect import detect

KIND_MAP = {"passenger": "car", "bus": "bus", "motorcycle": "motorcycle",
            "truck": "truck", "pedestrian": "pedestrian"}

# injection route: approach -> kerb bay -> bus bay -> out
INJ_ROUTE = ["754190230#0", "754190230#1", "778097553", "436312099"]
BAY_EDGE = "754190230#1"
CURB_LANE = 2          # left-hand traffic: curb = leftmost lane index
QUEUE_HIGH_M = 40.0    # ~9 stopped cars in the approach zone
VERIFY_TICKS = 3
CLEAR_TICKS = 3


def load_zones(path):
    with open(path) as f:
        raw = json.load(f)["zones"]
    return [Zone(id=z["id"], kind=z["kind"],
                 poly=[tuple(p) for p in z["poly"]],
                 dwell_s=z.get("dwell_s", 60.0)) for z in raw]


def emit_events(ts):
    events = []
    for vid in traci.vehicle.getIDList():
        try:
            x, y = traci.vehicle.getPosition(vid)
            events.append(Event(
                ts=ts, object_id=vid,
                kind=KIND_MAP.get(traci.vehicle.getVehicleClass(vid), "car"),
                x=x, y=y,
                speed=traci.vehicle.getSpeed(vid),
                heading=traci.vehicle.getAngle(vid),
                lane_id=traci.vehicle.getLaneID(vid),
                src="sumo"))
        except traci.TraCIException:
            continue
    return events


def spawn(vid):
    traci.vehicle.add(vid, "inj_route")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sumocfg", default="sim/klsentral.sumocfg")
    ap.add_argument("--zones", default="config/zones.json")
    ap.add_argument("--end", type=int, default=400)
    ap.add_argument("--dilate", type=float, default=0,
                    help="sim seconds per wall second (0 = max speed)")
    ap.add_argument("--inject", default="", help="stall@T")
    ap.add_argument("--decoy", default="", help="dropoffs@T")
    ap.add_argument("--unblock", default="", help="T")
    ap.add_argument("--out", default="runs/latest.jsonl")
    ap.add_argument("--demand", type=float, default=0,
                    help="spawn a through car on the kerb chain every N sim seconds")
    ap.add_argument("--viz", action="store_true",
                    help="write sim/threejs/vehicles.json each tick for the viewer")
    args = ap.parse_args()

    zones = load_zones(args.zones)
    zones_by_id = {z.id: z for z in zones}
    dwell_limit = zones_by_id["kerb_bay"].dwell_s

    inject_at = int(args.inject.split("@")[1]) if args.inject else None
    decoy_at = int(args.decoy.split("@")[1]) if args.decoy else None
    unblock_at = float(args.unblock) if args.unblock else None

    traci.start(["sumo", "-c", args.sumocfg, "--begin", "0",
                 "--no-step-log", "--no-warnings"])
    traci.route.add("inj_route", INJ_ROUTE)

    stopped_since = {}
    inc = None
    verify_streak = clear_streak = 0
    injected = decoyed = unblocked = False
    decoy_ids = []
    n_thru = 0
    next_demand = 0
    rand = random.Random(7)
    t0 = time.time()

    out = open(args.out, "w")
    print(f"runner: end={args.end} dilate={args.dilate} "
          f"inject={args.inject or '-'} decoy={args.decoy or '-'} unblock={args.unblock or '-'}")

    while traci.simulation.getTime() < args.end:
        traci.simulationStep()
        ts = traci.simulation.getTime()

        # ---- background demand on the kerb chain ----
        if args.demand and ts >= next_demand:
            traci.vehicle.add(f"thru{n_thru}", "inj_route")
            n_thru += 1
            next_demand += args.demand

        # ---- injection hooks ----
        if inject_at is not None and ts >= inject_at and not injected:
            spawn("stall1")
            injected = True
            print(f"t={ts:.0f} injected stall1")
        if decoy_at is not None and ts >= decoy_at and not decoyed:
            for i in range(5):
                did = f"decoy{i}"
                spawn(did)
                decoy_ids.append((did, rand.uniform(3, 6)))
            decoyed = True
            print(f"t={ts:.0f} injected 5 decoy drop-offs")
        # stall vehicle reaches bay -> hard stop
        if injected:
            try:
                if traci.vehicle.getRoadID("stall1") == BAY_EDGE:
                    traci.vehicle.setStop("stall1", BAY_EDGE, 45, CURB_LANE, 10**6)
                    injected = "stopped"
            except traci.TraCIException:
                pass
        if decoyed is True:
            remaining = []
            for did, dur in decoy_ids:
                try:
                    if traci.vehicle.getRoadID(did) == BAY_EDGE:
                        traci.vehicle.setStop(did, BAY_EDGE, rand.uniform(10, 50),
                                              CURB_LANE, dur)
                    else:
                        remaining.append((did, dur))
                except traci.TraCIException:
                    pass
            decoy_ids = remaining
            if not remaining:
                decoyed = "done"
        if unblock_at is not None and ts >= unblock_at and not unblocked:
            try:
                traci.vehicle.resume("stall1")
                print(f"t={ts:.0f} stall1 resumed (unblock)")
            except traci.TraCIException:
                pass
            unblocked = True

        # ---- events -> detect ----
        events = emit_events(ts)
        sig = detect(events, zones, stopped_since)
        for zid, s in sig.items():
            s["stopped_ids"] = sorted(s["stopped_ids"])

        kerb_lost = sig["kerb_bay"]["dwell"] >= dwell_limit
        queue_high = sig["queue_approach"]["queue_m"] >= QUEUE_HIGH_M

        # ---- incident state machine (threshold placeholder for GBM) ----
        if inc is None and (kerb_lost or queue_high):
            verify_streak += 1
            if verify_streak >= VERIFY_TICKS:
                inc = Incident(id=1, zones=["kerb_bay", "queue_approach"], t0=ts)
                inc.root_cause = ("long waiter in kerb_bay" if kerb_lost
                                  else "queue build-up in approach")
                inc.state = "verified"
                inc.urgency = "high" if kerb_lost else "medium"
                inc.log(ts, f"raised: {inc.root_cause}")
                print(f"t={ts:.0f} INCIDENT #{inc.id} {inc.root_cause} "
                      f"(dwell={sig['kerb_bay']['dwell']:.0f}s queue={sig['queue_approach']['queue_m']:.0f}m)")
        elif inc is not None:
            if kerb_lost or queue_high:
                clear_streak = 0
                if inc.state == "verified":
                    inc.state = "responding"
            else:
                clear_streak += 1
                if clear_streak >= CLEAR_TICKS:
                    inc.state = "cleared"
                    inc.log(ts, f"cleared after {ts - inc.t0:.0f}s")
                    print(f"t={ts:.0f} INCIDENT #{inc.id} cleared "
                          f"({ts - inc.t0:.0f}s sim)")
                    inc = None
                    clear_streak = 0
        else:
            verify_streak = 0

        row = {"ts": round(ts, 1), "sig": sig,
               "incident": None if inc is None else
               {"id": inc.id, "state": inc.state, "urgency": inc.urgency}}
        out.write(json.dumps(row) + "\n")

        if args.viz:
            feed = {
                "ts": round(ts, 1),
                "kerb_dwell": sig["kerb_bay"]["dwell"],
                "queue_m": sig["queue_approach"]["queue_m"],
                "incident": row["incident"],
                "vehicles": [
                    {"id": e.object_id, "kind": e.kind, "x": e.x, "y": e.y,
                     "speed": e.speed, "heading": e.heading}
                    for e in events],
            }
            with open("sim/threejs/vehicles.json", "w") as vf:
                json.dump(feed, vf)

        if args.dilate:
            delay = 1.0 / args.dilate - (time.time() - t0 - ts / args.dilate)
            if delay > 0:
                time.sleep(delay)

    out.close()
    traci.close()
    print(f"done in {time.time() - t0:.1f}s wall. log: {args.out}")


if __name__ == "__main__":
    main()
