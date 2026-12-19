import type { DriverInput, Selector } from "../physics/VehiclePhysics";
import { clamp } from "../physics/VehiclePhysics";

export class TouchControls {
  readonly input: DriverInput = { throttle: 0, brake: 0, steering: 0 };
  enabled = false;
  private wheel = document.getElementById("wheel")!;
  private steeringPointer: number | null = null;
  private angle = 0;
  private previousAngle = 0;
  private activePedals = new Map<string, number>();

  constructor(
    onGear: (gear: Selector) => void,
    private onHorn: (active: boolean) => void
  ) {
    this.bindPedal("gas", "throttle");
    this.bindPedal("brake", "brake");

    this.wheel.addEventListener("pointerdown", event => {
      if (!this.enabled || this.steeringPointer !== null) return;
      this.steeringPointer = event.pointerId;
      this.previousAngle = this.getAngle(event);
      this.wheel.setPointerCapture(event.pointerId);
    });

    this.wheel.addEventListener("pointermove", event => {
      if (event.pointerId !== this.steeringPointer) return;
      const current = this.getAngle(event);
      let delta = current - this.previousAngle;
      if (delta > Math.PI) delta -= Math.PI * 2;
      if (delta < -Math.PI) delta += Math.PI * 2;
      this.previousAngle = current;
      this.angle = clamp(this.angle + delta, -Math.PI * 0.87, Math.PI * 0.87);
      this.input.steering = this.angle / (Math.PI * 0.87);
      this.drawWheel();
    });

    const release = (event: PointerEvent) => {
      if (event.pointerId === this.steeringPointer) this.steeringPointer = null;
    };
    this.wheel.addEventListener("pointerup", release);
    this.wheel.addEventListener("pointercancel", release);
    this.wheel.addEventListener("lostpointercapture", release);

    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.addEventListener("click", () => {
        if (this.enabled) onGear(button.dataset.gear as Selector);
      });
    });

    const horn = document.getElementById("horn")!;
    horn.addEventListener("pointerdown", event => {
      if (!this.enabled) return;
      horn.setPointerCapture(event.pointerId);
      this.onHorn(true);
    });
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"]) {
      horn.addEventListener(name, () => this.onHorn(false));
    }
    window.addEventListener("blur", () => this.clear());
  }

  private getAngle(event: PointerEvent): number {
    const box = this.wheel.getBoundingClientRect();
    return Math.atan2(
      event.clientY - box.top - box.height / 2,
      event.clientX - box.left - box.width / 2
    );
  }

  private bindPedal(id: string, key: "throttle" | "brake"): void {
    const element = document.getElementById(id)!;
    element.addEventListener("pointerdown", event => {
      if (!this.enabled || this.activePedals.has(id)) return;
      this.activePedals.set(id, event.pointerId);
      element.setPointerCapture(event.pointerId);
      this.input[key] = 1;
      element.classList.add("pressed");
    });
    const release = (event: PointerEvent) => {
      if (this.activePedals.get(id) !== event.pointerId) return;
      this.activePedals.delete(id);
      this.input[key] = 0;
      element.classList.remove("pressed");
    };
    element.addEventListener("pointerup", release);
    element.addEventListener("pointercancel", release);
    element.addEventListener("lostpointercapture", release);
  }

  private drawWheel(): void {
    this.wheel.style.transform = `rotate(${this.angle}rad)`;
  }

  update(dt: number): void {
    if (this.steeringPointer === null) {
      this.angle *= Math.exp(-dt * 7);
      this.input.steering = this.angle / (Math.PI * 0.87);
      this.drawWheel();
    }
  }

  clear(): void {
    this.input.throttle = 0;
    this.input.brake = 0;
    this.input.steering = 0;
    this.angle = 0;
    this.steeringPointer = null;
    this.activePedals.clear();
    this.drawWheel();
    document.querySelectorAll(".pressed").forEach(el => el.classList.remove("pressed"));
    this.onHorn(false);
  }
}
