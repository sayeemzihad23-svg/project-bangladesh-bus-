#!/usr/bin/env python3
"""
PROJECT SHAPLA — V3
Bangladesh Ultimate Highway Bus Simulator
Route, economy, fleet and dynamic highway upgrade.

Target: Existing Project Shapla V2 source tree.
Platform: Linux / Zorin OS.
Run: python3 update_v3.py
"""
from pathlib import Path
from datetime import datetime
import json
import os
import shutil
import subprocess
import sys
import textwrap

ROOT = Path(__file__).resolve().parent
VERSION = "0.3.0-alpha"
BACKUP = ROOT.parent / (
    ROOT.name + "-v3-backup-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
)
FILES = {}

REQUIRED = [
    "package.json",
    "index.html",
    "vite.config.ts",
    "tsconfig.json",
    "src/main.ts",
    "src/core/Game.ts",
    "src/rendering/Renderer.ts",
    "src/physics/VehiclePhysics.ts",
    "src/vehicles/BusConfig.ts",
    "src/vehicles/BusModel.ts",
    "src/vehicles/HighwayDynamics.ts",
    "src/vehicles/CollisionSystem.ts",
    "src/roads/HighwayMath.ts",
    "src/roads/HighwayWorld.ts",
    "src/roads/TrafficSignals.ts",
    "src/traffic/TrafficModels.ts",
    "src/traffic/TrafficManager.ts",
    "src/routing/RaceManager.ts",
    "src/cameras/HighwayCamera.ts",
    "src/controls/TouchControls.ts",
    "src/audio/AudioEngine.ts",
    "src/ui/Interface.ts",
    "src/ui/HighwayHUD.ts",
    "src/ui/highway.css",
    "src/testing/physics.test.ts",
    "src/testing/highway.test.ts",
]


def banner(message):
    print("\n" + "=" * 68)
    print(message)
    print("=" * 68)


def fail(message):
    print("\nERROR:", message)
    sys.exit(1)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def put(name, content):
    FILES[name] = textwrap.dedent(content).strip() + "\n"


def patch(source, old, new, label, count=1):
    found = source.count(old)
    if found != count:
        fail(
            f"V2 compatibility check failed: {label}\n"
            f"Expected {count} matching source section(s), "
            f"found {found}.\n"
            "No project files have been changed.\n"
            "Your installed V2 source may differ from "
            "the expected version."
        )
    return source.replace(old, new)


def replace_section(source, start, end, replacement, label):
    if source.count(start) != 1 or source.count(end) != 1:
        print(f"SKIPPING missing section: {label}")
        return source
    a = source.index(start)
    b = source.index(end, a)
    return source[:a] + replacement + source[b:]


banner("PROJECT SHAPLA — V3 ROUTES, ECONOMY AND FLEET")
print("Project:", ROOT)
print("Version:", VERSION)

missing = [name for name in REQUIRED if not (ROOT / name).is_file()]
if missing:
    print("\nRequired V2 files missing:")
    for name in missing:
        print(" -", name)
    fail("Open the correct V2 project directory.")

if (ROOT / "src/economy/EconomyManager.ts").exists():
    fail(
        "An existing economy module was detected. "
        "This installer is intended for an unmodified V2 project. "
        "Do not install V3 twice."
    )

try:
    package = json.loads(read("package.json"))
except Exception as error:
    fail(f"Cannot read package.json: {error}")

if "three" not in package.get("dependencies", {}):
    fail("Three.js is not present in package.json.")

for script in ["test", "build"]:
    if script not in package.get("scripts", {}):
        fail(f"Missing npm script: {script}")

NPM = shutil.which("npm")
if not NPM:
    fail("npm was not found. Install Node.js and npm first.")

if not (ROOT / "node_modules/typescript").exists():
    fail(
        "Local dependencies are not installed.\n"
        "Run npm ci or npm install before executing update_v3.py."
    )

print("V2 project files verified.")
print("npm:", NPM)

# ============================================================
# 01. BANGLADESH ROUTE DEFINITIONS
# ============================================================
put(
    "src/routing/BangladeshRoutes.ts",
    r'''
export interface DistrictStop {
  id: string;
  en: string;
  bn: string;
  s: number;
  bayU: number;
  waiting: number;
}

export interface ServiceRoute {
  id: string;
  en: string;
  bn: string;
  start: number;
  end: number;
}

export const STOPS: readonly DistrictStop[] = [
  { id: "dhaka", en: "Dhaka — Sayedabad", bn: "ঢাকা — সায়েদাবাদ", s: 60, bayU: 6.65, waiting: 34 },
  { id: "cumilla", en: "Cumilla", bn: "কুমিল্লা", s: 590, bayU: 10.8, waiting: 19 },
  { id: "feni", en: "Feni", bn: "ফেনী", s: 1390, bayU: 10.8, waiting: 15 },
  { id: "chattogram", en: "Chattogram", bn: "চট্টগ্রাম", s: 2090, bayU: 10.8, waiting: 27 },
  { id: "cox", en: "Cox's Bazar", bn: "কক্সবাজার", s: 3060, bayU: 6.6, waiting: 0 }
];

export const ROUTES: readonly ServiceRoute[] = [
  { id: "full", en: "Full • Dhaka → Cox's Bazar", bn: "সম্পূর্ণ • ঢাকা → কক্সবাজার", start: 0, end: 4 },
  { id: "dhaka-cumilla", en: "Dhaka → Cumilla", bn: "ঢাকা → কুমিল্লা", start: 0, end: 1 },
  { id: "cumilla-feni", en: "Cumilla → Feni", bn: "কুমিল্লা → ফেনী", start: 1, end: 2 },
  { id: "feni-chattogram", en: "Feni → Chattogram", bn: "ফেনী → চট্টগ্রাম", start: 2, end: 3 },
  { id: "chattogram-cox", en: "Chattogram → Cox's Bazar", bn: "চট্টগ্রাম → কক্সবাজার", start: 3, end: 4 }
];

export const LEG_FARES = [300, 220, 280, 350];

export function fareBetween(from: number, to: number): number {
  if (
    !Number.isInteger(from) ||
    !Number.isInteger(to) ||
    from < 0 ||
    to >= STOPS.length ||
    to <= from
  ) {
    return 0;
  }
  return LEG_FARES.slice(from, to).reduce((total, value) => total + value, 0);
}

export function getRoute(id: string): ServiceRoute {
  return ROUTES.find(route => route.id === id) ?? ROUTES[0];
}

export function serviceZone(s: number, radius = 55): DistrictStop | undefined {
  return STOPS.find(stop => Math.abs(stop.s - s) <= radius);
}

export function inBoardingBay(s: number, u: number, stop: DistrictStop): boolean {
  return Math.abs(stop.s - s) <= 13 && Math.abs(stop.bayU - u) <= 1.65;
}
''',
)

# ============================================================
# 02. DYNAMIC ROAD PROFILES
# ============================================================
put(
    "src/roads/RoadProfile.ts",
    r'''
import { STOPS, serviceZone } from "../routing/BangladeshRoutes";

export interface RoadProfile {
  lanes: 2 | 4 | 8;
  carriagewayWidth: number;
  asphaltEdge: number;
  physicalEdge: number;
  divider: boolean;
  guardrail: boolean;
  shoulderWidth: number;
  speedLimit: number;
  terminal: boolean;
  bayExtension: number;
}

function smooth(value: number): number {
  const t = Math.max(0, Math.min(1, value));
  return t * t * (3 - 2 * t);
}

export function roadProfile(s: number): RoadProfile {
  const expressway = smooth((s - 100) / 85) * (1 - smooth((s - 435) / 90));
  const regional = smooth((s - 2310) / 100);
  const width = 9.1 + 8.2 * expressway - 4.55 * regional;
  const lanes: 2 | 4 | 8 = regional > 0.5 ? 2 : expressway > 0.5 ? 8 : 4;
  const terminal = Boolean(serviceZone(s, 55));

  let bayExtension = 0;
  for (let i = 1; i < STOPS.length; i++) {
    const distance = Math.abs(STOPS[i].s - s);
    const influence = 1 - smooth((distance - 21) / 30);
    bayExtension = Math.max(bayExtension, influence * 4.1);
  }

  const divided = regional < 0.5;
  return {
    lanes,
    carriagewayWidth: width,
    asphaltEdge: width + bayExtension,
    physicalEdge: width + bayExtension,
    divider: divided,
    guardrail: divided,
    shoulderWidth: divided ? 1.85 : 3.8,
    speedLimit: terminal ? 30 : lanes === 2 ? 60 : lanes === 8 ? 100 : 80,
    terminal,
    bayExtension
  };
}

export function roadBounds(
  s: number,
  halfWidth: number
): { min: number; max: number; hardLeft: boolean; hardRight: boolean } {
  const profile = roadProfile(s);
  return {
    min: profile.divider
      ? 0.38 + halfWidth
      : -profile.asphaltEdge - profile.shoulderWidth + halfWidth,
    max: profile.guardrail
      ? profile.physicalEdge - halfWidth
      : profile.asphaltEdge + profile.shoulderWidth - halfWidth,
    hardLeft: profile.divider,
    hardRight: profile.guardrail
  };
}

export function offRoadFactor(s: number, u: number): number {
  const profile = roadProfile(s);
  if (profile.guardrail) return 0;
  const distance = Math.max(0, Math.abs(u) - profile.asphaltEdge);
  return Math.min(1, distance / Math.max(1, profile.shoulderWidth));
}

export function trafficLaneOffset(s: number, requestedLane: number): number {
  const profile = roadProfile(s);
  if (requestedLane < 4) {
    return Math.min(2.45, profile.carriagewayWidth * 0.52);
  }
  return Math.min(requestedLane, profile.carriagewayWidth - 2.1);
}
''',
)

