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

    element("start").onclick = () => {
      this.begin("drive");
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
      this.begin(this.mode);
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

  private begin(mode: GameMode): void {
    this.mode = mode;
    this.audio.start();
    this.physics.reset();
    this.physics.fuel = 240;
    this.controls.clear();
    this.camera.reset();
    this.race.reset(mode);
    this.signals.reset();
    this.collisions.reset();
    this.traffic.reset(mode === "race");
    this.world.update(this.physics.s);
    this.traffic.render(this.physics.s);
    this.highwayHUD.reset();
    this.aiTimer = 0;
    this.uiTimer = 0;
    this.setState("drive");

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
    bus.highwayStep(dt, this.controls.input);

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

    if (this.signals.crossedRed(bus.previousS + 6, bus.s + 6)) {
      this.race.redLight();
      this.highwayHUD.warning(
        "RED LIGHT VIOLATION!",
        "লাল সংকেত অমান্য করেছেন!",
        2.8
      );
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
        this.uiTimer = 0;
      }

      this.adaptiveQuality(dt);
    }

    this.updateModel(dt);
    this.renderer.draw();
    requestAnimationFrame(this.frame);
  };
}
