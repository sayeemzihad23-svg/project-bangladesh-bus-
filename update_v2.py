from pathlib import Path
from datetime import datetime
import shutil
import subprocess
import sys
import json

ROOT = Path(__file__).resolve().parent
BACKUP = ROOT.parent / (
    ROOT.name + "-backup-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
)

REQUIRED = [
    "package.json",
    "index.html",
    "src/main.ts",
    "src/core/Game.ts",
    "src/controls/TouchControls.ts",
    "src/physics/VehiclePhysics.ts",
    "src/vehicles/BusConfig.ts",
    "src/vehicles/BusModel.ts",
    "src/rendering/Renderer.ts",
    "src/audio/AudioEngine.ts",
    "src/ui/Interface.ts",
]

print("=" * 64)
print("  PROJECT SHAPLA — HIGHWAY RUSH V2")
print("  Bangladesh Ultimate Highway Bus Simulator")
print("=" * 64)

missing = [name for name in REQUIRED if not (ROOT / name).exists()]
if missing:
    print("\nERROR: Required project files are missing:")
    for name in missing:
        print("  -", name)
    print("\nPlace update_v2.py inside the existing project root.")
    sys.exit(1)

package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
if "three" not in package.get("dependencies", {}):
    print("ERROR: Three.js dependency was not found.")
    sys.exit(1)

FILES = {}


def add(name, content):
    FILES[name] = content.strip() + "\n"


# ============================================================
# ROAD MATHEMATICS
# ============================================================
add(
    "src/roads/HighwayMath.ts",
    r'''
import * as THREE from "three";

export const ROAD_END = 3350;
export const START_S = 60;
export const FINISH_S = 3060;
export const INNER_LANE = 2.45;
export const OUTER_LANE = 6.65;
export const DIVIDER_EDGE = 0.38;
export const GUARD_EDGE = 9.1;

export const clamp = (value: number, min: number, max: number) =>
  Math.max(min, Math.min(max, value));

export function roadYaw(s: number): number {
  return (
    0.39 * Math.sin(s / 116) +
    0.18 * Math.sin(s / 55) +
    0.11 * Math.sin(s / 230)
  );
}

export function curvature(s: number): number {
  return (
    (0.39 / 116) * Math.cos(s / 116) +
    (0.18 / 55) * Math.cos(s / 55) +
    (0.11 / 230) * Math.cos(s / 230)
  );
}

export function roadBank(s: number): number {
  return clamp(-curvature(s) * 7.2, -0.055, 0.055);
}

export const BRIDGES = [810, 1900, 2730];

export function isBridge(s: number): boolean {
  return BRIDGES.some((center) => Math.abs(s - center) < 65);
}

export function roadHeight(s: number): number {
  let h = 1.1 * Math.sin(s / 135) + 0.55 * Math.sin(s / 67);
  for (const center of BRIDGES) {
    const distance = Math.abs(s - center);
    if (distance < 145) {
      h += 3.9 * (0.5 + 0.5 * Math.cos((Math.PI * distance) / 145));
    }
  }
  return h;
}

export function roadSlope(s: number): number {
  return Math.atan(roadHeight(s + 0.5) - roadHeight(s - 0.5));
}

const maxSample = ROAD_END + 400;
const xs = new Float64Array(maxSample + 1);
const zs = new Float64Array(maxSample + 1);

for (let i = 1; i <= maxSample; i++) {
  const angle = roadYaw(i - 0.5);
  xs[i] = xs[i - 1] + Math.sin(angle);
  zs[i] = zs[i - 1] + Math.cos(angle);
}

export function roadPoint(
  s: number,
  u = 0,
  h = 0,
  out = new THREE.Vector3()
): THREE.Vector3 {
  const sample = clamp(s, 0, maxSample - 1.001);
  const i = Math.floor(sample);
  const f = sample - i;
  const yaw = roadYaw(s);

  let x = xs[i] + (xs[i + 1] - xs[i]) * f;
  let z = zs[i] + (zs[i + 1] - zs[i]) * f;

  if (s < 0) {
    x += Math.sin(roadYaw(0)) * s;
    z += Math.cos(roadYaw(0)) * s;
  }

  return out.set(
    x + Math.cos(yaw) * u,
    roadHeight(s) + Math.tan(roadBank(s)) * u + h,
    z - Math.sin(yaw) * u
  );
}

export function roadRotation(
  s: number,
  relativeYaw = 0,
  pitch = 0,
  roll = 0
): THREE.Euler {
  return new THREE.Euler(
    -roadSlope(s) + pitch,
    roadYaw(s) + relativeYaw,
    roadBank(s) + roll,
    "YXZ"
  );
}
''',
)

# ============================================================
# SIGNAL CONTROLLER
# ============================================================
add(
    "src/roads/TrafficSignals.ts",
    r'''
import * as THREE from "three";
import { roadPoint, roadYaw } from "./HighwayMath";

export type SignalColor = "red" | "yellow" | "green";
export const SIGNALS = [340, 690, 1190, 1640, 2210, 2880];

export function signalColor(index: number, time: number): SignalColor {
  const cycle = (time + index * 7.5) % 39;
  if (cycle < 17) return "green";
  if (cycle < 20) return "yellow";
  return "red";
}

export function stopLine(signalS: number, direction: number): number {
  return signalS - direction * 4.5;
}

interface SignalMesh {
  index: number;
  lamps: THREE.MeshBasicMaterial[];
}

export class TrafficSignals {
  time = 0;
  private items: SignalMesh[] = [];

  constructor(scene: THREE.Scene) {
    const poleGeo = new THREE.CylinderGeometry(0.085, 0.1, 5.8, 7);
    const boxGeo = new THREE.BoxGeometry(0.71, 1.85, 0.38);
    const lampGeo = new THREE.SphereGeometry(0.2, 10, 7);
    const poleMat = new THREE.MeshLambertMaterial({ color: 0x525b55 });
    const housing = new THREE.MeshLambertMaterial({ color: 0x101618 });

    SIGNALS.forEach((s, index) => {
      for (const dir of [1, -1]) {
        for (const laneSide of [0.65, 9.5]) {
          const group = new THREE.Group();
          group.position.copy(roadPoint(s, laneSide * dir));
          group.rotation.y = roadYaw(s) + (dir < 0 ? Math.PI : 0);

          const pole = new THREE.Mesh(poleGeo, poleMat);
          pole.position.y = 2.9;

          const body = new THREE.Mesh(boxGeo, housing);
          body.position.y = 5.05;

          group.add(pole, body);

          const lamps: THREE.MeshBasicMaterial[] = [];
          for (let i = 0; i < 3; i++) {
            const material = new THREE.MeshBasicMaterial({ color: 0x18231e });
            const lamp = new THREE.Mesh(lampGeo, material);
            lamp.position.set(0, 5.59 - i * 0.54, -0.21);
            group.add(lamp);
            lamps.push(material);
          }

          this.items.push({ index, lamps });
          scene.add(group);
        }
      }
    });

    this.update(0);
  }

  update(dt: number): void {
    this.time += dt;
    for (const item of this.items) {
      const state = signalColor(item.index, this.time);
      item.lamps[0].color.setHex(state === "red" ? 0xff231c : 0x3a1111);
      item.lamps[1].color.setHex(state === "yellow" ? 0xffc400 : 0x392c09);
      item.lamps[2].color.setHex(state === "green" ? 0x15ff75 : 0x0d311c);
    }
  }

  next(
    s: number,
    direction: number
  ): { distance: number; color: SignalColor } | null {
    let nearest = Infinity;
    let color: SignalColor = "green";

    SIGNALS.forEach((position, index) => {
      const distance = (stopLine(position, direction) - s) * direction;
      if (distance >= 0 && distance < nearest) {
        nearest = distance;
        color = signalColor(index, this.time);
      }
    });

    return Number.isFinite(nearest) ? { distance: nearest, color } : null;
  }

  crossedRed(previousS: number, nextS: number): boolean {
    if (nextS <= previousS) return false;
    return SIGNALS.some((s, index) => {
      const line = stopLine(s, 1);
      return (
        previousS < line &&
        nextS >= line &&
        signalColor(index, this.time) === "red"
      );
    });
  }

  reset(): void {
    this.time = 0;
    this.update(0);
  }
}
''',
)

