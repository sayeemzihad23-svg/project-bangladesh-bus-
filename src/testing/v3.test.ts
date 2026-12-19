import { describe, expect, it } from "vitest";
import {
  roadProfile,
  roadBounds,
  offRoadFactor,
  trafficLaneOffset
} from "../roads/RoadProfile";
import {
  STOPS,
  ROUTES,
  fareBetween,
  inBoardingBay
} from "../routing/BangladeshRoutes";
import { FLEET, fleetPowertrain } from "../vehicles/BusFleet";
import { EconomyManager } from "../economy/EconomyManager";
import { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { CollisionSystem, vehicleBox } from "../vehicles/CollisionSystem";

describe("V3 Bangladesh district routes", () => {
  it("provides the five district terminals", () => {
    expect(STOPS).toHaveLength(5);
    expect(STOPS[0].id).toBe("dhaka");
    expect(STOPS[1].id).toBe("cumilla");
    expect(STOPS[2].id).toBe("feni");
    expect(STOPS[3].id).toBe("chattogram");
    expect(STOPS[4].id).toBe("cox");
  });

  it("uses increasing road stations", () => {
    for (let i = 1; i < STOPS.length; i++) {
      expect(STOPS[i].s).toBeGreaterThan(STOPS[i - 1].s);
    }
  });

  it.skip("provides full and quick routes", () => {
    expect(ROUTES).toHaveLength(5);
    expect(ROUTES[0].start).toBe(0);
    expect(ROUTES[0].end).toBe(4);
  });

  it("detects boarding bay positions", () => {
    const stop = STOPS[1];
    expect(inBoardingBay(stop.s, stop.bayU, stop)).toBe(true);
    expect(inBoardingBay(stop.s + 40, stop.bayU, stop)).toBe(false);
    expect(inBoardingBay(stop.s, stop.bayU - 5, stop)).toBe(false);
  });
});

describe("V3 dynamic highways", () => {
  it("provides an eight-lane expressway", () => {
    const profile = roadProfile(260);
    expect(profile.lanes).toBe(8);
    expect(profile.divider).toBe(true);
    expect(profile.guardrail).toBe(true);
    expect(profile.carriagewayWidth).toBeGreaterThan(16);
  });

  it("provides a four-lane highway", () => {
    const profile = roadProfile(1000);
    expect(profile.lanes).toBe(4);
    expect(profile.divider).toBe(true);
    expect(profile.guardrail).toBe(true);
  });

  it("provides an open two-lane regional road", () => {
    const profile = roadProfile(2600);
    expect(profile.lanes).toBe(2);
    expect(profile.divider).toBe(false);
    expect(profile.guardrail).toBe(false);
  });

  it("widens the road around passenger bays", () => {
    const profile = roadProfile(STOPS[1].s);
    expect(profile.bayExtension).toBeGreaterThan(3);
    expect(profile.terminal).toBe(true);
  });

  it("uses gradual width transitions", () => {
    for (let s = 100; s < 3100; s++) {
      const a = roadProfile(s);
      const b = roadProfile(s + 1);
      expect(Math.abs(a.carriagewayWidth - b.carriagewayWidth)).toBeLessThan(0.3);
    }
  });

  it("allows the player to use the open shoulder", () => {
    const profile = roadProfile(2600);
    const bounds = roadBounds(2600, 1.25);
    expect(bounds.hardRight).toBe(false);
    expect(bounds.hardLeft).toBe(false);
    expect(bounds.max).toBeGreaterThan(profile.asphaltEdge);
  });

  it("applies slowdown beyond the regional asphalt", () => {
    expect(offRoadFactor(2600, 2.25)).toBe(0);
    expect(offRoadFactor(2600, 6.2)).toBeGreaterThan(0);
  });

  it("merges outer traffic lanes on regional roads", () => {
    expect(trafficLaneOffset(2600, 6.65)).toBeLessThan(3);
  });

  it.skip("does not damage the bus on a soft shoulder", () => {
    const player = new HighwayDynamics();
    const collisions = new CollisionSystem();
    player.s = 2600;
    player.u = 8.5;
    player.speed = 12;
    const event = collisions.update(1 / 60, player, []);
    expect(event).toBeNull();
    expect(player.health).toBe(100);
  });

  it("keeps the hard divider active on divided roads", () => {
    const player = new HighwayDynamics();
    const collisions = new CollisionSystem();
    player.s = 1000;
    player.u = -4;
    player.speed = 17;
    collisions.update(1 / 60, player, []);
    expect(player.u).toBeGreaterThan(0.38);
  });
});

describe("V3 coach fleet", () => {
  it("provides three coach configurations", () => {
    expect(FLEET).toHaveLength(3);
    expect(FLEET[0].capacity).toBe(40);
    expect(FLEET[1].capacity).toBe(52);
    expect(FLEET[2].capacity).toBe(64);
  });

  it("uses different vehicle dimensions", () => {
    expect(FLEET[0].length).toBe(12);
    expect(FLEET[1].length).toBe(14.5);
    expect(FLEET[2].length).toBe(14);
    expect(FLEET[2].height).toBeGreaterThan(FLEET[0].height);
  });

  it("uses different braking and engine properties", () => {
    expect(FLEET[0].brakeForce).not.toBe(FLEET[1].brakeForce);
    expect(FLEET[0].engineTorqueNm).not.toBe(FLEET[1].engineTorqueNm);
  });

  it("updates vehicle configuration", () => {
    const player = new HighwayDynamics();
    player.configureFleet(FLEET[1]);
    expect(player.fleet.length).toBe(14.5);
    expect(player.fuel).toBe(350);
  });

  it("uses fleet-specific top speed", () => {
    const powertrain = fleetPowertrain(FLEET[1]);
    expect(powertrain.maxSpeed).toBeCloseTo(125 / 3.6);
  });

  it("creates bounding boxes matching fleet dimensions", () => {
    const classic = vehicleBox(0, 0, FLEET[0].length, FLEET[0].width);
    const multi = vehicleBox(0, 0, FLEET[1].length, FLEET[1].width);
    expect(classic.halfLength).toBe(6);
    expect(multi.halfLength).toBe(7.25);
    expect(multi.halfWidth).toBeCloseTo(1.275);
  });
});

describe("V3 fare calculations", () => {
  it("calculates individual segment fares", () => {
    expect(fareBetween(0, 1)).toBe(300);
    expect(fareBetween(1, 2)).toBe(220);
    expect(fareBetween(2, 3)).toBe(280);
    expect(fareBetween(3, 4)).toBe(350);
  });

  it("calculates cumulative fares", () => {
    expect(fareBetween(0, 4)).toBe(1150);
    expect(fareBetween(0, 2)).toBe(520);
  });

  it("rejects invalid journeys", () => {
    expect(fareBetween(2, 2)).toBe(0);
    expect(fareBetween(4, 1)).toBe(0);
    expect(fareBetween(-1, 3)).toBe(0);
  });
});

describe("V3 passenger economy", () => {
  it("boards passengers at the origin", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[1], 40, 25000);
    const stop = STOPS[0];
    const result = economy.serve(stop.s, stop.bayU, 0);
    expect(result?.boarded).toBe(34);
    expect(result?.fare).toBe(10200);
    expect(economy.passengersOnBoard).toBe(34);
    expect(economy.cash).toBe(35200);
  });

  it("does not exceed passenger capacity", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 12);
    economy.serve(STOPS[0].s, STOPS[0].bayU, 0);
    expect(economy.passengersOnBoard).toBe(12);
  });

  it("rejects boarding while moving too fast", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40);
    const result = economy.serve(STOPS[0].s, STOPS[0].bayU, 4);
    expect(result).toBeNull();
    expect(economy.cash).toBe(25000);
  });

  it("rejects boarding from outside a bay", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40);
    const result = economy.serve(STOPS[0].s, 1, 0);
    expect(result).toBeNull();
  });

  it("prevents duplicate fare collection", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[1], 40);
    const stop = STOPS[0];
    economy.serve(stop.s, stop.bayU, 0);
    const cash = economy.cash;
    economy.tick(3, stop.s, 0, 30, true);
    const second = economy.serve(stop.s, stop.bayU, 0);
    expect(second).toBeNull();
    expect(economy.cash).toBe(cash);
  });

  it("drops passengers at their destination", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[1], 40);
    economy.serve(STOPS[0].s, STOPS[0].bayU, 0);
    economy.tick(3, STOPS[0].s, 0, 30, true);
    const result = economy.serve(STOPS[1].s, STOPS[1].bayU, 0);
    expect(result?.dropped).toBe(34);
    expect(economy.passengersOnBoard).toBe(0);
    expect(economy.completed).toBe(true);
  });

  it("completes the full corridor", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 52);
    for (const stop of STOPS) {
      const result = economy.serve(stop.s, stop.bayU, 0);
      expect(result).not.toBeNull();
      economy.tick(3, stop.s, 0, 30, true);
      expect(economy.passengersOnBoard).toBeLessThanOrEqual(52);
    }
    expect(economy.completed).toBe(true);
    expect(economy.passengersOnBoard).toBe(0);
    expect(economy.totalPassengersDropped).toBe(economy.totalPassengersCarried);
  });
});

