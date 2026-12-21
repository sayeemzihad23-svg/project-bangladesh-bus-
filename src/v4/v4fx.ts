import * as THREE from "three";

export class V4LiveFX {
  group = new THREE.Group();
  crosser: THREE.Group;
  crossDir = 1;
  crossX = -8;
  crossZ = 45; // world Z on the road
  phase = 0;

  cow: THREE.Group;
  cowZ = 95;

  policeGroup = new THREE.Group();
  policeZ = 155;
  policeBeacon: THREE.PointLight | null = null;
  policeLensR: THREE.Mesh | null = null;
  policeLensB: THREE.Mesh | null = null;

  flashEl: HTMLDivElement | null = null;
  time = 0;
  initialized = false;

  constructor(scene: THREE.Scene) {
    scene.add(this.group);
    this.group.traverse((o) => { o.frustumCulled = false; });
    this.buildFlash();

    // 1. Single realistic road crosser
    this.crosser = this.makePerson(0xe53935, 0x1e293b);
    this.group.add(this.crosser);

    // 2. Single cow calmly on the shoulder
    this.cow = this.makeCow(0x8d6e63);
    this.group.add(this.cow);

    // 3. Police checkpoint on the shoulder
    this.buildPolice();
    this.group.add(this.policeGroup);
  }

  private buildFlash() {
    if (document.getElementById("v4hitFlash")) {
      this.flashEl = document.getElementById("v4hitFlash") as HTMLDivElement;
      return;
    }
    const div = document.createElement("div");
    div.id = "v4hitFlash";
    div.style.cssText =
      "position:fixed;inset:0;background:radial-gradient(circle,transparent 30%,rgba(220,0,0,0.72) 100%);pointer-events:none;opacity:0;transition:opacity 180ms ease;z-index:9999;";
    document.body.appendChild(div);
    this.flashEl = div;
  }

