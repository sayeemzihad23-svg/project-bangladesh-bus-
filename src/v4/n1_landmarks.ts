// Real-world N1 (Dhaka-Cumilla-Chattogram) landmarks mapped by distance in meters
export type LandmarkType = "flyover" | "bridge" | "toll" | "gantry";

export interface N1Landmark {
  nameBn: string;
  nameEn: string;
  type: LandmarkType;
  startM: number;
  endM: number;
  subText?: string;
}

export const N1_LANDMARKS: N1Landmark[] = [
  {
    nameBn: "যাত্রাবাড়ী / মেয়র হানিফ ফ্লাইওভার",
    nameEn: "Jatrabari / Mayor Hanif Flyover",
    type: "flyover",
    startM: 150,
    endM: 1950,
    subText: "ঢাকা - কুমিল্লা - চট্টগ্রাম"
  },
  {
    nameBn: "সাইনবোর্ড / শনির আখড়া",
    nameEn: "Signboard / Shonir Akhra",
    type: "gantry",
    startM: 3400,
    endM: 3500,
    subText: "কুমিল্লা ৯২ কি.মি."
  },
  {
    nameBn: "কাঁচপুর ব্রিজ (শীতলক্ষ্যা)",
    nameEn: "Kanchpur Bridge",
    type: "bridge",
    startM: 8200,
    endM: 9000,
    subText: "কাঁচপুর • নারায়ণগঞ্জ"
  },
  {
    nameBn: "মেঘনা ব্রিজ ও টোল প্লাজা",
    nameEn: "Meghna Bridge & Toll Plaza",
    type: "toll",
    startM: 23800,
    endM: 24100,
    subText: "মেঘনা টোল প্লাজা"
  },
  {
    nameBn: "মেঘনা ব্রিজ",
    nameEn: "Meghna Bridge",
    type: "bridge",
    startM: 24100,
    endM: 25400,
    subText: "মেঘনা নদী"
  },
  {
    nameBn: "মেঘনা-গোমতী ব্রিজ (দাউদকান্দি)",
    nameEn: "Meghna-Gumti Bridge",
    type: "bridge",
    startM: 39500,
    endM: 41000,
    subText: "দাউদকান্দি • কুমিল্লা"
  },
  {
    nameBn: "কুমিল্লা বিশ্বরোড",
    nameEn: "Cumilla Bishwa Road",
    type: "gantry",
    startM: 94500,
    endM: 95000,
    subText: "কুমিল্লা • স্বাগতম"
  }
];
