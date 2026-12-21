
// v4DipperAndBanner: creates Bengali highway banners + headlight dipper meshes
const BD_BANNERS = [
  ["DHAKA - COX", "মা-বাবার দোয়া"],
  ["ENA EXPRESS", "সাবধানে চলুন"],
  ["HANIF AC", "ওভারটেকিং নিষেধ"],
  ["GREEN LINE", "ঢাকা - চট্টগ্রাম"],
  ["SHYAMOLI", "দূরত্ব বজায় রাখুন"],
  ["DESH TRAVELS", "হর্ন বাজান"],
];

function createTrafficBanner(idx: number): THREE.Mesh {
  const [en, bn] = BD_BANNERS[Math.abs(idx) % BD_BANNERS.length];
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 128;
  const ctx = c.getContext("2d")!;
  ctx.fillStyle = idx % 2 === 0 ? "#0f5132" : "#7c2d12";
  ctx.fillRect(0, 0, 512, 128);
  ctx.strokeStyle = "#facc15";
  ctx.lineWidth = 4;
  ctx.strokeRect(4, 4, 504, 120);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 40px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(en, 256, 54);
  ctx.fillStyle = "#fde047";
  ctx.font = "bold 34px sans-serif";
  ctx.fillText(bn, 256, 102);
  const tex = new THREE.CanvasTexture(c);
  const mat = new THREE.MeshBasicMaterial({ map: tex, side: THREE.DoubleSide });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 0.68), mat);
  mesh.name = "bdBanner";
  return mesh;
}

function createDipperFlash(): THREE.Group {
  const g = new THREE.Group();
  g.name = "dipperFlash";

  // Soft radial fade texture so beams never look like sharp boxes
  const c = document.createElement("canvas");
  c.width = 64; c.height = 128;
  const ctx = c.getContext("2d")!;
  const grad = ctx.createLinearGradient(0, 0, 0, 128);
  grad.addColorStop(0.0, "rgba(255, 248, 200, 0.95)");
  grad.addColorStop(0.35, "rgba(255, 240, 170, 0.45)");
  grad.addColorStop(1.0, "rgba(255, 240, 170, 0.0)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 64, 128);
  const tex = new THREE.CanvasTexture(c);

  const beamMat = new THREE.MeshBasicMaterial({
    map: tex,
    color: 0xfff7cc,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    side: THREE.DoubleSide,
  });

  // Left & Right forward-projecting light cones (pointing along +Z)
  for (const xOff of [-0.75, 0.75]) {
    const cone = new THREE.Mesh(new THREE.ConeGeometry(1.85, 16, 16, 1, true), beamMat);
    cone.rotation.x = -Math.PI / 2; // Narrow tip at bulb, shoots forward
    cone.position.set(xOff, -0.15, 8.0);
    g.add(cone);

    // Bright bulb core flare
    const bulb = new THREE.Mesh(
      new THREE.CircleGeometry(0.28, 12),
      new THREE.MeshBasicMaterial({
        color: 0xffffe0,
        transparent: true,
        opacity: 0.0,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.DoubleSide,
      })
    );
    bulb.position.set(xOff, 0, 0.1);
    bulb.name = "dipperBulb";
    g.add(bulb);
  }
  return g;
}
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
    if (direction < 0 && (kind === "bus" || kind === "truck")) {
      const b = createTrafficBanner(Math.floor(s));
      b.position.set(0, kind === "bus" ? 3.25 : 2.65, 5.1);
      b.rotation.y = Math.PI;
      mesh.add(b);
      const d = createDipperFlash();
      d.position.set(0, 1.15, 5.4);
      d.rotation.y = Math.PI;
      mesh.add(d);
    }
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
    const rDir = this.rng();
const isParked = rDir >= 0.90;
const direction = rDir < 0.40 ? 1 : (rDir < 0.90 ? -1 : 1);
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
      // v4Dipper: pulse headlight high-beam flash for oncoming traffic
      if (direction < 0 && actor.mesh) {
        const dGroup = actor.mesh.getObjectByName("dipperFlash");
        if (dGroup) {
          const playerS = (this as any).lastPlayerS || 0;
          const distAhead = actor.s - playerS; // positive = oncoming car is in front of us
          const shouldFlash = distAhead > 6 && distAhead < 95;
          const isNight = Boolean((window as any).__v4Night || (document.body.innerText.includes("NIGHT")));
          // Trigger ONE-TIME double-flash when oncoming car enters 20m..95m range
          const aAny = actor as any;
          if (shouldFlash && !aAny._dipperDone && !aAny._dipperStart) {
            aAny._dipperStart = performance.now();
          }
          let flashOn = false;
          if (aAny._dipperStart && !aAny._dipperDone) {
            const elapsed = performance.now() - aAny._dipperStart;
            if (elapsed < 160 || (elapsed > 300 && elapsed < 480)) {
              flashOn = true; // Beep-beep double dipper!
            } else if (elapsed >= 600) {
              aAny._dipperDone = true; // Stop after 2 flashes
            }
          }
          const baseOp = isNight ? 0.32 : 0.0; // Always on softly at night
          const targetOp = flashOn ? 0.88 : baseOp;
          const bulbOp = flashOn ? 0.98 : (isNight ? 0.65 : 0.0);
          dGroup.traverse((child: any) => {
            if (child.isMesh && child.material) {
              child.material.opacity = child.name === "dipperBulb" ? bulbOp : targetOp;
            }
          });
        }
      }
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
      (this as any).lastPlayerS = player.s;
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
