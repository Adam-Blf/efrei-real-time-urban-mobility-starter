import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import type { Vehicle } from "../lib/types";
import { batteryColor, LEVEL_COLORS, LEVEL_LABELS } from "../lib/battery";
import { formatDateTime, formatNumber } from "../lib/format";

const PARIS: [number, number] = [48.8566, 2.3522];

function statusLabel(v: Vehicle): string {
  if (v.is_disabled) return "Désactivé";
  if (v.is_reserved) return "Réservé";
  return "Disponible (estimé)";
}

export function VehicleMap({ vehicles }: { vehicles: Vehicle[] }) {
  return (
    <section className="panel map-panel" aria-label="Carte des véhicules">
      <header className="panel-head">
        <h2>Carte de Paris</h2>
        <ul className="legend">
          {(["critical", "low", "ok"] as const).map((l) => (
            <li key={l}><span style={{ background: LEVEL_COLORS[l] }} />{LEVEL_LABELS[l]}</li>
          ))}
        </ul>
      </header>
      <MapContainer center={PARIS} zoom={12} preferCanvas className="map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {vehicles.map((v) => (
          <CircleMarker key={v.bike_id} center={[v.lat, v.lon]} radius={4}
            pathOptions={{ color: batteryColor(v.battery_pct), fillOpacity: 0.85, weight: 1 }}>
            <Popup>
              <dl className="vehicle-card">
                <dt>Identifiant</dt><dd>{v.bike_id.slice(0, 8)}</dd>
                <dt>Type</dt><dd>{v.vehicle_type_id}</dd>
                <dt>Batterie</dt><dd>{formatNumber(v.battery_pct, 0, "%")}</dd>
                <dt>Autonomie</dt><dd>{formatNumber(v.range_km, 1, "km")}</dd>
                <dt>Statut</dt><dd>{statusLabel(v)}</dd>
                <dt>Remontée</dt><dd>{formatDateTime(v.last_reported)}</dd>
              </dl>
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
    </section>
  );
}
