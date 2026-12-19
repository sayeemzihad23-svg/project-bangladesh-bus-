import { BUS } from "../vehicles/BusConfig";
import { FLEET, fleetPowertrain, type FleetSpec } from "../vehicles/BusFleet";

export type Selector = "P" | "R" | "N" | "D";

export interface DriverInput {
  throttle: number;
  brake: number;
  steering: number;
}

export const clamp = (value: number, min: number, max: number) =>
  Math.min(max, Math.max(min, value));

export class VehiclePhysics {
  fleet: FleetSpec = FLEET[0];
  protected spec = fleetPowertrain(FLEET[0]);

  configureFleet(fleet: FleetSpec): void {
    this.fleet = fleet;
    this.spec = fleetPowertrain(fleet);
    this.fuel = fleet.fuelCapacity;
    this.forwardGear = 1;
  }

  x = 87;
  z = -90;
  heading = 0;
  speed = 0;
  rpm = 650;
  fuel: number = this.spec.fuelCapacity;
  selector: Selector = "P";
  forwardGear = 1;
  steeringAngle = 0;
  distance = 0;
  offRoad = false;

  select(next: Selector): boolean {
    if (
      Math.abs(this.speed) > 0.4 &&
      next !== "N" &&
      (next === "P" || (next === "R" && this.speed > 0) || (next === "D" && this.speed < 0))
    ) {
      return false;
    }
    this.selector = next;
    if (next === "P") {
      this.speed = 0;
    }
    return true;
  }

  reset(): void {
    this.x = 87;
    this.z = -90;
    this.heading = 0;
    this.speed = 0;
    this.rpm = 650;
    this.selector = "P";
    this.forwardGear = 1;
    this.steeringAngle = 0;
    this.offRoad = false;
  }

  update(dt: number, input: DriverInput, offRoad = false, wet = false): void {
    this.offRoad = offRoad;
    const throttle = clamp(input.throttle, 0, 1);
    const brake = clamp(input.brake, 0, 1);
    const velocity = Math.abs(this.speed);
    const grip = (offRoad ? 0.48 : 0.85) * (wet ? 0.68 : 1);
    const wheelRPM = (velocity / (2 * Math.PI * this.spec.wheelRadius)) * 60;
    let ratio = this.spec.gearRatios[this.forwardGear - 1];
    const shaftRPM = wheelRPM * ratio * this.spec.finalDrive;

    if (this.selector === "D") {
      if (shaftRPM > 2050 && this.forwardGear < this.spec.gearRatios.length) {
        this.forwardGear++;
      } else if (shaftRPM < 1050 && this.forwardGear > 1) {
        this.forwardGear--;
      }
    }

    ratio = this.spec.gearRatios[this.forwardGear - 1];
    const engaged = this.selector === "D" || this.selector === "R";
    const driveRatio = this.selector === "R" ? 5.8 : ratio;
    const targetRPM = engaged
      ? Math.max(650 + throttle * 350, wheelRPM * driveRatio * this.spec.finalDrive)
      : 650 + throttle * 1500;
    this.rpm += (clamp(targetRPM, 650, 2500) - this.rpm) * Math.min(1, dt * 7);

    const torqueCurve = clamp(1 - Math.abs(this.rpm - 1400) / 3200, 0.45, 1);
    const direction = this.selector === "D" ? 1 : this.selector === "R" ? -1 : 0;
    const tractionLimit = this.spec.massKg * 9.81 * grip;
    const driveForce = Math.min(
      tractionLimit,
      (this.spec.engineTorqueNm * torqueCurve * driveRatio * this.spec.finalDrive * this.spec.transmissionEfficiency) /
        this.spec.wheelRadius
    );
    const drive = this.fuel > 0 ? direction * driveForce * throttle : 0;
    const drag = 0.5 * 1.225 * this.spec.dragCoefficient * this.spec.frontalArea * velocity * velocity;
    const rolling = this.spec.massKg * 9.81 * (offRoad ? 0.12 : 0.009);
    const braking = Math.min(this.spec.brakeForce, tractionLimit) * brake;
    const resistance = drag + rolling + braking;

    if (this.selector === "P") {
      this.speed = 0;
    } else {
      const accelerated = this.speed + (drive / this.spec.massKg) * dt;
      this.speed =
        Math.sign(accelerated) * Math.max(0, Math.abs(accelerated) - (resistance / this.spec.massKg) * dt);
    }

    this.speed = clamp(this.speed, -this.spec.maxReverseSpeed, this.spec.maxSpeed);

    const steeringLimit = 0.55 / (1 + velocity * 0.085);
    const targetSteering = clamp(input.steering, -1, 1) * steeringLimit;
    this.steeringAngle += (targetSteering - this.steeringAngle) * Math.min(1, dt * 5);

    const desiredYaw = (this.speed / this.spec.wheelbase) * Math.tan(this.steeringAngle);
    const availableYaw = (grip * 9.81) / Math.max(velocity, 1);
    this.heading -= clamp(desiredYaw, -availableYaw, availableYaw) * dt;
    this.x += Math.sin(this.heading) * this.speed * dt;
    this.z += Math.cos(this.heading) * this.speed * dt;
    this.distance += Math.abs(this.speed) * dt;

    if (this.fuel > 0) {
      const litresPerHour = 1.8 + throttle * (10 + this.rpm * 0.009);
      this.fuel = Math.max(0, this.fuel - (litresPerHour / 3600) * dt);
    }
  }
}
