import * as THREE from "three";

export class V4Upgrades {
  private rainActive = false;
  private rainCanvas: HTMLCanvasElement;
  private rainCtx: CanvasRenderingContext2D;
  private drops: { x: number; y: number; len: number; sp: number }[] = [];
  private wiperEl: HTMLDivElement;
  private crackEl: HTMLDivElement;
  private dipperEl: HTMLDivElement;
  private wiperAngle = -35;
  private wiperDir = 1;
  private audioCtx: AudioContext | null = null;
  private skinIdx = 0;
  private busRoot: THREE.Object3D | null = null;

  private crashAudio: HTMLAudioElement | null = null;
  private idleAudio: HTMLAudioElement | null = null;
  private driveAudio: HTMLAudioElement | null = null;
  private audioUnlocked = false;
  private isDriving = false;

  private initCustomSounds() {
    try {
      this.crashAudio = new Audio("/sounds/crash.mp3");
      this.crashAudio.volume = 1.0;

      this.idleAudio = new Audio("/sounds/idle.mp3");
      this.idleAudio.loop = true;
      this.idleAudio.volume = 0.85;

      this.driveAudio = new Audio("/sounds/drive.mp3");
      this.driveAudio.loop = true;
      this.driveAudio.volume = 1.0;

      const unlock = () => {
        if (this.audioUnlocked) return;
        this.audioUnlocked = true;
        this.idleAudio?.play().catch(() => { this.audioUnlocked = false; });
      };
      window.addEventListener("pointerdown", unlock, { passive: true });
      window.addEventListener("keydown", unlock, { passive: true });
    } catch {}
  }

  playCrash() {
    try {
      if (!this.crashAudio) return;
      this.crashAudio.currentTime = 0;
      this.crashAudio.play().catch(() => {});
    } catch {}
  }

  setDrivingState(driving: boolean) {
    if (!this.audioUnlocked || this.isDriving === driving) return;
    this.isDriving = driving;
    if (driving) {
      this.idleAudio?.pause();
      this.driveAudio?.play().catch(() => {});
    } else {
      this.driveAudio?.pause();
      this.idleAudio?.play().catch(() => {});
    }
  }

  private engineAudio: HTMLAudioElement | null = null;
  private engineStarted = false;

  private readonly skins = [
    { name: "PADMA", color: 0x15803d, hex: "#22c55e" },
    { name: "HANIF", color: 0xdc2626, hex: "#ef4444" },
    { name: "ENA", color: 0x991b1b, hex: "#f43f5e" },
    { name: "GREEN", color: 0x059669, hex: "#10b981" },
    { name: "SHYAMOLI", color: 0x1d4ed8, hex: "#3b82f6" },
  ];

