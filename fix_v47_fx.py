#!/usr/bin/env python3
"""
Adds/fixes all missing live animations in Project Shapla V4:
- Animated walking pedestrians
- Walking passengers boarding the bus at stops
- Rain particle system
- Red hit/impact particles & screen flash
- Hawkers near stops/jams
- Highway Police with flashing strobe beacon
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

fx_code = r'''import * as THREE from "three";

export class V4LiveFX {
  group = new THREE.Group();
  pedestrians: { mesh: THREE.Group; phase: number; speed: number; dir: number; baseX: number; baseZ: number }[] = [];
  boardingPax: { mesh: THREE.Group; active: boolean; progress: number; startX: number }[] = [];
  hawkers: { mesh: THREE.Group; phase: number; baseZ: number }[] = [];
  policeBeacon: THREE.PointLight | null = null;
  policeLensR: THREE.Mesh | null = null;
  policeLensB: THREE.Mesh | null = null;
  rainPoints: THREE.Points | null = null;
  bloodPoints: THREE.Points | null = null;
  bloodVel: THREE.Vector3[] = [];
  bloodLife = 0;
  rainActive = false;
  flashEl: HTMLDivElement | null = null;
  time = 0;

  constructor(scene: THREE.Scene) {
    scene.add(this.group);
    this.buildFlashOverlay();
    this.buildPedestrians();
    this.buildBoardingPassengers();
    this.buildHawkers();
    this.buildPolice();
    this.buildRain();
    this.buildBloodParticles();
  }

  private buildFlashOverlay() {
    if (document.getElementById("v4hitFlash")) return;
    const div = document.createElement("div");
    div.id = "v4hitFlash";
    div.style.cssText =
      "position:fixed;inset:0;background:radial-gradient(circle,transparent 30%,rgba(220,0,0,0.68) 100%);pointer-events:none;opacity:0;transition:opacity 180ms ease;z-index:9999;";
    document.body.appendChild(div);
    this.flashEl = div;
  }

  private makePerson(shirtColor: number, pantColor: number, skinColor = 0xd29c72, hatColor?: number): THREE.Group {
    const g = new THREE.Group();
    const skinMat = new THREE.MeshLambertMaterial({ color: skinColor });
    const shirtMat = new THREE.MeshLambertMaterial({ color: shirtColor });
    const pantMat = new THREE.MeshLambertMaterial({ color: pantColor });

    const head = new THREE.Mesh(new THREE.SphereGeometry(0.16, 8, 8), skinMat);
    head.position.y = 1.55;
    g.add(head);

    if (hatColor !== undefined) {
      const cap = new THREE.Mesh(
        new THREE.CylinderGeometry(0.17, 0.18, 0.1, 8),
        new THREE.MeshLambertMaterial({ color: hatColor })
      );
      cap.position.y = 1.66;
      g.add(cap);
    }

    const body = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.56, 0.2), shirtMat);
    body.position.y = 1.12;
    g.add(body);

    const leftLeg = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.62, 0.14), pantMat);
    leftLeg.position.set(-0.09, 0.52, 0);
    leftLeg.name = "legL";
    g.add(leftLeg);

    const rightLeg = new THREE.Mesh(new THREE.BoxGeometry(0.13, 0.62, 0.14), pantMat);
    rightLeg.position.set(0.09, 0.52, 0);
    rightLeg.name = "legR";
    g.add(rightLeg);

    const leftArm = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.5, 0.1), shirtMat);
    leftArm.position.set(-0.24, 1.1, 0);
    leftArm.name = "armL";
    g.add(leftArm);

    const rightArm = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.5, 0.1), shirtMat);
    rightArm.position.set(0.24, 1.1, 0);
    rightArm.name = "armR";
    g.add(rightArm);

    return g;
  }

  private buildPedestrians() {
    const colors = [0x1e88e5, 0xe53935, 0x43a047, 0xfb8c00, 0x8e24aa, 0x00897b];
    for (let i = 0; i < 12; i++) {
      const side = i % 2 === 0 ? 1 : -1;
      const p = this.makePerson(colors[i % colors.length], 0x263238);
      const bx = side * (9.5 + (i % 3) * 1.4);
      const bz = -10 - i * 18;
      p.position.set(bx, 0, bz);
      this.group.add(p);
      this.pedestrians.push({
        mesh: p,
        phase: Math.random() * Math.PI * 2,
        speed: 1.4 + Math.random() * 1.1,
        dir: i % 2 === 0 ? 1 : -1,
        baseX: bx,
        baseZ: bz,
      });
    }
  }

  private buildBoardingPassengers() {
    for (let i = 0; i < 4; i++) {
      const p = this.makePerson(0xffca28, 0x37474f);
      p.visible = false;
      this.group.add(p);
      this.boardingPax.push({ mesh: p, active: false, progress: 0, startX: 6.5 + i * 1.2 });
    }
  }

  private buildHawkers() {
    for (let i = 0; i < 3; i++) {
      const h = this.makePerson(0xd84315, 0x4e342e, 0xc68642, 0xf9a825);
      const basket = new THREE.Mesh(
        new THREE.CylinderGeometry(0.28, 0.2, 0.18, 10),
        new THREE.MeshLambertMaterial({ color: 0xa1887f })
      );
      basket.position.set(0, 1.82, 0);
      h.add(basket);
      const bz = -25 - i * 55;
      h.position.set(8.2, 0, bz);
      this.group.add(h);
      this.hawkers.push({ mesh: h, phase: i * 1.5, baseZ: bz });
    }
  }

  private buildPolice() {
    const police = this.makePerson(0x1565c0, 0x0d47a1, 0xd29c72, 0x0d47a1);
    police.position.set(8.6, 0, -42);
    this.group.add(police);

    // Police bike/post strobe bar
    const post = new THREE.Mesh(
      new THREE.BoxGeometry(0.35, 1.2, 0.35),
      new THREE.MeshLambertMaterial({ color: 0xffffff })
    );
    post.position.set(9.4, 0.6, -42);
    this.group.add(post);

    this.policeLensR = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.14, 0.14),
      new THREE.MeshBasicMaterial({ color: 0xff1744 })
    );
    this.policeLensR.position.set(9.28, 1.32, -42);
    this.group.add(this.policeLensR);

    this.policeLensB = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.14, 0.14),
      new THREE.MeshBasicMaterial({ color: 0x2979ff })
    );
    this.policeLensB.position.set(9.52, 1.32, -42);
    this.group.add(this.policeLensB);

    this.policeBeacon = new THREE.PointLight(0x2979ff, 2.5, 18);
    this.policeBeacon.position.set(9.4, 1.8, -42);
    this.group.add(this.policeBeacon);
  }

  private buildRain() {
    const count = 900;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 60;
      pos[i * 3 + 1] = Math.random() * 24;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 60;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color: 0xcce6ff, size: 0.16, transparent: true, opacity: 0.72 });
    this.rainPoints = new THREE.Points(geo, mat);
    this.rainPoints.visible = false;
    this.group.add(this.rainPoints);
  }

  private buildBloodParticles() {
    const count = 48;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      this.bloodVel.push(new THREE.Vector3());
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color: 0xd50000, size: 0.24, transparent: true, opacity: 0.92 });
    this.bloodPoints = new THREE.Points(geo, mat);
    this.bloodPoints.visible = false;
    this.group.add(this.bloodPoints);
  }

  triggerHit(origin: THREE.Vector3) {
    if (this.flashEl) {
      this.flashEl.style.opacity = "1";
      setTimeout(() => {
        if (this.flashEl) this.flashEl.style.opacity = "0";
      }, 220);
    }
    if (!this.bloodPoints) return;
    const attr = this.bloodPoints.geometry.getAttribute("position") as THREE.BufferAttribute;
    for (let i = 0; i < attr.count; i++) {
      attr.setXYZ(i, origin.x, origin.y + 1.0, origin.z);
      this.bloodVel[i].set(
        (Math.random() - 0.5) * 8,
        2.5 + Math.random() * 5,
        (Math.random() - 0.5) * 8
      );
    }
    attr.needsUpdate = true;
    this.bloodPoints.visible = true;
    this.bloodLife = 1.0;
  }

  triggerBoarding(busPos: THREE.Vector3) {
    for (const pax of this.boardingPax) {
      if (!pax.active) {
        pax.active = true;
        pax.progress = 0;
        pax.mesh.visible = true;
        pax.mesh.position.set(busPos.x + pax.startX, 0, busPos.z);
      }
    }
  }

  setRain(enabled: boolean) {
    this.rainActive = enabled;
    if (this.rainPoints) this.rainPoints.visible = enabled;
  }

  private animateLimbs(person: THREE.Group, swing: number) {
    const legL = person.getObjectByName("legL");
    const legR = person.getObjectByName("legR");
    const armL = person.getObjectByName("armL");
    const armR = person.getObjectByName("armR");
    if (legL) legL.rotation.x = swing;
    if (legR) legR.rotation.x = -swing;
    if (armL) armL.rotation.x = -swing * 0.8;
    if (armR) armR.rotation.x = swing * 0.8;
  }

  update(dt: number, busPos: THREE.Vector3, busSpeed: number) {
    this.time += dt;
    this.group.position.z = Math.floor(busPos.z / 200) * 200;

    // 1. Animate pedestrians walking
    for (const p of this.pedestrians) {
      p.phase += dt * p.speed * 4;
      p.mesh.position.z += p.dir * p.speed * dt;
      if (Math.abs(p.mesh.position.z - p.baseZ) > 35) p.dir *= -1;
      p.mesh.rotation.y = p.dir > 0 ? 0 : Math.PI;
      this.animateLimbs(p.mesh, Math.sin(p.phase) * 0.55);
    }

    // 2. Animate boarding passengers walking toward bus door
    for (const pax of this.boardingPax) {
      if (!pax.active) continue;
      pax.progress += dt * 0.65;
      pax.mesh.position.z = busPos.z;
      pax.mesh.position.x = THREE.MathUtils.lerp(busPos.x + pax.startX, busPos.x + 1.35, pax.progress);
      pax.mesh.rotation.y = -Math.PI / 2;
      this.animateLimbs(pax.mesh, Math.sin(this.time * 10) * 0.6);
      if (pax.progress >= 1 || Math.abs(busSpeed) > 3) {
        pax.active = false;
        pax.mesh.visible = false;
      }
    }

    // 3. Hawkers bobbing & waving
    for (const h of this.hawkers) {
      h.phase += dt * 3;
      h.mesh.position.y = Math.abs(Math.sin(h.phase)) * 0.08;
      this.animateLimbs(h.mesh, Math.sin(h.phase) * 0.25);
    }

    // 4. Police strobe flash
    const redOn = Math.floor(this.time * 6) % 2 === 0;
    if (this.policeBeacon) this.policeBeacon.color.setHex(redOn ? 0xff1744 : 0x2979ff);
    if (this.policeLensR) (this.policeLensR.material as THREE.MeshBasicMaterial).color.setHex(redOn ? 0xff1744 : 0x330000);
    if (this.policeLensB) (this.policeLensB.material as THREE.MeshBasicMaterial).color.setHex(redOn ? 0x001133 : 0x2979ff);

    // 5. Rain loop around bus
    if (this.rainPoints && this.rainActive) {
      this.rainPoints.position.set(busPos.x, 0, busPos.z);
      const attr = this.rainPoints.geometry.getAttribute("position") as THREE.BufferAttribute;
      for (let i = 0; i < attr.count; i++) {
        let y = attr.getY(i) - dt * 26;
        if (y < 0) y = 24;
        attr.setY(i, y);
      }
      attr.needsUpdate = true;
    }

    // 6. Blood / impact particles gravity
    if (this.bloodPoints && this.bloodLife > 0) {
      this.bloodLife -= dt * 1.4;
      const attr = this.bloodPoints.geometry.getAttribute("position") as THREE.BufferAttribute;
      for (let i = 0; i < attr.count; i++) {
        const v = this.bloodVel[i];
        v.y -= 9.8 * dt;
        attr.setXYZ(i, attr.getX(i) + v.x * dt, Math.max(0.05, attr.getY(i) + v.y * dt), attr.getZ(i) + v.z * dt);
      }
      attr.needsUpdate = true;
      (this.bloodPoints.material as THREE.PointsMaterial).opacity = Math.max(0, this.bloodLife);
      if (this.bloodLife <= 0) this.bloodPoints.visible = false;
    }
  }
}
'''

(ROOT / "src/v4/v4fx.ts").write_text(fx_code, encoding="utf-8")
print("CREATED: src/v4/v4fx.ts")

# Hook V4LiveFX safely into Simulation.ts
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")

if "V4LiveFX" not in sim_txt:
    sim_txt = 'import { V4LiveFX } from "./v4fx";\n' + sim_txt
    # Add field
    sim_txt = sim_txt.replace(
        "private initializedCamera = false;",
        "private initializedCamera = false;\n  private fx?: V4LiveFX;"
    )
    # Initialize in render() lazily once scene & model exist
    hook = r'''    if (!this.fx && this.scene) {
      this.fx = new V4LiveFX(this.scene);
      (window as any).__v4fx = this.fx;
    }
    if (this.fx) {
      this.fx.update(dt, this.model.root.position, bus.speed);
    }'''
    sim_txt = sim_txt.replace(
        "const cockpit = this.cameraMode === 1;",
        "const cockpit = this.cameraMode === 1;\n" + hook
    )
    sim_path.write_text(sim_txt, encoding="utf-8")
    print("PATCHED: src/v4/Simulation.ts (V4LiveFX hooked)")
else:
    print("ALREADY PATCHED: src/v4/Simulation.ts")

print("\nALL DONE! Now run: npm run build")

