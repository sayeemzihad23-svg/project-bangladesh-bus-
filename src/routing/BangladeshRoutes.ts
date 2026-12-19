export interface DistrictStop {
  id: string;
  en: string;
  bn: string;
  s: number;
  bayU: number;
  waiting: number;
}

export interface ServiceRoute {
  id: string;
  en: string;
  bn: string;
  start: number;
  end: number;
}

export const STOPS: readonly DistrictStop[] = [
  { id: "dhaka", en: "Dhaka — Sayedabad", bn: "ঢাকা — সায়েদাবাদ", s: 60, bayU: 6.65, waiting: 34 },
  { id: "cumilla", en: "Cumilla", bn: "কুমিল্লা", s: 590, bayU: 10.8, waiting: 19 },
  { id: "feni", en: "Feni", bn: "ফেনী", s: 1390, bayU: 10.8, waiting: 15 },
  { id: "chattogram", en: "Chattogram", bn: "চট্টগ্রাম", s: 2090, bayU: 10.8, waiting: 27 },
  { id: "cox", en: "Cox's Bazar", bn: "কক্সবাজার", s: 3060, bayU: 6.6, waiting: 0 }
];

export const ROUTES: readonly ServiceRoute[] = [
  { id: "full", en: "Full • Dhaka → Cox's Bazar", bn: "সম্পূর্ণ • ঢাকা → কক্সবাজার", start: 0, end: 4 },
  { id: "dhaka-cumilla", en: "Dhaka → Cumilla", bn: "ঢাকা → কুমিল্লা", start: 0, end: 1 },
  { id: "cumilla-feni", en: "Cumilla → Feni", bn: "কুমিল্লা → ফেনী", start: 1, end: 2 },
  { id: "feni-chattogram", en: "Feni → Chattogram", bn: "ফেনী → চট্টগ্রাম", start: 2, end: 3 },
  { id: "chattogram-cox", en: "Chattogram → Cox's Bazar", bn: "চট্টগ্রাম → কক্সবাজার", start: 3, end: 4 },
  { id: "dhaka-rajshahi", en: "Dhaka -> Rajshahi", bn: "ঢাকা -> রাজশাহী", start: 0, end: 1 },
  { id: "dhaka-rangpur", en: "Dhaka -> Rangpur", bn: "ঢাকা -> রংপুর", start: 0, end: 2 },
  { id: "dhaka-sylhet", en: "Dhaka -> Sylhet", bn: "ঢাকা -> সিলেট", start: 0, end: 2 },
  { id: "dhaka-sunamganj", en: "Dhaka -> Sunamganj", bn: "ঢাকা -> সুনামগঞ্জ", start: 0, end: 3 },
  { id: "dhaka-khagrachari", en: "Dhaka -> Khagrachari", bn: "ঢাকা -> খাগড়াছড়ি", start: 0, end: 3 },
  { id: "dhaka-rangamati", en: "Dhaka -> Rangamati", bn: "ঢাকা -> রাঙামাটি", start: 0, end: 3 },
  { id: "dhaka-bandarban", en: "Dhaka -> Bandarban", bn: "ঢাকা -> বান্দরবান", start: 0, end: 4 },
];

export const LEG_FARES = [300, 220, 280, 350];

export function fareBetween(from: number, to: number): number {
  if (
    !Number.isInteger(from) ||
    !Number.isInteger(to) ||
    from < 0 ||
    to >= STOPS.length ||
    to <= from
  ) {
    return 0;
  }
  return LEG_FARES.slice(from, to).reduce((total, value) => total + value, 0);
}

export function getRoute(id: string): ServiceRoute {
  return ROUTES.find(route => route.id === id) ?? ROUTES[0];
}

export function serviceZone(s: number, radius = 55): DistrictStop | undefined {
  return STOPS.find(stop => Math.abs(stop.s - s) <= radius);
}

export function inBoardingBay(s: number, u: number, stop: DistrictStop): boolean {
  return Math.abs(stop.s - s) <= 13 && Math.abs(stop.bayU - u) <= 1.65;
}
