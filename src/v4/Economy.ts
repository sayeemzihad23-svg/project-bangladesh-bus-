import { fare, type Route } from "./Routes";

export class Economy {
  cash = 25000;
  passengers = 0;
  carried = 0;
  dropped = 0;
  income = 0;
  fines = 0;
  next = 0;
  doors = 0;
  complete = false;
  speedTime = 0;
  cooldown = 0;
  private manifest = new Map<number, number>();

  constructor(public route: Route, public capacity: number, balance = 25000) {
    this.cash = balance;
  }

  get profit(): number {
    return this.income - this.fines;
  }

  charge(amount: number): number {
    const value = Math.max(0, Math.round(amount));
    this.cash -= value;
    this.fines += value;
    return value;
  }

  skip(): number {
    if (this.complete || this.next >= this.route.stops.length - 1) return 0;
    this.next++;
    return this.charge(1500);
  }

  board(): { boarded: number; dropped: number; fare: number } | null {
    if (this.complete || this.doors > 0) return null;
    const stop = this.route.stops[this.next];
    if (!stop) return null;

    let dropped = 0;
    for (const [destination, count] of this.manifest) {
      if (destination <= this.next) {
        dropped += count;
        this.manifest.delete(destination);
      }
    }
    this.passengers -= dropped;
    this.dropped += dropped;

    const last = this.route.stops.length - 1;
    let boarded = 0;
    let earned = 0;
    if (this.next < last) {
      boarded = Math.min(this.capacity - this.passengers, stop.waiting);
      for (let i = 0; i < boarded; i++) {
        const destination = this.next + 1 + (i % (last - this.next));
        earned += fare(this.route, this.next, destination);
        this.manifest.set(destination, (this.manifest.get(destination) ?? 0) + 1);
      }
      this.next++;
    } else {
      this.complete = true;
    }

    this.passengers += boarded;
    this.carried += boarded;
    this.income += earned;
    this.cash += earned;
    this.doors = 2.6;
    return { boarded, dropped, fare: earned };
  }

  update(dt: number, speedKmh: number, limit: number): number {
    this.doors = Math.max(0, this.doors - dt);
    this.cooldown = Math.max(0, this.cooldown - dt);
    if (speedKmh > limit + 4) {
      this.speedTime += dt;
      if (this.speedTime >= 3 && this.cooldown <= 0) {
        this.cooldown = 15;
        this.speedTime = 0;
        return this.charge(500);
      }
    } else {
      this.speedTime = 0;
    }
    return 0;
  }
}
