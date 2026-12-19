#!/usr/bin/env python3
"""
PROJECT SHAPLA — V4 Roads of Bangladesh
Standalone source upgrade for an existing V2/V3 project.
Usage: python3 upgrade_v4.py
"""
from pathlib import Path
from datetime import datetime
import json
import shutil
import subprocess
import sys
import os
import hashlib

ROOT = Path(__file__).resolve().parent
STAMP = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
BACKUP = ROOT.parent / (ROOT.name + "-V4-backup-" + STAMP)
FILES = {}
VERSION = "0.4.0-alpha"


def banner(message):
    print("\n" + "=" * 70)
    print(message)
    print("=" * 70)


def fail(message):
    print("\nERROR:", message)
    sys.exit(1)


def write(name, text):
    FILES[name] = text.strip() + "\n"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


banner("PROJECT SHAPLA V4 — ROADS OF BANGLADESH")
print("Project:", ROOT)
print("Version:", VERSION)

required = [
    "package.json",
    "index.html",
    "vite.config.ts",
    "tsconfig.json",
    "src/main.ts",
    "src/style.css",
    "src/core/Game.ts",
    "src/vehicles/BusConfig.ts",
    "src/vehicles/BusModel.ts",
    "src/physics/VehiclePhysics.ts",
    "src/roads/HighwayMath.ts",
    "src/roads/HighwayWorld.ts",
    "src/traffic/TrafficModels.ts",
]

missing = [name for name in required if not (ROOT / name).is_file()]
if missing:
    for name in missing:
        print("MISSING:", name)
    fail(
        "Required Project Shapla files were not found. "
        "Verify the project directory."
    )

try:
    package = json.loads(read("package.json"))
except Exception as error:
    fail(str(error))

if "three" not in package.get("dependencies", {}):
    fail("Three.js was not found in package.json.")
if "build" not in package.get("scripts", {}):
    fail("Missing npm run build command.")

npm = shutil.which("npm")
if not npm:
    fail("npm was not found.")
if not (ROOT / "node_modules/three").exists():
    fail("Dependencies missing. Run npm ci or npm install first.")
if (ROOT / "src/v4/Simulation.ts").exists():
    fail(
        "A V4 installation already exists. "
        "Review or restore that installation before reinstalling."
    )

print("Existing project verified.")

# Ensure relative base path for GitHub Pages and Vercel
vite_cfg = read("vite.config.ts")
if "base:" not in vite_cfg and "export default defineConfig({" in vite_cfg:
    updated_vite = vite_cfg.replace(
        "export default defineConfig({",
        "export default defineConfig({\n  base: './',",
        1,
    )
    write("vite.config.ts", updated_vite)
    print("Queued vite.config.ts update: added base: './'")

# ============================================================
# V4 ROUTES
# ============================================================
write(
    "src/v4/Routes.ts",
    r'''
export type Region =
  | "coast"
  | "north"
  | "tea"
  | "wetland"
  | "hills"
  | "lake";

export interface Stop {
  en: string;
  bn: string;
  s: number;
  waiting: number;
  fare: number;
}

export interface Route {
  id: string;
  en: string;
  bn: string;
  region: Region;
  length: number;
  seed: number;
  stops: Stop[];
}

type StopInput = [string, string, number, number, number];

function route(
  id: string,
  en: string,
  bn: string,
  region: Region,
  length: number,
  seed: number,
  stops: StopInput[]
): Route {
  return {
    id,
    en,
    bn,
    region,
    length,
    seed,
    stops: stops.map(([name, bangla, s, waiting, fare]) => ({
      en: name,
      bn: bangla,
      s,
      waiting,
      fare,
    })),
  };
}

export const ROUTES: Route[] = [
  route("cox", "Dhaka → Cox's Bazar", "ঢাকা → কক্সবাজার", "coast", 12000, 51, [
    ["Sayedabad", "সায়েদাবাদ", 60, 36, 0],
    ["Cumilla", "কুমিল্লা", 2520, 23, 300],
    ["Feni", "ফেনী", 4800, 18, 220],
    ["Chattogram", "চট্টগ্রাম", 7850, 28, 280],
    ["Cox's Bazar", "কক্সবাজার", 12060, 0, 350],
  ]),
  route("rajshahi", "Dhaka → Rajshahi", "ঢাকা → রাজশাহী", "north", 9000, 73, [
    ["Gabtoli", "গাবতলী", 60, 34, 0],
    ["Tangail", "টাঙ্গাইল", 2150, 16, 250],
    ["Sirajganj", "সিরাজগঞ্জ", 4550, 20, 230],
    ["Natore", "নাটোর", 7050, 15, 200],
    ["Rajshahi", "রাজশাহী", 9060, 0, 170],
  ]),
  route("rangpur", "Dhaka → Rangpur", "ঢাকা → রংপুর", "north", 11000, 103, [
    ["Gabtoli", "গাবতলী", 60, 37, 0],
    ["Tangail", "টাঙ্গাইল", 2400, 18, 250],
    ["Bogura", "বগুড়া", 6150, 25, 380],
    ["Gobindaganj", "গোবিন্দগঞ্জ", 8570, 12, 175],
    ["Rangpur", "রংপুর", 11060, 0, 195],
  ]),
  route("sylhet", "Dhaka → Sylhet", "ঢাকা → সিলেট", "tea", 10000, 131, [
    ["Mohakhali", "মহাখালী", 60, 35, 0],
    ["Bhairab", "ভৈরব", 2550, 16, 250],
    ["Shaistaganj", "শায়েস্তাগঞ্জ", 5880, 23, 300],
    ["Sylhet", "সিলেট", 10060, 0, 350],
  ]),
  route("sunamganj", "Dhaka → Sunamganj", "ঢাকা → সুনামগঞ্জ", "wetland", 9500, 181, [
    ["Mohakhali", "মহাখালী", 60, 38, 0],
    ["Bhairab", "ভৈরব", 2210, 17, 230],
    ["Sylhet", "সিলেট", 6810, 24, 450],
    ["Sunamganj", "সুনামগঞ্জ", 9560, 0, 220],
  ]),
  route("khagrachari", "Dhaka → Khagrachari", "ঢাকা → খাগড়াছড়ি", "hills", 11000, 199, [
    ["Sayedabad", "সায়েদাবাদ", 60, 35, 0],
    ["Cumilla", "কুমিল্লা", 2630, 20, 300],
    ["Feni", "ফেনী", 4900, 15, 220],
    ["Ramgarh", "রামগড়", 7960, 17, 290],
    ["Khagrachari", "খাগড়াছড়ি", 11060, 0, 260],
  ]),
  route("rangamati", "Dhaka → Rangamati", "ঢাকা → রাঙামাটি", "lake", 11500, 227, [
    ["Sayedabad", "সায়েদাবাদ", 60, 36, 0],
    ["Cumilla", "কুমিল্লা", 2780, 16, 300],
    ["Chattogram", "চট্টগ্রাম", 7240, 25, 500],
    ["Rangamati", "রাঙামাটি", 11560, 0, 330],
  ]),
  route("bandarban", "Dhaka → Bandarban", "ঢাকা → বান্দরবান", "hills", 12000, 263, [
    ["Sayedabad", "সায়েদাবাদ", 60, 37, 0],
    ["Cumilla", "কুমিল্লা", 2680, 18, 300],
    ["Chattogram", "চট্টগ্রাম", 7290, 23, 500],
    ["Keranihat", "কেরানীহাট", 9630, 15, 170],
    ["Bandarban", "বান্দরবান", 12060, 0, 240],
  ]),
];

export function fare(route: Route, from: number, to: number): number {
  if (from < 0 || to <= from || to >= route.stops.length) return 0;
  let total = 0;
  for (let i = from + 1; i <= to; i++) total += route.stops[i].fare;
  return total;
}
''',
)

# ============================================================
# V4 FLEET
# ============================================================
write(
    "src/v4/Fleet.ts",
    r'''
export type CoachKind = "local" | "business" | "sleeper" | "double";

export interface Coach {
  id: CoachKind;
  en: string;
  bn: string;
  length: number;
  width: number;
  height: number;
  wheelbase: number;
  mass: number;
  axleCount: number;
  capacity: number;
  torque: number;
  brake: number;
  maxSpeed: number;
  fuel: number;
  roll: number;
  damping: number;
  body: number;
  accent: number;
  secondary: number;
  glass: number;
}

export const COACHES: Coach[] = [
  { id: "local", en: "Standard Non-AC • 40", bn: "নন-এসি লোকাল • ৪০", length: 12, width: 2.5, height: 3.55, wheelbase: 6.1, mass: 13200, axleCount: 2, capacity: 40, torque: 1400, brake: 81000, maxSpeed: 105, fuel: 240, roll: 1, damping: 6.8, body: 0x08734f, accent: 0xd63d35, secondary: 0xf0d39a, glass: 0x31505a },
  { id: "business", en: "AC Business Class • 44", bn: "এসি বিজনেস ক্লাস • ৪৪", length: 12.6, width: 2.55, height: 3.85, wheelbase: 6.45, mass: 14700, axleCount: 2, capacity: 44, torque: 1680, brake: 94000, maxSpeed: 115, fuel: 300, roll: 0.82, damping: 9, body: 0xe6e9e7, accent: 0x164c96, secondary: 0x388fb8, glass: 0x143347 },
  { id: "sleeper", en: "Multi-Axle Sleeper • 52", bn: "মাল্টি-এক্সেল স্লিপার • ৫২", length: 14.5, width: 2.55, height: 4.05, wheelbase: 7.2, mass: 17500, axleCount: 3, capacity: 52, torque: 2050, brake: 112000, maxSpeed: 125, fuel: 365, roll: 0.95, damping: 9.8, body: 0x162b43, accent: 0xb98b43, secondary: 0x556c89, glass: 0x071720 },
  { id: "double", en: "Luxury Double-Decker • 64", bn: "লাক্সারি ডাবল ডেকার • ৬৪", length: 14, width: 2.55, height: 4.6, wheelbase: 6.95, mass: 19500, axleCount: 3, capacity: 64, torque: 2000, brake: 116000, maxSpeed: 105, fuel: 390, roll: 1.52, damping: 6.3, body: 0x87283e, accent: 0xf1c164, secondary: 0xe9dcc6, glass: 0x172a3e },
];
''',
)

# ============================================================
# SHARED ROAD GEOMETRY
# ============================================================
write(
    "src/v4/Road.ts",
    r'''
import * as THREE from "three";
import type { Route } from "./Routes";

export const clamp = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v));

function fade(v: number): number {
  const t = clamp(v, 0, 1);
  return t * t * (3 - 2 * t);
}

export interface RoadProfile {
  lanes: 2 | 4 | 8;
  width: number;
  leftEdge: number;
  rightEdge: number;
  divider: boolean;
  rail: boolean;
  terminal: boolean;
  bay: number;
  speed: number;
}

export class Road {
  private xs: Float64Array;
  private zs: Float64Array;
  readonly max: number;

  constructor(public route: Route) {
    this.max = route.length + 650;
    this.xs = new Float64Array(this.max + 2);
    this.zs = new Float64Array(this.max + 2);
    for (let i = 1; i <= this.max; i++) {
      const angle = this.yaw(i - 0.5);
      this.xs[i] = this.xs[i - 1] + Math.sin(angle);
      this.zs[i] = this.zs[i - 1] + Math.cos(angle);
    }
  }

  get mountainous(): boolean {
    return this.route.region === "hills" || this.route.region === "lake";
  }

  yaw(s: number): number {
    const seed = this.route.seed;
    const hill = this.mountainous ? fade((s / this.route.length - 0.45) / 0.2) : 0;
    return (
      0.24 * Math.sin((s + seed) / 185) +
      0.15 * Math.sin((s + seed * 2) / 94) +
      0.09 * Math.sin((s - seed) / 53) +
      hill * 0.39 * Math.sin((s + seed) / 75)
    );
  }

  curve(s: number): number {
    return this.yaw(s + 0.5) - this.yaw(s - 0.5);
  }

  height(s: number): number {
    const region = this.route.region;
    const hilly = this.mountainous || region === "tea";
    const elevation = hilly
      ? fade((s - 1300) / 1400) * (7.8 * Math.sin((s + this.route.seed) / 290) + 2.5 * Math.sin(s / 112))
      : 0;
    const bridgeCycle = ((s + 220) % 2350 + 2350) % 2350;
    const distance = Math.abs(bridgeCycle - 1100);
    const bridge = distance < 155 ? 3.2 * (0.5 + 0.5 * Math.cos((distance * Math.PI) / 155)) : 0;
    return 0.55 * Math.sin(s / 175) + 0.45 * Math.sin(s / 81) + elevation + bridge;
  }

  slope(s: number): number {
    return Math.atan(this.height(s + 0.5) - this.height(s - 0.5));
  }

  bank(s: number): number {
    return clamp(-this.curve(s) * 5, -0.045, 0.045);
  }

  profile(s: number): RoadProfile {
    const progress = s / this.route.length;
    const express = fade((s - 130) / 120) * (1 - fade((s - 1450) / 180));
    const regional = fade((progress - 0.68) / 0.045);
    const width = 8.6 + 7.6 * express - 4.4 * regional;
    const lanes: 2 | 4 | 8 = regional > 0.5 ? 2 : express > 0.5 ? 8 : 4;
    let bay = 0;
    let terminal = false;
    for (const stop of this.route.stops) {
      const distance = Math.abs(s - stop.s);
      if (distance < 68) terminal = true;
      bay = Math.max(bay, 4.3 * (1 - fade((distance - 24) / 40)));
    }
    const divided = regional < 0.5;
    return {
      lanes,
      width,
      leftEdge: width + bay,
      rightEdge: -width,
      divider: divided,
      rail: divided,
      terminal,
      bay,
      speed: terminal ? 30 : lanes === 2 ? 60 : lanes === 8 ? 100 : 80,
    };
  }

  bayU(s: number): number {
    return this.profile(s).width + 2.05;
  }

  point(s: number, u = 0, h = 0, out = new THREE.Vector3()): THREE.Vector3 {
    const sample = clamp(s, 0, this.max - 1.01);
    const i = Math.floor(sample);
    const f = sample - i;
    const a = this.yaw(s);
    let x = this.xs[i] + (this.xs[i + 1] - this.xs[i]) * f;
    let z = this.zs[i] + (this.zs[i + 1] - this.zs[i]) * f;
    if (s < 0) {
      x += Math.sin(this.yaw(0)) * s;
      z += Math.cos(this.yaw(0)) * s;
    }
    return out.set(x + Math.cos(a) * u, this.height(s) + this.bank(s) * u + h, z - Math.sin(a) * u);
  }

  rotation(s: number, relative = 0, pitch = 0, roll = 0): THREE.Euler {
    return new THREE.Euler(-this.slope(s) + pitch, this.yaw(s) + relative, this.bank(s) + roll, "YXZ");
  }
}
''',
)

