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

const boxGeo = new THREE.BoxGeometry(1, 1, 1);
const wheelGeo = new THREE.CylinderGeometry(1, 1, 1, 16);
const rimGeo = new THREE.CylinderGeometry(0.62, 0.62, 1.04, 12);
const lightGeo = new THREE.CylinderGeometry(1, 1, 1, 12);

const matCache = new Map<string, THREE.Material>();

function stdMat(color: number, roughness = 0.45, metalness = 0.15): THREE.MeshStandardMaterial {
  const key = `s_${color}_${roughness}_${metalness}`;
  let m = matCache.get(key) as THREE.MeshStandardMaterial;
  if (!m) {
    m = new THREE.MeshStandardMaterial({ color, roughness, metalness });
    matCache.set(key, m);
  }
  return m;
}

function glassMat(color = 0x102030): THREE.MeshStandardMaterial {
  const key = `g_${color}`;
  let m = matCache.get(key) as THREE.MeshStandardMaterial;
  if (!m) {
    m = new THREE.MeshStandardMaterial({ color, roughness: 0.08, metalness: 0.65 });
    matCache.set(key, m);
  }
  return m;
}

function glowMat(color: number): THREE.MeshBasicMaterial {
  const key = `l_${color}`;
  let m = matCache.get(key) as THREE.MeshBasicMaterial;
  if (!m) {
    m = new THREE.MeshBasicMaterial({ color });
    matCache.set(key, m);
  }
  return m;
}

const busLiveries = [
  { body: 0x0f766e, stripe: 0xfacc15, roof: 0xf8fafc }, // Green Line / Teal
  { body: 0xb91c1c, stripe: 0xfef08a, roof: 0xf1f5f9 }, // Hanif Red
  { body: 0x1d4ed8, stripe: 0xe2e8f0, roof: 0xf8fafc }, // Shyamoli Blue
  { body: 0x991b1b, stripe: 0xffffff, roof: 0xfef2f2 }, // Ena Crimson
  { body: 0x15803d, stripe: 0xfde047, roof: 0xf0fdf4 }, // Padma Green
  { body: 0xc2410c, stripe: 0xfef3c7, roof: 0xfff7ed }, // Orange Express
];

const carColors = [0xe2e8f0, 0x1e293b, 0x991b1b, 0x1d4ed8, 0x64748b, 0xd4ad42];

