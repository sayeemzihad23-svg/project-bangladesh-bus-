import {
  ROUTES,
  STOPS,
  fareBetween,
  inBoardingBay,
  type ServiceRoute
} from "../routing/BangladeshRoutes";

export type FineReason = "collision" | "signal" | "missed" | "speed";

export interface EconomyEvent {
  en: string;
  bn: string;
  positive: boolean;
  amount: number;
}

export interface BoardingResult {
  boarded: number;
  dropped: number;
  fare: number;
  completed: boolean;
}

interface PassengerGroup {
  destination: number;
  count: number;
}

export class EconomyManager {
  cash = 25000;
  passengersOnBoard = 0;
  capacity = 40;
  totalFareCollected = 0;
  totalFines = 0;
  totalPassengersCarried = 0;
  totalPassengersDropped = 0;
  route: ServiceRoute = ROUTES[0];
  nextStopIndex = 0;
  completed = false;
  doorsOpen = false;

  private passengers: PassengerGroup[] = [];
  private serviced = new Set<number>();
  private speedingTime = 0;
  private speedingCooldown = 0;
  private doorTimer = 0;
  private events: EconomyEvent[] = [];

  get netProfit(): number {
    return this.totalFareCollected - this.totalFines;
  }

  get nextStop() {
    return this.completed ? undefined : STOPS[this.nextStopIndex];
  }

  begin(route: ServiceRoute, capacity: number, startingCash = 25000): void {
    this.route = route;
    this.capacity = capacity;
    this.cash = startingCash;
    this.passengersOnBoard = 0;
    this.totalFareCollected = 0;
    this.totalFines = 0;
    this.totalPassengersCarried = 0;
    this.totalPassengersDropped = 0;
    this.nextStopIndex = route.start;
    this.completed = false;
    this.doorsOpen = false;
    this.passengers = [];
    this.serviced.clear();
    this.speedingTime = 0;
    this.speedingCooldown = 0;
    this.doorTimer = 0;
    this.events = [];
  }

  private notify(event: EconomyEvent): void {
    this.events.push(event);
  }

  pullEvent(): EconomyEvent | undefined {
    return this.events.shift();
  }

  canOpen(s: number, u: number, speed: number): boolean {
    const stop = this.nextStop;
    return Boolean(
      stop &&
        !this.doorsOpen &&
        !this.completed &&
        Math.abs(speed) < 1.5 &&
        inBoardingBay(s, u, stop)
    );
  }

  serve(s: number, u: number, speed: number): BoardingResult | null {
    if (!this.canOpen(s, u, speed)) {
      return null;
    }

    const index = this.nextStopIndex;
    if (this.serviced.has(index)) {
      return null;
    }

    this.serviced.add(index);
    this.doorsOpen = true;
    this.doorTimer = 2.5;

    let dropped = 0;
    this.passengers = this.passengers.filter(group => {
      if (group.destination <= index) {
        dropped += group.count;
        return false;
      }
      return true;
    });

    this.passengersOnBoard -= dropped;
    this.totalPassengersDropped += dropped;

    let boarded = 0;
    let fare = 0;

    if (index < this.route.end) {
      const stop = STOPS[index];
      const free = Math.max(0, this.capacity - this.passengersOnBoard);
      boarded = Math.min(free, stop.waiting);
      const destinations = this.route.end - index;

      for (let i = 0; i < boarded; i++) {
        const destination = index + 1 + (i % destinations);
        const ticket = fareBetween(index, destination);
        fare += ticket;
        const existing = this.passengers.find(
          group => group.destination === destination
        );
        if (existing) {
          existing.count++;
        } else {
          this.passengers.push({ destination, count: 1 });
        }
      }

      this.passengersOnBoard += boarded;
      this.totalPassengersCarried += boarded;
      this.totalFareCollected += fare;
      this.cash += fare;
    }

    if (index >= this.route.end) {
      this.completed = true;
    } else {
      this.nextStopIndex++;
    }

    this.notify({
      en: `+${boarded} boarded · ${dropped} dropped · +৳${fare}`,
      bn: `+${boarded} যাত্রী উঠেছে · ${dropped} নেমেছে · +৳${fare}`,
      positive: true,
      amount: fare
    });

    return { boarded, dropped, fare, completed: this.completed };
  }

  fine(reason: FineReason, severity = 0): number {
    let amount = 0;
    let en = "";
    let bn = "";

    switch (reason) {
      case "collision":
        amount = Math.min(
          12000,
          Math.max(
            200,
            Math.round((300 + Math.max(0, severity) * 175) / 50) * 50
          )
        );
        en = "Accident";
        bn = "দুর্ঘটনা";
        break;
      case "signal":
        amount = 1000;
        en = "Red light violation";
        bn = "লাল সংকেত অমান্য";
        break;
      case "missed":
        amount = 1500;
        en = "Scheduled stop missed";
        bn = "নির্ধারিত স্টপ বাদ";
        break;
      case "speed":
        amount = 500;
        en = "Overspeeding";
        bn = "অতিরিক্ত গতি";
        break;
    }

    this.cash -= amount;
    this.totalFines += amount;
    this.notify({
      en: `${en} · −৳${amount}`,
      bn: `${bn} · জরিমানা −৳${amount}`,
      positive: false,
      amount: -amount
    });
    return amount;
  }

  tick(
    dt: number,
    s: number,
    speedKmh: number,
    speedLimit: number,
    enforceSpeed: boolean
  ): void {
    if (this.doorsOpen) {
      this.doorTimer -= dt;
      if (this.doorTimer <= 0) {
        this.doorsOpen = false;
      }
    }

    if (this.completed) return;

    this.speedingCooldown = Math.max(0, this.speedingCooldown - dt);
    if (enforceSpeed && Math.abs(speedKmh) > speedLimit + 3) {
      this.speedingTime += dt;
      if (this.speedingTime >= 2.5 && this.speedingCooldown <= 0) {
        this.fine("speed");
        this.speedingCooldown = 12;
        this.speedingTime = 0;
      }
    } else {
      this.speedingTime = 0;
    }

    const stop = this.nextStop;
    if (
      stop &&
      this.nextStopIndex < this.route.end &&
      s > stop.s + 33 &&
      !this.serviced.has(this.nextStopIndex)
    ) {
      this.serviced.add(this.nextStopIndex);
      this.fine("missed");
      this.nextStopIndex++;
    }
  }
}