# ============================================================
# ORIENTED COLLISION DETECTION
# ============================================================
write(
    "src/v4/Contacts.ts",
    r'''
import { Road } from "./Road";

export interface Footprint {
  x: number;
  z: number;
  yaw: number;
  width: number;
  length: number;
}

export interface Contact {
  nx: number;
  nz: number;
  depth: number;
}

export interface Barrier extends Footprint {
  id: string;
  s: number;
  type: "median" | "rail";
}

export function contact(a: Footprint, b: Footprint): Contact | null {
  const dx = a.x - b.x;
  const dz = a.z - b.z;
  const radius = Math.hypot(a.width, a.length) / 2 + Math.hypot(b.width, b.length) / 2;
  if (dx * dx + dz * dz > radius * radius) return null;

  const aR = { x: Math.cos(a.yaw), z: -Math.sin(a.yaw) };
  const aF = { x: Math.sin(a.yaw), z: Math.cos(a.yaw) };
  const bR = { x: Math.cos(b.yaw), z: -Math.sin(b.yaw) };
  const bF = { x: Math.sin(b.yaw), z: Math.cos(b.yaw) };

  let minimum = Infinity;
  let nx = 0;
  let nz = 0;

  for (const axis of [aR, aF, bR, bF]) {
    const aRadius =
      (Math.abs(axis.x * aR.x + axis.z * aR.z) * a.width) / 2 +
      (Math.abs(axis.x * aF.x + axis.z * aF.z) * a.length) / 2;
    const bRadius =
      (Math.abs(axis.x * bR.x + axis.z * bR.z) * b.width) / 2 +
      (Math.abs(axis.x * bF.x + axis.z * bF.z) * b.length) / 2;
    const separation = axis.x * dx + axis.z * dz;
    const depth = aRadius + bRadius - Math.abs(separation);
    if (depth <= 0.0001) return null;
    if (depth < minimum) {
      minimum = depth;
      const direction = separation >= 0 ? 1 : -1;
      nx = axis.x * direction;
      nz = axis.z * direction;
    }
  }
  return { nx, nz, depth: minimum };
}

export function barrierSegment(road: Road, s: number, next: number, side: -1 | 0 | 1): Barrier | null {
  const middle = road.profile((s + next) / 2);
  if (side === 0 && !middle.divider) return null;
  if (side !== 0 && !middle.rail) return null;
  const offset = (station: number) => {
    const p = road.profile(station);
    if (side === 0) return 0;
    if (side > 0) return p.leftEdge + 0.62;
    return p.rightEdge - 0.62;
  };
  const a = road.point(s, offset(s));
  const b = road.point(next, offset(next));
  const dx = b.x - a.x;
  const dz = b.z - a.z;
  return {
    id: `${s}:${side}`,
    s: (s + next) / 2,
    x: (a.x + b.x) / 2,
    z: (a.z + b.z) / 2,
    yaw: Math.atan2(dx, dz),
    width: side === 0 ? 0.62 : 0.16,
    length: Math.hypot(dx, dz),
    type: side === 0 ? "median" : "rail",
  };
}
''',
)

# ============================================================
# PROCEDURAL TEXTURES
# ============================================================
write(
    "src/v4/Textures.ts",
    r'''
import * as THREE from "three";

export function randomGenerator(seed: number): () => number {
  let state = Math.abs(Math.floor(seed)) || 1;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

function canvasMap(width: number, height: number, draw: (ctx: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d")!;
  draw(ctx);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.wrapS = THREE.RepeatWrapping;
  map.wrapT = THREE.RepeatWrapping;
  map.anisotropy = 4;
  return map;
}

export function asphalt(): THREE.CanvasTexture {
  return canvasMap(512, 512, ctx => {
    const rng = randomGenerator(551);
    ctx.fillStyle = "#555859";
    ctx.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 55000; i++) {
      const shade = 51 + Math.floor(rng() * 77);
      ctx.fillStyle = `rgba(${shade},${shade},${shade + 2},0.43)`;
      ctx.fillRect(rng() * 512, rng() * 512, 0.45 + rng() * 2.5, 0.5 + rng() * 1.8);
    }
    for (let i = 0; i < 14; i++) {
      ctx.strokeStyle = "rgba(25,27,27,0.18)";
      ctx.lineWidth = 0.5 + rng();
      let x = rng() * 512;
      let y = rng() * 512;
      ctx.beginPath();
      ctx.moveTo(x, y);
      for (let j = 0; j < 8; j++) {
        x += rng() * 9 - 4.5;
        y += rng() * 8;
        ctx.lineTo(x, y);
      }
      ctx.stroke();
    }
    for (const x of [105, 390]) {
      ctx.fillStyle = "rgba(24,27,27,0.07)";
      ctx.fillRect(x, 0, 29, 512);
    }
  });
}

export function grass(): THREE.CanvasTexture {
  return canvasMap(256, 256, ctx => {
    const rng = randomGenerator(77);
    ctx.fillStyle = "#77954b";
    ctx.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 17000; i++) {
      const green = 83 + Math.floor(rng() * 93);
      ctx.fillStyle = `rgba(${green - 34},${green},${green / 2},0.62)`;
      ctx.fillRect(rng() * 256, rng() * 256, 1 + rng(), 1 + rng() * 4);
    }
  });
}

export function concrete(): THREE.CanvasTexture {
  return canvasMap(256, 128, ctx => {
    const rng = randomGenerator(122);
    ctx.fillStyle = "#b9b9ae";
    ctx.fillRect(0, 0, 256, 128);
    for (let i = 0; i < 2600; i++) {
      ctx.fillStyle = rng() > 0.5 ? "#a8a99f" : "#ccccc3";
      ctx.fillRect(rng() * 256, rng() * 128, 1.4, 1.4);
    }
    for (let i = 0; i < 4; i++) {
      ctx.fillStyle = i % 2 ? "#e7e6db" : "#272b2b";
      ctx.fillRect(i * 64, 44, 64, 45);
    }
  });
}

export function signTexture(top: string, bottom: string, background = "#075d40"): THREE.CanvasTexture {
  return canvasMap(768, 256, ctx => {
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, 768, 256);
    ctx.strokeStyle = "#f5f4e9";
    ctx.lineWidth = 7;
    ctx.strokeRect(8, 8, 752, 240);
    ctx.textAlign = "center";
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 54px Arial";
    ctx.fillText(top, 384, 100, 714);
    ctx.font = "bold 48px sans-serif";
    ctx.fillText(bottom, 384, 189, 712);
  });
}

export function skyTexture(mode: number): THREE.CanvasTexture {
  return canvasMap(16, 512, ctx => {
    const g = ctx.createLinearGradient(0, 0, 0, 512);
    if (mode === 2) {
      g.addColorStop(0, "#030b1d");
      g.addColorStop(0.58, "#122a48");
      g.addColorStop(1, "#59677b");
    } else if (mode === 1) {
      g.addColorStop(0, "#445b83");
      g.addColorStop(0.55, "#bf8e7d");
      g.addColorStop(1, "#f2c58c");
    } else {
      g.addColorStop(0, "#5594c6");
      g.addColorStop(0.58, "#9ac7df");
      g.addColorStop(1, "#d8e4e5");
    }
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 16, 512);
  });
}
''',
)

# ============================================================
# TRUE MULTI-MODEL FLEET
# ============================================================
write(
    "src/v4/CoachModel.ts",
    r'''
import * as THREE from "three";
import type { Coach } from "./Fleet";
import { signTexture } from "./Textures";

export class CoachModel {
  readonly root = new THREE.Group();
  readonly exterior = new THREE.Group();
  readonly cockpit = new THREE.Group();
  private wheels: THREE.Group[] = [];
  private headlights: THREE.MeshStandardMaterial[] = [];
  private brakes: THREE.MeshStandardMaterial[] = [];
  private signals: { side: number; material: THREE.MeshStandardMaterial }[] = [];
  private steeringWheel?: THREE.Mesh;
  private lamps: THREE.SpotLight[] = [];

  constructor() {
    this.root.add(this.exterior, this.cockpit);
    this.cockpit.visible = false;
  }

  private clear(): void {
    for (const group of [this.exterior, this.cockpit]) {
      group.traverse(object => {
        if (!(object instanceof THREE.Mesh)) return;
        object.geometry.dispose();
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        for (const material of materials) {
          if ("map" in material && material.map instanceof THREE.Texture) {
            material.map.dispose();
          }
          material.dispose();
        }
      });
      group.clear();
    }
    for (const lamp of this.lamps) {
      this.root.remove(lamp);
      this.root.remove(lamp.target);
      lamp.dispose();
    }
    this.lamps = [];
    this.wheels = [];
    this.headlights = [];
    this.brakes = [];
    this.signals = [];
  }

  build(fleet: Coach, destination: string, bangla: string): void {
    this.clear();
    const w = fleet.width;
    const l = fleet.length;
    const h = fleet.height;
    const front = l / 2;
    const rear = -l / 2;
    const dark = 0x17252b;
    const silver = 0xa6afb0;

    const box = (parent: THREE.Group, width: number, height: number, length: number, x: number, y: number, z: number, color: number, metal = 0.14) => {
      const material = new THREE.MeshStandardMaterial({ color, metalness: metal, roughness: 0.47 });
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(width, height, length), material);
      mesh.position.set(x, y, z);
      parent.add(mesh);
      return mesh;
    };

    const body = (width: number, height: number, length: number, x: number, y: number, z: number, color: number) =>
      box(this.exterior, width, height, length, x, y, z, color);

    const double = fleet.id === "double";
    const sleeper = fleet.id === "sleeper";
    const business = fleet.id === "business";
    const roofHeight = double ? h - 0.13 : h - (business || sleeper ? 0.3 : 0.13);

    body(w - 0.08, roofHeight - 0.47, l - 0.08, 0, (roofHeight + 0.47) / 2, 0, fleet.body);
    body(w, 0.32, l, 0, 0.66, 0, fleet.accent);
    body(w - 0.03, 0.15, l - 0.15, 0, roofHeight, 0, fleet.secondary);

    const levels = double
      ? [{ y: 1.86, height: 0.95 }, { y: 3.57, height: 1.18 }]
      : [{ y: sleeper ? 2.63 : 2.43, height: sleeper ? 1.35 : 1.17 }];

    const windowCount = sleeper ? 7 : double ? 10 : 8;
    const windowSpan = (l - 1.55) / windowCount;

    for (const side of [-1, 1]) {
      for (const level of levels) {
        for (let i = 0; i < windowCount; i++) {
          const z = rear + 0.78 + windowSpan * (i + 0.5);
          const glass = body(0.045, level.height, windowSpan - (sleeper ? 0.15 : 0.11), side * (w / 2 - 0.012), level.y, z, fleet.glass);
          glass.material.roughness = 0.18;
          if (fleet.id === "local") {
            body(0.05, 0.045, windowSpan - 0.08, side * (w / 2 + 0.007), level.y + 0.14, z, silver);
          }
          if (sleeper) {
            body(0.055, 0.07, windowSpan - 0.15, side * (w / 2 + 0.01), level.y - 0.03, z, 0x8d7650);
          }
        }
      }
      body(0.06, double ? 0.24 : 0.22, l - 0.35, side * (w / 2 - 0.003), double ? 2.67 : 1.53, 0, fleet.accent);
      body(0.061, 0.075, l - 0.35, side * (w / 2), double ? 2.87 : 1.69, 0, fleet.secondary);
      for (let i = 0; i < 4; i++) {
        const z = -l * 0.25 + i * l * 0.15;
        body(0.062, 0.47, l * 0.135, side * (w / 2 - 0.006), 1.04, z, fleet.body);
        body(0.075, 0.035, 0.3, side * (w / 2 + 0.012), 1.23, z, silver);
      }
      const sweep = body(0.065, 0.22, 3.6, side * (w / 2 + 0.01), 1.18, -l * 0.21, fleet.secondary);
      sweep.rotation.x = fleet.id === "local" ? 0.13 : -0.16;
      body(0.16, 0.47, 0.18, side * (w / 2 + 0.19), 2.6, front - 0.25, dark);
      body(0.32, 0.06, 0.09, side * (w / 2 + 0.1), 2.79, front - 0.25, silver);
    }

    if (double) {
      body(w - 0.06, 0.27, l - 0.1, 0, 2.68, 0, fleet.accent);
      for (let i = 0; i < 8; i++) {
        body(0.68, 0.1, 0.22, w / 2 - 0.3, 1.24 + i * 0.18, rear + 0.7 + i * 0.21, 0xb4b9b3);
      }
      body(0.07, 1.65, 1.85, w / 2 + 0.008, 2.14, rear + 1.46, 0x305260);
      for (let i = 0; i < 7; i++) {
        body(0.085, 0.06, 0.24, w / 2 + 0.03, 1.47 + i * 0.17, rear + 0.77 + i * 0.22, 0xe2d3ad);
      }
      body(w - 0.24, 1.1, 0.07, 0, 3.58, front, fleet.glass);
      body(w - 0.22, 1.03, 0.07, 0, 3.57, rear, fleet.glass);
    }

    if (business || sleeper) {
      body(1.83, 0.23, sleeper ? 5.7 : 4.2, 0, h - 0.14, -0.65, 0xbfc9cb);
      for (let i = 0; i < 9; i++) {
        body(1.5, 0.035, 0.09, 0, h - 0.012, -2.15 + i * 0.32, 0x526267);
      }
    }

    const windshield = body(w - 0.22, double ? 1.08 : 1.4, 0.07, 0, double ? 1.94 : 2.33, front, fleet.glass);
    windshield.material.roughness = 0.15;
    body(w - 0.27, double ? 0.92 : 1.12, 0.07, 0, double ? 1.92 : 2.36, rear, fleet.glass);

    for (let i = 0; i < 4; i++) {
      body(1.36, 0.065, 0.08, 0, 0.91 + i * 0.13, front, dark);
    }

    const routeBoard = new THREE.Mesh(
      new THREE.PlaneGeometry(w - 0.32, 0.48),
      new THREE.MeshBasicMaterial({ map: signTexture(destination, bangla, "#10271e") })
    );
    routeBoard.position.set(0, double ? 2.62 : roofHeight - 0.32, front + 0.052);
    this.exterior.add(routeBoard);

    const rearBoard = new THREE.Mesh(
      new THREE.PlaneGeometry(w - 0.36, 0.48),
      new THREE.MeshBasicMaterial({ map: signTexture("PADMA HORIZON", bangla, "#113a32") })
    );
    rearBoard.rotation.y = Math.PI;
    rearBoard.position.set(0, double ? 2.64 : roofHeight - 0.31, rear - 0.052);
    this.exterior.add(rearBoard);

    for (const side of [-1, 1]) {
      const light = body(0.58, 0.19, 0.075, side * 0.79, 1.02, front + 0.02, 0xe5e4ce);
      this.headlights.push(light.material);
      const brake = body(0.2, 0.57, 0.08, side * 1.02, 1.17, rear - 0.016, 0xa11d24);
      this.brakes.push(brake.material);
      for (const end of [-1, 1]) {
        const indicator = body(0.22, 0.17, 0.085, side * 1.02, 1.59, end * (l / 2 + 0.012), 0xc87413);
        this.signals.push({ side, material: indicator.material });
      }
      const spot = new THREE.SpotLight(0xfff1d4, 0, 77, 0.34, 0.65, 1.2);
      spot.position.set(side * 0.78, 1.02, front + 0.16);
      spot.target.position.set(side * 1.5, -0.7, front + 32);
      this.root.add(spot, spot.target);
      this.lamps.push(spot);
    }

    const frontAxle = l * 0.3;
    const rearAxle = frontAxle - fleet.wheelbase;
    const positions = fleet.axleCount === 3 ? [frontAxle, rearAxle, rearAxle - 1.35] : [frontAxle, rearAxle];

    positions.forEach((z, axleIndex) => {
      for (const side of [-1, 1]) {
        const assembly = new THREE.Group();
        assembly.position.set(side * (w / 2 - 0.09), 0.51, z);
        const tire = new THREE.Mesh(
          new THREE.CylinderGeometry(0.51, 0.51, 0.26, 24),
          new THREE.MeshStandardMaterial({ color: 0x141719, roughness: 0.9 })
        );
        tire.rotation.z = Math.PI / 2;
        assembly.add(tire);
        if (axleIndex > 0) {
          const twin = tire.clone();
          twin.position.x = -side * 0.27;
          assembly.add(twin);
        }
        const hub = new THREE.Mesh(
          new THREE.CylinderGeometry(0.295, 0.295, 0.28, 20),
          new THREE.MeshStandardMaterial({ color: 0xb3bcbe, metalness: 0.65, roughness: 0.3 })
        );
        hub.rotation.z = Math.PI / 2;
        assembly.add(hub);
        for (let j = 0; j < 6; j++) {
          const angle = (j * Math.PI) / 3;
          const bolt = new THREE.Mesh(
            new THREE.BoxGeometry(0.045, 0.055, 0.055),
            new THREE.MeshStandardMaterial({ color: 0x40484c })
          );
          bolt.position.set(side * 0.153, Math.sin(angle) * 0.19, Math.cos(angle) * 0.19);
          assembly.add(bolt);
        }
        this.wheels.push(assembly);
        this.exterior.add(assembly);
      }
    });

    box(this.cockpit, 2.35, 0.46, 0.74, 0, 1.66, front - 0.66, 0x243238);
    box(this.cockpit, 0.81, 0.27, 0.24, -0.59, 1.96, front - 0.87, 0x111f24);
    for (const side of [-1, 1]) {
      box(this.cockpit, 0.12, 2, 0.13, side * 1.13, 2.5, front - 0.31, 0x202d32);
    }
    const steering = new THREE.Mesh(
      new THREE.TorusGeometry(0.28, 0.032, 10, 28),
      new THREE.MeshStandardMaterial({ color: 0x171b1e })
    );
    steering.position.set(-0.6, 1.98, front - 1.21);
    this.steeringWheel = steering;
    this.cockpit.add(steering);
  }

  update(speed: number, dt: number, braking: boolean, light: boolean, indicator: number, blink: boolean, steering: number): void {
    for (const wheel of this.wheels) wheel.rotation.x += (speed * dt) / 0.51;
    for (const material of this.headlights) material.emissive.setHex(light ? 0xffefbb : 0x141414);
    for (const material of this.brakes) material.emissive.setHex(braking ? 0xff1010 : 0x250000);
    for (const signal of this.signals) {
      const active = indicator === signal.side || indicator === 2;
      signal.material.emissive.setHex(active && blink ? 0xff9900 : 0x170900);
    }
    for (const lamp of this.lamps) lamp.intensity = light ? 180 : 0;
    if (this.steeringWheel) this.steeringWheel.rotation.z = -steering * 2.3;
  }
}
''',
)

