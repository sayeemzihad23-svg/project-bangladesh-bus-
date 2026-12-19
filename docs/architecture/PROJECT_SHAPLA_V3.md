# Project Shapla V3
Version: 0.3.0-alpha

## Service routes
The compressed route represents the district sequence:
Dhaka (Sayedabad)
Cumilla
Feni
Chattogram
Cox's Bazar

The corridor is a gameplay-scale environment.
It does not contain verified OpenStreetMap geometry.

## Dynamic road system
RoadProfile supplies:
- Current lane count
- Carriageway width
- Terminal bay extension
- Divider presence
- Guardrail presence
- Shoulder width
- Speed limits

The highway renderer, collision system and traffic manager
consume the same profile definitions.

## Passenger service
EconomyManager tracks:
- Cash
- Passenger count
- Passenger capacity
- Passenger destinations
- Fare income
- Total passengers carried
- Passenger drop-offs
- Fines
- Net fare profit

The game uses simulated BDT fares.
These are not current commercial ticket prices.

## Fleet
Three original coach configurations:
- Classic standard coach
- AC multi-axle coach
- Luxury double-decker coach

Manufacturer descriptions are category references only.
All model geometry and liveries remain original.
No commercial coach logo or proprietary mesh is included.

## Persistence
Cash and menu selections are stored using LocalStorage.
Passenger manifests are session-based.
No backend, multiplayer account or cloud career service is included.

## Verification
Run:
npm test
npm run build
Follow with Android device testing.
