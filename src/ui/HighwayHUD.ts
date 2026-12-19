import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import type { RaceManager } from "../routing/RaceManager";
import type { TrafficSignals } from "../roads/TrafficSignals";
import { element } from "./Interface";
import "./highway.css";

export class HighwayHUD {
  readonly raceButton: HTMLButtonElement;
  readonly repairButton: HTMLButtonElement;
  readonly exitButton: HTMLButtonElement;
  private warningTimer = 0;

  constructor() {
    this.raceButton = document.createElement("button");
    this.raceButton.id = "raceStart";
    element("start").insertAdjacentElement("afterend", this.raceButton);

    const panel = document.createElement("div");
    panel.id = "v2Panel";
    panel.innerHTML = `
      <div id="v2Race"></div>
      <div id="v2Distance"></div>
      <div id="v2HealthRow">
        <span id="v2HealthLabel">HP</span>
        <div id="v2Health">
          <div id="v2HealthFill"></div>
        </div>
        <span id="v2HealthText">100</span>
      </div>
      <div id="v2Score"></div>
    `;
    element("hud").appendChild(panel);

    const alert = document.createElement("div");
    alert.id = "v2Warning";
    alert.hidden = true;
    element("hud").appendChild(alert);

    const signal = document.createElement("div");
    signal.id = "v2Signal";
    signal.hidden = true;
    element("hud").appendChild(signal);

    const end = document.createElement("section");
    end.id = "v2End";
    end.className = "overlay";
    end.hidden = true;
    end.innerHTML = `
      <div class="v2EndCard">
        <div class="v2EndBrand">SHAPLA HIGHWAY</div>
        <h2 id="v2EndTitle"></h2>
        <p id="v2EndStats"></p>
        <button id="v2Repair" class="primary"></button>
        <button id="v2Exit"></button>
      </div>
    `;
    document.body.appendChild(end);

    this.repairButton = element("v2Repair") as HTMLButtonElement;
    this.exitButton = element("v2Exit") as HTMLButtonElement;

    this.translate();
    element("language").addEventListener("click", () => {
      this.translate();
    });
  }

  private get bn(): boolean {
    return document.documentElement.lang === "bn";
  }

  private translate(): void {
    element("start").textContent = this.bn ? "হাইওয়ে ড্রাইভ" : "HIGHWAY DRIVE";
    this.raceButton.textContent = this.bn ? "বাস রেস" : "HIGHWAY RACE";
    element("build").textContent = this.bn
      ? "প্রজেক্ট শাপলা • হাইওয়ে রাশ • V2"
      : "PROJECT SHAPLA • HIGHWAY RUSH • V2";
    element("v2Exit").textContent = this.bn ? "মূল মেনু" : "MAIN MENU";
  }

  reset(): void {
    element("v2End").hidden = true;
    element("v2Warning").hidden = true;
    this.warningTimer = 0;
  }

  warning(en: string, bn: string, duration = 2, positive = false): void {
    const alert = element("v2Warning");
    alert.textContent = this.bn ? bn : en;
    alert.hidden = false;
    alert.classList.toggle("positive", positive);
    this.warningTimer = duration;
  }

  update(
    dt: number,
    bus: HighwayDynamics,
    race: RaceManager,
    signals: TrafficSignals
  ): void {
    const racing = race.mode === "race";
    element("v2Race").textContent = racing
      ? `${this.bn ? "অবস্থান" : "POS"} ${race.position}/4`
      : this.bn
      ? "হাইওয়ে"
      : "HIGHWAY";
    element("v2Distance").textContent = `${(race.distance / 1000).toFixed(
      2
    )} / 3.00 km`;
    element("v2Score").textContent = racing
      ? `${this.bn ? "স্কোর" : "PTS"} ${race.score}`
      : `${Math.round(race.remaining)} m`;

    element("v2HealthFill").style.width = `${bus.health}%`;
    element("v2HealthFill").style.background =
      bus.health > 55 ? "#2bdd86" : bus.health > 25 ? "#f1c76b" : "#ff4949";
    element("v2HealthText").textContent = Math.ceil(bus.health).toString();

    const roadStatus = element("roadStatus");
    if (bus.stall > 0) {
      roadStatus.textContent =
        (this.bn ? "ইঞ্জিন বন্ধ " : "ENGINE STALL ") + bus.stall.toFixed(1) + "s";
      roadStatus.style.color = "#ff8c69";
    } else if (bus.selector !== "P") {
      roadStatus.textContent = this.bn ? "শাপলা মহাসড়ক" : "SHAPLA HIGHWAY";
      roadStatus.style.color = "#f5f3e9";
    }

    const next = signals.next(bus.s + 6, 1);
    const signal = element("v2Signal");
    if (next && next.distance < 145) {
      signal.hidden = false;
      const color =
        next.color === "red"
          ? "#ff4949"
          : next.color === "yellow"
          ? "#ffd44e"
          : "#26ed8a";
      signal.style.color = color;
      const label = this.bn
        ? next.color === "red"
          ? "থামুন"
          : next.color === "yellow"
          ? "সতর্ক"
          : "চলুন"
        : next.color.toUpperCase();
      signal.textContent = `● ${label} · ${Math.ceil(next.distance)} m`;
    } else {
      signal.hidden = true;
    }

    this.warningTimer -= dt;
    if (this.warningTimer <= 0) {
      element("v2Warning").hidden = true;
    }
  }

  end(accident: boolean, race: RaceManager): void {
    element("v2End").hidden = false;
    element("v2EndTitle").textContent = accident
      ? this.bn
        ? "দুর্ঘটনা!"
        : "ACCIDENT!"
      : this.bn
      ? "যাত্রা সম্পন্ন"
      : "FINISH";
    element("v2EndStats").textContent =
      race.mode === "race"
        ? `${race.position}/4 · ${race.score} PTS · ${race.elapsed.toFixed(1)} s`
        : `${(race.distance / 1000).toFixed(2)} km · ${race.elapsed.toFixed(1)} s`;
    this.repairButton.textContent = accident
      ? this.bn
        ? "মেরামত ও শুরু"
        : "REPAIR & RESTART"
      : this.bn
      ? "আবার খেলুন"
      : "PLAY AGAIN";
  }
}