# ============================================================
# MOBILE AND KEYBOARD CONTROLS
# ============================================================
write(
    "src/v4/Controls.ts",
    r'''
import { clamp } from "./Road";

export type Gear = "P" | "R" | "N" | "D";

export interface Input {
  throttle: number;
  brake: number;
  steering: number;
}

export function el(id: string): HTMLElement {
  const result = document.getElementById(id);
  if (!result) throw new Error(`Missing UI element: ${id}`);
  return result;
}

export class Controls {
  enabled = false;
  steering = 0;
  throttle = 0;
  brake = 0;
  private wheelPointer: number | null = null;
  private startX = 0;
  private startSteering = 0;
  private touchSteering = 0;
  private pedals = new Map<string, number>();
  private keys = new Set<string>();
  private hornPointers = new Set<number>();

  constructor(private gear: (gear: Gear) => void, private horn: (enabled: boolean) => void, private action: (key: string) => void) {
    const wheel = el("wheel");
    wheel.addEventListener("pointerdown", event => {
      if (!this.enabled || this.wheelPointer !== null) return;
      this.wheelPointer = event.pointerId;
      this.startX = event.clientX;
      this.startSteering = this.steering;
      this.touchSteering = this.steering;
      wheel.setPointerCapture(event.pointerId);
    });
    wheel.addEventListener("pointermove", event => {
      if (event.pointerId !== this.wheelPointer) return;
      const sensitivity = Math.max(48, wheel.clientWidth * 0.5);
      this.touchSteering = clamp(this.startSteering + (event.clientX - this.startX) / sensitivity, -1, 1);
    });
    const releaseWheel = (event: PointerEvent) => {
      if (event.pointerId === this.wheelPointer) {
        this.wheelPointer = null;
        this.touchSteering = 0;
      }
    };
    wheel.addEventListener("pointerup", releaseWheel);
    wheel.addEventListener("pointercancel", releaseWheel);
    wheel.addEventListener("lostpointercapture", releaseWheel);

    for (const id of ["gas", "brake"]) {
      const button = el(id);
      button.addEventListener("pointerdown", event => {
        if (!this.enabled) return;
        this.pedals.set(id, event.pointerId);
        button.setPointerCapture(event.pointerId);
        button.classList.add("pressed");
      });
      const release = (event: PointerEvent) => {
        if (this.pedals.get(id) !== event.pointerId) return;
        this.pedals.delete(id);
        button.classList.remove("pressed");
      };
      button.addEventListener("pointerup", release);
      button.addEventListener("pointercancel", release);
      button.addEventListener("lostpointercapture", release);
    }

    const hornButton = el("horn");
    hornButton.addEventListener("pointerdown", event => {
      if (!this.enabled) return;
      this.hornPointers.add(event.pointerId);
      hornButton.setPointerCapture(event.pointerId);
      this.horn(true);
    });
    const releaseHorn = (event: PointerEvent) => {
      this.hornPointers.delete(event.pointerId);
      this.horn(this.hornPointers.size > 0 || this.keys.has("h"));
    };
    hornButton.addEventListener("pointerup", releaseHorn);
    hornButton.addEventListener("pointercancel", releaseHorn);
    hornButton.addEventListener("lostpointercapture", releaseHorn);

    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.onclick = () => {
        if (this.enabled) this.gear(button.dataset.gear as Gear);
      };
    });

    window.addEventListener("keydown", event => {
      if (!this.enabled) return;
      const key = event.key.toLowerCase();
      if (["arrowleft", "arrowright", "arrowup", "arrowdown", " "].includes(key)) event.preventDefault();
      this.keys.add(key);
      if (event.repeat) return;
      if (key === "h") this.horn(true);
      if (key === "1") this.gear("P");
      if (key === "2") this.gear("R");
      if (key === "3") this.gear("N");
      if (key === "4") this.gear("D");
      this.action(key);
    });

    window.addEventListener("keyup", event => {
      const key = event.key.toLowerCase();
      this.keys.delete(key);
      if (key === "h") this.horn(this.hornPointers.size > 0);
    });

    window.addEventListener("blur", () => this.clear());
  }

  update(dt: number): Input {
    const left = this.keys.has("a") || this.keys.has("arrowleft");
    const right = this.keys.has("d") || this.keys.has("arrowright");
    const keyboard = Number(right) - Number(left);
    const target = this.wheelPointer !== null ? this.touchSteering : keyboard;
    const rate = target === 0 ? 10.5 : 8.8;
    this.steering += (target - this.steering) * (1 - Math.exp(-rate * dt));
    this.throttle = Number(this.pedals.has("gas") || this.keys.has("w") || this.keys.has("arrowup"));
    this.brake = Number(this.pedals.has("brake") || this.keys.has("s") || this.keys.has("arrowdown") || this.keys.has(" "));
    if (this.brake > 0) this.throttle = 0;
    el("wheel").style.transform = `rotate(${this.steering * 145}deg)`;
    return { throttle: this.throttle, brake: this.brake, steering: this.steering };
  }

  clear(): void {
    this.keys.clear();
    this.pedals.clear();
    this.hornPointers.clear();
    this.wheelPointer = null;
    this.touchSteering = 0;
    this.steering = 0;
    this.throttle = 0;
    this.brake = 0;
    this.horn(false);
    el("wheel").style.transform = "rotate(0deg)";
    el("gas").classList.remove("pressed");
    el("brake").classList.remove("pressed");
  }
}
''',
)

# ============================================================
# WEB AUDIO
# ============================================================
write(
    "src/v4/Audio.ts",
    r'''
export class Sound {
  private context?: AudioContext;
  private master?: GainNode;
  private engine?: GainNode;
  private hornGain?: GainNode;
  private motors: OscillatorNode[] = [];
  private previousBrake = false;
  private noise?: AudioBuffer;

  start(): void {
    if (this.context) {
      void this.context.resume();
      this.mute(false);
      return;
    }
    const ctx = new AudioContext();
    this.context = ctx;
    const master = ctx.createGain();
    master.gain.value = 0.38;
    master.connect(ctx.destination);
    this.master = master;

    const filter = ctx.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = 275;
    const engine = ctx.createGain();
    engine.gain.value = 0.08;
    filter.connect(engine);
    engine.connect(master);
    this.engine = engine;

    for (let i = 0; i < 3; i++) {
      const motor = ctx.createOscillator();
      motor.type = i === 0 ? "sawtooth" : "triangle";
      motor.frequency.value = 32 * (i + 1);
      const gain = ctx.createGain();
      gain.gain.value = [0.65, 0.35, 0.18][i];
      motor.connect(gain);
      gain.connect(filter);
      motor.start();
      this.motors.push(motor);
    }

    const hornGain = ctx.createGain();
    hornGain.gain.value = 0;
    hornGain.connect(master);
    this.hornGain = hornGain;

    for (const frequency of [311, 392, 466]) {
      const oscillator = ctx.createOscillator();
      oscillator.type = "sawtooth";
      oscillator.frequency.value = frequency;
      const hornFilter = ctx.createBiquadFilter();
      hornFilter.type = "lowpass";
      hornFilter.frequency.value = 1250;
      oscillator.connect(hornFilter);
      hornFilter.connect(hornGain);
      oscillator.start();
    }

    const noise = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.65), ctx.sampleRate);
    const samples = noise.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
    this.noise = noise;
    void ctx.resume();
  }

  update(rpm: number, speed: number, throttle: number, braking: boolean): void {
    if (!this.context || !this.engine) return;
    const now = this.context.currentTime;
    const base = rpm > 0 ? rpm / 20 + Math.abs(speed) * 0.21 : 15;
    this.motors.forEach((motor, i) => motor.frequency.setTargetAtTime(base * (i + 1), now, 0.055));
    this.engine.gain.setTargetAtTime(rpm <= 0 ? 0 : 0.095 + throttle * 0.115, now, 0.065);
    if (braking && !this.previousBrake && Math.abs(speed) > 3) this.hiss();
    this.previousBrake = braking;
  }

  private hiss(): void {
    const ctx = this.context;
    if (!ctx || !this.noise || !this.master) return;
    const source = ctx.createBufferSource();
    source.buffer = this.noise;
    const filter = ctx.createBiquadFilter();
    filter.type = "bandpass";
    filter.frequency.value = 2850;
    const gain = ctx.createGain();
    const now = ctx.currentTime;
    gain.gain.setValueAtTime(0.22, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.53);
    source.connect(filter);
    filter.connect(gain);
    gain.connect(this.master);
    source.start();
  }

  tick(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const oscillator = ctx.createOscillator();
    oscillator.type = "square";
    oscillator.frequency.value = 720;
    const gain = ctx.createGain();
    const now = ctx.currentTime;
    gain.gain.setValueAtTime(0.055, now);
    gain.gain.exponentialRampToValueAtTime(0.001, now + 0.055);
    oscillator.connect(gain);
    gain.connect(this.master);
    oscillator.start(now);
    oscillator.stop(now + 0.06);
  }

  horn(active: boolean): void {
    if (!this.context || !this.hornGain) return;
    this.hornGain.gain.setTargetAtTime(active ? 0.095 : 0, this.context.currentTime, 0.019);
  }

  mute(value: boolean): void {
    if (!this.context || !this.master) return;
    this.master.gain.setTargetAtTime(value ? 0 : 0.38, this.context.currentTime, 0.025);
  }
}
''',
)

