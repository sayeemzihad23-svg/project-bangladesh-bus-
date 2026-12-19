import { roadProfile, roadBounds } from "../roads/RoadProfile";
import type { HighwayDynamics } from "./HighwayDynamics";
import type { TrafficVehicle } from "../traffic/TrafficManager";
import { DIVIDER_EDGE, GUARD_EDGE, clamp } from "../roads/HighwayMath";

export interface RoadAABB {
  s: number;
  u: number;
  halfLength: number;
  halfWidth: number;
}

export function vehicleBox(
  s: number,
  u: number,
  length: number,
  width: number,
  yaw = 0
): RoadAABB {
  const sin = Math.abs(Math.sin(yaw));
  const cos = Math.abs(Math.cos(yaw));
  return {
    s,
    u,
    halfLength: (length * cos + width * sin) / 2,
    halfWidth: (width * cos + length * sin) / 2,
  };
}

export function overlap(a: RoadAABB, b: RoadAABB): boolean {
  return (
    Math.abs(a.s - b.s) < a.halfLength + b.halfLength &&
    Math.abs(a.u - b.u) < a.halfWidth + b.halfWidth
  );
}

export interface CollisionEvent {
  energy: number;
  type: "traffic" | "divider" | "guardrail";
}

export class CollisionSystem {
  private cooldown = 0;

  reset(): void {
    this.cooldown = 0;
  }

  update(
    dt: number,
    player: HighwayDynamics,
    traffic: TrafficVehicle[]
  ): CollisionEvent | null {
    this.cooldown = Math.max(0, this.cooldown - dt);
    let event: CollisionEvent | null = null;

    const hit = (
      energy: number,
      lateral: number,
      longitudinal: number,
      type: CollisionEvent["type"]
    ) => {
      if (this.cooldown > 0 || event) return;
      if (energy < 0.6) return;
      // disabled false impact: player.impact(energy, lateral, longitudinal);
      this.cooldown = 0.62;
      event = { energy, type };
    };

    const contain = () => {
      let body = vehicleBox(player.s, player.u, player.fleet.length, player.fleet.width, player.relativeYaw);
      const availableWidth = (GUARD_EDGE - DIVIDER_EDGE) / 2;
      if (body.halfWidth > availableWidth - 0.02) {
        player.relativeYaw = clamp(player.relativeYaw, -0.48, 0.48);
        body = vehicleBox(player.s, player.u, player.fleet.length, player.fleet.width, player.relativeYaw);
      }

      const minU = DIVIDER_EDGE + body.halfWidth;
      const maxU = GUARD_EDGE - body.halfWidth;
      const lateralSpeed = Math.abs(
        Math.sin(player.relativeYaw) * player.speed + player.lateralImpulse
      );

      if (player.u < minU) {
        player.u = minU + 0.01;
        hit(lateralSpeed + Math.abs(player.speed) * 0.08, 1, 0, "divider");
        player.relativeYaw = Math.abs(player.relativeYaw) * 0.25;
        player.lateralImpulse = Math.max(0, player.lateralImpulse);
      }

      if (player.u > maxU) {
        player.u = maxU - 0.01;
        hit(lateralSpeed + Math.abs(player.speed) * 0.08, -1, 0, "guardrail");
        player.relativeYaw = -Math.abs(player.relativeYaw) * 0.25;
        player.lateralImpulse = Math.min(0, player.lateralImpulse);
      }
    };

    contain();

    for (const other of traffic) {
      const playerBody = vehicleBox(
        player.s,
        player.u,
        12,
        2.55,
        player.relativeYaw
      );
      const trafficBody = vehicleBox(
        other.s,
        other.u,
        other.length,
        other.width
      );
      if (!overlap(playerBody, trafficBody)) continue;

      const ds = player.s - other.s;
      const du = player.u - other.u;
      const alongOverlap =
        playerBody.halfLength + trafficBody.halfLength - Math.abs(ds);
      const lateralOverlap =
        playerBody.halfWidth + trafficBody.halfWidth - Math.abs(du);
      const lateralDirection = du === 0 ? 1 : Math.sign(du);
      const longitudinalDirection = ds === 0 ? -1 : Math.sign(ds);
      const relativeSpeed = Math.abs(
        player.speed * Math.cos(player.relativeYaw) -
          other.speed * other.direction
      );

      const sideImpact = lateralOverlap < alongOverlap;
      if (sideImpact) {
        player.u += lateralDirection * (lateralOverlap + 0.025);
      } else {
        player.s += longitudinalDirection * (alongOverlap + 0.025);
      }

      const impactSpeed = sideImpact
        ? Math.max(
            relativeSpeed * 0.35,
            Math.abs(player.speed * Math.sin(player.relativeYaw))
          )
        : relativeSpeed;

      hit(impactSpeed, lateralDirection, longitudinalDirection, "traffic");

      if (impactSpeed > 3.5) {
        other.crashed = Math.max(
          other.crashed,
          Math.min(6, impactSpeed * 0.28)
        );
        other.speed *= 0.28;
      } else if (!sideImpact && ds < 0) {
        player.speed = Math.min(player.speed, other.speed * other.direction);
      }

      contain();
    }

    return event;
  }
}