# ============================================================
# HIGHWAY GEOMETRY AND ENVIRONMENT STREAMING
# ============================================================
add(
    "src/roads/HighwayWorld.ts",
    r'''
import * as THREE from "three";
import {
  roadPoint,
  roadYaw,
  roadRotation,
  isBridge,
  ROAD_END,
} from "./HighwayMath";
import { SIGNALS, stopLine } from "./TrafficSignals";

const CHUNK_SIZE = 100;

interface InstanceData {
  matrix: THREE.Matrix4;
  color: number;
}

function randomSource(seed: number): () => number {
  let state = Math.abs(seed * 7717 + 93217) || 1;
  return () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
}

export class HighwayWorld {
  private chunks = new Map<number, THREE.Group>();
  private boxGeometry = new THREE.BoxGeometry(1, 1, 1);
  private crownGeometry = new THREE.IcosahedronGeometry(1, 0);
  private instanceMaterial = new THREE.MeshLambertMaterial({ color: 0xffffff });
  private roadMaterial = new THREE.MeshLambertMaterial({
    vertexColors: true,
    side: THREE.DoubleSide,
  });

  constructor(private scene: THREE.Scene) {
    this.scene.background = new THREE.Color(0x9dcadd);
    this.scene.fog = new THREE.Fog(0xc4d9df, 110, 330);
    this.update(60);
  }

  update(playerS: number): void {
    const current = Math.floor(playerS / CHUNK_SIZE);
    const first = Math.max(-1, current - 3);
    const last = Math.min(Math.ceil(ROAD_END / CHUNK_SIZE), current + 4);

    for (const [index, group] of this.chunks) {
      if (index < first || index > last) {
        this.disposeChunk(group);
        this.chunks.delete(index);
      }
    }

    for (let index = first; index <= last; index++) {
      if (!this.chunks.has(index)) {
        const group = this.buildChunk(index);
        this.chunks.set(index, group);
        this.scene.add(group);
      }
    }
  }

  private disposeChunk(group: THREE.Group): void {
    this.scene.remove(group);
    group.traverse((object) => {
      if (object instanceof THREE.InstancedMesh) {
        object.dispose();
        return;
      }
      if (object instanceof THREE.Mesh) {
        if (object.userData.generatedGeometry) {
          object.geometry.dispose();
        }
        if (object.userData.generatedSign) {
          const material = object.material as THREE.MeshBasicMaterial;
          material.map?.dispose();
          material.dispose();
        }
      }
    });
  }

  private buildChunk(index: number): THREE.Group {
    const group = new THREE.Group();
    const start = index * CHUNK_SIZE;
    const end = start + CHUNK_SIZE;
    const random = randomSource(index + 19);
    const boxes: InstanceData[] = [];
    const crowns: InstanceData[] = [];
    const dummy = new THREE.Object3D();

    const instance = (
      list: InstanceData[],
      s: number,
      u: number,
      h: number,
      w: number,
      height: number,
      length: number,
      color: number,
      followRoad = true,
      extraYaw = 0
    ) => {
      dummy.position.copy(roadPoint(s, u, h));
      if (followRoad) {
        dummy.rotation.copy(roadRotation(s, extraYaw));
      } else {
        dummy.rotation.set(0, roadYaw(s) + extraYaw, 0);
      }
      dummy.scale.set(w, height, length);
      dummy.updateMatrix();
      list.push({ matrix: dummy.matrix.clone(), color });
    };

    const box = (
      s: number,
      u: number,
      h: number,
      w: number,
      height: number,
      length: number,
      color: number,
      followRoad = true,
      extraYaw = 0
    ) => {
      instance(boxes, s, u, h, w, height, length, color, followRoad, extraYaw);
    };

    const positions: number[] = [];
    const colors: number[] = [];

    const strip = (
      s1: number,
      s2: number,
      u1: number,
      u2: number,
      height: number,
      color: number
    ) => {
      const a = roadPoint(s1, u1, height);
      const b = roadPoint(s2, u1, height);
      const c = roadPoint(s1, u2, height);
      const d = roadPoint(s2, u2, height);
      const shade = new THREE.Color(color);
      for (const point of [a, b, c, b, d, c]) {
        positions.push(point.x, point.y, point.z);
        colors.push(shade.r, shade.g, shade.b);
      }
    };

    for (let s = start; s < end; s += 2.5) {
      const next = s + 2.5;
      strip(s, next, -9.35, 9.35, 0, 0x44494b);
      const bridge = isBridge(s + 1);

      for (const dir of [-1, 1]) {
        const u = dir;
        strip(s, next, 8.56 * u, 8.72 * u, 0.025, 0xf6f3d8);
        strip(s, next, 0.52 * u, 0.67 * u, 0.025, 0xe4ba50);
        if (Math.floor(s / 5) % 2 === 0) {
          strip(s, next, 4.45 * u, 4.59 * u, 0.026, 0xf5f2e3);
        }
        strip(
          s,
          next,
          9.35 * u,
          11.2 * u,
          0.025,
          bridge ? 0xa5a6a2 : 0xb3a894
        );
        if (!bridge) {
          strip(
            s,
            next,
            11.2 * u,
            115 * u,
            -0.18,
            index % 3 === 0 ? 0x82a950 : 0x729943
          );
        } else {
          strip(s, next, 11.2 * u, 125 * u, -5.2, 0x548e9b);
        }
      }

      box(
        s + 1.25,
        0,
        0.35,
        0.75,
        0.7,
        2.56,
        Math.floor(s / 5) % 2 ? 0xe6e2ce : 0x383c3c
      );
    }

    for (let s = start; s < end; s += 5) {
      for (const side of [-1, 1]) {
        box(s + 2.5, side * 9.32, 0.8, 0.17, 0.16, 5.18, 0xb9c1c0);
        box(s + 2.5, side * 9.32, 0.48, 0.15, 0.92, 0.16, 0x788584);
        if (isBridge(s)) {
          box(s + 2.5, side * 9.32, 1.12, 0.13, 0.12, 5.18, 0xd5d9da);
        }
      }
    }

    for (const signal of SIGNALS) {
      for (const dir of [1, -1]) {
        const line = stopLine(signal, dir);
        if (line >= start && line < end) {
          strip(line - 0.3, line + 0.3, 0.7 * dir, 8.65 * dir, 0.042, 0xffffff);
          for (let i = 0; i < 8; i++) {
            strip(
              signal - 1.3,
              signal + 1.3,
              (0.85 + i * 0.98) * dir,
              (1.35 + i * 0.98) * dir,
              0.04,
              0xe8e7d9
            );
          }
        }
      }
    }

    for (let i = 0; i < 18; i++) {
      const s = start + random() * 100;
      if (isBridge(s)) continue;
      const side = random() > 0.5 ? 1 : -1;
      const u = side * (15 + random() * 40);
      const size = 0.7 + random() * 1.25;
      box(s, u, 2.3 * size, 0.44 * size, 4.8 * size, 0.44 * size, 0x624d31, false);
      instance(
        crowns,
        s,
        u,
        5.6 * size,
        2.5 * size,
        2.9 * size,
        2.55 * size,
        random() > 0.5 ? 0x2e7139 : 0x467d35,
        false
      );
    }

    for (let i = 0; i < 4; i++) {
      const s = start + 12.5 + i * 25;
      if (isBridge(s)) continue;
      box(s, 13.2, 4.8, 0.24, 9.6, 0.24, 0x898d82, false);
      box(s, 13.2, 8.9, 2.65, 0.17, 0.22, 0x4a514b, false);
      for (const offset of [-0.93, 0.93]) {
        box(s, 13.2 + offset, 9.12, 0.15, 0.34, 0.16, 0xe3e8e3, false);
      }
    }

    for (let i = 0; i < 4; i++) {
      const s = start + 12 + i * 23;
      if (isBridge(s)) continue;
      for (const side of [-1, 1]) {
        const u = side * (39 + random() * 28);
        box(
          s,
          u,
          -0.08,
          34,
          0.08,
          21,
          [0xa0b949, 0x95b742, 0x769e37, 0xb9bd56][Math.floor(random() * 4)]
        );
      }
    }

    if (index % 4 === 1 || index % 5 === 0) {
      for (let i = 0; i < 5; i++) {
        const s = start + 9 + i * 17;
        if (isBridge(s)) continue;
        const side = index % 2 ? 1 : -1;
        const u = side * (18.5 + random() * 4);
        const walls = [0xd6bc8f, 0x89a89a, 0xc8bcaf, 0xbfa383];
        box(
          s,
          u,
          1.85,
          6.2,
          3.7,
          7.8,
          walls[Math.floor(random() * walls.length)],
          false
        );
        box(s, u, 3.86, 7.6, 0.3, 8.7, i % 2 ? 0x9c4939 : 0x687a81, false);
        box(s, u - side * 3.14, 1.35, 0.12, 2.7, 2.1, 0x39433b, false);
        box(
          s,
          u - side * 3.65,
          2.95,
          1.3,
          0.14,
          7.6,
          i % 2 ? 0x176844 : 0xa93732,
          false
        );
      }
    }

    if (index >= 0) {
      const ms = start + 6;
      box(ms, 11.85, 0.62, 0.7, 1.24, 0.36, 0xf3f2da, false);
      box(ms, 11.85, 1.25, 0.71, 0.33, 0.37, 0x126745, false);
      this.addSign(
        group,
        ms,
        11.85,
        0.7,
        0.64,
        0.55,
        `${Math.floor(ms / 1000)}.${Math.floor(ms / 100) % 10}`,
        "",
        true
      );
    }

    if (index >= 0 && index % 3 === 0) {
      const s = start + 48;
      box(s, 11.9, 3.4, 0.19, 6.8, 0.19, 0x82918b, false);
      this.addSign(
        group,
        s,
        11.9,
        5.8,
        6.4,
        2.4,
        isBridge(s + 150) ? "BRIDGE AHEAD" : "SHAPLA HIGHWAY",
        isBridge(s + 150) ? "সামনে সেতু" : "নিরাপদে গাড়ি চালান"
      );
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(positions, 3)
    );
    geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    geometry.computeVertexNormals();

    const road = new THREE.Mesh(geometry, this.roadMaterial);
    road.userData.generatedGeometry = true;
    group.add(road);

    const addInstances = (
      geometry: THREE.BufferGeometry,
      items: InstanceData[]
    ) => {
      if (items.length === 0) return;
      const mesh = new THREE.InstancedMesh(
        geometry,
        this.instanceMaterial,
        items.length
      );
      items.forEach((item, i) => {
        mesh.setMatrixAt(i, item.matrix);
        mesh.setColorAt(i, new THREE.Color(item.color));
      });
      mesh.computeBoundingSphere();
      group.add(mesh);
    };

    addInstances(this.boxGeometry, boxes);
    addInstances(this.crownGeometry, crowns);
    return group;
  }

  private addSign(
    group: THREE.Group,
    s: number,
    u: number,
    y: number,
    width: number,
    height: number,
    title: string,
    subtitle: string,
    milestone = false
  ): void {
    const canvas = document.createElement("canvas");
    canvas.width = milestone ? 128 : 512;
    canvas.height = milestone ? 96 : 192;
    const ctx = canvas.getContext("2d")!;

    ctx.fillStyle = milestone ? "#f1efda" : "#08623c";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = milestone ? "#0b5739" : "#ffffff";
    ctx.lineWidth = 6;
    ctx.strokeRect(5, 5, canvas.width - 10, canvas.height - 10);

    ctx.textAlign = "center";
    ctx.fillStyle = milestone ? "#143b2d" : "#ffffff";
    ctx.font = milestone ? "bold 38px Arial" : "bold 39px Arial";
    ctx.fillText(
      title,
      canvas.width / 2,
      milestone ? 61 : 76,
      canvas.width - 26
    );

    if (subtitle) {
      ctx.font = "bold 36px sans-serif";
      ctx.fillText(subtitle, canvas.width / 2, 145, canvas.width - 25);
    }

    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;

    const sign = new THREE.Mesh(
      new THREE.PlaneGeometry(width, height),
      new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide })
    );
    sign.position.copy(roadPoint(s - 0.23, u, y));
    sign.rotation.y = roadYaw(s) + Math.PI;
    sign.userData.generatedGeometry = true;
    sign.userData.generatedSign = true;
    group.add(sign);
  }
}
''',
)

