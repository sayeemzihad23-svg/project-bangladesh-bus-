import { BUS } from "./BusConfig";

export interface FleetSpec {
  id: string;
  en: string;
  bn: string;
  length: number;
  width: number;
  height: number;
  wheelbase: number;
  capacity: number;
  massKg: number;
  engineTorqueNm: number;
  maxSpeedKmh: number;
  brakeForce: number;
  fuelCapacity: number;
  suspension: number;
  rollSensitivity: number;
  axles: number;
  bodyColor: number;
  stripeColor: number;
  roofColor: number;
}

export const FLEET: readonly FleetSpec[] = [
  {
    id: "classic",
    en: "Classic Hino-style • 40 seats",
    bn: "ক্লাসিক কোচ • ৪০ আসন",
    length: 12,
    width: 2.5,
    height: 3.65,
    wheelbase: 6.1,
    capacity: 40,
    massKg: 13500,
    engineTorqueNm: 1450,
    maxSpeedKmh: 110,
    brakeForce: 81000,
    fuelCapacity: 240,
    suspension: 1,
    rollSensitivity: 1,
    axles: 2,
    bodyColor: 0x08775b,
    stripeColor: 0xf1c76b,
    roofColor: 0xeee8d8
  },
  {
    id: "multi",
    en: "AC Multi-Axle • 52 seats",
    bn: "এসি মাল্টি-এক্সেল • ৫২ আসন",
    length: 14.5,
    width: 2.55,
    height: 3.85,
    wheelbase: 7.05,
    capacity: 52,
    massKg: 16800,
    engineTorqueNm: 1950,
    maxSpeedKmh: 125,
    brakeForce: 107000,
    fuelCapacity: 350,
    suspension: 0.65,
    rollSensitivity: 0.85,
    axles: 3,
    bodyColor: 0x174d88,
    stripeColor: 0x62c8d2,
    roofColor: 0xd7dedf
  },
  {
    id: "sleeper",
    en: "Luxury Double-Decker • 64 seats",
    bn: "লাক্সারি ডাবল ডেকার • ৬৪ আসন",
    length: 14,
    width: 2.55,
    height: 4.45,
    wheelbase: 6.85,
    capacity: 64,
    massKg: 18500,
    engineTorqueNm: 1850,
    maxSpeedKmh: 105,
    brakeForce: 106000,
    fuelCapacity: 380,
    suspension: 0.82,
    rollSensitivity: 1.4,
    axles: 3,
    bodyColor: 0x83263a,
    stripeColor: 0xe6bd73,
    roofColor: 0xf2dfb9
  }
];

export function getFleet(id: string): FleetSpec {
  return FLEET.find(bus => bus.id === id) ?? FLEET[0];
}

export function fleetPowertrain(bus: FleetSpec) {
  return {
    ...BUS,
    length: bus.length,
    width: bus.width,
    height: bus.height,
    massKg: bus.massKg,
    wheelbase: bus.wheelbase,
    engineTorqueNm: bus.engineTorqueNm,
    maxSpeed: bus.maxSpeedKmh / 3.6,
    brakeForce: bus.brakeForce,
    frontalArea: bus.width * bus.height * 0.91,
    fuelCapacity: bus.fuelCapacity,
    passengerCapacity: bus.capacity
  };
}
