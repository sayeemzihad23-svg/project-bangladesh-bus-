import { messages } from "../localization/Language";
import { loadLanguage, saveLanguage } from "../save/Settings";
import type { VehiclePhysics } from "../physics/VehiclePhysics";

export const element = (id: string) => document.getElementById(id)!;

export class Interface {
  private language = loadLanguage();
  private warningUntil = 0;

  constructor() {
    this.translate();
    element("language").onclick = () => {
      this.language = this.language === "en" ? "bn" : "en";
      saveLanguage(this.language);
      this.translate();
    };
  }

  private translate(): void {
    document.documentElement.lang = this.language;
    const text = messages[this.language];
    for (const [key, value] of Object.entries(text)) {
      const target = document.getElementById(key);
      if (target) target.textContent = value;
    }
  }

  show(screen: "menu" | "drive" | "pause"): void {
    element("menu").hidden = screen !== "menu";
    element("hud").hidden = screen !== "drive";
    element("pauseMenu").hidden = screen !== "pause";
  }

  shiftWarning(): void {
    this.warningUntil = performance.now() + 1800;
  }

  update(bus: VehiclePhysics): void {
    const text = messages[this.language];
    element("speed").textContent = Math.round(Math.abs(bus.speed) * 3.6).toString();
    element("gear").textContent = bus.selector === "D" ? "D" + bus.forwardGear : bus.selector;
    element("rpm").textContent = Math.round(bus.rpm) + " RPM";
    element("fuel").textContent = bus.fuel.toFixed(1) + " L";
    const status = element("roadStatus");
    status.textContent =
      performance.now() < this.warningUntil
        ? text.shiftWarning
        : bus.selector === "P"
          ? text.parked
          : bus.offRoad
            ? text.offRoad
            : text.road;
    status.style.color = bus.offRoad ? "#ff985d" : "#f5f3e9";
    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.classList.toggle("selected", button.dataset.gear === bus.selector);
    });
  }
}
