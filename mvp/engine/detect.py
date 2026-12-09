"""Per-zone, per-tick signal extraction (plan §7.2).

Consumes Events, maintains per-object dwell history, emits the signal dict
that verify/link stages consume. Threshold-free: it only measures.
"""
from __future__ import annotations

from engine.schema import Event, Zone

STOP_SPEED = 0.3   # m/s — below this a vehicle counts as stopped
PED_SPEED = 0.2    # m/s — below this a pedestrian counts as waiting
QUEUE_CAR_M = 4.5  # metres of queue per stopped vehicle


def dwell_of(oid: str, stopped_since: dict, ts: float, speed: float) -> float:
    """Continuous stopped time for oid; resets when it moves."""
    if speed < STOP_SPEED:
        if stopped_since.get(oid) is None:
            stopped_since[oid] = ts
        return ts - stopped_since[oid]
    stopped_since[oid] = None
    return 0.0


def detect(events: list[Event], zones: list[Zone], stopped_since: dict) -> dict:
    sig = {}
    for z in zones:
        inside = [e for e in events
                  if e.confidence >= z.min_conf and z.contains(e.x, e.y)]
        stopped = [e for e in inside
                   if e.kind != "pedestrian" and e.speed < STOP_SPEED]
        dwell = 0.0
        for e in stopped:
            dwell = max(dwell, dwell_of(e.object_id, stopped_since, e.ts, e.speed))
        sig[z.id] = {
            "n": len(inside),
            "dwell": round(dwell, 1),
            "stopped_ids": {e.object_id for e in stopped},
            "queue_m": round(len(stopped) * QUEUE_CAR_M, 1) if z.kind in ("queue", "lane") else 0.0,
            "ped_waiting": sum(1 for e in inside
                               if e.kind == "pedestrian" and e.speed < PED_SPEED),
            "cross_occ": sum(1 for e in inside
                             if e.kind != "pedestrian") if z.kind == "crossing" else 0,
        }
    # keep dwell bookkeeping for moving objects too (they reset the timer)
    for e in events:
        if e.speed >= STOP_SPEED and e.object_id in stopped_since:
            stopped_since[e.object_id] = None
    return sig