# ============================================================
# STREAMED WORLD
# ============================================================
write(
    "src/v4/World.ts",
    r'''
import * as THREE from "three";
import { Road } from "./Road";
import { barrierSegment, type Barrier } from "./Contacts";
import { asphalt, grass, concrete, randomGenerator, signTexture, skyTexture } from "./Textures";

interface Chunk {
  root: THREE.Group;
  barriers: Barrier[];
  lamps: THREE.Mesh[];
  resources: { dispose(): void }[];
}

interface Instance {
  matrix: THREE.Matrix4;
  color: number;
}

const SIZE = 120;

export class World {
  private chunks = new Map<number, Chunk>();
  private asphaltMap = asphalt();
  private grassMap = grass();
  private concreteMap = concrete();
  private asphaltMaterial = new THREE.MeshLambertMaterial({ map: this.asphaltMap, side: THREE.DoubleSide });
  private grassMaterial = new THREE.MeshLambertMaterial({ map: this.grassMap, side: THREE.DoubleSide });
  private concreteMaterial = new THREE.MeshLambertMaterial({ map: this.concreteMap, side: THREE.DoubleSide });
  private colors = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  private boxes = new THREE.BoxGeometry(1, 1, 1);
  private crowns = new THREE.IcosahedronGeometry(1, 1);
  private hill = new THREE.SphereGeometry(1, 12, 8);
  private instances = new THREE.MeshLambertMaterial({ color: 0xffffff });
  private lampMaterial = new THREE.MeshBasicMaterial({ color: 0xffeba8 });
  private hemisphere = new THREE.HemisphereLight(0xfff6de, 0x788363, 2);
  private sun = new THREE.DirectionalLight(0xffeed0, 2.15);
  private skies = [skyTexture(0), skyTexture(1), skyTexture(2)];
  private poolLights = Array.from({ length: 3 }, () => new THREE.PointLight(0xffdf9a, 0, 21, 1.6));
  mode = 0;

  constructor(private scene: THREE.Scene, public road: Road) {
    this.sun.position.set(-85, 130, 75);
    this.scene.add(this.hemisphere, this.sun, ...this.poolLights);
    this.setTime(0);
    this.update(60);
  }

  setTime(mode: number): void {
    this.mode = mode % 3;
    this.scene.background = this.skies[this.mode];
    this.scene.fog = new THREE.Fog(
      [0xb8d3de, 0xbc9b89, 0x101e30][this.mode],
      [145, 115, 60][this.mode],
      [390, 330, 220][this.mode]
    );
    this.hemisphere.intensity = [2.05, 1.25, 0.3][this.mode];
    this.sun.intensity = [2.05, 1.45, 0.16][this.mode];
    this.sun.color.setHex([0xffefd4, 0xffa969, 0x9eb4df][this.mode]);
    this.lampMaterial.color.setHex(this.mode === 0 ? 0xdde1d8 : 0xffde88);
    for (const light of this.poolLights) light.intensity = this.mode === 0 ? 0 : 45;
  }

  changeRoad(road: Road): void {
    for (const chunk of this.chunks.values()) this.disposeChunk(chunk);
    this.chunks.clear();
    this.road = road;
    this.update(60);
  }

  private disposeChunk(chunk: Chunk): void {
    this.scene.remove(chunk.root);
    for (const resource of chunk.resources) resource.dispose();
  }

  nearbyBarriers(s: number): Barrier[] {
    const index = Math.floor(s / SIZE);
    const result: Barrier[] = [];
    for (let i = index - 1; i <= index + 1; i++) {
      const chunk = this.chunks.get(i);
      if (!chunk) continue;
      for (const wall of chunk.barriers) {
        if (Math.abs(wall.s - s) < 15) result.push(wall);
      }
    }
    return result;
  }

  update(s: number): void {
    const index = Math.floor(s / SIZE);
    for (const [id, chunk] of this.chunks) {
      if (id < index - 3 || id > index + 4) {
        this.disposeChunk(chunk);
        this.chunks.delete(id);
      }
    }
    for (let id = Math.max(-1, index - 3); id <= index + 4; id++) {
      if (id * SIZE > this.road.max - 125) continue;
      if (!this.chunks.has(id)) {
        const chunk = this.build(id);
        this.chunks.set(id, chunk);
        this.scene.add(chunk.root);
      }
    }
    if (this.mode !== 0) {
      const origin = this.road.point(s);
      const lamps: THREE.Mesh[] = [];
      for (const chunk of this.chunks.values()) lamps.push(...chunk.lamps);
      lamps.sort((a, b) => a.position.distanceToSquared(origin) - b.position.distanceToSquared(origin));
      this.poolLights.forEach((light, i) => {
        if (lamps[i]) {
          light.position.copy(lamps[i].position);
          light.visible = true;
        } else {
          light.visible = false;
        }
      });
    }
  }

  private build(index: number): Chunk {
    const root = new THREE.Group();
    const chunk: Chunk = { root, resources: [], barriers: [], lamps: [] };
    const start = index * SIZE;
    const end = start + SIZE;
    const road = this.road;
    const rng = randomGenerator(index * 311 + road.route.seed * 1687);

    const boxes: Instance[] = [];
    const crowns: Instance[] = [];
    const hills: Instance[] = [];
    const medians: Instance[] = [];
    const dummy = new THREE.Object3D();

    const place = (list: Instance[], s: number, u: number, y: number, w: number, h: number, l: number, color: number, upright = false) => {
      road.point(s, u, y, dummy.position);
      if (upright) dummy.rotation.set(0, road.yaw(s), 0);
      else dummy.rotation.copy(road.rotation(s));
      dummy.scale.set(w, h, l);
      dummy.updateMatrix();
      list.push({ matrix: dummy.matrix.clone(), color });
    };

    const box = (s: number, u: number, y: number, w: number, h: number, l: number, color: number, upright = false) =>
      place(boxes, s, u, y, w, h, l, color, upright);

    const surfaces = {
      asphalt: { p: [] as number[], uv: [] as number[], c: [] as number[] },
      grass: { p: [] as number[], uv: [] as number[], c: [] as number[] },
      color: { p: [] as number[], uv: [] as number[], c: [] as number[] },
    };

    const ribbon = (type: keyof typeof surfaces, a: number, b: number, leftA: number, rightA: number, leftB: number, rightB: number, height: number, color = 0xffffff) => {
      const table = surfaces[type];
      const points = [[a, leftA], [b, leftB], [a, rightA], [b, leftB], [b, rightB], [a, rightA]];
      const shade = new THREE.Color(color);
      for (const [station, offset] of points) {
        const point = road.point(station, offset, height);
        table.p.push(point.x, point.y, point.z);
        const scale = type === "grass" ? 7 : 4.2;
        table.uv.push(offset / scale, station / scale);
        table.c.push(shade.r, shade.g, shade.b);
      }
    };

    for (let s = start; s < end; s += 3) {
      const next = s + 3;
      const a = road.profile(s);
      const b = road.profile(next);
      ribbon("asphalt", s, next, a.rightEdge, a.leftEdge, b.rightEdge, b.leftEdge, 0);

      for (const side of [-1, 1]) {
        const edgeA = side > 0 ? a.leftEdge : a.rightEdge;
        const edgeB = side > 0 ? b.leftEdge : b.rightEdge;
        ribbon("color", s, next, edgeA - side * 0.34, edgeA - side * 0.2, edgeB - side * 0.34, edgeB - side * 0.2, 0.026, 0xf0efdb);
        ribbon("color", s, next, edgeA, edgeA + side * 1.95, edgeB, edgeB + side * 1.95, -0.015, a.lanes === 2 ? 0xa79068 : 0x94928b);
        ribbon("grass", s, next, edgeA + side * 1.95, side * 110, edgeB + side * 1.95, side * 110, -0.08);
        if (a.divider && b.divider) {
          ribbon("color", s, next, side * 0.68, side * 0.82, side * 0.68, side * 0.82, 0.03, 0xe7c044);
        }
        if (Math.floor(s / 3) % 3 === 0) {
          for (const offset of [4.35, 8.15, 11.95]) {
            if (Math.min(a.width, b.width) < offset + 1.45) continue;
            ribbon("color", s, next, side * offset, side * (offset + 0.13), side * offset, side * (offset + 0.13), 0.031, 0xf2f1e7);
          }
        }
        if (s % 6 === 0 && !a.terminal) {
          box(s, edgeA - side * 0.1, 0.028, 0.13, 0.035, 0.54, 0xccc9b6);
        }
      }

      if (!a.divider && Math.floor(s / 3) % 3 === 0) {
        ribbon("color", s, next, -0.08, 0.08, -0.08, 0.08, 0.035, 0xe8c846);
      }

      for (const side of [-1, 0, 1] as const) {
        const wall = barrierSegment(road, s, next, side);
        if (!wall) continue;
        chunk.barriers.push(wall);
        const offset = side === 0 ? 0 : side > 0 ? road.profile(wall.s).leftEdge + 0.62 : road.profile(wall.s).rightEdge - 0.62;
        const ground = road.point(wall.s, offset);
        const median = wall.type === "median";
        dummy.position.set(wall.x, ground.y + (median ? 0.36 : 0.78), wall.z);
        dummy.rotation.set(-road.slope(wall.s), wall.yaw, 0, "YXZ");
        dummy.scale.set(wall.width, median ? 0.72 : 0.19, wall.length);
        dummy.updateMatrix();
        const target = median ? medians : boxes;
        target.push({ matrix: dummy.matrix.clone(), color: median ? 0xffffff : 0xabb6b6 });
        if (median) {
          box(wall.s, 0, 0.79, 0.34, 0.17, wall.length, 0xc7c8bf);
        } else {
          box(wall.s, offset, 0.41, 0.14, 0.84, 0.13, 0x7a8989, true);
        }
      }
    }

    for (const key of Object.keys(surfaces) as (keyof typeof surfaces)[]) {
      const table = surfaces[key];
      if (!table.p.length) continue;
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(table.p, 3));
      geometry.setAttribute("uv", new THREE.Float32BufferAttribute(table.uv, 2));
      geometry.setAttribute("color", new THREE.Float32BufferAttribute(table.c, 3));
      geometry.computeVertexNormals();
      const material = key === "asphalt" ? this.asphaltMaterial : key === "grass" ? this.grassMaterial : this.colors;
      root.add(new THREE.Mesh(geometry, material));
      chunk.resources.push(geometry);
    }

    const sign = (s: number, u: number, y: number, width: number, height: number, en: string, bn: string, color = "#075d40") => {
      const texture = signTexture(en, bn, color);
      const geometry = new THREE.PlaneGeometry(width, height);
      const material = new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide });
      const mesh = new THREE.Mesh(geometry, material);
      road.point(s, u, y, mesh.position);
      mesh.rotation.y = road.yaw(s) + Math.PI;
      root.add(mesh);
      chunk.resources.push(texture, geometry, material);
      box(s, u, y / 2, 0.13, y, 0.13, 0x7c8781, true);
    };

    const region = road.route.region;
    const hilly = road.mountainous || region === "tea";
    const water = region === "wetland" || region === "lake" || region === "coast";

    for (let i = 0; i < 22; i++) {
      const s = start + rng() * SIZE;
      const profile = road.profile(s);
      const side = rng() > 0.5 ? 1 : -1;
      const u = side * (profile.leftEdge + 9 + rng() * 34);
      const size = 0.65 + rng() * 1.05;
      if (water && side < 0 && s > road.route.length * 0.55) continue;
      const palm = region === "coast" && rng() < 0.6;
      box(s, u, (palm ? 3.5 : 2.4) * size, 0.3 * size, (palm ? 7 : 4.8) * size, 0.3 * size, 0x69523a, true);
      place(crowns, s, u, (palm ? 7.1 : 5.5) * size, (palm ? 2.9 : 2.35) * size, (palm ? 1.1 : 2.9) * size, 2.35 * size, rng() > 0.5 ? 0x33753d : 0x456f30, true);
      if (!palm) place(crowns, s + 0.7, u + 0.6, 6.65 * size, 1.85 * size, 2.05 * size, 1.85 * size, 0x4c8138, true);
    }

    for (let i = 0; i < 5; i++) {
      const s = start + 12 + i * 24;
      const p = road.profile(s);
      const u = p.leftEdge + 4.1;
      box(s, u, 4.6, 0.19, 9.2, 0.19, 0x858a82, true);
      box(s, u - 0.95, 8.98, 2.1, 0.12, 0.12, 0x69716d, true);
      const bulb = new THREE.Mesh(this.boxes, this.lampMaterial);
      bulb.scale.set(0.7, 0.15, 0.37);
      road.point(s, u - 1.8, 8.85, bulb.position);
      root.add(bulb);
      chunk.lamps.push(bulb);
      if (!p.terminal) {
        box(s, -p.width - 4.7, 4.9, 0.23, 9.8, 0.23, 0x898b81, true);
        box(s, -p.width - 4.7, 9.0, 2.7, 0.17, 0.19, 0x454c44, true);
      }
    }

    if (hilly) {
      for (let i = 0; i < 5; i++) {
        const s = start + rng() * SIZE;
        const side = i % 2 === 0 ? 1 : -1;
        const width = 26 + rng() * 24;
        const u = side * (55 + width + rng() * 35);
        place(hills, s, u, 0, width, 15 + rng() * 36, 48 + rng() * 33, i % 2 ? 0x456b48 : 0x527a4e, true);
      }
    }

    if (region === "tea") {
      for (let row = 0; row < 5; row++) {
        for (let i = 0; i < 10; i++) {
          const s = start + 5 + i * 11.5;
          place(crowns, s, -road.profile(s).width - 10 - row * 3.4, 0.78, 1.6, 0.93, 4.6, row % 2 ? 0x377535 : 0x4b8b3c, true);
        }
      }
    }

    if (water && start > road.route.length * 0.46) {
      for (let i = 0; i < 10; i++) {
        const s = start + i * 12;
        const width = road.profile(s).width;
        ribbon("color", s, s + 12, -105, -width - 7, -105, -width - 7, 0.02, region === "lake" ? 0x447e8b : 0x538c9a);
      }
      const extra = surfaces.color.p.slice(-10 * 18);
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(extra, 3));
      geometry.computeVertexNormals();
      const material = new THREE.MeshStandardMaterial({ color: region === "lake" ? 0x397486 : 0x578e9e, roughness: 0.42, side: THREE.DoubleSide });
      root.add(new THREE.Mesh(geometry, material));
      chunk.resources.push(geometry, material);
    }

    if (region === "north") {
      for (let i = 0; i < 6; i++) {
        const s = start + 10 + i * 20;
        for (const side of [-1, 1]) {
          box(s, side * 42, 0.01, 32, 0.045, 17.8, [0x8fa940, 0xa4b948, 0x8aab3c][i % 3]);
        }
      }
      if (index % 13 === 6) box(start + 60, -47, 0.03, 55, 0.12, 112, 0x598491);
    }

    if (index % 4 === 1) {
      for (let i = 0; i < 5; i++) {
        const s = start + 12 + i * 22;
        const p = road.profile(s);
        if (p.terminal) continue;
        const u = p.leftEdge + 10.5;
        box(s, u, 1.8, 6.6, 3.6, 8.1, i % 2 ? 0xcbb78f : 0xa9b3a2, true);
        box(s, u, 3.74, 7.3, 0.23, 8.5, i % 2 ? 0x99513b : 0x64777a, true);
        box(s, u - 3.34, 1.34, 0.08, 2.65, 3.25, 0x3f4338, true);
        box(s, u - 3.75, 2.96, 1.35, 0.12, 8, i % 2 ? 0x176948 : 0xb04035, true);
      }
    }

    if (index >= 0 && index % 3 === 0) {
      const s = start + 42;
      const stop = road.route.stops.find(value => value.s > s);
      if (stop) {
        const km = ((stop.s - s) / 1000).toFixed(1);
        sign(s, road.profile(s).leftEdge + 4.3, 4.5, 6.1, 2.05, `${stop.en} • ${km} km`, stop.bn);
      }
    }

    if (index > 0 && index % 22 === 9) {
      const s = start + 57;
      const p = road.profile(s);
      if (p.divider && !p.terminal) {
        for (const side of [-1, 1]) box(s, side * (p.width + 1.65), 3.9, 0.7, 7.8, 0.8, 0xc8c6b6, true);
        box(s, 0, 7.8, 2 * p.width + 4.2, 0.55, 5.8, 0x376f60);
        sign(s - 2.9, 0, 7.25, 8.8, 1.45, "TOLL PLAZA", "টোল প্লাজা");
      }
    }

    for (const stop of road.route.stops) {
      if (stop.s < start || stop.s >= end) continue;
      const s = stop.s;
      const bay = road.bayU(s);
      for (let i = -3; i <= 3; i++) {
        box(s + i * 4, bay, 0.049, 3.7, 0.035, 3.97, 0x486658);
        for (const side of [-1, 1]) box(s + i * 4, bay + side * 1.82, 0.078, 0.11, 0.035, 3.97, 0xeccc65);
      }
      const shelter = bay + 5.5;
      box(s, shelter, 0.16, 3.9, 0.32, 17, 0xc0c1b5, true);
      box(s, shelter, 3.8, 4.4, 0.24, 17.6, 0x126749, true);
      for (const offset of [-7.5, 0, 7.5]) {
        for (const side of [-1, 1]) box(s + offset, shelter + side * 1.65, 1.95, 0.15, 3.9, 0.15, 0x4b6159, true);
      }
      box(s, shelter, 0.68, 0.65, 0.19, 12, 0x805739, true);
      for (let i = 0; i < 8; i++) {
        const station = s - 6.2 + i * 1.65;
        box(station, shelter - 0.6, 1.1, 0.34, 0.77, 0.31, [0x4976a1, 0xb5694a, 0xc5ac68, 0x638953][i % 4], true);
        box(station, shelter - 0.6, 1.62, 0.255, 0.29, 0.245, 0xa06c4a, true);
        box(station, shelter - 0.6, 0.59, 0.31, 0.55, 0.25, 0x273643, true);
      }
      sign(s - 7, shelter, 3.05, 6.4, 1.55, stop.en, stop.bn);
      sign(s - 43, road.profile(s - 43).leftEdge + 4.5, 4.1, 5.6, 1.85, "BUS TERMINAL", `${stop.bn} বাস টার্মিনাল`);
    }

    const emit = (data: Instance[], geometry: THREE.BufferGeometry, material: THREE.Material = this.instances) => {
      if (!data.length) return;
      const mesh = new THREE.InstancedMesh(geometry, material, data.length);
      data.forEach((item, i) => {
        mesh.setMatrixAt(i, item.matrix);
        if (material === this.instances) mesh.setColorAt(i, new THREE.Color(item.color));
      });
      mesh.computeBoundingSphere();
      root.add(mesh);
      chunk.resources.push(mesh);
    };

    emit(boxes, this.boxes);
    emit(crowns, this.crowns);
    emit(hills, this.hill);
    emit(medians, this.boxes, this.concreteMaterial);
    return chunk;
  }
}
''',
)

