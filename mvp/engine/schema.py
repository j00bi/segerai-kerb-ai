"""Event/Zone/Incident contracts — one schema for sim and CCTV (plan §6).

Everything downstream consumes these shapes; the camera adapter and the SUMO
runner are interchangeable because they both emit Events.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["car", "motorcycle", "bus", "truck", "pedestrian"]


@dataclass(slots=True)
class Event:
    ts: float            # SIM seconds, never wall clock
    object_id: str
    kind: Kind
    x: float
    y: float
    speed: float         # m/s
    heading: float       # degrees
    lane_id: str
    zone_id: str = ""
    confidence: float = 1.0
    src: str = "sumo"    # sumo | cctv | clip

    def ok(self) -> bool:
        return (0.0 <= self.confidence <= 1.0
                and self.speed >= 0.0
                and self.kind in ("car", "motorcycle", "bus", "truck", "pedestrian"))


@dataclass
class Zone:
    id: str
    kind: Literal["lane", "queue", "crossing", "bay"]
    poly: list[tuple[float, float]]   # identical polygon code in sim AND CCTV
    dwell_s: float = 60.0
    min_conf: float = 0.35

    def contains(self, x: float, y: float) -> bool:
        n = len(self.poly)
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = self.poly[i]
            xj, yj = self.poly[j]
            if ((yi > y) != (yj > y)) and \
               (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
                inside = not inside
            j = i
        return inside


@dataclass
class Incident:
    id: int
    zones: list[str]
    root_cause: str | None = None
    state: str = "detected"          # detected|verified|responding|cleared
    urgency: str = "low"
    t0: float = 0.0
    timeline: list[dict] = field(default_factory=list)   # [{ts, event, actor}]
    forecast: dict | None = None
    evidence: list[str] = field(default_factory=list)

    def log(self, ts: float, event: str, actor: str = "engine") -> None:
        self.timeline.append({"ts": round(ts, 1), "event": event, "actor": actor})
