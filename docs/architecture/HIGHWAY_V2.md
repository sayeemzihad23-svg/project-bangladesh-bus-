# Project Shapla — Highway Rush V2

Version: 0.2.0-alpha

## Road representation
A road-relative coordinate system is used.
s = longitudinal station in metres.
u = lateral offset from highway centre.
Positive u corresponds to the player's carriageway.

The highway is an original procedural driving environment,
not a verified OpenStreetMap route.

## Simulation
Player physics: 60 Hz fixed step.
Traffic behaviour: 20 Hz fixed step.
HUD updates: approximately 10 Hz.
Rendering: requestAnimationFrame.

## Geometry
The highway uses streamed 100-metre chunks.
Geometry outside the nearby window is released.
Roadside objects use instanced box and tree geometry.

## Traffic
Procedural vehicle classes:
- Rickshaw
- Easy bike
- CNG
- Car
- Truck
- Highway coach

Traffic uses lane-relative following distances, speed targets,
local spatial buckets and signal stopping.

## Collisions
Collision detection uses AABBs in road-relative coordinates.
Angular vehicle movement expands the lateral and longitudinal
vehicle footprint. Guardrail and divider constraints are
continuously checked.

Impact response includes damage, lateral impulse, speed reduction,
engine stall and camera shake. This is not a full rigid-body crash
deformation simulator.

## Gameplay
Highway Drive and Highway Race are separate modes.
The challenge route is 3,000 metres long.
Three rival coaches participate in racing mode.
High-speed clean overtakes award points.
Red-light violations and impacts reduce available score.

## Performance targets
60 FPS is the preferred target.
30 FPS is the minimum target for supported mid-range devices.
Neither target may be declared achieved before device profiling.
