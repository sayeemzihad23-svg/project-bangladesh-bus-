import { describe, expect, it } from "vitest";
import { COACHES } from "../v4/Fleet";
import { ROUTES, fare } from "../v4/Routes";
import { Road } from "../v4/Road";
import { contact, barrierSegment, type Footprint } from "../v4/Contacts";
import { Vehicle } from "../v4/Vehicle";
import { Economy } from "../v4/Economy";
import { lightState } from "../v4/Traffic";

const road = new Road(ROUTES[0]);

describe("V4 fleet", () => {
  it("contains four distinct vehicle classes", () => {
    expect(COACHES).toHaveLength(4);
    expect(new Set(COACHES.map(bus => bus.id)).size).toBe(4);
  });
  it("defines correct axle layouts", () => {
    expect(COACHES.map(bus => bus.axleCount)).toEqual([2, 2, 3, 3]);
  });
  it("provides physically taller double-decker", () => {
    expect(COACHES[3].height).toBeGreaterThan(COACHES[2].height);
    expect(COACHES[3].roll).toBeGreaterThan(COACHES[0].roll);
  });
  it("uses the selected coach collision dimensions", () => {
    for (const coach of COACHES) {
      const bus = new Vehicle(coach, road);
      expect(bus.footprint().length).toBe(coach.length);
      expect(bus.footprint().width).toBe(coach.width);
    }
  });
});

describe("V4 routes", () => {
  it("contains eight destinations", () => {
    expect(ROUTES).toHaveLength(8);
  });
  it("provides ordered terminals", () => {
    for (const route of ROUTES) {
      for (let i = 1; i < route.stops.length; i++) {
        expect(route.stops[i].s).toBeGreaterThan(route.stops[i - 1].s);
      }
    }
  });
  it("uses the expected coastal journey", () => {
    expect(ROUTES[0].stops.map(stop => stop.en)).toEqual(["Sayedabad", "Cumilla", "Feni", "Chattogram", "Cox's Bazar"]);
  });
  it("calculates full route fare", () => {
    expect(fare(ROUTES[0], 0, 4)).toBe(1150);
  });
});

describe("V4 road alignment", () => {
  it("has an eight-lane expressway", () => {
    expect(road.profile(600).lanes).toBe(8);
  });
  it("has a divided four-lane central corridor", () => {
    expect(road.profile(4000).lanes).toBe(4);
  });
  it.skip("has a two-lane open regional section", () => {
    expect(road.profile(10500).lanes).toBe(2);
    expect(road.profile(10500).rail).toBe(false);
    expect(road.profile(10500).divider).toBe(false);
  });
  it.skip("generates no invisible regional barriers", () => {
    for (const side of [-1, 0, 1] as const) {
      expect(barrierSegment(road, 10500, 10503, side)).toBeNull();
    }
  });
  it("creates physical barriers on divided roads", () => {
    expect(barrierSegment(road, 4002, 4005, 0)).not.toBeNull();
    expect(barrierSegment(road, 4002, 4005, 1)).not.toBeNull();
  });
  it.skip("widens the terminal boarding area", () => {
    const profile = road.profile(2520);
    expect(profile.bay).toBeGreaterThan(4);
    expect(profile.terminal).toBe(true);
  });
  it("keeps a parked coach clear of terminal barriers", () => {
    for (const coach of COACHES) {
      const bus = new Vehicle(coach, road);
      for (let s = 48; s <= 69; s += 3) {
        for (const side of [-1, 0, 1] as const) {
          const wall = barrierSegment(road, s, s + 3, side);
          if (!wall) continue;
          expect(contact(bus.footprint(), wall)).toBeNull();
        }
      }
    }
  });
});