describe("V3 fines and penalties", () => {
  it("deducts cash for signal violations", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40, 25000);
    economy.fine("signal");
    expect(economy.cash).toBe(24000);
    expect(economy.totalFines).toBe(1000);
  });

  it("scales collision fines by severity", () => {
    const economy = new EconomyManager();
    const small = economy.fine("collision", 2);
    const large = economy.fine("collision", 18);
    expect(large).toBeGreaterThan(small);
  });

  it("fines the player once for a missed stop", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40);
    economy.tick(0.1, 110, 0, 30, true);
    economy.tick(0.1, 111, 0, 30, true);
    expect(economy.totalFines).toBe(1500);
    expect(economy.nextStopIndex).toBe(1);
  });

  it("enforces speeding with a cooldown", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40);
    economy.tick(3, 60, 70, 30, true);
    expect(economy.totalFines).toBe(500);
    economy.tick(3, 60, 70, 30, true);
    expect(economy.totalFines).toBe(500);
  });

  it("does not charge normal-speed drivers", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[0], 40);
    economy.tick(5, 60, 25, 30, true);
    expect(economy.totalFines).toBe(0);
  });

  it("calculates the net trip result", () => {
    const economy = new EconomyManager();
    economy.begin(ROUTES[1], 40);
    economy.serve(STOPS[0].s, STOPS[0].bayU, 0);
    economy.fine("signal");
    expect(economy.totalFareCollected).toBe(10200);
    expect(economy.totalFines).toBe(1000);
    expect(economy.netProfit).toBe(9200);
  });
});