# ============================================================
# VEHICLE DYNAMICS
# ============================================================
add(
    "src/vehicles/HighwayDynamics.ts",
    r'''
import { VehiclePhysics, type DriverInput } from "../physics/VehiclePhysics";
import {
  START_S,
  OUTER_LANE,
  ROAD_END,
  curvature,
  roadSlope,
  clamp,
} from "../roads/HighwayMath";

export class HighwayDynamics extends VehiclePhysics {
  s = START_S;
  u = OUTER_LANE;
  relativeYaw = 0;
  pitch = 0;
  roll = 0;
  bounce = 0;
  pitchVelocity = 0;
  rollVelocity = 0;
  bounceVelocity = 0;
  stall = 0;
  spin = 0;
  lateralImpulse = 0;
  previousS = START_S;
  health = 100;
  private steering = 0;

  override reset(): void {
    super.reset();
    this.s = START_S;
    this.u = OUTER_LANE;
    this.previousS = START_S;
    this.relativeYaw = 0;
    this.pitch = 0;
    this.roll = 0;
    this.bounce = 0;
    this.pitchVelocity = 0;
    this.rollVelocity = 0;
    this.bounceVelocity = 0;
    this.stall = 0;
    this.spin = 0;
    this.lateralImpulse = 0;
    this.health = 100;
    this.distance = 0;
    this.steering = 0;
  }

  highwayStep(dt: number, input: DriverInput): void {
    this.previousS = this.s;
    this.stall = Math.max(0, this.stall - dt);

    const previousSpeed = this.speed;
    const absoluteSpeed = Math.abs(this.speed);
    const steeringResponse = 7.5 / (1 + absoluteSpeed * 0.035);
    this.steering +=
      (input.steering - this.steering) * Math.min(1, steeringResponse * dt);

    const throttle = this.stall > 0 || this.health <= 0 ? 0 : input.throttle;
    const processed: DriverInput = {
      throttle,
      brake: this.health <= 0 ? 1 : input.brake,
      steering: this.steering,
    };

    this.heading = this.relativeYaw;
    super.update(dt, processed, false, false);

    if (this.selector !== "P") {
      this.speed -= 9.81 * Math.sin(roadSlope(this.s)) * dt;
      if (input.brake > 0.8 && Math.abs(this.speed) < 0.15) {
        this.speed = 0;
      }
    }

    this.speed = clamp(this.speed, -3.34, 30.56);

    const roadFactor = clamp(1 - curvature(this.s) * this.u, 0.85, 1.15);
    const travel = (this.speed * Math.cos(this.relativeYaw) * dt) / roadFactor;
    this.s = clamp(this.s + travel, 15, ROAD_END - 10);

    this.relativeYaw = this.heading - curvature(this.s) * travel + this.spin * dt;
    this.relativeYaw = clamp(this.relativeYaw, -1.15, 1.15);

    this.u +=
      Math.sin(this.relativeYaw) * this.speed * dt + this.lateralImpulse * dt;
    this.spin *= Math.exp(-3.1 * dt);
    this.lateralImpulse *= Math.exp(-3.6 * dt);

    const acceleration = (this.speed - previousSpeed) / Math.max(dt, 0.001);
    const lateralAcceleration =
      (this.speed * this.speed * Math.tan(this.steeringAngle)) / 6.1;

    const targetPitch = clamp(-acceleration * 0.008, -0.04, 0.074);
    const targetRoll = clamp(-lateralAcceleration * 0.012, -0.105, 0.105);

    this.pitchVelocity +=
      ((targetPitch - this.pitch) * 45 - this.pitchVelocity * 8) * dt;
    this.pitch += this.pitchVelocity * dt;

    this.rollVelocity +=
      ((targetRoll - this.roll) * 35 - this.rollVelocity * 7) * dt;
    this.roll += this.rollVelocity * dt;

    const roadNoise =
      Math.sin(this.s * 1.7) * 0.006 * Math.min(1, absoluteSpeed / 12);
    this.bounceVelocity +=
      ((roadNoise - this.bounce) * 85 - this.bounceVelocity * 10) * dt;
    this.bounce += this.bounceVelocity * dt;

    if (this.stall > 0) {
      this.rpm = 0;
    }
    if (this.s <= 15.01 && this.speed < 0) {
      this.speed = 0;
    }
    if (this.s >= ROAD_END - 10 && this.speed > 0) {
      this.speed = 0;
    }
  }

  impact(
    energy: number,
    lateralDirection: number,
    longitudinalDirection: number
  ): void {
    const damage = clamp(
      Math.pow(Math.max(0, energy - 1.2), 1.35) * 0.85,
      0,
      100
    );
    this.health = Math.max(0, this.health - damage);
    this.speed =
      this.speed * 0.42 + longitudinalDirection * Math.min(3.8, energy * 0.18);
    this.lateralImpulse += lateralDirection * Math.min(4.5, energy * 0.2);
    this.spin += lateralDirection * Math.min(0.7, energy * 0.03);
    this.bounceVelocity += Math.min(1.2, energy * 0.06);

    if (energy > 6) {
      this.stall = Math.max(this.stall, Math.min(4.5, 0.8 + energy * 0.1));
    }

    if (this.health <= 0) {
      this.speed = 0;
      this.selector = "P";
    }
  }
}
''',
)

# ============================================================
# PROCEDURAL TRAFFIC VEHICLES
# ============================================================
add(
    "src/traffic/TrafficModels.ts",
    r'''
import * as THREE from "three";

export type TrafficKind =
  | "rickshaw"
  | "easybike"
  | "cng"
  | "car"
  | "truck"
  | "bus";

export interface VehicleSpec {
  length: number;
  width: number;
  speed: number;
  acceleration: number;
}

export const SPECS: Record<TrafficKind, VehicleSpec> = {
  rickshaw: { length: 2.8, width: 1.25, speed: 4.6, acceleration: 0.75 },
  easybike: { length: 3.1, width: 1.45, speed: 7.5, acceleration: 1.0 },
  cng: { length: 3.2, width: 1.42, speed: 10.8, acceleration: 1.55 },
  car: { length: 4.5, width: 1.85, speed: 23, acceleration: 2.6 },
  truck: { length: 8.8, width: 2.45, speed: 15.5, acceleration: 0.95 },
  bus: { length: 11.7, width: 2.5, speed: 22, acceleration: 1.65 },
};

const geometry = new THREE.BoxGeometry(1, 1, 1);
const wheelGeometry = new THREE.CylinderGeometry(1, 1, 1, 10);
const materials = new Map<number, THREE.MeshLambertMaterial>();

function material(color: number): THREE.MeshLambertMaterial {
  let value = materials.get(color);
  if (!value) {
    value = new THREE.MeshLambertMaterial({ color });
    materials.set(color, value);
  }
  return value;
}

const bodyColors = [
  0xa52f31,
  0xe4e3d6,
  0x245281,
  0x217a55,
  0xb6b7b8,
  0xd4ad42,
];

export function createTrafficModel(
  kind: TrafficKind,
  variant: number
): THREE.Group {
  const root = new THREE.Group();
  const spec = SPECS[kind];
  const color = bodyColors[Math.abs(variant) % bodyColors.length];

  const box = (
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    shade: number
  ) => {
    const mesh = new THREE.Mesh(geometry, material(shade));
    mesh.scale.set(w, h, d);
    mesh.position.set(x, y, z);
    root.add(mesh);
    return mesh;
  };

  const wheel = (x: number, z: number, radius: number) => {
    const mesh = new THREE.Mesh(wheelGeometry, material(0x171b1e));
    mesh.scale.set(radius, 0.21, radius);
    mesh.rotation.z = Math.PI / 2;
    mesh.position.set(x, radius, z);
    root.add(mesh);
  };

  if (kind === "rickshaw" || kind === "easybike" || kind === "cng") {
    const isCng = kind === "cng";
    const isRickshaw = kind === "rickshaw";
    const body = isCng ? 0x168345 : isRickshaw ? 0xbf4031 : 0x217d91;

    box(spec.width - 0.12, 0.65, isRickshaw ? 1.45 : 2.4, 0, 0.76, -0.22, body);
    box(
      spec.width - 0.08,
      0.18,
      1.65,
      0,
      1.92,
      -0.43,
      isCng ? 0x1c3026 : 0xe4b22c
    );

    for (const side of [-1, 1]) {
      box(0.07, 0.99, 0.08, side * (spec.width * 0.43), 1.42, -1.06, 0x344c3f);
      box(0.07, 0.99, 0.08, side * (spec.width * 0.43), 1.42, 0.24, 0x344c3f);
      wheel(side * (spec.width / 2 - 0.08), -0.78, 0.33);
    }

    if (isCng) {
      box(1.2, 0.72, 0.09, 0, 1.45, 0.74, 0x214542);
    }

    box(0.16, 0.77, 0.12, 0, 0.78, 1.05, 0x3d504a);
    wheel(0, 1.03, 0.34);
    box(0.33, 0.49, 0.28, 0, 1.15, 0.43, 0xe2dfbb);
    box(0.24, 0.27, 0.23, 0, 1.54, 0.43, 0x936441);
  }

  if (kind === "car") {
    box(1.83, 0.74, 4.42, 0, 0.79, 0, color);
    box(1.62, 0.62, 2.52, 0, 1.31, -0.18, 0x254350);
    box(1.63, 0.12, 2.26, 0, 1.65, -0.18, color);
  }

  if (kind === "truck") {
    box(2.42, 2.72, 5.85, 0, 1.93, -1.32, variant % 2 ? 0x376a85 : 0x8d7546);
    box(2.34, 2.22, 2.55, 0, 1.67, 3.02, 0xdbaa27);
    box(2.05, 0.81, 0.08, 0, 2.18, 4.31, 0x263f49);
    box(2.24, 0.26, 0.12, 0, 0.91, 4.35, 0x353b3c);
  }

  if (kind === "bus") {
    const liveries = [0x11704b, 0xb33135, 0x244d98, 0x279490, 0xb57c24];
    const livery = liveries[Math.abs(variant) % liveries.length];

    box(2.49, 2.98, 11.62, 0, 1.92, 0, 0xe9e7d7);
    box(2.51, 0.94, 11.67, 0, 0.98, 0, livery);
    box(2.52, 1.06, 10.64, 0, 2.51, 0, 0x193b49);
    box(2.52, 0.14, 11.69, 0, 1.59, 0, 0xe4ac39);
    box(2.15, 1.29, 0.08, 0, 2.52, 5.84, 0x183c4a);
    box(2.11, 1.02, 0.09, 0, 2.54, -5.84, 0x19343c);

    for (let i = 0; i < 6; i++) {
      box(2.54, 1.11, 0.07, 0, 2.53, -4.36 + i * 1.69, 0xced4c9);
    }
  }

  if (kind === "bus" || kind === "truck" || kind === "car") {
    for (const side of [-1, 1]) {
      const radius = kind === "car" ? 0.34 : 0.49;
      const x = side * (spec.width / 2 - 0.1);
      wheel(x, spec.length * 0.31, radius);
      wheel(x, -spec.length * 0.31, radius);
      box(
        0.29,
        0.18,
        0.08,
        x * 0.76,
        kind === "car" ? 0.78 : 1.04,
        spec.length / 2,
        0xffecba
      );
      const tail = box(
        0.22,
        0.24,
        0.08,
        x * 0.8,
        kind === "car" ? 0.79 : 1.09,
        -spec.length / 2,
        0xa92428
      );
      tail.name = "tail";
    }
  }

  return root;
}
''',
)