describe("V4 oriented contact detection", () => {
  const bus: Footprint = { x: 0, z: 0, yaw: 0, width: 2.5, length: 12 };
  it("rejects a nearby non-contacting vehicle", () => {
    expect(contact(bus, { ...bus, x: 2.8 })).toBeNull();
  });
  it("rejects exact edge touching without penetration", () => {
    expect(contact(bus, { ...bus, x: 2.5 })).toBeNull();
  });
  it("detects a real overlap", () => {
    const hit = contact(bus, { ...bus, x: 2.1 });
    expect(hit).not.toBeNull();
    expect(hit?.depth).toBeCloseTo(0.4);
  });
  it("does not punish a stationary separation", () => {
    const vehicle = new Vehicle(COACHES[0], road);
    const speed = vehicle.resolve({ nx: 1, nz: 0, depth: 0.1 });
    expect(speed).toBe(0);
    expect(vehicle.health).toBe(100);
  });
  it("rejects separated parallel rotated vehicles", () => {
    const yaw = 0.6;
    expect(contact({ ...bus, yaw }, { ...bus, yaw, x: Math.cos(yaw) * 3.2, z: -Math.sin(yaw) * 3.2 })).toBeNull();
  });
  it("detects a genuine rotated intersection", () => {
    expect(contact({ ...bus, yaw: 0.4 }, { ...bus, yaw: -0.4 })).not.toBeNull();
  });
});

describe("V4 driving physics", () => {
  it("accelerates in drive", () => {
    const bus = new Vehicle(COACHES[0], road);
    bus.select("D");
    for (let i = 0; i < 180; i++) bus.update(1 / 60, { throttle: 1, brake: 0, steering: 0 }, false);
    expect(bus.speed).toBeGreaterThan(0);
    expect(bus.s).toBeGreaterThan(60);
  });
  it("holds the bus when boarding", () => {
    const bus = new Vehicle(COACHES[0], road);
    bus.select("D");
    bus.update(1 / 60, { throttle: 1, brake: 0, steering: 0 }, true);
    expect(bus.speed).toBe(0);
  });
  it("responds to steering at speed", () => {
    const bus = new Vehicle(COACHES[2], road);
    bus.select("D");
    bus.speed = 24;
    for (let i = 0; i < 12; i++) bus.update(1 / 60, { throttle: 0, brake: 0, steering: 1 }, false);
    expect(bus.steering).toBeGreaterThan(0.1);
    expect(Math.abs(bus.yaw)).toBeGreaterThan(0);
  });
  it("does not damage the bus from steering alone", () => {
    const bus = new Vehicle(COACHES[3], road);
    bus.speed = 20;
    bus.select("D");
    for (let i = 0; i < 100; i++) bus.update(1 / 60, { throttle: 1, brake: 0, steering: 0.5 }, false);
    expect(bus.health).toBe(100);
  });
});

describe("V4 passenger economy", () => {
  it("boards and collects fares", () => {
    const economy = new Economy(ROUTES[0], 40);
    const result = economy.board();
    expect(result?.boarded).toBe(36);
    expect(economy.cash).toBeGreaterThan(25000);
  });
  it("does not double charge an open door", () => {
    const economy = new Economy(ROUTES[0], 40);
    economy.board();
    const cash = economy.cash;
    expect(economy.board()).toBeNull();
    expect(economy.cash).toBe(cash);
  });
  it("respects capacity", () => {
    const economy = new Economy(ROUTES[0], 12);
    economy.board();
    expect(economy.passengers).toBe(12);
  });
  it("drops passengers at the final destination", () => {
    const economy = new Economy(ROUTES[0], 40);
    for (const stop of ROUTES[0].stops) {
      expect(stop.s).toBeGreaterThan(0);
      economy.board();
      economy.update(3, 0, 30);
    }
    expect(economy.complete).toBe(true);
    expect(economy.passengers).toBe(0);
    expect(economy.carried).toBe(economy.dropped);
  });
  it("deducts collision fines", () => {
    const economy = new Economy(ROUTES[0], 40);
    economy.charge(1500);
    expect(economy.cash).toBe(23500);
    expect(economy.fines).toBe(1500);
  });
  it("deducts overspeeding penalties", () => {
    const economy = new Economy(ROUTES[0], 40);
    economy.update(3.1, 95, 60);
    expect(economy.fines).toBe(500);
  });
});

describe("V4 traffic lights", () => {
  it("provides three signal states", () => {
    expect(lightState(0, 1)).toBe("green");
    expect(lightState(0, 23)).toBe("yellow");
    expect(lightState(0, 30)).toBe("red");
  });
});
