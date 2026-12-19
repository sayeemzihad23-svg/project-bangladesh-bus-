import * as THREE from "three";
import type { BusModel } from "../vehicles/BusModel";

export class CameraRig {
  private mode = 0;
  private readonly positions = [
    new THREE.Vector3(0, 5.8, -15),
    new THREE.Vector3(-0.65, 2.48, 4.53),
    new THREE.Vector3(0, 3.8, 15),
    new THREE.Vector3(13, 4.1, -2)
  ];
  private readonly targets = [
    new THREE.Vector3(0, 1.9, 4),
    new THREE.Vector3(-0.65, 2.32, 35),
    new THREE.Vector3(0, 1.9, 0),
    new THREE.Vector3(0, 1.8, 1)
  ];
  private position = new THREE.Vector3();
  private target = new THREE.Vector3();

  constructor(private camera: THREE.PerspectiveCamera, private bus: BusModel) {}

  next(): void {
    this.mode = (this.mode + 1) % this.positions.length;
  }

  update(): void {
    const root = this.bus.root;
    this.bus.exterior.visible = this.mode !== 1;
    this.bus.cockpit.visible = this.mode === 1;
    this.position.copy(this.positions[this.mode]).applyQuaternion(root.quaternion).add(root.position);
    this.target.copy(this.targets[this.mode]).applyQuaternion(root.quaternion).add(root.position);
    this.camera.position.copy(this.position);
    this.camera.lookAt(this.target);
  }
}
