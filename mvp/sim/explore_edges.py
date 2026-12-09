"""List passenger-permitted edges near a lat/lon point, to pick kerb zones."""
import sys
import sumolib

net = sumolib.net.readNet(sys.argv[1], withInternalConnections=False)
lon, lat, radius = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
x, y = net.convertLonLat2XY(lon, lat)
print(f"point ({lat},{lon}) -> net XY ({x:.1f},{y:.1f})")

hits = []
for e in net.getEdges():
    try:
        lanes = e.getLanes()
    except Exception:
        continue
    if not any(l.allows("passenger") for l in lanes):
        continue
    # min distance from point to edge shape
    dmin = 1e9
    for l in lanes:
        for (sx, sy), (tx, ty) in zip(l.getShape()[:-1], l.getShape()[1:]):
            # point-segment distance
            vx, vy = tx - sx, ty - sy
            wx, wy = x - sx, y - sy
            c = max(0.0, min(1.0, (wx * vx + wy * vy) / (vx * vx + vy * vy + 1e-9)))
            px, py = sx + c * vx, sy + c * vy
            dmin = min(dmin, ((x - px) ** 2 + (y - py) ** 2) ** 0.5)
    if dmin <= radius:
        hits.append((dmin, e.getID(), e.getName() or "", len(lanes), e.getLength()))

hits.sort()
for d, eid, name, nl, ln in hits[:25]:
    print(f"{d:7.1f}m  {eid:<28} {nl}L {ln:6.0f}m  {name}")