# ============================================================
# TRAFFIC AND RACING AI
# ============================================================
add(
    "src/traffic/TrafficManager.ts",
    r'''
import * as THREE from "three";
import { SPECS, createTrafficModel, type TrafficKind } from "./TrafficModels";
import {
  INNER_LANE,
  OUTER_LANE,
  ROAD_END,
  START_S,
  isBridge,
  roadPoint,
  roadRotation,
  clamp,
} from "../roads/HighwayMath";
import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import type { TrafficSignals } from "../roads/TrafficSignals";

export interface TrafficVehicle {
  id: number;
  kind: TrafficKind;
  s: number;
  previousS: number;
  u: number;
  lane: number;
  targetLane: number;
  direction: number;
  speed: number;
  cruise: number;
  length: number;
  width: number;
  rival: boolean;
  variant: number;
  cooldown: number;
  crashed: number;
  mesh?: THREE.Group;
}

interface Blocker {
  s: number;
  u: number;
  length: number;
  width: number;
  speed: number;
  id: number;
}

export class TrafficManager {
  vehicles: TrafficVehicle[] = [];
  private pool = new Map<string, THREE.Group[]>();
  private seed = 51827;
  private nextId = 1;
  private simulationTime = 0;

  constructor(private scene: THREE.Scene, private signals: TrafficSignals) {}

  private random(): number {
    this.seed = (this.seed * 16807) % 2147483647;
    return this.seed / 2147483647;
  }

  private spawn(
    kind: TrafficKind,
    s: number,
    lane: number,
    direction: number,
    rival = false,
    variant = -1
  ): void {
    const spec = SPECS[kind];
    const cruise = rival
      ? 24.5 + this.random() * 4.7
      : spec.speed * (0.8 + this.random() * 0.32);

    const vehicle: TrafficVehicle = {
      id: this.nextId++,
      kind,
      s,
      previousS: s,
      u: lane * direction,
      lane,
      targetLane: lane,
      direction,
      speed: rival ? 0 : cruise * 0.7,
      cruise,
      length: spec.length,
      width: spec.width,
      rival,
      variant: variant >= 0 ? variant : Math.floor(this.random() * 5),
      cooldown: 0,
      crashed: 0,
    };

    this.vehicles.push(vehicle);
  }

  reset(racing: boolean): void {
    for (const vehicle of this.vehicles) {
      this.release(vehicle);
    }
    this.vehicles = [];
    this.seed = 51827;
    this.nextId = 1;
    this.simulationTime = 0;

    for (const direction of [1, -1]) {
      for (const lane of [INNER_LANE, OUTER_LANE]) {
        let s = direction > 0 ? 150 : 25;
        while (s < ROAD_END - 30) {
          const r = this.random();
          let kind: TrafficKind;
          if (lane === OUTER_LANE) {
            if (r < 0.12) kind = "rickshaw";
            else if (r < 0.24) kind = "easybike";
            else if (r < 0.42) kind = "cng";
            else if (r < 0.66) kind = "truck";
            else if (r < 0.9) kind = "car";
            else kind = "bus";
          } else {
            if (r < 0.62) kind = "car";
            else if (r < 0.82) kind = "truck";
            else kind = "bus";
          }
          this.spawn(kind, s, lane, direction);
          s += 34 + this.random() * 45;
        }
      }
    }

    if (racing) {
      this.spawn("bus", START_S + 17, INNER_LANE, 1, true, 0);
      this.spawn("bus", START_S + 38, OUTER_LANE, 1, true, 1);
      this.spawn("bus", START_S - 20, INNER_LANE, 1, true, 2);
    }
  }

  private modelKey(vehicle: TrafficVehicle): string {
    return `${vehicle.kind}:${vehicle.variant}`;
  }

  private acquire(vehicle: TrafficVehicle): void {
    if (vehicle.mesh) return;
    const key = this.modelKey(vehicle);
    const model =
      this.pool.get(key)?.pop() ??
      createTrafficModel(vehicle.kind, vehicle.variant);
    vehicle.mesh = model;
    model.visible = true;
    this.scene.add(model);
  }

  private release(vehicle: TrafficVehicle): void {
    if (!vehicle.mesh) return;
    const model = vehicle.mesh;
    this.scene.remove(model);
    model.visible = false;
    const key = this.modelKey(vehicle);
    const pool = this.pool.get(key) ?? [];
    if (pool.length < 8) {
      pool.push(model);
      this.pool.set(key, pool);
    }
    vehicle.mesh = undefined;
  }

  get rivals(): TrafficVehicle[] {
    return this.vehicles.filter((vehicle) => vehicle.rival);
  }

  nearby(s: number, distance = 30): TrafficVehicle[] {
    return this.vehicles.filter((vehicle) => Math.abs(vehicle.s - s) < distance);
  }

  update(dt: number, player: HighwayDynamics): void {
    this.simulationTime += dt;

    const playerBlocker: Blocker = {
      id: -1,
      s: player.s,
      u: player.u,
      length: 12,
      width: 2.55,
      speed: Math.max(0, player.speed),
    };

    const buckets = new Map<number, Blocker[]>();
    const addBlocker = (blocker: Blocker) => {
      const index = Math.floor(blocker.s / 40);
      const list = buckets.get(index) ?? [];
      list.push(blocker);
      buckets.set(index, list);
    };

    for (const vehicle of this.vehicles) {
      addBlocker(vehicle);
    }
    addBlocker(playerBlocker);

    const findNearby = (s: number): Blocker[] => {
      const index = Math.floor(s / 40);
      const result: Blocker[] = [];
      for (let i = index - 3; i <= index + 3; i++) {
        const list = buckets.get(i);
        if (list) result.push(...list);
      }
      return result;
    };

    for (const vehicle of this.vehicles) {
      vehicle.previousS = vehicle.s;
      vehicle.cooldown = Math.max(0, vehicle.cooldown - dt);
      vehicle.crashed = Math.max(0, vehicle.crashed - dt);

      const direction = vehicle.direction;
      const neighbours = findNearby(vehicle.s);
      let gap = Infinity;
      let frontSpeed = vehicle.cruise;

      const scanLane = (u: number) => {
        for (const other of neighbours) {
          if (other.id === vehicle.id) continue;
          if (Math.abs(other.u - u) > (other.width + vehicle.width) / 2 + 0.35) {
            continue;
          }
          const longitudinal = (other.s - vehicle.s) * direction;
          if (longitudinal <= 0) continue;
          const free = longitudinal - (other.length + vehicle.length) / 2;
          if (free < gap) {
            gap = free;
            frontSpeed = other.speed;
          }
        }
      };

      scanLane(vehicle.u);
      if (vehicle.lane !== vehicle.targetLane) {
        scanLane(vehicle.targetLane * direction);
      }

      const mayOvertake =
        vehicle.rival ||
        vehicle.kind === "car" ||
        vehicle.kind === "bus" ||
        vehicle.kind === "cng";

      if (
        mayOvertake &&
        vehicle.cooldown <= 0 &&
        vehicle.lane === vehicle.targetLane &&
        gap < (vehicle.rival ? 62 : 37) &&
        frontSpeed < vehicle.cruise - 2
      ) {
        const alternate =
          vehicle.lane === INNER_LANE ? OUTER_LANE : INNER_LANE;
        const alternateU = alternate * direction;
        const safe = neighbours.every((other) => {
          if (other.id === vehicle.id) return true;
          const distance = (other.s - vehicle.s) * direction;
          if (
            Math.abs(other.u - alternateU) >
            (vehicle.width + other.width) / 2 + 0.5
          ) {
            return true;
          }
          return distance > 30 + vehicle.length || distance < -18 - other.length;
        });
        if (safe) {
          vehicle.targetLane = alternate;
          vehicle.cooldown = 5;
        }
      }

      let target = vehicle.cruise;
      if (vehicle.rival) {
        const playerLead = player.s - vehicle.s;
        target += clamp(playerLead / 70, -1.5, 2.5);
      }

      if (isBridge(vehicle.s) || isBridge(vehicle.s + direction * 40)) {
        target = Math.min(target, 12.5);
      }

      const safeGap = 3.5 + vehicle.speed * 1.3;
      if (gap < safeGap + 25) {
        target = Math.min(
          target,
          Math.max(0, frontSpeed + (gap - safeGap) * 0.38)
        );
      }

      const signal = this.signals.next(
        vehicle.s + (direction * vehicle.length) / 2,
        direction
      );
      let stopGap = Infinity;

      if (signal) {
        const stopForYellow =
          signal.color === "yellow" &&
          signal.distance > (vehicle.speed * vehicle.speed) / 9 + 2;
        if (signal.color === "red" || stopForYellow) {
          stopGap = Math.max(0, signal.distance - 1);
          target = Math.min(target, Math.sqrt(2 * 3.5 * stopGap));
        }
      }

      if (vehicle.crashed > 0) {
        target = 0;
      }

      const acceleration =
        SPECS[vehicle.kind].acceleration * (vehicle.rival ? 1.42 : 1);
      if (target > vehicle.speed) {
        vehicle.speed = Math.min(target, vehicle.speed + acceleration * dt);
      } else {
        vehicle.speed = Math.max(target, vehicle.speed - 5.2 * dt);
      }

      const maxTravel = Math.max(0, Math.min(gap - 1.2, stopGap));
      const travel = Math.min(vehicle.speed * dt, maxTravel);
      if (travel < vehicle.speed * dt - 0.001) {
        vehicle.speed = Math.max(0, travel / dt);
      }
      vehicle.s += direction * travel;

      let targetU = vehicle.targetLane * direction;
      if (vehicle.kind === "rickshaw" || vehicle.kind === "easybike") {
        targetU +=
          direction *
          (0.48 + 0.16 * Math.sin(this.simulationTime * 0.8 + vehicle.id));
      }

      const lateralStep = (vehicle.rival ? 1.7 : 1.15) * dt;
      vehicle.u += clamp(targetU - vehicle.u, -lateralStep, lateralStep);
      if (Math.abs(targetU - vehicle.u) < 0.12) {
        vehicle.lane = vehicle.targetLane;
      }
    }

    const remaining: TrafficVehicle[] = [];
    for (const vehicle of this.vehicles) {
      if (!vehicle.rival && (vehicle.s < -15 || vehicle.s > ROAD_END + 15)) {
        this.release(vehicle);
      } else {
        if (vehicle.rival && vehicle.s > ROAD_END - 5) {
          vehicle.s = ROAD_END - 5;
          vehicle.speed = 0;
        }
        remaining.push(vehicle);
      }
    }
    this.vehicles = remaining;
    this.resolveTrafficContacts();
  }

  private resolveTrafficContacts(): void {
    const sorted = [...this.vehicles].sort((a, b) => a.s - b.s);
    for (let i = 0; i < sorted.length; i++) {
      const a = sorted[i];
      for (let j = i + 1; j < sorted.length; j++) {
        const b = sorted[j];
        if (b.s - a.s > 14) break;
        if (a.direction !== b.direction) continue;
        if (Math.abs(a.u - b.u) >= (a.width + b.width) / 2) {
          continue;
        }
        const overlap = (a.length + b.length) / 2 + 0.12 - Math.abs(a.s - b.s);
        if (overlap <= 0) continue;
        const follower = a.direction > 0 ? a : b;
        const leader = a.direction > 0 ? b : a;
        follower.s -= follower.direction * overlap;
        follower.speed = Math.min(follower.speed, leader.speed);
      }
    }
  }

  render(playerS: number): void {
    for (const vehicle of this.vehicles) {
      const distance = Math.abs(vehicle.s - playerS);
      if (distance > 235) {
        this.release(vehicle);
        continue;
      }
      this.acquire(vehicle);
      const model = vehicle.mesh!;
      roadPoint(vehicle.s, vehicle.u, 0.055, model.position);
      model.rotation.copy(
        roadRotation(vehicle.s, vehicle.direction < 0 ? Math.PI : 0)
      );
      if (vehicle.direction < 0) {
        model.rotation.x *= -1;
        model.rotation.z *= -1;
      }
    }
  }
}
''',
)

