import { V4Upgrades } from "./v4upgrades";
import { V4LiveFX } from "./v4fx";
import * as THREE from "three";
import { COACHES } from "./Fleet";
import { ROUTES, isFillingStation, isPoliceCheckpoint } from "./Routes";
import { isSpeedBreaker, isTollPlaza, isRoadFight } from "./Routes";
import { Road } from "./Road";
import { World } from "./World";
import { CoachModel } from "./CoachModel";
import { Vehicle } from "./Vehicle";
import { contact } from "./Contacts";
import { Traffic, lightState } from "./Traffic";
import { Economy } from "./Economy";
import { Controls, el, type Input } from "./Controls";
import { Sound } from "./Audio";
import { UI } from "./UI";

type State = "menu" | "drive" | "pause" | "result";
type Mode = "service" | "drive" | "race";

export class Simulation {
  private licensePoints = 12;
  private policeTimer = 0;
  private lastPoliceS = -9999;
  private lastPedS = -9999;
  private lastBreakerS = -9999;
  private lastTollS = -9999;
  private lastFightS = -9999;
  private redSignal = false;
  private totalTolls = 0;
  private totalFines = 0;
  private totalBumps = 0;
  private eventTimer = 0;
  private dramaTimer = 0;

  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(65, 1, 0.1, 550);
  private renderer = new THREE.WebGLRenderer({ canvas: el("game") as HTMLCanvasElement, antialias: false, powerPreference: "high-performance" });
  private road = new Road(ROUTES[0]);
  private world = new World(this.scene, this.road);
  private model = new CoachModel();
  private bus = new Vehicle(COACHES[0], this.road);
  private traffic = new Traffic(this.scene, this.road);
  private economy = new Economy(ROUTES[0], COACHES[0].capacity);
  private ui = new UI();
  private sound = new Sound();
  private controls = new Controls(
    gear => {
      if (!this.bus.select(gear)) this.ui.toast("STOP BEFORE SHIFTING", "গিয়ার পরিবর্তনের আগে থামুন");
    },
    active => this.sound.horn(active),
    key => this.action(key)
  );

  private state: State = "menu";
  private mode: Mode = "service";
  private light = false;
  private indicator = 0;
  private blink = false;
  private blinkTime = 0;
  private cameraMode = 0;
  private shake = 0;
  private initializedCamera = false;
  private fx?: V4LiveFX;
  private cameraTarget = new THREE.Vector3();
  private cameraPosition = new THREE.Vector3();
  private cameraSmooth = new THREE.Vector3();
  private previous = 0;
  private accumulator = 0;
  private hudTimer = 0;
  private elapsed = 0;
  private lastDamage = -100;
  private contacts = new Set<string>();
  private passed = new Set<number>();
  private raceScore = 0;
  private racePosition = 1;
  private balance = 25000;
  private input: Input = { throttle: 0, brake: 0, steering: 0 };
  private pixelRatio = Math.min(window.devicePixelRatio, 1.3);
  private performanceTime = 0;
  private frames = 0;

  constructor() {
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.04;
    this.scene.add(this.model.root);

    try {
      const saved = localStorage.getItem("shapla.v4.cash");
      if (saved !== null && Number.isSafeInteger(Number(saved))) this.balance = Number(saved);
      else {
        const old = localStorage.getItem("shapla.v3.cash");
        if (old !== null && Number.isSafeInteger(Number(old))) this.balance = Number(old);
      }
    } catch {
      // Storage is optional.
    }

    this.configure();
    this.resize();
    window.addEventListener("resize", () => {
      this.resize();
      if (window.innerHeight > window.innerWidth && this.state === "drive") this.pause();
    });
    document.addEventListener("visibilitychange", () => {
      if (document.hidden && this.state === "drive") this.pause();
    });

    this.ui.fleet.addEventListener("change", () => this.configure());
    this.ui.route.addEventListener("change", () => this.configure());
    el("v4service").onclick = () => this.begin("service");
    el("v4drive").onclick = () => this.begin("drive");
    el("v4race").onclick = () => this.begin("race");
    el("pause").onclick = () => this.pause();
    el("resume").onclick = () => {
      this.sound.start();
      this.setState("drive");
    };
    el("quit").onclick = () => this.home();
    el("v4home").onclick = () => this.home();
    el("v4again").onclick = () => this.begin(this.mode);
    el("reset").onclick = () => this.resetPosition();
    el("camera").onclick = () => this.action("c");
    el("v4door").onclick = () => this.openDoor();
    el("v4horn").onclick = () => this.action("light");
    el("v4fuel").onclick = () => this.refuel();
    el("v4left").onclick = () => this.action("q");
    el("v4right").onclick = () => this.action("e");
    el("v4hazard").onclick = () => this.action("x");
    el("v4light").onclick = () => this.action("l");
    el("v4time").onclick = () => this.action("t");
    this.setState("menu");
  }

