import { useEffect, useState } from "react";
import { ChecklistCategory } from "./types";
import { load, save } from "./util";

interface Props { date: string; categories: ChecklistCategory[]; permanent: string[] }

export function Checklist({ date, categories, permanent }: Props) {
  const storeKey = `msb.checked.${date}`;
  const [checked, setChecked] = useState<Record<string, boolean>>(() => load(storeKey, {}));
  useEffect(() => { setChecked(load(storeKey, {})); }, [storeKey]);

  const schoolIds = categories.flatMap((c) => c.items.map((i) => i.id));
  const permIds = permanent.map((p) => `perm:${p}`);
  const all = [...schoolIds, ...permIds];
  const done = all.filter((id) => checked[id]).length;
  const pct = all.length ? Math.round((done / all.length) * 100) : 0;
  const complete = all.length > 0 && done === all.length;

  const toggle = (id: string) => {
    const next = { ...checked, [id]: !checked[id] };
    setChecked(next); save(storeKey, next);
  };
  const reset = () => { setChecked({}); save(storeKey, {}); };

  if (all.length === 0) {
    return <p className="empty">לא צוין ציוד מיוחד במערכת ליום הזה 🙂</p>;
  }
  return (
    <div>
      <div className="progress-wrap" aria-live="polite">
        <div className="progress-text">{done} מתוך {all.length} פריטים הוכנסו לתיק</div>
        <div className="progress"><div className="progress-bar" style={{ width: `${pct}%` }} /></div>
      </div>
      {complete && (
        <div className="done-banner" role="status">
          <span className="confetti" aria-hidden="true">🎉⭐🎊</span>
          כל הכבוד! התיק מוכן!
          <span className="confetti" aria-hidden="true">🎊⭐🎉</span>
        </div>
      )}
      {categories.map((cat) => (
        <div className={`cat cat-${cat.key}`} key={cat.key}>
          <h3>{cat.emoji} {cat.title}</h3>
          <ul>
            {cat.items.map((it) => (
              <li key={it.id}>
                <label className={checked[it.id] ? "item checked" : "item"}>
                  <input type="checkbox" checked={!!checked[it.id]} onChange={() => toggle(it.id)} />
                  <span className="box" aria-hidden="true">{checked[it.id] ? "✔" : ""}</span>
                  <span className="name">{it.name}</span>
                  <span className="src">{it.sources.map((s) => s.subject).filter((v, i, a) => v && a.indexOf(v) === i).join(" · ")}</span>
                </label>
              </li>
            ))}
          </ul>
        </div>
      ))}
      {permanent.length > 0 && (
        <div className="cat cat-permanent">
          <h3>🧷 ציוד קבוע (הוגדר על ידי ההורה)</h3>
          <ul>
            {permanent.map((p) => (
              <li key={p}>
                <label className={checked[`perm:${p}`] ? "item checked" : "item"}>
                  <input type="checkbox" checked={!!checked[`perm:${p}`]} onChange={() => toggle(`perm:${p}`)} />
                  <span className="box" aria-hidden="true">{checked[`perm:${p}`] ? "✔" : ""}</span>
                  <span className="name">{p}</span>
                </label>
              </li>
            ))}
          </ul>
        </div>
      )}
      <button type="button" className="link-btn" onClick={reset}>🔄 לרוקן את הסימונים</button>
    </div>
  );
}
