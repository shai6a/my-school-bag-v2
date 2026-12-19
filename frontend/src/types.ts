export interface Lesson {
  date: string; day: string; lesson_number: number | null;
  start_time: string | null; end_time: string | null;
  subject: string | null; topic: string | null; equipment: string | null;
  homework: string | null; notes: string | null; homework_explicit_none: boolean; raw: string;
}
export interface ChecklistItem {
  id: string; name: string; category: string;
  sources: { lesson_number: number | null; subject: string | null; original_text: string | null }[];
}
export interface ChecklistCategory { key: string; emoji: string; title: string; items: ChecklistItem[] }
export type DayStatus = "ok" | "not_published" | "holiday" | "no_lessons" | "no_column" | "unavailable" | "error";
export interface DayData {
  status: DayStatus; message: string | null; requested_date: string; day_name: string;
  fetched_at: string; source_url: string; class_name: string;
  lessons: Lesson[]; homework: { lesson_number: number | null; subject: string | null; text: string }[];
  notes: { lesson_number: number | null; subject: string | null; text: string }[];
  checklist: { total: number; categories: ChecklistCategory[] };
  content_hash?: string; holiday_text?: string; stale?: boolean; changed_since_last_check?: boolean;
  displayed_week?: { start: string; end: string };
}