  private configure(): void {
    const route = ROUTES[Number(this.ui.route.value)];
    const coach = COACHES[Number(this.ui.fleet.value)];
    if (this.road.route.id !== route.id) {
      this.road = new Road(route);
      this.world.changeRoad(this.road);
      this.traffic.road = this.road;
      this.traffic.reset(false);
    }
    this.bus = new Vehicle(coach, this.road);
    const destination = route.stops[route.stops.length - 1];
    this.model.build(coach, destination.en, destination.bn);
    this.initializedCamera = false;
  }

  private resize(): void {
    this.renderer.setPixelRatio(this.pixelRatio);
    this.renderer.setSize(window.innerWidth, window.innerHeight, false);
    this.camera.aspect = window.innerWidth / window.innerHeight;
    this.camera.updateProjectionMatrix();
  }

  private saveBalance(): void {
    if (this.mode !== "service") return;
    this.balance = this.economy.cash;
    try {
      localStorage.setItem("shapla.v4.cash", String(this.balance));
    } catch {
      // In-memory balance remains available.
    }
  }

  private setState(next: State): void {
    this.state = next;
    this.controls.clear();
    this.controls.enabled = next === "drive";
    this.sound.mute(next !== "drive");
    this.ui.show(next);
    this.accumulator = 0;
  }

  private begin(mode: Mode): void {
    this.configure();
    this.mode = mode;
    this.bus.reset();
    this.economy = new Economy(this.road.route, this.bus.coach.capacity, this.balance);
    this.traffic.reset(mode === "race");
    this.elapsed = 0;
    this.contacts.clear();
    this.passed.clear();
    this.lastDamage = -100;
    this.raceScore = 0;
    this.racePosition = 1;
    this.indicator = 0;
    this.shake = 0;
    this.cameraMode = 0;
    this.world.update(this.bus.s);
    this.initializedCamera = false;
    this.sound.start();
    this.setState("drive");
    if (mode !== "service") {
      this.bus.u = 6.25;
      this.bus.select("D");
    }
    if (mode === "service") this.ui.toast("OPEN DOOR TO BOARD PASSENGERS", "যাত্রী তুলতে দরজা খুলুন", true);
    if (mode === "race") this.ui.toast("HIGHWAY RACE • GO!", "হাইওয়ে রেস • শুরু!", true);
    const page = document.documentElement;
    if (!document.fullscreenElement && page.requestFullscreen) void page.requestFullscreen().catch(() => {});
  }

  private pause(): void {
    if (this.state === "drive") this.setState("pause");
  }

  private home(): void {
    this.saveBalance();
    this.setState("menu");
    this.configure();
    this.world.update(60);
    this.traffic.reset(false);
    this.cameraMode = 0;
    this.initializedCamera = false;
  }

