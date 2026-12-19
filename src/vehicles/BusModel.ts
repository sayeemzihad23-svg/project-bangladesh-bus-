import { FLEET, type FleetSpec } from "./BusFleet";
import * as THREE from "three";

export class BusModel {
  readonly root = new THREE.Group();
  readonly exterior = new THREE.Group();
  readonly cockpit = new THREE.Group();
  private wheels: THREE.Mesh[] = [];
  private fleetExtras = new THREE.Group();
  private extraWheels: THREE.Mesh[] = [];
  private accentMaterials: Array<{
    material: THREE.MeshStandardMaterial;
    kind: "body" | "stripe" | "roof";
  }> = [];

  constructor() {
    this.root.add(this.exterior, this.cockpit);
    const box = (
      parent: THREE.Group, w: number, h: number, d: number,
      color: number, x: number, y: number, z: number
    ) => {
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        new THREE.MeshStandardMaterial({ color, roughness: 0.72 })
      );
      mesh.position.set(x, y, z);
      parent.add(mesh);
      return mesh;
    };
    const shell = this.exterior;
    box(shell, 2.5, 2.94, 12, 0xece8d9, 0, 1.96, 0);
    box(shell, 2.52, 0.78, 12.02, 0x076d58, 0, 0.96, 0);
    box(shell, 2.48, 0.19, 11.85, 0xf5f1df, 0, 3.51, 0);
    box(shell, 1.8, 0.24, 3.8, 0xb7c3bf, 0, 3.7, -0.4);
    for (const side of [-1, 1]) {
      for (let i = 0; i < 8; i++) {
        box(shell, 0.045, 1.15, 1.31, 0x173443, side * 1.26, 2.54, -4.94 + i * 1.4);
      }
      box(shell, 0.055, 0.13, 11.72, 0xd9ae4a, side * 1.27, 1.47, 0);
      box(shell, 0.06, 0.08, 11.72, 0xb53a3b, side * 1.27, 1.62, 0);
      box(shell, 0.25, 0.48, 0.16, 0x202f34, side * 1.53, 2.63, 5.58);
      box(shell, 0.36, 0.07, 0.08, 0x202f34, side * 1.4, 2.8, 5.58);
      for (const z of [-3.2, 3.4]) {
        const wheel = new THREE.Mesh(
          new THREE.CylinderGeometry(0.51, 0.51, 0.32, 20),
          new THREE.MeshStandardMaterial({ color: 0x17191a })
        );
        wheel.rotation.z = Math.PI / 2;
        wheel.position.set(side * 1.14, 0.53, z);
        shell.add(wheel);
        this.wheels.push(wheel);
        const hub = new THREE.Mesh(
          new THREE.CylinderGeometry(0.28, 0.28, 0.34, 16),
          new THREE.MeshStandardMaterial({ color: 0xa2a7a4, metalness: 0.5 })
        );
        hub.rotation.z = Math.PI / 2;
        hub.position.copy(wheel.position);
        shell.add(hub);
      }
      box(shell, 0.53, 0.21, 0.06, 0xffefba, side * 0.77, 1.02, 6.03);
      box(shell, 0.2, 0.6, 0.06, 0xc82f32, side * 1.02, 1.13, -6.03);
    }
    box(shell, 2.22, 1.38, 0.06, 0x163642, 0, 2.46, 6.04);
    box(shell, 2.17, 1.03, 0.06, 0x193944, 0, 2.48, -6.04);
    box(shell, 1.56, 0.26, 0.07, 0x1d302f, 0, 1.36, 6.05);
    box(shell, 1.65, 0.42, 0.07, 0x223837, 0, 1.78, -6.05);
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 96;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "#075846";
    ctx.fillRect(0, 0, 512, 96);
    ctx.fillStyle = "#f5e4a5";
    ctx.textAlign = "center";
    ctx.font = "bold 43px Arial";
    ctx.fillText("PADMA HORIZON", 256, 63);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    for (const end of [-1, 1]) {
      const sign = new THREE.Mesh(
        new THREE.PlaneGeometry(2.22, 0.39),
        new THREE.MeshBasicMaterial({ map: texture })
      );
      sign.position.set(0, 3.22, end * 6.09);
      if (end < 0) sign.rotation.y = Math.PI;
      shell.add(sign);
    }
    box(this.cockpit, 2.3, 0.35, 0.65, 0x263639, 0, 1.62, 5.28);
    box(this.cockpit, 0.62, 0.22, 0.22, 0x132329, -0.65, 1.9, 5.13);
    for (const side of [-1, 1]) {
      box(this.cockpit, 0.09, 2.1, 0.1, 0x273538, side * 1.14, 2.39, 5.72);
    }
    this.cockpit.visible = false;
    this.exterior.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      const material = object.material;
      if (!(material instanceof THREE.MeshStandardMaterial)) {
        return;
      }
      const color = material.color.getHex();
      if (color === 0x076d58) {
        this.accentMaterials.push({ material, kind: "body" });
      }
      if (color === 0xd9ae4a || color === 0xb53a3b) {
        this.accentMaterials.push({ material, kind: "stripe" });
      }
      if (color === 0xf5f1df) {
        this.accentMaterials.push({ material, kind: "roof" });
      }
    });
    this.exterior.add(this.fleetExtras);
    this.configureFleet(FLEET[0]);
  }

  configureFleet(_fleet: unknown): void {}
  update(x: number, z: number, heading: number, speed: number, dt: number): void {
    this.root.position.set(x, 0.04, z);
    this.root.rotation.y = heading;
    for (const wheel of this.extraWheels) {
      wheel.rotateY((speed / 0.49) * dt);
    }
    for (const wheel of this.wheels) {
      wheel.rotateY((speed / 0.51) * dt);
    }
  }
}
