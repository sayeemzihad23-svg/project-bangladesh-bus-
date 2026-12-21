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
            new THREE.BoxGeometry(0.06, 0.08, 0.08),
            new THREE.MeshStandardMaterial({ color: 0x111827, metalness: 0.75, roughness: 0.12 })
          );
          bolt.position.set(side * 0.153, Math.sin(angle) * 0.19, Math.cos(angle) * 0.19);
          assembly.add(bolt);
        }
        const spoke = new THREE.Mesh(
          new THREE.BoxGeometry(0.05, 0.56, 0.07),
          new THREE.MeshStandardMaterial({ color: 0xfacc15, roughness: 0.4 })
        );
        spoke.position.set(side * 0.155, 0, 0);
        assembly.add(spoke);
        const spoke2 = new THREE.Mesh(
          new THREE.BoxGeometry(0.05, 0.07, 0.56),
          new THREE.MeshStandardMaterial({ color: 0xe5e7eb, roughness: 0.4 })
        );
        spoke2.position.set(side * 0.155, 0, 0);
        assembly.add(spoke2);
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