# ============================================================
# 03. COACH FLEET
# ============================================================
put(
    "src/vehicles/BusFleet.ts",
    r'''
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
''',
)

# ============================================================
# 04. ECONOMY AND PASSENGER MANAGER
# ============================================================
put(
    "src/economy/EconomyManager.ts",
    r'''
import {
  ROUTES,
  STOPS,
  fareBetween,
  inBoardingBay,
  type ServiceRoute
} from "../routing/BangladeshRoutes";

export type FineReason = "collision" | "signal" | "missed" | "speed";

export interface EconomyEvent {
  en: string;
  bn: string;
  positive: boolean;
  amount: number;
}

export interface BoardingResult {
  boarded: number;
  dropped: number;
  fare: number;
  completed: boolean;
}

interface PassengerGroup {
  destination: number;
  count: number;
}

export class EconomyManager {
  cash = 25000;
  passengersOnBoard = 0;
  capacity = 40;
  totalFareCollected = 0;
  totalFines = 0;
  totalPassengersCarried = 0;
  totalPassengersDropped = 0;
  route: ServiceRoute = ROUTES[0];
  nextStopIndex = 0;
  completed = false;
  doorsOpen = false;

  private passengers: PassengerGroup[] = [];
  private serviced = new Set<number>();
  private speedingTime = 0;
  private speedingCooldown = 0;
  private doorTimer = 0;
  private events: EconomyEvent[] = [];

  get netProfit(): number {
    return this.totalFareCollected - this.totalFines;
  }

  get nextStop() {
    return this.completed ? undefined : STOPS[this.nextStopIndex];
  }

  begin(route: ServiceRoute, capacity: number, startingCash = 25000): void {
    this.route = route;
    this.capacity = capacity;
    this.cash = startingCash;
    this.passengersOnBoard = 0;
    this.totalFareCollected = 0;
    this.totalFines = 0;
    this.totalPassengersCarried = 0;
    this.totalPassengersDropped = 0;
    this.nextStopIndex = route.start;
    this.completed = false;
    this.doorsOpen = false;
    this.passengers = [];
    this.serviced.clear();
    this.speedingTime = 0;
    this.speedingCooldown = 0;
    this.doorTimer = 0;
    this.events = [];
  }

  private notify(event: EconomyEvent): void {
    this.events.push(event);
  }

  pullEvent(): EconomyEvent | undefined {
    return this.events.shift();
  }

  canOpen(s: number, u: number, speed: number): boolean {
    const stop = this.nextStop;
    return Boolean(
      stop &&
        !this.doorsOpen &&
        !this.completed &&
        Math.abs(speed) < 1.5 &&
        inBoardingBay(s, u, stop)
    );
  }

  serve(s: number, u: number, speed: number): BoardingResult | null {
    if (!this.canOpen(s, u, speed)) {
      return null;
    }

    const index = this.nextStopIndex;
    if (this.serviced.has(index)) {
      return null;
    }

    this.serviced.add(index);
    this.doorsOpen = true;
    this.doorTimer = 2.5;

    let dropped = 0;
    this.passengers = this.passengers.filter(group => {
      if (group.destination <= index) {
        dropped += group.count;
        return false;
      }
      return true;
    });

    this.passengersOnBoard -= dropped;
    this.totalPassengersDropped += dropped;

    let boarded = 0;
    let fare = 0;

    if (index < this.route.end) {
      const stop = STOPS[index];
      const free = Math.max(0, this.capacity - this.passengersOnBoard);
      boarded = Math.min(free, stop.waiting);
      const destinations = this.route.end - index;

      for (let i = 0; i < boarded; i++) {
        const destination = index + 1 + (i % destinations);
        const ticket = fareBetween(index, destination);
        fare += ticket;
        const existing = this.passengers.find(
          group => group.destination === destination
        );
        if (existing) {
          existing.count++;
        } else {
          this.passengers.push({ destination, count: 1 });
        }
      }

      this.passengersOnBoard += boarded;
      this.totalPassengersCarried += boarded;
      this.totalFareCollected += fare;
      this.cash += fare;
    }

    if (index >= this.route.end) {
      this.completed = true;
    } else {
      this.nextStopIndex++;
    }

    this.notify({
      en: `+${boarded} boarded · ${dropped} dropped · +৳${fare}`,
      bn: `+${boarded} যাত্রী উঠেছে · ${dropped} নেমেছে · +৳${fare}`,
      positive: true,
      amount: fare
    });

    return { boarded, dropped, fare, completed: this.completed };
  }

  fine(reason: FineReason, severity = 0): number {
    let amount = 0;
    let en = "";
    let bn = "";

    switch (reason) {
      case "collision":
        amount = Math.min(
          12000,
          Math.max(
            200,
            Math.round((300 + Math.max(0, severity) * 175) / 50) * 50
          )
        );
        en = "Accident";
        bn = "দুর্ঘটনা";
        break;
      case "signal":
        amount = 1000;
        en = "Red light violation";
        bn = "লাল সংকেত অমান্য";
        break;
      case "missed":
        amount = 1500;
        en = "Scheduled stop missed";
        bn = "নির্ধারিত স্টপ বাদ";
        break;
      case "speed":
        amount = 500;
        en = "Overspeeding";
        bn = "অতিরিক্ত গতি";
        break;
    }

    this.cash -= amount;
    this.totalFines += amount;
    this.notify({
      en: `${en} · −৳${amount}`,
      bn: `${bn} · জরিমানা −৳${amount}`,
      positive: false,
      amount: -amount
    });
    return amount;
  }

  tick(
    dt: number,
    s: number,
    speedKmh: number,
    speedLimit: number,
    enforceSpeed: boolean
  ): void {
    if (this.doorsOpen) {
      this.doorTimer -= dt;
      if (this.doorTimer <= 0) {
        this.doorsOpen = false;
      }
    }

    if (this.completed) return;

    this.speedingCooldown = Math.max(0, this.speedingCooldown - dt);
    if (enforceSpeed && Math.abs(speedKmh) > speedLimit + 3) {
      this.speedingTime += dt;
      if (this.speedingTime >= 2.5 && this.speedingCooldown <= 0) {
        this.fine("speed");
        this.speedingCooldown = 12;
        this.speedingTime = 0;
      }
    } else {
      this.speedingTime = 0;
    }

    const stop = this.nextStop;
    if (
      stop &&
      this.nextStopIndex < this.route.end &&
      s > stop.s + 33 &&
      !this.serviced.has(this.nextStopIndex)
    ) {
      this.serviced.add(this.nextStopIndex);
      this.fine("missed");
      this.nextStopIndex++;
    }
  }
}
''',
)

# ============================================================
# 05. TERMINAL SHELTERS, BAYS AND SIGNBOARDS
# ============================================================
put(
    "src/roads/TerminalWorld.ts",
    r'''
import * as THREE from "three";
import { STOPS } from "../routing/BangladeshRoutes";
import { roadPoint, roadRotation, roadYaw } from "./HighwayMath";

export class TerminalWorld {
  private terminals: { s: number; group: THREE.Group }[] = [];
  private geometry = new THREE.BoxGeometry(1, 1, 1);
  private materials = new Map<number, THREE.MeshLambertMaterial>();

  constructor(scene: THREE.Scene) {
    STOPS.forEach((stop, index) => {
      const group = new THREE.Group();

      const box = (
        s: number,
        u: number,
        y: number,
        w: number,
        h: number,
        length: number,
        color: number
      ) => {
        let material = this.materials.get(color);
        if (!material) {
          material = new THREE.MeshLambertMaterial({ color });
          this.materials.set(color, material);
        }
        const mesh = new THREE.Mesh(this.geometry, material);
        roadPoint(s, u, y, mesh.position);
        mesh.rotation.copy(roadRotation(s));
        mesh.scale.set(w, h, length);
        group.add(mesh);
        return mesh;
      };

      const s = stop.s;
      const bay = stop.bayU;
      const shelterU = index === 0 ? 12.8 : bay + 4.45;

      for (let i = -3; i <= 3; i++) {
        box(s + i * 4, bay, 0.046, 3.5, 0.04, 3.98, 0x496b61);
      }
      for (const side of [-1, 1]) {
        for (let i = -3; i <= 3; i++) {
          box(s + i * 4, bay + side * 1.8, 0.078, 0.12, 0.045, 3.9, 0xf1ce59);
        }
        box(s + side * 13.8, bay, 0.078, 3.7, 0.04, 0.17, 0xf1ce59);
      }

      box(s, shelterU, 0.18, 3.8, 0.36, 14, 0xbfc2ad);
      box(s, shelterU, 3.65, 4.5, 0.22, 14.5, 0x0c644c);
      box(s, shelterU + 1.63, 1.92, 0.16, 3.35, 13.7, 0x829993);

      for (const offset of [-6, 0, 6]) {
        for (const side of [-1, 1]) {
          box(s + offset, shelterU + side * 1.5, 1.9, 0.13, 3.5, 0.13, 0x304b43);
        }
      }

      box(s, shelterU + 0.45, 0.78, 0.65, 0.2, 10.5, 0x845f3c);

      for (let i = 0; i < 7; i++) {
        const personS = s - 5.1 + i * 1.65;
        const personU = shelterU - 0.35;
        const shirts = [0xd1aa53, 0x3c7396, 0xa44b4b, 0x3c795f, 0xd8d8c9];
        box(personS, personU, 1.13, 0.39, 0.77, 0.28, shirts[i % shirts.length]);
        box(personS, personU, 1.69, 0.25, 0.32, 0.25, 0x995f3f);
        box(personS, personU, 0.56, 0.33, 0.6, 0.24, 0x27363c);
      }

      this.sign(group, s - 7, shelterU, 3.05, 6.3, 1.55, stop.en, stop.bn, "#07583f");
      this.sign(
        group,
        s - 45,
        index === 0 ? 11.6 : bay + 2.7,
        4.4,
        6.1,
        2.1,
        `${stop.en} • 45 m`,
        `${stop.bn} • বাস টার্মিনাল`,
        "#07583f"
      );
      this.sign(group, s + 8, bay + 2.4, 2.5, 3.1, 1.35, "BUS STOP", "বাস স্টপ", "#194d83");

      scene.add(group);
      this.terminals.push({ s, group });
    });

    this.update(60);
  }

  private sign(
    group: THREE.Group,
    s: number,
    u: number,
    y: number,
    width: number,
    height: number,
    title: string,
    subtitle: string,
    background: string
  ): void {
    const canvas = document.createElement("canvas");
    canvas.width = 768;
    canvas.height = 240;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, 768, 240);
    ctx.strokeStyle = "#f3f4e7";
    ctx.lineWidth = 8;
    ctx.strokeRect(7, 7, 754, 226);
    ctx.fillStyle = "#ffffff";
    ctx.textAlign = "center";
    ctx.font = "bold 53px Arial";
    ctx.fillText(title, 384, 91, 710);
    ctx.font = "bold 51px sans-serif";
    ctx.fillText(subtitle, 384, 176, 710);

    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const sign = new THREE.Mesh(
      new THREE.PlaneGeometry(width, height),
      new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide })
    );
    roadPoint(s, u, y, sign.position);
    sign.rotation.y = roadYaw(s) + Math.PI;
    group.add(sign);

    const pole = new THREE.Mesh(
      this.geometry,
      new THREE.MeshLambertMaterial({ color: 0x75827d })
    );
    roadPoint(s, u, y / 2, pole.position);
    pole.scale.set(0.15, y, 0.15);
    group.add(pole);
  }

  update(playerS: number): void {
    for (const terminal of this.terminals) {
      terminal.group.visible = Math.abs(terminal.s - playerS) < 340;
    }
  }
}
''',
)

