import sys
import traci

sys.path.insert(0, "/work")
INJ_ROUTE = ["754190230#0", "754190230#1", "778097553", "436312099"]
traci.start(["sumo", "-c", "sim/klsentral.sumocfg", "--begin", "0",
             "--no-step-log", "--no-warnings"])
traci.route.add("inj_route", INJ_ROUTE)
stopped = False
while traci.simulation.getTime() < 220:
    traci.simulationStep()
    ts = traci.simulation.getTime()
    if ts >= 60 and not stopped:
        if "stall1" not in traci.vehicle.getIDList():
            traci.vehicle.add("stall1", "inj_route")
            print(f"t={ts:.0f} added stall1")
        elif traci.vehicle.getRoadID("stall1") == "754190230#1":
            traci.vehicle.setStop("stall1", "754190230#1", 45, 2, 10**6)
            stopped = True
            print(f"t={ts:.0f} stop set")
    if "stall1" in traci.vehicle.getIDList() and ts >= 120:
        x, y = traci.vehicle.getPosition("stall1")
        print(f"t={ts:.0f} road={traci.vehicle.getRoadID('stall1')} "
              f"lane={traci.vehicle.getLaneID('stall1')} pos=({x:.1f},{y:.1f}) "
              f"speed={traci.vehicle.getSpeed('stall1'):.2f}")
        if ts > 180:
            break
traci.close()
