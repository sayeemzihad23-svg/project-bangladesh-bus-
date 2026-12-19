export type Language = "en" | "bn";
const KEY = "buhbs.settings.v1";

export function loadLanguage(): Language {
  try {
    return localStorage.getItem(KEY) === "bn" ? "bn" : "en";
  } catch {
    return "en";
  }
}

export function saveLanguage(language: Language): void {
  try {
    localStorage.setItem(KEY, language);
  } catch {
    // Continue without persistence when storage is blocked.
  }
}