# ============================================================
# PLAYER COLLISION DETECTION AND ACCIDENTS
# ============================================================
add(
    "src/vehicles/CollisionSystem.ts",
    r'''
import type { HighwayDynamics } from "./HighwayDynamics";
import type { TrafficVehicle } from "../traffic/TrafficManager";
import { DIVIDER_EDGE, GUARD_EDGE, clamp } from "../roads/HighwayMath";

export interface RoadAABB {
  s: number;
  u: number;
  halfLength: number;
  halfWidth: number;
}

export function vehicleBox(
  s: number,
  u: number,
  length: number,
  width: number,
  yaw = 0
): RoadAABB {
  const sin = Math.abs(Math.sin(yaw));
  const cos = Math.abs(Math.cos(yaw));
  return {
    s,
    u,
    halfLength: (length * cos + width * sin) / 2,
    halfWidth: (width * cos + length * sin) / 2,
  };
}

export function overlap(a: RoadAABB, b: RoadAABB): boolean {
  return (
    Math.abs(a.s - b.s) < a.halfLength + b.halfLength &&
    Math.abs(a.u - b.u) < a.halfWidth + b.halfWidth
  );
}

export interface CollisionEvent {
  energy: number;
  type: "traffic" | "divider" | "guardrail";
}

export class CollisionSystem {
  private cooldown = 0;

  reset(): void {
    this.cooldown = 0;
  }

  update(
    dt: number,
    player: HighwayDynamics,
    traffic: TrafficVehicle[]
  ): CollisionEvent | null {
    this.cooldown = Math.max(0, this.cooldown - dt);
    let event: CollisionEvent | null = null;

    const hit = (
      energy: number,
      lateral: number,
      longitudinal: number,
      type: CollisionEvent["type"]
    ) => {
      if (this.cooldown > 0 || event) return;
      if (energy < 0.6) return;
      player.impact(energy, lateral, longitudinal);
      this.cooldown = 0.62;
      event = { energy, type };
    };

    const contain = () => {
      let body = vehicleBox(player.s, player.u, 12, 2.55, player.relativeYaw);
      const availableWidth = (GUARD_EDGE - DIVIDER_EDGE) / 2;
      if (body.halfWidth > availableWidth - 0.02) {
        player.relativeYaw = clamp(player.relativeYaw, -0.48, 0.48);
        body = vehicleBox(player.s, player.u, 12, 2.55, player.relativeYaw);
      }

      const minU = DIVIDER_EDGE + body.halfWidth;
      const maxU = GUARD_EDGE - body.halfWidth;
      const lateralSpeed = Math.abs(
        Math.sin(player.relativeYaw) * player.speed + player.lateralImpulse
      );

      if (player.u < minU) {
        player.u = minU + 0.01;
        hit(lateralSpeed + Math.abs(player.speed) * 0.08, 1, 0, "divider");
        player.relativeYaw = Math.abs(player.relativeYaw) * 0.25;
        player.lateralImpulse = Math.max(0, player.lateralImpulse);
      }

      if (player.u > maxU) {
        player.u = maxU - 0.01;
        hit(lateralSpeed + Math.abs(player.speed) * 0.08, -1, 0, "guardrail");
        player.relativeYaw = -Math.abs(player.relativeYaw) * 0.25;
        player.lateralImpulse = Math.min(0, player.lateralImpulse);
      }
    };

    contain();

    for (const other of traffic) {
      const playerBody = vehicleBox(
        player.s,
        player.u,
        12,
        2.55,
        player.relativeYaw
      );
      const trafficBody = vehicleBox(
        other.s,
        other.u,
        other.length,
        other.width
      );
      if (!overlap(playerBody, trafficBody)) continue;

      const ds = player.s - other.s;
      const du = player.u - other.u;
      const alongOverlap =
        playerBody.halfLength + trafficBody.halfLength - Math.abs(ds);
      const lateralOverlap =
        playerBody.halfWidth + trafficBody.halfWidth - Math.abs(du);
      const lateralDirection = du === 0 ? 1 : Math.sign(du);
      const longitudinalDirection = ds === 0 ? -1 : Math.sign(ds);
      const relativeSpeed = Math.abs(
        player.speed * Math.cos(player.relativeYaw) -
          other.speed * other.direction
      );

      const sideImpact = lateralOverlap < alongOverlap;
      if (sideImpact) {
        player.u += lateralDirection * (lateralOverlap + 0.025);
      } else {
        player.s += longitudinalDirection * (alongOverlap + 0.025);
      }

      const impactSpeed = sideImpact
        ? Math.max(
            relativeSpeed * 0.35,
            Math.abs(player.speed * Math.sin(player.relativeYaw))
          )
        : relativeSpeed;

      hit(impactSpeed, lateralDirection, longitudinalDirection, "traffic");

      if (impactSpeed > 3.5) {
        other.crashed = Math.max(
          other.crashed,
          Math.min(6, impactSpeed * 0.28)
        );
        other.speed *= 0.28;
      } else if (!sideImpact && ds < 0) {
        player.speed = Math.min(player.speed, other.speed * other.direction);
      }

      contain();
    }

    return event;
  }
}
''',
)

# ============================================================
# RACE AND OVERTAKING
# ============================================================
add(
    "src/routing/RaceManager.ts",
    r'''
import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import type { TrafficVehicle } from "../traffic/TrafficManager";
import { START_S, FINISH_S, clamp } from "../roads/HighwayMath";

export type GameMode = "drive" | "race";

export class RaceManager {
  mode: GameMode = "drive";
  score = 0;
  overtakes = 0;
  position = 1;
  elapsed = 0;
  finished = false;
  distance = 0;
  remaining = FINISH_S - START_S;

  private passed = new Set<number>();
  private candidates = new Set<number>();
  private cleanTime = 10;
  private rivalFinishes = new Map<number, number>();

  reset(mode: GameMode): void {
    this.mode = mode;
    this.score = 0;
    this.overtakes = 0;
    this.position = 1;
    this.elapsed = 0;
    this.finished = false;
    this.distance = 0;
    this.remaining = FINISH_S - START_S;
    this.cleanTime = 10;
    this.passed.clear();
    this.candidates.clear();
    this.rivalFinishes.clear();
  }

  collision(): void {
    this.cleanTime = 0;
    this.candidates.clear();
    if (this.mode === "race") {
      this.score = Math.max(0, this.score - 200);
    }
  }

  redLight(): void {
    this.cleanTime = 0;
    this.score = Math.max(0, this.score - 150);
  }

  update(
    dt: number,
    player: HighwayDynamics,
    vehicles: TrafficVehicle[]
  ): number {
    if (this.finished) return 0;

    this.elapsed += dt;
    this.cleanTime += dt;
    let reward = 0;

    this.distance = clamp(player.s - START_S, 0, FINISH_S - START_S);
    this.remaining = Math.max(0, FINISH_S - player.s);

    const rivals = vehicles.filter((vehicle) => vehicle.rival);
    for (const rival of rivals) {
      if (rival.s >= FINISH_S && !this.rivalFinishes.has(rival.id)) {
        this.rivalFinishes.set(rival.id, this.elapsed);
      }
    }

    this.position =
      1 +
      rivals.filter(
        (rival) => this.rivalFinishes.has(rival.id) || rival.s > player.s
      ).length;

    if (this.mode === "race" && this.cleanTime > 2.5) {
      for (const vehicle of vehicles) {
        if (vehicle.direction < 0 || this.passed.has(vehicle.id)) {
          continue;
        }
        const gap = vehicle.s - player.s;
        if (gap > 8 && gap < 38) {
          this.candidates.add(vehicle.id);
        }
        if (
          this.candidates.has(vehicle.id) &&
          gap < -(vehicle.length / 2 + 6.5) &&
          player.speed > 14 &&
          player.speed > vehicle.speed + 1.5 &&
          Math.abs(player.u - vehicle.u) > 2
        ) {
          const points = vehicle.rival ? 300 : player.speed > 23 ? 150 : 100;
          this.passed.add(vehicle.id);
          this.candidates.delete(vehicle.id);
          this.overtakes++;
          this.score += points;
          reward += points;
        }
        if (gap < -45) {
          this.candidates.delete(vehicle.id);
        }
      }
    }

    if (player.s >= FINISH_S) {
      this.finished = true;
      if (this.mode === "race") {
        this.score += Math.max(0, 1200 - (this.position - 1) * 250);
      }
    }

    return reward;
  }
}
''',
)

