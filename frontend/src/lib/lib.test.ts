import { describe, expect, it, vi } from "vitest";
import { batteryColor, batteryLevel, LEVEL_COLORS } from "./battery";
import { CRITICAL_PRESET, DEFAULT_FILTERS, parseNumber, periodQuery, vehicleQuery } from "./query";
import { ageMinutes, formatDateTime, formatNumber, formatTime, toDate } from "./format";
import { ApiError, loadDashboard } from "./api";

describe("battery thresholds", () => {
  it.each([
    [5, "critical"], [19.9, "critical"], [20, "low"], [39.9, "low"], [40, "ok"], [100, "ok"],
    [null, "unknown"], [undefined, "unknown"], [Number.NaN, "unknown"],
  ])("%s -> %s", (pct, level) => {
    expect(batteryLevel(pct as number | null)).toBe(level);
  });

  it("maps colors (rouge, orange, vert)", () => {
    expect(batteryColor(10)).toBe(LEVEL_COLORS.critical);
    expect(batteryColor(30)).toBe(LEVEL_COLORS.low);
    expect(batteryColor(80)).toBe(LEVEL_COLORS.ok);
  });
});

describe("query building", () => {
  it("is empty for default filters", () => {
    expect(vehicleQuery(DEFAULT_FILTERS)).toBe("");
  });
  it("encodes the critical use case", () => {
    expect(vehicleQuery({ ...DEFAULT_FILTERS, ...CRITICAL_PRESET })).toBe("?battery_max=20");
  });
  it("encodes every filter", () => {
    const q = vehicleQuery({
      ...DEFAULT_FILTERS, batteryMin: 10, batteryMax: 50, rangeMin: 5, rangeMax: 30,
      availability: "unavailable", vehicleType: "dott_bicycle",
    });
    expect(q).toBe("?battery_min=10&battery_max=50&range_min=5&range_max=30&available=false&vehicle_type=dott_bicycle");
    expect(vehicleQuery({ ...DEFAULT_FILTERS, availability: "available" })).toBe("?available=true");
  });
  it("builds the period start", () => {
    const now = new Date("2026-12-04T12:00:00Z");
    expect(periodQuery(1, now)).toBe(`?start=${encodeURIComponent("2026-12-04T11:00:00.000Z")}`);
    expect(periodQuery(0, now)).toBe("");
  });
  it("parses numbers", () => {
    expect(parseNumber("")).toBeNull();
    expect(parseNumber(" 12 ")).toBe(12);
    expect(parseNumber("abc")).toBeNull();
  });
});

describe("format helpers", () => {
  it("treats naive ISO as UTC", () => {
    expect(toDate("2026-12-04T12:00:00")?.toISOString()).toBe("2026-12-04T12:00:00.000Z");
    expect(toDate("2026-12-04T12:00:00+01:00")?.toISOString()).toBe("2026-12-04T11:00:00.000Z");
    expect(toDate(null)).toBeNull();
    expect(toDate("nope")).toBeNull();
  });
  it("formats in Paris time", () => {
    expect(formatDateTime("2026-12-04T12:00:00Z")).toContain("13:00:00");
    expect(formatDateTime(null)).toBe("inconnue");
    expect(formatTime("2026-12-04T12:05:00Z")).toBe("13:05");
    expect(formatTime("bad")).toBe("");
  });
  it("formats numbers and ages", () => {
    expect(formatNumber(null)).toBe("n/d");
    expect(formatNumber(54.42, 1, "%")).toBe("54,4 %");
    expect(formatNumber(5052)).toMatch(/^5\s?052$/u);
    expect(ageMinutes("2026-12-04T12:00:00Z", new Date("2026-12-04T12:10:00Z"))).toBe(10);
    expect(ageMinutes(null)).toBeNull();
  });
});

function fakeFetch(routes: Record<string, { status?: number; body: unknown }>) {
  return vi.fn(async (url: string) => {
    const path = url.replace("/api/v1", "").split("?")[0];
    const route = routes[path] ?? { status: 500, body: { detail: "boom" } };
    const body = typeof route.body === "string" ? route.body : JSON.stringify(route.body);
    return new Response(body, { status: route.status ?? 200 });
  }) as unknown as typeof fetch;
}

const ok = {
  "/kpis": { body: { total: 2 } },
  "/vehicles": { body: { count: 1, items: [{ bike_id: "b1" }] } },
  "/stats/battery-distribution": { body: [] },
  "/stats/range-distribution": { body: [] },
  "/stats/status": { body: [] },
  "/timeseries": { body: [] },
  "/vehicle-types": { body: ["dott_bicycle"] },
  "/weather/latest": { body: { temperature_c: 8 } },
};

describe("loadDashboard", () => {
  it("aggregates every endpoint", async () => {
    const d = await loadDashboard(DEFAULT_FILTERS, fakeFetch(ok));
    expect(d.kpis.total).toBe(2);
    expect(d.vehicles).toHaveLength(1);
    expect(d.weather?.temperature_c).toBe(8);
    expect(d.types).toEqual(["dott_bicycle"]);
  });
  it("tolerates missing weather (404)", async () => {
    const d = await loadDashboard(DEFAULT_FILTERS, fakeFetch({ ...ok, "/weather/latest": { status: 404, body: { detail: "none" } } }));
    expect(d.weather).toBeNull();
  });
  it("surfaces API errors with their detail", async () => {
    const down = { ...ok, "/kpis": { status: 503, body: { detail: "Database down" } } };
    await expect(loadDashboard(DEFAULT_FILTERS, fakeFetch(down))).rejects.toThrow("Database down");
    const notJson = { ...ok, "/weather/latest": { status: 500, body: "not json" } };
    await expect(loadDashboard(DEFAULT_FILTERS, fakeFetch(notJson))).rejects.toBeInstanceOf(ApiError);
  });
});
