import { ServiceHUD } from "../ui/ServiceHUD";
import { EconomyManager } from "../economy/EconomyManager";
import { STOPS } from "../routing/BangladeshRoutes";
import { roadProfile } from "../roads/RoadProfile";
import { TerminalWorld } from "../roads/TerminalWorld";
import { Renderer } from "../rendering/Renderer";
import { BusModel } from "../vehicles/BusModel";
import { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { CollisionSystem } from "../vehicles/CollisionSystem";
import { HighwayWorld } from "../roads/HighwayWorld";
import { TrafficSignals } from "../roads/TrafficSignals";
import { roadPoint, roadRotation } from "../roads/HighwayMath";
import { TrafficManager } from "../traffic/TrafficManager";
import { RaceManager, type GameMode } from "../routing/RaceManager";
import { HighwayCamera } from "../cameras/HighwayCamera";
import { TouchControls } from "../controls/TouchControls";
import { Interface, element } from "../ui/Interface";
import { HighwayHUD } from "../ui/HighwayHUD";
import { AudioEngine } from "../audio/AudioEngine";

type GameState = "menu" | "drive" | "pause" | "finished";

export class Game {
  private renderer = new Renderer();
  private world = new HighwayWorld(this.renderer.scene);
  private signals = new TrafficSignals(this.renderer.scene);
  private model = new BusModel();
  private physics = new HighwayDynamics();
  private traffic = new TrafficManager(this.renderer.scene, this.signals);
  private collisions = new CollisionSystem();
  private race = new RaceManager();
  private audio = new AudioEngine();
  private ui = new Interface();
  private highwayHUD = new HighwayHUD();
  private serviceHUD = new ServiceHUD();
  private economy = new EconomyManager();
  private terminalWorld = new TerminalWorld(this.renderer.scene);
  private serviceActive = false;
  private serviceCash = 25000;
  private finalArrivalTimer = 0;
  private camera = new HighwayCamera(this.renderer.camera, this.model);

  private controls = new TouchControls(
    (gear) => {
      if (!this.physics.select(gear)) {
        this.ui.shiftWarning();
        this.highwayHUD.warning(
          "STOP BEFORE CHANGING DIRECTION",
          "গিয়ার পরিবর্তনের আগে থামুন"
        );
      }
    },
    (active) => this.audio.horn(active)
  );

  private state: GameState = "menu";
  private mode: GameMode = "drive";
  private previousTime = 0;
  private accumulator = 0;
  private uiTimer = 0;
  private aiTimer = 0;
  private readonly fixedStep = 1 / 60;
  private readonly aiStep = 1 / 20;
  private qualityTimer = 0;
  private qualityFrames = 0;
  private pixelRatio = 1.25;

  constructor() {
    this.renderer.scene.add(this.model.root);
    this.pixelRatio = Math.min(window.devicePixelRatio, 1.25);
    this.renderer.webgl.setPixelRatio(this.pixelRatio);

    this.physics.reset();
    this.race.reset("drive");
    this.traffic.reset(false);
    this.traffic.render(this.physics.s);

    this.serviceCash = this.loadServiceCash();
    element("start").onclick = () => {
      this.begin("drive", false);
    };
    this.serviceHUD.serviceButton.onclick = () => {
      this.begin("drive", true);
    };
    this.serviceHUD.doorButton.onclick = () => {
      if (!this.serviceActive || this.state !== "drive") {
        return;
      }
      const bus = this.physics;
      if (this.economy.doorsOpen) return;
      const result = this.economy.serve(bus.s, bus.u, bus.speed);
      if (!result) {
        this.highwayHUD.warning(
          "STOP INSIDE THE MARKED BAY",
          "চিহ্নিত বাস স্টপে থামুন",
          1.8
        );
        return;
      }
      bus.speed = 0;
      this.controls.clear();
      this.saveServiceCash();
      this.serviceHUD.update(0, this.economy, bus);
      if (result.completed) {
        this.finalArrivalTimer = 2.8;
      }
    };
    this.serviceHUD.repeatButton.onclick = () => {
      this.begin("drive", true);
    };
    this.serviceHUD.exitButton.onclick = () => {
      this.returnToMenu();
    };
    this.highwayHUD.raceButton.onclick = () => {
      this.begin("race");
    };
    element("pause").onclick = () => {
      if (this.state === "drive") {
        this.setState("pause");
      }
    };
    element("resume").onclick = () => {
      this.audio.start();
      this.setState("drive");
    };
    element("quit").onclick = () => {
      this.returnToMenu();
    };
    element("camera").onclick = () => {
      this.camera.next();
    };
    element("reset").onclick = () => {
      this.begin(this.mode, this.serviceActive);
    };
    this.highwayHUD.repairButton.onclick = () => {
      this.begin(this.mode);
    };
    this.highwayHUD.exitButton.onclick = () => {
      this.returnToMenu();
    };

    document.addEventListener("visibilitychange", () => {
      if (document.hidden && this.state === "drive") {
        this.setState("pause");
      }
    });

    window.addEventListener("resize", () => {
      this.renderer.webgl.setPixelRatio(this.pixelRatio);
      if (window.innerHeight > window.innerWidth && this.state === "drive") {
        this.setState("pause");
      }
    });
  }

  start(): void {
    this.setState("menu");
    requestAnimationFrame(this.frame);
  }

  private loadServiceCash(): number {
    try {
      const saved = localStorage.getItem("shapla.v3.cash");
      if (saved !== null) {
        const value = Number(saved);
        if (Number.isSafeInteger(value)) {
          return value;
        }
      }
    } catch {
      // Continue with in-memory balance.
    }
    return 25000;
  }

  private saveServiceCash(): void {
    this.serviceCash = this.economy.cash;
    try {
      localStorage.setItem("shapla.v3.cash", String(this.serviceCash));
    } catch {
      // Storage may be unavailable.
    }
  }

  private begin(mode: GameMode, service = false): void {
    this.serviceActive = service;
    this.finalArrivalTimer = 0;
    const selectedFleet = this.serviceHUD.fleet;
    this.physics.configureFleet(selectedFleet);
    this.model.configureFleet(selectedFleet);
    this.camera.configureFleet(selectedFleet);
    this.serviceHUD.setService(service);
    this.mode = mode;
    this.audio.start();
    this.physics.reset();
    this.physics.fuel = this.physics.fleet.fuelCapacity;
    if (service) {
      const route = this.serviceHUD.route;
      const origin = STOPS[route.start];
      this.physics.s = origin.s;
      this.physics.previousS = origin.s;
      this.physics.u = origin.bayU;
      this.economy.begin(route, this.physics.fleet.capacity, this.serviceCash);
    }
    this.controls.clear();
    this.camera.reset();
    this.race.reset(mode);
    this.signals.reset();
    this.collisions.reset();
    this.traffic.reset(mode === "race");
    if (service) {
      this.traffic.clearSpawnArea(
        this.physics.s,
        this.physics.u,
        this.physics.fleet.length
      );
    }
    this.world.update(this.physics.s);
    this.terminalWorld.update(this.physics.s);
    this.traffic.render(this.physics.s);
    this.highwayHUD.reset();
    this.aiTimer = 0;
    this.uiTimer = 0;
    this.setState("drive");

    if (service) {
      this.serviceHUD.update(0, this.economy, this.physics);
      this.highwayHUD.warning(
        "OPEN THE DOOR TO BOARD PASSENGERS",
        "যাত্রী তুলতে দরজা খুলুন",
        2.8,
        true
      );
    }
    if (mode === "race") {
      this.physics.select("D");
      this.highwayHUD.warning(
        "HIGHWAY RACE • GO!",
        "হাইওয়ে রেস • শুরু!",
        2,
        true
      );
    }

    const page = document.documentElement;
    if (!document.fullscreenElement && page.requestFullscreen) {
      void page.requestFullscreen().catch(() => {});
    }
  }

  private returnToMenu(): void {
    this.serviceActive = false;
    this.serviceHUD.setService(false);
    this.physics.reset();
    this.camera.reset();
    this.highwayHUD.reset();
    this.traffic.reset(false);
    this.traffic.render(this.physics.s);
    this.world.update(this.physics.s);
    this.setState("menu");
  }

  private setState(next: GameState): void {
    this.state = next;
    this.controls.clear();
    this.controls.enabled = next === "drive";
    this.audio.mute(next !== "drive");

    if (next === "finished") {
      element("menu").hidden = true;
      element("hud").hidden = true;
      element("pauseMenu").hidden = true;
    } else {
      this.ui.show(next);
    }

    this.ui.update(this.physics);
    this.accumulator = 0;
  }

  private fixedUpdate(dt: number): void {
    const bus = this.physics;
    this.signals.update(dt);
    const doorsLocked = this.serviceActive && this.economy.doorsOpen;
    if (doorsLocked) {
      bus.speed = 0;
      bus.highwayStep(dt, { throttle: 0, brake: 1, steering: 0 });
      bus.speed = 0;
    } else {
      bus.highwayStep(dt, this.controls.input);
    }

    this.aiTimer += dt;
    while (this.aiTimer >= this.aiStep) {
      this.traffic.update(this.aiStep, bus);
      this.aiTimer -= this.aiStep;
    }

    const collision = this.collisions.update(
      dt,
      bus,
      this.traffic.nearby(bus.s, 22)
    );
    if (collision) {
      if (this.serviceActive && collision.energy >= 1.2) {
        this.economy.fine("collision", collision.energy);
        this.saveServiceCash();
      }
      this.camera.impact(collision.energy);
      this.race.collision();
      this.highwayHUD.warning(
        collision.type === "traffic"
          ? "ACCIDENT! VEHICLE IMPACT"
          : "ROAD BARRIER IMPACT",
        collision.type === "traffic"
          ? "দুর্ঘটনা! গাড়ির সংঘর্ষ"
          : "সড়ক বিভাজকে ধাক্কা",
        2.2
      );
    }

    if (this.signals.crossedRed(bus.previousS + bus.fleet.length / 2, bus.s + bus.fleet.length / 2)) {
      this.race.redLight();
      if (this.serviceActive) {
        this.economy.fine("signal");
        this.saveServiceCash();
      }
      this.highwayHUD.warning(
        "RED LIGHT VIOLATION!",
        "লাল সংকেত অমান্য করেছেন!",
        2.8
      );
    }

    if (this.serviceActive) {
      const profile = roadProfile(bus.s);
      const cashBefore = this.economy.cash;
      this.economy.tick(
        dt,
        bus.s,
        bus.speed * 3.6,
        profile.speedLimit,
        profile.terminal || profile.lanes === 2
      );
      if (this.economy.cash !== cashBefore) {
        this.saveServiceCash();
      }
      if (this.economy.completed) {
        this.finalArrivalTimer -= dt;
      }
      if (
        bus.health <= 0 ||
        (this.economy.completed && this.finalArrivalTimer <= 0)
      ) {
        this.saveServiceCash();
        this.setState("finished");
        this.serviceHUD.summary(this.economy, bus.health <= 0);
      }
      return;
    }
    const reward = this.race.update(dt, bus, this.traffic.vehicles);
    if (reward > 0 && !collision) {
      this.highwayHUD.warning(
        `CLEAN OVERTAKE +${reward}`,
        `নিরাপদ ওভারটেক +${reward}`,
        1.6,
        true
      );
    }

    if (bus.health <= 0 || this.race.finished) {
      this.setState("finished");
      this.highwayHUD.end(bus.health <= 0, this.race);
    }
  }

  private updateModel(dt: number): void {
    const bus = this.physics;
    this.model.update(0, 0, 0, bus.speed, this.state === "drive" ? dt : 0);
    roadPoint(bus.s, bus.u, 0.09 + bus.bounce, this.model.root.position);
    this.model.root.rotation.copy(
      roadRotation(bus.s, bus.relativeYaw, bus.pitch, bus.roll)
    );
    this.camera.update(dt, bus.speed);
  }

  private adaptiveQuality(dt: number): void {
    if (this.state !== "drive" || dt <= 0) return;
    this.qualityTimer += dt;
    this.qualityFrames++;
    if (this.qualityTimer < 3) return;

    const fps = this.qualityFrames / this.qualityTimer;
    const maximum = Math.min(window.devicePixelRatio, 1.25);
    let target = this.pixelRatio;

    if (fps < 37) {
      target = Math.max(Math.min(0.75, maximum), this.pixelRatio - 0.12);
    } else if (fps > 56) {
      target = Math.min(maximum, this.pixelRatio + 0.06);
    }

    if (Math.abs(target - this.pixelRatio) > 0.02) {
      this.pixelRatio = target;
      this.renderer.webgl.setPixelRatio(target);
    }

    this.qualityFrames = 0;
    this.qualityTimer = 0;
  }

  private frame = (time: number): void => {
    const dt =
      this.previousTime === 0
        ? 0
        : Math.min((time - this.previousTime) / 1000, 0.1);
    this.previousTime = time;

    if (this.state === "drive") {
      this.controls.update(dt);
      this.accumulator += dt;
      while (this.accumulator >= this.fixedStep && this.state === "drive") {
        this.accumulator -= this.fixedStep;
        this.fixedUpdate(this.fixedStep);
      }

      this.world.update(this.physics.s);
      this.terminalWorld.update(this.physics.s);
      this.traffic.render(this.physics.s);
      this.audio.update(
        this.physics.rpm,
        this.physics.stall > 0 ? 0 : this.controls.input.throttle
      );

      this.uiTimer += dt;
      if (this.uiTimer >= 0.1) {
        this.ui.update(this.physics);
        this.highwayHUD.update(
          this.uiTimer,
          this.physics,
          this.race,
          this.signals
        );
        if (this.serviceActive) {
          this.serviceHUD.update(this.uiTimer, this.economy, this.physics);
          if (this.economy.doorsOpen) {
            element("roadStatus").textContent =
              document.documentElement.lang === "bn"
                ? "দরজা খোলা • যাত্রী উঠছে"
                : "DOORS OPEN • BOARDING";
          }
        }
        this.uiTimer = 0;
      }

      this.adaptiveQuality(dt);
    }

    this.updateModel(dt);
    this.renderer.draw();
    requestAnimationFrame(this.frame);
  };
}
