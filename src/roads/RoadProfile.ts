import { STOPS, serviceZone } from "../routing/BangladeshRoutes";

export interface RoadProfile {
  lanes: 2 | 4 | 8;
  carriagewayWidth: number;
  asphaltEdge: number;
  physicalEdge: number;
  divider: boolean;
  guardrail: boolean;
  shoulderWidth: number;
  speedLimit: number;
  terminal: boolean;
  bayExtension: number;
}

function smooth(value: number): number {
  const t = Math.max(0, Math.min(1, value));
  return t * t * (3 - 2 * t);
}

export function roadProfile(s: number): RoadProfile {
  const expressway = smooth((s - 100) / 85) * (1 - smooth((s - 435) / 90));
  const regional = smooth((s - 2310) / 100);
  const width = 9.1 + 8.2 * expressway - 4.55 * regional;
  const lanes: 2 | 4 | 8 = regional > 0.5 ? 2 : expressway > 0.5 ? 8 : 4;
  const terminal = Boolean(serviceZone(s, 55));

  let bayExtension = 0;
  for (let i = 1; i < STOPS.length; i++) {
    const distance = Math.abs(STOPS[i].s - s);
    const influence = 1 - smooth((distance - 21) / 30);
    bayExtension = Math.max(bayExtension, influence * 4.1);
  }

  const divided = regional < 0.5;
  return {
    lanes,
    carriagewayWidth: width,
    asphaltEdge: width + bayExtension,
    physicalEdge: width + bayExtension,
    divider: divided,
    guardrail: divided,
    shoulderWidth: divided ? 1.85 : 3.8,
    speedLimit: terminal ? 30 : lanes === 2 ? 60 : lanes === 8 ? 100 : 80,
    terminal,
    bayExtension
  };
}

export function roadBounds(
  s: number,
  halfWidth: number
): { min: number; max: number; hardLeft: boolean; hardRight: boolean } {
  const profile = roadProfile(s);
  return {
    min: profile.divider
      ? 0.38 + halfWidth
      : -profile.asphaltEdge - profile.shoulderWidth + halfWidth,
    max: profile.guardrail
      ? profile.physicalEdge - halfWidth
      : profile.asphaltEdge + profile.shoulderWidth - halfWidth,
    hardLeft: profile.divider,
    hardRight: profile.guardrail
  };
}

export function offRoadFactor(s: number, u: number): number {
  const profile = roadProfile(s);
  if (profile.guardrail) return 0;
  const distance = Math.max(0, Math.abs(u) - profile.asphaltEdge);
  return Math.min(1, distance / Math.max(1, profile.shoulderWidth));
}

export function trafficLaneOffset(s: number, requestedLane: number): number {
  const profile = roadProfile(s);
  if (requestedLane < 4) {
    return Math.min(2.45, profile.carriagewayWidth * 0.52);
  }
  return Math.min(requestedLane, profile.carriagewayWidth - 2.1);
}
