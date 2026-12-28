import type { BackgroundMode } from "imprintqr";

export interface Preferences {
  details: boolean;
  color: string;
  background: BackgroundMode;
  editable: boolean;
  scale: number;
}

export const defaults: Preferences = {
  details: false,
  color: "#202020",
  background: "outline",
  editable: true,
  scale: 16,
};

export const scales = [8, 16, 24];
export const validColor = /^#[a-f0-9]{6}$/i;
const key = "imprintqr.preferences";

export function readPreferences(): Preferences {
  try {
    const value = JSON.parse(localStorage.getItem(key) ?? "{}");
    return {
      details:
        typeof value?.details === "boolean"
          ? value.details
          : localStorage.getItem("imprintqr.details") === "yes",
      color: typeof value?.color === "string" && validColor.test(value.color) ? value.color : defaults.color,
      background: ["block", "lines", "outline"].includes(value?.background)
        ? value.background
        : defaults.background,
      editable: typeof value?.editable === "boolean" ? value.editable : defaults.editable,
      scale: scales.includes(value?.scale) ? value.scale : defaults.scale,
    };
  } catch {
    return defaults;
  }
}

export function savePreferences(value: Preferences) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;
  }
}
