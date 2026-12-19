#!/usr/bin/env python3
"""
MOBILE LANDSCAPE HUD FIX
- Shrinks analog speedometer dial on mobile so the bus is fully visible
- Fixes LICENSE & REPORT buttons overlapping the cash/pax HUD card
- Scales steering wheel comfortably and hides duplicate bottom-left HORN
- Keeps DOOR/STOP/HORN cleanly spaced above GAS/BRAKE pedals
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
css_path = ROOT / "src/v4/v4.css"
css_txt = css_path.read_text(encoding="utf-8")

mobile_css = r'''
/* === MOBILE LANDSCAPE CLEAN FIX === */
@media (max-height: 520px), (max-width: 960px) {
  /* Shrink analog speedometer dial so it never covers the bus */
  #v4dial {
    width: 74px !important;
    height: 74px !important;
    bottom: 42px !important;
    left: 50% !important;
    transform: translateX(-50%) !important;
    opacity: 0.92 !important;
  }

  /* Push LICENSE & REPORT cleanly below the cash/PAX/HP card */
  #v4licenseBtn {
    top: auto !important;
    bottom: 146px !important;
    left: max(10px, env(safe-area-inset-left)) !important;
    padding: 4px 8px !important;
    font-size: 9px !important;
  }
  #v4reportBtn {
    top: auto !important;
    bottom: 120px !important;
    left: max(10px, env(safe-area-inset-left)) !important;
    padding: 4px 8px !important;
    font-size: 9px !important;
  }

  /* Slightly smaller top-center logo on mobile */
  #zihadLogo {
    top: max(6px, env(safe-area-inset-top)) !important;
    padding: 4px 12px !important;
    font-size: 10px !important;
  }

  /* Hide duplicate bottom-left HORN button */
  #horn {
    display: none !important;
  }

  /* Keep steering wheel crisp, centered and compact */
  #steer {
    width: 106px !important;
    height: 106px !important;
    bottom: 10px !important;
    left: max(12px, env(safe-area-inset-left)) !important;
  }

  /* Right-side buttons cleanly stacked above pedals */
  #v4door {
    bottom: 186px !important;
    right: max(12px, env(safe-area-inset-right)) !important;
    padding: 7px 10px !important;
    font-size: 11px !important;
    min-width: 88px !important;
  }
  #v4horn {
    bottom: 144px !important;
    right: max(12px, env(safe-area-inset-right)) !important;
    padding: 6px 10px !important;
    font-size: 11px !important;
    min-width: 88px !important;
  }
  #v4fuel {
    bottom: 228px !important;
    right: max(12px, env(safe-area-inset-right)) !important;
    padding: 6px 10px !important;
    font-size: 11px !important;
    min-width: 88px !important;
  }
}
'''

if "MOBILE LANDSCAPE CLEAN FIX" not in css_txt:
    css_path.write_text(css_txt + mobile_css, encoding="utf-8")
    print("PATCHED: src/v4/v4.css (Mobile HUD fixed)")
else:
    print("ALREADY PATCHED: src/v4/v4.css")