  private resetPosition(): void {
    if (this.state !== "drive") return;
    const s = this.bus.s;
    const fleet = this.bus.coach;
    for (const offset of [0, -20, 20, -35, 35, -55, 55]) {
      const station = Math.max(20, s + offset);
      const p = this.road.profile(station);
      const lane = p.lanes === 2 ? 2.1 : 2.55;
      const safe = this.traffic.actors.every(actor => Math.abs(actor.s - station) > fleet.length / 2 + 10 || Math.abs(actor.u - lane) > 3);
      if (!safe) continue;
      this.bus.s = station;
      this.bus.u = lane;
      this.bus.speed = 0;
      this.bus.yaw = 0;
      this.bus.steering = 0;
      this.bus.lateralVelocity = 0;
      this.bus.gear = "P";
      this.contacts.clear();
      this.controls.clear();
      this.initializedCamera = false;
      this.ui.toast("VEHICLE REPOSITIONED", "বাস পুনরায় রাস্তায় রাখা হয়েছে", true);
      return;
    }
    this.ui.toast("WAIT FOR A CLEAR LANE", "রাস্তা ফাঁকা হওয়া পর্যন্ত অপেক্ষা করুন");
  }

  private action(key: string): void {
    if (this.state !== "drive") return;
    if (key === "c") {
      this.cameraMode = (this.cameraMode + 1) % 5;
      this.initializedCamera = false;
    }
    if (key === "q") this.indicator = this.indicator === 1 ? 0 : 1;
    if (key === "e") this.indicator = this.indicator === -1 ? 0 : -1;
    if (key === "x") this.indicator = this.indicator === 2 ? 0 : 2;
    if (key === "l") this.light = !this.light;
    if (key === "o") this.openDoor();
    if (key === "t") {
      this.world.setTime(this.world.mode + 1);
      this.light = this.world.mode !== 0;
      this.ui.toast(["DAY", "EVENING", "NIGHT"][this.world.mode], ["দিন", "সন্ধ্যা", "রাত"][this.world.mode], true);
    }
    if (key === "escape") this.pause();
  }

  private penalize(points: number, fine: number, en: string, bn: string): void {
    this.licensePoints = Math.max(0, this.licensePoints - points);
    this.economy.cash -= fine;
    this.totalFines += fine;
    this.saveBalance();
    const ptEl = document.getElementById("dlPoints");
    const stEl = document.getElementById("dlStatus");
    if (ptEl) ptEl.textContent = `${this.licensePoints} / 12`;
    if (stEl) {
      stEl.textContent = this.licensePoints === 0 ? "SUSPENDED" : this.licensePoints < 6 ? "WARNING" : "GOOD STANDING";
      stEl.style.color = this.licensePoints === 0 ? "#ff4d42" : this.licensePoints < 6 ? "#efc36b" : "#46e39c";
    }
    this.ui.toast(en, bn);
  }

  private flashBlood(): void {
    const bf = document.getElementById("v4bloodFlash");
    if (!bf) return;
    bf.style.opacity = "1";
    window.setTimeout(() => { bf.style.opacity = "0"; }, 650);
  }

  private refuel(): void {
    const needed = Math.max(0, this.bus.coach.fuel - this.bus.fuel);
    if (needed < 1) {
      this.ui.toast("TANK IS FULL", "ট্যাংক আগে থেকেই ফুল", true);
      return;
    }
    const cost = Math.round(needed * 130);
    this.economy.cash -= cost;
    this.bus.fuel = this.bus.coach.fuel;
    this.saveBalance();
    this.ui.toast(`REFUELED ${needed.toFixed(0)}L • −৳${cost}`, `তেল নেওয়া হয়েছে ${needed.toFixed(0)}L • −৳${cost}`, true);
  }

  private openDoor(): void {
    if (this.state !== "drive" || this.mode !== "service" || this.economy.doors > 0) return;
    const stop = this.economy.route.stops[this.economy.next];
    if (!stop || Math.abs(stop.s - this.bus.s) > 14 || Math.abs(this.bus.u - this.road.bayU(stop.s)) > 1.85 || Math.abs(this.bus.speed) >= 1.5) {
      this.ui.toast("STOP INSIDE THE MARKED BAY", "চিহ্নিত বাস স্টপে থামুন");
      return;
    }
    const result = this.economy.board();
    if (!result) return;
    this.bus.speed = 0;
    this.controls.clear();
    this.ui.toast(`+${result.boarded} PAX · ${result.dropped} OFF · +৳${result.fare}`, `${result.boarded} উঠেছে · ${result.dropped} নেমেছে · +৳${result.fare}`, true);
    this.saveBalance();
  }

