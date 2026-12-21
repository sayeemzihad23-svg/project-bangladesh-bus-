import type { Coach } from "./Fleet";
import type { Input, Gear } from "./Controls";
import { Road, clamp } from "./Road";
import type { Contact, Footprint } from "./Contacts";

export class Vehicle {
  s = 60;
  u = 2.5;
  speed = 0;
  yaw = 0;
  steering = 0;
  gear: Gear = "P";
  automaticGear = 1;
  rpm = 650;
  fuel = 0;
  health = 100;
  roll = 0;
  pitch = 0;
  bounce = 0;
  stall = 0;
  lateralVelocity = 0;
  private rollV = 0;
  private pitchV = 0;

  constructor(public coach: Coach, public road: Road) {
    this.reset();
  }

  reset(): void {
    this.s = 60;
    this.u = this.road.bayU(60);
    this.speed = 0;
    this.yaw = 0;
    this.steering = 0;
    this.gear = "P";
    this.automaticGear = 1;
    this.rpm = 650;
    this.fuel = this.coach.fuel;
    this.health = 100;
    this.roll = 0;
    this.pitch = 0;
    this.bounce = 0;
    this.stall = 0;
    this.lateralVelocity = 0;
    this.rollV = 0;
    this.pitchV = 0;
  }

  select(gear: Gear): boolean {
    if (Math.abs(this.speed) > 0.55 && (gear === "P" || (gear === "R" && this.speed > 0) || (gear === "D" && this.speed < 0))) {
      return false;
    }
    this.gear = gear;
    if (gear === "P") this.speed = 0;
    return true;
  }

  footprint(): Footprint {
    const point = this.road.point(this.s, this.u);
    return {
      x: point.x,
      z: point.z,
      yaw: this.road.yaw(this.s) + this.yaw,
      width: this.coach.width,
      length: this.coach.length,
    };
  }

