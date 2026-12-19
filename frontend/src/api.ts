import { DayData } from "./types";
import { load, save } from "./util";

export async function fetchDay(date: string | null, refresh = false): Promise<{ data: DayData; offline: boolean }> {
  const qs = new URLSearchParams();
  if (date) qs.set("date", date);
  if (refresh) qs.set("refresh", "1");
  const cacheKey = `msb.day.${date ?? "default"}`;
  try {
    const res = await fetch(`/api/day?${qs.toString()}`, { cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = (await res.json()) as DayData;
    if (data.status !== "error") save(cacheKey, data);
    return { data, offline: false };
  } catch (e) {
    const cached = load<DayData | null>(cacheKey, null);
    if (cached) return { data: cached, offline: true };
    throw e;
  }
}
