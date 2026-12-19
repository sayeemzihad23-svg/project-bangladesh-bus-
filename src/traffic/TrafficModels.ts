import * as THREE from "three";

export type TrafficKind =
  | "rickshaw"
  | "easybike"
  | "cng"
  | "car"
  | "truck"
  | "bus";

export interface VehicleSpec {
  length: number;
  width: number;
  speed: number;
  acceleration: number;
}

export const SPECS: Record<TrafficKind, VehicleSpec> = {
  rickshaw: { length: 2.8, width: 1.25, speed: 4.6, acceleration: 0.75 },
  easybike: { length: 3.1, width: 1.45, speed: 7.5, acceleration: 1.0 },
  cng: { length: 3.2, width: 1.42, speed: 10.8, acceleration: 1.55 },
  car: { length: 4.5, width: 1.85, speed: 23, acceleration: 2.6 },
  truck: { length: 8.8, width: 2.45, speed: 15.5, acceleration: 0.95 },
  bus: { length: 11.7, width: 2.5, speed: 22, acceleration: 1.65 },
};

const geometry = new THREE.BoxGeometry(1, 1, 1);
const wheelGeometry = new THREE.CylinderGeometry(1, 1, 1, 10);
const materials = new Map<number, THREE.MeshLambertMaterial>();

function material(color: number): THREE.MeshLambertMaterial {
  let value = materials.get(color);
  if (!value) {
    value = new THREE.MeshLambertMaterial({ color });
    materials.set(color, value);
  }
  return value;
}

const bodyColors = [
  0xa52f31,
  0xe4e3d6,
  0x245281,
  0x217a55,
  0xb6b7b8,
  0xd4ad42,
];

export function createTrafficModel(
  kind: TrafficKind,
  variant: number
): THREE.Group {
  const root = new THREE.Group();
  const spec = SPECS[kind];
  const color = bodyColors[Math.abs(variant) % bodyColors.length];

  const box = (
    w: number,
    h: number,
    d: number,
    x: number,
    y: number,
    z: number,
    shade: number
  ) => {
    const mesh = new THREE.Mesh(geometry, material(shade));
    mesh.scale.set(w, h, d);
    mesh.position.set(x, y, z);
    root.add(mesh);
    return mesh;
  };

  const wheel = (x: number, z: number, radius: number) => {
    const mesh = new THREE.Mesh(wheelGeometry, material(0x171b1e));
    mesh.scale.set(radius, 0.21, radius);
    mesh.rotation.z = Math.PI / 2;
    mesh.position.set(x, radius, z);
    root.add(mesh);
  };

  if (kind === "rickshaw" || kind === "easybike" || kind === "cng") {
    const isCng = kind === "cng";
    const isRickshaw = kind === "rickshaw";
    const body = isCng ? 0x168345 : isRickshaw ? 0xbf4031 : 0x217d91;

    box(spec.width - 0.12, 0.65, isRickshaw ? 1.45 : 2.4, 0, 0.76, -0.22, body);
    box(
      spec.width - 0.08,
      0.18,
      1.65,
      0,
      1.92,
      -0.43,
      isCng ? 0x1c3026 : 0xe4b22c
    );

    for (const side of [-1, 1]) {
      box(0.07, 0.99, 0.08, side * (spec.width * 0.43), 1.42, -1.06, 0x344c3f);
      box(0.07, 0.99, 0.08, side * (spec.width * 0.43), 1.42, 0.24, 0x344c3f);
      wheel(side * (spec.width / 2 - 0.08), -0.78, 0.33);
    }

    if (isCng) {
      box(1.2, 0.72, 0.09, 0, 1.45, 0.74, 0x214542);
    }

    box(0.16, 0.77, 0.12, 0, 0.78, 1.05, 0x3d504a);
    wheel(0, 1.03, 0.34);
    box(0.33, 0.49, 0.28, 0, 1.15, 0.43, 0xe2dfbb);
    box(0.24, 0.27, 0.23, 0, 1.54, 0.43, 0x936441);
  }

  if (kind === "car") {
    box(1.83, 0.74, 4.42, 0, 0.79, 0, color);
    box(1.62, 0.62, 2.52, 0, 1.31, -0.18, 0x254350);
    box(1.63, 0.12, 2.26, 0, 1.65, -0.18, color);
  }

  if (kind === "truck") {
    box(2.42, 2.72, 5.85, 0, 1.93, -1.32, variant % 2 ? 0x376a85 : 0x8d7546);
    box(2.34, 2.22, 2.55, 0, 1.67, 3.02, 0xdbaa27);
    box(2.05, 0.81, 0.08, 0, 2.18, 4.31, 0x263f49);
    box(2.24, 0.26, 0.12, 0, 0.91, 4.35, 0x353b3c);
  }

  if (kind === "bus") {
    const liveries = [0x11704b, 0xb33135, 0x244d98, 0x279490, 0xb57c24];
    const livery = liveries[Math.abs(variant) % liveries.length];

    box(2.49, 2.98, 11.62, 0, 1.92, 0, 0xe9e7d7);
    box(2.51, 0.94, 11.67, 0, 0.98, 0, livery);
    box(2.52, 1.06, 10.64, 0, 2.51, 0, 0x193b49);
    box(2.52, 0.14, 11.69, 0, 1.59, 0, 0xe4ac39);
    box(2.15, 1.29, 0.08, 0, 2.52, 5.84, 0x183c4a);
    box(2.11, 1.02, 0.09, 0, 2.54, -5.84, 0x19343c);

    for (let i = 0; i < 6; i++) {
      box(2.54, 1.11, 0.07, 0, 2.53, -4.36 + i * 1.69, 0xced4c9);
    }
  }

  if (kind === "bus" || kind === "truck" || kind === "car") {
    for (const side of [-1, 1]) {
      const radius = kind === "car" ? 0.34 : 0.49;
      const x = side * (spec.width / 2 - 0.1);
      wheel(x, spec.length * 0.31, radius);
      wheel(x, -spec.length * 0.31, radius);
      box(
        0.29,
        0.18,
        0.08,
        x * 0.76,
        kind === "car" ? 0.78 : 1.04,
        spec.length / 2,
        0xffecba
      );
      const tail = box(
        0.22,
        0.24,
        0.08,
        x * 0.8,
        kind === "car" ? 0.79 : 1.09,
        -spec.length / 2,
        0xa92428
      );
      tail.name = "tail";
    }
  }

  return root;
}
