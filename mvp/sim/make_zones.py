"""Derive zone polygons from SUMO lane shapes, write ../config/zones.json.

Kerb chain at KL Sentral (left-hand traffic: curb lane = highest lane index):
  queue_approach : 754190230#0      (28 m, all lanes)
  kerb_bay       : 754190230#1      (59 m, curb lane) — the no-waiting zone
  bay_mouth      : junction mouth between #1 and 778097553
  bus_bay        : 778097553        (first 40 m, curb lane)
  crossing       : manual strip across the carriageway at the bay mouth
"""
import json
import sys

import sumolib

NET = sys.argv[1] if len(sys.argv) > 1 else "klsentral.net.xml"
OUT = sys.argv[2] if len(sys.argv) > 2 else "../config/zones.json"

net = sumolib.net.readNet(NET, withInternalConnections=False)


def buffered(shape, width):
    """Crude polyline -> polygon buffer (width metres total)."""
    hw = width / 2.0
    left, right = [], []
    for (x1, y1), (x2, y2) in zip(shape[:-1], shape[1:]):
        dx, dy = x2 - x1, y2 - y1
        ln = (dx * dx + dy * dy) ** 0.5 or 1e-9
        nx, ny = -dy / ln * hw, dx / ln * hw   # left normal
        left.append((x1 + nx, y1 + ny))
        right.append((x1 - nx, y1 - ny))
        if (x2, y2) == shape[-1]:
            left.append((x2 + nx, y2 + ny))
            right.append((x2 - nx, y2 - ny))
    return left + right[::-1]


def lane_poly(edge_id, lane_idx=None, width=3.2):
    e = net.getEdge(edge_id)
    lanes = [l for l in e.getLanes() if l.allows("passenger")]
    if lane_idx is not None:
        lanes = [lanes[lane_idx]]
    main = max(lanes, key=lambda l: l.getLength()).getShape()
    w = width * (len(lanes) if lane_idx is None else 1)
    return [list(map(lambda v: round(v, 2), p)) for p in buffered(main, w + 5.0)]


zones = {
    "queue_approach": {
        "kind": "queue", "dwell_s": 60,
        "poly": lane_poly("754190230#0", None, width=9.6),
    },
    "kerb_bay": {
        "kind": "bay", "dwell_s": 120,
        "poly": lane_poly("754190230#1", 2, width=3.6),
    },
    "bus_bay": {
        "kind": "bay", "dwell_s": 90,
        "poly": lane_poly("778097553", 1, width=3.6),
    },
    # bay mouth + crossing are manual strips across the junction mouth
    "bay_mouth": {
        "kind": "lane", "dwell_s": 30,
        "poly": buffered([(1606.0, 1656.0), (1618.0, 1664.0)], 5.0),
    },
    "crossing": {
        "kind": "crossing", "dwell_s": 0,
        "poly": buffered([(1594.0, 1654.0), (1612.0, 1663.0)], 8.0),
    },
}

out = {"zones": [{"id": zid, **{k: v for k, v in z.items()}}
                 for zid, z in zones.items()]}
with open(OUT, "w") as f:
    json.dump(out, f, indent=2)
print(f"wrote {OUT}")
