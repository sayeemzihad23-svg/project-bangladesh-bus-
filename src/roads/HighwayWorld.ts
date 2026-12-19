import { roadProfile } from "./RoadProfile";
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
      color: number,
      endU1 = u1,
      endU2 = u2
    ) => {
      const a = roadPoint(s1, u1, height);
      const b = roadPoint(s2, endU1, height);
      const c = roadPoint(s1, u2, height);
      const d = roadPoint(s2, endU2, height);
      const shade = new THREE.Color(color);
      for (const point of [a, b, c, b, d, c]) {
        positions.push(point.x, point.y, point.z);
        colors.push(shade.r, shade.g, shade.b);
      }
    };

    for (let s = start; s < end; s += 2.5) {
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

    for (const signal of SIGNALS) {
      for (const dir of [1, -1]) {
        const line = stopLine(signal, dir);
        if (line >= start && line < end) {
          strip(line - 0.3, line + 0.3, 0.7 * dir, (roadProfile(line).carriagewayWidth - 0.45) * dir, 0.042, 0xffffff);
          const crossings = Math.max(
              3,
              Math.floor(roadProfile(signal).carriagewayWidth - 1)
            );
            for (let i = 0; i < crossings; i++) {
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
      const profile = roadProfile(s);
      const u = side * (profile.asphaltEdge + profile.shoulderWidth + 8 + random() * 40);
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
      box(s, roadProfile(s).asphaltEdge + 6.1, 4.8, 0.24, 9.6, 0.24, 0x898d82, false);
      box(s, roadProfile(s).asphaltEdge + 6.1, 8.9, 2.65, 0.17, 0.22, 0x4a514b, false);
      for (const offset of [-0.93, 0.93]) {
        box(s, roadProfile(s).asphaltEdge + 6.1 + offset, 9.12, 0.15, 0.34, 0.16, 0xe3e8e3, false);
      }
    }

    for (let i = 0; i < 4; i++) {
      const s = start + 12 + i * 23;
      if (isBridge(s)) continue;
      for (const side of [-1, 1]) {
        const u = side * (roadProfile(s).asphaltEdge + 29 + random() * 28);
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
        if (roadProfile(s).terminal) continue;
        const u = side * (roadProfile(s).asphaltEdge + 11 + random() * 4);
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
      box(ms, roadProfile(ms).asphaltEdge + 2.75, 0.62, 0.7, 1.24, 0.36, 0xf3f2da, false);
      box(ms, roadProfile(ms).asphaltEdge + 2.75, 1.25, 0.71, 0.33, 0.37, 0x126745, false);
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
      box(s, roadProfile(s).asphaltEdge + 3.6, 3.4, 0.19, 6.8, 0.19, 0x82918b, false);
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
