import * as THREE from "three";

export class Renderer {
  readonly scene = new THREE.Scene();
  readonly camera = new THREE.PerspectiveCamera(65, 1, 0.12, 650);
  readonly webgl: THREE.WebGLRenderer;

  constructor() {
    const canvas = document.querySelector<HTMLCanvasElement>("#game")!;
    this.webgl = new THREE.WebGLRenderer({
      canvas,
      antialias: false,
      powerPreference: "high-performance"
    });
    this.webgl.outputColorSpace = THREE.SRGBColorSpace;
    this.scene.background = new THREE.Color(0xa7d4e6);
    this.scene.fog = new THREE.Fog(0xb7d6dc, 130, 410);
    const sky = new THREE.HemisphereLight(0xfff9e9, 0x7e8862, 2.1);
    const sun = new THREE.DirectionalLight(0xfff0c9, 2.3);
    sun.position.set(80, 130, 45);
    this.scene.add(sky, sun);
    window.addEventListener("resize", () => this.resize());
    this.resize();
  }

  resize(): void {
    const width = window.innerWidth;
    const height = window.innerHeight;
    this.webgl.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    this.webgl.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
  }

  draw(): void {
    this.webgl.render(this.scene, this.camera);
  }
}