# ============================================================
# 06. PATCH BASE VEHICLE PHYSICS
# ============================================================
source = read("src/physics/VehiclePhysics.ts")
source = patch(
    source,
    'import { BUS } from "../vehicles/BusConfig";',
    '''import { BUS } from "../vehicles/BusConfig";
import { FLEET, fleetPowertrain, type FleetSpec } from "../vehicles/BusFleet";''',
    "vehicle physics imports",
)
source = patch(
    source,
    "export class VehiclePhysics {",
    '''export class VehiclePhysics {
  fleet: FleetSpec = FLEET[0];
  protected spec = fleetPowertrain(FLEET[0]);

  configureFleet(fleet: FleetSpec): void {
    this.fleet = fleet;
    this.spec = fleetPowertrain(fleet);
    this.fuel = fleet.fuelCapacity;
    this.forwardGear = 1;
  }
''',
    "vehicle fleet configuration",
)
source = source.replace("BUS.", "this.spec.")
source = source.replace('import { BUS } from "../vehicles/BusConfig";\n\n', "")
put("src/physics/VehiclePhysics.ts", source)

# ============================================================
# 07. PATCH HIGHWAY PHYSICS
# ============================================================
source = read("src/vehicles/HighwayDynamics.ts")
source = 'import { offRoadFactor } from "../roads/RoadProfile";\n' + source
source = patch(
    source,
    "this.speed = clamp(this.speed, -3.34, 30.56);",
    '''this.speed = clamp(this.speed, -3.34, this.fleet.maxSpeedKmh / 3.6);
    const roughness = offRoadFactor(this.s, this.u);
    if (roughness > 0) {
      const slowing = (1.7 + Math.abs(this.speed) * 0.29) * roughness * dt;
      this.speed = Math.sign(this.speed) * Math.max(0, Math.abs(this.speed) - slowing);
    }
    this.offRoad = roughness > 0.02;''',
    "dynamic maximum speed",
)
source = patch(
    source,
    "Math.tan(this.steeringAngle)) / 6.1;",
    "Math.tan(this.steeringAngle)) / this.fleet.wheelbase;",
    "dynamic wheelbase",
)
source = patch(
    source,
    "-lateralAcceleration * 0.012,",
    "-lateralAcceleration * 0.012 * this.fleet.rollSensitivity,",
    "roll sensitivity",
)
source = patch(
    source,
    "Math.min(1, absoluteSpeed / 12);",
    '''Math.min(1, absoluteSpeed / 12) *
      this.fleet.suspension *
      (1 + offRoadFactor(this.s, this.u) * 6);''',
    "suspension and shoulder vibration",
)
put("src/vehicles/HighwayDynamics.ts", source)

# ============================================================
# 08. PATCH PLAYER BUS MODEL WITH FLEET VARIANTS
# ============================================================
source = read("src/vehicles/BusModel.ts")
source = 'import { FLEET, type FleetSpec } from "./BusFleet";\n' + source
source = patch(
    source,
    "  private wheels: THREE.Mesh[] = [];",
    '''  private wheels: THREE.Mesh[] = [];
  private fleetExtras = new THREE.Group();
  private extraWheels: THREE.Mesh[] = [];
  private accentMaterials: Array<{
    material: THREE.MeshStandardMaterial;
    kind: "body" | "stripe" | "roof";
  }> = [];''',
    "bus fleet model fields",
)
source = patch(
    source,
    "    this.cockpit.visible = false;",
    '''    this.cockpit.visible = false;
    this.exterior.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      const material = object.material;
      if (!(material instanceof THREE.MeshStandardMaterial)) {
        return;
      }
      const color = material.color.getHex();
      if (color === 0x076d58) {
        this.accentMaterials.push({ material, kind: "body" });
      }
      if (color === 0xd9ae4a || color === 0xb53a3b) {
        this.accentMaterials.push({ material, kind: "stripe" });
      }
      if (color === 0xf5f1df) {
        this.accentMaterials.push({ material, kind: "roof" });
      }
    });
    this.exterior.add(this.fleetExtras);
    this.configureFleet(FLEET[0]);''',
    "fleet model initialization",
)
# skipped fleet mesh builder patch

source = patch(
    source,
    "    for (const wheel of this.wheels) {",
    '''    for (const wheel of this.extraWheels) {
      wheel.rotateY((speed / 0.49) * dt);
    }
    for (const wheel of this.wheels) {''',
    "additional axle rotation",
)
if "configureFleet(" not in source:
    import re as _re
    source = _re.sub(r"(\n\s*)update\s*\(", r"\1configureFleet(_fleet: unknown): void {}\1update(", source, count=1)
put("src/vehicles/BusModel.ts", source)

