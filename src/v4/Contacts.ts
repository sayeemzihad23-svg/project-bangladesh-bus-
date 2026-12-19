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
