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
    this.mode = ((mode % 3) + 3) % 3;
    this.scene.background = this.mode === 0 ? new THREE.Color(0x87ceeb) : this.skies[this.mode];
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

    // Filling station canopy every ~2400m
    if (start >= 1200 && end <= road.route.length - 400 && Math.floor(start / 2400) !== Math.floor((start - SIZE) / 2400)) {
      const fs = Math.floor(start / 2400) * 2400 + 1500;
      const fu = road.profile(fs).leftEdge + 6.5;
      box(fs, fu, 0.15, 7.5, 0.3, 22, 0xb8bcb4, true);
      box(fs, fu, 5.2, 8.2, 0.65, 22, 0x0b6e4f, true);
      for (const offset of [-8, 8]) box(fs, fu, 2.6, 0.45, 5.2, 0.45, 0xe8ece8, true);
      for (const offset of [-4, 4]) box(fs, fu - 1.5, 1.0, 0.9, 1.8, 0.65, 0xd64538, true);
      sign(fs - 10, fu, 4.9, 6.2, 1.5, "FILLING STATION", "ফিলিং স্টেশন • তেল", "#c26a12");
    }

    // 3D Traffic Police checkpoint every ~3200m
    if (start >= 900 && end <= road.route.length - 600 && Math.floor(start / 3200) !== Math.floor((start - SIZE) / 3200)) {
      const ps = Math.floor(start / 3200) * 3200 + 2100;
      const pu = road.profile(ps).leftEdge + 2.2;
      box(ps, pu, 0.9, 0.55, 1.0, 0.4, 0x1e3a8a, true); // uniform torso
      box(ps, pu, 1.62, 0.35, 0.35, 0.35, 0xd4a373, true); // head
      box(ps, pu, 1.85, 0.4, 0.14, 0.4, 0x0f172a, true); // cap
      box(ps, pu - 0.55, 1.35, 0.25, 0.65, 0.25, 0xef4444, true); // red signal baton
      sign(ps - 8, pu + 1.2, 3.2, 4.4, 1.2, "TRAFFIC POLICE", "সিগন্যাল মেনে চলুন", "#b91c1c");
    }

    // Roadside pedestrians every ~600m
    if (start >= 400 && end <= road.route.length - 300) {
      const pedS = start + 180;
      const side = (index % 2 === 0 ? 1 : -1);
      const pedU = side * (road.profile(pedS).rightEdge - 1.1);
      box(pedS, pedU, 0.45, 0.32, 0.9, 0.26, 0x334155, true); // legs
      box(pedS, pedU, 1.15, 0.42, 0.65, 0.3, index % 3 === 0 ? 0xe11d48 : index % 3 === 1 ? 0x0284c7 : 0x16a34a, true); // shirt
      box(pedS, pedU, 1.62, 0.3, 0.3, 0.3, 0xc68642, true); // head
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

  // v4RealBDWorld: Bangladeshi buildings, red-white bollards, flyover railings, bridges, river water & toll plaza
  private addBDChunkDecor(group: THREE.Group, startS: number, endS: number, road: any): void {
    const midS = (startS + endS) * 0.5;
    const profile = road.profile(midS);
    const leftEdge = profile.leftEdge ?? -7;
    const rightEdge = profile.rightEdge ?? 7;

    const isFlyover = midS >= 150 && midS <= 1950; // Jatrabari / Mayor Hanif Flyover
    const isBridge =
      (midS >= 8200 && midS <= 9000) ||   // Kanchpur Bridge
      (midS >= 24100 && midS <= 25400) || // Meghna Bridge
      (midS >= 39500 && midS <= 41000);   // Meghna-Gumti Bridge
    const isToll = midS >= 23800 && midS <= 24100; // Meghna Toll Plaza

    const pos = new THREE.Vector3();
    const put = (mesh: THREE.Object3D, s: number, u: number, y: number) => {
      road.point(s, u, y, pos);
      mesh.position.copy(pos);
      mesh.rotation.y = road.yaw(s);
      group.add(mesh);
    };

    const redMat = new THREE.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.7 });
    const whiteMat = new THREE.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.7 });
    const concMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.85 });
    const waterMat = new THREE.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.2, metalness: 0.35 });
    const bldgColors = [0xe2d5c4, 0xd4a373, 0xcbd5e1, 0xfde68a, 0xbfa59e, 0xa7f3d0];

    // 1. Red-White Highway Bollards along both edges (skip on bridges)
    if (!isBridge && !isFlyover) {
      for (let s = startS + 6; s < endS; s += 18) {
        for (const u of [leftEdge - 0.9, rightEdge + 0.9]) {
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.95, 0.28), whiteMat);
          const cap = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.32, 0.3), redMat);
          cap.position.y = 0.22;
          post.add(cap);
          put(post, s, u, 0.48);
        }
      }
    }

    // 2. Flyover concrete side walls & pillars
    if (isFlyover) {
      const len = endS - startS;
      for (const u of [leftEdge - 0.35, rightEdge + 0.35]) {
        const wall = new THREE.Mesh(new THREE.BoxGeometry(0.45, 1.35, len), concMat);
        put(wall, midS, u, 0.68);
      }
    }

    // 3. Bridge steel guardrails + blue river water underneath
    if (isBridge) {
      const len = endS - startS;
      const river = new THREE.Mesh(new THREE.PlaneGeometry(140, len + 20), waterMat);
      river.rotation.x = -Math.PI / 2;
      put(river, midS, 0, -4.5);
      for (const u of [leftEdge - 0.4, rightEdge + 0.4]) {
        const rail = new THREE.Mesh(new THREE.BoxGeometry(0.4, 1.5, len), concMat);
        put(rail, midS, u, 0.75);
      }
    }

    // 4. Meghna Toll Plaza overhead canopy
    if (isToll) {
      const width = rightEdge - leftEdge + 6;
      const canopy = new THREE.Mesh(
        new THREE.BoxGeometry(width, 1.2, 8),
        new THREE.MeshStandardMaterial({ color: 0x0f766e, roughness: 0.5 })
      );
      put(canopy, midS, (leftEdge + rightEdge) * 0.5, 6.8);
      for (const u of [leftEdge - 1, rightEdge + 1, (leftEdge + rightEdge) * 0.5]) {
        const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.9, 6.8, 1.2), whiteMat);
        put(pillar, midS, u, 3.4);
      }
    }

    // 5. Roadside Bangladeshi buildings & shops (every chunk except bridges/flyovers)
    if (!isBridge && !isFlyover && !isToll) {
      for (const side of [-1, 1]) {
        const baseU = side < 0 ? leftEdge - 9.5 : rightEdge + 9.5;
        const count = 2;
        for (let i = 0; i < count; i++) {
          const s = startS + (endS - startS) * (i === 0 ? 0.25 : 0.75);
          const seed = Math.abs(Math.sin(s * 0.13 + side * 7.1));
          const w = 7 + seed * 6;
          const h = 5 + ((seed * 17) % 14); // 2 to 5 story BD buildings
          const d = 8 + ((seed * 9) % 7);
          const col = bldgColors[Math.floor(seed * bldgColors.length) % bldgColors.length];
          const bldg = new THREE.Mesh(
            new THREE.BoxGeometry(w, h, d),
            new THREE.MeshStandardMaterial({ color: col, roughness: 0.9 })
          );
          // Dark roof rim
          const rim = new THREE.Mesh(new THREE.BoxGeometry(w + 0.3, 0.35, d + 0.3), concMat);
          rim.position.y = h / 2 + 0.15;
          bldg.add(rim);
          put(bldg, s, baseU + side * (w * 0.5 + 1.5), h / 2);
        }
      }
    }
  }

}