  constructor(busRoot?: THREE.Object3D) {
    this.busRoot = busRoot || null;
    document.getElementById("v4UpBar")?.remove();
    document.getElementById("v4CockpitFrame")?.remove();

    let rc = document.getElementById("v4RainCanvas") as HTMLCanvasElement;
    if (!rc) {
      rc = document.createElement("canvas");
      rc.id = "v4RainCanvas";
      rc.style.cssText =
        "position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:850;display:none;";
      document.body.appendChild(rc);
    }
    this.rainCanvas = rc;
    this.rainCtx = this.rainCanvas.getContext("2d")!;
    this.resize();
    window.addEventListener("resize", () => this.resize());
    for (let i = 0; i < 110; i++) {
      this.drops.push({
        x: Math.random() * window.innerWidth,
        y: Math.random() * window.innerHeight,
        len: 14 + Math.random() * 18,
        sp: 520 + Math.random() * 420,
      });
    }

    let wp = document.getElementById("v4Wiper") as HTMLDivElement;
    if (!wp) {
      wp = document.createElement("div");
      wp.id = "v4Wiper";
      wp.style.cssText =
        "position:fixed;bottom:-10px;left:50%;width:6px;height:40vh;background:#111;border-radius:4px;" +
        "transform-origin:bottom center;pointer-events:none;z-index:860;display:none;";
      document.body.appendChild(wp);
    }
    this.wiperEl = wp;

    let ck = document.getElementById("v4Crack") as HTMLDivElement;
    if (!ck) {
      ck = document.createElement("div");
      ck.id = "v4Crack";
      ck.style.cssText =
        "position:fixed;inset:0;pointer-events:none;z-index:870;opacity:0;transition:opacity 250ms ease;" +
        "background:linear-gradient(125deg,transparent 48%,rgba(255,255,255,0.55) 49%,transparent 50%)," +
        "linear-gradient(58deg,transparent 47%,rgba(255,255,255,0.5) 48%,transparent 49%)," +
        "radial-gradient(circle at 52% 48%,rgba(255,255,255,0.45) 0%,transparent 16%);";
      document.body.appendChild(ck);
    }
    this.crackEl = ck;

    let dp = document.getElementById("v4Dipper") as HTMLDivElement;
    if (!dp) {
      dp = document.createElement("div");
      dp.id = "v4Dipper";
      dp.style.cssText =
        "position:fixed;inset:0;pointer-events:none;z-index:840;opacity:0;transition:opacity 100ms ease;" +
        "background:radial-gradient(ellipse 35% 26% at 50% 62%, rgba(255,252,210,0.45) 0%, transparent 72%);";
      document.body.appendChild(dp);
    }
    this.dipperEl = dp;

    this.buildToolbar();
    this.initCustomSounds();
    

    try {
      this.engineAudio = new Audio("/sounds/engine.mp3");
      this.engineAudio.loop = true;
      this.engineAudio.volume = 1.0;
      const startEng = () => {
        if (!this.engineStarted && this.engineAudio) {
          this.engineStarted = true;
          this.engineAudio.play().catch(() => { this.engineStarted = false; });
        }
      };
      window.addEventListener("pointerdown", startEng, { passive: true });
      window.addEventListener("keydown", startEng, { passive: true });
      window.addEventListener("keydown", (e) => {
        if (e.key === "s" || e.key === "S" || e.key === "ArrowDown" || e.key === " ") {
          this.playBrakeHiss();
        }
      }, { passive: true });
      window.addEventListener("pointerdown", (e) => {
        const el = e.target as HTMLElement;
        if (el && (el.innerText || "").toUpperCase().includes("BRAKE")) {
          this.playBrakeHiss();
        }
      }, { passive: true });
    } catch {}
  }

  private resize() {
    this.rainCanvas.width = window.innerWidth;
    this.rainCanvas.height = window.innerHeight;
  }

  private applySkin(hexColor: number) {
    if (!this.busRoot) return;
    this.busRoot.traverse((obj) => {
      if ((obj as THREE.Mesh).isMesh) {
        const mesh = obj as THREE.Mesh;
        const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        for (const m of mats) {
          const mat = m as THREE.MeshStandardMaterial;
          if (mat && mat.color && !mat.transparent) {
            const c = mat.color;
            const lum = (c.r + c.g + c.b) / 3;
            if (lum > 0.12 && lum < 0.72) {
              mat.color.setHex(hexColor);
              mat.needsUpdate = true;
            }
          }
        }
      }
    });
  }

