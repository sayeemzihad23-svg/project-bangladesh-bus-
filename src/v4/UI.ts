import { ROUTES } from "./Routes";
import { COACHES } from "./Fleet";
import { el } from "./Controls";
import type { Economy } from "./Economy";
import type { Vehicle } from "./Vehicle";

export class UI {
  bn = false;
  route: HTMLSelectElement;
  fleet: HTMLSelectElement;
  private toastTime = 0;

  constructor() {
    try {
      this.bn = localStorage.getItem("shapla.v4.language") === "bn";
    } catch {
      this.bn = false;
    }

    el("menu").innerHTML = `
      <div class="v4menu">
        <div class="v4studio">PROJECT SHAPLA • V4</div>
        <h1>BANGLADESH</h1>
        <h2>ULTIMATE HIGHWAY BUS SIMULATOR</h2>
        <div class="v4choices">
          <label><span id="v4RouteText"></span><select id="v4route"></select></label>
          <label><span id="v4FleetText"></span><select id="v4fleet"></select></label>
        </div>
        <div id="v4spec"></div>
        <div class="v4modes">
          <button id="v4service" class="primary"></button>
          <button id="v4drive"></button>
          <button id="v4race"></button>
          <button id="v4language"></button>
        </div>
        <small id="v4description"></small>
      </div>
    `;

    this.route = el("v4route") as HTMLSelectElement;
    this.fleet = el("v4fleet") as HTMLSelectElement;

    const panel = document.createElement("div");
    panel.id = "v4info";
    panel.innerHTML = `<strong id="v4money"></strong><div id="v4passengers"></div><div id="v4next"></div><div id="v4health"></div><div id="v4limit"></div>`;
    el("hud").appendChild(panel);

    const extra = document.createElement("div");
    extra.id = "v4extras";
    extra.innerHTML = `<button id="v4left">◀</button><button id="v4right">▶</button><button id="v4hazard">△</button><button id="v4light"></button><button id="v4time"></button>`;
    el("hud").appendChild(extra);

    const door = document.createElement("button");
    door.id = "v4door";
    door.hidden = false;
    door.textContent = "🚪 DOOR";
    el("hud").appendChild(door);

    const refuel = document.createElement("button");
    refuel.id = "v4fuel";
    refuel.hidden = true;
    refuel.textContent = "⛽ REFUEL";
    el("hud").appendChild(refuel);

    const toast = document.createElement("div");
    toast.id = "v4toast";
    toast.hidden = true;
    el("hud").appendChild(toast);

    const hornBtn = document.createElement("button");
    hornBtn.id = "v4horn";
    hornBtn.textContent = "💡 LIGHT";
    el("hud").appendChild(hornBtn);

    const repBtn = document.createElement("button");
    repBtn.id = "v4reportBtn";
    repBtn.textContent = "📊 REPORT";
    el("hud").appendChild(repBtn);

    const repModal = document.createElement("div");
    repModal.id = "v4reportModal";
    repModal.hidden = true;
    repModal.innerHTML = `
      <div class="dl-card">
        <div class="dl-head">
          <strong>TRIP REPORT CARD</strong>
          <span style="font-size:11px;color:#46e39c;font-weight:800;">LIVE</span>
        </div>
        <div class="dl-row"><span>Balance</span><strong id="rpCash">৳25,000</strong></div>
        <div class="dl-row"><span>Tolls Paid</span><strong id="rpTolls" style="color:#efc36b;">৳0</strong></div>
        <div class="dl-row"><span>Total Fines</span><strong id="rpFines" style="color:#ff6259;">৳0</strong></div>
        <div class="dl-row"><span>Speed Bumps</span><strong id="rpBumps">0</strong></div>
        <button class="dl-close" id="rpCloseBtn">CLOSE</button>
      </div>
    `;
    document.body.appendChild(repModal);
    repBtn.onclick = () => { repModal.hidden = false; };
    el("rpCloseBtn").onclick = () => { repModal.hidden = true; };

    const logo = document.createElement("div");
    logo.id = "zihadLogo";
    logo.innerHTML = `<span class="zdot"></span><span>MADE BY ZIHAD</span>`;
    document.body.appendChild(logo);

    const blood = document.createElement("div");
    blood.id = "v4bloodFlash";
    document.body.appendChild(blood);

    const licBtn = document.createElement("button");
    licBtn.id = "v4licenseBtn";
    licBtn.textContent = "🪪 LICENSE";
    licBtn.style.display = "none";
    el("hud").appendChild(licBtn);

    const licModal = document.createElement("div");
    licModal.id = "v4licenseModal";
    licModal.hidden = true;
    licModal.innerHTML = `
      <div class="dl-card">
        <div class="dl-head">
          <strong>BRTA DRIVING LICENSE</strong>
          <span style="font-size:11px;color:#46e39c;font-weight:800;">ACTIVE</span>
        </div>
        <div class="dl-row"><span>Name</span><strong>Md. Abu Sayeem (Zihad)</strong></div>
        <div class="dl-row"><span>License No</span><strong>BD-DHA-262-ZHD</strong></div>
        <div class="dl-row"><span>Class</span><strong>HEAVY PSV (BUS)</strong></div>
        <div class="dl-row"><span>Issued</span><strong>2026 · Dhaka</strong></div>
        <div class="dl-row"><span>Points Left</span><strong id="dlPoints" style="color:#46e39c;">12 / 12</strong></div>
        <div class="dl-row"><span>Status</span><strong id="dlStatus" style="color:#46e39c;">GOOD STANDING</strong></div>
        <button class="dl-close" id="dlCloseBtn">CLOSE</button>
      </div>
    `;
    document.body.appendChild(licModal);
    licBtn.onclick = () => { licModal.hidden = false; };
    el("dlCloseBtn").onclick = () => { licModal.hidden = true; };


    const dial = document.createElement("div");
    dial.id = "v4dial";
    dial.innerHTML = `
      <svg viewBox="0 0 180 180" class="v4gauge">
        <circle cx="90" cy="90" r="82" fill="#06161ce8" stroke="#31585e" stroke-width="4"/>
        <path d="M 32 130 A 68 68 0 1 1 148 130" fill="none" stroke="#1f3b40" stroke-width="10" stroke-linecap="round"/>
        <path id="v4arc" d="M 32 130 A 68 68 0 1 1 148 130" fill="none" stroke="#46e39c" stroke-width="10" stroke-linecap="round" stroke-dasharray="308" stroke-dashoffset="308"/>
        <g id="v4ticks"></g>
        <g id="v4needle" transform="rotate(-126 90 90)">
          <polygon points="90,26 86.5,94 93.5,94" fill="#ff3b30"/>
        </g>
        <circle cx="90" cy="90" r="8" fill="#d9e4e2" stroke="#13252a" stroke-width="3"/>
        <text x="90" y="128" text-anchor="middle" fill="#ffffff" font-size="28" font-weight="900" font-family="system-ui, sans-serif" id="v4digSpeed">0</text>
        <text x="90" y="143" text-anchor="middle" fill="#9bc2b8" font-size="9" font-weight="700" letter-spacing="1.5">KM/H</text>
        <text x="90" y="160" text-anchor="middle" fill="#efc36b" font-size="13" font-weight="800" id="v4digGear">P</text>
      </svg>
    `;
    el("hud").appendChild(dial);

    const ticks = el("v4ticks");
    for (let kmh = 0; kmh <= 140; kmh += 10) {
      const deg = -126 + (kmh / 140) * 252;
      const rad = ((deg - 90) * Math.PI) / 180;
      const major = kmh % 20 === 0;
      const r1 = major ? 58 : 63;
      const r2 = 72;
      const x1 = 90 + Math.cos(rad) * r1;
      const y1 = 90 + Math.sin(rad) * r1;
      const x2 = 90 + Math.cos(rad) * r2;
      const y2 = 90 + Math.sin(rad) * r2;
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x1.toFixed(1));
      line.setAttribute("y1", y1.toFixed(1));
      line.setAttribute("x2", x2.toFixed(1));
      line.setAttribute("y2", y2.toFixed(1));
      line.setAttribute("stroke", kmh >= 100 ? "#ff6259" : "#dceae6");
      line.setAttribute("stroke-width", major ? "2.6" : "1.4");
      ticks.appendChild(line);
      if (major) {
        const tx = 90 + Math.cos(rad) * 46;
        const ty = 90 + Math.sin(rad) * 46 + 3;
        const label = document.createElementNS("http://www.w3.org/2000/svg", "text");
        label.setAttribute("x", tx.toFixed(1));
        label.setAttribute("y", ty.toFixed(1));
        label.setAttribute("text-anchor", "middle");
        label.setAttribute("fill", kmh >= 100 ? "#ff837a" : "#cfe0dc");
        label.setAttribute("font-size", "9.5");
        label.setAttribute("font-weight", "800");
        label.textContent = String(kmh);
        ticks.appendChild(label);
      }
    }


