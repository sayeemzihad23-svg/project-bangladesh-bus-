import { ROUTES, STOPS, getRoute, type ServiceRoute } from "../routing/BangladeshRoutes";
import { FLEET, getFleet, type FleetSpec } from "../vehicles/BusFleet";
import type { EconomyManager } from "../economy/EconomyManager";
import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import { roadProfile } from "../roads/RoadProfile";
import { element } from "./Interface";
import "./service.css";

export class ServiceHUD {
  readonly serviceButton: HTMLButtonElement;
  readonly doorButton: HTMLButtonElement;
  readonly repeatButton: HTMLButtonElement;
  readonly exitButton: HTMLButtonElement;
  private routeSelect: HTMLSelectElement;
  private fleetSelect: HTMLSelectElement;
  private toastTimer = 0;

  constructor() {
    const controls = document.createElement("div");
    controls.id = "v3Menu";
    controls.innerHTML = `
      <div class="v3Selectors">
        <label>
          <span id="v3RouteLabel"></span>
          <select id="v3Route"></select>
        </label>
        <label>
          <span id="v3FleetLabel"></span>
          <select id="v3Fleet"></select>
        </label>
      </div>
      <div id="v3FleetDetails"></div>
      <button id="v3Service"></button>
    `;
    element("start").insertAdjacentElement("beforebegin", controls);

    this.routeSelect = element("v3Route") as HTMLSelectElement;
    this.fleetSelect = element("v3Fleet") as HTMLSelectElement;
    this.serviceButton = element("v3Service") as HTMLButtonElement;

    const panel = document.createElement("div");
    panel.id = "v3ServicePanel";
    panel.innerHTML = `
      <div id="v3Cash"></div>
      <div id="v3Passengers"></div>
      <div id="v3Next"></div>
      <div id="v3Road"></div>
    `;
    element("hud").appendChild(panel);

    const door = document.createElement("button");
    door.id = "v3Door";
    door.hidden = true;
    element("hud").appendChild(door);
    this.doorButton = door;

    const toast = document.createElement("div");
    toast.id = "v3Toast";
    toast.hidden = true;
    element("hud").appendChild(toast);

    const result = document.createElement("section");
    result.id = "v3Summary";
    result.className = "overlay";
    result.hidden = true;
    result.innerHTML = `
      <div class="v3SummaryCard">
        <div class="v3Company">PADMA HORIZON</div>
        <h2 id="v3ResultTitle"></h2>
        <div id="v3ResultRoute"></div>
        <div id="v3ResultDetails"></div>
        <button id="v3Repeat" class="primary"></button>
        <button id="v3SummaryExit"></button>
      </div>
    `;
    document.body.appendChild(result);

    this.repeatButton = element("v3Repeat") as HTMLButtonElement;
    this.exitButton = element("v3SummaryExit") as HTMLButtonElement;

    this.translate();
    this.fleetSelect.onchange = () => {
      this.showFleetDetails();
      this.saveSelection();
    };
    this.routeSelect.onchange = () => {
      this.saveSelection();
    };
    element("language").addEventListener("click", () => {
      this.translate();
    });

    this.loadSelection();
    this.showFleetDetails();
    this.setService(false);
  }

  private get bn(): boolean {
    return document.documentElement.lang === "bn";
  }

  get route(): ServiceRoute {
    return getRoute(this.routeSelect.value);
  }

  get fleet(): FleetSpec {
    return getFleet(this.fleetSelect.value);
  }

  private saveSelection(): void {
    try {
      localStorage.setItem("shapla.v3.route", this.routeSelect.value);
      localStorage.setItem("shapla.v3.fleet", this.fleetSelect.value);
    } catch {
      // Private browsing may block storage.
    }
  }

  private loadSelection(): void {
    try {
      const route = localStorage.getItem("shapla.v3.route");
      const fleet = localStorage.getItem("shapla.v3.fleet");
      if (route && ROUTES.some(item => item.id === route)) {
        this.routeSelect.value = route;
      }
      if (fleet && FLEET.some(item => item.id === fleet)) {
        this.fleetSelect.value = fleet;
      }
    } catch {
      // Use default selections.
    }
  }

  private translate(): void {
    const routeId = this.routeSelect.value || ROUTES[0].id;
    const fleetId = this.fleetSelect.value || FLEET[0].id;
    this.routeSelect.replaceChildren();
    this.fleetSelect.replaceChildren();

    for (const route of ROUTES) {
      this.routeSelect.add(new Option(this.bn ? route.bn : route.en, route.id));
    }
    for (const fleet of FLEET) {
      this.fleetSelect.add(new Option(this.bn ? fleet.bn : fleet.en, fleet.id));
    }

    this.routeSelect.value = routeId;
    this.fleetSelect.value = fleetId;
    element("v3RouteLabel").textContent = this.bn ? "রুট নির্বাচন" : "ROUTE";
    element("v3FleetLabel").textContent = this.bn ? "বাস নির্বাচন" : "COACH";
    this.serviceButton.textContent = this.bn ? "যাত্রী পরিবহন শুরু" : "START PASSENGER SERVICE";
    this.doorButton.textContent = this.bn ? "দরজা" : "DOOR";
    this.repeatButton.textContent = this.bn ? "আবার খেলুন" : "NEW TRIP";
    this.exitButton.textContent = this.bn ? "মূল মেনু" : "MAIN MENU";
    element("build").textContent = this.bn
      ? "প্রজেক্ট শাপলা • রুট ও যাত্রী পরিবহন • V3"
      : "PROJECT SHAPLA • ROUTES & FLEET • V3";
    this.showFleetDetails();
  }

