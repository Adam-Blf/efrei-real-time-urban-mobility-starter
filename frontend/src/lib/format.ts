/** Server timestamps are UTC; naive ISO strings (no offset) are treated as UTC. */
export function toDate(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const hasZone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(iso);
  const d = new Date(hasZone ? iso : `${iso}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function formatDateTime(iso: string | null | undefined): string {
  const d = toDate(iso);
  if (!d) return "inconnue";
  return d.toLocaleString("fr-FR", { timeZone: "Europe/Paris", dateStyle: "short", timeStyle: "medium" });
}

export function formatTime(iso: string): string {
  const d = toDate(iso);
  return d ? d.toLocaleTimeString("fr-FR", { timeZone: "Europe/Paris", hour: "2-digit", minute: "2-digit" }) : "";
}

export function formatNumber(n: number | null | undefined, digits = 0, unit = ""): string {
  if (n === null || n === undefined) return "n/d";
  const s = n.toLocaleString("fr-FR", { maximumFractionDigits: digits, minimumFractionDigits: digits });
  return unit ? `${s} ${unit}` : s;
}

export function ageMinutes(iso: string | null | undefined, now: Date = new Date()): number | null {
  const d = toDate(iso);
  return d ? Math.max(0, Math.round((now.getTime() - d.getTime()) / 60000)) : null;
}
