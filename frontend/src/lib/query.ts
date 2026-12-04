import type { Filters } from "./types";

export const DEFAULT_FILTERS: Filters = {
  batteryMax: null,
  batteryMin: null,
  rangeMin: null,
  rangeMax: null,
  availability: "all",
  vehicleType: "",
  periodHours: 24,
};

export const CRITICAL_PRESET: Partial<Filters> = { batteryMin: null, batteryMax: 20 };

/** Build the query string shared by /kpis, /vehicles and /stats endpoints. */
export function vehicleQuery(f: Filters): string {
  const params = new URLSearchParams();
  if (f.batteryMin !== null) params.set("battery_min", String(f.batteryMin));
  if (f.batteryMax !== null) params.set("battery_max", String(f.batteryMax));
  if (f.rangeMin !== null) params.set("range_min", String(f.rangeMin));
  if (f.rangeMax !== null) params.set("range_max", String(f.rangeMax));
  if (f.availability !== "all") params.set("available", String(f.availability === "available"));
  if (f.vehicleType) params.set("vehicle_type", f.vehicleType);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function periodQuery(hours: number, now: Date = new Date()): string {
  if (hours <= 0) return "";
  const start = new Date(now.getTime() - hours * 3600_000);
  return `?start=${encodeURIComponent(start.toISOString())}`;
}

export function parseNumber(value: string): number | null {
  if (value.trim() === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? n : null;
}
