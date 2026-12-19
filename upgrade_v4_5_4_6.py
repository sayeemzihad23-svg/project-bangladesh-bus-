#!/usr/bin/env python3
"""
PROJECT SHAPLA V4.5 + V4.6 COMBINED PATCH
(Applies cleanly on top of V4.3)
- 3D Toll Plaza gates (৳150 auto-toll & receipt)
- 3D Speed Breakers (shake, scream & overspeed fine)
- Hydraulic Air Horn button + dual-tone audio
- 3D Road Rage / Fight scenes on roadside
- Bangladesh road drama (CNG/cow hazards, fare disputes, hawkers, jams)
- Live Trip Report Card modal
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 1. Routes.ts — add Speed Breaker, Toll Plaza & Road Fight helpers
routes_path = ROOT / "src/v4/Routes.ts"
routes_txt = routes_path.read_text(encoding="utf-8")
add_helpers = ""
if "isSpeedBreaker" not in routes_txt:
    add_helpers += r'''
export function isSpeedBreaker(s: number, routeLength: number): boolean {
  if (s < 500 || s > routeLength - 400) return false;
  return Math.abs(((s - 900) % 1400 + 1400) % 1400) < 10;
}
'''
if "isTollPlaza" not in routes_txt:
    add_helpers += r'''
export function isTollPlaza(s: number, routeLength: number): boolean {
  if (s < 2000 || s > routeLength - 1500) return false;
  return Math.abs(((s - 4000) % 6500 + 6500) % 6500) < 22;
}
'''
if "isRoadFight" not in routes_txt:
    add_helpers += r'''
export function isRoadFight(s: number, routeLength: number): boolean {
  if (s < 1000 || s > routeLength - 600) return false;
  return Math.abs(((s - 2600) % 4200 + 4200) % 4200) < 22;
}
'''
if add_helpers:
    routes_path.write_text(routes_txt + add_helpers, encoding="utf-8")
    print("PATCHED: src/v4/Routes.ts")

# 2. Audio.ts — add dual-tone Hydraulic Air Horn
audio_path = ROOT / "src/v4/Audio.ts"
audio_txt = audio_path.read_text(encoding="utf-8")
if "airHorn()" not in audio_txt:
    audio_txt = audio_txt.replace(
        "  mute(value: boolean): void {",
        r'''  airHorn(): void {
    const ctx = this.context;
    if (!ctx || !this.master) return;
    const now = ctx.currentTime;
    [220, 277.18].forEach((freq) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.linearRampToValueAtTime(0.11, now + 0.05);
      gain.gain.setValueAtTime(0.11, now + 0.42);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.55);
      osc.connect(gain);
      gain.connect(this.master!);
      osc.start(now);
      osc.stop(now + 0.58);
    });
  }

  mute(value: boolean): void {'''
    )
    audio_path.write_text(audio_txt, encoding="utf-8")
    print("PATCHED: src/v4/Audio.ts")

# 3. UI.ts — add Air Horn button & Trip Report button/modal
ui_path = ROOT / "src/v4/UI.ts"
ui_txt = ui_path.read_text(encoding="utf-8")
if "v4horn" not in ui_txt:
    ui_txt = ui_txt.replace(
        '    el("hud").appendChild(toast);',
        r'''    el("hud").appendChild(toast);

    const hornBtn = document.createElement("button");
    hornBtn.id = "v4horn";
    hornBtn.textContent = "📢 HORN";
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
    el("rpCloseBtn").onclick = () => { repModal.hidden = true; };'''
    )
    ui_path.write_text(ui_txt, encoding="utf-8")
    print("PATCHED: src/v4/UI.ts")

# 4. v4.css — styles for Horn & Report buttons
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")
if "#v4horn" not in css_txt:
    css_txt += r'''
#v4horn { position: absolute; right: max(17px, env(safe-area-inset-right)); bottom: calc(clamp(100px, 33vh, 180px) + 124px); min-width: 96px; background: #1d4ed8; color: #fff; border: 1.5px solid #93c5fd; border-radius: 8px; padding: 7px 11px; font-weight: 800; pointer-events: auto; z-index: 12; }
#v4reportBtn { position: absolute; left: max(14px, env(safe-area-inset-left)); top: max(98px, env(safe-area-inset-top)); background: #0d2b31e0; border: 1.5px solid #46e39c; color: #e6fffa; border-radius: 7px; padding: 6px 10px; font: 800 11px/1 system-ui, sans-serif; letter-spacing: 0.6px; pointer-events: auto; z-index: 12; }
#v4reportModal { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; background: rgba(2,10,14,0.72); z-index: 60; padding: 16px; }
#v4reportModal[hidden] { display: none; }
'''
    css_path.write_text(css_txt, encoding="utf-8")
    print("PATCHED: src/v4/v4.css")

# 5. World.ts — 3D Toll Plaza, Speed Breakers & Road Fight scenes
world_path = ROOT / "src/v4/World.ts"
world_txt = world_path.read_text(encoding="utf-8")
if "TOLL PLAZA" not in world_txt:
    world_txt = world_txt.replace(
        '    if (index > 0 && index % 22 === 9) {',
        r'''    // 3D Toll Plaza every ~6500m
    if (start >= 2000 && end <= road.route.length - 1500 && Math.floor(start / 6500) !== Math.floor((start - SIZE) / 6500)) {
      const ts = Math.floor(start / 6500) * 6500 + 4000;
      const tw = road.profile(ts).rightEdge * 2.1;
      box(ts, 0, 6.2, tw + 2, 1.2, 4.2, 0x0f766e, true);
      box(ts, -tw * 0.45, 3.1, 1.1, 6.2, 1.8, 0xe2e8f0, true);
      box(ts, tw * 0.45, 3.1, 1.1, 6.2, 1.8, 0xe2e8f0, true);
      sign(ts - 2.2, 0, 6.3, 8.5, 1.7, "TOLL PLAZA", "টোল প্লাজা • ৳১৫০", "#065f46");
    }
    // 3D Speed Breaker every ~1400m
    if (start >= 500 && end <= road.route.length - 400 && Math.floor(start / 1400) !== Math.floor((start - SIZE) / 1400)) {
      const sb = Math.floor(start / 1400) * 1400 + 900;
      const w = road.profile(sb).rightEdge * 1.9;
      box(sb, 0, 0.14, w, 0.24, 1.3, 0xfacc15, true);
      box(sb - 0.35, 0, 0.15, w * 0.45, 0.24, 0.45, 0x111827, true);
      sign(sb - 18, road.profile(sb).leftEdge + 1.8, 2.8, 3.6, 1.1, "SPEED BREAKER", "ধীরে চালান", "#ca8a04");
    }
    // 3D Roadside Fight / Road Rage scene every ~4200m
    if (start >= 1000 && end <= road.route.length - 600 && Math.floor(start / 4200) !== Math.floor((start - SIZE) / 4200)) {
      const fs = Math.floor(start / 4200) * 4200 + 2600;
      const fu = road.profile(fs).rightEdge - 1.6;
      box(fs, fu - 0.55, 0.9, 0.45, 0.95, 0.35, 0xdc2626, true);
      box(fs, fu - 0.55, 1.55, 0.32, 0.32, 0.32, 0xc68642, true);
      box(fs, fu + 0.55, 0.9, 0.45, 0.95, 0.35, 0xeab308, true);
      box(fs, fu + 0.55, 1.55, 0.32, 0.32, 0.32, 0xb57a46, true);
      box(fs - 2.6, fu, 0.65, 1.1, 1.15, 1.8, 0x15803d, true);
      sign(fs - 14, fu - 0.8, 3.0, 4.8, 1.2, "ROAD FIGHT!", "রাস্তায় মারামারি • হর্ন দিন", "#dc2626");
    }

    if (index > 0 && index % 22 === 9) {'''
    )
    world_path.write_text(world_txt, encoding="utf-8")
    print("PATCHED: src/v4/World.ts")

# 6. Simulation.ts — wire Toll Plaza, Speed Breakers, Road Fights, Air Horn, Events & Trip Report
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")
if "lastTollS" not in sim_txt:
    sim_txt = sim_txt.replace(
        'from "./Routes";',
        'from "./Routes";\nimport { isSpeedBreaker, isTollPlaza, isRoadFight } from "./Routes";'
    )
    sim_txt = sim_txt.replace(
        '  private redSignal = false;',
        '  private redSignal = false;\n  private lastTollS = -9999;\n  private lastBreakerS = -9999;\n  private lastFightS = -9999;\n  private totalTolls = 0;\n  private totalFines = 0;\n  private totalBumps = 0;\n  private eventTimer = 0;\n  private dramaTimer = 0;'
    )
    sim_txt = sim_txt.replace(
        '    el("v4door").onclick = () => this.openDoor();',
        '    el("v4door").onclick = () => this.openDoor();\n    el("v4horn").onclick = () => this.sound.airHorn();'
    )
    sim_txt = sim_txt.replace(
        '    this.economy.cash -= fine;',
        '    this.economy.cash -= fine;\n    this.totalFines += fine;'
    )
    sim_txt = sim_txt.replace(
        '        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);',
        r'''        if (isTollPlaza(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastTollS) > 400) {
          this.lastTollS = this.bus.s;
          this.economy.cash -= 150;
          this.totalTolls += 150;
          this.saveBalance();
          this.ui.toast("TOLL PAID: −৳150", "টোল পরিশোধিত: −৳১৫০", true);
        }
        if (isSpeedBreaker(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastBreakerS) > 120) {
          this.lastBreakerS = this.bus.s;
          this.totalBumps += 1;
          if (Math.abs(this.bus.speed) * 3.6 > 38) {
            this.bus.damage(8);
            this.sound.scream();
            this.penalize(0, 300, "BUMP TOO FAST! −৳300", "স্পিডব্রেকারে জোরে ঝাঁকুনি! −৳৩০০");
          } else {
            this.ui.toast("SMOOTH BUMP", "ধীরে পার হয়েছেন — ভালো ড্রাইভিং", true);
          }
        }
        if (isRoadFight(this.bus.s, this.road.route.length) && Math.abs(this.bus.s - this.lastFightS) > 250) {
          this.lastFightS = this.bus.s;
          this.sound.scream();
          if (Math.abs(this.bus.speed) * 3.6 > 45) {
            this.penalize(1, 800, "FIGHT ZONE: TOO FAST! −৳800", "মারামারির মাঝে জোরে চালিয়েছেন! −৳৮০০");
          } else {
            this.ui.toast("ROAD RAGE: Drivers fighting over overtaking!", "ওভারটেক নিয়ে রাস্তায় মারামারি চলছে! সাবধানে যান");
          }
        }
        this.eventTimer += 0.1;
        if (this.eventTimer > 45) {
          this.eventTimer = 0;
          const events = [
            ["TRAFFIC JAM AHEAD", "সামনে হালকা জ্যাম — ধীরে চালান"],
            ["SLIPPERY ROAD (RAIN)", "বৃষ্টির কারণে রাস্তা পিচ্ছিল"],
            ["FOGGY HIGHWAY", "সামনে কুয়াশা — হেডলাইট অন করুন"]
          ];
          const ev = events[Math.floor(Math.random() * events.length)];
          this.ui.toast(ev[0], ev[1], true);
        }
        this.dramaTimer += 0.1;
        if (this.dramaTimer > 32) {
          this.dramaTimer = 0;
          const bdDrama = [
            ["CNG CUTTING IN!", "হঠাৎ সামনে ব্যাটারি রিকশা/সিএনজি ঢুকে পড়েছে!"],
            ["PASSENGER: 'Fare is too high!'", "যাত্রী: 'মামা ভাড়া বেশি চাইছো কেন?'"],
            ["HAWKER: 'Jhalmuri! Cold Water!'", "হকার: 'ঝালমুড়ি, ঠান্ডা পানি, চা লাগবে?'"],
            ["COW ON HIGHWAY!", "সাবধান! রাস্তায় গরু পার হচ্ছে"],
            ["ROAD BLOCKADE AHEAD", "সামনে অবরোধ / জ্যাম — হর্ন বাজান"],
            ["HELPER: 'Ostad, clear ahead!'", "হেল্পার: 'ওস্তাদ ডানে চাপান, রাস্তা ক্লিয়ার!'"]
          ];
          const d = bdDrama[Math.floor(Math.random() * bdDrama.length)];
          this.ui.toast(d[0], d[1]);
        }
        const rpCash = document.getElementById("rpCash");
        const rpTolls = document.getElementById("rpTolls");
        const rpFines = document.getElementById("rpFines");
        const rpBumps = document.getElementById("rpBumps");
        if (rpCash) rpCash.textContent = `৳${this.economy.cash.toLocaleString()}`;
        if (rpTolls) rpTolls.textContent = `৳${this.totalTolls.toLocaleString()}`;
        if (rpFines) rpFines.textContent = `৳${this.totalFines.toLocaleString()}`;
        if (rpBumps) rpBumps.textContent = String(this.totalBumps);
        this.ui.update(this.hudTimer, this.bus, this.economy, this.mode, this.racePosition, this.raceScore, this.indicator, this.blink, this.world.mode, this.light);'''
    )
    sim_path.write_text(sim_txt, encoding="utf-8")
    print("PATCHED: src/v4/Simulation.ts")

print("\nV4.5 + V4.6 COMBINED PATCH COMPLETE! Run: npm run build && git push")
