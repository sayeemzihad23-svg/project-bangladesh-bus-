import { describe, expect, it } from "vitest";
import {
  roadPoint,
  roadHeight,
  roadBank,
  START_S,
  OUTER_LANE,
  DIVIDER_EDGE,
  GUARD_EDGE,
} from "../roads/HighwayMath";
import { signalColor } from "../roads/TrafficSignals";
import {
  vehicleBox,
  overlap,
  CollisionSystem,
} from "../vehicles/CollisionSystem";
import { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { RaceManager } from "../routing/RaceManager";

describe("V2 highway geometry", () => {
  it("creates a curved road", () => {
    const start = roadPoint(0);
    const middle = roadPoint(150);
    expect(Math.abs(middle.x - start.x)).toBeGreaterThan(1);
  });

  it("maintains continuous longitudinal movement", () => {
    const a = roadPoint(555);
    const b = roadPoint(556);
    expect(a.distanceTo(b)).toBeGreaterThan(0.95);
    expect(a.distanceTo(b)).toBeLessThan(1.1);
  });

  it("keeps road bank limited", () => {
    for (let i = 0; i < 3200; i += 5) {
      expect(Math.abs(roadBank(i))).toBeLessThanOrEqual(0.055);
    }
  });

  it("raises bridge geometry", () => {
    expect(roadHeight(810)).toBeGreaterThan(roadHeight(665));
  });
});

describe("V2 traffic signals", () => {
  it("supports all three signal states", () => {
    expect(signalColor(0, 1)).toBe("green");
    expect(signalColor(0, 18)).toBe("yellow");
    expect(signalColor(0, 27)).toBe("red");
  });
});

describe("V2 collision system", () => {
  it("detects intersecting vehicle boxes", () => {
    const bus = vehicleBox(50, 6.5, 12, 2.5);
    const car = vehicleBox(55, 6.5, 4, 1.8);
    expect(overlap(bus, car)).toBe(true);
  });

  it("does not collide across separated lanes", () => {
    const bus = vehicleBox(50, 6.5, 12, 2.5);
    const car = vehicleBox(50, 2.3, 4, 1.8);
    expect(overlap(bus, car)).toBe(false);
  });

  it("expands lateral bounds during turns", () => {
    const straight = vehicleBox(50, 6, 12, 2.5);
    const angled = vehicleBox(50, 6, 12, 2.5, 0.3);
    expect(angled.halfWidth).toBeGreaterThan(straight.halfWidth);
  });

  it("contains player inside guardrails", () => {
    const player = new HighwayDynamics();
    const system = new CollisionSystem();
    player.u = 15;
    player.speed = 18;
    system.update(1 / 60, player, []);
    expect(player.u).toBeLessThan(GUARD_EDGE);
  });

  it("contains player outside the divider", () => {
    const player = new HighwayDynamics();
    const system = new CollisionSystem();
    player.u = -5;
    system.update(1 / 60, player, []);
    expect(player.u).toBeGreaterThan(DIVIDER_EDGE);
  });

  it("damages and stalls the bus on hard impact", () => {
    const player = new HighwayDynamics();
    player.impact(21, 1, -1);
    expect(player.health).toBeLessThan(100);
    expect(player.stall).toBeGreaterThan(0);
  });

  it("repairs the bus on reset", () => {
    const player = new HighwayDynamics();
    player.impact(30, 1, -1);
    player.reset();
    expect(player.health).toBe(100);
    expect(player.s).toBe(START_S);
    expect(player.u).toBe(OUTER_LANE);
  });
});

describe("V2 vehicle dynamics", () => {
  it("moves along the highway in drive", () => {
    const player = new HighwayDynamics();
    player.select("D");
    for (let i = 0; i < 120; i++) {
      player.highwayStep(1 / 60, { throttle: 1, brake: 0, steering: 0 });
    }
    expect(player.s).toBeGreaterThan(START_S);
    expect(player.speed).toBeGreaterThan(0);
  });
});

describe("V2 race management", () => {
  it("finishes at the end of the route", () => {
    const player = new HighwayDynamics();
    const race = new RaceManager();
    race.reset("race");
    player.s = 3065;
    race.update(1 / 60, player, []);
    expect(race.finished).toBe(true);
  });

  it("penalizes red light violations", () => {
    const race = new RaceManager();
    race.reset("race");
    race.score = 500;
    race.redLight();
    expect(race.score).toBe(350);
  });
});
