import { useCallback, useEffect, useRef, useState } from "react";
import { fetchDay } from "./api";
import { Checklist } from "./Checklist";
import { ParentSettings } from "./ParentSettings";
import { DayData } from "./types";
import { addDays, dayName, fmtDate, fmtTime, load, save, todayIL } from "./util";

const POLL_MS = 10 * 60 * 1000;
const SUBJECT_EMOJI: [RegExp, string][] = [
  [/עברית|שפה/, "📖"], [/מתמטיקה|חשבון/, "🔢"], [/אנגלית/, "🇬🇧"], [/תנ"ך|תנ״ך/, "📜"],
  [/מדע|טכנולוגיה/, "🔬"], [/חינוך גופני|חנ"ג|ספורט/, "⚽"], [/מוזיקה/, "🎵"], [/אומנות|אומנויות|העשרה/, "🎨"],
  [/מולדת|גאוגרפיה/, "🗺️"], [/חווה/, "🌱"], [/מורשת|תרבות/, "🕯️"], [/כישורי חיים|חינוך/, "💛"],
];
const emojiFor = (s: string | null) => (s && SUBJECT_EMOJI.find(([r]) => r.test(s))?.[1]) || "📘";

export function App() {
  const [date, setDate] = useState<string | null>(null);  // null => server default (Saturday -> Sunday)
  const [data, setData] = useState<DayData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [offline, setOffline] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [permanent, setPermanent] = useState<string[]>(() => load("msb.permanent", []));
  const lastHash = useRef<string | undefined>(undefined);

  const load_ = useCallback(async (refresh = false, silent = false) => {
    if (!silent) setLoading(true);
    try {
      const r = await fetchDay(date, refresh);
      if (lastHash.current && r.data.content_hash && r.data.content_hash !== lastHash.current
          && r.data.requested_date === data?.requested_date) {
        setToast("🔔 מערכת השעות עודכנה באתר!");
      }
      lastHash.current = r.data.content_hash;
      setData(r.data); setOffline(r.offline); setError(null);
      if (date === null) setDate(r.data.requested_date);
    } catch {
      setError("אין חיבור לשרת. נסו שוב בעוד רגע.");
    } finally { setLoading(false); }
  }, [date, data?.requested_date]);

  useEffect(() => { lastHash.current = undefined; load_(); /* eslint-disable-next-line */ }, [date]);
  useEffect(() => {
    const t = setInterval(() => load_(false, true), POLL_MS);
    const vis = () => { if (document.visibilityState === "visible") load_(false, true); };
    document.addEventListener("visibilitychange", vis);
    window.addEventListener("online", vis);
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", vis); window.removeEventListener("online", vis); };
  }, [load_]);
  useEffect(() => { if (toast) { const t = setTimeout(() => setToast(null), 6000); return () => clearTimeout(t); } }, [toast]);

  const today = todayIL();
  const sel = date ?? data?.requested_date ?? today;
  const updatePermanent = (items: string[]) => { setPermanent(items); save("msb.permanent", items); };
  const move = (n: number) => { let d = addDays(sel, n); if (dayName(d) === "שבת") d = addDays(d, n); setDate(d); };

  return (
    <div className="app" dir="rtl">
      <header className="hero">
        <div className="title-row">
          <h1>🎒 התיק שלי</h1>
          <button type="button" className="icon-btn" aria-label="הגדרות הורה" onClick={() => setShowSettings(!showSettings)}>⚙️</button>
        </div>
        <div className="today">היום: יום {dayName(today)}, {fmtDate(today)}</div>
        <div className="day-pick">
          <button type="button" className="nav" aria-label="היום הקודם" onClick={() => move(-1)}>▶</button>
          <div className="selected">
            <div className="sel-day">יום {dayName(sel)}</div>
            <div className="sel-date">{fmtDate(sel)}</div>
          </div>
          <button type="button" className="nav" aria-label="היום הבא" onClick={() => move(1)}>◀</button>
        </div>
        <div className="quick">
          <button type="button" onClick={() => setDate(null)}>📅 היום</button>
          <button type="button" onClick={() => { let d = addDays(today, 1); if (dayName(d) === "שבת") d = addDays(d, 1); setDate(d); }}>🌙 מחר</button>
          <button type="button" onClick={() => load_(true)} disabled={loading}>{loading ? "⏳ טוען..." : "🔄 רענון"}</button>
        </div>
        <p className="main-msg">בוא נכין את התיק לבית הספר!</p>
        {data && <div className="updated">עדכון אחרון: {fmtTime(data.fetched_at)}{offline || data.stale ? " · ⚠️ מוצג עותק שמור" : ""}</div>}
      </header>

      {toast && <div className="toast" role="status">{toast}</div>}
      {showSettings && <ParentSettings items={permanent} onChange={updatePermanent} onClose={() => setShowSettings(false)} />}
      {error && <div className="card status status-error">😕 {error}</div>}
      {loading && !data && <div className="card loading"><div className="spinner" />בודקים באתר של בית הספר...</div>}

      {data && data.status !== "ok" && (
        <div className={`card status status-${data.status}`}>
          <div className="status-emoji">{data.status === "holiday" ? "🏖️" : data.status === "not_published" ? "⏳" : "ℹ️"}</div>
          <div>{data.message}</div>
          {data.holiday_text && <div className="hint">באתר כתוב: {data.holiday_text}</div>}
        </div>
      )}

      {data && (data.status === "ok" || permanent.length > 0) && (
        <section className="card">
          <h2>🎒 רשימת ציוד לתיק</h2>
          <Checklist date={data.requested_date} categories={data.checklist.categories} permanent={permanent} />
        </section>
      )}

      {data && data.lessons.length > 0 && (
        <section className="card">
          <h2>🗓️ מערכת השעות</h2>
          <ol className="lessons">
            {data.lessons.map((l, i) => (
              <li key={i} className="lesson">
                <div className="lesson-head">
                  <span className="num">{l.lesson_number ?? ""}</span>
                  <span className="subj">{emojiFor(l.subject)} {l.subject}</span>
                  {l.start_time && <span className="time">{l.start_time}–{l.end_time}</span>}
                </div>
                {l.topic && <div className="row"><b>נושא:</b> {l.topic}</div>}
                {l.equipment && <div className="row"><b>ציוד:</b> {l.equipment}</div>}
                {l.homework && <div className="row hw"><b>שיעורי בית:</b> {l.homework}</div>}
                {l.notes && <div className="row"><b>הערות:</b> {l.notes}</div>}
              </li>
            ))}
          </ol>
        </section>
      )}

      {data && data.status === "ok" && (
        <section className="card">
          <h2>📝 שיעורי בית</h2>
          {data.homework.length === 0 ? <p className="empty">לא פורסמו שיעורי בית ליום הזה</p> : (
            <ul className="hw-list">
              {data.homework.map((h, i) => <li key={i}><b>{emojiFor(h.subject)} {h.subject}:</b> {h.text}</li>)}
            </ul>
          )}
        </section>
      )}

      {data && data.notes.length > 0 && (
        <section className="card">
          <h2>📌 הערות</h2>
          <ul className="hw-list">{data.notes.map((n, i) => <li key={i}><b>{n.subject}:</b> {n.text}</li>)}</ul>
        </section>
      )}

      <footer>
        המידע נלקח מ<a href={data?.source_url} target="_blank" rel="noreferrer">מרחב כיתה ג3 באתר בית הספר</a>
        {data?.displayed_week && <> · שבוע {fmtDate(data.displayed_week.start)}–{fmtDate(data.displayed_week.end)}</>}
      </footer>
    </div>
  );
}
