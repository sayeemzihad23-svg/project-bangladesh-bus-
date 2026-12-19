import { Renderer } from "../rendering/Renderer";
import { BusModel } from "../vehicles/BusModel";
import { VehiclePhysics } from "../physics/VehiclePhysics";
import { TrainingWorld } from "../environment/TrainingWorld";
import { TouchControls } from "../controls/TouchControls";
import { CameraRig } from "../cameras/CameraRig";
import { Interface, element } from "../ui/Interface";
import { AudioEngine } from "../audio/AudioEngine";

type GameState = "menu" | "drive" | "pause";

export class Game {
  private renderer = new Renderer();
  private world = new TrainingWorld(this.renderer.scene);
  private model = new BusModel();
  private physics = new VehiclePhysics();
  private audio = new AudioEngine();
  private ui = new Interface();
  private camera = new CameraRig(this.renderer.camera, this.model);
  private controls = new TouchControls(
    gear => { if (!this.physics.select(gear)) this.ui.shiftWarning(); },
    active => this.audio.horn(active)
  );
  private state: GameState = "menu";
  private previousTime = 0;
  private accumulator = 0;
  private uiTimer = 0;
  private readonly fixedStep = 1 / 60;

  constructor() {
    this.renderer.scene.add(this.model.root);
    element("start").onclick = () => {
      this.audio.start();
      this.physics.reset();
      this.setState("drive");
      const page = document.documentElement;
      if (!document.fullscreenElement && page.requestFullscreen) {
        void page.requestFullscreen().catch(() => {});
      }
    };
    element("pause").onclick = () => this.setState("pause");
    element("resume").onclick = () => { this.audio.start(); this.setState("drive"); };
    element("quit").onclick = () => { this.physics.reset(); this.setState("menu"); };
    element("camera").onclick = () => this.camera.next();
    element("reset").onclick = () => { this.controls.clear(); this.physics.reset(); };
    document.addEventListener("visibilitychange", () => {
      if (document.hidden && this.state === "drive") this.setState("pause");
    });
    window.addEventListener("resize", () => {
      if (window.innerHeight > window.innerWidth && this.state === "drive") this.setState("pause");
    });
  }

  start(): void {
    this.setState("menu");
    requestAnimationFrame(this.frame);
  }

  private setState(next: GameState): void {
    this.state = next;
    this.controls.clear();
    this.controls.enabled = next === "drive";
    this.audio.mute(next !== "drive");
    this.ui.show(next);
    this.ui.update(this.physics);
    this.accumulator = 0;
  }

  private frame = (time: number): void => {
    const dt = this.previousTime === 0 ? 0 : Math.min((time - this.previousTime) / 1000, 0.1);
    this.previousTime = time;
    if (this.state === "drive") {
      this.accumulator += dt;
      this.controls.update(dt);
      while (this.accumulator >= this.fixedStep) {
        const offRoad = this.world.roadDistance(this.physics.x, this.physics.z) > 5.5;
        this.physics.update(this.fixedStep, this.controls.input, offRoad);
        this.accumulator -= this.fixedStep;
      }
      if (Math.abs(this.physics.x) > 600 || Math.abs(this.physics.z) > 600) {
        this.physics.reset();
        this.controls.clear();
      }
      this.audio.update(this.physics.rpm, this.controls.input.throttle);
      this.uiTimer += dt;
      if (this.uiTimer >= 0.1) {
        this.ui.update(this.physics);
        this.uiTimer = 0;
      }
    }
    this.model.update(
      this.physics.x, this.physics.z, this.physics.heading,
      this.physics.speed, this.state === "drive" ? dt : 0
    );
    this.camera.update();
    this.renderer.draw();
    requestAnimationFrame(this.frame);
  };
}
