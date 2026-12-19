#!/usr/bin/env python3
"""
1. Completely removes the analog speedometer dial (#v4dial) so the bus is 100% clear
2. Reverses the steering wheel visual rotation so turning left rotates left & right rotates right
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 1. Remove / hide #v4dial completely via CSS
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")
hide_dial = r'''
/* === REMOVE ANALOG SPEEDOMETER DIAL === */
#v4dial {
  display: none !important;
}
'''
if "REMOVE ANALOG SPEEDOMETER DIAL" not in css_txt:
    css_path.write_text(css_txt + hide_dial, encoding="utf-8")
    print("PATCHED: src/v4/v4.css (#v4dial removed)")

# 2. Invert steering wheel rotation in UI.ts (or Simulation.ts)
for rel in ["src/v4/UI.ts", "src/v4/Simulation.ts"]:
    p = ROOT / rel
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    changed = False
    # Common rotation patterns: rotate(${-angle}deg) <-> rotate(${angle}deg)
    if "rotate(${-" in txt and "steer" in txt.lower():
        txt = txt.replace("rotate(${-", "rotate(${")
        changed = True
    elif "rotate(${" in txt and "steer" in txt.lower():
        # Match steering angle transform specifically
        for pat in ["rotate(${bus.steer", "rotate(${this.bus.steer", "rotate(${angle", "rotate(${steer"]:
            if pat in txt:
                txt = txt.replace(pat, pat.replace("${", "${-"))
                changed = True
    if changed:
        p.write_text(txt, encoding="utf-8")
        print(f"PATCHED: {rel} (steering wheel rotation reversed)")

print("\nDONE! Run: npm run build && git push")

