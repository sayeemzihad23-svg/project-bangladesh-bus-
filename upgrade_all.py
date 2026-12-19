#!/usr/bin/env python3
"""
PROJECT SHAPLA V4.1 + V4.2 COMBINED PATCH
1. Real-scale highway km display (Dhaka -> Cumilla = 150 km, etc.)
2. 3D Filling stations every ~2400m with interactive REFUEL button (৳130/L)
3. Passenger scream/shout audio & instant fine toast on barrier/vehicle impact
4. Real car analog SVG speedometer dial (0–140 km/h) with rotating needle & digital speed/gear
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def patch(rel, content):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content.strip() + "\n", encoding="utf-8")
    print("PATCHED:", rel)

# 1. Routes with realLengthKm (Dhaka -> Cumilla = 150 km scaled)
patch("src/v4/Routes.ts", r'''
export type Region = "coast" | "north" | "tea" | "wetland" | "hills" | "lake";

export interface Stop {
  en: string;
  bn: string;
  s: number;
  realKm: number;
  waiting: number;
  fare: number;
}

export interface Route {
  id: string;
  en: string;
  bn: string;
  region: Region;
  length: number;
  realLengthKm: number;
  seed: number;
  stops: Stop[];
}

type StopInput = [string, string, number, number, number, number];

function route(id: string, en: string, bn: string, region: Region, length: number, realLengthKm: number, seed: number, stops: StopInput[]): Route {
  return {
    id, en, bn, region, length, realLengthKm, seed,
    stops: stops.map(([name, bangla, s, realKm, waiting, fare]) => ({ en: name, bn: bangla, s, realKm, waiting, fare })),
  };
}

export const ROUTES: Route[] = [
  route("cox", "Dhaka → Cox's Bazar", "ঢাকা → কক্সবাজার", "coast", 12000, 400, 51, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 36, 0],
    ["Cumilla", "কুমিল্লা", 4500, 150, 23, 300],
    ["Feni", "ফেনী", 6150, 205, 18, 220],
    ["Chattogram", "চট্টগ্রাম", 8550, 285, 28, 280],
    ["Cox's Bazar", "কক্সবাজার", 12060, 400, 0, 350],
  ]),
  route("rajshahi", "Dhaka → Rajshahi", "ঢাকা → রাজশাহী", "north", 9000, 250, 73, [
    ["Gabtoli", "গাবতলী", 60, 0, 34, 0],
    ["Tangail", "টাঙ্গাইল", 3200, 90, 16, 250],
    ["Sirajganj", "সিরাজগঞ্জ", 5100, 142, 20, 230],
    ["Natore", "নাটোর", 7300, 203, 15, 200],
    ["Rajshahi", "রাজশাহী", 9060, 250, 0, 170],
  ]),
  route("rangpur", "Dhaka → Rangpur", "ঢাকা → রংপুর", "north", 11000, 310, 103, [
    ["Gabtoli", "গাবতলী", 60, 0, 37, 0],
    ["Tangail", "টাঙ্গাইল", 3200, 90, 18, 250],
    ["Bogura", "বগুড়া", 7100, 200, 25, 380],
    ["Gobindaganj", "গোবিন্দগঞ্জ", 8900, 250, 12, 175],
    ["Rangpur", "রংপুর", 11060, 310, 0, 195],
  ]),
  route("sylhet", "Dhaka → Sylhet", "ঢাকা → সিলেট", "tea", 10000, 240, 131, [
    ["Mohakhali", "মহাখালী", 60, 0, 35, 0],
    ["Bhairab", "ভৈরব", 3400, 82, 16, 250],
    ["Shaistaganj", "শায়েস্তাগঞ্জ", 6500, 156, 23, 300],
    ["Sylhet", "সিলেট", 10060, 240, 0, 350],
  ]),
  route("sunamganj", "Dhaka → Sunamganj", "ঢাকা → সুনামগঞ্জ", "wetland", 9500, 305, 181, [
    ["Mohakhali", "মহাখালী", 60, 0, 38, 0],
    ["Bhairab", "ভৈরব", 2550, 82, 17, 230],
    ["Sylhet", "সিলেট", 7480, 240, 24, 450],
    ["Sunamganj", "সুনামগঞ্জ", 9560, 305, 0, 220],
  ]),
  route("khagrachari", "Dhaka → Khagrachari", "ঢাকা → খাগড়াছড়ি", "hills", 11000, 285, 199, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 35, 0],
    ["Cumilla", "কুমিল্লা", 5790, 150, 20, 300],
    ["Feni", "ফেনী", 7900, 205, 15, 220],
    ["Ramgarh", "রামগড়", 9650, 250, 17, 290],
    ["Khagrachari", "খাগড়াছড়ি", 11060, 285, 0, 260],
  ]),
  route("rangamati", "Dhaka → Rangamati", "ঢাকা → রাঙামাটি", "lake", 11500, 355, 227, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 36, 0],
    ["Cumilla", "কুমিল্লা", 4860, 150, 16, 300],
    ["Chattogram", "চট্টগ্রাম", 9230, 285, 25, 500],
    ["Rangamati", "রাঙামাটি", 11560, 355, 0, 330],
  ]),
  route("bandarban", "Dhaka → Bandarban", "ঢাকা → বান্দরবান", "hills", 12000, 375, 263, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 37, 0],
    ["Cumilla", "কুমিল্লা", 4800, 150, 18, 300],
    ["Chattogram", "চট্টগ্রাম", 9120, 285, 23, 500],
    ["Keranihat", "কেরানীহাট", 10700, 335, 15, 170],
    ["Bandarban", "বান্দরবান", 12060, 375, 0, 240],
  ]),
];

export function fare(route: Route, from: number, to: number): number {
  if (from < 0 || to <= from || to >= route.stops.length) return 0;
  let total = 0;
  for (let i = from + 1; i <= to; i++) total += route.stops[i].fare;
  return total;
}

export function isFillingStation(s: number, routeLength: number): boolean {
  if (s < 1200 || s > routeLength - 600) return false;
  return Math.abs(((s - 1500) % 2400 + 2400) % 2400) < 28;
}
''')

# 2. Audio patch: passenger scream/shout on barrier or vehicle impact
audio_path = ROOT / "src/v4/Audio.ts"
audio_txt = audio_path.read_text(encoding="utf-8")
if "scream()" not in audio_txt:
    audio_txt = audio_txt.replace(
        "  mute(value: boolean): void {",
        r'''  scream(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const now = ctx.currentTime;
    [520, 690, 880].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = idx % 2 === 0 ? "sawtooth" : "triangle";
      osc.frequency.setValueAtTime(freq, now);
      osc.frequency.exponentialRampToValueAtTime(freq * 1.45, now + 0.14);
      osc.frequency.exponentialRampToValueAtTime(freq * 0.65, now + 0.48);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.09, now + 0.06);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.52);
      osc.connect(gain);
      gain.connect(this.master!);
      osc.start(now + idx * 0.03);
      osc.stop(now + 0.56);
    });
    this.hiss();
  }

  mute(value: boolean): void {'''
    )
    audio_path.write_text(audio_txt, encoding="utf-8")
    print("PATCHED: src/v4/Audio.ts")

# 3. UI patch: real km, REFUEL button, and Analog SVG Speedometer
ui_path = ROOT / "src/v4/UI.ts"
ui_txt = ui_path.read_text(encoding="utf-8")

if "v4fuel" not in ui_txt:
    ui_txt = ui_txt.replace(
        '    door.id = "v4door";\n    door.hidden = true;\n    el("hud").appendChild(door);',
        '    door.id = "v4door";\n    door.hidden = true;\n    el("hud").appendChild(door);\n\n    const refuel = document.createElement("button");\n    refuel.id = "v4fuel";\n    refuel.hidden = true;\n    refuel.textContent = "⛽ REFUEL";\n    el("hud").appendChild(refuel);'
    )
    ui_txt = ui_txt.replace(
        "const remaining = next ? Math.abs(next.s - bus.s) : 0;",
        "const scale = economy.route.realLengthKm / (economy.route.length / 1000);\n    const remaining = next ? Math.abs(next.s - bus.s) * scale : 0;"
    )
    ui_txt = ui_txt.replace(
        '`${coach.length} m · ${coach.axleCount} ${this.t("AXLES", "এক্সেল")} · ${coach.maxSpeed} km/h · ${route.length / 1000} km`',
        '`${coach.length} m · ${coach.axleCount} ${this.t("AXLES", "এক্সেল")} · ${coach.maxSpeed} km/h · ${route.realLengthKm} km`'
    )

if "v4dial" not in ui_txt:
    dial_code = r'''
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
'''
    ui_txt = ui_txt.replace(
        '    el("hud").appendChild(toast);',
        '    el("hud").appendChild(toast);\n' + dial_code
    )
    ui_txt = ui_txt.replace(
        '    el("speed").textContent = String(speed);',
        r'''    el("speed").textContent = String(speed);
    const clampedSpeed = Math.min(140, Math.max(0, speed));
    const needleDeg = -126 + (clampedSpeed / 140) * 252;
    el("v4needle").setAttribute("transform", `rotate(${needleDeg.toFixed(1)} 90 90)`);
    el("v4digSpeed").textContent = String(speed);
    el("v4digGear").textContent = bus.gear === "D" ? `D${bus.automaticGear}` : bus.gear;
    const arc = el("v4arc");
    const offset = 308 - (clampedSpeed / 140) * 308;
    arc.setAttribute("stroke-dashoffset", offset.toFixed(1));
    arc.setAttribute("stroke", speed > profile.speed + 4 ? "#ff4d42" : speed >= 80 ? "#efc36b" : "#46e39c");'''
    )

ui_path.write_text(ui_txt, encoding="utf-8")
print("PATCHED: src/v4/UI.ts")

# 4. CSS patch for REFUEL button + Analog Speedometer Dial
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")
if "#v4fuel" not in css_txt:
    css_txt += "\n#v4fuel { position: absolute; right: max(17px, env(safe-area-inset-right)); bottom: calc(clamp(100px, 33vh, 180px) + 78px); min-width: 108px; background: #c27816; color: #fff; border: 2px solid #ffd570; border-radius: 8px; padding: 8px 12px; font-weight: 900; pointer-events: auto; }\n"
if "#v4dial" not in css_txt:
    css_txt += r'''
#v4dial {
  position: absolute;
  left: 50%;
  bottom: max(10px, env(safe-area-inset-bottom));
  transform: translateX(-50%);
  width: clamp(118px, 19vw, 168px);
  height: clamp(118px, 19vw, 168px);
  pointer-events: none;
  z-index: 6;
  filter: drop-shadow(0 6px 14px rgba(0, 0, 0, 0.55));
}
.v4gauge {
  width: 100%;
  height: 100%;
  display: block;
}
'''
css_path.write_text(css_txt, encoding="utf-8")
print("PATCHED: src/v4/v4.css")

# 5. World patch: 3D Filling Station canopy every ~2400m
world_path = ROOT / "src/v4/World.ts"
world_txt = world_path.read_text(encoding="utf-8")
if "FILLING STATION" not in world_txt:
    world_txt = world_txt.replace(
        '    if (index > 0 && index % 22 === 9) {',
        r'''    // Filling station canopy every ~2400m
    if (start >= 1200 && end <= road.route.length - 400 && Math.floor(start / 2400) !== Math.floor((start - SIZE) / 2400)) {
      const fs = Math.floor(start / 2400) * 2400 + 1500;
      const fu = road.profile(fs).leftEdge + 6.5;
      box(fs, fu, 0.15, 7.5, 0.3, 22, 0xb8bcb4, true);
      box(fs, fu, 5.2, 8.2, 0.65, 22, 0x0b6e4f, true);
      for (const offset of [-8, 8]) box(fs, fu, 2.6, 0.45, 5.2, 0.45, 0xe8ece8, true);
      for (const offset of [-4, 4]) box(fs, fu - 1.5, 1.0, 0.9, 1.8, 0.65, 0xd64538, true);
      sign(fs - 10, fu, 4.9, 6.2, 1.5, "FILLING STATION", "ফিলিং স্টেশন • তেল", "#c26a12");
    }

    if (index > 0 && index % 22 === 9) {'''
    )
    world_path.write_text(world_txt, encoding="utf-8")
    print("PATCHED: src/v4/World.ts")

# 6. Simulation patch: scream + shout toast on hit, refuel logic
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")
if "isFillingStation" not in sim_txt:
    sim_txt = sim_txt.replace(
        'import { ROUTES } from "./Routes";',
        'import { ROUTES, isFillingStation } from "./Routes";'
    )
    sim_txt = sim_txt.replace(
        '    el("v4door").onclick = () => this.openDoor();',
        '    el("v4door").onclick = () => this.openDoor();\n    el("v4fuel").onclick = () => this.refuel();'
    )
    sim_txt = sim_txt.replace(
        '      bus.damage(strongest);',
        '      bus.damage(strongest);\n      this.sound.scream();'
    )
    sim_txt = sim_txt.replace(
        '      this.ui.toast(fine > 0 ? `IMPACT • −৳${fine}` : "VEHICLE CONTACT", fine > 0 ? `সংঘর্ষ • জরিমানা ৳${fine}` : "গাড়ির সংঘর্ষ");',
        '      this.ui.toast(fine > 0 ? `PASSENGERS: "WATCH OUT!" • −৳${fine}` : `PASSENGERS: "CAREFUL!"`, fine > 0 ? `যাত্রীরা চিৎকার করছে: "আরে সাবধানে!" • −৳${fine}` : `যাত্রীরা: "আরে সাবধানে!"`);'
    )
    sim_txt = sim_txt.replace(
        '  private openDoor(): void {',
        r'''  private refuel(): void {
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

  private openDoor(): void {'''
    )
    sim_txt = sim_txt.replace(
        '        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);',
        '        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);\n        el("v4fuel").hidden = !(isFillingStation(this.bus.s, this.road.route.length) && Math.abs(this.bus.speed) < 4);'
    )
    sim_path.write_text(sim_txt, encoding="utf-8")
    print("PATCHED: src/v4/Simulation.ts")

print("\nALL UPDATES (V4.1 + V4.2) COMPLETE!")