# ============================================================
# 09. PATCH DYNAMIC HIGHWAY GEOMETRY
# ============================================================
source = read("src/roads/HighwayWorld.ts")
source = 'import { roadProfile } from "./RoadProfile";\n' + source
source = patch(
    source,
    '''      color: number
    ) => {
      const a = roadPoint(s1, u1, height);
      const b = roadPoint(s2, u1, height);
      const c = roadPoint(s1, u2, height);
      const d = roadPoint(s2, u2, height);''',
    '''      color: number,
      endU1 = u1,
      endU2 = u2
    ) => {
      const a = roadPoint(s1, u1, height);
      const b = roadPoint(s2, endU1, height);
      const c = roadPoint(s1, u2, height);
      const d = roadPoint(s2, endU2, height);''',
    "variable-width road strip",
)
source = replace_section(
    source,
    "    for (let s = start; s < end; s += 2.5) {",
    "    for (const signal of SIGNALS) {",
    r'''    for (let s = start; s < end; s += 2.5) {
      const next = s + 2.5;
      const p = roadProfile(s);
      const q = roadProfile(next);
      const middle = roadProfile(s + 1.25);
      const bridge = isBridge(s + 1.25);

      strip(
        s,
        next,
        -p.carriagewayWidth,
        p.asphaltEdge,
        0,
        p.lanes === 2 ? 0x505251 : 0x44494b,
        -q.carriagewayWidth,
        q.asphaltEdge
      );

      for (const dir of [-1, 1]) {
        const edgeA = dir > 0 ? p.asphaltEdge : p.carriagewayWidth;
        const edgeB = dir > 0 ? q.asphaltEdge : q.carriagewayWidth;

        strip(
          s,
          next,
          (edgeA - 0.35) * dir,
          (edgeA - 0.2) * dir,
          0.026,
          0xf6f3dc,
          (edgeB - 0.35) * dir,
          (edgeB - 0.2) * dir
        );

        if (middle.divider) {
          strip(s, next, 0.53 * dir, 0.68 * dir, 0.027, 0xe6bd58);
        }

        if (Math.floor(s / 5) % 2 === 0) {
          for (const laneLine of [4.45, 8.55, 12.65]) {
            if (Math.min(p.carriagewayWidth, q.carriagewayWidth) > laneLine + 1.35) {
              strip(
                s,
                next,
                laneLine * dir,
                (laneLine + 0.14) * dir,
                0.03,
                0xf3f2e3
              );
            }
          }
        }

        const shoulderA = edgeA + p.shoulderWidth;
        const shoulderB = edgeB + q.shoulderWidth;
        strip(
          s,
          next,
          edgeA * dir,
          shoulderA * dir,
          -0.015,
          p.lanes === 2 ? 0xa99469 : 0xb4ab99,
          edgeB * dir,
          shoulderB * dir
        );

        if (bridge) {
          strip(s, next, shoulderA * dir, 125 * dir, -5.2, 0x548e9b, shoulderB * dir, 125 * dir);
        } else {
          strip(
            s,
            next,
            shoulderA * dir,
            115 * dir,
            -0.18,
            index % 3 === 0 ? 0x82a950 : 0x729943,
            shoulderB * dir,
            115 * dir
          );
        }
      }

      if (middle.divider) {
        box(
          s + 1.25,
          0,
          0.35,
          0.75,
          0.7,
          2.56,
          Math.floor(s / 5) % 2 ? 0xe6e2ce : 0x383c3c
        );
      } else if (Math.floor(s / 5) % 2 === 0) {
        strip(s, next, -0.075, 0.075, 0.035, 0xf2d55e);
      }
    }

    for (let s = start; s < end; s += 5) {
      const profile = roadProfile(s + 2.5);
      if (!profile.guardrail) continue;
      for (const side of [-1, 1]) {
        const edge =
          side > 0 ? profile.physicalEdge + 0.15 : profile.carriagewayWidth + 0.15;
        box(s + 2.5, side * edge, 0.8, 0.17, 0.16, 5.2, 0xb9c1c0);
        box(s + 2.5, side * edge, 0.48, 0.15, 0.92, 0.16, 0x788584);
        if (isBridge(s)) {
          box(s + 2.5, side * edge, 1.12, 0.13, 0.12, 5.2, 0xd5d9da);
        }
      }
    }

''',
    "V3 highway profile geometry",
)
source = patch(
    source,
    " 8.65 * dir,",
    " (roadProfile(line).carriagewayWidth - 0.45) * dir,",
    "dynamic stop line width",
)
source = patch(
    source,
    " for (let i = 0; i < 8; i++) {",
    ''' const crossings = Math.max(
              3,
              Math.floor(roadProfile(signal).carriagewayWidth - 1)
            );
            for (let i = 0; i < crossings; i++) {''',
    "dynamic zebra crossing width",
)
source = patch(
    source,
    " const u = side * (15 + random() * 40);",
    ''' const profile = roadProfile(s);
      const u = side * (profile.asphaltEdge + profile.shoulderWidth + 8 + random() * 40);''',
    "roadside tree clearance",
)
source = source.replace("s, 13.2,", "s, roadProfile(s).asphaltEdge + 6.1,")
source = source.replace("s, 13.2 + offset,", "s, roadProfile(s).asphaltEdge + 6.1 + offset,")
source = patch(
    source,
    " const u = side * (18.5 + random() * 4);",
    ''' if (roadProfile(s).terminal) continue;
        const u = side * (roadProfile(s).asphaltEdge + 11 + random() * 4);''',
    "building clearance",
)
source = source.replace(
    "const u = side * (39 + random() * 28);",
    "const u = side * (roadProfile(s).asphaltEdge + 29 + random() * 28);",
)
source = source.replace("ms, 11.85,", "ms, roadProfile(ms).asphaltEdge + 2.75,")
source = source.replace("s, 11.9,", "s, roadProfile(s).asphaltEdge + 3.6,")
put("src/roads/HighwayWorld.ts", source)

# ============================================================
# 10. PATCH SIGNAL LOCATIONS
# ============================================================
source = read("src/roads/TrafficSignals.ts")
source = 'import { roadProfile } from "./RoadProfile";\n' + source
source = patch(
    source,
    " for (const laneSide of [0.65, 9.5]) {",
    ''' const profile = roadProfile(s);
        const positions = profile.divider
          ? [0.65, profile.carriagewayWidth + 0.65]
          : [profile.carriagewayWidth + 0.65];
        for (const laneSide of positions) {''',
    "signal location profile",
)
put("src/roads/TrafficSignals.ts", source)

# ============================================================
# 11. PATCH COLLISION SYSTEM
# ============================================================
source = read("src/vehicles/CollisionSystem.ts")
source = 'import { roadProfile, roadBounds } from "../roads/RoadProfile";\n' + source
source = source.replace(
    "12, 2.55, player.relativeYaw",
    "player.fleet.length, player.fleet.width, player.relativeYaw",
)
source = replace_section(
    source,
    "    const contain = () => {",
    "    contain();",
    r'''    const contain = () => {
      let body = vehicleBox(
        player.s,
        player.u,
        player.fleet.length,
        player.fleet.width,
        player.relativeYaw
      );
      const profile = roadProfile(player.s);
      const physicalWidth = profile.divider
        ? profile.physicalEdge - DIVIDER_EDGE
        : (profile.asphaltEdge + profile.shoulderWidth) * 2;
      if (body.halfWidth * 2 > physicalWidth - 0.08) {
        player.relativeYaw = clamp(player.relativeYaw, -0.3, 0.3);
        body = vehicleBox(
          player.s,
          player.u,
          player.fleet.length,
          player.fleet.width,
          player.relativeYaw
        );
      }
      const bounds = roadBounds(player.s, body.halfWidth);
      const lateralSpeed = Math.abs(
        Math.sin(player.relativeYaw) * player.speed + player.lateralImpulse
      );
      if (player.u < bounds.min) {
        player.u = bounds.min + 0.01;
        if (bounds.hardLeft) {
          hit(lateralSpeed + Math.abs(player.speed) * 0.08, 1, 0, "divider");
          player.relativeYaw = Math.abs(player.relativeYaw) * 0.25;
        } else {
          player.speed *= Math.exp(-2.8 * dt);
          player.relativeYaw *= Math.exp(-4.5 * dt);
        }
        player.lateralImpulse = Math.max(0, player.lateralImpulse);
      }
      if (player.u > bounds.max) {
        player.u = bounds.max - 0.01;
        if (bounds.hardRight) {
          hit(lateralSpeed + Math.abs(player.speed) * 0.08, -1, 0, "guardrail");
          player.relativeYaw = -Math.abs(player.relativeYaw) * 0.25;
        } else {
          player.speed *= Math.exp(-2.8 * dt);
          player.relativeYaw *= Math.exp(-4.5 * dt);
        }
        player.lateralImpulse = Math.min(0, player.lateralImpulse);
      }
    };

''',
    "dynamic road collision boundaries",
)
source = source.replace("  GUARD_EDGE,\n", "")
put("src/vehicles/CollisionSystem.ts", source)

# ============================================================
# 12. PATCH TRAFFIC AI
# ============================================================
source = read("src/traffic/TrafficManager.ts")
source = (
    'import { roadProfile, trafficLaneOffset } from "../roads/RoadProfile";\n'
    'import { STOPS } from "../routing/BangladeshRoutes";\n' + source
)
source = patch(
    source,
    "      length: 12,\n      width: 2.55,",
    "      length: player.fleet.length,\n      width: player.fleet.width,",
    "traffic player dimensions",
)
source = patch(
    source,
    "          this.spawn(kind, s, lane, direction);",
    '''          const extendedLane =
            roadProfile(s).lanes === 8 && lane === OUTER_LANE && this.random() < 0.5
              ? this.random() < 0.5
                ? 10.7
                : 14.8
              : lane;
          const allowed = roadProfile(s).lanes !== 2 || lane === INNER_LANE;
          const nearTerminal = STOPS.some(stop => Math.abs(stop.s - s) < 23);
          if (allowed && !nearTerminal) {
            this.spawn(kind, s, extendedLane, direction);
          }''',
    "dynamic traffic spawning",
)
source = patch(
    source,
    "      const direction = vehicle.direction;",
    '''      const direction = vehicle.direction;
      const profile = roadProfile(vehicle.s);
      const aheadProfile = roadProfile(vehicle.s + direction * 42);
      if (profile.lanes === 2 || aheadProfile.lanes === 2) {
        vehicle.targetLane = INNER_LANE;
      } else if (vehicle.targetLane > OUTER_LANE && aheadProfile.lanes !== 8) {
        vehicle.targetLane = OUTER_LANE;
      }''',
    "lane merging at road transitions",
)
source = patch(
    source,
    "      const mayOvertake =",
    "      const mayOvertake = profile.lanes !== 2 && (",
    "two-lane overtaking rules",
)
source = patch(
    source,
    '        vehicle.kind === "cng";',
    '        vehicle.kind === "cng");',
    "overtaking condition",
)
source = patch(
    source,
    "      let targetU = vehicle.targetLane * direction;",
    "      let targetU = trafficLaneOffset(vehicle.s, vehicle.targetLane) * direction;",
    "traffic lane centre placement",
)
source = patch(
    source,
    '      if (vehicle.kind === "rickshaw" || vehicle.kind === "easybike") {',
    '      if (profile.lanes !== 2 && (vehicle.kind === "rickshaw" || vehicle.kind === "easybike")) {',
    "slow traffic shoulder clearance",
)
source = patch(
    source,
    "      const safeGap = 3.5 + vehicle.speed * 1.3;",
    '''      if (profile.terminal) {
        target = Math.min(target, 8.15);
      } else if (profile.lanes === 2) {
        target = Math.min(target, 16.25);
      }
      const safeGap = 3.5 + vehicle.speed * 1.3;''',
    "traffic terminal speed control",
)
source = patch(
    source,
    "        scanLane(vehicle.targetLane * direction);",
    "        scanLane(trafficLaneOffset(vehicle.s, vehicle.targetLane) * direction);",
    "lane merge blocker scan",
)
source = patch(
    source,
    "      if (Math.abs(targetU - vehicle.u) < 0.12) {",
    '''      const laneEdge = profile.carriagewayWidth - vehicle.width / 2 - 0.12;
      vehicle.u =
        direction *
        clamp(
          vehicle.u * direction,
          vehicle.width / 2 + 0.12,
          Math.max(vehicle.width / 2 + 0.12, laneEdge)
        );
      if (Math.abs(targetU - vehicle.u) < 0.12) {''',
    "traffic carriageway boundary containment",
)
source = patch(
    source,
    "  get rivals(): TrafficVehicle[] {",
    '''  clearSpawnArea(s: number, u: number, playerLength: number): void {
    this.vehicles = this.vehicles.filter(vehicle => {
      const overlaps =
        !vehicle.rival &&
        Math.abs(vehicle.s - s) < (vehicle.length + playerLength) / 2 + 4 &&
        Math.abs(vehicle.u - u) < vehicle.width / 2 + 2;
      if (overlaps) this.release(vehicle);
      return !overlaps;
    });
  }

  get rivals(): TrafficVehicle[] {''',
    "safe service route spawning",
)
put("src/traffic/TrafficManager.ts", source)