  private buildToolbar() {
    // Clean single horizontal row of BUSSID-style glass circular icons at top-center (zero overlap)
    const bar = document.createElement("div");
    bar.id = "v4UpBar";
    bar.style.cssText =
      "position:fixed;left:50%;top:42px;transform:translateX(-50%);display:flex;flex-direction:row;" +
      "gap:8px;z-index:500;";

    const baseStyle =
      "width:38px;height:38px;border-radius:50%;border:1px solid rgba(255,255,255,0.28);" +
      "background:rgba(15,23,34,0.58);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);" +
      "color:#f8fafc;display:flex;flex-direction:column;align-items:center;justify-content:center;" +
      "box-shadow:0 2px 8px rgba(0,0,0,0.4);padding:0;cursor:pointer;";

    const mkBtn = (html: string, onClick: (b: HTMLButtonElement) => void) => {
      const b = document.createElement("button");
      b.style.cssText = baseStyle;
      b.innerHTML = html;
      b.onclick = () => onClick(b);
      return b;
    };

    bar.appendChild(mkBtn(
      `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>`,
      () => this.playAirHorn()
    ));

    bar.appendChild(mkBtn(
      `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fde047" stroke-width="2"><path d="M12 6c-3.5 0-6 2.5-6 6s2.5 6 6 6h2V6h-2z"/><line x1="17" y1="8" x2="22" y2="8"/><line x1="17" y1="12" x2="22" y2="12"/><line x1="17" y1="16" x2="22" y2="16"/></svg>`,
      () => this.flashDipper()
    ));

    bar.appendChild(mkBtn(
      `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7dd3fc" stroke-width="2"><path d="M16 13v8"/><path d="M8 13v8"/><path d="M12 15v8"/><path d="M20 16.58A5 5 0 0 0 18 7h-1.26A8 8 0 1 0 4 15.25"/></svg>`,
      (b) => {
        this.toggleRain();
        b.style.background = this.rainActive ? "rgba(14,165,233,0.65)" : "rgba(15,23,34,0.58)";
      }
    ));

    bar.appendChild(mkBtn(
      `<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="${this.skins[0].hex}" stroke-width="2.2"><rect x="3" y="4" width="18" height="13" rx="2"/><circle cx="7.5" cy="18.5" r="1.5"/><circle cx="16.5" cy="18.5" r="1.5"/></svg>`,
      (b) => {
        this.skinIdx = (this.skinIdx + 1) % this.skins.length;
        const s = this.skins[this.skinIdx];
        b.style.borderColor = s.hex;
        const svg = b.querySelector("svg");
        if (svg) svg.setAttribute("stroke", s.hex);
        this.applySkin(s.color);
      }
    ));

    document.body.appendChild(bar);
  }

  
  playBrakeHiss() {
    try {
      this.audioCtx = this.audioCtx || new AudioContext();
      if (this.audioCtx.state === "suspended") this.audioCtx.resume();
      const ctx = this.audioCtx;
      const dur = 0.55;
      const bufferSize = Math.floor(ctx.sampleRate * dur);
      const buffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      for (let i = 0; i < bufferSize; i++) data[i] = Math.random() * 2 - 1;

      const noise = ctx.createBufferSource();
      noise.buffer = buffer;

      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass";
      filter.frequency.setValueAtTime(2400, ctx.currentTime);
      filter.Q.setValueAtTime(1.8, ctx.currentTime);

      const gain = ctx.createGain();
      const now = ctx.currentTime;
      gain.gain.setValueAtTime(0.01, now);
      gain.gain.exponentialRampToValueAtTime(0.45, now + 0.04);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);

      noise.connect(filter);
      filter.connect(gain);
      gain.connect(ctx.destination);
      noise.start(now);
      noise.stop(now + dur);
    } catch {}
  }

  playAirHorn() {
    try {
      this.audioCtx = this.audioCtx || new AudioContext();
      const now = this.audioCtx.currentTime;
      [330, 415, 495].forEach((f) => {
        const osc = this.audioCtx!.createOscillator();
        const gain = this.audioCtx!.createGain();
        osc.type = "sawtooth";
        osc.frequency.setValueAtTime(f, now);
        gain.gain.setValueAtTime(0.001, now);
        gain.gain.exponentialRampToValueAtTime(0.09, now + 0.04);
        gain.gain.setValueAtTime(0.09, now + 0.35);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.55);
        osc.connect(gain);
        gain.connect(this.audioCtx!.destination);
        osc.start(now);
        osc.stop(now + 0.58);
      });
    } catch {}
  }

  toggleRain() {
    this.rainActive = !this.rainActive;
    this.rainCanvas.style.display = this.rainActive ? "block" : "none";
    this.wiperEl.style.display = this.rainActive ? "block" : "none";
  }

  flashDipper() {
    this.dipperEl.style.opacity = "1";
    setTimeout(() => (this.dipperEl.style.opacity = "0"), 150);
    setTimeout(() => (this.dipperEl.style.opacity = "1"), 230);
    setTimeout(() => (this.dipperEl.style.opacity = "0"), 380);
  }

  triggerCrack() {
    this.crackEl.style.opacity = "0.9";
  }

  update(dt: number) {
    if (!this.rainActive) return;
    const w = this.rainCanvas.width;
    const h = this.rainCanvas.height;
    this.rainCtx.clearRect(0, 0, w, h);
    this.rainCtx.strokeStyle = "rgba(210,230,255,0.55)";
    this.rainCtx.lineWidth = 1.6;
    this.rainCtx.beginPath();
    for (const d of this.drops) {
      this.rainCtx.moveTo(d.x, d.y);
      this.rainCtx.lineTo(d.x - 3, d.y + d.len);
      d.y += d.sp * dt;
      d.x -= 40 * dt;
      if (d.y > h) {
        d.y = -d.len;
        d.x = Math.random() * w;
      }
      if (d.x < 0) d.x = w;
    }
    this.rainCtx.stroke();

    this.wiperAngle += this.wiperDir * dt * 115;
    if (this.wiperAngle > 42) this.wiperDir = -1;
    if (this.wiperAngle < -42) this.wiperDir = 1;
    this.wiperEl.style.transform = `translateX(-50%) rotate(${this.wiperAngle}deg)`;
  }
}


