#!/usr/bin/env python3
"""
PROJECT SHAPLA V4.3 PATCH
1. 2.5x longer realistic highway routes (stops scaled proportionally)
2. 3D Traffic Police checkpoints with live RED/GREEN signal logic & fines
3. Roadside Pedestrians with red blood splash effect & heavy penalty on impact
4. Driving License modal/badge (Zihad, Heavy PSV, 12-point demerit system)
5. "Made by Zihad" logo badge on Menu & HUD
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def patch(rel, content):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content.strip() + "\n", encoding="utf-8")
    print("PATCHED:", rel)

# 1. Routes.ts — 2.5x longer driving distance + Traffic Police checkpoint helper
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

// Scale factor 2.5x for longer, more realistic driving sessions
const DIST_SCALE = 2.5;

function route(id: string, en: string, bn: string, region: Region, length: number, realLengthKm: number, seed: number, stops: StopInput[]): Route {
  return {
    id,
    en,
    bn,
    region,
    length: Math.round(length * DIST_SCALE),
    realLengthKm,
    seed,
    stops: stops.map(([name, bangla, s, realKm, waiting, fare]) => ({
      en: name,
      bn: bangla,
      s: s <= 60 ? s : Math.round(s * DIST_SCALE),
      realKm,
      waiting,
      fare,
    })),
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
  return Math.abs(((s - 1500) % 3600 + 3600) % 3600) < 35;
}

export function isPoliceCheckpoint(s: number, routeLength: number): boolean {
  if (s < 900 || s > routeLength - 600) return false;
  return Math.abs(((s - 2100) % 3200 + 3200) % 3200) < 18;
}
''')

# 2. CSS for Made by Zihad logo, Driving License Card & Blood screen flash
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")
if "#zihadLogo" not in css_txt:
    css_txt += r'''
#zihadLogo {
  position: fixed;
  top: max(10px, env(safe-area-inset-top));
  right: max(14px, env(safe-area-inset-right));
  z-index: 40;
  display: flex;
  align-items: center;
  gap: 6px;
  background: linear-gradient(135deg, #062129e8, #0f3d32e8);
  border: 1.5px solid #efc36b;
  color: #f6e7c1;
  padding: 5px 11px;
  border-radius: 999px;
  font: 900 11px/1 system-ui, sans-serif;
  letter-spacing: 0.9px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.45);
  pointer-events: none;
}
#zihadLogo span.zdot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #46e39c;
  box-shadow: 0 0 8px #46e39c;
}
#v4licenseBtn {
  position: absolute;
  left: max(14px, env(safe-area-inset-left));
  top: max(64px, env(safe-area-inset-top));
  background: #0d2b31e0;
  border: 1.5px solid #63b3ed;
  color: #e6f4ff;
  border-radius: 7px;
  padding: 6px 10px;
  font: 800 11px/1 system-ui, sans-serif;
  letter-spacing: 0.6px;
  pointer-events: auto;
  z-index: 12;
}
#v4licenseModal {
  position: fixed;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(2, 10, 14, 0.72);
  z-index: 60;
  padding: 16px;
}
#v4licenseModal[hidden] { display: none; }
.dl-card {
  width: min(360px, 94vw);
  background: linear-gradient(145deg, #0b2e26, #06181f);
  border: 2px solid #efc36b;
  border-radius: 14px;
  padding: 18px;
  color: #f4f7f5;
  font-family: system-ui, sans-serif;
  box-shadow: 0 18px 40px rgba(0,0,0,0.65);
}
.dl-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #2b544e;
  padding-bottom: 8px;
  margin-bottom: 12px;
}
.dl-head strong { color: #efc36b; font-size: 13px; letter-spacing: 1px; }
.dl-row { display: flex; justify-content: space-between; margin: 6px 0; font-size: 13px; }
.dl-row span:first-child { color: #9bc2b8; }
.dl-close {
  margin-top: 14px;
  width: 100%;
  padding: 9px;
  border: none;
  border-radius: 8px;
  background: #0f766e;
  color: #fff;
  font-weight: 800;
  cursor: pointer;
}
#v4bloodFlash {
  position: fixed;
  inset: 0;
  background: radial-gradient(circle, rgba(220,20,20,0.18) 25%, rgba(160,0,0,0.68) 100%);
  pointer-events: none;
  z-index: 50;
  opacity: 0;
  transition: opacity 0.25s ease;
}
'''
    css_path.write_text(css_txt, encoding="utf-8")
    print("PATCHED: src/v4/v4.css")

# 3. UI.ts — Made by Zihad logo, Driving License button/modal, Blood flash overlay
ui_path = ROOT / "src/v4/UI.ts"
ui_txt = ui_path.read_text(encoding="utf-8")
if "zihadLogo" not in ui_txt:
    inject_ui = r'''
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
'''
    ui_txt = ui_txt.replace(
        '    el("hud").appendChild(toast);',
        '    el("hud").appendChild(toast);\n' + inject_ui
    )
    ui_path.write_text(ui_txt, encoding="utf-8")
    print("PATCHED: src/v4/UI.ts")

# 4. World.ts — Spawn 3D Traffic Police (with signal lights) & Roadside Pedestrians
world_path = ROOT / "src/v4/World.ts"
world_txt = world_path.read_text(encoding="utf-8")
if "TRAFFIC POLICE" not in world_txt:
    world_txt = world_txt.replace(
        '    if (index > 0 && index % 22 === 9) {',
        r'''    // 3D Traffic Police checkpoint every ~3200m
    if (start >= 900 && end <= road.route.length - 600 && Math.floor(start / 3200) !== Math.floor((start - SIZE) / 3200)) {
      const ps = Math.floor(start / 3200) * 3200 + 2100;
      const pu = road.profile(ps).leftEdge + 2.2;
      box(ps, pu, 0.9, 0.55, 1.0, 0.4, 0x1e3a8a, true); // uniform torso
      box(ps, pu, 1.62, 0.35, 0.35, 0.35, 0xd4a373, true); // head
      box(ps, pu, 1.85, 0.4, 0.14, 0.4, 0x0f172a, true); // cap
      box(ps, pu - 0.55, 1.35, 0.25, 0.65, 0.25, 0xef4444, true); // red signal baton
      sign(ps - 8, pu + 1.2, 3.2, 4.4, 1.2, "TRAFFIC POLICE", "সিগন্যাল মেনে চলুন", "#b91c1c");
    }

    // Roadside pedestrians every ~600m
    if (start >= 400 && end <= road.route.length - 300) {
      const pedS = start + 180;
      const side = (index % 2 === 0 ? 1 : -1);
      const pedU = side * (road.profile(pedS).rightEdge - 1.1);
      box(pedS, pedU, 0.45, 0.32, 0.9, 0.26, 0x334155, true); // legs
      box(pedS, pedU, 1.15, 0.42, 0.65, 0.3, index % 3 === 0 ? 0xe11d48 : index % 3 === 1 ? 0x0284c7 : 0x16a34a, true); // shirt
      box(pedS, pedU, 1.62, 0.3, 0.3, 0.3, 0xc68642, true); // head
    }

    if (index > 0 && index % 22 === 9) {'''
    )
    world_path.write_text(world_txt, encoding="utf-8")
    print("PATCHED: src/v4/World.ts (traffic police + pedestrians)")

# 5. Simulation.ts — License points, Traffic Police signal fine, Pedestrian blood splash + fine
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")
if "licensePoints" not in sim_txt:
    sim_txt = sim_txt.replace(
        'import { ROUTES, isFillingStation } from "./Routes";',
        'import { ROUTES, isFillingStation, isPoliceCheckpoint } from "./Routes";'
    )
    sim_txt = sim_txt.replace(
        '  private blink = 0;',
        '  private blink = 0;\n  private licensePoints = 12;\n  private policeTimer = 0;\n  private lastPoliceS = -9999;\n  private lastPedS = -9999;\n  private redSignal = false;'
    )
    sim_txt = sim_txt.replace(
        '  private refuel(): void {',
        r'''  private penalize(points: number, fine: number, en: string, bn: string): void {
    this.licensePoints = Math.max(0, this.licensePoints - points);
    this.economy.cash -= fine;
    this.saveBalance();
    const ptEl = document.getElementById("dlPoints");
    const stEl = document.getElementById("dlStatus");
    if (ptEl) ptEl.textContent = `${this.licensePoints} / 12`;
    if (stEl) {
      stEl.textContent = this.licensePoints === 0 ? "SUSPENDED" : this.licensePoints < 6 ? "WARNING" : "GOOD STANDING";
      stEl.style.color = this.licensePoints === 0 ? "#ff4d42" : this.licensePoints < 6 ? "#efc36b" : "#46e39c";
    }
    this.ui.toast(en, bn);
  }

  private flashBlood(): void {
    const bf = document.getElementById("v4bloodFlash");
    if (!bf) return;
    bf.style.opacity = "1";
    window.setTimeout(() => { bf.style.opacity = "0"; }, 650);
  }

  private refuel(): void {'''
    )
    sim_txt = sim_txt.replace(
        '        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);',
        r'''        this.policeTimer += 0.1;
        this.redSignal = Math.floor(this.policeTimer / 7) % 2 === 0;
        if (isPoliceCheckpoint(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastPoliceS) > 200) {
          if (this.redSignal && Math.abs(this.bus.speed) > 6) {
            this.lastPoliceS = this.bus.s;
            this.sound.scream();
            this.penalize(2, 1500, "POLICE: RAN RED SIGNAL! −৳1500 (-2 PTS)", "পুলিশ সিগন্যাল অমান্য! −৳১৫০০ (-২ পয়েন্ট)");
          }
        }
        // Pedestrian roadside hit detection (blood splash + heavy fine)
        const edgeDist = Math.abs(this.bus.u) - (this.road.profile(this.bus.s).rightEdge - 2.1);
        if (edgeDist > 0 && Math.abs(this.bus.speed) > 4 && Math.abs(this.bus.s - this.lastPedS) > 120) {
          this.lastPedS = this.bus.s;
          this.flashBlood();
          this.sound.scream();
          this.penalize(3, 5000, "PEDESTRIAN HIT! −৳5000 (-3 PTS)", "পথচারী আহত/রক্তপাত! −৳৫০০০ (-৩ পয়েন্ট)");
        }
        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);'''
    )
    sim_path.write_text(sim_txt, encoding="utf-8")
    print("PATCHED: src/v4/Simulation.ts")

print("\nV4.3 UPDATE COMPLETE! Run: npm run build && npm run dev")

