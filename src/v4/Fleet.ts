export type CoachKind = "local" | "business" | "sleeper" | "double";

export interface Coach {
  id: CoachKind;
  en: string;
  bn: string;
  length: number;
  width: number;
  height: number;
  wheelbase: number;
  mass: number;
  axleCount: number;
  capacity: number;
  torque: number;
  brake: number;
  maxSpeed: number;
  fuel: number;
  roll: number;
  damping: number;
  body: number;
  accent: number;
  secondary: number;
  glass: number;
}

export const COACHES: Coach[] = [
  { id: "local", en: "Standard Non-AC • 40", bn: "নন-এসি লোকাল • ৪০", length: 12, width: 2.5, height: 3.55, wheelbase: 6.1, mass: 13200, axleCount: 2, capacity: 40, torque: 1400, brake: 81000, maxSpeed: 105, fuel: 240, roll: 1, damping: 6.8, body: 0x08734f, accent: 0xd63d35, secondary: 0xf0d39a, glass: 0x31505a },
  { id: "business", en: "AC Business Class • 44", bn: "এসি বিজনেস ক্লাস • ৪৪", length: 12.6, width: 2.55, height: 3.85, wheelbase: 6.45, mass: 14700, axleCount: 2, capacity: 44, torque: 1680, brake: 94000, maxSpeed: 115, fuel: 300, roll: 0.82, damping: 9, body: 0xe6e9e7, accent: 0x164c96, secondary: 0x388fb8, glass: 0x143347 },
  { id: "sleeper", en: "Multi-Axle Sleeper • 52", bn: "মাল্টি-এক্সেল স্লিপার • ৫২", length: 14.5, width: 2.55, height: 4.05, wheelbase: 7.2, mass: 17500, axleCount: 3, capacity: 52, torque: 2050, brake: 112000, maxSpeed: 125, fuel: 365, roll: 0.95, damping: 9.8, body: 0x162b43, accent: 0xb98b43, secondary: 0x556c89, glass: 0x071720 },
  { id: "double", en: "Luxury Double-Decker • 64", bn: "লাক্সারি ডাবল ডেকার • ৬৪", length: 14, width: 2.55, height: 4.6, wheelbase: 6.95, mass: 19500, axleCount: 3, capacity: 64, torque: 2000, brake: 116000, maxSpeed: 105, fuel: 390, roll: 1.52, damping: 6.3, body: 0x87283e, accent: 0xf1c164, secondary: 0xe9dcc6, glass: 0x172a3e },
];
