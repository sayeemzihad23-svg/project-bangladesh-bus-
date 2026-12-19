import type { FleetSpec } from "../vehicles/BusFleet";
import * as THREE from "three";
import type { BusModel } from "../vehicles/BusModel";

export class HighwayCamera {
  private mode = 0;
  private shake = 0;
  private initialized = false;
  private desired = new THREE.Vector3();
  private look = new THREE.Vector3();

  private positions = [
    new THREE.Vector3(0, 5.7, -15.8),
    new THREE.Vector3(-0.62, 2.56, 4.58),
    new THREE.Vector3(0, 3.9, 15),
    new THREE.Vector3(12.5, 4.5, -2.5),
    new THREE.Vector3(0, 3.2, -6.5),
  ];

  private targets = [
    new THREE.Vector3(0, 1.8, 7),
    new THREE.Vector3(-0.62, 2.31, 42),
    new THREE.Vector3(0, 1.85, 0),
    new THREE.Vector3(0, 1.8, 1),
    new THREE.Vector3(0, 2.1, -45),
  ];

  constructor(private camera: THREE.PerspectiveCamera, private model: BusModel) {}

  configureFleet(fleet: FleetSpec): void {
    const length = fleet.length;
    const cabinHeight = Math.min(1.12, fleet.height / 3.65);
    this.positions[0].set(0, fleet.height + 2.05, -length - 3.8);
    this.positions[1].set(-0.62, 2.56 * cabinHeight, (4.58 * length) / 12.18);
    this.targets[1].set(-0.62, 2.31 * cabinHeight, 42);
    this.positions[2].set(0, fleet.height + 0.25, length + 3);
    this.positions[3].set(length + 0.5, fleet.height + 0.85, -2.5);
    this.positions[4].set(0, 3.2, -length / 2 - 0.6);
    this.initialized = false;
  }

  next(): void {
    this.mode = (this.mode + 1) % this.positions.length;
    this.initialized = false;
  }

  reset(): void {
    this.shake = 0;
    this.initialized = false;
  }

  impact(energy: number): void {
    this.shake = Math.max(this.shake, Math.min(0.68, energy * 0.027));
  }

  update(dt: number, speed: number): void {
    const root = this.model.root;
    this.model.exterior.visible = this.mode !== 1;
    this.model.cockpit.visible = this.mode === 1;

    this.desired
      .copy(this.positions[this.mode])
      .applyQuaternion(root.quaternion)
      .add(root.position);
    this.look
      .copy(this.targets[this.mode])
      .applyQuaternion(root.quaternion)
      .add(root.position);

    const smoothing = this.mode === 1 ? 100 : 10;
    if (!this.initialized || dt <= 0) {
      this.camera.position.copy(this.desired);
      this.initialized = true;
    } else {
      this.camera.position.lerp(this.desired, 1 - Math.exp(-smoothing * dt));
    }

    if (this.shake > 0.001) {
      this.camera.position.x += (Math.random() - 0.5) * this.shake;
      this.camera.position.y += (Math.random() - 0.5) * this.shake;
      this.camera.position.z += (Math.random() - 0.5) * this.shake;
      this.shake *= Math.exp(-5.4 * dt);
    }

    this.camera.lookAt(this.look);

    const desiredFov =
      (this.mode === 1 ? 72 : 63) + Math.min(5, Math.abs(speed) * 0.16);
    if (Math.abs(this.camera.fov - desiredFov) > 0.05) {
      this.camera.fov += (desiredFov - this.camera.fov) * Math.min(1, dt * 5);
      this.camera.updateProjectionMatrix();
    }
  }
}