# ============================================================
# CAMERA WITH ACCIDENT SHAKE
# ============================================================
add(
    "src/cameras/HighwayCamera.ts",
    r'''
import * as THREE from "three";
import type { BusModel } from "../vehicles/BusModel";

export class HighwayCamera {
  private mode = 0;
  private shake = 0;
  private initialized = false;
  private desired = new THREE.Vector3();
  private look = new THREE.Vector3();

  private positions = [
    new THREE.Vector3(0, 5.7, -15.8),
    new THREE.Vector3(-0.62, 2.56, 4.58),
    new THREE.Vector3(0, 3.9, 15),
    new THREE.Vector3(12.5, 4.5, -2.5),
    new THREE.Vector3(0, 3.2, -6.5),
  ];

  private targets = [
    new THREE.Vector3(0, 1.8, 7),
    new THREE.Vector3(-0.62, 2.31, 42),
    new THREE.Vector3(0, 1.85, 0),
    new THREE.Vector3(0, 1.8, 1),
    new THREE.Vector3(0, 2.1, -45),
  ];

  constructor(private camera: THREE.PerspectiveCamera, private model: BusModel) {}

  next(): void {
    this.mode = (this.mode + 1) % this.positions.length;
    this.initialized = false;
  }

  reset(): void {
    this.shake = 0;
    this.initialized = false;
  }

  impact(energy: number): void {
    this.shake = Math.max(this.shake, Math.min(0.68, energy * 0.027));
  }

  update(dt: number, speed: number): void {
    const root = this.model.root;
    this.model.exterior.visible = this.mode !== 1;
    this.model.cockpit.visible = this.mode === 1;

    this.desired
      .copy(this.positions[this.mode])
      .applyQuaternion(root.quaternion)
      .add(root.position);
    this.look
      .copy(this.targets[this.mode])
      .applyQuaternion(root.quaternion)
      .add(root.position);

    const smoothing = this.mode === 1 ? 100 : 10;
    if (!this.initialized || dt <= 0) {
      this.camera.position.copy(this.desired);
      this.initialized = true;
    } else {
      this.camera.position.lerp(this.desired, 1 - Math.exp(-smoothing * dt));
    }

    if (this.shake > 0.001) {
      this.camera.position.x += (Math.random() - 0.5) * this.shake;
      this.camera.position.y += (Math.random() - 0.5) * this.shake;
      this.camera.position.z += (Math.random() - 0.5) * this.shake;
      this.shake *= Math.exp(-5.4 * dt);
    }

    this.camera.lookAt(this.look);

    const desiredFov =
      (this.mode === 1 ? 72 : 63) + Math.min(5, Math.abs(speed) * 0.16);
    if (Math.abs(this.camera.fov - desiredFov) > 0.05) {
      this.camera.fov += (desiredFov - this.camera.fov) * Math.min(1, dt * 5);
      this.camera.updateProjectionMatrix();
    }
  }
}
''',
)

# ============================================================
# V2 MOBILE HUD
# ============================================================
add(
    "src/ui/HighwayHUD.ts",
    r'''
import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import type { RaceManager } from "../routing/RaceManager";
import type { TrafficSignals } from "../roads/TrafficSignals";
import { element } from "./Interface";
import "./highway.css";

export class HighwayHUD {
  readonly raceButton: HTMLButtonElement;
  readonly repairButton: HTMLButtonElement;
  readonly exitButton: HTMLButtonElement;
  private warningTimer = 0;

  constructor() {
    this.raceButton = document.createElement("button");
    this.raceButton.id = "raceStart";
    element("start").insertAdjacentElement("afterend", this.raceButton);

    const panel = document.createElement("div");
    panel.id = "v2Panel";
    panel.innerHTML = `
      <div id="v2Race"></div>
      <div id="v2Distance"></div>
      <div id="v2HealthRow">
        <span id="v2HealthLabel">HP</span>
        <div id="v2Health">
          <div id="v2HealthFill"></div>
        </div>
        <span id="v2HealthText">100</span>
      </div>
      <div id="v2Score"></div>
    `;
    element("hud").appendChild(panel);

    const alert = document.createElement("div");
    alert.id = "v2Warning";
    alert.hidden = true;
    element("hud").appendChild(alert);

    const signal = document.createElement("div");
    signal.id = "v2Signal";
    signal.hidden = true;
    element("hud").appendChild(signal);

    const end = document.createElement("section");
    end.id = "v2End";
    end.className = "overlay";
    end.hidden = true;
    end.innerHTML = `
      <div class="v2EndCard">
        <div class="v2EndBrand">SHAPLA HIGHWAY</div>
        <h2 id="v2EndTitle"></h2>
        <p id="v2EndStats"></p>
        <button id="v2Repair" class="primary"></button>
        <button id="v2Exit"></button>
      </div>
    `;
    document.body.appendChild(end);

    this.repairButton = element("v2Repair") as HTMLButtonElement;
    this.exitButton = element("v2Exit") as HTMLButtonElement;

    this.translate();
    element("language").addEventListener("click", () => {
      this.translate();
    });
  }

  private get bn(): boolean {
    return document.documentElement.lang === "bn";
  }

  private translate(): void {
    element("start").textContent = this.bn ? "হাইওয়ে ড্রাইভ" : "HIGHWAY DRIVE";
    this.raceButton.textContent = this.bn ? "বাস রেস" : "HIGHWAY RACE";
    element("build").textContent = this.bn
      ? "প্রজেক্ট শাপলা • হাইওয়ে রাশ • V2"
      : "PROJECT SHAPLA • HIGHWAY RUSH • V2";
    element("v2Exit").textContent = this.bn ? "মূল মেনু" : "MAIN MENU";
  }

  reset(): void {
    element("v2End").hidden = true;
    element("v2Warning").hidden = true;
    this.warningTimer = 0;
  }

  warning(en: string, bn: string, duration = 2, positive = false): void {
    const alert = element("v2Warning");
    alert.textContent = this.bn ? bn : en;
    alert.hidden = false;
    alert.classList.toggle("positive", positive);
    this.warningTimer = duration;
  }

  update(
    dt: number,
    bus: HighwayDynamics,
    race: RaceManager,
    signals: TrafficSignals
  ): void {
    const racing = race.mode === "race";
    element("v2Race").textContent = racing
      ? `${this.bn ? "অবস্থান" : "POS"} ${race.position}/4`
      : this.bn
      ? "হাইওয়ে"
      : "HIGHWAY";
    element("v2Distance").textContent = `${(race.distance / 1000).toFixed(
      2
    )} / 3.00 km`;
    element("v2Score").textContent = racing
      ? `${this.bn ? "স্কোর" : "PTS"} ${race.score}`
      : `${Math.round(race.remaining)} m`;

    element("v2HealthFill").style.width = `${bus.health}%`;
    element("v2HealthFill").style.background =
      bus.health > 55 ? "#2bdd86" : bus.health > 25 ? "#f1c76b" : "#ff4949";
    element("v2HealthText").textContent = Math.ceil(bus.health).toString();

    const roadStatus = element("roadStatus");
    if (bus.stall > 0) {
      roadStatus.textContent =
        (this.bn ? "ইঞ্জিন বন্ধ " : "ENGINE STALL ") + bus.stall.toFixed(1) + "s";
      roadStatus.style.color = "#ff8c69";
    } else if (bus.selector !== "P") {
      roadStatus.textContent = this.bn ? "শাপলা মহাসড়ক" : "SHAPLA HIGHWAY";
      roadStatus.style.color = "#f5f3e9";
    }

    const next = signals.next(bus.s + 6, 1);
    const signal = element("v2Signal");
    if (next && next.distance < 145) {
      signal.hidden = false;
      const color =
        next.color === "red"
          ? "#ff4949"
          : next.color === "yellow"
          ? "#ffd44e"
          : "#26ed8a";
      signal.style.color = color;
      const label = this.bn
        ? next.color === "red"
          ? "থামুন"
          : next.color === "yellow"
          ? "সতর্ক"
          : "চলুন"
        : next.color.toUpperCase();
      signal.textContent = `● ${label} · ${Math.ceil(next.distance)} m`;
    } else {
      signal.hidden = true;
    }

    this.warningTimer -= dt;
    if (this.warningTimer <= 0) {
      element("v2Warning").hidden = true;
    }
  }

  end(accident: boolean, race: RaceManager): void {
    element("v2End").hidden = false;
    element("v2EndTitle").textContent = accident
      ? this.bn
        ? "দুর্ঘটনা!"
        : "ACCIDENT!"
      : this.bn
      ? "যাত্রা সম্পন্ন"
      : "FINISH";
    element("v2EndStats").textContent =
      race.mode === "race"
        ? `${race.position}/4 · ${race.score} PTS · ${race.elapsed.toFixed(1)} s`
        : `${(race.distance / 1000).toFixed(2)} km · ${race.elapsed.toFixed(1)} s`;
    this.repairButton.textContent = accident
      ? this.bn
        ? "মেরামত ও শুরু"
        : "REPAIR & RESTART"
      : this.bn
      ? "আবার খেলুন"
      : "PLAY AGAIN";
  }
}
''',
)

