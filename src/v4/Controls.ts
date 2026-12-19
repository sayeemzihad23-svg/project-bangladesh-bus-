import { clamp } from "./Road";

export type Gear = "P" | "R" | "N" | "D";

export interface Input {
  throttle: number;
  brake: number;
  steering: number;
}

export function el(id: string): HTMLElement {
  const result = document.getElementById(id);
  if (!result) throw new Error(`Missing UI element: ${id}`);
  return result;
}

export class Controls {
  enabled = false;
  steering = 0;
  throttle = 0;
  brake = 0;
  private wheelPointer: number | null = null;
  private startX = 0;
  private startSteering = 0;
  private touchSteering = 0;
  private pedals = new Map<string, number>();
  private keys = new Set<string>();
  private hornPointers = new Set<number>();

  constructor(private gear: (gear: Gear) => void, private horn: (enabled: boolean) => void, private action: (key: string) => void) {
    const wheel = el("wheel");
    wheel.addEventListener("pointerdown", event => {
      if (!this.enabled || this.wheelPointer !== null) return;
      this.wheelPointer = event.pointerId;
      this.startX = event.clientX;
      this.startSteering = this.steering;
      this.touchSteering = this.steering;
      wheel.setPointerCapture(event.pointerId);
    });
    wheel.addEventListener("pointermove", event => {
      if (event.pointerId !== this.wheelPointer) return;
      const sensitivity = Math.max(48, wheel.clientWidth * 0.5);
      this.touchSteering = clamp(this.startSteering + (event.clientX - this.startX) / sensitivity, -1, 1);
    });
    const releaseWheel = (event: PointerEvent) => {
      if (event.pointerId === this.wheelPointer) {
        this.wheelPointer = null;
        this.touchSteering = 0;
      }
    };
    wheel.addEventListener("pointerup", releaseWheel);
    wheel.addEventListener("pointercancel", releaseWheel);
    wheel.addEventListener("lostpointercapture", releaseWheel);

    for (const id of ["gas", "brake"]) {
      const button = el(id);
      button.addEventListener("pointerdown", event => {
        if (!this.enabled) return;
        this.pedals.set(id, event.pointerId);
        button.setPointerCapture(event.pointerId);
        button.classList.add("pressed");
      });
      const release = (event: PointerEvent) => {
        if (this.pedals.get(id) !== event.pointerId) return;
        this.pedals.delete(id);
        button.classList.remove("pressed");
      };
      button.addEventListener("pointerup", release);
      button.addEventListener("pointercancel", release);
      button.addEventListener("lostpointercapture", release);
    }

    const hornButton = el("horn");
    hornButton.addEventListener("pointerdown", event => {
      if (!this.enabled) return;
      this.hornPointers.add(event.pointerId);
      hornButton.setPointerCapture(event.pointerId);
      this.horn(true);
    });
    const releaseHorn = (event: PointerEvent) => {
      this.hornPointers.delete(event.pointerId);
      this.horn(this.hornPointers.size > 0 || this.keys.has("h"));
    };
    hornButton.addEventListener("pointerup", releaseHorn);
    hornButton.addEventListener("pointercancel", releaseHorn);
    hornButton.addEventListener("lostpointercapture", releaseHorn);

    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.onclick = () => {
        if (this.enabled) this.gear(button.dataset.gear as Gear);
      };
    });

    window.addEventListener("keydown", event => {
      if (!this.enabled) return;
      const key = event.key.toLowerCase();
      if (["arrowleft", "arrowright", "arrowup", "arrowdown", " "].includes(key)) event.preventDefault();
      this.keys.add(key);
      if (event.repeat) return;
      if (key === "h") this.horn(true);
      if (key === "1") this.gear("P");
      if (key === "2") this.gear("R");
      if (key === "3") this.gear("N");
      if (key === "4") this.gear("D");
      this.action(key);
    });

    window.addEventListener("keyup", event => {
      const key = event.key.toLowerCase();
      this.keys.delete(key);
      if (key === "h") this.horn(this.hornPointers.size > 0);
    });

    window.addEventListener("blur", () => this.clear());
  }

  update(dt: number): Input {
    const left = this.keys.has("a") || this.keys.has("arrowleft");
    const right = this.keys.has("d") || this.keys.has("arrowright");
    const keyboard = Number(right) - Number(left);
    const target = this.wheelPointer !== null ? this.touchSteering : keyboard;
    const rate = target === 0 ? 10.5 : 8.8;
    this.steering += (target - this.steering) * (1 - Math.exp(-rate * dt));
    this.throttle = Number(this.pedals.has("gas") || this.keys.has("w") || this.keys.has("arrowup"));
    this.brake = Number(this.pedals.has("brake") || this.keys.has("s") || this.keys.has("arrowdown") || this.keys.has(" "));
    if (this.brake > 0) this.throttle = 0;
    el("wheel").style.transform = `rotate(${-this.steering * 180}deg)`;
    return { throttle: this.throttle, brake: this.brake, steering: this.steering };
  }

  clear(): void {
    this.keys.clear();
    this.pedals.clear();
    this.hornPointers.clear();
    this.wheelPointer = null;
    this.touchSteering = 0;
    this.steering = 0;
    this.throttle = 0;
    this.brake = 0;
    this.horn(false);
    el("wheel").style.transform = "rotate(0deg)";
    el("gas").classList.remove("pressed");
    el("brake").classList.remove("pressed");
  }
}
