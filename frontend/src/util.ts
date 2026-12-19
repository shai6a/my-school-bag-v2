const TZ = "Asia/Jerusalem";
export const HEB_DAYS = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"];

/** Today's date (YYYY-MM-DD) in Asia/Jerusalem, regardless of the device timezone. */
export function todayIL(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
}
export function addDays(iso: string, n: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + n));
  return dt.toISOString().slice(0, 10);
}
export function dayName(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return HEB_DAYS[new Date(Date.UTC(y, m - 1, d)).getUTCDay()];
}
export function fmtDate(iso: string): string {
  const [y, m, d] = iso.split("-");
  return `${d}.${m}.${y}`;
}
export function fmtTime(isoDateTime: string): string {
  try {
    return new Intl.DateTimeFormat("he-IL", { timeZone: TZ, hour: "2-digit", minute: "2-digit", day: "2-digit", month: "2-digit" })
      .format(new Date(isoDateTime));
  } catch { return isoDateTime; }
}
export function load<T>(key: string, fallback: T): T {
  try { const v = localStorage.getItem(key); return v ? (JSON.parse(v) as T) : fallback; } catch { return fallback; }
}
export function save(key: string, value: unknown): void {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage full / private mode */ }
}
