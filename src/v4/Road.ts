import { N1_YAWS } from "./n1_yaws";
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
    // Use real GPS N1 (Dhaka -> Chittagong -> Cox's Bazar) curvature!
    const t = clamp(s / Math.max(1, this.route.length), 0, 0.9999);
    const f = t * (N1_YAWS.length - 1);
    const i = Math.floor(f);
    const a = N1_YAWS[i] ?? 0;
    const b = N1_YAWS[Math.min(i + 1, N1_YAWS.length - 1)] ?? a;
    return a + (b - a) * (f - i);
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
      divider: divided && (Math.floor(s / 180) % 5 < 2),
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
