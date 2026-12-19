import { roadProfile } from "./RoadProfile";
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
        const profile = roadProfile(s);
        const positions = profile.divider
          ? [0.65, profile.carriagewayWidth + 0.65]
          : [profile.carriagewayWidth + 0.65];
        for (const laneSide of positions) {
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