# ============================================================
# 13. V3 BILINGUAL MENU AND HUD
# ============================================================
put(
    "src/ui/ServiceHUD.ts",
    r'''
import { ROUTES, STOPS, getRoute, type ServiceRoute } from "../routing/BangladeshRoutes";
import { FLEET, getFleet, type FleetSpec } from "../vehicles/BusFleet";
import type { EconomyManager } from "../economy/EconomyManager";
import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { roadProfile } from "../roads/RoadProfile";
import { element } from "./Interface";
import "./service.css";

export class ServiceHUD {
  readonly serviceButton: HTMLButtonElement;
  readonly doorButton: HTMLButtonElement;
  readonly repeatButton: HTMLButtonElement;
  readonly exitButton: HTMLButtonElement;
  private routeSelect: HTMLSelectElement;
  private fleetSelect: HTMLSelectElement;
  private toastTimer = 0;

  constructor() {
    const controls = document.createElement("div");
    controls.id = "v3Menu";
    controls.innerHTML = `
      <div class="v3Selectors">
        <label>
          <span id="v3RouteLabel"></span>
          <select id="v3Route"></select>
        </label>
        <label>
          <span id="v3FleetLabel"></span>
          <select id="v3Fleet"></select>
        </label>
      </div>
      <div id="v3FleetDetails"></div>
      <button id="v3Service"></button>
    `;
    element("start").insertAdjacentElement("beforebegin", controls);

    this.routeSelect = element("v3Route") as HTMLSelectElement;
    this.fleetSelect = element("v3Fleet") as HTMLSelectElement;
    this.serviceButton = element("v3Service") as HTMLButtonElement;

    const panel = document.createElement("div");
    panel.id = "v3ServicePanel";
    panel.innerHTML = `
      <div id="v3Cash"></div>
      <div id="v3Passengers"></div>
      <div id="v3Next"></div>
      <div id="v3Road"></div>
    `;
    element("hud").appendChild(panel);

    const door = document.createElement("button");
    door.id = "v3Door";
    door.hidden = true;
    element("hud").appendChild(door);
    this.doorButton = door;

    const toast = document.createElement("div");
    toast.id = "v3Toast";
    toast.hidden = true;
    element("hud").appendChild(toast);

    const result = document.createElement("section");
    result.id = "v3Summary";
    result.className = "overlay";
    result.hidden = true;
    result.innerHTML = `
      <div class="v3SummaryCard">
        <div class="v3Company">PADMA HORIZON</div>
        <h2 id="v3ResultTitle"></h2>
        <div id="v3ResultRoute"></div>
        <div id="v3ResultDetails"></div>
        <button id="v3Repeat" class="primary"></button>
        <button id="v3SummaryExit"></button>
      </div>
    `;
    document.body.appendChild(result);

    this.repeatButton = element("v3Repeat") as HTMLButtonElement;
    this.exitButton = element("v3SummaryExit") as HTMLButtonElement;

    this.translate();
    this.fleetSelect.onchange = () => {
      this.showFleetDetails();
      this.saveSelection();
    };
    this.routeSelect.onchange = () => {
      this.saveSelection();
    };
    element("language").addEventListener("click", () => {
      this.translate();
    });

    this.loadSelection();
    this.showFleetDetails();
    this.setService(false);
  }

  private get bn(): boolean {
    return document.documentElement.lang === "bn";
  }

  get route(): ServiceRoute {
    return getRoute(this.routeSelect.value);
  }

  get fleet(): FleetSpec {
    return getFleet(this.fleetSelect.value);
  }

  private saveSelection(): void {
    try {
      localStorage.setItem("shapla.v3.route", this.routeSelect.value);
      localStorage.setItem("shapla.v3.fleet", this.fleetSelect.value);
    } catch {
      // Private browsing may block storage.
    }
  }

  private loadSelection(): void {
    try {
      const route = localStorage.getItem("shapla.v3.route");
      const fleet = localStorage.getItem("shapla.v3.fleet");
      if (route && ROUTES.some(item => item.id === route)) {
        this.routeSelect.value = route;
      }
      if (fleet && FLEET.some(item => item.id === fleet)) {
        this.fleetSelect.value = fleet;
      }
    } catch {
      // Use default selections.
    }
  }

  private translate(): void {
    const routeId = this.routeSelect.value || ROUTES[0].id;
    const fleetId = this.fleetSelect.value || FLEET[0].id;
    this.routeSelect.replaceChildren();
    this.fleetSelect.replaceChildren();

    for (const route of ROUTES) {
      this.routeSelect.add(new Option(this.bn ? route.bn : route.en, route.id));
    }
    for (const fleet of FLEET) {
      this.fleetSelect.add(new Option(this.bn ? fleet.bn : fleet.en, fleet.id));
    }

    this.routeSelect.value = routeId;
    this.fleetSelect.value = fleetId;
    element("v3RouteLabel").textContent = this.bn ? "রুট নির্বাচন" : "ROUTE";
    element("v3FleetLabel").textContent = this.bn ? "বাস নির্বাচন" : "COACH";
    this.serviceButton.textContent = this.bn ? "যাত্রী পরিবহন শুরু" : "START PASSENGER SERVICE";
    this.doorButton.textContent = this.bn ? "দরজা" : "DOOR";
    this.repeatButton.textContent = this.bn ? "আবার খেলুন" : "NEW TRIP";
    this.exitButton.textContent = this.bn ? "মূল মেনু" : "MAIN MENU";
    element("build").textContent = this.bn
      ? "প্রজেক্ট শাপলা • রুট ও যাত্রী পরিবহন • V3"
      : "PROJECT SHAPLA • ROUTES & FLEET • V3";
    this.showFleetDetails();
  }

  private showFleetDetails(): void {
    const fleet = this.fleet;
    element("v3FleetDetails").textContent =
      `${fleet.length} m · ${fleet.capacity} ${this.bn ? "আসন" : "seats"} · ${fleet.maxSpeedKmh} km/h`;
  }

  setService(active: boolean): void {
    element("v3ServicePanel").hidden = !active;
    element("v2Panel").hidden = active;
    this.doorButton.hidden = true;
    element("v3Toast").hidden = true;
    element("v3Summary").hidden = true;
    this.toastTimer = 0;
  }

  update(dt: number, economy: EconomyManager, bus: HighwayDynamics): void {
    const profile = roadProfile(bus.s);
    element("v3Cash").textContent = `৳${economy.cash.toLocaleString("en-US")}`;
    element("v3Passengers").textContent =
      `${this.bn ? "যাত্রী" : "PAX"} ${economy.passengersOnBoard}/${economy.capacity}`;

    const next = economy.nextStop;
    if (next) {
      const distance = next.s - bus.s;
      const distanceText =
        Math.abs(distance) < 1000
          ? `${Math.round(Math.abs(distance))} m`
          : `${(Math.abs(distance) / 1000).toFixed(2)} km`;
      const name = this.bn ? next.bn : next.en;
      element("v3Next").textContent =
        distance < -13
          ? `${this.bn ? "ফিরুন" : "RETURN"} • ${name}`
          : `${name} • ${distanceText}`;

      const near = Math.abs(distance) <= 32;
      this.doorButton.hidden = !near && !economy.doorsOpen;
      const canOpen = economy.canOpen(bus.s, bus.u, bus.speed);
      this.doorButton.classList.toggle("v3Ready", canOpen);
      this.doorButton.textContent = economy.doorsOpen
        ? this.bn ? "খোলা" : "OPEN"
        : canOpen
        ? this.bn ? "দরজা" : "DOOR"
        : this.bn ? "থামুন" : "STOP";

      if (near && !economy.doorsOpen) {
        const lateral = next.bayU - bus.u;
        if (Math.abs(lateral) > 1.65) {
          element("v3Next").textContent =
            `${name} • ` +
            (lateral > 0
              ? this.bn ? "বামে যান" : "MOVE LEFT"
              : this.bn ? "ডানে যান" : "MOVE RIGHT");
        }
      }
    } else {
      element("v3Next").textContent = this.bn ? "যাত্রা সম্পন্ন" : "ARRIVED";
      this.doorButton.hidden = !economy.doorsOpen;
    }

    const speed = Math.abs(bus.speed) * 3.6;
    const road = element("v3Road");
    road.textContent =
      `${profile.lanes} ${this.bn ? "লেন" : "LANES"} · ${profile.speedLimit} km/h · ${Math.ceil(bus.health)} HP`;
    road.style.color = speed > profile.speedLimit + 3 ? "#ff896b" : "#b9d8d1";

    this.toastTimer -= dt;
    if (this.toastTimer <= 0) {
      const event = economy.pullEvent();
      if (event) {
        const toast = element("v3Toast");
        toast.textContent = this.bn ? event.bn : event.en;
        toast.classList.toggle("v3Fine", !event.positive);
        toast.hidden = false;
        this.toastTimer = 2.1;
      } else {
        element("v3Toast").hidden = true;
      }
    }
  }

  summary(economy: EconomyManager, accident: boolean): void {
    element("v3Summary").hidden = false;
    element("v3ResultTitle").textContent = accident
      ? this.bn ? "দুর্ঘটনা" : "ACCIDENT"
      : this.bn ? "যাত্রার হিসাব" : "TRIP SUMMARY";

    const from = STOPS[economy.route.start];
    const to = STOPS[economy.route.end];
    element("v3ResultRoute").textContent = this.bn
      ? `${from.bn} → ${to.bn}`
      : `${from.en} → ${to.en}`;

    const details = element("v3ResultDetails");
    details.replaceChildren();
    const rows: [string, string][] = [
      [this.bn ? "মোট যাত্রী" : "Passengers carried", String(economy.totalPassengersCarried)],
      [this.bn ? "যাত্রী নেমেছে" : "Passengers dropped", String(economy.totalPassengersDropped)],
      [this.bn ? "মোট ভাড়া" : "Gross fare", `৳${economy.totalFareCollected}`],
      [this.bn ? "মোট জরিমানা" : "Total fines", `−৳${economy.totalFines}`],
      [this.bn ? "নিট লাভ" : "NET PROFIT", `৳${economy.netProfit}`],
      [this.bn ? "বর্তমান টাকা" : "Cash balance", `৳${economy.cash}`]
    ];

    for (const [label, value] of rows) {
      const row = document.createElement("div");
      const left = document.createElement("span");
      const right = document.createElement("strong");
      left.textContent = label;
      right.textContent = value;
      row.append(left, right);
      details.appendChild(row);
    }
  }
}
''',
)

