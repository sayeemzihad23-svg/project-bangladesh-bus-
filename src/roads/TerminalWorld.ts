import * as THREE from "three";
import { STOPS } from "../routing/BangladeshRoutes";
import { roadPoint, roadRotation, roadYaw } from "./HighwayMath";

export class TerminalWorld {
  private terminals: { s: number; group: THREE.Group }[] = [];
  private geometry = new THREE.BoxGeometry(1, 1, 1);
  private materials = new Map<number, THREE.MeshLambertMaterial>();

  constructor(scene: THREE.Scene) {
    STOPS.forEach((stop, index) => {
      const group = new THREE.Group();

      const box = (
        s: number,
        u: number,
        y: number,
        w: number,
        h: number,
        length: number,
        color: number
      ) => {
        let material = this.materials.get(color);
        if (!material) {
          material = new THREE.MeshLambertMaterial({ color });
          this.materials.set(color, material);
        }
        const mesh = new THREE.Mesh(this.geometry, material);
        roadPoint(s, u, y, mesh.position);
        mesh.rotation.copy(roadRotation(s));
        mesh.scale.set(w, h, length);
        group.add(mesh);
        return mesh;
      };

      const s = stop.s;
      const bay = stop.bayU;
      const shelterU = index === 0 ? 12.8 : bay + 4.45;

      for (let i = -3; i <= 3; i++) {
        box(s + i * 4, bay, 0.046, 3.5, 0.04, 3.98, 0x496b61);
      }
      for (const side of [-1, 1]) {
        for (let i = -3; i <= 3; i++) {
          box(s + i * 4, bay + side * 1.8, 0.078, 0.12, 0.045, 3.9, 0xf1ce59);
        }
        box(s + side * 13.8, bay, 0.078, 3.7, 0.04, 0.17, 0xf1ce59);
      }

      box(s, shelterU, 0.18, 3.8, 0.36, 14, 0xbfc2ad);
      box(s, shelterU, 3.65, 4.5, 0.22, 14.5, 0x0c644c);
      box(s, shelterU + 1.63, 1.92, 0.16, 3.35, 13.7, 0x829993);

      for (const offset of [-6, 0, 6]) {
        for (const side of [-1, 1]) {
          box(s + offset, shelterU + side * 1.5, 1.9, 0.13, 3.5, 0.13, 0x304b43);
        }
      }

      box(s, shelterU + 0.45, 0.78, 0.65, 0.2, 10.5, 0x845f3c);

      for (let i = 0; i < 7; i++) {
        const personS = s - 5.1 + i * 1.65;
        const personU = shelterU - 0.35;
        const shirts = [0xd1aa53, 0x3c7396, 0xa44b4b, 0x3c795f, 0xd8d8c9];
        box(personS, personU, 1.13, 0.39, 0.77, 0.28, shirts[i % shirts.length]);
        box(personS, personU, 1.69, 0.25, 0.32, 0.25, 0x995f3f);
        box(personS, personU, 0.56, 0.33, 0.6, 0.24, 0x27363c);
      }

      this.sign(group, s - 7, shelterU, 3.05, 6.3, 1.55, stop.en, stop.bn, "#07583f");
      this.sign(
        group,
        s - 45,
        index === 0 ? 11.6 : bay + 2.7,
        4.4,
        6.1,
        2.1,
        `${stop.en} • 45 m`,
        `${stop.bn} • বাস টার্মিনাল`,
        "#07583f"
      );
      this.sign(group, s + 8, bay + 2.4, 2.5, 3.1, 1.35, "BUS STOP", "বাস স্টপ", "#194d83");

      scene.add(group);
      this.terminals.push({ s, group });
    });

    this.update(60);
  }

  private sign(
    group: THREE.Group,
    s: number,
    u: number,
    y: number,
    width: number,
    height: number,
    title: string,
    subtitle: string,
    background: string
  ): void {
    const canvas = document.createElement("canvas");
    canvas.width = 768;
    canvas.height = 240;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, 768, 240);
    ctx.strokeStyle = "#f3f4e7";
    ctx.lineWidth = 8;
    ctx.strokeRect(7, 7, 754, 226);
    ctx.fillStyle = "#ffffff";
    ctx.textAlign = "center";
    ctx.font = "bold 53px Arial";
    ctx.fillText(title, 384, 91, 710);
    ctx.font = "bold 51px sans-serif";
    ctx.fillText(subtitle, 384, 176, 710);

    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const sign = new THREE.Mesh(
      new THREE.PlaneGeometry(width, height),
      new THREE.MeshBasicMaterial({ map: texture, side: THREE.DoubleSide })
    );
    roadPoint(s, u, y, sign.position);
    sign.rotation.y = roadYaw(s) + Math.PI;
    group.add(sign);

    const pole = new THREE.Mesh(
      this.geometry,
      new THREE.MeshLambertMaterial({ color: 0x75827d })
    );
    roadPoint(s, u, y / 2, pole.position);
    pole.scale.set(0.15, y, 0.15);
    group.add(pole);
  }

  update(playerS: number): void {
    for (const terminal of this.terminals) {
      terminal.group.visible = Math.abs(terminal.s - playerS) < 340;
    }
  }
}
