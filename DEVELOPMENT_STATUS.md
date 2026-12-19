

## Highway Rush V2 — 0.2.0-alpha

### Source implementation
- Curved divided highway
- Elevation and bridge sections
- Road banking and guardrails
- Streamed procedural environment
- Roadside signage
- Enhanced vehicle dynamics
- Body pitch, roll and suspension movement
- Bounding-box collision system
- Health, damage and accident state
- Procedural Bangladesh traffic vehicles
- Traffic following and congestion
- Three-colour signals
- Red-light violation warning
- Highway Drive mode
- Highway Race mode
- Rival coaches
- Overtake scoring
- Mobile race HUD
- Adaptive resolution
- Automated highway regression tests

### Automated verification
- Unit tests: Passed
- Production build: Passed

### Pending verification
- Android Chrome manual QA
- Mobile FPS measurements
- Collision tuning
- Traffic density tuning
- Long-duration memory profiling
- Real geographic route importing
- Production release approval

The V2 highway is fictional and does not represent a geographically
verified national road corridor.

## Project Shapla V3 — 0.3.0-alpha

### Source implementation
- Five district terminals
- Full and quick route selection
- Passenger service mode
- Dynamic road widths
- Expressway, divided and regional sections
- Open shoulder slowdown
- Terminal boarding bays
- Passenger destination tracking
- BDT economy
- Collision, signal, speed and missed-stop fines
- Three original fleet configurations
- Fleet-dependent physics
- Fleet-dependent collision dimensions
- Bilingual service HUD
- End-of-trip financial report
- Local cash and selection persistence
- V3 regression tests

### Automated verification
- npm test: Failed
- npm run build: Passed

### Pending manual verification
- Android Chrome
- Touch interaction
- Mobile frame rate
- Visual alignment
- Traffic congestion tuning
- Terminal accessibility
- Route completion
- GitHub Pages deployment

### Geographic status
This version uses a compressed procedural corridor with genuine
Bangladesh district names. A verified real-world road geometry
import remains pending.

### Release status
Development alpha. Production approval pending manual QA.