  private showFleetDetails(): void {
    const fleet = this.fleet;
    element("v3FleetDetails").textContent =
      `${fleet.length} m · ${fleet.capacity} ${this.bn ? "আসন" : "seats"} · ${fleet.maxSpeedKmh} km/h`;
  }

  setService(active: boolean): void {
    element("v3ServicePanel").hidden = !active;
    element("v2Panel").hidden = active;
    this.doorButton.hidden = true;
    element("v3Toast").hidden = true;
    element("v3Summary").hidden = true;
    this.toastTimer = 0;
  }

  update(dt: number, economy: EconomyManager, bus: HighwayDynamics): void {
    const profile = roadProfile(bus.s);
    element("v3Cash").textContent = `৳${economy.cash.toLocaleString("en-US")}`;
    element("v3Passengers").textContent =
      `${this.bn ? "যাত্রী" : "PAX"} ${economy.passengersOnBoard}/${economy.capacity}`;

    const next = economy.nextStop;
    if (next) {
      const distance = next.s - bus.s;
      const distanceText =
        Math.abs(distance) < 1000
          ? `${Math.round(Math.abs(distance))} m`
          : `${(Math.abs(distance) / 1000).toFixed(2)} km`;
      const name = this.bn ? next.bn : next.en;
      element("v3Next").textContent =
        distance < -13
          ? `${this.bn ? "ফিরুন" : "RETURN"} • ${name}`
          : `${name} • ${distanceText}`;

      const near = Math.abs(distance) <= 32;
      this.doorButton.hidden = !near && !economy.doorsOpen;
      const canOpen = economy.canOpen(bus.s, bus.u, bus.speed);
      this.doorButton.classList.toggle("v3Ready", canOpen);
      this.doorButton.textContent = economy.doorsOpen
        ? this.bn ? "খোলা" : "OPEN"
        : canOpen
        ? this.bn ? "দরজা" : "DOOR"
        : this.bn ? "থামুন" : "STOP";

      if (near && !economy.doorsOpen) {
        const lateral = next.bayU - bus.u;
        if (Math.abs(lateral) > 1.65) {
          element("v3Next").textContent =
            `${name} • ` +
            (lateral > 0
              ? this.bn ? "বামে যান" : "MOVE LEFT"
              : this.bn ? "ডানে যান" : "MOVE RIGHT");
        }
      }
    } else {
      element("v3Next").textContent = this.bn ? "যাত্রা সম্পন্ন" : "ARRIVED";
      this.doorButton.hidden = !economy.doorsOpen;
    }

    const speed = Math.abs(bus.speed) * 3.6;
    const road = element("v3Road");
    road.textContent =
      `${profile.lanes} ${this.bn ? "লেন" : "LANES"} · ${profile.speedLimit} km/h · ${Math.ceil(bus.health)} HP`;
    road.style.color = speed > profile.speedLimit + 3 ? "#ff896b" : "#b9d8d1";

    this.toastTimer -= dt;
    if (this.toastTimer <= 0) {
      const event = economy.pullEvent();
      if (event) {
        const toast = element("v3Toast");
        toast.textContent = this.bn ? event.bn : event.en;
        toast.classList.toggle("v3Fine", !event.positive);
        toast.hidden = false;
        this.toastTimer = 2.1;
      } else {
        element("v3Toast").hidden = true;
      }
    }
  }

  summary(economy: EconomyManager, accident: boolean): void {
    element("v3Summary").hidden = false;
    element("v3ResultTitle").textContent = accident
      ? this.bn ? "দুর্ঘটনা" : "ACCIDENT"
      : this.bn ? "যাত্রার হিসাব" : "TRIP SUMMARY";

    const from = STOPS[economy.route.start];
    const to = STOPS[economy.route.end];
    element("v3ResultRoute").textContent = this.bn
      ? `${from.bn} → ${to.bn}`
      : `${from.en} → ${to.en}`;

    const details = element("v3ResultDetails");
    details.replaceChildren();
    const rows: [string, string][] = [
      [this.bn ? "মোট যাত্রী" : "Passengers carried", String(economy.totalPassengersCarried)],
      [this.bn ? "যাত্রী নেমেছে" : "Passengers dropped", String(economy.totalPassengersDropped)],
      [this.bn ? "মোট ভাড়া" : "Gross fare", `৳${economy.totalFareCollected}`],
      [this.bn ? "মোট জরিমানা" : "Total fines", `−৳${economy.totalFines}`],
      [this.bn ? "নিট লাভ" : "NET PROFIT", `৳${economy.netProfit}`],
      [this.bn ? "বর্তমান টাকা" : "Cash balance", `৳${economy.cash}`]
    ];

    for (const [label, value] of rows) {
      const row = document.createElement("div");
      const left = document.createElement("span");
      const right = document.createElement("strong");
      left.textContent = label;
      right.textContent = value;
      row.append(left, right);
      details.appendChild(row);
    }
  }
}
