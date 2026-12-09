"""Export kerb-scene geometry from the FULL net for the three.js viewer.

The lite net (network.json) was simplified with by-vclass/join filters and
lost the kerb chain entirely (nearest edge is 170 m away). This export uses
klsentral.net.xml — the same net the runner and zones.json use — so ribbons,
zones and vehicle positions all share one coordinate space.
"""
import json
import sys

import sumolib

NET = sys.argv[1] if len(sys.argv) > 1 else "klsentral.net.xml"
OUT = sys.argv[2] if len(sys.argv) > 2 else "threejs/scene.json"
CX, CY, R = 1585.0, 1645.0, 130.0   # kerb centre + scene radius

net = sumolib.net.readNet(NET, withInternalConnections=False)

roads = []
for e in net.getEdges():
    sh = e.getShape()
    if min(((x - CX) ** 2 + (y - CY) ** 2) ** 0.5 for x, y in sh) > R:
        continue
    lanes = [l for l in e.getLanes() if l.allows("passenger")]
    if not lanes:
        continue
    roads.append({
        "width": round(len(lanes) * 3.2 + 0.6, 2),
        "points": [[round(x, 2), round(y, 2)] for x, y in sh],
    })

with open(OUT, "w") as f:
    json.dump({"roads": roads, "kerb_center": [CX, CY]}, f)
print(f"wrote {OUT}: {len(roads)} roads within {R} m of ({CX},{CY})")
