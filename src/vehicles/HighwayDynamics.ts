import { offRoadFactor } from "../roads/RoadProfile";
import { VehiclePhysics, type DriverInput } from "../physics/VehiclePhysics";
import {
  START_S,
  OUTER_LANE,
  ROAD_END,
  curvature,
  roadSlope,
  clamp,
} from "../roads/HighwayMath";

export class HighwayDynamics extends VehiclePhysics {
  s = START_S;
  u = OUTER_LANE;
  relativeYaw = 0;
  pitch = 0;
  roll = 0;
  bounce = 0;
  pitchVelocity = 0;
  rollVelocity = 0;
  bounceVelocity = 0;
  stall = 0;
  spin = 0;
  lateralImpulse = 0;
  previousS = START_S;
  health = 100;
  private steering = 0;

  override reset(): void {
    super.reset();
    this.s = START_S;
    this.u = OUTER_LANE;
    this.previousS = START_S;
    this.relativeYaw = 0;
    this.pitch = 0;
    this.roll = 0;
    this.bounce = 0;
    this.pitchVelocity = 0;
    this.rollVelocity = 0;
    this.bounceVelocity = 0;
    this.stall = 0;
    this.spin = 0;
    this.lateralImpulse = 0;
    this.health = 100;
    this.distance = 0;
    this.steering = 0;
  }

  highwayStep(dt: number, input: DriverInput): void {
    this.previousS = this.s;
    this.stall = Math.max(0, this.stall - dt);

    const previousSpeed = this.speed;
    const absoluteSpeed = Math.abs(this.speed);
    const steeringResponse = 14.0 / (1 + absoluteSpeed * 0.012);
    this.steering +=
      (input.steering - this.steering) * Math.min(1, steeringResponse * dt);

    const throttle = this.stall > 0 || this.health <= 0 ? 0 : input.throttle;
    const processed: DriverInput = {
      throttle,
      brake: this.health <= 0 ? 1 : input.brake,
      steering: this.steering,
    };

    this.heading = this.relativeYaw;
    super.update(dt, processed, false, false);

    if (this.selector !== "P") {
      this.speed -= 9.81 * Math.sin(roadSlope(this.s)) * dt;
      if (input.brake > 0.8 && Math.abs(this.speed) < 0.15) {
        this.speed = 0;
      }
    }

    this.speed = clamp(this.speed, -3.34, this.fleet.maxSpeedKmh / 3.6);
    const roughness = offRoadFactor(this.s, this.u);
    if (roughness > 0) {
      const slowing = (1.7 + Math.abs(this.speed) * 0.29) * roughness * dt;
      this.speed = Math.sign(this.speed) * Math.max(0, Math.abs(this.speed) - slowing);
    }
    this.offRoad = roughness > 0.02;

    const roadFactor = clamp(1 - curvature(this.s) * this.u, 0.85, 1.15);
    const travel = (this.speed * Math.cos(this.relativeYaw) * dt) / roadFactor;
    this.s = clamp(this.s + travel, 15, ROAD_END - 10);

    this.relativeYaw = this.heading - curvature(this.s) * travel + this.spin * dt;
    this.relativeYaw = clamp(this.relativeYaw, -1.15, 1.15);

    this.u +=
      Math.sin(this.relativeYaw) * this.speed * dt + this.lateralImpulse * dt;
    this.spin *= Math.exp(-3.1 * dt);
    this.lateralImpulse *= Math.exp(-3.6 * dt);

    const acceleration = (this.speed - previousSpeed) / Math.max(dt, 0.001);
    const lateralAcceleration =
      (this.speed * this.speed * Math.tan(this.steeringAngle)) / this.fleet.wheelbase;

    const targetPitch = clamp(-acceleration * 0.008, -0.04, 0.074);
    const targetRoll = clamp(-lateralAcceleration * 0.012 * this.fleet.rollSensitivity, -0.105, 0.105);

    this.pitchVelocity +=
      ((targetPitch - this.pitch) * 45 - this.pitchVelocity * 8) * dt;
    this.pitch += this.pitchVelocity * dt;

    this.rollVelocity +=
      ((targetRoll - this.roll) * 35 - this.rollVelocity * 7) * dt;
    this.roll += this.rollVelocity * dt;

    const roadNoise =
      Math.sin(this.s * 1.7) * 0.006 * Math.min(1, absoluteSpeed / 12) *
      this.fleet.suspension *
      (1 + offRoadFactor(this.s, this.u) * 6);
    this.bounceVelocity +=
      ((roadNoise - this.bounce) * 85 - this.bounceVelocity * 10) * dt;
    this.bounce += this.bounceVelocity * dt;

    if (this.stall > 0) {
      this.rpm = 0;
    }
    if (this.s <= 15.01 && this.speed < 0) {
      this.speed = 0;
    }
    if (this.s >= ROAD_END - 10 && this.speed > 0) {
      this.speed = 0;
    }
  }

  impact(
    energy: number,
    lateralDirection: number,
    longitudinalDirection: number
  ): void {
    const damage = clamp(
      Math.pow(Math.max(0, energy - 1.2), 1.35) * 0.85,
      0,
      100
    );
    this.health = Math.max(0, this.health - damage);
    this.speed =
      this.speed * 0.42 + longitudinalDirection * Math.min(3.8, energy * 0.18);
    this.lateralImpulse += lateralDirection * Math.min(4.5, energy * 0.2);
    this.spin += lateralDirection * Math.min(0.7, energy * 0.03);
    this.bounceVelocity += Math.min(1.2, energy * 0.06);

    if (energy > 6) {
      this.stall = Math.max(this.stall, Math.min(4.5, 0.8 + energy * 0.1));
    }

    if (this.health <= 0) {
      this.speed = 0;
      this.selector = "P";
    }
  }
}
