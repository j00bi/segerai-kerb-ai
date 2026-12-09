#!/usr/bin/env bash
# Build the KL Sentral kerb scene from OpenStreetMap.
# Runs inside the sumo:bookworm docker image (see ../Dockerfile.sumo).
set -euo pipefail
cd "$(dirname "$0")"

BBOX="101.682,3.129,101.692,3.140"   # west,south,east,north (KL Sentral)
NET=klsentral.net.xml

# 1) OSM extract (direct API; osmGet.py is broken upstream UA-wise)
[ -f klsentral.osm ] || curl -sS --max-time 120 -H 'User-Agent: sumo-scene/1.0' \
  "https://www.openstreetmap.org/api/0.6/map?bbox=${BBOX}" -o klsentral.osm

# 2) Network: no --junctions.join (it fragments this area)
docker run --rm -u 1000:1000 -v "$PWD":/work sumo:bookworm netconvert \
  --osm-files /work/klsentral.osm --output-file /work/$NET \
  --geometry.remove --roundabouts.guess --ramps.guess \
  --tls.guess-signals --tls.discard-simple \
  --sidewalks.guess --sidewalks.guess.from-permissions --crossings.guess

# 3) Vehicle trips -> validated routes
docker run --rm -u 1000:1000 -v "$PWD":/work sumo:bookworm bash -c "
  python3 /usr/share/sumo/tools/randomTrips.py -n /work/$NET \
    -o /work/trips.rou.xml --period 3 --begin 0 --end 900 \
    --min-distance 50 --vclass passenger &&
  duarouter -n /work/$NET -r /work/trips.rou.xml \
    -o /work/trips.fixed.rou.xml --repair --remove-loops --ignore-errors"

# 4) Smoke test
docker run --rm -u 1000:1000 -v "$PWD":/work sumo:bookworm bash -c \
  "cd /work && sumo -c klsentral.sumocfg 2>&1 | tail -2"
echo "scene ready: $NET + trips.fixed.rou.xml"
