import { useCallback, useEffect, useRef, useState } from "react";
import { Clock } from "reicon-react";
import { KpiGrid } from "./components/KpiGrid";
import { FilterBar } from "./components/FilterBar";
import { VehicleMap } from "./components/VehicleMap";
import { Charts } from "./components/Charts";
import { loadDashboard, type Dashboard } from "./lib/api";
import { DEFAULT_FILTERS } from "./lib/query";
import { ageMinutes, formatDateTime, formatNumber } from "./lib/format";
import type { Filters } from "./lib/types";

const REFRESH_MS = 60_000;

export default function App() {
  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const requestId = useRef(0);

  const refresh = useCallback(async () => {
    const id = ++requestId.current;
    setLoading(true);
    try {
      const next = await loadDashboard(filters);
      if (id === requestId.current) {
        setData(next);
        setError(null);
      }
    } catch (e) {
      if (id === requestId.current) setError(e instanceof Error ? e.message : "Erreur inconnue");
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const timer = window.setInterval(() => void refresh(), REFRESH_MS);
    return () => window.clearInterval(timer);
  }, [autoRefresh, refresh]);

  const last = data?.kpis.last_ingestion ?? null;
  const age = ageMinutes(last?.snapshot_ts);

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>Urban Mobility Intelligence</h1>
          <p className="subtitle">Vélos Dott en libre-service à Paris, enrichis par la météo Open-Meteo</p>
        </div>
        <div className="freshness" title="Date de la dernière ingestion du pipeline ETL">
          <Clock size={18} />
          <div>
            <span>Dernière ingestion</span>
            <strong>{formatDateTime(last?.snapshot_ts)}</strong>
            {age !== null && (
              <small className={age > 15 ? "stale" : ""}>
                il y a {age} min, {last?.status}
              </small>
            )}
          </div>
          {data?.weather && (
            <div className="weather">
              <span>Météo</span>
              <strong>{formatNumber(data.weather.temperature_c, 1, "°C")}</strong>
              <small>
                {formatNumber(data.weather.humidity_pct, 0, "%")} hum., {formatNumber(data.weather.wind_kmh, 0, "km/h")}
              </small>
            </div>
          )}
        </div>
      </header>

      <FilterBar
        filters={filters}
        types={data?.types ?? []}
        onChange={setFilters}
        onRefresh={() => void refresh()}
        autoRefresh={autoRefresh}
        onAutoRefresh={setAutoRefresh}
        loading={loading}
      />

      {error && (
        <p className="error" role="alert">
          Impossible de charger les données : {error}
        </p>
      )}

      {data && (
        <>
          <KpiGrid kpis={data.kpis} />
          <p className="note">
            La disponibilité est une estimation (véhicule ni désactivé ni réservé), pas une garantie commerciale.{" "}
            {formatNumber(data.vehicles.length)} véhicules affichés.
          </p>
          <VehicleMap vehicles={data.vehicles} />
          <Charts battery={data.battery} ranges={data.ranges} status={data.status} series={data.series} />
        </>
      )}
      {!data && !error && <p className="note">Chargement des données...</p>}
    </div>
  );
}
