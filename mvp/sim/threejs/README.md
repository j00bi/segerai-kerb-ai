# threejs/ — kerb scene viewer (prototype-style)

Single-file three.js view of the KL Sentral kerb scene: muted road ribbons,
zone overlays, station block, live vehicle feed, prototype-style HUD.
No grid, no OBJ — one coordinate space for ribbons/zones/vehicles.

| file | what |
|---|---|
| `viewer.html` | the viewer (serve from the `mvp/` root, not this dir) |
| `scene.json` | kerb-chain ribbons exported from the FULL net by `../export_scene.py` |
| `vehicles.json` | live feed written by `../runner.py --viz` every tick |
| `network.json` / `network.obj` | legacy lite-net export (kept for the arterial map, NOT used by viewer.html — lite net drops the kerb chain, nearest edge is 170 m away) |

Serve:

```bash
cd ~/projects/ainxt-urban-mobility/mvp
python3 -m http.server 8093          # 8087 may be taken by another agent
# open http://127.0.0.1:8093/sim/threejs/viewer.html
```

Drive it live:

```bash
docker run --rm -u 1000:1000 -v ~/projects/ainxt-urban-mobility/mvp:/work sumo:bookworm \
  python3 sim/runner.py --end 450 --demand 8 --inject stall@60 --unblock 300 \
          --dilate 10 --viz --out runs/live.jsonl
```

Rebuild ribbons after changing the net:

```bash
docker run --rm -u 1000:1000 -v ~/projects/ainxt-urban-mobility/mvp:/work -w /work/sim \
  sumo:bookworm python3 export_scene.py klsentral.net.xml threejs/scene.json
```