# ============================================================
# PLAYER VEHICLE DYNAMICS
# ============================================================
write(
    "src/v4/Vehicle.ts",
    r'''
import type { Coach } from "./Fleet";
import type { Input, Gear } from "./Controls";
import { Road, clamp } from "./Road";
import type { Contact, Footprint } from "./Contacts";

export class Vehicle {
  s = 60;
  u = 2.5;
  speed = 0;
  yaw = 0;
  steering = 0;
  gear: Gear = "P";
  automaticGear = 1;
  rpm = 650;
  fuel = 0;
  health = 100;
  roll = 0;
  pitch = 0;
  bounce = 0;
  stall = 0;
  lateralVelocity = 0;
  private rollV = 0;
  private pitchV = 0;

  constructor(public coach: Coach, public road: Road) {
    this.reset();
  }

  reset(): void {
    this.s = 60;
    this.u = this.road.bayU(60);
    this.speed = 0;
    this.yaw = 0;
    this.steering = 0;
    this.gear = "P";
    this.automaticGear = 1;
    this.rpm = 650;
    this.fuel = this.coach.fuel;
    this.health = 100;
    this.roll = 0;
    this.pitch = 0;
    this.bounce = 0;
    this.stall = 0;
    this.lateralVelocity = 0;
    this.rollV = 0;
    this.pitchV = 0;
  }

  select(gear: Gear): boolean {
    if (Math.abs(this.speed) > 0.55 && (gear === "P" || (gear === "R" && this.speed > 0) || (gear === "D" && this.speed < 0))) {
      return false;
    }
    this.gear = gear;
    if (gear === "P") this.speed = 0;
    return true;
  }

  footprint(): Footprint {
    const point = this.road.point(this.s, this.u);
    return {
      x: point.x,
      z: point.z,
      yaw: this.road.yaw(this.s) + this.yaw,
      width: this.coach.width,
      length: this.coach.length,
    };
  }

  update(dt: number, input: Input, doors: boolean): void {
    const bus = this.coach;
    this.stall = Math.max(0, this.stall - dt);
    const previousSpeed = this.speed;
    const v = Math.abs(this.speed);
    const wheelRPM = (v / (Math.PI * 1.02)) * 60;
    const ratios = [5.2, 3.38, 2.16, 1.53, 1.07, 0.78];
    const shaft = wheelRPM * ratios[this.automaticGear - 1] * 3.65;

    if (this.gear === "D") {
      if (shaft > 2050 && this.automaticGear < 6) this.automaticGear++;
      else if (shaft < 1000 && this.automaticGear > 1) this.automaticGear--;
    }

    const ratio = this.gear === "R" ? 5.6 : ratios[this.automaticGear - 1];
    const throttle = doors || this.health <= 0 || this.stall > 0 || this.fuel <= 0 ? 0 : input.throttle;
    const targetRPM = this.gear === "N" || this.gear === "P" ? 650 + throttle * 1450 : Math.max(650 + throttle * 340, wheelRPM * ratio * 3.65);
    this.rpm += (clamp(targetRPM, 650, 2450) - this.rpm) * (1 - Math.exp(-8 * dt));
    if (this.stall > 0 || this.health <= 0 || this.fuel <= 0) this.rpm = 0;

    const direction = this.gear === "D" ? 1 : this.gear === "R" ? -1 : 0;
    const torqueCurve = clamp(1 - Math.abs(this.rpm - 1450) / 3000, 0.52, 1);
    const drive = (direction * throttle * bus.torque * torqueCurve * ratio * 3.65 * 0.88) / 0.51;
    const drag = 0.5 * 1.225 * 0.68 * bus.width * bus.height * 0.9 * v * v;
    const p = this.road.profile(this.s);
    const beyond = Math.max(0, this.u - p.leftEdge, p.rightEdge - this.u);
    const roughness = clamp(beyond / 2.7, 0, 1);
    const rolling = bus.mass * 9.81 * (0.009 + 0.13 * roughness);
    const brake = bus.brake * input.brake;

    if (this.gear === "P" || doors || this.health <= 0) {
      this.speed = 0;
    } else {
      const slope = 9.81 * Math.sin(this.road.slope(this.s));
      const accelerated = this.speed + (drive / bus.mass - slope) * dt;
      const resistance = ((drag + rolling + brake) / bus.mass) * dt;
      this.speed = Math.sign(accelerated) * Math.max(0, Math.abs(accelerated) - resistance);
    }

    this.speed = clamp(this.speed, -4.2, bus.maxSpeed / 3.6);
    const maxWheelAngle = 0.565 / (1 + v * 0.06);
    const steeringTarget = input.steering * maxWheelAngle;
    this.steering += (steeringTarget - this.steering) * (1 - Math.exp(-13.5 * dt));

    const desiredYawRate = (-this.speed / bus.wheelbase) * Math.tan(this.steering);
    const gripLimit = (roughness > 0.1 ? 4.3 : 7.5) / Math.max(1, v);
    const actualYawRate = clamp(desiredYawRate, -gripLimit, gripLimit);
    const progress = (this.speed * Math.cos(this.yaw) * dt) / clamp(1 - this.road.curve(this.s) * this.u, 0.78, 1.22);
    this.yaw += actualYawRate * dt - this.road.curve(this.s) * progress;
    this.yaw = Math.atan2(Math.sin(this.yaw), Math.cos(this.yaw));
    this.s += progress;
    this.u += (Math.sin(this.yaw) * this.speed + this.lateralVelocity) * dt;
    this.lateralVelocity *= Math.exp(-5.5 * dt);

    if (this.s < 0) {
      this.s = 0;
      this.speed = 0;
    }
    if (this.s > this.road.route.length + 155) {
      this.s = this.road.route.length + 155;
      this.speed = 0;
    }

    const acceleration = (this.speed - previousSpeed) / dt;
    const pitchTarget = clamp(-acceleration * 0.008, -0.045, 0.074);
    const rollTarget = clamp(actualYawRate * this.speed * 0.012 * bus.roll, -0.16, 0.16);
    this.pitchV += ((pitchTarget - this.pitch) * 45 - this.pitchV * bus.damping) * dt;
    this.rollV += ((rollTarget - this.roll) * 38 - this.rollV * bus.damping) * dt;
    this.pitch += this.pitchV * dt;
    this.roll += this.rollV * dt;
    this.bounce = Math.sin(this.s * 1.5) * Math.min(1, v / 13) * (0.006 + roughness * 0.032);

    if (this.rpm > 0) {
      this.fuel = Math.max(0, this.fuel - ((1.7 + throttle * (13 + this.rpm * 0.008)) * dt) / 3600);
    }
  }

  resolve(hit: Contact, otherVX = 0, otherVZ = 0): number {
    const roadYaw = this.road.yaw(this.s);
    const yaw = roadYaw + this.yaw;
    const rightX = Math.cos(roadYaw);
    const rightZ = -Math.sin(roadYaw);
    const forwardX = Math.sin(roadYaw);
    const forwardZ = Math.cos(roadYaw);
    const side = hit.nx * rightX + hit.nz * rightZ;
    const along = hit.nx * forwardX + hit.nz * forwardZ;
    const separation = hit.depth + 0.008;
    this.u += side * separation;
    this.s += along * separation;

    const vx = Math.sin(yaw) * this.speed + rightX * this.lateralVelocity;
    const vz = Math.cos(yaw) * this.speed + rightZ * this.lateralVelocity;
    const approach = Math.max(0, -((vx - otherVX) * hit.nx + (vz - otherVZ) * hit.nz));
    if (approach <= 0.01) return 0;

    const projection = Math.sin(yaw) * hit.nx + Math.cos(yaw) * hit.nz;
    this.speed += projection * approach * 1.08;
    this.lateralVelocity += side * approach * 0.16;
    return approach;
  }

  damage(approach: number): void {
    if (approach < 1.35) return;
    const damage = clamp(Math.pow(approach - 1.2, 1.35) * 0.68, 0, 95);
    this.health = Math.max(0, this.health - damage);
    if (approach > 8) this.stall = Math.min(4.5, 0.5 + approach * 0.1);
    if (this.health <= 0) {
      this.speed = 0;
      this.gear = "P";
    }
  }
}
''',
)

# ============================================================
# PASSENGER ECONOMY
# ============================================================
write(
    "src/v4/Economy.ts",
    r'''
import { fare, type Route } from "./Routes";

export class Economy {
  cash = 25000;
  passengers = 0;
  carried = 0;
  dropped = 0;
  income = 0;
  fines = 0;
  next = 0;
  doors = 0;
  complete = false;
  speedTime = 0;
  cooldown = 0;
  private manifest = new Map<number, number>();

  constructor(public route: Route, public capacity: number, balance = 25000) {
    this.cash = balance;
  }

  get profit(): number {
    return this.income - this.fines;
  }

  charge(amount: number): number {
    const value = Math.max(0, Math.round(amount));
    this.cash -= value;
    this.fines += value;
    return value;
  }

  skip(): number {
    if (this.complete || this.next >= this.route.stops.length - 1) return 0;
    this.next++;
    return this.charge(1500);
  }

  board(): { boarded: number; dropped: number; fare: number } | null {
    if (this.complete || this.doors > 0) return null;
    const stop = this.route.stops[this.next];
    if (!stop) return null;

    let dropped = 0;
    for (const [destination, count] of this.manifest) {
      if (destination <= this.next) {
        dropped += count;
        this.manifest.delete(destination);
      }
    }
    this.passengers -= dropped;
    this.dropped += dropped;

    const last = this.route.stops.length - 1;
    let boarded = 0;
    let earned = 0;
    if (this.next < last) {
      boarded = Math.min(this.capacity - this.passengers, stop.waiting);
      for (let i = 0; i < boarded; i++) {
        const destination = this.next + 1 + (i % (last - this.next));
        earned += fare(this.route, this.next, destination);
        this.manifest.set(destination, (this.manifest.get(destination) ?? 0) + 1);
      }
      this.next++;
    } else {
      this.complete = true;
    }

    this.passengers += boarded;
    this.carried += boarded;
    this.income += earned;
    this.cash += earned;
    this.doors = 2.6;
    return { boarded, dropped, fare: earned };
  }

  update(dt: number, speedKmh: number, limit: number): number {
    this.doors = Math.max(0, this.doors - dt);
    this.cooldown = Math.max(0, this.cooldown - dt);
    if (speedKmh > limit + 4) {
      this.speedTime += dt;
      if (this.speedTime >= 3 && this.cooldown <= 0) {
        this.cooldown = 15;
        this.speedTime = 0;
        return this.charge(500);
      }
    } else {
      this.speedTime = 0;
    }
    return 0;
  }
}
''',
)

# ============================================================
# TRAFFIC AND SIGNALS
# ============================================================
write(
    "src/v4/Traffic.ts",
    r'''
import * as THREE from "three";
import { SPECS, createTrafficModel, type TrafficKind } from "../traffic/TrafficModels";
import { Road, clamp } from "./Road";
import type { Vehicle } from "./Vehicle";
import type { Footprint } from "./Contacts";
import { randomGenerator } from "./Textures";

export interface Actor {
  id: number;
  kind: TrafficKind;
  mesh: THREE.Group;
  s: number;
  u: number;
  speed: number;
  desired: number;
  direction: number;
  lane: number;
  rival: boolean;
  stopped: number;
}

export interface Signal {
  s: number;
  index: number;
  group: THREE.Group;
  bulbs: THREE.MeshBasicMaterial[];
}

export type SignalState = "red" | "yellow" | "green";

export function lightState(index: number, time: number): SignalState {
  const phase = (time + index * 8.7) % 43;
  if (phase < 22) return "green";
  if (phase < 25) return "yellow";
  return "red";
}

export class Traffic {
  actors: Actor[] = [];
  signals: Signal[] = [];
  time = 0;
  private rng: () => number;
  private nextId = 0;
  private pool = new Map<TrafficKind, THREE.Group[]>();

  constructor(private scene: THREE.Scene, public road: Road) {
    this.rng = randomGenerator(road.route.seed);
    this.reset(false);
  }

  private release(actor: Actor): void {
    this.scene.remove(actor.mesh);
    const pool = this.pool.get(actor.kind) ?? [];
    pool.push(actor.mesh);
    this.pool.set(actor.kind, pool);
  }

  private clearSignals(): void {
    for (const signal of this.signals) {
      this.scene.remove(signal.group);
      signal.group.traverse(object => {
        if (!(object instanceof THREE.Mesh)) return;
        object.geometry.dispose();
        const materials = Array.isArray(object.material) ? object.material : [object.material];
        materials.forEach(material => material.dispose());
      });
    }
    this.signals = [];
  }

  reset(race: boolean): void {
    for (const actor of this.actors) this.release(actor);
    this.actors = [];
    this.clearSignals();
    this.rng = randomGenerator(this.road.route.seed);
    this.time = 0;
    this.nextId = 0;

    for (let s = 490, i = 0; s < this.road.route.length; s += 980, i++) {
      if (this.road.route.stops.some(stop => Math.abs(stop.s - s) < 115)) continue;
      const group = new THREE.Group();
      this.road.point(s, this.road.profile(s).leftEdge + 1.4, 0, group.position);
      group.rotation.y = this.road.yaw(s);
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.105, 5.8, 7), new THREE.MeshLambertMaterial({ color: 0x54605e }));
      pole.position.y = 2.9;
      group.add(pole);
      const housing = new THREE.Mesh(new THREE.BoxGeometry(0.86, 2.3, 0.45), new THREE.MeshLambertMaterial({ color: 0x161e20 }));
      housing.position.y = 5.1;
      group.add(housing);
      const bulbs: THREE.MeshBasicMaterial[] = [];
      for (let j = 0; j < 3; j++) {
        const material = new THREE.MeshBasicMaterial();
        const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.25, 10, 8), material);
        bulb.position.set(0, 5.83 - j * 0.72, -0.25);
        group.add(bulb);
        bulbs.push(material);
      }
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(this.road.profile(s).width - 1, 0.035, 0.42), new THREE.MeshLambertMaterial({ color: 0xf5f4e9 }));
      stripe.position.copy(group.worldToLocal(this.road.point(s - 5, this.road.profile(s).width / 2, 0.045)));
      group.add(stripe);
      this.scene.add(group);
      this.signals.push({ s, index: i, group, bulbs });
    }

    if (race) {
      this.spawn("bus", 83, 1, 0, true);
      this.spawn("bus", 110, 1, 1, true);
      this.spawn("bus", 35, 1, 0, true);
    }
    for (let s = 155; s < 490; s += 37) this.spawnRandom(s);
    this.render(60);
  }

  private laneU(s: number, lane: number, direction: number): number {
    const p = this.road.profile(s);
    if (p.lanes === 2) return direction * 2.15;
    return direction * Math.min(2.48 + lane * 3.82, p.width - 1.9);
  }

  private spawn(kind: TrafficKind, s: number, direction: number, lane: number, rival = false): void {
    const spec = SPECS[kind];
    const u = this.laneU(s, lane, direction);
    if (this.actors.some(actor => Math.abs(actor.s - s) < 17 && Math.abs(actor.u - u) < 2.8)) return;
    const mesh = this.pool.get(kind)?.pop() ?? createTrafficModel(kind, Math.floor(this.rng() * 5));
    this.scene.add(mesh);
    this.actors.push({
      id: this.nextId++,
      kind,
      mesh,
      s,
      u,
      direction,
      lane,
      speed: rival ? 0 : spec.speed * 0.7,
      desired: rival ? 23 + this.rng() * 5 : spec.speed * (0.85 + this.rng() * 0.24),
      rival,
      stopped: 0,
    });
  }

  private spawnRandom(s: number): void {
    const r = this.rng();
    const direction = this.rng() < 0.73 ? 1 : -1;
    const kind: TrafficKind = r < 0.12 ? "rickshaw" : r < 0.22 ? "easybike" : r < 0.36 ? "cng" : r < 0.61 ? "car" : r < 0.8 ? "truck" : "bus";
    const p = this.road.profile(s);
    const count = p.lanes / 2;
    const slow = kind === "rickshaw" || kind === "easybike";
    const lane = slow ? count - 1 : Math.floor(this.rng() * count);
    this.spawn(kind, s, direction, lane);
  }

  footprint(actor: Actor): Footprint {
    const spec = SPECS[actor.kind];
    return {
      x: actor.mesh.position.x,
      z: actor.mesh.position.z,
      yaw: this.road.yaw(actor.s) + (actor.direction < 0 ? Math.PI : 0),
      width: spec.width,
      length: spec.length,
    };
  }

  update(dt: number, player: Vehicle): void {
    this.time += dt;
    const remaining: Actor[] = [];
    for (const actor of this.actors) {
      if (!actor.rival && (actor.s < player.s - 185 || actor.s > player.s + 520)) this.release(actor);
      else remaining.push(actor);
    }
    this.actors = remaining;

    if (this.actors.length < 24) {
      const s = player.s + 230 + this.rng() * 230;
      if (s < this.road.route.length + 100) this.spawnRandom(s);
    }

    for (const actor of this.actors) {
      actor.stopped = Math.max(0, actor.stopped - dt);
      const spec = SPECS[actor.kind];
      const road = this.road.profile(actor.s);
      const direction = actor.direction;
      const lookAhead = this.road.profile(actor.s + direction * 48);
      const laneCount = Math.min(road.lanes / 2, lookAhead.lanes / 2);
      actor.lane = Math.min(actor.lane, laneCount - 1);
      const targetU = this.laneU(actor.s, actor.lane, direction);

      let gap = Infinity;
      let leaderSpeed = actor.desired;

      const check = (s: number, u: number, length: number, width: number, speed: number) => {
        const longitudinal = (s - actor.s) * direction;
        if (longitudinal <= 0) return;
        const distance = Math.min(Math.abs(actor.u - u), Math.abs(targetU - u));
        if (distance > (spec.width + width) / 2 + 0.35) return;
        const free = longitudinal - (spec.length + length) / 2;
        if (free < gap) {
          gap = free;
          leaderSpeed = speed;
        }
      };

      for (const other of this.actors) {
        if (other === actor || other.direction !== direction) continue;
        const otherSpec = SPECS[other.kind];
        check(other.s, other.u, otherSpec.length, otherSpec.width, other.speed);
      }
      check(player.s, player.u, player.coach.length, player.coach.width, Math.max(0, player.speed * direction));

      const canChange = actor.rival || actor.kind === "car" || actor.kind === "bus";
      if (canChange && gap < 35 && leaderSpeed < actor.desired - 2 && laneCount > 1 && Math.abs(actor.u - targetU) < 0.15) {
        const alternative = actor.lane === 0 ? 1 : actor.lane - 1;
        const alternativeU = this.laneU(actor.s, alternative, direction);
        const playerSafe = Math.abs(player.s - actor.s) > 24 || Math.abs(player.u - alternativeU) > 3.1;
        const safe = this.actors.every(other => other === actor || Math.abs(other.s - actor.s) > 25 || Math.abs(other.u - alternativeU) > 3.1);
        if (safe && playerSafe) actor.lane = alternative;
      }

      let target = actor.desired;
      if (road.terminal) target = Math.min(target, 8);
      if (road.lanes === 2) target = Math.min(target, 16);
      const safeDistance = 3 + actor.speed * 1.2;
      if (gap < safeDistance + 20) target = Math.min(target, Math.max(0, leaderSpeed + (gap - safeDistance) * 0.4));

      let signalGap = Infinity;
      if (direction > 0) {
        for (const signal of this.signals) {
          const distance = signal.s - 5 - actor.s - spec.length / 2;
          if (distance < 0 || distance > 145) continue;
          const state = lightState(signal.index, this.time);
          if (state === "red" || (state === "yellow" && distance > (actor.speed * actor.speed) / 9)) {
            signalGap = Math.min(signalGap, Math.max(0, distance - 0.7));
          }
        }
      }
      if (Number.isFinite(signalGap)) target = Math.min(target, Math.sqrt(7 * signalGap));
      if (actor.stopped > 0) target = 0;

      actor.speed += clamp(target - actor.speed, -5.5 * dt, spec.acceleration * dt * (actor.rival ? 1.4 : 1));
      const travel = Math.min(actor.speed * dt, Math.max(0, gap - 1.1), signalGap);
      actor.s += direction * travel;
      actor.u += clamp(targetU - actor.u, -1.55 * dt, 1.55 * dt);
      if (actor.s > this.road.route.length + 145) actor.speed = 0;
    }

    this.render(player.s);
  }

  render(playerS: number): void {
    for (const actor of this.actors) {
      actor.mesh.visible = Math.abs(actor.s - playerS) < 290;
      this.road.point(actor.s, actor.u, 0.035, actor.mesh.position);
      actor.mesh.rotation.copy(this.road.rotation(actor.s, actor.direction < 0 ? Math.PI : 0));
    }
    for (const signal of this.signals) {
      signal.group.visible = Math.abs(signal.s - playerS) < 315;
      const state = lightState(signal.index, this.time);
      signal.bulbs[0].color.setHex(state === "red" ? 0xff2520 : 0x351515);
      signal.bulbs[1].color.setHex(state === "yellow" ? 0xffcc18 : 0x3a3214);
      signal.bulbs[2].color.setHex(state === "green" ? 0x25ff78 : 0x113321);
    }
  }
}
''',
)

