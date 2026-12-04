import type { BatteryLevel } from "./types";

export const CRITICAL = 20;
export const LOW = 40;

export const LEVEL_COLORS: Record<BatteryLevel, string> = {
  critical: "#d92d20",
  low: "#e8770b",
  ok: "#12a150",
  unknown: "#8a8f98",
};

export const LEVEL_LABELS: Record<BatteryLevel, string> = {
  critical: "Critique (< 20 %)",
  low: "Faible (20 à 40 %)",
  ok: "Correct (40 % et plus)",
  unknown: "Inconnue",
};

export function batteryLevel(pct: number | null | undefined): BatteryLevel {
  if (pct === null || pct === undefined || Number.isNaN(pct)) return "unknown";
  if (pct < CRITICAL) return "critical";
  if (pct < LOW) return "low";
  return "ok";
}

export function batteryColor(pct: number | null | undefined): string {
  return LEVEL_COLORS[batteryLevel(pct)];
}
