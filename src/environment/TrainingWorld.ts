import * as THREE from "three";

const RADIUS = 85;
const HALF_STRAIGHT = 110;

export class TrainingWorld {
  constructor(private scene: THREE.Scene) {
    this.createGround();
    this.createRoad();
    this.createEnvironment();
  }

  roadDistance(x: number, z: number): number {
    const excess = Math.max(Math.abs(z) - HALF_STRAIGHT, 0);
    return Math.abs(Math.hypot(x, excess) - RADIUS);
  }

  private createGround(): void {
    const ground = new THREE.Mesh(
      new THREE.PlaneGeometry(1600, 1600),
      new THREE.MeshLambertMaterial({ color: 0x7ea34c })
    );
    ground.rotation.x = -Math.PI / 2;
    this.scene.add(ground);
  }

  private createRoad(): void {
    const points: THREE.Vector3[] = [];
    for (let i = 0; i < 44; i++) points.push(new THREE.Vector3(RADIUS, 0, -110 + i * 5));
    for (let i = 0; i < 54; i++) {
      const angle = (i / 54) * Math.PI;
      points.push(new THREE.Vector3(Math.cos(angle) * RADIUS, 0, 110 + Math.sin(angle) * RADIUS));
    }
    for (let i = 0; i < 44; i++) points.push(new THREE.Vector3(-RADIUS, 0, 110 - i * 5));
    for (let i = 0; i < 54; i++) {
      const angle = Math.PI + (i / 54) * Math.PI;
      points.push(new THREE.Vector3(Math.cos(angle) * RADIUS, 0, -110 + Math.sin(angle) * RADIUS));
    }

    const strip = (left: number, right: number, height: number, color: number, dashed = false) => {
      const vertices: number[] = [];
      const indices: number[] = [];
      for (let i = 0; i < points.length; i++) {
        const prev = points[(i + points.length - 1) % points.length];
        const next = points[(i + 1) % points.length];
        const tangent = next.clone().sub(prev).normalize();
        const normal = new THREE.Vector3(tangent.z, 0, -tangent.x);
        const p = points[i];
        for (const offset of [left, right]) {
          vertices.push(p.x + normal.x * offset, height, p.z + normal.z * offset);
        }
      }
      for (let i = 0; i < points.length; i++) {
        if (dashed && i % 2 === 1) continue;
        const a = i * 2;
        const b = ((i + 1) % points.length) * 2;
        indices.push(a, b, a + 1, b, b + 1, a + 1);
      }
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
      geometry.setIndex(indices);
      geometry.computeVertexNormals();
      const material = new THREE.MeshLambertMaterial({ color, side: THREE.DoubleSide });
      this.scene.add(new THREE.Mesh(geometry, material));
    };

    strip(-7.5, 7.5, 0.012, 0xb5a27d);
    strip(-5.5, 5.5, 0.025, 0x454b50);
    strip(-0.075, 0.075, 0.044, 0xf5ecd0, true);
    strip(-5.12, -4.98, 0.043, 0xf4f3e8);
    strip(4.98, 5.12, 0.043, 0xf4f3e8);
  }

  private createEnvironment(): void {
    let seed = 7421;
    const random = () => {
      seed = (seed * 16807) % 2147483647;
      return seed / 2147483647;
    };
    const transforms: THREE.Matrix4[] = [];
    const crowns: THREE.Matrix4[] = [];
    const dummy = new THREE.Object3D();

    for (let i = 0; i < 420; i++) {
      const x = (random() - 0.5) * 650;
      const z = (random() - 0.5) * 650;
      if (this.roadDistance(x, z) < 13) continue;
      const size = 0.7 + random() * 1.1;
      dummy.position.set(x, 1.8 * size, z);
      dummy.scale.set(size, size, size);
      dummy.updateMatrix();
      transforms.push(dummy.matrix.clone());
      dummy.position.y = 4.4 * size;
      dummy.updateMatrix();
      crowns.push(dummy.matrix.clone());
    }

    const trunks = new THREE.InstancedMesh(
      new THREE.CylinderGeometry(0.17, 0.25, 3.6, 6),
      new THREE.MeshLambertMaterial({ color: 0x705136 }),
      transforms.length
    );
    const leaves = new THREE.InstancedMesh(
      new THREE.IcosahedronGeometry(2.1, 0),
      new THREE.MeshLambertMaterial({ color: 0x397c41 }),
      crowns.length
    );
    transforms.forEach((matrix, i) => {
      trunks.setMatrixAt(i, matrix);
      leaves.setMatrixAt(i, crowns[i]);
    });
    this.scene.add(trunks, leaves);

    const box = (w: number, h: number, d: number, color: number, x: number, y: number, z: number) => {
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        new THREE.MeshLambertMaterial({ color })
      );
      mesh.position.set(x, y, z);
      this.scene.add(mesh);
      return mesh;
    };

    for (let i = 0; i < 11; i++) {
      const x = 112 + random() * 16;
      const z = -99 + i * 19;
      box(7, 3.8, 5, 0xc9bc94, x, 1.9, z);
      for (const side of [-1, 1]) {
        const roof = box(4.25, 0.18, 5.8, i % 2 ? 0x7c8486 : 0x9b493c, x + side * 1.9, 4.34, z);
        roof.rotation.z = -side * 0.27;
      }
      box(0.1, 2.3, 1.1, 0x4e382d, x - 3.54, 1.15, z);
    }
    for (let i = 0; i < 14; i++) {
      const z = -105 + i * 16;
      box(0.22, 8, 0.22, 0x89877a, 96, 4, z);
      box(2.4, 0.15, 0.2, 0x4c4e47, 96, 7.4, z);
    }
    for (let i = 0; i < 12; i++) {
      const x = -55 + (i % 3) * 36;
      const z = -83 + Math.floor(i / 3) * 52;
      box(33, 0.025, 48, [0x8bad44, 0xa9ba4c, 0x689a48][i % 3], x, 0.018, z);
    }
    box(27, 0.04, 70, 0x55929a, -127, 0.03, 12);
  }
}
