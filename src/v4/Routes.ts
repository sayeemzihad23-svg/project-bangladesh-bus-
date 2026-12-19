export type Region = "coast" | "north" | "tea" | "wetland" | "hills" | "lake";

export interface Stop {
  en: string;
  bn: string;
  s: number;
  realKm: number;
  waiting: number;
  fare: number;
}

export interface Route {
  id: string;
  en: string;
  bn: string;
  region: Region;
  length: number;
  realLengthKm: number;
  seed: number;
  stops: Stop[];
}

type StopInput = [string, string, number, number, number, number];

// Scale factor 2.5x for longer, more realistic driving sessions
const DIST_SCALE = 2.5;

function route(id: string, en: string, bn: string, region: Region, length: number, realLengthKm: number, seed: number, stops: StopInput[]): Route {
  return {
    id,
    en,
    bn,
    region,
    length: Math.round(length * DIST_SCALE),
    realLengthKm,
    seed,
    stops: stops.map(([name, bangla, s, realKm, waiting, fare]) => ({
      en: name,
      bn: bangla,
      s: s <= 60 ? s : Math.round(s * DIST_SCALE),
      realKm,
      waiting,
      fare,
    })),
  };
}

export const ROUTES: Route[] = [
  route("cox", "Dhaka → Cox's Bazar", "ঢাকা → কক্সবাজার", "coast", 12000, 400, 51, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 36, 0],
    ["Cumilla", "কুমিল্লা", 4500, 150, 23, 300],
    ["Feni", "ফেনী", 6150, 205, 18, 220],
    ["Chattogram", "চট্টগ্রাম", 8550, 285, 28, 280],
    ["Cox's Bazar", "কক্সবাজার", 12060, 400, 0, 350],
  ]),
  route("rajshahi", "Dhaka → Rajshahi", "ঢাকা → রাজশাহী", "north", 9000, 250, 73, [
    ["Gabtoli", "গাবতলী", 60, 0, 34, 0],
    ["Tangail", "টাঙ্গাইল", 3200, 90, 16, 250],
    ["Sirajganj", "সিরাজগঞ্জ", 5100, 142, 20, 230],
    ["Natore", "নাটোর", 7300, 203, 15, 200],
    ["Rajshahi", "রাজশাহী", 9060, 250, 0, 170],
  ]),
  route("rangpur", "Dhaka → Rangpur", "ঢাকা → রংপুর", "north", 11000, 310, 103, [
    ["Gabtoli", "গাবতলী", 60, 0, 37, 0],
    ["Tangail", "টাঙ্গাইল", 3200, 90, 18, 250],
    ["Bogura", "বগুড়া", 7100, 200, 25, 380],
    ["Gobindaganj", "গোবিন্দগঞ্জ", 8900, 250, 12, 175],
    ["Rangpur", "রংপুর", 11060, 310, 0, 195],
  ]),
  route("sylhet", "Dhaka → Sylhet", "ঢাকা → সিলেট", "tea", 10000, 240, 131, [
    ["Mohakhali", "মহাখালী", 60, 0, 35, 0],
    ["Bhairab", "ভৈরব", 3400, 82, 16, 250],
    ["Shaistaganj", "শায়েস্তাগঞ্জ", 6500, 156, 23, 300],
    ["Sylhet", "সিলেট", 10060, 240, 0, 350],
  ]),
  route("sunamganj", "Dhaka → Sunamganj", "ঢাকা → সুনামগঞ্জ", "wetland", 9500, 305, 181, [
    ["Mohakhali", "মহাখালী", 60, 0, 38, 0],
    ["Bhairab", "ভৈরব", 2550, 82, 17, 230],
    ["Sylhet", "সিলেট", 7480, 240, 24, 450],
    ["Sunamganj", "সুনামগঞ্জ", 9560, 305, 0, 220],
  ]),
  route("khagrachari", "Dhaka → Khagrachari", "ঢাকা → খাগড়াছড়ি", "hills", 11000, 285, 199, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 35, 0],
    ["Cumilla", "কুমিল্লা", 5790, 150, 20, 300],
    ["Feni", "ফেনী", 7900, 205, 15, 220],
    ["Ramgarh", "রামগড়", 9650, 250, 17, 290],
    ["Khagrachari", "খাগড়াছড়ি", 11060, 285, 0, 260],
  ]),
  route("rangamati", "Dhaka → Rangamati", "ঢাকা → রাঙামাটি", "lake", 11500, 355, 227, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 36, 0],
    ["Cumilla", "কুমিল্লা", 4860, 150, 16, 300],
    ["Chattogram", "চট্টগ্রাম", 9230, 285, 25, 500],
    ["Rangamati", "রাঙামাটি", 11560, 355, 0, 330],
  ]),
  route("bandarban", "Dhaka → Bandarban", "ঢাকা → বান্দরবান", "hills", 12000, 375, 263, [
    ["Sayedabad", "সায়েদাবাদ", 60, 0, 37, 0],
    ["Cumilla", "কুমিল্লা", 4800, 150, 18, 300],
    ["Chattogram", "চট্টগ্রাম", 9120, 285, 23, 500],
    ["Keranihat", "কেরানীহাট", 10700, 335, 15, 170],
    ["Bandarban", "বান্দরবান", 12060, 375, 0, 240],
  ]),
];

export function fare(route: Route, from: number, to: number): number {
  if (from < 0 || to <= from || to >= route.stops.length) return 0;
  let total = 0;
  for (let i = from + 1; i <= to; i++) total += route.stops[i].fare;
  return total;
}

export function isFillingStation(s: number, routeLength: number): boolean {
  if (s < 1200 || s > routeLength - 600) return false;
  return Math.abs(((s - 1500) % 3600 + 3600) % 3600) < 35;
}

export function isPoliceCheckpoint(s: number, routeLength: number): boolean {
  if (s < 900 || s > routeLength - 600) return false;
  return Math.abs(((s - 2100) % 3200 + 3200) % 3200) < 18;
}

export function isSpeedBreaker(s: number, routeLength: number): boolean {
  if (s < 500 || s > routeLength - 400) return false;
  return Math.abs(((s - 900) % 1400 + 1400) % 1400) < 10;
}

export function isTollPlaza(s: number, routeLength: number): boolean {
  if (s < 2000 || s > routeLength - 1500) return false;
  return Math.abs(((s - 4000) % 6500 + 6500) % 6500) < 22;
}

export function isRoadFight(s: number, routeLength: number): boolean {
  if (s < 1000 || s > routeLength - 600) return false;
  return Math.abs(((s - 2600) % 4200 + 4200) % 4200) < 22;
}
