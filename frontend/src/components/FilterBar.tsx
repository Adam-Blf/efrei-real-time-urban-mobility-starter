import { AlertTriangle, ArrowDottedRotateAnticlockwise } from "reicon-react";
import type { Filters } from "../lib/types";
import { CRITICAL_PRESET, DEFAULT_FILTERS, parseNumber } from "../lib/query";

interface Props {
  filters: Filters;
  types: string[];
  onChange: (f: Filters) => void;
  onRefresh: () => void;
  autoRefresh: boolean;
  onAutoRefresh: (v: boolean) => void;
  loading: boolean;
}

export function FilterBar({ filters, types, onChange, onRefresh, autoRefresh, onAutoRefresh, loading }: Props) {
  const set = (patch: Partial<Filters>) => onChange({ ...filters, ...patch });
  const criticalOn = filters.batteryMax === 20 && filters.batteryMin === null;
  return (
    <section className="filters" aria-label="Filtres">
      <button
        type="button"
        className={`btn-critical ${criticalOn ? "active" : ""}`}
        onClick={() => onChange(criticalOn ? { ...filters, batteryMax: null } : { ...filters, ...CRITICAL_PRESET })}
      >
        <AlertTriangle size={16} />
        {criticalOn ? "Voir toute la flotte" : "Voir les vélos à recharger (< 20 %)"}
      </button>
      <label>
        Batterie min (%)
        <input type="number" min={0} max={100} value={filters.batteryMin ?? ""}
          onChange={(e) => set({ batteryMin: parseNumber(e.target.value) })} />
      </label>
      <label>
        Batterie max (%)
        <input type="number" min={0} max={100} value={filters.batteryMax ?? ""}
          onChange={(e) => set({ batteryMax: parseNumber(e.target.value) })} />
      </label>
      <label>
        Autonomie min (km)
        <input type="number" min={0} value={filters.rangeMin ?? ""}
          onChange={(e) => set({ rangeMin: parseNumber(e.target.value) })} />
      </label>
      <label>
        Autonomie max (km)
        <input type="number" min={0} value={filters.rangeMax ?? ""}
          onChange={(e) => set({ rangeMax: parseNumber(e.target.value) })} />
      </label>
      <label>
        Disponibilité
        <select value={filters.availability}
          onChange={(e) => set({ availability: e.target.value as Filters["availability"] })}>
          <option value="all">Toutes</option>
          <option value="available">Disponibles (estimé)</option>
          <option value="unavailable">Indisponibles</option>
        </select>
      </label>
      <label>
        Type
        <select value={filters.vehicleType} onChange={(e) => set({ vehicleType: e.target.value })}>
          <option value="">Tous</option>
          {types.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
      </label>
      <label>
        Période
        <select value={filters.periodHours} onChange={(e) => set({ periodHours: Number(e.target.value) })}>
          <option value={1}>1 h</option>
          <option value={6}>6 h</option>
          <option value={24}>24 h</option>
          <option value={168}>7 jours</option>
          <option value={0}>Tout l'historique</option>
        </select>
      </label>
      <div className="filter-actions">
        <button type="button" className="btn-ghost" onClick={() => onChange(DEFAULT_FILTERS)}>Réinitialiser</button>
        <button type="button" className="btn-primary" onClick={onRefresh} disabled={loading}>
          <ArrowDottedRotateAnticlockwise size={16} />
          {loading ? "Mise à jour..." : "Actualiser les données"}
        </button>
        <label className="toggle">
          <input type="checkbox" checked={autoRefresh} onChange={(e) => onAutoRefresh(e.target.checked)} />
          Auto (60 s)
        </label>
      </div>
    </section>
  );
}