  private checkContacts(): void {
    const touched = new Set<string>();
    let strongest = 0;
    const bus = this.bus;

    for (const wall of this.world.nearbyBarriers(bus.s)) {
      const hit = contact(bus.footprint(), wall);
      if (!hit) continue;
      const key = `wall:${wall.type}:${Math.sign(bus.u)}`;
      touched.add(key);
      const speed = bus.resolve(hit);
      if (!this.contacts.has(key)) strongest = Math.max(strongest, speed);
    }

    for (const actor of this.traffic.actors) {
      if (!actor.mesh.visible || Math.abs(actor.s - bus.s) > 36) continue;
      const hit = contact(bus.footprint(), this.traffic.footprint(actor));
      if (!hit) continue;
      const key = `vehicle:${actor.id}`;
      touched.add(key);
      const angle = this.road.yaw(actor.s);
      const speed = bus.resolve(hit, Math.sin(angle) * actor.speed * actor.direction, Math.cos(angle) * actor.speed * actor.direction);
      // Hard anti-overlap push-back so oncoming buses never clip inside the player bus
      if (actor.direction < 0 && Math.abs(bus.speed) > 1) {
        actor.s -= 0.45;
      } else {
        actor.s += 0.45;
      }
      if (!this.contacts.has(key)) {
        strongest = Math.max(strongest, speed);
        if (speed > 0.8) {
          actor.stopped = 3.2;
          actor.speed *= 0.2;
          if (actor.direction < 0) {
            bus.speed *= 0.45; // Solid head-on impact slowdown
          }
        }
      } else if (speed > 1.2) {
        // Still overlapping on next frame: keep slowing both vehicles
        actor.speed *= 0.35;
        bus.speed *= 0.7;
      }
    }

    this.contacts = touched;
    if (strongest >= 0.65 && this.elapsed - this.lastDamage > 0.35) {
      this.lastDamage = this.elapsed;
      bus.damage(strongest);
      this.sound.scream();
      this.shake = Math.min(0.22, 0.014 * strongest);
      this.raceScore = Math.max(0, this.raceScore - 200);
      let fine = 0;
      if (this.mode === "service") {
        fine = this.economy.charge(Math.min(12000, 250 + Math.round(strongest * 165)));
        this.saveBalance();
      }
      this.ui.toast(fine > 0 ? `PASSENGERS: "WATCH OUT!" • −৳${fine}` : `PASSENGERS: "CAREFUL!"`, fine > 0 ? `যাত্রীরা চিৎকার করছে: "আরে সাবধানে!" • −৳${fine}` : `যাত্রীরা: "আরে সাবধানে!"`);
    }
  }

  private tick(dt: number): void {
    this.elapsed += dt;
    const bus = this.bus;
    const previous = bus.s;
    const front = bus.coach.length / 2;

    bus.update(dt, this.input, this.economy.doors > 0);
    this.traffic.update(dt, bus);
    this.checkContacts();

    for (const signal of this.traffic.signals) {
      const line = signal.s - 5;
      if (previous + front < line && bus.s + front >= line && lightState(signal.index, this.traffic.time) === "red") {
        this.raceScore = Math.max(0, this.raceScore - 150);
        if (this.mode === "service") {
          this.economy.charge(1000);
          this.saveBalance();
          this.ui.toast("RED LIGHT • −৳1,000", "লাল সংকেত অমান্য • −৳১,০০০");
        } else {
          this.ui.toast("RED LIGHT VIOLATION", "লাল সংকেত অমান্য");
        }
      }
    }

    if (this.mode === "service") {
      const profile = this.road.profile(bus.s);
      const speeding = this.economy.update(dt, Math.abs(bus.speed) * 3.6, profile.speed);
      if (speeding > 0) {
        this.saveBalance();
        this.ui.toast(`OVERSPEED • −৳${speeding}`, `অতিরিক্ত গতি • −৳${speeding}`);
      }
      const stop = this.economy.route.stops[this.economy.next];
      if (stop && bus.s > stop.s + 42 && !this.economy.complete) {
        const fine = this.economy.skip();
        if (fine > 0) {
          this.saveBalance();
          this.ui.toast(`MISSED STOP • −৳${fine}`, `স্টপ বাদ • −৳${fine}`);
        }
      }
    }

    if (this.mode === "race") {
      this.racePosition = 1;
      for (const actor of this.traffic.actors) {
        if (actor.rival && actor.s > bus.s) this.racePosition++;
        if (
          actor.direction > 0 &&
          previous <= actor.s + 7 &&
          bus.s > actor.s + 7 &&
          bus.speed > 14 &&
          bus.speed > actor.speed + 1.5 &&
          Math.abs(actor.u - bus.u) > 2.3 &&
          !this.passed.has(actor.id) &&
          this.elapsed - this.lastDamage > 3
        ) {
          this.passed.add(actor.id);
          const points = actor.rival ? 300 : 100;
          this.raceScore += points;
          this.ui.toast(`CLEAN OVERTAKE +${points}`, `নিরাপদ ওভারটেক +${points}`, true);
        }
      }
    }

    this.blinkTime += dt;
    if (this.blinkTime >= 0.42) {
      this.blinkTime -= 0.42;
      this.blink = !this.blink;
      if (this.indicator !== 0 && this.blink) this.sound.tick();
    }

    const finished = this.mode === "service" ? this.economy.complete && this.economy.doors <= 0 : bus.s >= this.road.route.length + 60;
    if (finished || bus.health <= 0) {
      this.saveBalance();
      this.setState("result");
      this.ui.result(this.economy, bus.health <= 0, this.mode, this.racePosition, this.raceScore);
    }
  }

