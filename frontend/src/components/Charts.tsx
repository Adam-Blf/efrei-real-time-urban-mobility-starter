import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Bucket, StatusCount, TimePoint } from "../lib/types";
import { LEVEL_COLORS } from "../lib/battery";
import { formatTime } from "../lib/format";

const BATTERY_COLORS = [LEVEL_COLORS.critical, LEVEL_COLORS.low, LEVEL_COLORS.ok, LEVEL_COLORS.ok, LEVEL_COLORS.ok];
const STATUS_COLORS: Record<string, string> = { available: "#1f6feb", reserved: "#8250df", disabled: "#57606a" };
const STATUS_LABELS: Record<string, string> = { available: "Disponibles", reserved: "Réservés", disabled: "Désactivés" };

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="panel chart">
      <h2>{title}</h2>
      <div className="chart-body">
        <ResponsiveContainer width="100%" height="100%">{children as React.ReactElement}</ResponsiveContainer>
      </div>
    </section>
  );
}

interface Props {
  battery: Bucket[];
  ranges: Bucket[];
  status: StatusCount[];
  series: TimePoint[];
}

export function Charts({ battery, ranges, status, series }: Props) {
  const points = series.map((p) => ({ ...p, time: formatTime(p.snapshot_ts) }));
  const pie = status.map((s) => ({ ...s, name: STATUS_LABELS[s.status] ?? s.status }));
  return (
    <div className="charts">
      <Panel title="Répartition des niveaux de batterie">
        <BarChart data={battery}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="bucket" /><YAxis allowDecimals={false} /><Tooltip />
          <Bar dataKey="count" name="Véhicules">
            {battery.map((b, i) => <Cell key={b.bucket} fill={BATTERY_COLORS[i] ?? LEVEL_COLORS.ok} />)}
          </Bar>
        </BarChart>
      </Panel>
      <Panel title="Distribution des autonomies">
        <BarChart data={ranges}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="bucket" /><YAxis allowDecimals={false} /><Tooltip />
          <Bar dataKey="count" name="Véhicules" fill="#1f6feb" />
        </BarChart>
      </Panel>
      <Panel title="Répartition des statuts">
        <PieChart>
          <Pie data={pie} dataKey="count" nameKey="name" innerRadius="55%" outerRadius="85%" label>
            {pie.map((s) => <Cell key={s.status} fill={STATUS_COLORS[s.status] ?? "#8a8f98"} />)}
          </Pie>
          <Tooltip />
        </PieChart>
      </Panel>
      <Panel title="Évolution de la batterie moyenne (%)">
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" minTickGap={24} /><YAxis domain={["auto", "auto"]} /><Tooltip />
          <Line type="monotone" dataKey="avg_battery" name="Batterie moyenne" stroke="#12a150" dot={false} strokeWidth={2} />
        </LineChart>
      </Panel>
      <Panel title="Évolution des véhicules critiques">
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" minTickGap={24} /><YAxis allowDecimals={false} /><Tooltip />
          <Line type="monotone" dataKey="critical" name="Critiques" stroke={LEVEL_COLORS.critical} dot={false} strokeWidth={2} />
        </LineChart>
      </Panel>
      <Panel title="Évolution des véhicules disponibles">
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" minTickGap={24} /><YAxis allowDecimals={false} /><Tooltip />
          <Line type="monotone" dataKey="available" name="Disponibles" stroke="#1f6feb" dot={false} strokeWidth={2} />
        </LineChart>
      </Panel>
      <Panel title="Température à Paris (°C)">
        <LineChart data={points}>
          <CartesianGrid strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="time" minTickGap={24} /><YAxis domain={["auto", "auto"]} /><Tooltip />
          <Line type="monotone" dataKey="temperature_c" name="Température" stroke="#8250df" dot={false} strokeWidth={2} />
        </LineChart>
      </Panel>
    </div>
  );
}