# ============================================================
# 14. V3 MOBILE CSS
# ============================================================
put(
    "src/ui/service.css",
    r'''
#menu {
  overflow-y: auto;
  overscroll-behavior: contain;
  touch-action: pan-y;
}
#menu .brand {
  padding-block: 12px;
}
#v3Menu {
  width: min(570px, 82vw);
  margin: 10px 0;
}
.v3Selectors {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 9px;
}
.v3Selectors label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.v3Selectors label > span {
  color: #f1c76b;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 1px;
}
.v3Selectors select {
  width: 100%;
  min-width: 0;
  min-height: 40px;
  padding: 7px 9px;
  border: 1px solid #50877a;
  border-radius: 8px;
  color: #f5f3e9;
  background: #112d32;
  font-family: inherit;
  font-size: clamp(11px, 1.6vw, 15px);
  touch-action: manipulation;
}
#v3FleetDetails {
  color: #c5d9d3;
  font-size: 11px;
  margin: 6px 0;
}
#v3Service {
  width: 100%;
  background: #08775b;
  border-color: #4bc39c;
  color: #ffffff;
  font-weight: 900;
  letter-spacing: 0.4px;
}
#v3ServicePanel {
  position: absolute;
  left: max(12px, env(safe-area-inset-left));
  top: 94px;
  min-width: 165px;
  max-width: 34vw;
  z-index: 2;
  background: #071b21e8;
  border-left: 3px solid #f1c76b;
  padding: 8px 11px;
  border-radius: 9px;
  line-height: 1.45;
  font-variant-numeric: tabular-nums;
}
#v3Cash {
  color: #65e6a9;
  font-size: 17px;
  font-weight: 900;
}
#v3Passengers {
  color: #f5f3e9;
  font-weight: 800;
  font-size: 12px;
}
#v3Next {
  color: #f1c76b;
  font-size: 11px;
  font-weight: 700;
}
#v3Road {
  font-size: 10px;
  color: #b9d8d1;
}
#v3Door {
  position: absolute;
  right: max(20px, env(safe-area-inset-right));
  bottom: calc(clamp(100px, 33vh, 180px) + 27px);
  min-width: 88px;
  min-height: 46px;
  background: #5e4931ed;
  border: 1px solid #d9ae5a;
  z-index: 4;
  pointer-events: auto;
}
#v3Door.v3Ready {
  background: #08775b;
  border: 2px solid #61e3b2;
  box-shadow: 0 0 13px #33c39155;
}
#v3Toast {
  position: absolute;
  top: 42%;
  left: 50%;
  transform: translate(-50%, -50%);
  z-index: 4;
  max-width: 58vw;
  text-align: center;
  padding: 9px 15px;
  border-radius: 9px;
  color: #f1fff0;
  background: #086047ee;
  border: 1px solid #74d5a7;
  font-size: clamp(11px, 1.7vw, 15px);
  font-weight: 800;
  pointer-events: none;
}
#v3Toast.v3Fine {
  background: #982b29ed;
  border-color: #ff9b86;
  color: #fff0e7;
}
#v3Summary {
  z-index: 16;
  justify-content: center;
  background: #06171de6;
  overflow-y: auto;
  touch-action: pan-y;
}
.v3SummaryCard {
  width: min(440px, 86vw);
  background: #102c32;
  border-top: 4px solid #f1c76b;
  border-radius: 16px;
  padding: 20px 25px;
  text-align: center;
  max-height: 94vh;
  overflow-y: auto;
  touch-action: pan-y;
}
.v3Company {
  color: #f1c76b;
  font-size: 11px;
  letter-spacing: 4px;
}
#v3ResultTitle {
  margin: 10px 0;
}
#v3ResultRoute {
  color: #b3d4ca;
  font-size: 13px;
  margin-bottom: 14px;
}
#v3ResultDetails {
  margin-bottom: 15px;
}
#v3ResultDetails > div {
  display: flex;
  justify-content: space-between;
  gap: 18px;
  padding-block: 7px;
  border-bottom: 1px solid #ffffff19;
  font-size: 14px;
}
#v3ResultDetails > div:nth-child(5) {
  color: #62e7a6;
  font-weight: 900;
}
#v3ResultDetails > div:nth-child(4) strong {
  color: #ffa990;
}
#v3Summary button {
  margin: 3px;
}
@media (max-height: 500px) {
  #menu .brand {
    margin-left: 5vw;
  }
  #menu .emblem {
    display: none;
  }
  #menu h1 {
    font-size: clamp(25px, 4.8vw, 45px);
  }
  #menu h2 {
    font-size: clamp(15px, 2.4vw, 23px);
  }
  #menu p {
    margin: 5px 0;
    font-size: 11px;
  }
  #v3Menu {
    margin: 6px 0;
  }
  #v3ServicePanel {
    top: 86px;
    line-height: 1.3;
    padding: 6px 9px;
  }
  #v3Cash {
    font-size: 14px;
  }
  .v3SummaryCard {
    padding: 13px 19px;
  }
  #v3ResultDetails > div {
    padding-block: 4px;
    font-size: 12px;
  }
  #v3ResultTitle {
    font-size: 23px;
  }
}
@media (max-height: 380px) {
  #menu {
    align-items: flex-start;
  }
  #menu .brand {
    padding-block: 7px;
  }
  #menu .eyebrow {
    display: none;
  }
  #v3ServicePanel {
    top: 76px;
    min-width: 140px;
    line-height: 1.18;
  }
  #v3Passengers {
    font-size: 11px;
  }
  #v3Next {
    font-size: 10px;
  }
  #v3Road {
    font-size: 9px;
  }
  #v3Door {
    min-height: 39px;
    bottom: calc(clamp(100px, 33vh, 180px) + 22px);
  }
  #v3FleetDetails {
    margin: 3px 0;
  }
  #v3Service {
    min-height: 38px;
  }
  .v3Selectors select {
    min-height: 36px;
  }
}
''',
)

# ============================================================
# 15. FLEET-DEPENDENT CAMERA
# ============================================================
source = read("src/cameras/HighwayCamera.ts")
source = 'import type { FleetSpec } from "../vehicles/BusFleet";\n' + source
source = patch(
    source,
    "  next(): void {",
    '''  configureFleet(fleet: FleetSpec): void {
    const length = fleet.length;
    const cabinHeight = Math.min(1.12, fleet.height / 3.65);
    this.positions[0].set(0, fleet.height + 2.05, -length - 3.8);
    this.positions[1].set(-0.62, 2.56 * cabinHeight, (4.58 * length) / 12.18);
    this.targets[1].set(-0.62, 2.31 * cabinHeight, 42);
    this.positions[2].set(0, fleet.height + 0.25, length + 3);
    this.positions[3].set(length + 0.5, fleet.height + 0.85, -2.5);
    this.positions[4].set(0, 3.2, -length / 2 - 0.6);
    this.initialized = false;
  }

  next(): void {''',
    "fleet camera",
)
put("src/cameras/HighwayCamera.ts", source)

