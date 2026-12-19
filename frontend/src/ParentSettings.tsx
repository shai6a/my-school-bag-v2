import { useState } from "react";

interface Props { items: string[]; onChange: (items: string[]) => void; onClose: () => void }

export function ParentSettings({ items, onChange, onClose }: Props) {
  const [text, setText] = useState("");
  const add = () => {
    const v = text.trim();
    if (v && !items.includes(v)) onChange([...items, v]);
    setText("");
  };
  return (
    <section className="card settings">
      <h2>👨‍👩‍👧 הגדרות הורה – ציוד קבוע</h2>
      <p className="hint">ציוד שצריך להיות בתיק כל יום (למשל קלמר, כריך, בקבוק מים). מוצג בנפרד מהציוד שבית הספר ביקש.</p>
      <form onSubmit={(e: any) => { e.preventDefault(); add(); }} className="add-row">
        <input value={text} onChange={(e: any) => setText(e.target.value)} placeholder="שם הפריט" aria-label="שם פריט קבוע" />
        <button type="submit">הוספה</button>
      </form>
      <ul className="perm-list">
        {items.map((p) => (
          <li key={p}>{p}<button type="button" aria-label={`הסרת ${p}`} onClick={() => onChange(items.filter((x) => x !== p))}>✖</button></li>
        ))}
        {items.length === 0 && <li className="hint">עדיין לא הוגדר ציוד קבוע</li>}
      </ul>
      <button type="button" onClick={onClose}>סגירה</button>
    </section>
  );
}