    const result = document.createElement("section");
    result.className = "overlay";
    result.id = "v4result";
    result.hidden = true;
    result.innerHTML = `<div class="v4card"><div class="v4studio">PADMA HORIZON</div><h2 id="v4resultTitle"></h2><div id="v4resultRows"></div><button id="v4again" class="primary"></button><button id="v4home"></button></div>`;
    document.body.appendChild(result);

    this.translate();
    el("v4language").onclick = () => {
      this.bn = !this.bn;
      try {
        localStorage.setItem("shapla.v4.language", this.bn ? "bn" : "en");
      } catch {
        // Optional preference storage.
      }
      this.translate();
    };
    this.fleet.addEventListener("change", () => this.spec());
    this.route.addEventListener("change", () => this.spec());
  }

  t(en: string, bn: string): string {
    return this.bn ? bn : en;
  }

  private translate(): void {
    document.documentElement.lang = this.bn ? "bn" : "en";
    const route = this.route.value || "0";
    const coach = this.fleet.value || "0";
    this.route.replaceChildren();
    this.fleet.replaceChildren();
    ROUTES.forEach((item, i) => this.route.add(new Option(this.bn ? item.bn : item.en, String(i))));
    COACHES.forEach((item, i) => this.fleet.add(new Option(this.bn ? item.bn : item.en, String(i))));
    this.route.value = route;
    this.fleet.value = coach;

    const labels: Record<string, [string, string]> = {
      v4RouteText: ["ROUTE", "রুট নির্বাচন"],
      v4FleetText: ["COACH", "বাস নির্বাচন"],
      v4service: ["PASSENGER SERVICE", "যাত্রী পরিবহন"],
      v4drive: ["FREE DRIVE", "ফ্রি ড্রাইভ"],
      v4race: ["RACE", "রেস"],
      v4language: ["বাংলা", "English"],
      v4door: ["DOOR", "দরজা"],
      v4light: ["LIGHT", "বাতি"],
      v4time: ["TIME", "সময়"],
      v4again: ["RESTART", "আবার শুরু"],
      v4home: ["MAIN MENU", "মূল মেনু"],
      gas: ["GAS", "গতি"],
      brake: ["BRAKE", "ব্রেক"],
      horn: ["HORN", "হর্ন"],
      camera: ["CAM", "ক্যামেরা"],
      reset: ["RESET", "রিসেট"],
      pause: ["PAUSE", "বিরতি"],
      pauseTitle: ["PAUSED", "বিরতি"],
      resume: ["RESUME", "চালিয়ে যান"],
      quit: ["MAIN MENU", "মূল মেনু"],
      rotateText: ["Rotate your phone to landscape", "ফোনটি আড়াআড়ি করুন"],
      v4description: ["REGIONAL JOURNEYS • COMPRESSED SIMULATION ROUTES", "বাংলাদেশের আঞ্চলিক যাত্রা • সিমুলেশন রুট"],
    };
    for (const [id, values] of Object.entries(labels)) {
      el(id).textContent = this.t(values[0], values[1]);
    }
    this.spec();
  }

  private spec(): void {
    const coach = COACHES[Number(this.fleet.value)];
    const route = ROUTES[Number(this.route.value)];
    el("v4spec").textContent = `${coach.length} m · ${coach.axleCount} ${this.t("AXLES", "এক্সেল")} · ${coach.maxSpeed} km/h · ${route.realLengthKm} km`;
  }

  toast(en: string, bn: string, positive = false): void {
    const toast = el("v4toast");
    toast.textContent = this.t(en, bn);
    toast.classList.toggle("good", positive);
    toast.hidden = false;
    this.toastTime = 2.4;
  }

  show(state: "menu" | "drive" | "pause" | "result"): void {
    el("menu").hidden = state !== "menu";
    el("hud").hidden = state !== "drive";
    el("pauseMenu").hidden = state !== "pause";
    el("v4result").hidden = state !== "result";
  }

  update(dt: number, bus: Vehicle, economy: Economy, mode: string, rank: number, score: number, indicator: number, blink: boolean, timeMode: number, light: boolean): void {
    const speed = Math.round(Math.abs(bus.speed) * 3.6);
    const profile = bus.road.profile(bus.s);
    el("speed").textContent = String(speed);
    const clampedSpeed = Math.min(140, Math.max(0, speed));
    const needleDeg = -126 + (clampedSpeed / 140) * 252;
    el("v4needle").setAttribute("transform", `rotate(${needleDeg.toFixed(1)} 90 90)`);
    el("v4digSpeed").textContent = String(speed);
    el("v4digGear").textContent = bus.gear === "D" ? `D${bus.automaticGear}` : bus.gear;
    const arc = el("v4arc");
    const offset = 308 - (clampedSpeed / 140) * 308;
    arc.setAttribute("stroke-dashoffset", offset.toFixed(1));
    arc.setAttribute("stroke", speed > profile.speed + 4 ? "#ff4d42" : speed >= 80 ? "#efc36b" : "#46e39c");
    el("gear").textContent = bus.gear === "D" ? `D${bus.automaticGear}` : bus.gear;
    el("rpm").textContent = `${Math.round(bus.rpm)} RPM`;
    el("fuel").textContent = `${bus.fuel.toFixed(1)} L`;
    el("v4money").textContent = mode === "race" ? `${this.t("POS", "অবস্থান")} ${rank}/4` : `৳${economy.cash.toLocaleString("en-US")}`;
    el("v4passengers").textContent = mode === "race" ? `${this.t("POINTS", "স্কোর")} ${score}` : mode === "service" ? `${this.t("PAX", "যাত্রী")} ${economy.passengers}/${economy.capacity}` : this.t("FREE DRIVE", "ফ্রি ড্রাইভ");

    const stop = economy.route.stops[economy.next];
    const destination = economy.route.stops[economy.route.stops.length - 1];
    const next = mode === "service" ? stop : destination;
    const scale = economy.route.realLengthKm / (economy.route.length / 1000);
    const remaining = next ? Math.abs(next.s - bus.s) * scale : 0;
    el("v4next").textContent = next ? `${this.bn ? next.bn : next.en} · ${remaining >= 1000 ? `${(remaining / 1000).toFixed(1)} km` : `${Math.round(remaining)} m`}` : this.t("ARRIVED", "পৌঁছেছেন");
    el("v4health").textContent = `${Math.ceil(bus.health)} HP · ${profile.lanes} ${this.t("LANES", "লেন")}`;
    el("v4limit").textContent = `${profile.speed} km/h · ${this.t("FINES", "জরিমানা")} ৳${economy.fines}`;
    el("v4limit").style.color = speed > profile.speed + 4 ? "#ff8368" : "#a6c9be";

    const door = el("v4door");
    door.hidden = mode !== "service" || !stop || economy.complete || (Math.abs(stop.s - bus.s) > 42 && economy.doors <= 0);
    const ready = stop && Math.abs(stop.s - bus.s) < 14 && Math.abs(bus.u - bus.road.bayU(stop.s)) < 1.85 && Math.abs(bus.speed) < 1.5;
    door.classList.toggle("ready", Boolean(ready));
    door.textContent = economy.doors > 0 ? this.t("OPEN", "খোলা") : ready ? this.t("DOOR", "দরজা") : this.t("STOP", "থামুন");

    let status = [this.t("DAY", "দিন"), this.t("EVENING", "সন্ধ্যা"), this.t("NIGHT", "রাত")][timeMode];
    if (bus.gear === "P") status = this.t("SELECT D", "D নির্বাচন করুন");
    if (economy.doors > 0) status = this.t("BOARDING", "যাত্রী উঠছে");
    if (bus.stall > 0) status = this.t("ENGINE STALL", "ইঞ্জিন বন্ধ");
    el("roadStatus").textContent = status;

    for (const [id, side] of [["v4left", 1], ["v4right", -1]] as const) {
      el(id).classList.toggle("lit", blink && (indicator === side || indicator === 2));
    }
    el("v4light").classList.toggle("lit", light);
    el("v4hazard").classList.toggle("lit", indicator === 2 && blink);
    document.querySelectorAll<HTMLButtonElement>("[data-gear]").forEach(button => {
      button.classList.toggle("selected", button.dataset.gear === bus.gear);
    });

    this.toastTime -= dt;
    if (this.toastTime <= 0) el("v4toast").hidden = true;
  }

  result(economy: Economy, accident: boolean, mode: string, rank: number, score: number): void {
    this.show("result");
    el("v4resultTitle").textContent = accident ? this.t("ACCIDENT", "দুর্ঘটনা") : this.t("TRIP COMPLETE", "যাত্রা সম্পন্ন");
    const rows = el("v4resultRows");
    rows.replaceChildren();
    const values: [string, string][] =
      mode === "race"
        ? [[this.t("Position", "অবস্থান"), `${rank}/4`], [this.t("Score", "স্কোর"), String(score)]]
        : [
            [this.t("Passengers", "মোট যাত্রী"), String(economy.carried)],
            [this.t("Dropped", "নামানো হয়েছে"), String(economy.dropped)],
            [this.t("Fare income", "মোট ভাড়া"), `৳${economy.income}`],
            [this.t("Fines", "জরিমানা"), `−৳${economy.fines}`],
            [this.t("NET PROFIT", "নিট লাভ"), `৳${economy.profit}`],
            [this.t("Balance", "বর্তমান টাকা"), `৳${economy.cash}`],
          ];
    for (const [title, value] of values) {
      const row = document.createElement("div");
      const text = document.createElement("span");
      const amount = document.createElement("strong");
      text.textContent = title;
      amount.textContent = value;
      row.append(text, amount);
      rows.appendChild(row);
    }
  }
}