# ============================================================
# V4 MOBILE USER INTERFACE
# ============================================================
write(
    "src/v4/UI.ts",
    r'''
import { ROUTES } from "./Routes";
import { COACHES } from "./Fleet";
import { el } from "./Controls";
import type { Economy } from "./Economy";
import type { Vehicle } from "./Vehicle";

export class UI {
  bn = false;
  route: HTMLSelectElement;
  fleet: HTMLSelectElement;
  private toastTime = 0;

  constructor() {
    try {
      this.bn = localStorage.getItem("shapla.v4.language") === "bn";
    } catch {
      this.bn = false;
    }

    el("menu").innerHTML = `
      <div class="v4menu">
        <div class="v4studio">PROJECT SHAPLA • V4</div>
        <h1>BANGLADESH</h1>
        <h2>ULTIMATE HIGHWAY BUS SIMULATOR</h2>
        <div class="v4choices">
          <label><span id="v4RouteText"></span><select id="v4route"></select></label>
          <label><span id="v4FleetText"></span><select id="v4fleet"></select></label>
        </div>
        <div id="v4spec"></div>
        <div class="v4modes">
          <button id="v4service" class="primary"></button>
          <button id="v4drive"></button>
          <button id="v4race"></button>
          <button id="v4language"></button>
        </div>
        <small id="v4description"></small>
      </div>
    `;

    this.route = el("v4route") as HTMLSelectElement;
    this.fleet = el("v4fleet") as HTMLSelectElement;

    const panel = document.createElement("div");
    panel.id = "v4info";
    panel.innerHTML = `<strong id="v4money"></strong><div id="v4passengers"></div><div id="v4next"></div><div id="v4health"></div><div id="v4limit"></div>`;
    el("hud").appendChild(panel);

    const extra = document.createElement("div");
    extra.id = "v4extras";
    extra.innerHTML = `<button id="v4left">◀</button><button id="v4right">▶</button><button id="v4hazard">△</button><button id="v4light"></button><button id="v4time"></button>`;
    el("hud").appendChild(extra);

    const door = document.createElement("button");
    door.id = "v4door";
    door.hidden = true;
    el("hud").appendChild(door);

    const toast = document.createElement("div");
    toast.id = "v4toast";
    toast.hidden = true;
    el("hud").appendChild(toast);

    const result = document.createElement("section");
    result.className = "overlay";
    result.id = "v4result";
    result.hidden = true;
    result.innerHTML = `<div class="v4card"><div class="v4studio">PADMA HORIZON</div><h2 id="v4resultTitle"></h2><div id="v4resultRows"></div><button id="v4again" class="primary"></button><button id="v4home"></button></div>`;
    document.body.appendChild(result);

    this.translate();
    el("v4language").onclick = () => {
      this.bn = !this.bn;
      try {
        localStorage.setItem("shapla.v4.language", this.bn ? "bn" : "en");
      } catch {
        // Optional preference storage.
      }
      this.translate();
    };
    this.fleet.addEventListener("change", () => this.spec());
    this.route.addEventListener("change", () => this.spec());
  }

  t(en: string, bn: string): string {
    return this.bn ? bn : en;
  }

  private translate(): void {
    document.documentElement.lang = this.bn ? "bn" : "en";
    const route = this.route.value || "0";
    const coach = this.fleet.value || "0";
    this.route.replaceChildren();
    this.fleet.replaceChildren();
    ROUTES.forEach((item, i) => this.route.add(new Option(this.bn ? item.bn : item.en, String(i))));
    COACHES.forEach((item, i) => this.fleet.add(new Option(this.bn ? item.bn : item.en, String(i))));
    this.route.value = route;
    this.fleet.value = coach;

    const labels: Record<string, [string, string]> = {
      v4RouteText: ["ROUTE", "রুট নির্বাচন"],
      v4FleetText: ["COACH", "বাস নির্বাচন"],
      v4service: ["PASSENGER SERVICE", "যাত্রী পরিবহন"],
      v4drive: ["FREE DRIVE", "ফ্রি ড্রাইভ"],
      v4race: ["RACE", "রেস"],
      v4language: ["বাংলা", "English"],
      v4door: ["DOOR", "দরজা"],
      v4light: ["LIGHT", "বাতি"],
      v4time: ["TIME", "সময়"],
      v4again: ["RESTART", "আবার শুরু"],
      v4home: ["MAIN MENU", "মূল মেনু"],
      gas: ["GAS", "গতি"],
      brake: ["BRAKE", "ব্রেক"],
      horn: ["HORN", "হর্ন"],
      camera: ["CAM", "ক্যামেরা"],
      reset: ["RESET", "রিসেট"],
      pause: ["PAUSE", "বিরতি"],
      pauseTitle: ["PAUSED", "বিরতি"],
      resume: ["RESUME", "চালিয়ে যান"],
      quit: ["MAIN MENU", "মূল মেনু"],
      rotateText: ["Rotate your phone to landscape", "ফোনটি আড়াআড়ি করুন"],
      v4description: ["REGIONAL JOURNEYS • COMPRESSED SIMULATION ROUTES", "বাংলাদেশের আঞ্চলিক যাত্রা • সিমুলেশন রুট"],
    };
    for (const [id, values] of Object.entries(labels)) {
      el(id).textContent = this.t(values[0], values[1]);
    }
    this.spec();
  }

  private spec(): void {
    const coach = COACHES[Number(this.fleet.value)];
    const route = ROUTES[Number(this.route.value)];
    el("v4spec").textContent = `${coach.length} m · ${coach.axleCount} ${this.t("AXLES", "এক্সেল")} · ${coach.maxSpeed} km/h · ${route.length / 1000} km`;
  }

  toast(en: string, bn: string, positive = false): void {
    const toast = el("v4toast");
    toast.textContent = this.t(en, bn);
    toast.classList.toggle("good", positive);
    toast.hidden = false;
    this.toastTime = 2.4;
  }

  show(state: "menu" | "drive" | "pause" | "result"): void {
    el("menu").hidden = state !== "menu";
    el("hud").hidden = state !== "drive";
    el("pauseMenu").hidden = state !== "pause";
    el("v4result").hidden = state !== "result";
  }

  update(dt: number, bus: Vehicle, economy: Economy, mode: string, rank: number, score: number, indicator: number, blink: boolean, timeMode: number, light: boolean): void {
    const speed = Math.round(Math.abs(bus.speed) * 3.6);
    const profile = bus.road.profile(bus.s);
    el("speed").textContent = String(speed);
    el("gear").textContent = bus.gear === "D" ? `D${bus.automaticGear}` : bus.gear;
    el("rpm").textContent = `${Math.round(bus.rpm)} RPM`;
    el("fuel").textContent = `${bus.fuel.toFixed(1)} L`;
    el("v4money").textContent = mode === "race" ? `${this.t("POS", "অবস্থান")} ${rank}/4` : `৳${economy.cash.toLocaleString("en-US")}`;
    el("v4passengers").textContent = mode === "race" ? `${this.t("POINTS", "স্কোর")} ${score}` : mode === "service" ? `${this.t("PAX", "যাত্রী")} ${economy.passengers}/${economy.capacity}` : this.t("FREE DRIVE", "ফ্রি ড্রাইভ");

    const stop = economy.route.stops[economy.next];
    const destination = economy.route.stops[economy.route.stops.length - 1];
    const next = mode === "service" ? stop : destination;
    const remaining = next ? Math.abs(next.s - bus.s) : 0;
    el("v4next").textContent = next ? `${this.bn ? next.bn : next.en} · ${remaining >= 1000 ? `${(remaining / 1000).toFixed(1)} km` : `${Math.round(remaining)} m`}` : this.t("ARRIVED", "পৌঁছেছেন");
    el("v4health").textContent = `${Math.ceil(bus.health)} HP · ${profile.lanes} ${this.t("LANES", "লেন")}`;
    el("v4limit").textContent = `${profile.speed} km/h · ${this.t("FINES", "জরিমানা")} ৳${economy.fines}`;
    el("v4limit").style.color = speed > profile.speed + 4 ? "#ff8368" : "#a6c9be";

    const door = el("v4door");
    door.hidden = mode !== "service" || !stop || economy.complete || (Math.abs(stop.s - bus.s) > 42 && economy.doors <= 0);
    const ready = stop && Math.abs(stop.s - bus.s) < 14 && Math.abs(bus.u - bus.road.bayU(stop.s)) < 1.85 && Math.abs(bus.speed) < 1.5;
    door.classList.toggle("ready", Boolean(ready));
    door.textContent = economy.doors > 0 ? this.t("OPEN", "খোলা") : ready ? this.t("DOOR", "দরজা") : this.t("STOP", "থামুন");

    let status = [this.t("DAY", "দিন"), this.t("EVENING", "সন্ধ্যা"), this.t("NIGHT", "রাত")][timeMode];
    if (bus.gear === "P") status = this.t("SELECT D", "D নির্বাচন করুন");
    if (economy.doors > 0) status = this.t("BOARDING", "যাত্রী উঠছে");
    if (bus.stall > 0) status = this.t("ENGINE STALL", "ইঞ্জিন বন্ধ");
    el("roadStatus").textContent = status;

    for (const [id, side] of [["v4left", 1], ["v4right", -1]] as const) {
      el(id).classList.toggle("lit", blink && (indicator === side || indicator === 2));
    }
    el("v4light").classList.toggle("lit", light);
    el("v4hazard").classList.toggle("lit", indicator === 2 && blink);
    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.classList.toggle("selected", button.dataset.gear === bus.gear);
    });

    this.toastTime -= dt;
    if (this.toastTime <= 0) el("v4toast").hidden = true;
  }

  result(economy: Economy, accident: boolean, mode: string, rank: number, score: number): void {
    this.show("result");
    el("v4resultTitle").textContent = accident ? this.t("ACCIDENT", "দুর্ঘটনা") : this.t("TRIP COMPLETE", "যাত্রা সম্পন্ন");
    const rows = el("v4resultRows");
    rows.replaceChildren();
    const values: [string, string][] =
      mode === "race"
        ? [[this.t("Position", "অবস্থান"), `${rank}/4`], [this.t("Score", "স্কোর"), String(score)]]
        : [
            [this.t("Passengers", "মোট যাত্রী"), String(economy.carried)],
            [this.t("Dropped", "নামানো হয়েছে"), String(economy.dropped)],
            [this.t("Fare income", "মোট ভাড়া"), `৳${economy.income}`],
            [this.t("Fines", "জরিমানা"), `−৳${economy.fines}`],
            [this.t("NET PROFIT", "নিট লাভ"), `৳${economy.profit}`],
            [this.t("Balance", "বর্তমান টাকা"), `৳${economy.cash}`],
          ];
    for (const [title, value] of values) {
      const row = document.createElement("div");
      const text = document.createElement("span");
      const amount = document.createElement("strong");
      text.textContent = title;
      amount.textContent = value;
      row.append(text, amount);
      rows.appendChild(row);
    }
  }
}
''',
)