  private render(dt: number): void {
    const bus = this.bus;
    this.road.point(bus.s, bus.u, 0.045 + bus.bounce, this.model.root.position);
    this.model.root.rotation.copy(this.road.rotation(bus.s, bus.yaw, bus.pitch, bus.roll));
    this.model.update(bus.speed, this.state === "drive" ? dt : 0, this.input.brake > 0, this.light, this.indicator, this.blink, -this.controls.steering);

    const l = bus.coach.length;
    const h = bus.coach.height;
    const root = this.model.root;
    const cockpit = this.cameraMode === 1;
    if (!this.fx && this.scene) {
      this.fx = new V4LiveFX(this.scene);
      (window as any).__v4up = new V4Upgrades(this.model.root);
      (window as any).__v4fx = this.fx;
    }
    if (this.fx) {
      this.fx.update(dt, this.model.root.position);
      (window as any).__v4up?.update(dt);
    (window as any).__v4up?.setDrivingState(Math.abs(this.bus.speed) > 1.2);
    }
    this.model.exterior.visible = !cockpit;
    this.model.cockpit.visible = cockpit;

    if (this.state === "menu") {
      this.cameraPosition.set(-11.5, h + 0.9, l * 0.83);
      this.cameraTarget.set(0, 1.85, 0);
    } else {
      switch (this.cameraMode) {
        case 1:
          this.cameraPosition.set(-0.61, 2.54, l / 2 - 1.72);
          this.cameraTarget.set(-0.61, 2.29, 44);
          break;
        case 2:
          this.cameraPosition.set(0, h + 0.6, l + 3);
          this.cameraTarget.set(0, 1.9, 0);
          break;
        case 3:
          this.cameraPosition.set(14.5, h + 1, -2.5);
          this.cameraTarget.set(0, 1.95, 0);
          break;
        case 4:
          this.cameraPosition.set(0, 3.1, -l / 2 - 0.72);
          this.cameraTarget.set(0, 2, -55);
          break;
        default:
          this.cameraPosition.set(0, h + 2.3, -l - 4.6);
          this.cameraTarget.set(0, 1.85, 9);
      }
    }

    this.cameraPosition.applyQuaternion(root.quaternion).add(root.position);
    this.cameraTarget.applyQuaternion(root.quaternion).add(root.position);

    if (!this.initializedCamera || cockpit || this.state === "menu") {
      this.cameraSmooth.copy(this.cameraPosition);
      this.initializedCamera = true;
    } else {
      this.cameraSmooth.copy(this.cameraPosition);
    }

    this.camera.position.copy(this.cameraSmooth);
    if (this.shake > 0.001) {
      this.camera.position.x += (Math.random() - 0.5) * this.shake;
      this.camera.position.y += (Math.random() - 0.5) * this.shake;
      this.shake *= Math.exp(-7 * dt);
    }
    this.camera.lookAt(this.cameraTarget);
    // v4RealSpeedFov: dynamic FOV for 40-50+ km/h speed feel + gentle highway suspension sway
    const _spdKmh = Math.abs(this.bus.speed) * 3.6;
    const _sf = Math.min(1, Math.max(0, (_spdKmh - 12) / 85));
    const _targetFov = 60 + _sf * 16;
    if (Math.abs(this.camera.fov - _targetFov) > 0.05) {
      this.camera.fov += (_targetFov - this.camera.fov) * Math.min(1, dt * 4.5);
      this.camera.updateProjectionMatrix();
    }
    const _t = performance.now() * 0.001;
    const _sway = Math.sin(_t * 2.1) * 0.006 * _sf + (this.controls.steering || 0) * _sf * 0.03;
    const _bump = Math.sin(_t * 9.5) * 0.015 * _sf;
    this.camera.rotation.z += _sway;
    this.camera.position.y += _bump;
    this.renderer.render(this.scene, this.camera);
  }