  update(dt: number, input: Input, doors: boolean): void {
    const bus = this.coach;
    this.stall = Math.max(0, this.stall - dt);
    const previousSpeed = this.speed;
    const v = Math.abs(this.speed);
    const wheelRPM = (v / (Math.PI * 1.02)) * 60;
    const ratios = [5.2, 3.38, 2.16, 1.53, 1.07, 0.78];
    const shaft = wheelRPM * ratios[this.automaticGear - 1] * 3.65;

    if (this.gear === "D") {
      if (shaft > 2050 && this.automaticGear < 6) this.automaticGear++;
      else if (shaft < 1000 && this.automaticGear > 1) this.automaticGear--;
    }

    const ratio = this.gear === "R" ? 5.6 : ratios[this.automaticGear - 1];
    const throttle = doors || this.health <= 0 || this.stall > 0 || this.fuel <= 0 ? 0 : input.throttle;
    const targetRPM = this.gear === "N" || this.gear === "P" ? 650 + throttle * 1450 : Math.max(650 + throttle * 340, wheelRPM * ratio * 3.65);
    this.rpm += (clamp(targetRPM, 650, 2450) - this.rpm) * (1 - Math.exp(-8 * dt));
    if (this.stall > 0 || this.health <= 0 || this.fuel <= 0) this.rpm = 0;

    const direction = this.gear === "D" ? 1 : this.gear === "R" ? -1 : 0;
    const torqueCurve = clamp(1 - Math.abs(this.rpm - 1450) / 3000, 0.52, 1);
    const drive = (direction * throttle * bus.torque * torqueCurve * ratio * 3.65 * 0.88) / 0.51;
    const drag = 0.5 * 1.225 * 0.68 * bus.width * bus.height * 0.9 * v * v;
    const p = this.road.profile(this.s);
    const beyond = Math.max(0, this.u - p.leftEdge, p.rightEdge - this.u);
    const roughness = clamp(beyond / 2.7, 0, 1);
    const rolling = bus.mass * 9.81 * (0.009 + 0.13 * roughness);
    const brake = bus.brake * input.brake;

    if (this.gear === "P" || doors || this.health <= 0) {
      this.speed = 0;
    } else {
      const slope = 9.81 * Math.sin(this.road.slope(this.s));
      const accelerated = this.speed + (drive / bus.mass - slope) * dt;
      const resistance = ((drag + rolling + brake) / bus.mass) * dt;
      this.speed = Math.sign(accelerated) * Math.max(0, Math.abs(accelerated) - resistance);
    }

    this.speed = clamp(this.speed, -4.2, bus.maxSpeed / 3.6);
    const maxWheelAngle = 0.565 / (1 + v * 0.06);
    const steeringTarget = input.steering * maxWheelAngle;
    this.steering += (steeringTarget - this.steering) * (1 - Math.exp(-13.5 * dt));

    const desiredYawRate = (-this.speed / bus.wheelbase) * Math.tan(this.steering);
    const gripLimit = (roughness > 0.1 ? 4.3 : 7.5) / Math.max(1, v);
    const actualYawRate = clamp(desiredYawRate, -gripLimit, gripLimit);
    const progress = (this.speed * Math.cos(this.yaw) * dt) / clamp(1 - this.road.curve(this.s) * this.u, 0.78, 1.22);
    this.yaw += actualYawRate * dt - this.road.curve(this.s) * progress;
    this.yaw = Math.atan2(Math.sin(this.yaw), Math.cos(this.yaw));
    this.s += progress;
    this.u += (Math.sin(this.yaw) * this.speed + this.lateralVelocity) * dt;
    this.lateralVelocity *= Math.exp(-5.5 * dt);

    if (this.s < 0) {
      this.s = 0;
      this.speed = 0;
    }
    if (this.s > this.road.route.length + 155) {
      this.s = this.road.route.length + 155;
      this.speed = 0;
    }

    const acceleration = (this.speed - previousSpeed) / dt;
    const pitchTarget = clamp(-acceleration * 0.008, -0.045, 0.074);
    const rollTarget = clamp(actualYawRate * this.speed * 0.012 * bus.roll, -0.16, 0.16);
    this.pitchV += ((pitchTarget - this.pitch) * 45 - this.pitchV * bus.damping) * dt;
    this.rollV += ((rollTarget - this.roll) * 38 - this.rollV * bus.damping) * dt;
    this.pitch += this.pitchV * dt;
    this.roll += this.rollV * dt;
    this.bounce = Math.sin(this.s * 1.5) * Math.min(1, v / 13) * (0.002 + roughness * 0.012);

    if (this.rpm > 0) {
      this.fuel = Math.max(0, this.fuel - ((1.7 + throttle * (13 + this.rpm * 0.008)) * dt) / 3600);
    }
  }

  resolve(hit: Contact, otherVX = 0, otherVZ = 0): number {
    const roadYaw = this.road.yaw(this.s);
    const yaw = roadYaw + this.yaw;
    const rightX = Math.cos(roadYaw);
    const rightZ = -Math.sin(roadYaw);
    const forwardX = Math.sin(roadYaw);
    const forwardZ = Math.cos(roadYaw);
    const side = hit.nx * rightX + hit.nz * rightZ;
    const along = hit.nx * forwardX + hit.nz * forwardZ;
    const separation = hit.depth + 0.008;
    this.u += side * separation;
    this.s += along * separation;

    const vx = Math.sin(yaw) * this.speed + rightX * this.lateralVelocity;
    const vz = Math.cos(yaw) * this.speed + rightZ * this.lateralVelocity;
    const approach = Math.max(0, -((vx - otherVX) * hit.nx + (vz - otherVZ) * hit.nz));
    if (approach <= 0.01) return 0;

    const projection = Math.sin(yaw) * hit.nx + Math.cos(yaw) * hit.nz;
    this.speed += projection * approach * 0.85;
    if (this.gear === "D" && this.speed < 0) this.speed = 0;
    if (this.gear === "R" && this.speed > 0) this.speed = 0;
    this.lateralVelocity += side * approach * 0.16;
    return approach;
  }

  damage(approach: number): void {
    if (approach < 1.35) return;
    const damage = clamp(Math.pow(approach - 1.2, 1.35) * 0.15, 0, 95);
    this.health = Math.max(0, this.health - damage);
    if (approach > 8) this.stall = Math.min(4.5, 0.5 + approach * 0.1);
    if (this.health <= 0) {
      this.speed = 0;
      this.gear = "P";
    }
  }
}