add(
    "src/ui/highway.css",
    r'''
#raceStart {
  margin-left: 6px;
  background: #a43836;
  border-color: #e67969;
}

#v2Panel {
  position: absolute;
  left: max(12px, env(safe-area-inset-left));
  top: 93px;
  min-width: 132px;
  padding: 8px 11px;
  border-radius: 9px;
  background: #071a20dc;
  border-left: 3px solid #e8bf62;
  color: #f5f3e9;
  line-height: 1.5;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

#v2Race {
  color: #f1c76b;
  font-size: 14px;
  font-weight: 900;
}

#v2Score {
  font-weight: 700;
  color: #e1e8e3;
}

#v2HealthRow {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 10px;
}

#v2Health {
  flex: 1;
  height: 5px;
  overflow: hidden;
  border-radius: 3px;
  background: #38494d;
}

#v2HealthFill {
  height: 100%;
  width: 100%;
  background: #2bdd86;
  transition: width 0.18s linear;
}

#v2Warning,
#v2Signal {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  border-radius: 8px;
  padding: 7px 13px;
  font-size: 13px;
  font-weight: 800;
  white-space: nowrap;
  text-align: center;
}

#v2Warning {
  top: 27%;
  color: #ffe9e0;
  background: #9e2d29e8;
  border: 1px solid #ff9c84;
}

#v2Warning.positive {
  color: #eaffda;
  background: #08775be8;
  border-color: #71dfad;
}

#v2Signal {
  top: 51px;
  background: #07151ae3;
}

#v2End {
  justify-content: center;
  z-index: 12;
  background: #07161cce;
}

.v2EndCard {
  width: min(430px, 86vw);
  padding: 25px;
  text-align: center;
  border-radius: 15px;
  border-top: 4px solid #f1c76b;
  background: #102b32;
}

.v2EndBrand {
  color: #f1c76b;
  font-size: 10px;
  letter-spacing: 4px;
  margin-bottom: 12px;
}

.v2EndCard h2 {
  font-size: clamp(24px, 5vw, 46px);
}

.v2EndCard button {
  margin: 4px;
}

@media (max-height: 440px) {
  #v2Panel {
    top: 85px;
    min-width: 118px;
    padding: 5px 9px;
    font-size: 10px;
    line-height: 1.35;
  }
  #v2Race {
    font-size: 12px;
  }
  #v2Warning {
    top: 32%;
  }
  #v2Signal {
    top: 44px;
  }
  .brand .primary,
  #raceStart,
  #language {
    padding: 8px 11px;
    font-size: 12px;
  }
}

@media (max-width: 700px) {
  #v2Signal {
    top: 118px;
    font-size: 11px;
    padding: 5px 9px;
  }
  #v2Warning {
    top: 44%;
    font-size: 11px;
  }
  #raceStart {
    margin-left: 3px;
  }
}

@media (max-height: 350px) {
  #v2Panel {
    top: 76px;
    min-width: 105px;
    line-height: 1.2;
    padding: 4px 7px;
  }
  #v2Signal {
    top: 114px;
  }
  #v2Warning {
    top: 46%;
  }
}
''',
)

# ============================================================
# MAIN GAME COORDINATOR
# ============================================================
add(
    "src/core/Game.ts",
    r'''
import { Renderer } from "../rendering/Renderer";
import { BusModel } from "../vehicles/BusModel";
import { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { CollisionSystem } from "../vehicles/CollisionSystem";
import { HighwayWorld } from "../roads/HighwayWorld";
import { TrafficSignals } from "../roads/TrafficSignals";
import { roadPoint, roadRotation } from "../roads/HighwayMath";
import { TrafficManager } from "../traffic/TrafficManager";
import { RaceManager, type GameMode } from "../routing/RaceManager";
import { HighwayCamera } from "../cameras/HighwayCamera";
import { TouchControls } from "../controls/TouchControls";
import { Interface, element } from "../ui/Interface";
import { HighwayHUD } from "../ui/HighwayHUD";
import { AudioEngine } from "../audio/AudioEngine";

type GameState = "menu" | "drive" | "pause" | "finished";

export class Game {
  private renderer = new Renderer();
  private world = new HighwayWorld(this.renderer.scene);
  private signals = new TrafficSignals(this.renderer.scene);
  private model = new BusModel();
  private physics = new HighwayDynamics();
  private traffic = new TrafficManager(this.renderer.scene, this.signals);
  private collisions = new CollisionSystem();
  private race = new RaceManager();
  private audio = new AudioEngine();
  private ui = new Interface();
  private highwayHUD = new HighwayHUD();
  private camera = new HighwayCamera(this.renderer.camera, this.model);

  private controls = new TouchControls(
    (gear) => {
      if (!this.physics.select(gear)) {
        this.ui.shiftWarning();
        this.highwayHUD.warning(
          "STOP BEFORE CHANGING DIRECTION",
          "গিয়ার পরিবর্তনের আগে থামুন"
        );
      }
    },
    (active) => this.audio.horn(active)
  );

  private state: GameState = "menu";
  private mode: GameMode = "drive";
  private previousTime = 0;
  private accumulator = 0;
  private uiTimer = 0;
  private aiTimer = 0;
  private readonly fixedStep = 1 / 60;
  private readonly aiStep = 1 / 20;
  private qualityTimer = 0;
  private qualityFrames = 0;
  private pixelRatio = 1.25;

  constructor() {
    this.renderer.scene.add(this.model.root);
    this.pixelRatio = Math.min(window.devicePixelRatio, 1.25);
    this.renderer.webgl.setPixelRatio(this.pixelRatio);

    this.physics.reset();
    this.race.reset("drive");
    this.traffic.reset(false);
    this.traffic.render(this.physics.s);

    element("start").onclick = () => {
      this.begin("drive");
    };
    this.highwayHUD.raceButton.onclick = () => {
      this.begin("race");
    };
    element("pause").onclick = () => {
      if (this.state === "drive") {
        this.setState("pause");
      }
    };
    element("resume").onclick = () => {
      this.audio.start();
      this.setState("drive");
    };
    element("quit").onclick = () => {
      this.returnToMenu();
    };
    element("camera").onclick = () => {
      this.camera.next();
    };
    element("reset").onclick = () => {
      this.begin(this.mode);
    };
    this.highwayHUD.repairButton.onclick = () => {
      this.begin(this.mode);
    };
    this.highwayHUD.exitButton.onclick = () => {
      this.returnToMenu();
    };

    document.addEventListener("visibilitychange", () => {
      if (document.hidden && this.state === "drive") {
        this.setState("pause");
      }
    });

    window.addEventListener("resize", () => {
      this.renderer.webgl.setPixelRatio(this.pixelRatio);
      if (window.innerHeight > window.innerWidth && this.state === "drive") {
        this.setState("pause");
      }
    });
  }

  start(): void {
    this.setState("menu");
    requestAnimationFrame(this.frame);
  }

  private begin(mode: GameMode): void {
    this.mode = mode;
    this.audio.start();
    this.physics.reset();
    this.physics.fuel = 240;
    this.controls.clear();
    this.camera.reset();
    this.race.reset(mode);
    this.signals.reset();
    this.collisions.reset();
    this.traffic.reset(mode === "race");
    this.world.update(this.physics.s);
    this.traffic.render(this.physics.s);
    this.highwayHUD.reset();
    this.aiTimer = 0;
    this.uiTimer = 0;
    this.setState("drive");

    if (mode === "race") {
      this.physics.select("D");
      this.highwayHUD.warning(
        "HIGHWAY RACE • GO!",
        "হাইওয়ে রেস • শুরু!",
        2,
        true
      );
    }

    const page = document.documentElement;
    if (!document.fullscreenElement && page.requestFullscreen) {
      void page.requestFullscreen().catch(() => {});
    }
  }

  private returnToMenu(): void {
    this.physics.reset();
    this.camera.reset();
    this.highwayHUD.reset();
    this.traffic.reset(false);
    this.traffic.render(this.physics.s);
    this.world.update(this.physics.s);
    this.setState("menu");
  }

  private setState(next: GameState): void {
    this.state = next;
    this.controls.clear();
    this.controls.enabled = next === "drive";
    this.audio.mute(next !== "drive");

    if (next === "finished") {
      element("menu").hidden = true;
      element("hud").hidden = true;
      element("pauseMenu").hidden = true;
    } else {
      this.ui.show(next);
    }

    this.ui.update(this.physics);
    this.accumulator = 0;
  }

  private fixedUpdate(dt: number): void {
    const bus = this.physics;
    this.signals.update(dt);
    bus.highwayStep(dt, this.controls.input);

    this.aiTimer += dt;
    while (this.aiTimer >= this.aiStep) {
      this.traffic.update(this.aiStep, bus);
      this.aiTimer -= this.aiStep;
    }

    const collision = this.collisions.update(
      dt,
      bus,
      this.traffic.nearby(bus.s, 22)
    );
    if (collision) {
      this.camera.impact(collision.energy);
      this.race.collision();
      this.highwayHUD.warning(
        collision.type === "traffic"
          ? "ACCIDENT! VEHICLE IMPACT"
          : "ROAD BARRIER IMPACT",
        collision.type === "traffic"
          ? "দুর্ঘটনা! গাড়ির সংঘর্ষ"
          : "সড়ক বিভাজকে ধাক্কা",
        2.2
      );
    }

    if (this.signals.crossedRed(bus.previousS + 6, bus.s + 6)) {
      this.race.redLight();
      this.highwayHUD.warning(
        "RED LIGHT VIOLATION!",
        "লাল সংকেত অমান্য করেছেন!",
        2.8
      );
    }

    const reward = this.race.update(dt, bus, this.traffic.vehicles);
    if (reward > 0 && !collision) {
      this.highwayHUD.warning(
        `CLEAN OVERTAKE +${reward}`,
        `নিরাপদ ওভারটেক +${reward}`,
        1.6,
        true
      );
    }

    if (bus.health <= 0 || this.race.finished) {
      this.setState("finished");
      this.highwayHUD.end(bus.health <= 0, this.race);
    }
  }

  private updateModel(dt: number): void {
    const bus = this.physics;
    this.model.update(0, 0, 0, bus.speed, this.state === "drive" ? dt : 0);
    roadPoint(bus.s, bus.u, 0.09 + bus.bounce, this.model.root.position);
    this.model.root.rotation.copy(
      roadRotation(bus.s, bus.relativeYaw, bus.pitch, bus.roll)
    );
    this.camera.update(dt, bus.speed);
  }

  private adaptiveQuality(dt: number): void {
    if (this.state !== "drive" || dt <= 0) return;
    this.qualityTimer += dt;
    this.qualityFrames++;
    if (this.qualityTimer < 3) return;

    const fps = this.qualityFrames / this.qualityTimer;
    const maximum = Math.min(window.devicePixelRatio, 1.25);
    let target = this.pixelRatio;

    if (fps < 37) {
      target = Math.max(Math.min(0.75, maximum), this.pixelRatio - 0.12);
    } else if (fps > 56) {
      target = Math.min(maximum, this.pixelRatio + 0.06);
    }

    if (Math.abs(target - this.pixelRatio) > 0.02) {
      this.pixelRatio = target;
      this.renderer.webgl.setPixelRatio(target);
    }

    this.qualityFrames = 0;
    this.qualityTimer = 0;
  }

  private frame = (time: number): void => {
    const dt =
      this.previousTime === 0
        ? 0
        : Math.min((time - this.previousTime) / 1000, 0.1);
    this.previousTime = time;

    if (this.state === "drive") {
      this.controls.update(dt);
      this.accumulator += dt;
      while (this.accumulator >= this.fixedStep && this.state === "drive") {
        this.accumulator -= this.fixedStep;
        this.fixedUpdate(this.fixedStep);
      }

      this.world.update(this.physics.s);
      this.traffic.render(this.physics.s);
      this.audio.update(
        this.physics.rpm,
        this.physics.stall > 0 ? 0 : this.controls.input.throttle
      );

      this.uiTimer += dt;
      if (this.uiTimer >= 0.1) {
        this.ui.update(this.physics);
        this.highwayHUD.update(
          this.uiTimer,
          this.physics,
          this.race,
          this.signals
        );
        this.uiTimer = 0;
      }

      this.adaptiveQuality(dt);
    }

    this.updateModel(dt);
    this.renderer.draw();
    requestAnimationFrame(this.frame);
  };
}
''',
)