export function createTrafficModel(kind: TrafficKind, variant: number): THREE.Group {
  const root = new THREE.Group();
  const v = Math.abs(variant);

  const box = (w: number, h: number, d: number, x: number, y: number, z: number, mat: THREE.Material) => {
    const mesh = new THREE.Mesh(boxGeo, mat);
    mesh.scale.set(w, h, d);
    mesh.position.set(x, y, z);
    root.add(mesh);
    return mesh;
  };

  const wheel = (x: number, y: number, z: number, r: number, t: number) => {
    const tire = new THREE.Mesh(wheelGeo, stdMat(0x18181b, 0.9, 0.0));
    tire.rotation.z = Math.PI / 2;
    tire.scale.set(r, t, r);
    tire.position.set(x, y, z);
    root.add(tire);

    const rim = new THREE.Mesh(rimGeo, stdMat(0xd4d4d8, 0.25, 0.7));
    rim.rotation.z = Math.PI / 2;
    rim.scale.set(r, t, r);
    rim.position.set(x, y, z);
    root.add(rim);
  };

  const roundLight = (x: number, y: number, z: number, r: number, color: number) => {
    const mesh = new THREE.Mesh(lightGeo, glowMat(color));
    mesh.rotation.x = Math.PI / 2;
    mesh.scale.set(r, 0.06, r);
    mesh.position.set(x, y, z);
    root.add(mesh);
  };

  if (kind === "cng") {
    // Realistic Dhaka Green-Black CNG Auto Rickshaw
    const green = stdMat(0x0b7a3b, 0.38, 0.2);
    const black = stdMat(0x1c1c1e, 0.75, 0.05);
    const chrome = stdMat(0xd4d4d8, 0.2, 0.8);

    // Lower body chassis
    box(1.36, 0.42, 2.75, 0, 0.44, -0.05, green);
    // Curved front nose cowling
    box(1.06, 0.68, 0.58, 0, 0.62, 1.25, green);
    // Front black mudguard
    box(0.32, 0.22, 0.52, 0, 0.32, 1.38, black);
    // Windshield frame & glass
    box(1.12, 0.48, 0.08, 0, 1.18, 1.12, glassMat(0x0f172a));
    // Black curved canopy roof
    box(1.34, 0.14, 2.25, 0, 1.62, -0.15, black);
    // Side pillars & green cage bars
    box(0.06, 0.96, 0.06, -0.62, 1.12, -1.18, black);
    box(0.06, 0.96, 0.06, 0.62, 1.12, -1.18, black);
    box(0.06, 0.82, 0.06, -0.62, 1.12, 0.25, black);
    box(0.06, 0.82, 0.06, 0.62, 1.12, 0.25, black);
    // Yellow CNG roof stripe
    box(1.36, 0.06, 0.28, 0, 0.67, -0.25, stdMat(0xfacc15, 0.4, 0.1));
    // Rear engine hood
    box(1.28, 0.55, 0.45, 0, 0.72, -1.32, green);
    // Front single headlight & bumper
    roundLight(0, 0.66, 1.56, 0.11, 0xfef08a);
    box(1.1, 0.08, 0.08, 0, 0.36, 1.55, chrome);
    // Tail lights
    box(0.18, 0.1, 0.06, -0.45, 0.62, -1.55, glowMat(0xef4444));
    box(0.18, 0.1, 0.06, 0.45, 0.62, -1.55, glowMat(0xef4444));
    // 3 Wheels (1 front, 2 rear)
    wheel(0, 0.24, 1.32, 0.24, 0.14);
    wheel(-0.62, 0.24, -0.95, 0.24, 0.14);
    wheel(0.62, 0.24, -0.95, 0.24, 0.14);
    return root;
  }

  if (kind === "bus") {
    // Detailed Bangladeshi Highway AC Coach
    const liv = busLiveries[v % busLiveries.length];
    const bodyMat = stdMat(liv.body, 0.32, 0.25);
    const roofMat = stdMat(liv.roof, 0.38, 0.15);
    const stripeMat = stdMat(liv.stripe, 0.35, 0.2);
    const darkTrim = stdMat(0x18181b, 0.6, 0.1);
    const win = glassMat(0x0b1929);

    // Lower chassis skirt
    box(2.46, 0.92, 11.4, 0, 0.85, 0, bodyMat);
    // Livery speed stripe
    box(2.52, 0.26, 10.6, 0, 1.35, 0, stripeMat);
    // Upper window band
    box(2.48, 1.15, 11.35, 0, 2.02, 0, win);
    // Window pillars for realistic coach look
    for (let z = -4.2; z <= 4.2; z += 1.68) {
      box(2.51, 1.18, 0.14, 0, 2.02, z, bodyMat);
    }
    // Roof cap
    box(2.44, 0.28, 11.2, 0, 2.74, 0, roofMat);
    // Dual Roof AC units
    box(1.55, 0.28, 2.4, 0, 2.98, 1.6, roofMat);
    box(1.45, 0.24, 1.9, 0, 2.96, -2.0, roofMat);
    // Front panoramic windshield & destination board
    box(2.36, 1.32, 0.08, 0, 1.95, 5.71, win);
    box(1.65, 0.22, 0.09, 0, 2.66, 5.72, glowMat(0xfde047));
    // Front & rear heavy bumpers
    box(2.52, 0.36, 0.24, 0, 0.52, 5.74, darkTrim);
    box(2.52, 0.36, 0.24, 0, 0.52, -5.74, darkTrim);
    // Side wing mirrors
    box(0.18, 0.42, 0.1, -1.36, 2.05, 5.35, darkTrim);
    box(0.18, 0.42, 0.1, 1.36, 2.05, 5.35, darkTrim);
    // Dual headlights
    box(0.46, 0.18, 0.08, -0.82, 0.82, 5.74, glowMat(0xfef9c3));
    box(0.46, 0.18, 0.08, 0.82, 0.82, 5.74, glowMat(0xfef9c3));
    // Rear tail & brake lights
    box(0.42, 0.22, 0.08, -0.88, 0.88, -5.74, glowMat(0xef4444));
    box(0.42, 0.22, 0.08, 0.88, 0.88, -5.74, glowMat(0xef4444));
    // 6 Wheels with metallic rims
    wheel(-1.22, 0.5, 3.6, 0.5, 0.3);
    wheel(1.22, 0.5, 3.6, 0.5, 0.3);
    wheel(-1.22, 0.5, -2.9, 0.5, 0.36);
    wheel(1.22, 0.5, -2.9, 0.5, 0.36);
    wheel(-1.22, 0.5, -4.1, 0.5, 0.36);
    wheel(1.22, 0.5, -4.1, 0.5, 0.36);
    return root;
  }

  if (kind === "car") {
    const col = stdMat(carColors[v % carColors.length], 0.28, 0.35);
    const dark = stdMat(0x18181b, 0.6, 0.1);
    box(1.8, 0.56, 4.35, 0, 0.56, 0, col);
    box(1.58, 0.52, 2.2, 0, 1.08, -0.15, col);
    box(1.62, 0.42, 1.9, 0, 1.08, -0.15, glassMat(0x0f172a));
    box(1.84, 0.16, 0.18, 0, 0.36, 2.18, dark);
    box(1.84, 0.16, 0.18, 0, 0.36, -2.18, dark);
    box(0.32, 0.14, 0.06, -0.62, 0.62, 2.19, glowMat(0xfef9c3));
    box(0.32, 0.14, 0.06, 0.62, 0.62, 2.19, glowMat(0xfef9c3));
    box(0.34, 0.14, 0.06, -0.62, 0.66, -2.19, glowMat(0xef4444));
    box(0.34, 0.14, 0.06, 0.62, 0.66, -2.19, glowMat(0xef4444));
    wheel(-0.88, 0.33, 1.38, 0.33, 0.22);
    wheel(0.88, 0.33, 1.38, 0.33, 0.22);
    wheel(-0.88, 0.33, -1.38, 0.33, 0.22);
    wheel(0.88, 0.33, -1.38, 0.33, 0.22);
    return root;
  }

  if (kind === "truck") {
    const cab = stdMat(v % 2 === 0 ? 0xdc2626 : 0x1d4ed8, 0.4, 0.2);
    const cargo = stdMat(0xfacc15, 0.55, 0.1);
    const wood = stdMat(0x1e293b, 0.7, 0.1);
    box(2.38, 1.65, 2.1, 0, 1.48, 3.1, cab);
    box(2.22, 0.72, 0.08, 0, 1.75, 4.16, glassMat(0x0f172a));
    box(2.44, 0.28, 0.22, 0, 0.62, 4.18, wood);
    box(2.44, 2.15, 6.2, 0, 1.75, -1.1, cargo);
    box(2.46, 0.25, 6.24, 0, 2.8, -1.1, stdMat(0x15803d, 0.5, 0.1));
    box(0.36, 0.16, 0.06, -0.82, 0.85, 4.18, glowMat(0xfef9c3));
    box(0.36, 0.16, 0.06, 0.82, 0.85, 4.18, glowMat(0xfef9c3));
    wheel(-1.18, 0.48, 2.8, 0.48, 0.28);
    wheel(1.18, 0.48, 2.8, 0.48, 0.28);
    wheel(-1.18, 0.48, -2.2, 0.48, 0.34);
    wheel(1.18, 0.48, -2.2, 0.48, 0.34);
    return root;
  }

  // Rickshaw & Easybike
  const frameColor = kind === "rickshaw" ? 0x059669 : 0x1d4ed8;
  const canopyColor = kind === "rickshaw" ? 0xdc2626 : 0xfacc15;
  const w = kind === "rickshaw" ? 1.15 : 1.38;
  box(w, 0.32, 2.2, 0, 0.45, -0.1, stdMat(frameColor, 0.45, 0.15));
  box(w - 0.08, 0.12, 1.6, 0, 1.55, -0.2, stdMat(canopyColor, 0.6, 0.05));
  box(0.05, 0.95, 0.05, -w / 2 + 0.08, 1.05, -0.9, stdMat(0x18181b));
  box(0.05, 0.95, 0.05, w / 2 - 0.08, 1.05, -0.9, stdMat(0x18181b));
  wheel(0, 0.28, 1.05, 0.28, 0.08);
  wheel(-w / 2, 0.3, -0.75, 0.3, 0.1);
  wheel(w / 2, 0.3, -0.75, 0.3, 0.1);
  return root;
}