// v4FinalCleanHorn: Strict inner PH circle horn + guaranteed release + Reward System
(function initFinalCleanHorn() {
  if (typeof window === "undefined") return;

  let active = false;
  const setHorn = (on: boolean) => {
    if (active === on) return;
    active = on;
    const sim = (window as any).__sim || (window as any).sim || (window as any).__v4Sim;
    if (sim?.sound?.horn) {
      sim.sound.horn(on);
    }
    window.dispatchEvent(new KeyboardEvent(on ? "keydown" : "keyup", { key: "h", code: "KeyH" }));
  };

  // Guaranteed stop on ANY release anywhere on screen
  const forceStop = () => setHorn(false);
  window.addEventListener("pointerup", forceStop, true);
  window.addEventListener("pointercancel", forceStop, true);
  window.addEventListener("touchend", forceStop, true);
  window.addEventListener("touchcancel", forceStop, true);
  window.addEventListener("blur", forceStop);

  function bindPhCircle() {
    for (const el of Array.from(document.querySelectorAll("button, div, span, text"))) {
      if ((el.textContent || "").trim() === "PH" && !(el as any)._v4FinalPh) {
        (el as any)._v4FinalPh = true;
        const target = el as HTMLElement;
        target.style.pointerEvents = "auto";
        target.style.cursor = "pointer";
        target.style.borderRadius = "50%";
        target.addEventListener("pointerdown", (e: PointerEvent) => {
          const r = target.getBoundingClientRect();
          const cx = r.left + r.width / 2;
          const cy = r.top + r.height / 2;
          const rad = Math.min(r.width, r.height) * 0.42; // strict inner PH circle
          const dx = e.clientX - cx;
          const dy = e.clientY - cy;
          if (dx * dx + dy * dy <= rad * rad) {
            e.stopPropagation();
            e.preventDefault();
            setHorn(true);
          }
        });
      }
    }
  }

  // Reward System
  let lastDist = 0;
  let lastHp = 100;
  let totalRewards = Number(localStorage.getItem("v4_rewards") || "0");
  const toast = document.createElement("div");
  toast.id = "v4-reward-toast";
  toast.style.cssText =
    "position:fixed;top:110px;left:50%;transform:translateX(-50%);z-index:10000;" +
    "padding:8px 18px;border-radius:999px;font-size:13px;font-weight:800;" +
    "background:linear-gradient(135deg,#f59e0b,#d97706);color:#111;" +
    "box-shadow:0 4px 16px rgba(245,158,11,0.45);pointer-events:none;opacity:0;transition:opacity 0.25s;";
  document.body.appendChild(toast);

  let timer: any = null;
  function reward(msg: string, amt: number) {
    totalRewards += amt;
    localStorage.setItem("v4_rewards", String(totalRewards));
    toast.textContent = `🎁 ${msg}  +৳${amt}`;
    toast.style.opacity = "1";
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => { toast.style.opacity = "0"; }, 2200);
  }
  (window as any).__v4GrantReward = reward;

  setInterval(() => {
    bindPhCircle();
    const sim = (window as any).__sim || (window as any).sim || (window as any).__v4Sim;
    const bus = sim?.bus;
    if (!bus) return;
    const s = bus.s || 0;
    const hp = bus.health ?? 100;
    if (hp < lastHp - 2) lastDist = s;
    lastHp = hp;
    if (s - lastDist >= 500 && Math.abs(bus.speed || 0) > 2) {
      lastDist = s;
      reward("Safe Driving Bonus!", 150);
    }
  }, 500);
})();
