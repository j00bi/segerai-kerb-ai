"""Export a SUMO net.xml to three.js-friendly files.

  python3 export_threejs.py net.net.xml out_dir [--width-scale 1.0]

Writes:
  network.json  nodes + edge centerlines (metres, SUMO cartesian, y = north)
  network.obj   flat road ribbons at y=0 (drop straight into OBJLoader)
  network.meta.json  counts + bounds

Runs inside the sumo:bookworm image (needs sumolib):
  docker run --rm -v $PWD:/work -w /work sumo:bookworm python3 export_threejs.py ...
"""
from __future__ import annotations

import json
import math
import os
import sys

import sumolib

SKIP_FUNCS = {"internal", "crossing", "walkingarea"}


def main() -> None:
    net_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "threejs"
    width_scale = 1.0
    for i, a in enumerate(sys.argv):
        if a == "--width-scale":
            width_scale = float(sys.argv[i + 1])
    os.makedirs(out_dir, exist_ok=True)

    net = sumolib.net.readNet(net_path, withInternal=False)

    nodes: dict[str, dict] = {}
    edges: list[dict] = []
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    for e in net.getEdges():
        if e.getFunction() in SKIP_FUNCS:
            continue
        shape = [tuple(p[:2]) for p in e.getShape()]
        if len(shape) < 2:
            continue
        f, t = e.getFromNode().getID(), e.getToNode().getID()
        for nid, node in ((f, e.getFromNode()), (t, e.getToNode())):
            nodes.setdefault(nid, {"id": nid,
                                   "x": round(node.getCoord()[0], 2),
                                   "y": round(node.getCoord()[1], 2)})

        widths = [ln.getWidth() for ln in e.getLanes()] or [3.2]
        width = sum(widths) * width_scale
        edges.append({
            "id": e.getID(), "from": f, "to": t,
            "lanes": len(e.getLanes()),
            "speed": round(e.getSpeed(), 1),
            "width": round(width, 2),
            "length": round(e.getLength(), 1),
            "points": [[round(x, 2), round(y, 2)] for x, y in shape],
        })

        # ---- ribbon geometry (flat quads, y = 0) ----
        half = max(width, 1.5) / 2.0
        ring = []
        for i, (x, y) in enumerate(shape):
            if i == 0:
                nx, ny = shape[1][0] - x, shape[1][1] - y
            elif i == len(shape) - 1:
                nx, ny = x - shape[-2][0], y - shape[-2][1]
            else:
                ax, ay = x - shape[i - 1][0], y - shape[i - 1][1]
                bx, by = shape[i + 1][0] - x, shape[i + 1][1] - y
                nx, ny = ax + bx, ay + by
            ln = math.hypot(nx, ny) or 1.0
            nx, ny = -ny / ln, nx / ln            # left normal
            ring.append((x + nx * half, y + ny * half, x - nx * half, y - ny * half))
        base = len(verts)
        for lx, ly, rx, ry in ring:
            verts.append((lx, 0.0, -ly))          # three.js: y-up, north = -z
            verts.append((rx, 0.0, -ry))
        for i in range(len(ring) - 1):
            a, b = base + 2 * i, base + 2 * (i + 1)
            faces.append((a, a + 1, b + 1, b))    # CCW when viewed from +Y

    xs = [v[0] for v in verts] or [0.0]
    zs = [v[2] for v in verts] or [0.0]
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2

    with open(os.path.join(out_dir, "network.json"), "w") as fh:
        json.dump({"nodes": list(nodes.values()), "edges": edges}, fh, separators=(",", ":"))

    obj = os.path.join(out_dir, "network.obj")
    with open(obj, "w") as fh:
        fh.write("# KL traffic network - flat road ribbons, metres, y-up\n")
        fh.write("o roads\n")
        for x, y, z in verts:
            fh.write(f"v {x - cx:.2f} {y:.2f} {z - cz:.2f}\n")
        for quad in faces:
            fh.write("f " + " ".join(str(i + 1) for i in quad) + "\n")

    meta = {
        "source": os.path.basename(net_path),
        "edges": len(edges), "nodes": len(nodes),
        "vertices": len(verts), "quads": len(faces),
        "bounds_m": {"dx": round(max(xs) - min(xs), 1), "dz": round(max(zs) - min(zs), 1)},
        "centre_offset": [round(cx, 2), round(cz, 2)],
        "units": "metres, y-up, north = -z",
    }
    with open(os.path.join(out_dir, "network.meta.json"), "w") as fh:
        json.dump(meta, fh, indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