  private quality(dt: number): void {
    this.performanceTime += dt;
    this.frames++;
    if (this.performanceTime < 4) return;
    const fps = this.frames / this.performanceTime;
    const max = Math.min(window.devicePixelRatio, 1.3);
    const old = this.pixelRatio;
    if (fps < 35) this.pixelRatio = Math.max(Math.min(0.75, max), this.pixelRatio - 0.12);
    if (fps > 56) this.pixelRatio = Math.min(max, this.pixelRatio + 0.06);
    if (Math.abs(old - this.pixelRatio) > 0.02) this.resize();
    this.frames = 0;
    this.performanceTime = 0;
  }

  start(): void {
    requestAnimationFrame(this.frame);
  }

  private frame = (time: number): void => {
    const dt = this.previous ? Math.min(0.1, (time - this.previous) / 1000) : 0;
    this.previous = time;
    if (this.state === "drive") {
      this.input = this.controls.update(dt);
      this.accumulator += dt;
      this.world.update(this.bus.s);
      const fixed = 1 / 60;
      while (this.accumulator >= fixed && this.state === "drive") {
        this.accumulator -= fixed;
        this.tick(fixed);
      }
      this.sound.update(this.bus.rpm, this.bus.speed, this.input.throttle, this.input.brake > 0);
      this.hudTimer += dt;
      if (this.hudTimer >= 0.1) {
        this.policeTimer += 0.1;
        this.redSignal = Math.floor(this.policeTimer / 7) % 2 === 0;
        if (isPoliceCheckpoint(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastPoliceS) > 200) {
          if (this.redSignal && Math.abs(this.bus.speed) > 6) {
            this.lastPoliceS = this.bus.s;
            this.sound.scream();
            this.penalize(2, 1500, "POLICE: RAN RED SIGNAL! −৳1500 (-2 PTS)", "পুলিশ সিগন্যাল অমান্য! −৳১৫০০ (-২ পয়েন্ট)");
          }
        }
        // Pedestrian roadside hit detection (blood splash + heavy fine)
        const edgeDist = Math.abs(this.bus.u) - (this.road.profile(this.bus.s).rightEdge - 2.1);
        if (false && edgeDist > 0 && Math.abs(this.bus.speed) > 4 && Math.abs(this.bus.s - this.lastPedS) > 120) {
          this.lastPedS = this.bus.s;
          this.flashBlood();
          this.fx?.triggerHit();
          (window as any).__v4up?.triggerCrack();
      (window as any).__v4up?.playCrash();
          this.sound.scream();
          this.penalize(3, 5000, "PEDESTRIAN HIT! −৳5000 (-3 PTS)", "পথচারী আহত/রক্তপাত! −৳৫০০০ (-৩ পয়েন্ট)");
        }
        if (isTollPlaza(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastTollS) > 400) {
          this.lastTollS = this.bus.s;
          this.economy.cash -= 150;
          this.totalTolls += 150;
          this.saveBalance();
          this.ui.toast("TOLL PAID: −৳150", "টোল পরিশোধিত: −৳১৫০", true);
        }
        if (isSpeedBreaker(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastBreakerS) > 120) {
          this.lastBreakerS = this.bus.s;
          this.totalBumps += 1;
          if (Math.abs(this.bus.speed) * 3.6 > 38) {
            this.bus.damage(8);
            this.sound.scream();
            this.penalize(0, 300, "BUMP TOO FAST! −৳300", "স্পিডব্রেকারে জোরে ঝাঁকুনি! −৳৩০০");
          } else {
            this.ui.toast("SMOOTH BUMP", "ধীরে পার হয়েছেন — ভালো ড্রাইভিং", true);
          }
        }
        if (isRoadFight(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastFightS) > 250) {
          this.lastFightS = this.bus.s;
          this.sound.scream();
          if (Math.abs(this.bus.speed) * 3.6 > 45) {
            this.penalize(1, 800, "FIGHT ZONE: TOO FAST! −৳800", "মারামারির মাঝে জোরে চালিয়েছেন! −৳৮০০");
          } else {
            this.ui.toast("ROAD RAGE: Drivers fighting over overtaking!", "ওভারটেক নিয়ে রাস্তায় মারামারি চলছে! সাবধানে যান");
          }
        }
        this.eventTimer += 0.1;
        if (this.eventTimer > 45) {
          this.eventTimer = 0;
          const events = [
            ["TRAFFIC JAM AHEAD", "সামনে হালকা জ্যাম — ধীরে চালান"],
            ["SLIPPERY ROAD (RAIN)", "বৃষ্টির কারণে রাস্তা পিচ্ছিল"],
            ["FOGGY HIGHWAY", "সামনে কুয়াশা — হেডলাইট অন করুন"]
          ];
          const ev = events[Math.floor(Math.random() * events.length)];
          this.ui.toast(ev[0], ev[1], true);
        }
        this.dramaTimer += 0.1;
        if (this.dramaTimer > 32) {
          this.dramaTimer = 0;
          const bdDrama = [
            ["CNG CUTTING IN!", "হঠাৎ সামনে ব্যাটারি রিকশা/সিএনজি ঢুকে পড়েছে!"],
            ["PASSENGER: 'Fare is too high!'", "যাত্রী: 'মামা ভাড়া বেশি চাইছো কেন?'"],
            ["HAWKER: 'Jhalmuri! Cold Water!'", "হকার: 'ঝালমুড়ি, ঠান্ডা পানি, চা লাগবে?'"],
            ["COW ON HIGHWAY!", "সাবধান! রাস্তায় গরু পার হচ্ছে"],
            ["ROAD BLOCKADE AHEAD", "সামনে অবরোধ / জ্যাম — হর্ন বাজান"],
            ["HELPER: 'Ostad, clear ahead!'", "হেল্পার: 'ওস্তাদ ডানে চাপান, রাস্তা ক্লিয়ার!'"]
          ];
          const d = bdDrama[Math.floor(Math.random() * bdDrama.length)];
          this.ui.toast(d[0], d[1]);
        }
        const rpCash = document.getElementById("rpCash");
        const rpTolls = document.getElementById("rpTolls");
        const rpFines = document.getElementById("rpFines");
        const rpBumps = document.getElementById("rpBumps");
        if (rpCash) rpCash.textContent = `৳${Number(this.economy?.cash ?? 0).toLocaleString()}`;
        if (rpTolls) rpTolls.textContent = `৳${Number(this.totalTolls ?? 0).toLocaleString()}`;
        if (rpFines) rpFines.textContent = `৳${Number(this.totalFines ?? 0).toLocaleString()}`;
        if (rpBumps) rpBumps.textContent = String(this.totalBumps);
        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);
        el("v4fuel").hidden = !(isFillingStation(this.bus.s, this.road.route.length) && Math.abs(this.bus.speed) < 4);
        this.hudTimer = 0;
      }
      this.quality(dt);
    }
    this.render(dt);
    requestAnimationFrame(this.frame);
  };
}