  private makePerson(shirt: number, pant: number, hat?: number): THREE.Group {
    const g = new THREE.Group();
    const skinMat = new THREE.MeshBasicMaterial({ color: 0xc68642 });
    const shirtMat = new THREE.MeshBasicMaterial({ color: shirt });
    const pantMat = new THREE.MeshBasicMaterial({ color: pant });

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.18, 10, 10), skinMat);
    head.position.y = 1.62;
    g.add(head);

    if (hat !== undefined) {
      const cap = new THREE.Mesh(
        new THREE.CylinderGeometry(0.19, 0.21, 0.12, 10),
        new THREE.MeshBasicMaterial({ color: hat })
      );
      cap.position.y = 1.76;
      g.add(cap);
    }

    const body = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.62, 0.22), shirtMat);
    body.position.y = 1.18;
    g.add(body);

    const legL = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.72, 0.16), pantMat);
    legL.position.set(-0.11, 0.45, 0);
    legL.name = "legL";
    g.add(legL);

    const legR = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.72, 0.16), pantMat);
    legR.position.set(0.11, 0.45, 0);
    legR.name = "legR";
    g.add(legR);

    const armL = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.56, 0.11), shirtMat);
    armL.position.set(-0.29, 1.16, 0);
    armL.name = "armL";
    g.add(armL);

    const armR = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.56, 0.11), shirtMat);
    armR.position.set(0.29, 1.16, 0);
    armR.name = "armR";
    g.add(armR);

    return g;
  }

  private makeCow(color = 0x8d6e63): THREE.Group {
    const g = new THREE.Group();
    const mat = new THREE.MeshBasicMaterial({ color });
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.8, 1.7), mat);
    body.position.y = 1.0;
    g.add(body);

    const head = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.45, 0.6), mat);
    head.position.set(0, 1.3, 1.0);
    g.add(head);

    for (const [x, z] of [[-0.3, 0.55], [0.3, 0.55], [-0.3, -0.55], [0.3, -0.55]]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.62, 0.16), mat);
      leg.position.set(x, 0.31, z);
      g.add(leg);
    }
    return g;
  }

  private buildPolice() {
    const police = this.makePerson(0x1565c0, 0x0d47a1, 0x0d47a1);
    this.policeGroup.add(police);

    this.policeLensR = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 0.16, 0.16),
      new THREE.MeshBasicMaterial({ color: 0xff1744 })
    );
    this.policeLensR.position.set(-0.18, 2.15, 0);
    this.policeGroup.add(this.policeLensR);

    this.policeLensB = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 0.16, 0.16),
      new THREE.MeshBasicMaterial({ color: 0x2979ff })
    );
    this.policeLensB.position.set(0.18, 2.15, 0);
    this.policeGroup.add(this.policeLensB);

    this.policeBeacon = new THREE.PointLight(0x2979ff, 2.5, 18);
    this.policeBeacon.position.set(0, 2.5, 0);
    this.policeGroup.add(this.policeBeacon);
  }

  triggerHit() {
    if (!this.flashEl) this.buildFlash();
    if (this.flashEl) {
      this.flashEl.style.transition = "none";
      this.flashEl.style.opacity = "1";
      setTimeout(() => {
        if (this.flashEl) {
          this.flashEl.style.transition = "opacity 450ms ease";
          this.flashEl.style.opacity = "0";
        }
      }, 120);
    }
    let splat = document.getElementById("v4bloodSplatter");
    if (!splat) {
      splat = document.createElement("div");
      splat.id = "v4bloodSplatter";
      splat.style.cssText =
        "position:fixed;inset:0;pointer-events:none;z-index:10000;opacity:0;transition:opacity 180ms ease;background:" +
        "radial-gradient(circle at 38% 58%, rgba(165,0,0,0.88) 0%, rgba(120,0,0,0.6) 6%, transparent 11%)," +
        "radial-gradient(circle at 62% 45%, rgba(180,0,0,0.85) 0%, rgba(110,0,0,0.5) 8%, transparent 14%)," +
        "radial-gradient(circle at 50% 72%, rgba(140,0,0,0.9) 0%, transparent 13%)," +
        "radial-gradient(circle at 28% 35%, rgba(170,0,0,0.75) 0%, transparent 9%)," +
        "radial-gradient(circle at 74% 66%, rgba(150,0,0,0.8) 0%, transparent 10%);";
      document.body.appendChild(splat);
    }
    splat.style.transition = "none";
    splat.style.opacity = "1";
    setTimeout(() => {
      if (splat) {
        splat.style.transition = "opacity 900ms ease";
        splat.style.opacity = "0";
      }
    }, 350);
  }

  update(dt: number, busPos: THREE.Vector3) {
    this.time += dt;

    // Anchor initial world positions ahead of the bus once
    if (!this.initialized) {
      this.crossZ = busPos.z + 36;
      this.cowZ = busPos.z + 85;
      this.policeZ = busPos.z + 140;
      this.initialized = true;
    }

    // Recycle objects ahead ONLY after the bus passes them
    if (this.crossZ < busPos.z - 25) {
      this.crossZ = busPos.z + 110 + Math.random() * 60;
      this.crossX = Math.random() > 0.5 ? -8 : 8;
      this.crossDir = this.crossX < 0 ? 1 : -1;
    }
    if (this.cowZ < busPos.z - 25) {
      this.cowZ = busPos.z + 140 + Math.random() * 80;
    }
    if (this.policeZ < busPos.z - 25) {
      this.policeZ = busPos.z + 180 + Math.random() * 90;
    }

    // 1. Pedestrian naturally crossing the fixed spot on the highway
    const speed = 2.0;
    this.crossX += this.crossDir * speed * dt;
    if (this.crossX > 8.5) this.crossDir = -1;
    else if (this.crossX < -8.5) this.crossDir = 1;

    this.crosser.position.set(this.crossX, 0, this.crossZ);
    this.crosser.rotation.y = this.crossDir > 0 ? Math.PI / 2 : -Math.PI / 2;

    this.phase += dt * 7;
    const swing = Math.sin(this.phase) * 0.55;
    const legL = this.crosser.getObjectByName("legL");
    const legR = this.crosser.getObjectByName("legR");
    const armL = this.crosser.getObjectByName("armL");
    const armR = this.crosser.getObjectByName("armR");
    if (legL) legL.rotation.x = swing;
    if (legR) legR.rotation.x = -swing;
    if (armL) armL.rotation.x = -swing * 0.8;
    if (armR) armR.rotation.x = swing * 0.8;

    // 2. Cow calmly standing on the left shoulder at its fixed world spot
    this.cow.position.set(-7.5, 0, this.cowZ);
    this.cow.rotation.y = Math.sin(this.time * 0.4) * 0.25;

    // 3. Police standing on the right shoulder at their fixed world spot
    this.policeGroup.position.set(7.6, 0, this.policeZ);
    const redOn = Math.floor(this.time * 6) % 2 === 0;
    if (this.policeBeacon) this.policeBeacon.color.setHex(redOn ? 0xff1744 : 0x2979ff);
    if (this.policeLensR) (this.policeLensR.material as THREE.MeshBasicMaterial).color.setHex(redOn ? 0xff1744 : 0x220000);
    if (this.policeLensB) (this.policeLensB.material as THREE.MeshBasicMaterial).color.setHex(redOn ? 0x001133 : 0x2979ff);
  }
}
