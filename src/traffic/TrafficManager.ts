import { roadProfile, trafficLaneOffset } from "../roads/RoadProfile";
import { STOPS } from "../routing/BangladeshRoutes";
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
          const extendedLane =
            roadProfile(s).lanes === 8 && lane === OUTER_LANE && this.random() < 0.5
              ? this.random() < 0.5
                ? 10.7
                : 14.8
              : lane;
          const allowed = roadProfile(s).lanes !== 2 || lane === INNER_LANE;
          const nearTerminal = STOPS.some(stop => Math.abs(stop.s - s) < 23);
          if (allowed && !nearTerminal) {
            this.spawn(kind, s, extendedLane, direction);
          }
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

  clearSpawnArea(s: number, u: number, playerLength: number): void {
    this.vehicles = this.vehicles.filter(vehicle => {
      const overlaps =
        !vehicle.rival &&
        Math.abs(vehicle.s - s) < (vehicle.length + playerLength) / 2 + 4 &&
        Math.abs(vehicle.u - u) < vehicle.width / 2 + 2;
      if (overlaps) this.release(vehicle);
      return !overlaps;
    });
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
      length: player.fleet.length,
      width: player.fleet.width,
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
      const profile = roadProfile(vehicle.s);
      const aheadProfile = roadProfile(vehicle.s + direction * 42);
      if (profile.lanes === 2 || aheadProfile.lanes === 2) {
        vehicle.targetLane = INNER_LANE;
      } else if (vehicle.targetLane > OUTER_LANE && aheadProfile.lanes !== 8) {
        vehicle.targetLane = OUTER_LANE;
      }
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
        scanLane(trafficLaneOffset(vehicle.s, vehicle.targetLane) * direction);
      }

      const mayOvertake = profile.lanes !== 2 && (
        vehicle.rival ||
        vehicle.kind === "car" ||
        vehicle.kind === "bus" ||
        vehicle.kind === "cng");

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

      if (profile.terminal) {
        target = Math.min(target, 8.15);
      } else if (profile.lanes === 2) {
        target = Math.min(target, 16.25);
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

      let targetU = trafficLaneOffset(vehicle.s, vehicle.targetLane) * direction;
      if (profile.lanes !== 2 && (vehicle.kind === "rickshaw" || vehicle.kind === "easybike")) {
        targetU +=
          direction *
          (0.48 + 0.16 * Math.sin(this.simulationTime * 0.8 + vehicle.id));
      }

      const lateralStep = (vehicle.rival ? 1.7 : 1.15) * dt;
      vehicle.u += clamp(targetU - vehicle.u, -lateralStep, lateralStep);
      const laneEdge = profile.carriagewayWidth - vehicle.width / 2 - 0.12;
      vehicle.u =
        direction *
        clamp(
          vehicle.u * direction,
          vehicle.width / 2 + 0.12,
          Math.max(vehicle.width / 2 + 0.12, laneEdge)
        );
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
