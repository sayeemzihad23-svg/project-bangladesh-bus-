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