# ============================================================
# AUTOMATED REGRESSION TESTS
# ============================================================
add(
    "src/testing/highway.test.ts",
    r'''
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
''',
)

# ============================================================
# DEVELOPMENT DOCUMENTATION
# ============================================================
add(
    "docs/architecture/HIGHWAY_V2.md",
    r'''
# Project Shapla — Highway Rush V2

Version: 0.2.0-alpha

## Road representation
A road-relative coordinate system is used.
s = longitudinal station in metres.
u = lateral offset from highway centre.
Positive u corresponds to the player's carriageway.

The highway is an original procedural driving environment,
not a verified OpenStreetMap route.

## Simulation
Player physics: 60 Hz fixed step.
Traffic behaviour: 20 Hz fixed step.
HUD updates: approximately 10 Hz.
Rendering: requestAnimationFrame.

## Geometry
The highway uses streamed 100-metre chunks.
Geometry outside the nearby window is released.
Roadside objects use instanced box and tree geometry.

## Traffic
Procedural vehicle classes:
- Rickshaw
- Easy bike
- CNG
- Car
- Truck
- Highway coach

Traffic uses lane-relative following distances, speed targets,
local spatial buckets and signal stopping.

## Collisions
Collision detection uses AABBs in road-relative coordinates.
Angular vehicle movement expands the lateral and longitudinal
vehicle footprint. Guardrail and divider constraints are
continuously checked.

Impact response includes damage, lateral impulse, speed reduction,
engine stall and camera shake. This is not a full rigid-body crash
deformation simulator.

## Gameplay
Highway Drive and Highway Race are separate modes.
The challenge route is 3,000 metres long.
Three rival coaches participate in racing mode.
High-speed clean overtakes award points.
Red-light violations and impacts reduce available score.

## Performance targets
60 FPS is the preferred target.
30 FPS is the minimum target for supported mid-range devices.
Neither target may be declared achieved before device profiling.
''',
)

add(
    "docs/testing/HIGHWAY_V2_QA.md",
    r'''
# Highway Rush V2 QA checklist

## Automated
- npm test
- npm run build

## Highway
- Continuous road surface
- Curved segment alignment
- Banked segment alignment
- Bridge transitions
- Guardrail containment
- Divider collision
- Chunk creation
- Chunk disposal

## Traffic
- Forward lane following
- Opposing carriageway traffic
- Slow vehicles
- CNG and rickshaw visuals
- Rival coach movement
- Following distance
- Red light stopping
- Green light acceleration
- Congestion
- Safe lane changes

## Player
- Multi-touch wheel and accelerator
- Full braking
- Forward and reverse selection
- Pitch during braking
- Cornering roll
- Engine stall
- Side impact response
- Rear-end impact response
- Accident menu
- Repair and restart

## Racing
- Initial race position
- Rival overtaking
- Clean pass scoring
- Collision penalty
- Red-light penalty
- Finish detection
- Restart

## Mobile
- Android Chrome landscape
- Low-height landscape screens
- Browser background/resume
- Fullscreen
- Bangla font rendering
- Ten-minute frame-rate capture
- Memory after repeated resets

Runtime verification pending until executed on target devices.
''',
)

# ============================================================
# BACKUP AND INSTALLATION
# ============================================================
print("\nPreparing V2 files:", len(FILES))

BACKUP.mkdir(parents=True, exist_ok=False)
existing = []
created = []

for name in FILES:
    source = ROOT / name
    if source.exists():
        target = BACKUP / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        existing.append(name)
    else:
        created.append(name)

status_path = ROOT / "DEVELOPMENT_STATUS.md"
if status_path.exists():
    shutil.copy2(status_path, BACKUP / "DEVELOPMENT_STATUS.md")
    existing.append("DEVELOPMENT_STATUS.md")
else:
    created.append("DEVELOPMENT_STATUS.md")

manifest = {
    "project": str(ROOT),
    "existing": existing,
    "created": created,
}
(BACKUP / "restore-manifest.json").write_text(
    json.dumps(manifest, indent=2), encoding="utf-8"
)

restore_script = r'''
from pathlib import Path
import json
import shutil

backup = Path(__file__).resolve().parent
manifest = json.loads((backup / "restore-manifest.json").read_text(encoding="utf-8"))
root = Path(manifest["project"])

for name in manifest["existing"]:
    source = backup / name
    destination = root / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)

for name in manifest["created"]:
    target = root / name
    if target.is_file():
        target.unlink()

print("Original project restored.")
'''
(BACKUP / "restore.py").write_text(restore_script.strip() + "\n", encoding="utf-8")
print("Backup created:", BACKUP)


def restore_original():
    subprocess.run([sys.executable, str(BACKUP / "restore.py")], check=True)


def update_status(test_status, build_status):
    marker = "## Highway Rush V2 — 0.2.0-alpha"
    old = ""
    if status_path.exists():
        old = status_path.read_text(encoding="utf-8")
    if marker in old:
        old = old.split(marker)[0].rstrip()

    content = f"""

{marker}

### Source implementation
- Curved divided highway
- Elevation and bridge sections
- Road banking and guardrails
- Streamed procedural environment
- Roadside signage
- Enhanced vehicle dynamics
- Body pitch, roll and suspension movement
- Bounding-box collision system
- Health, damage and accident state
- Procedural Bangladesh traffic vehicles
- Traffic following and congestion
- Three-colour signals
- Red-light violation warning
- Highway Drive mode
- Highway Race mode
- Rival coaches
- Overtake scoring
- Mobile race HUD
- Adaptive resolution
- Automated highway regression tests

### Automated verification
- Unit tests: {test_status}
- Production build: {build_status}

### Pending verification
- Android Chrome manual QA
- Mobile FPS measurements
- Collision tuning
- Traffic density tuning
- Long-duration memory profiling
- Real geographic route importing
- Production release approval

The V2 highway is fictional and does not represent a geographically
verified national road corridor.
"""
    status_path.write_text(old + content + "\n", encoding="utf-8")


try:
    for name, content in FILES.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        print("INSTALLED:", name)

    update_status("Not yet executed", "Not yet executed")

    npm = shutil.which("npm")
    has_dependencies = (ROOT / "node_modules" / "typescript").exists()

    if npm and has_dependencies and "--skip-checks" not in sys.argv:
        print("\n" + "=" * 64)
        print("  Running automated tests")
        print("=" * 64)
        test_result = subprocess.run([npm, "test"], cwd=ROOT)

        print("\n" + "=" * 64)
        print("  Checking TypeScript and Vite production build")
        print("=" * 64)
        build_result = subprocess.run([npm, "run", "build"], cwd=ROOT)

        tests_ok = test_result.returncode == 0
        build_ok = build_result.returncode == 0

        update_status(
            "Passed" if tests_ok else "Failed",
            "Passed" if build_ok else "Failed",
        )

        if not tests_ok or not build_ok:
            print("\nVALIDATION FAILED.")
            failed_copy = BACKUP / "failed-v2-source"
            for name in FILES:
                source = ROOT / name
                destination = failed_copy / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
            print("Failed V2 source preserved at:", failed_copy)
            print("Restoring original project files...")
            restore_original()
            print("\nYour original source files were restored.")
            print("Review the npm output above before deploying.")
            sys.exit(1)

        print("\nAUTOMATED TESTS PASSED.")
        print("PRODUCTION BUILD PASSED.")
    else:
        print("\nAutomated checks were not executed.")
        if "--skip-checks" in sys.argv:
            print("Reason: --skip-checks was supplied.")
        else:
            print("Reason: npm or local dependencies unavailable.")
        print("\nRun these commands:")
        print("  npm install")
        print("  npm test")
        print("  npm run build")

except Exception as error:
    print("\nINSTALLATION ERROR:", error)
    print("Restoring the original project...")
    restore_original()
    print("Original project restored.")
    sys.exit(1)

print("\n" + "=" * 64)
print("  PROJECT SHAPLA — V2 SOURCE INSTALLED")
print("=" * 64)
print("\nProject:", ROOT)
print("Backup:", BACKUP)
print("\nStart local server:")
print("  npm run dev")
print("\nReview before deployment:")
print("  git status")
print("  git diff --stat")
print("\nTo restore your original project:")
print('  python3 "' + str(BACKUP / "restore.py") + '"')
print("\nDo not deploy until tests and build pass.")