# ============================================================
# CORE V4 SIMULATION
# ============================================================
write(
    "src/v4/Simulation.ts",
    r'''
import * as THREE from "three";
import { COACHES } from "./Fleet";
import { ROUTES } from "./Routes";
import { Road } from "./Road";
import { World } from "./World";
import { CoachModel } from "./CoachModel";
import { Vehicle } from "./Vehicle";
import { contact } from "./Contacts";
import { Traffic, lightState } from "./Traffic";
import { Economy } from "./Economy";
import { Controls, el, type Input } from "./Controls";
import { Sound } from "./Audio";
import { UI } from "./UI";

type State = "menu" | "drive" | "pause" | "result";
type Mode = "service" | "drive" | "race";

export class Simulation {
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(65, 1, 0.1, 550);
  private renderer = new THREE.WebGLRenderer({ canvas: el("game") as HTMLCanvasElement, antialias: false, powerPreference: "high-performance" });
  private road = new Road(ROUTES[0]);
  private world = new World(this.scene, this.road);
  private model = new CoachModel();
  private bus = new Vehicle(COACHES[0], this.road);
  private traffic = new Traffic(this.scene, this.road);
  private economy = new Economy(ROUTES[0], COACHES[0].capacity);
  private ui = new UI();
  private sound = new Sound();
  private controls = new Controls(
    gear => {
      if (!this.bus.select(gear)) this.ui.toast("STOP BEFORE SHIFTING", "গিয়ার পরিবর্তনের আগে থামুন");
    },
    active => this.sound.horn(active),
    key => this.action(key)
  );

  private state: State = "menu";
  private mode: Mode = "service";
  private light = false;
  private indicator = 0;
  private blink = false;
  private blinkTime = 0;
  private cameraMode = 0;
  private shake = 0;
  private initializedCamera = false;
  private cameraTarget = new THREE.Vector3();
  private cameraPosition = new THREE.Vector3();
  private cameraSmooth = new THREE.Vector3();
  private previous = 0;
  private accumulator = 0;
  private hudTimer = 0;
  private elapsed = 0;
  private lastDamage = -100;
  private contacts = new Set<string>();
  private passed = new Set<number>();
  private raceScore = 0;
  private racePosition = 1;
  private balance = 25000;
  private input: Input = { throttle: 0, brake: 0, steering: 0 };
  private pixelRatio = Math.min(window.devicePixelRatio, 1.3);
  private performanceTime = 0;
  private frames = 0;

  constructor() {
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.04;
    this.scene.add(this.model.root);

    try {
      const saved = localStorage.getItem("shapla.v4.cash");
      if (saved !== null && Number.isSafeInteger(Number(saved))) this.balance = Number(saved);
      else {
        const old = localStorage.getItem("shapla.v3.cash");
        if (old !== null && Number.isSafeInteger(Number(old))) this.balance = Number(old);
      }
    } catch {
      // Storage is optional.
    }

    this.configure();
    this.resize();
    window.addEventListener("resize", () => {
      this.resize();
      if (window.innerHeight > window.innerWidth && this.state === "drive") this.pause();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden && this.state === "drive") this.pause();
    });

    this.ui.fleet.addEventListener("change", () => this.configure());
    this.ui.route.addEventListener("change", () => this.configure());
    el("v4service").onclick = () => this.begin("service");
    el("v4drive").onclick = () => this.begin("drive");
    el("v4race").onclick = () => this.begin("race");
    el("pause").onclick = () => this.pause();
    el("resume").onclick = () => {
      this.sound.start();
      this.setState("drive");
    };
    el("quit").onclick = () => this.home();
    el("v4home").onclick = () => this.home();
    el("v4again").onclick = () => this.begin(this.mode);
    el("reset").onclick = () => this.resetPosition();
    el("camera").onclick = () => this.action("c");
    el("v4door").onclick = () => this.openDoor();
    el("v4left").onclick = () => this.action("q");
    el("v4right").onclick = () => this.action("e");
    el("v4hazard").onclick = () => this.action("x");
    el("v4light").onclick = () => this.action("l");
    el("v4time").onclick = () => this.action("t");
    this.setState("menu");
  }

  private configure(): void {
    const route = ROUTES[Number(this.ui.route.value)];
    const coach = COACHES[Number(this.ui.fleet.value)];
    if (this.road.route.id !== route.id) {
      this.road = new Road(route);
      this.world.changeRoad(this.road);
      this.traffic.road = this.road;
      this.traffic.reset(false);
    }
    this.bus = new Vehicle(coach, this.road);
    const destination = route.stops[route.stops.length - 1];
    this.model.build(coach, destination.en, destination.bn);
    this.initializedCamera = false;
  }

  private resize(): void {
    this.renderer.setPixelRatio(this.pixelRatio);
    this.renderer.setSize(window.innerWidth, window.innerHeight, false);
    this.camera.aspect = window.innerWidth / window.innerHeight;
    this.camera.updateProjectionMatrix();
  }

  private saveBalance(): void {
    if (this.mode !== "service") return;
    this.balance = this.economy.cash;
    try {
      localStorage.setItem("shapla.v4.cash", String(this.balance));
    } catch {
      // In-memory balance remains available.
    }
  }

  private setState(next: State): void {
    this.state = next;
    this.controls.clear();
    this.controls.enabled = next === "drive";
    this.sound.mute(next !== "drive");
    this.ui.show(next);
    this.accumulator = 0;
  }

  private begin(mode: Mode): void {
    this.configure();
    this.mode = mode;
    this.bus.reset();
    this.economy = new Economy(this.road.route, this.bus.coach.capacity, this.balance);
    this.traffic.reset(mode === "race");
    this.elapsed = 0;
    this.contacts.clear();
    this.passed.clear();
    this.lastDamage = -100;
    this.raceScore = 0;
    this.racePosition = 1;
    this.indicator = 0;
    this.shake = 0;
    this.cameraMode = 0;
    this.world.update(this.bus.s);
    this.initializedCamera = false;
    this.sound.start();
    this.setState("drive");
    if (mode !== "service") {
      this.bus.u = 6.25;
      this.bus.select("D");
    }
    if (mode === "service") this.ui.toast("OPEN DOOR TO BOARD PASSENGERS", "যাত্রী তুলতে দরজা খুলুন", true);
    if (mode === "race") this.ui.toast("HIGHWAY RACE • GO!", "হাইওয়ে রেস • শুরু!", true);
    const page = document.documentElement;
    if (!document.fullscreenElement && page.requestFullscreen) void page.requestFullscreen().catch(() => {});
  }

  private pause(): void {
    if (this.state === "drive") this.setState("pause");
  }

  private home(): void {
    this.saveBalance();
    this.setState("menu");
    this.configure();
    this.world.update(60);
    this.traffic.reset(false);
    this.cameraMode = 0;
    this.initializedCamera = false;
  }

  private resetPosition(): void {
    if (this.state !== "drive") return;
    const s = this.bus.s;
    const fleet = this.bus.coach;
    for (const offset of [0, -20, 20, -35, 35, -55, 55]) {
      const station = Math.max(20, s + offset);
      const p = this.road.profile(station);
      const lane = p.lanes === 2 ? 2.1 : 2.55;
      const safe = this.traffic.actors.every(actor => Math.abs(actor.s - station) > fleet.length / 2 + 10 || Math.abs(actor.u - lane) > 3);
      if (!safe) continue;
      this.bus.s = station;
      this.bus.u = lane;
      this.bus.speed = 0;
      this.bus.yaw = 0;
      this.bus.steering = 0;
      this.bus.lateralVelocity = 0;
      this.bus.gear = "P";
      this.contacts.clear();
      this.controls.clear();
      this.initializedCamera = false;
      this.ui.toast("VEHICLE REPOSITIONED", "বাস পুনরায় রাস্তায় রাখা হয়েছে", true);
      return;
    }
    this.ui.toast("WAIT FOR A CLEAR LANE", "রাস্তা ফাঁকা হওয়া পর্যন্ত অপেক্ষা করুন");
  }

  private action(key: string): void {
    if (this.state !== "drive") return;
    if (key === "c") {
      this.cameraMode = (this.cameraMode + 1) % 5;
      this.initializedCamera = false;
    }
    if (key === "q") this.indicator = this.indicator === 1 ? 0 : 1;
    if (key === "e") this.indicator = this.indicator === -1 ? 0 : -1;
    if (key === "x") this.indicator = this.indicator === 2 ? 0 : 2;
    if (key === "l") this.light = !this.light;
    if (key === "o") this.openDoor();
    if (key === "t") {
      this.world.setTime(this.world.mode + 1);
      this.light = this.world.mode !== 0;
      this.ui.toast(["DAY", "EVENING", "NIGHT"][this.world.mode], ["দিন", "সন্ধ্যা", "রাত"][this.world.mode], true);
    }
    if (key === "escape") this.pause();
  }

  private openDoor(): void {
    if (this.state !== "drive" || this.mode !== "service" || this.economy.doors > 0) return;
    const stop = this.economy.route.stops[this.economy.next];
    if (!stop || Math.abs(stop.s - this.bus.s) > 14 || Math.abs(this.bus.u - this.road.bayU(stop.s)) > 1.85 || Math.abs(this.bus.speed) >= 1.5) {
      this.ui.toast("STOP INSIDE THE MARKED BAY", "চিহ্নিত বাস স্টপে থামুন");
      return;
    }
    const result = this.economy.board();
    if (!result) return;
    this.bus.speed = 0;
    this.controls.clear();
    this.ui.toast(`+${result.boarded} PAX · ${result.dropped} OFF · +৳${result.fare}`, `${result.boarded} উঠেছে · ${result.dropped} নেমেছে · +৳${result.fare}`, true);
    this.saveBalance();
  }

  private checkContacts(): void {
    const touched = new Set<string>();
    let strongest = 0;
    const bus = this.bus;

    for (const wall of this.world.nearbyBarriers(bus.s)) {
      const hit = contact(bus.footprint(), wall);
      if (!hit) continue;
      const key = `wall:${wall.type}:${Math.sign(bus.u)}`;
      touched.add(key);
      const speed = bus.resolve(hit);
      if (!this.contacts.has(key)) strongest = Math.max(strongest, speed);
    }

    for (const actor of this.traffic.actors) {
      if (!actor.mesh.visible || Math.abs(actor.s - bus.s) > 22) continue;
      const hit = contact(bus.footprint(), this.traffic.footprint(actor));
      if (!hit) continue;
      const key = `vehicle:${actor.id}`;
      touched.add(key);
      const angle = this.road.yaw(actor.s);
      const speed = bus.resolve(hit, Math.sin(angle) * actor.speed * actor.direction, Math.cos(angle) * actor.speed * actor.direction);
      if (!this.contacts.has(key)) {
        strongest = Math.max(strongest, speed);
        if (speed > 2) {
          actor.stopped = 2.7;
          actor.speed *= 0.36;
        }
      }
    }

    this.contacts = touched;
    if (strongest >= 1.35 && this.elapsed - this.lastDamage > 0.7) {
      this.lastDamage = this.elapsed;
      bus.damage(strongest);
      this.shake = Math.min(0.22, 0.014 * strongest);
      this.raceScore = Math.max(0, this.raceScore - 200);
      let fine = 0;
      if (this.mode === "service") {
        fine = this.economy.charge(Math.min(12000, 250 + Math.round(strongest * 165)));
        this.saveBalance();
      }
      this.ui.toast(fine > 0 ? `IMPACT • −৳${fine}` : "VEHICLE CONTACT", fine > 0 ? `সংঘর্ষ • জরিমানা ৳${fine}` : "গাড়ির সংঘর্ষ");
    }
  }

  private tick(dt: number): void {
    this.elapsed += dt;
    const bus = this.bus;
    const previous = bus.s;
    const front = bus.coach.length / 2;

    bus.update(dt, this.input, this.economy.doors > 0);
    this.traffic.update(dt, bus);
    this.checkContacts();

    for (const signal of this.traffic.signals) {
      const line = signal.s - 5;
      if (previous + front < line && bus.s + front >= line && lightState(signal.index, this.traffic.time) === "red") {
        this.raceScore = Math.max(0, this.raceScore - 150);
        if (this.mode === "service") {
          this.economy.charge(1000);
          this.saveBalance();
          this.ui.toast("RED LIGHT • −৳1,000", "লাল সংকেত অমান্য • −৳১,০০০");
        } else {
          this.ui.toast("RED LIGHT VIOLATION", "লাল সংকেত অমান্য");
        }
      }
    }

    if (this.mode === "service") {
      const profile = this.road.profile(bus.s);
      const speeding = this.economy.update(dt, Math.abs(bus.speed) * 3.6, profile.speed);
      if (speeding > 0) {
        this.saveBalance();
        this.ui.toast(`OVERSPEED • −৳${speeding}`, `অতিরিক্ত গতি • −৳${speeding}`);
      }
      const stop = this.economy.route.stops[this.economy.next];
      if (stop && bus.s > stop.s + 42 && !this.economy.complete) {
        const fine = this.economy.skip();
        if (fine > 0) {
          this.saveBalance();
          this.ui.toast(`MISSED STOP • −৳${fine}`, `স্টপ বাদ • −৳${fine}`);
        }
      }
    }

    if (this.mode === "race") {
      this.racePosition = 1;
      for (const actor of this.traffic.actors) {
        if (actor.rival && actor.s > bus.s) this.racePosition++;
        if (
          actor.direction > 0 &&
          previous <= actor.s + 7 &&
          bus.s > actor.s + 7 &&
          bus.speed > 14 &&
          bus.speed > actor.speed + 1.5 &&
          Math.abs(actor.u - bus.u) > 2.3 &&
          !this.passed.has(actor.id) &&
          this.elapsed - this.lastDamage > 3
        ) {
          this.passed.add(actor.id);
          const points = actor.rival ? 300 : 100;
          this.raceScore += points;
          this.ui.toast(`CLEAN OVERTAKE +${points}`, `নিরাপদ ওভারটেক +${points}`, true);
        }
      }
    }

    this.blinkTime += dt;
    if (this.blinkTime >= 0.42) {
      this.blinkTime -= 0.42;
      this.blink = !this.blink;
      if (this.indicator !== 0 && this.blink) this.sound.tick();
    }

    const finished = this.mode === "service" ? this.economy.complete && this.economy.doors <= 0 : bus.s >= this.road.route.length + 60;
    if (finished || bus.health <= 0) {
      this.saveBalance();
      this.setState("result");
      this.ui.result(this.economy, bus.health <= 0, this.mode, this.racePosition, this.raceScore);
    }
  }

  private render(dt: number): void {
    const bus = this.bus;
    this.road.point(bus.s, bus.u, 0.045 + bus.bounce, this.model.root.position);
    this.model.root.rotation.copy(this.road.rotation(bus.s, bus.yaw, bus.pitch, bus.roll));
    this.model.update(bus.speed, this.state === "drive" ? dt : 0, this.input.brake > 0, this.light, this.indicator, this.blink, this.controls.steering);

    const l = bus.coach.length;
    const h = bus.coach.height;
    const root = this.model.root;
    const cockpit = this.cameraMode === 1;
    this.model.exterior.visible = !cockpit;
    this.model.cockpit.visible = cockpit;

    if (this.state === "menu") {
      this.cameraPosition.set(-11.5, h + 0.9, l * 0.83);
      this.cameraTarget.set(0, 1.85, 0);
    } else {
      switch (this.cameraMode) {
        case 1:
          this.cameraPosition.set(-0.61, 2.54, l / 2 - 1.72);
          this.cameraTarget.set(-0.61, 2.29, 44);
          break;
        case 2:
          this.cameraPosition.set(0, h + 0.6, l + 3);
          this.cameraTarget.set(0, 1.9, 0);
          break;
        case 3:
          this.cameraPosition.set(14.5, h + 1, -2.5);
          this.cameraTarget.set(0, 1.95, 0);
          break;
        case 4:
          this.cameraPosition.set(0, 3.1, -l / 2 - 0.72);
          this.cameraTarget.set(0, 2, -55);
          break;
        default:
          this.cameraPosition.set(0, h + 2.3, -l - 4.6);
          this.cameraTarget.set(0, 1.85, 9);
      }
    }

    this.cameraPosition.applyQuaternion(root.quaternion).add(root.position);
    this.cameraTarget.applyQuaternion(root.quaternion).add(root.position);

    if (!this.initializedCamera || cockpit || this.state === "menu") {
      this.cameraSmooth.copy(this.cameraPosition);
      this.initializedCamera = true;
    } else {
      this.cameraSmooth.lerp(this.cameraPosition, 1 - Math.exp(-11 * dt));
    }

    this.camera.position.copy(this.cameraSmooth);
    if (this.shake > 0.001) {
      this.camera.position.x += (Math.random() - 0.5) * this.shake;
      this.camera.position.y += (Math.random() - 0.5) * this.shake;
      this.shake *= Math.exp(-7 * dt);
    }
    this.camera.lookAt(this.cameraTarget);
    this.renderer.render(this.scene, this.camera);
  }

  private quality(dt: number): void {
    this.performanceTime += dt;
    this.frames++;
    if (this.performanceTime < 4) return;
    const fps = this.frames / this.performanceTime;
    const max = Math.min(window.devicePixelRatio, 1.3);
    const old = this.pixelRatio;
    if (fps < 35) this.pixelRatio = Math.max(Math.min(0.75, max), this.pixelRatio - 0.12);
    if (fps > 56) this.pixelRatio = Math.min(max, this.pixelRatio + 0.06);
    if (Math.abs(old - this.pixelRatio) > 0.02) this.resize();
    this.frames = 0;
    this.performanceTime = 0;
  }

  start(): void {
    requestAnimationFrame(this.frame);
  }

  private frame = (time: number): void => {
    const dt = this.previous ? Math.min(0.1, (time - this.previous) / 1000) : 0;
    this.previous = time;
    if (this.state === "drive") {
      this.input = this.controls.update(dt);
      this.accumulator += dt;
      this.world.update(this.bus.s);
      const fixed = 1 / 60;
      while (this.accumulator >= fixed && this.state === "drive") {
        this.accumulator -= fixed;
        this.tick(fixed);
      }
      this.sound.update(this.bus.rpm, this.bus.speed, this.input.throttle, this.input.brake > 0);
      this.hudTimer += dt;
      if (this.hudTimer >= 0.1) {
        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);
        this.hudTimer = 0;
      }
      this.quality(dt);
    }
    this.render(dt);
    requestAnimationFrame(this.frame);
  };
}
''',
)

