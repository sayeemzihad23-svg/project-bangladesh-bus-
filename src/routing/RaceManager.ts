import type { HighwayDynamics } from "../vehicles/HighwayDynamics";
import type { TrafficVehicle } from "../traffic/TrafficManager";
import { START_S, FINISH_S, clamp } from "../roads/HighwayMath";

export type GameMode = "drive" | "race";

export class RaceManager {
  mode: GameMode = "drive";
  score = 0;
  overtakes = 0;
  position = 1;
  elapsed = 0;
  finished = false;
  distance = 0;
  remaining = FINISH_S - START_S;

  private passed = new Set<number>();
  private candidates = new Set<number>();
  private cleanTime = 10;
  private rivalFinishes = new Map<number, number>();

  reset(mode: GameMode): void {
    this.mode = mode;
    this.score = 0;
    this.overtakes = 0;
    this.position = 1;
    this.elapsed = 0;
    this.finished = false;
    this.distance = 0;
    this.remaining = FINISH_S - START_S;
    this.cleanTime = 10;
    this.passed.clear();
    this.candidates.clear();
    this.rivalFinishes.clear();
  }

  collision(): void {
    this.cleanTime = 0;
    this.candidates.clear();
    if (this.mode === "race") {
      this.score = Math.max(0, this.score - 200);
    }
  }

  redLight(): void {
    this.cleanTime = 0;
    this.score = Math.max(0, this.score - 150);
  }

  update(
    dt: number,
    player: HighwayDynamics,
    vehicles: TrafficVehicle[]
  ): number {
    if (this.finished) return 0;

    this.elapsed += dt;
    this.cleanTime += dt;
    let reward = 0;

    this.distance = clamp(player.s - START_S, 0, FINISH_S - START_S);
    this.remaining = Math.max(0, FINISH_S - player.s);

    const rivals = vehicles.filter((vehicle) => vehicle.rival);
    for (const rival of rivals) {
      if (rival.s >= FINISH_S && !this.rivalFinishes.has(rival.id)) {
        this.rivalFinishes.set(rival.id, this.elapsed);
      }
    }

    this.position =
      1 +
      rivals.filter(
        (rival) => this.rivalFinishes.has(rival.id) || rival.s > player.s
      ).length;

    if (this.mode === "race" && this.cleanTime > 2.5) {
      for (const vehicle of vehicles) {
        if (vehicle.direction < 0 || this.passed.has(vehicle.id)) {
          continue;
        }
        const gap = vehicle.s - player.s;
        if (gap > 8 && gap < 38) {
          this.candidates.add(vehicle.id);
        }
        if (
          this.candidates.has(vehicle.id) &&
          gap < -(vehicle.length / 2 + 6.5) &&
          player.speed > 14 &&
          player.speed > vehicle.speed + 1.5 &&
          Math.abs(player.u - vehicle.u) > 2
        ) {
          const points = vehicle.rival ? 300 : player.speed > 23 ? 150 : 100;
          this.passed.add(vehicle.id);
          this.candidates.delete(vehicle.id);
          this.overtakes++;
          this.score += points;
          reward += points;
        }
        if (gap < -45) {
          this.candidates.delete(vehicle.id);
        }
      }
    }

    if (player.s >= FINISH_S) {
      this.finished = true;
      if (this.mode === "race") {
        this.score += Math.max(0, 1200 - (this.position - 1) * 250);
      }
    }

    return reward;
  }
}