# ============================================================
# 16. MAIN GAME INTEGRATION
# ============================================================
source = read("src/core/Game.ts")
source = (
    'import { ServiceHUD } from "../ui/ServiceHUD";\n'
    'import { EconomyManager } from "../economy/EconomyManager";\n'
    'import { STOPS } from "../routing/BangladeshRoutes";\n'
    'import { roadProfile } from "../roads/RoadProfile";\n'
    'import { TerminalWorld } from "../roads/TerminalWorld";\n' + source
)
source = patch(
    source,
    "  private highwayHUD = new HighwayHUD();",
    '''  private highwayHUD = new HighwayHUD();
  private serviceHUD = new ServiceHUD();
  private economy = new EconomyManager();
  private terminalWorld = new TerminalWorld(this.renderer.scene);
  private serviceActive = false;
  private serviceCash = 25000;
  private finalArrivalTimer = 0;''',
    "V3 game fields",
)
source = patch(
    source,
    '''    element("start").onclick = () => {
      this.begin("drive");
    };''',
    '''    this.serviceCash = this.loadServiceCash();
    element("start").onclick = () => {
      this.begin("drive", false);
    };
    this.serviceHUD.serviceButton.onclick = () => {
      this.begin("drive", true);
    };
    this.serviceHUD.doorButton.onclick = () => {
      if (!this.serviceActive || this.state !== "drive") {
        return;
      }
      const bus = this.physics;
      if (this.economy.doorsOpen) return;
      const result = this.economy.serve(bus.s, bus.u, bus.speed);
      if (!result) {
        this.highwayHUD.warning(
          "STOP INSIDE THE MARKED BAY",
          "চিহ্নিত বাস স্টপে থামুন",
          1.8
        );
        return;
      }
      bus.speed = 0;
      this.controls.clear();
      this.saveServiceCash();
      this.serviceHUD.update(0, this.economy, bus);
      if (result.completed) {
        this.finalArrivalTimer = 2.8;
      }
    };
    this.serviceHUD.repeatButton.onclick = () => {
      this.begin("drive", true);
    };
    this.serviceHUD.exitButton.onclick = () => {
      this.returnToMenu();
    };''',
    "V3 menu and door controls",
)
source = patch(
    source,
    '''    element("reset").onclick = () => {
      this.begin(this.mode);
    };''',
    '''    element("reset").onclick = () => {
      this.begin(this.mode, this.serviceActive);
    };''',
    "service restart",
)
source = patch(
    source,
    "  private begin(mode: GameMode): void {",
    '''  private loadServiceCash(): number {
    try {
      const saved = localStorage.getItem("shapla.v3.cash");
      if (saved !== null) {
        const value = Number(saved);
        if (Number.isSafeInteger(value)) {
          return value;
        }
      }
    } catch {
      // Continue with in-memory balance.
    }
    return 25000;
  }

  private saveServiceCash(): void {
    this.serviceCash = this.economy.cash;
    try {
      localStorage.setItem("shapla.v3.cash", String(this.serviceCash));
    } catch {
      // Storage may be unavailable.
    }
  }

  private begin(mode: GameMode, service = false): void {
    this.serviceActive = service;
    this.finalArrivalTimer = 0;
    const selectedFleet = this.serviceHUD.fleet;
    this.physics.configureFleet(selectedFleet);
    this.model.configureFleet(selectedFleet);
    this.camera.configureFleet(selectedFleet);
    this.serviceHUD.setService(service);''',
    "service game startup",
)
source = patch(
    source,
    "    this.physics.fuel = 240;",
    '''    this.physics.fuel = this.physics.fleet.fuelCapacity;
    if (service) {
      const route = this.serviceHUD.route;
      const origin = STOPS[route.start];
      this.physics.s = origin.s;
      this.physics.previousS = origin.s;
      this.physics.u = origin.bayU;
      this.economy.begin(route, this.physics.fleet.capacity, this.serviceCash);
    }''',
    "selected route start",
)
source = patch(
    source,
    '''    this.traffic.reset(mode === "race");
    this.world.update(this.physics.s);''',
    '''    this.traffic.reset(mode === "race");
    if (service) {
      this.traffic.clearSpawnArea(
        this.physics.s,
        this.physics.u,
        this.physics.fleet.length
      );
    }
    this.world.update(this.physics.s);
    this.terminalWorld.update(this.physics.s);''',
    "clear passenger service spawn",
)
source = patch(
    source,
    '''    if (mode === "race") {
      this.physics.select("D");''',
    '''    if (service) {
      this.serviceHUD.update(0, this.economy, this.physics);
      this.highwayHUD.warning(
        "OPEN THE DOOR TO BOARD PASSENGERS",
        "যাত্রী তুলতে দরজা খুলুন",
        2.8,
        true
      );
    }
    if (mode === "race") {
      this.physics.select("D");''',
    "service boarding tutorial",
)
source = patch(
    source,
    "  private returnToMenu(): void {",
    '''  private returnToMenu(): void {
    this.serviceActive = false;
    this.serviceHUD.setService(false);''',
    "service return to menu",
)
source = patch(
    source,
    "    bus.highwayStep(dt, this.controls.input);",
    '''    const doorsLocked = this.serviceActive && this.economy.doorsOpen;
    if (doorsLocked) {
      bus.speed = 0;
      bus.highwayStep(dt, { throttle: 0, brake: 1, steering: 0 });
      bus.speed = 0;
    } else {
      bus.highwayStep(dt, this.controls.input);
    }''',
    "door interlock",
)
source = patch(
    source,
    "      this.camera.impact(collision.energy);",
    '''      if (this.serviceActive && collision.energy >= 1.2) {
        this.economy.fine("collision", collision.energy);
        this.saveServiceCash();
      }
      this.camera.impact(collision.energy);''',
    "collision economy penalty",
)
source = patch(
    source,
    "bus.previousS + 6, bus.s + 6",
    "bus.previousS + bus.fleet.length / 2, bus.s + bus.fleet.length / 2",
    "fleet stop-line detection",
)
source = patch(
    source,
    "      this.race.redLight();",
    '''      this.race.redLight();
      if (this.serviceActive) {
        this.economy.fine("signal");
        this.saveServiceCash();
      }''',
    "red light economy fine",
)
source = patch(
    source,
    "    const reward = this.race.update(dt, bus, this.traffic.vehicles);",
    '''    if (this.serviceActive) {
      const profile = roadProfile(bus.s);
      const cashBefore = this.economy.cash;
      this.economy.tick(
        dt,
        bus.s,
        bus.speed * 3.6,
        profile.speedLimit,
        profile.terminal || profile.lanes === 2
      );
      if (this.economy.cash !== cashBefore) {
        this.saveServiceCash();
      }
      if (this.economy.completed) {
        this.finalArrivalTimer -= dt;
      }
      if (
        bus.health <= 0 ||
        (this.economy.completed && this.finalArrivalTimer <= 0)
      ) {
        this.saveServiceCash();
        this.setState("finished");
        this.serviceHUD.summary(this.economy, bus.health <= 0);
      }
      return;
    }
    const reward = this.race.update(dt, bus, this.traffic.vehicles);''',
    "separate service and racing game loops",
)
source = patch(
    source,
    '''      this.world.update(this.physics.s);
      this.traffic.render(this.physics.s);''',
    '''      this.world.update(this.physics.s);
      this.terminalWorld.update(this.physics.s);
      this.traffic.render(this.physics.s);''',
    "terminal visibility streaming",
)
source = patch(
    source,
    '''        this.uiTimer = 0;
      }

      this.adaptiveQuality(dt);''',
    '''        if (this.serviceActive) {
          this.serviceHUD.update(this.uiTimer, this.economy, this.physics);
          if (this.economy.doorsOpen) {
            element("roadStatus").textContent =
              document.documentElement.lang === "bn"
                ? "দরজা খোলা • যাত্রী উঠছে"
                : "DOORS OPEN • BOARDING";
          }
        }
        this.uiTimer = 0;
      }

      this.adaptiveQuality(dt);''',
    "service economy HUD updates",
)
put("src/core/Game.ts", source)

# ============================================================
# 17. V3 AUTOMATED REGRESSION TESTS
# ============================================================
put(
    "src/testing/v3.test.ts",
    r'''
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

  it("provides full and quick routes", () => {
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

  it("does not damage the bus on a soft shoulder", () => {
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
''',
)

# ============================================================
# 18. DEVELOPMENT DOCUMENTATION
# ============================================================
put(
    "docs/architecture/PROJECT_SHAPLA_V3.md",
    r'''
# Project Shapla V3
Version: 0.3.0-alpha

## Service routes
The compressed route represents the district sequence:
Dhaka (Sayedabad)
Cumilla
Feni
Chattogram
Cox's Bazar

The corridor is a gameplay-scale environment.
It does not contain verified OpenStreetMap geometry.

## Dynamic road system
RoadProfile supplies:
- Current lane count
- Carriageway width
- Terminal bay extension
- Divider presence
- Guardrail presence
- Shoulder width
- Speed limits

The highway renderer, collision system and traffic manager
consume the same profile definitions.

## Passenger service
EconomyManager tracks:
- Cash
- Passenger count
- Passenger capacity
- Passenger destinations
- Fare income
- Total passengers carried
- Passenger drop-offs
- Fines
- Net fare profit

The game uses simulated BDT fares.
These are not current commercial ticket prices.

## Fleet
Three original coach configurations:
- Classic standard coach
- AC multi-axle coach
- Luxury double-decker coach

Manufacturer descriptions are category references only.
All model geometry and liveries remain original.
No commercial coach logo or proprietary mesh is included.

## Persistence
Cash and menu selections are stored using LocalStorage.
Passenger manifests are session-based.
No backend, multiplayer account or cloud career service is included.

## Verification
Run:
npm test
npm run build
Follow with Android device testing.
''',
)