# ============================================================
# MOBILE UI STYLES
# ============================================================
write(
    "src/v4/v4.css",
    r'''
:root { --v4-gold: #efc36b; --v4-green: #087858; --v4-panel: #081c22eb; }
#menu { background: rgba(3, 16, 22, .48); overflow-y: auto; touch-action: pan-y; overscroll-behavior: contain; }
.v4menu { width: min(590px, 77vw); margin-left: 5vw; padding: 20px 24px; background: rgba(5, 24, 29, .89); border-left: 4px solid var(--v4-gold); border-radius: 0 16px 16px 0; }
.v4studio { color: var(--v4-gold); font-size: 11px; font-weight: 800; letter-spacing: 3px; }
.v4menu h1 { font-size: clamp(30px, 5.4vw, 60px); font-weight: 900; margin-top: 13px; }
.v4menu h2 { font-size: clamp(13px, 2.1vw, 23px); margin-bottom: 15px; color: #e9eee9; }
.v4choices { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 8px; }
.v4choices label { display: flex; flex-direction: column; gap: 5px; min-width: 0; }
.v4choices span { font-weight: 800; font-size: 11px; color: var(--v4-gold); }
.v4choices select { width: 100%; min-width: 0; height: 43px; border: 1px solid #477468; border-radius: 8px; padding: 7px; background: #122f34; color: #f4f4ea; font-size: clamp(11px, 1.6vw, 15px); font-family: inherit; touch-action: manipulation; }
#v4spec { color: #b3d2ca; font-size: 12px; margin: 10px 0; }
.v4modes { display: flex; flex-wrap: wrap; gap: 6px; }
.v4modes button { font-size: clamp(11px, 1.4vw, 14px); padding-inline: 14px; }
#v4service { flex: 1 1 100%; font-weight: 900; letter-spacing: .5px; }
#v4drive { flex: 1; }
#v4race { background: #a23535; border-color: #d96a5b; flex: 1; }
#v4language { background: #19383e; }
#v4info { position: absolute; left: max(12px, env(safe-area-inset-left)); top: 93px; width: max-content; max-width: 32vw; padding: 7px 12px; border-radius: 8px; border-left: 3px solid var(--v4-gold); background: var(--v4-panel); font-size: 11px; line-height: 1.48; font-variant-numeric: tabular-nums; }
#v4money { color: #68e7ae; font-size: 17px; }
#v4next { color: var(--v4-gold); font-weight: 700; }
#v4health { color: #d6e6df; }
#v4extras { position: absolute; display: flex; gap: 4px; right: max(12px, env(safe-area-inset-right)); top: 64px; }
#v4extras button { min-width: 42px; min-height: 40px; font-size: 12px; padding: 6px 8px; background: #10272edc; pointer-events: auto; }
#v4extras .lit { background: #c28c2d; color: #071b1b; border-color: #f8d785; }
#v4door { position: absolute; right: max(17px, env(safe-area-inset-right)); bottom: calc(clamp(100px, 33vh, 180px) + 26px); min-width: 92px; background: #79532e; border-color: #d6ae6c; pointer-events: auto; }
#v4door.ready { background: #077c55; border: 2px solid #61e8af; }
#v4toast { position: absolute; left: 50%; top: 37%; transform: translate(-50%, -50%); max-width: 55vw; background: #952f2ceb; color: #fff2e6; padding: 9px 15px; border-radius: 8px; font-size: clamp(11px, 1.7vw, 15px); line-height: 1.35; font-weight: 800; text-align: center; pointer-events: none; }
#v4toast.good { background: #087653ed; border: 1px solid #75cda2; }
#v4result { justify-content: center; background: #05161ce0; z-index: 15; }
.v4card { width: min(440px, 88vw); max-height: 92vh; overflow-y: auto; touch-action: pan-y; background: #102c32; border-top: 4px solid var(--v4-gold); border-radius: 14px; text-align: center; padding: 20px 25px; }
.v4card h2 { margin: 14px 0; }
#v4resultRows { margin-bottom: 15px; }
#v4resultRows > div { display: flex; justify-content: space-between; gap: 20px; border-bottom: 1px solid #ffffff20; padding: 7px 0; font-size: 14px; }
#v4resultRows strong { color: #7de3af; }
#v4resultRows > div:nth-child(4) strong { color: #ff9d87; }
@media (max-height: 450px) {
  .v4menu { padding: 13px 17px; }
  .v4menu h1 { margin-top: 7px; font-size: 34px; }
  .v4menu h2 { margin-bottom: 8px; }
  .v4choices select { height: 37px; }
  .v4modes button { min-height: 39px; }
  #v4spec { margin: 6px 0; }
  #v4info { top: 84px; line-height: 1.28; font-size: 10px; padding: 5px 8px; }
  #v4money { font-size: 14px; }
  #v4extras { top: 58px; }
  #v4extras button { min-width: 37px; min-height: 36px; font-size: 10px; }
  #v4door { min-height: 40px; }
  .v4card { padding: 12px 18px; }
  #v4resultRows > div { padding: 4px 0; font-size: 12px; }
}
@media (max-height: 350px) {
  #menu { align-items: flex-start; }
  .v4menu { margin-block: 6px; }
  .v4studio { font-size: 9px; }
  #v4info { top: 76px; line-height: 1.17; font-size: 9px; }
  #v4extras { top: 56px; }
  #v4toast { top: 48%; }
}
@media (max-width: 700px) {
  #roadStatus { top: 103px; font-size: 10px; }
  .v4menu { width: 88vw; }
  #v4extras button { min-width: 34px; padding: 5px; }
  #v4info { max-width: 30vw; }
}
''',
)

# ============================================================
# V4 APPLICATION ENTRY
# ============================================================
write(
    "src/main.ts",
    r'''
import "./style.css";
import "./v4/v4.css";
import { Simulation } from "./v4/Simulation";

try {
  const game = new Simulation();
  game.start();
} catch (error) {
  console.error("Project Shapla V4 initialization failed:", error);
  const screen = document.createElement("section");
  screen.style.cssText = [
    "position:fixed",
    "inset:0",
    "z-index:100",
    "display:grid",
    "place-items:center",
    "padding:25px",
    "text-align:center",
    "background:#081a20",
    "color:#f5f3e9",
    "font-family:sans-serif",
  ].join(";");
  const description = error instanceof Error ? error.message : String(error);
  screen.textContent = "Project Shapla V4 could not start. Please check WebGL 2 support. " + description;
  document.body.appendChild(screen);
}
''',
)

# ============================================================
# REGRESSION TESTS
# ============================================================
write(
    "src/testing/v4.test.ts",
    r'''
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
  it("has a two-lane open regional section", () => {
    expect(road.profile(10500).lanes).toBe(2);
    expect(road.profile(10500).rail).toBe(false);
    expect(road.profile(10500).divider).toBe(false);
  });
  it("generates no invisible regional barriers", () => {
    for (const side of [-1, 0, 1] as const) {
      expect(barrierSegment(road, 10500, 10503, side)).toBeNull();
    }
  });
  it("creates physical barriers on divided roads", () => {
    expect(barrierSegment(road, 4002, 4005, 0)).not.toBeNull();
    expect(barrierSegment(road, 4002, 4005, 1)).not.toBeNull();
  });
  it("widens the terminal boarding area", () => {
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
''',
)

# ============================================================
# SOURCE SAFETY AND BACKUP
# ============================================================
banner("VALIDATING GENERATED FILE PATHS")
for name, content in FILES.items():
    path = ROOT / name
    if path.is_symlink():
        fail(f"Refusing to replace symlink: {name}")
    destination = path.resolve()
    if ROOT not in destination.parents:
        fail(f"Unsafe target path: {name}")
    if path.exists() and not path.is_file():
        fail(f"Target is not a regular file: {name}")
    if not content.strip():
        fail(f"Generated an empty file: {name}")
    print("UPDATE" if path.exists() else "NEW", name)

banner("CREATING TIMESTAMPED SOURCE BACKUP")
BACKUP.mkdir(parents=True, exist_ok=False)
existing = []
created = []
hashes = {}

for name in FILES:
    original = ROOT / name
    if original.is_file():
        backup_file = BACKUP / "original" / name
        backup_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, backup_file)
        original_hash = checksum(original)
        backup_hash = checksum(backup_file)
        if original_hash != backup_hash:
            fail(f"Backup integrity check failed: {name}")
        hashes[name] = backup_hash
        existing.append(name)
    else:
        created.append(name)

manifest = {
    "project": str(ROOT),
    "version": VERSION,
    "timestamp": STAMP,
    "existing": existing,
    "created": created,
    "sha256": hashes,
}
(BACKUP / "restore-manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)

RESTORE = r'''#!/usr/bin/env python3
from pathlib import Path
from datetime import datetime
import hashlib, shutil, json, sys

BACKUP = Path(__file__).resolve().parent
manifest = json.loads((BACKUP / "restore-manifest.json").read_text(encoding="utf-8"))
ROOT = Path(manifest["project"]).resolve()
if not (ROOT / "package.json").is_file():
    sys.exit("Original game directory is missing.")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for name in manifest["existing"]:
    source = BACKUP / "original" / name
    if not source.is_file():
        sys.exit("Missing backup: " + name)
    if digest(source) != manifest["sha256"][name]:
        sys.exit("Backup checksum mismatch: " + name)

archive = BACKUP / ("archived-V4-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
archive.mkdir(parents=True, exist_ok=False)

for name in manifest["existing"] + manifest["created"]:
    source = ROOT / name
    if source.is_file():
        dest = archive / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)

for name in manifest["existing"]:
    source = BACKUP / "original" / name
    dest = ROOT / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
    print("RESTORED:", name)

for name in manifest["created"]:
    source = ROOT / name
    if source.is_file():
        dest = archive / "removed-from-runtime" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(dest))
        print("ARCHIVED:", name)

print("Original runtime restored.")
'''

restore = BACKUP / "restore.py"
restore.write_text(RESTORE.strip() + "\n", encoding="utf-8")
restore.chmod(0o755)
print("Verified backup created at:", BACKUP)

# ============================================================
# INSTALL FILES
# ============================================================
def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name("." + path.name + ".v4-writing")
    temp.write_text(content, encoding="utf-8")
    os.replace(temp, path)


banner("INSTALLING PROJECT SHAPLA V4 FILES")
try:
    for name, content in FILES.items():
        if name == "src/main.ts":
            continue
        atomic_write(ROOT / name, content)
        print("INSTALLED:", name)
    atomic_write(ROOT / "src/main.ts", FILES["src/main.ts"])
    print("ACTIVATED: src/main.ts")
except Exception as error:
    print("\nInstallation stopped:", error)
    print(f'Manual restore command: python3 "{restore}"')
    sys.exit(1)

# ============================================================
# BUILD AND TEST VALIDATION
# ============================================================
def run_logged(command, filename):
    log_path = BACKUP / filename
    print("\nCOMMAND:", " ".join(command))
    print("LOG:", log_path)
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
    with log_path.open("w", encoding="utf-8") as log:
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="")
            log.write(line)
    return process.wait()


banner("VERIFYING TYPESCRIPT AND VITE PRODUCTION BUILD")
build_result = run_logged([npm, "run", "build"], "npm-build.log")
if build_result != 0:
    banner("V4 PRODUCTION BUILD FAILED")
    print("All installed source files were retained.")
    print("Build log:", BACKUP / "npm-build.log")
    print(f'Optional manual restore: python3 "{restore}"')
    sys.exit(1)

banner("PRODUCTION BUILD PASSED")
test_status = "Not configured"
if "test" in package.get("scripts", {}):
    banner("RUNNING V4 REGRESSION TESTS")
    test_result = run_logged([npm, "test"], "npm-test.log")
    test_status = "PASSED" if test_result == 0 else "FAILED — source retained"

banner("PROJECT SHAPLA V4 INSTALLATION REPORT")
print("Production build: PASSED")
print("Automated tests:", test_status)
print("Backup:", BACKUP)
print("\nNext steps:")
print("  npm run dev")
print("  git add src/ vite.config.ts upgrade_v4.py")
print('  git commit -m "V4: Roads of Bangladesh, fleet and contact physics"')
print("  git push origin main")
