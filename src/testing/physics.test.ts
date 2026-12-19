import { describe, expect, it } from "vitest";
import { VehiclePhysics } from "../physics/VehiclePhysics";
import { BUS } from "../vehicles/BusConfig";

const drive = { throttle: 1, brake: 0, steering: 0 };
const brake = { throttle: 0, brake: 1, steering: 0 };

function simulate(bus: VehiclePhysics, seconds: number, input = drive) {
  for (let i = 0; i < seconds * 60; i++) bus.update(1 / 60, input);
}

describe("PH-120 vehicle dynamics", () => {
  it("does not accelerate in park", () => {
    const bus = new VehiclePhysics();
    simulate(bus, 3);
    expect(bus.speed).toBe(0);
  });
  it("accelerates in drive", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 5);
    expect(bus.speed).toBeGreaterThan(0);
    expect(bus.z).toBeGreaterThan(-90);
  });
  it("moves backward in reverse", () => {
    const bus = new VehiclePhysics();
    bus.select("R");
    simulate(bus, 4);
    expect(bus.speed).toBeLessThan(0);
  });
  it("rejects reverse while moving forward", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 5);
    expect(bus.select("R")).toBe(false);
    expect(bus.selector).toBe("D");
  });
  it("brakes without reversing", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 7);
    simulate(bus, 10, brake);
    expect(bus.speed).toBe(0);
  });
  it("consumes fuel", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 20);
    expect(bus.fuel).toBeLessThan(BUS.fuelCapacity);
  });
  it("limits maximum speed", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 120);
    expect(bus.speed).toBeLessThanOrEqual(BUS.maxSpeed);
  });
  it("automatically changes gear", () => {
    const bus = new VehiclePhysics();
    bus.select("D");
    simulate(bus, 30);
    expect(bus.forwardGear).toBeGreaterThan(1);
  });
});
