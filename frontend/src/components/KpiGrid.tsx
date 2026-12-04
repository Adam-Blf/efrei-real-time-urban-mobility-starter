import { AlertTriangle, Battery, Bicycle } from "reicon-react";
import type { Kpis } from "../lib/types";
import { formatNumber } from "../lib/format";

interface Props {
  kpis: Kpis;
}

export function KpiGrid({ kpis }: Props) {
  const items = [
    { label: "Véhicules", value: formatNumber(kpis.total), icon: <Bicycle size={18} /> },
    { label: "Disponibles (estimés)", value: formatNumber(kpis.available), icon: <Bicycle size={18} /> },
    { label: "Batterie moyenne", value: formatNumber(kpis.avg_battery, 1, "%"), icon: <Battery size={18} /> },
    { label: "Critiques < 20 %", value: formatNumber(kpis.critical), icon: <AlertTriangle size={18} />, tone: "critical" },
    { label: "Faibles 20 à 40 %", value: formatNumber(kpis.low), icon: <Battery size={18} />, tone: "low" },
    { label: "Désactivés", value: formatNumber(kpis.disabled) },
    { label: "Réservés", value: formatNumber(kpis.reserved) },
    { label: "Autonomie moyenne", value: formatNumber(kpis.avg_range_km, 1, "km") },
  ];
  return (
    <section className="kpis" aria-label="Indicateurs clés">
      {items.map((k) => (
        <article key={k.label} className={`kpi ${k.tone ?? ""}`}>
          <span className="kpi-label">
            {k.icon}
            {k.label}
          </span>
          <strong className="kpi-value">{k.value}</strong>
        </article>
      ))}
    </section>
  );
}
