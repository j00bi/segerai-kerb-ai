"""Dump shape + connectivity info for chosen edges."""
import sys
import sumolib

net = sumolib.net.readNet(sys.argv[1], withInternalConnections=False)
ids = sys.argv[2:]
for eid in ids:
    e = net.getEdge(eid)
    lanes = [l for l in e.getLanes() if l.allows("passenger")]
    try:
        succ = sorted(set(t.getID() for t in e.getOutgoing() if t.getID() != eid))
    except Exception:
        succ = []
    print(f"== {eid}  len={e.getLength():.0f}m  lanes={len(lanes)}  prio={e.getPriority()}")
    print(f"   from={e.getFromNode().getID()}  to={e.getToNode().getID()}")
    print(f"   successors: {succ}")
    sh = e.getShape()
    print(f"   shape: {[(round(x,1), round(y,1)) for x, y in sh]}")