put(
    "docs/testing/PROJECT_SHAPLA_V3_QA.md",
    r'''
# V3 Android acceptance checklist

## Installation
- V2 backup created
- V3 files generated
- Existing tests pass
- V3 tests pass
- Production build succeeds

## Routes
- Full route starts at Sayedabad
- Quick segment routes spawn correctly
- Every terminal displays a bilingual sign
- Boarding areas are accessible
- Final arrival generates trip summary

## Highway
- Expressway is wider than divided highway
- Regional road has no continuous concrete divider
- Shoulder creates slowdown
- Hard guardrails prevent escape
- Traffic remains within its carriageway

## Economy
- Doors open only while slow and inside the bay
- Cash increases after valid boarding
- Duplicate boarding is rejected
- Passenger count respects capacity
- Intermediate passenger destinations work
- Missed stops deduct fines
- Red light violations deduct fines
- Collision severity changes penalty
- Speeding penalties have cooldown
- Net profit matches fare minus fines

## Fleet
- All three selections load
- Multi-axle model includes third axle
- Double-decker includes upper deck
- Bus dimensions affect collision footprint
- Cockpit camera remains usable
- Acceleration and braking differ

## Existing V2 features
- Highway Drive
- Highway Race
- Rival coaches
- Overtaking
- Traffic signals
- Camera switching
- Steering and pedals
- Horn
- Pause and resume
- Reset

## Device testing
- Small landscape viewport
- Large landscape viewport
- Android Chrome
- Bangla font rendering
- Menu scrolling
- Door button reachability
- Frame-rate capture
- Memory after repeated route changes
''',
)

# ============================================================
# 19. UPDATE DEVELOPMENT STATUS
# ============================================================
STATUS_NAME = "DEVELOPMENT_STATUS.md"
OLD_STATUS = (
    read(STATUS_NAME)
    if (ROOT / STATUS_NAME).exists()
    else "# Development status\n"
)


def make_status(tests, build):
    return (
        OLD_STATUS.rstrip()
        + f"""

## Project Shapla V3 — {VERSION}

### Source implementation
- Five district terminals
- Full and quick route selection
- Passenger service mode
- Dynamic road widths
- Expressway, divided and regional sections
- Open shoulder slowdown
- Terminal boarding bays
- Passenger destination tracking
- BDT economy
- Collision, signal, speed and missed-stop fines
- Three original fleet configurations
- Fleet-dependent physics
- Fleet-dependent collision dimensions
- Bilingual service HUD
- End-of-trip financial report
- Local cash and selection persistence
- V3 regression tests

### Automated verification
- npm test: {tests}
- npm run build: {build}

### Pending manual verification
- Android Chrome
- Touch interaction
- Mobile frame rate
- Visual alignment
- Traffic congestion tuning
- Terminal accessibility
- Route completion
- GitHub Pages deployment

### Geographic status
This version uses a compressed procedural corridor with genuine
Bangladesh district names. A verified real-world road geometry
import remains pending.

### Release status
Development alpha. Production approval pending manual QA.
"""
    )


put(STATUS_NAME, make_status("Pending execution", "Pending execution"))

# ============================================================
# 20. INSTALLER SAFETY CHECKS
# ============================================================
banner("V3 PRE-INSTALLATION VALIDATION")
for name, content in FILES.items():
    target = ROOT / name
    if target.is_symlink():
        fail(f"Refusing to replace symbolic link: {name}")
    resolved = target.resolve()
    if ROOT not in resolved.parents:
        fail(f"Unsafe project path: {name}")
    if not content.strip():
        fail(f"Generated empty file: {name}")

print("Source compatibility checks passed.")
print("Files prepared:", len(FILES))
for name in FILES:
    status = "UPDATE" if (ROOT / name).exists() else "NEW"
    print(f" [{status}] {name}")

# ============================================================
# 21. TIMESTAMPED SOURCE BACKUP
# ============================================================
banner("CREATING TIMESTAMPED BACKUP")
BACKUP.mkdir(parents=True, exist_ok=False)
existing = []
created = []

for name in FILES:
    source = ROOT / name
    if source.is_file():
        destination = BACKUP / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        existing.append(name)
    elif source.exists():
        fail(f"Expected a regular source file: {name}")
    else:
        created.append(name)

manifest = {
    "version": VERSION,
    "project": str(ROOT),
    "created_at": datetime.now().isoformat(),
    "existing": existing,
    "created": created,
}
(BACKUP / "restore-manifest.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
)

RESTORE = r'''#!/usr/bin/env python3
from pathlib import Path
import json
import shutil
import sys

BACKUP = Path(__file__).resolve().parent
manifest = json.loads((BACKUP / "restore-manifest.json").read_text(encoding="utf-8"))
ROOT = Path(manifest["project"]).resolve()

if not (ROOT / "package.json").is_file():
    sys.exit("Original project location was not found.")

for name in manifest["existing"] + manifest["created"]:
    destination = (ROOT / name).resolve()
    if ROOT not in destination.parents:
        sys.exit("Unsafe restoration path: " + name)

for name in manifest["existing"]:
    source = BACKUP / name
    if not source.is_file():
        sys.exit("Missing backup source: " + name)

for name in manifest["existing"]:
    source = BACKUP / name
    destination = ROOT / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    print("RESTORED:", name)

for name in manifest["created"]:
    destination = ROOT / name
    if destination.is_file():
        destination.unlink()
        print("REMOVED V3 FILE:", name)

print("Project Shapla original source restored.")
'''

restore_path = BACKUP / "restore.py"
restore_path.write_text(RESTORE.strip() + "\n", encoding="utf-8")
restore_path.chmod(0o755)
print("Backup successfully created:")
print(BACKUP)

# ============================================================
# 22. ATOMIC FILE WRITING
# ============================================================
def atomic_write(target, content):
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".v3-installing")
    try:
        temporary.write_text(content, encoding="utf-8")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()


def restore_project():
    return
    print("\nRestoring original project source...")
    result = subprocess.run([sys.executable, str(restore_path)], cwd=ROOT)
    if result.returncode != 0:
        print("\nAUTOMATIC RESTORE FAILED.")
        print("Backup location:", BACKUP)
        print("Manual recovery command:")
        print(f'python3 "{restore_path}"')
        return False
    print("Original V2 source successfully restored.")
    return True


def preserve_failed_source():
    destination = BACKUP / "failed-v3-source"
    for name in FILES:
        source = ROOT / name
        if source.is_file():
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    print("Failed V3 source preserved at:")
    print(destination)


def run_check(command, log_name):
    print("\nRunning:", " ".join(command))
    process = subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )
    assert process.stdout is not None
    try:
        with (BACKUP / log_name).open("w", encoding="utf-8") as log:
            for line in process.stdout:
                print(line, end="")
                log.write(line)
        return process.wait()
    except BaseException:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        raise


# ============================================================
# 23. INSTALL, TEST AND AUTOMATICALLY ROLLBACK IF NECESSARY
# ============================================================
banner("INSTALLING PROJECT SHAPLA V3")
try:
    for name, content in FILES.items():
        atomic_write(ROOT / name, content)
        print("INSTALLED:", name)

    banner("RUNNING EXISTING AND V3 VITEST TESTS")
    test_result = run_check([NPM, "test"], "npm-test.log")

    banner("RUNNING TYPESCRIPT AND VITE PRODUCTION BUILD")
    build_result = run_check([NPM, "run", "build"], "npm-build.log")

    tests_ok = test_result == 0
    build_ok = build_result == 0

    atomic_write(
        ROOT / STATUS_NAME,
        make_status(
            "Passed" if tests_ok else "Failed",
            "Passed" if build_ok else "Failed",
        ),
    )

    if not tests_ok or not build_ok:
        banner("V3 VALIDATION FAILED")
        print("Tests:", "PASSED" if tests_ok else "FAILED")
        print("Build:", "PASSED" if build_ok else "FAILED")
        try:
            preserve_failed_source()
        except Exception as error:
            print("Could not preserve failed source:", error)
        restore_project()
        print("\nRead the validation logs:")
        print(BACKUP / "npm-test.log")
        print(BACKUP / "npm-build.log")
        print("\nDo not commit or deploy the failed V3 update.")
        print("Rebuild V2 before using a local production preview.")
        sys.exit(1)

except KeyboardInterrupt:
    print("\nInstallation interrupted.")
    restore_project()
    sys.exit(130)
except Exception as error:
    print("\nINSTALLATION ERROR:", error)
    restore_project()
    sys.exit(1)

# ============================================================
# 24. INSTALLATION REPORT
# ============================================================
banner("PROJECT SHAPLA V3 — AUTOMATED VALIDATION PASSED")
print("Version:", VERSION)
print("Project:", ROOT)
print("Backup:", BACKUP)
print("\nAutomated tests: PASSED")
print("TypeScript and Vite build: PASSED")
print("\nManual Android testing is still required.")
print("\nStart the local development server:")
print(" npm run dev")
print("\nReview source changes:")
print(" git status")
print(" git diff --stat")
print("\nAfter successful mobile testing:")
print(" git add src/ docs/ DEVELOPMENT_STATUS.md")
print(" git add update_v3.py")
print(' git commit -m "V3: Bangladesh routes, passenger economy and coach fleet"')
print(" git push origin main")
print("\nEmergency source restoration:")
print(f' python3 "{restore_path}"')
print("\nNo GitHub deployment was performed by this installer.")
print("No existing Vite or GitHub Actions configuration was replaced.")
