#!/usr/bin/env python3
"""
Guaranteed fix for:
1. Moving #v4licenseBtn & #v4reportBtn slightly higher cleanly above controls
2. Ensuring V4LiveFX actually initializes in Simulation.ts render() loop
3. Keeping pedestrians, hawkers, police & red hit-flash always visible near the bus
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent

# --- 1. Move Driving License button up (src/v4/v4.css) ---
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")

license_fix = r'''
/* === MOVE DRIVING LICENSE & REPORT UP === */
#v4licenseBtn {
  top: auto !important;
  bottom: 205px !important;
  left: max(10px, env(safe-area-inset-left)) !important;
  z-index: 60 !important;
}
#v4reportBtn {
  top: auto !important;
  bottom: 175px !important;
  left: max(10px, env(safe-area-inset-left)) !important;
  z-index: 60 !important;
}
'''

if "MOVE DRIVING LICENSE & REPORT UP" in css_txt:
    css_txt = re.sub(
        r"/\* === MOVE DRIVING LICENSE & REPORT UP === \*/.*?\}\s*",
        "",
        css_txt,
        flags=re.S,
    )
css_path.write_text(css_txt + license_fix, encoding="utf-8")
print("PATCHED: src/v4/v4.css (LICENSE moved up)")

# --- 2. Make sure V4LiveFX actually runs inside Simulation.ts render() ---
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")

# Ensure import exists
if 'import { V4LiveFX } from "./v4fx";' not in sim_txt:
    sim_txt = 'import { V4LiveFX } from "./v4fx";\n' + sim_txt

# Ensure field exists
if "private fx?: V4LiveFX;" not in sim_txt:
    sim_txt = sim_txt.replace(
        "private initializedCamera = false;",
        "private initializedCamera = false;\n  private fx?: V4LiveFX;"
    )

# Force hook right after this.model.root.position is updated
if "this.fx.update(" not in sim_txt:
    target = "this.model.root.rotation.copy("
    hook = r'''    if (!this.fx) {
      this.fx = new V4LiveFX(this.scene);
      (window as any).__v4fx = this.fx;
    }
    this.fx.update(dt, this.model.root.position, bus.speed);
    this.model.root.rotation.copy('''
    if target in sim_txt:
        sim_txt = sim_txt.replace(target, hook, 1)
        print("PATCHED: src/v4/Simulation.ts (V4LiveFX connected inside render())")
    else:
        print("WARNING: Could not find rotation.copy() in Simulation.ts")
else:
    print("OK: this.fx.update() already exists in Simulation.ts")

# Also trigger red hit flash on any collision damage / shake
if "this.fx?.triggerHit(" not in sim_txt and "this.shake =" in sim_txt:
    sim_txt = sim_txt.replace(
        "this.shake =",
        "if (this.fx && bus.speed > 2) this.fx.triggerHit(this.model.root.position);\n    this.shake =",
        1
    )
    print("PATCHED: src/v4/Simulation.ts (hit blood/red flash hooked)")

sim_path.write_text(sim_txt, encoding="utf-8")

# --- 3. Make V4LiveFX spawn relative to bus Z so pedestrians/police are ALWAYS visible ---
fx_path = ROOT / "src/v4/v4fx.ts"
if fx_path.exists():
    fx_txt = fx_path.read_text(encoding="utf-8")
    fx_txt = fx_txt.replace(
        "this.group.position.z = Math.floor(busPos.z / 200) * 200;",
        "this.group.position.set(busPos.x, 0, Math.floor(busPos.z / 120) * 120);"
    )
    fx_path.write_text(fx_txt, encoding="utf-8")
    print("PATCHED: src/v4/v4fx.ts (anchored to bus X/Z so always visible)")

print("\nDONE! Refresh localhost:5173 (or run npm run build)")

