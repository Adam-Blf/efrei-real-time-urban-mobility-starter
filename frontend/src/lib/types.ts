export type BatteryLevel = "critical" | "low" | "ok" | "unknown";

export interface IngestionInfo {
  snapshot_ts: string;
  status: string;
  vehicles: number;
  duration_s: number;
  error: string | null;
}

export interface Kpis {
  total: number;
  available: number;
  disabled: number;
  reserved: number;
  critical: number;
  low: number;
  avg_battery: number | null;
  avg_range_km: number | null;
  snapshot_ts: string | null;
  last_ingestion: IngestionInfo | null;
}

export interface Vehicle {
  bike_id: string;
  snapshot_ts: string;
  vehicle_type_id: string;
  lat: number;
  lon: number;
  battery_pct: number | null;
  range_km: number | null;
  is_disabled: boolean;
  is_reserved: boolean;
  is_available_est: boolean;
  last_reported: string | null;
  battery_level: BatteryLevel;
}

export interface Bucket {
  bucket: string;
  count: number;
}

export interface StatusCount {
  status: string;
  count: number;
}

export interface TimePoint {
  snapshot_ts: string;
  total: number;
  available: number;
  critical: number;
  low: number;
  avg_battery: number | null;
  avg_range_km: number | null;
  temperature_c: number | null;
}

export interface Weather {
  temperature_c: number | null;
  humidity_pct: number | null;
  precipitation_mm: number | null;
  wind_kmh: number | null;
  observed_at: string | null;
}

export interface Filters {
  batteryMax: number | null;
  batteryMin: number | null;
  rangeMin: number | null;
  rangeMax: number | null;
  availability: "all" | "available" | "unavailable";
  vehicleType: string;
  periodHours: number;
}
