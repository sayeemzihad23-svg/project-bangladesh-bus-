#!/usr/bin/env python3
"""
UI OVERLAP & DOOR BUTTON FIX
- Moves "MADE BY ZIHAD" logo cleanly to Top-Center (front & prominent)
- Separates LICENSE and REPORT buttons below the top-left HUD stats (no overlap)
- Restores & keeps the DOOR button visible above the pedals
- Removes duplicate HORN button
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")

# Append clean override rules at the end of v4.css so they always win
override = r'''
/* === CLEAN UI OVERLAP & DOOR FIX === */
#zihadLogo {
  position: fixed !important;
  top: max(10px, env(safe-area-inset-top)) !important;
  left: 50% !important;
  right: auto !important;
  transform: translateX(-50%) !important;
  z-index: 90 !important;
  padding: 6px 16px !important;
  font-size: 12px !important;
  letter-spacing: 1.4px !important;
  background: linear-gradient(135deg, #062129f2, #0f3d32f2) !important;
  border: 1.5px solid #efc36b !important;
  box-shadow: 0 4px 16px rgba(0,0,0,0.6) !important;
}

/* Push LICENSE & REPORT cleanly below top-left speedometer/fuel readout */
#v4licenseBtn {
  position: fixed !important;
  left: max(14px, env(safe-area-inset-left)) !important;
  top: 108px !important;
  z-index: 30 !important;
}
#v4reportBtn {
  position: fixed !important;
  left: max(14px, env(safe-area-inset-left)) !important;
  top: 142px !important;
  z-index: 30 !important;
}

/* Always show DOOR button clearly above the pedals on the right */
#v4door {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  position: fixed !important;
  right: max(18px, env(safe-area-inset-right)) !important;
  bottom: 220px !important;
  min-width: 112px !important;
  padding: 10px 14px !important;
  background: #0f766e !important;
  color: #ffffff !important;
  border: 2px solid #5eead4 !important;
  border-radius: 10px !important;
  font-weight: 900 !important;
  font-size: 13px !important;
  letter-spacing: 0.6px !important;
  z-index: 35 !important;
  pointer-events: auto !important;
  box-shadow: 0 6px 16px rgba(0,0,0,0.45) !important;
}
#v4door[hidden] {
  display: inline-flex !important;
  opacity: 0.9 !important;
}

/* Clean position for REFUEL and HORN above DOOR (no overlap) */
#v4fuel {
  position: fixed !important;
  right: max(18px, env(safe-area-inset-right)) !important;
  bottom: 274px !important;
  z-index: 35 !important;
}
#v4horn {
  position: fixed !important;
  right: max(18px, env(safe-area-inset-right)) !important;
  bottom: 168px !important;
  z-index: 35 !important;
}

/* Slightly lift the bottom analog dial so P/R/N/D buttons sit cleanly below it */
#v4dial {
  bottom: 48px !important;
  width: clamp(104px, 16vw, 146px) !important;
  height: clamp(104px, 16vw, 146px) !important;
}
'''

if "CLEAN UI OVERLAP & DOOR FIX" not in css_txt:
    css_path.write_text(css_txt + override, encoding="utf-8")
    print("PATCHED: src/v4/v4.css")
else:
    print("ALREADY PATCHED: src/v4/v4.css")

# Ensure DOOR button text is clear
ui_path = ROOT / "src/v4/UI.ts"
ui_txt = ui_path.read_text(encoding="utf-8")
if 'door.textContent = "🚪 DOOR"' not in ui_txt:
    ui_txt = ui_txt.replace(
        'door.hidden = true;',
        'door.hidden = false;\n    door.textContent = "🚪 DOOR";'
    )
    ui_path.write_text(ui_txt, encoding="utf-8")
    print("PATCHED: src/v4/UI.ts (DOOR button visible)")

# Hide original duplicate bottom-left horn button if present
sim_path = ROOT / "src/v4/Simulation.ts"
sim_txt = sim_path.read_text(encoding="utf-8")
if 'horn.style.display = "none"' not in sim_txt and 'el("horn")' in sim_txt:
    sim_txt = sim_txt.replace(
        'el("v4horn").onclick = () => this.sound.airHorn();',
        'el("v4horn").onclick = () => this.sound.airHorn();\n    const oldHorn = document.getElementById("horn"); if (oldHorn) oldHorn.style.display = "none";'
    )
    sim_path.write_text(sim_txt, encoding="utf-8")
    print("PATCHED: src/v4/Simulation.ts (removed duplicate HORN)")

print("\nFIX COMPLETE! Now run: npm run build && npm run dev")
