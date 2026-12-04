import type { Bucket, Filters, Kpis, StatusCount, TimePoint, Vehicle, Weather } from "./types";
import { periodQuery, vehicleQuery } from "./query";

const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function get<T>(path: string, fetchImpl: typeof fetch = fetch): Promise<T> {
  const res = await fetchImpl(`${BASE}${path}`, { headers: { Accept: "application/json" } });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = ((await res.json()) as { detail?: string }).detail ?? detail;
    } catch {
      /* body is not JSON */
    }
    throw new ApiError(res.status, String(detail));
  }
  return (await res.json()) as T;
}

export interface Dashboard {
  kpis: Kpis;
  vehicles: Vehicle[];
  battery: Bucket[];
  ranges: Bucket[];
  status: StatusCount[];
  series: TimePoint[];
  weather: Weather | null;
  types: string[];
}

export async function loadDashboard(f: Filters, fetchImpl: typeof fetch = fetch): Promise<Dashboard> {
  const q = vehicleQuery(f);
  const [kpis, vehicles, battery, ranges, status, series, types, weather] = await Promise.all([
    get<Kpis>(`/kpis${q}`, fetchImpl),
    get<{ items: Vehicle[] }>(`/vehicles${q}`, fetchImpl).then((r) => r.items),
    get<Bucket[]>(`/stats/battery-distribution${q}`, fetchImpl),
    get<Bucket[]>(`/stats/range-distribution${q}`, fetchImpl),
    get<StatusCount[]>(`/stats/status${q}`, fetchImpl),
    get<TimePoint[]>(`/timeseries${periodQuery(f.periodHours)}`, fetchImpl),
    get<string[]>(`/vehicle-types`, fetchImpl),
    get<Weather>(`/weather/latest`, fetchImpl).catch((e: unknown) => {
      if (e instanceof ApiError && e.status === 404) return null;
      throw e;
    }),
  ]);
  return { kpis, vehicles, battery, ranges, status, series, weather, types };
}
