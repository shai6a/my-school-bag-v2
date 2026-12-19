"""Turn the free-text 'אמצעי:' field into a de-duplicated, categorised checklist.
Only text that appears on the site is used – nothing is invented.  Each item keeps
its original source text so the parent can always see what the teacher wrote."""
from __future__ import annotations
import hashlib
import re

ITEM_NOUNS = ["מחברת", "מחברות", "ספר", "ספרי", "חוברת", "חוברות", "תיקייה", "תיקיה", "תקיית", "תיקיית",
              "בקבוק", "כובע", "תלבושת", "בגדי", "בגד", "קלמר", "בלוק", "צבעי", "טושים", "טוש", "עפרון",
              "עפרונות", "דבק", "מספריים", "סרגל", "מחק", "מחדד", "דפי", "חבילת", "שמרדפים", "מגבת",
              "נעלי", "כלי", "ארוחת", "כריך", "אטלס", "מילון", "מחשבון", "אוזניות", "משחק"]
NOUN_ALT = "|".join(sorted(ITEM_NOUNS, key=len, reverse=True))
SPLIT_VAV_RE = re.compile(rf"\s+ו(?=(?:{NOUN_ALT})\b|(?:{NOUN_ALT}))")
LEADING_JUNK_RE = re.compile(r"^(יש\s+להביא|להביא|יש\s+להגיע\s+ב|יש\s+להגיע\s+עם|להגיע\s+ב|נא\s+להביא|חובה\s+להביא)\s*")
TRAILING_JUNK_RE = re.compile(r"[\s.,;:!]*(חובה)?[\s.,;:!]*$")

CATEGORIES = [
    ("books", "📚", "ספרים וחוברות"),
    ("notebooks", "📒", "מחברות"),
    ("supplies", "✏️", "ציוד לימודי"),
    ("special", "🎨", "ציוד מיוחד"),
    ("other", "🎒", "ציוד נוסף"),
]
RULES = [
    ("notebooks", r"מחברת|מחברות"),
    ("books", r"(?:^|\s)(?:ספר|ספרי)(?:\s|$)|חוברת|חוברות|אטלס|מילון"),
    ("special", r"תלבושת|בגד|כובע|בקבוק|מגבת|נעלי|בלוק\s*ציור|צבעי\s*פנדה|אוזניות|תחפושת"),
    ("supplies", r"קלמר|עפרון|עפרונות|צבע|טוש|דבק|מספריים|סרגל|מחק|מחדד|דפי|דפים|שמרדפ|תיקי|תקיי|מחשבון"),
]


def _norm(s: str) -> str:
    s = s.replace("״", '"').replace("׳", "'").replace("תיקיה", "תיקייה")
    return re.sub(r"[\s\-–'\"().,:!]+", "", s)


def split_equipment(text: str) -> list[str]:
    if not text:
        return []
    parts = re.split(r"\s*[,;+\n]\s*|\s+ו?גם\s+", text)
    items: list[str] = []
    for p in parts:
        for q in SPLIT_VAV_RE.split(p):
            q = LEADING_JUNK_RE.sub("", q.strip())
            q = TRAILING_JUNK_RE.sub("", q).strip(" -–")
            if q and re.search(r"[א-תA-Za-z]", q):
                items.append(q)
    # 'ספר ומחברת תנ"ך' -> 'ספר תנ"ך', 'מחברת תנ"ך'  (shared qualifier, same source words)
    for i in range(len(items) - 1):
        a, b = items[i], items[i + 1]
        if a in ITEM_NOUNS and len(b.split()) >= 2 and b.split()[0] in ITEM_NOUNS:
            items[i] = f"{a} {' '.join(b.split()[1:])}"
    return items


def categorize(name: str) -> str:
    for key, pattern in RULES:
        if re.search(pattern, name):
            return key
    return "other"


def build_checklist(lessons: list[dict]) -> dict:
    items: dict[str, dict] = {}
    for les in lessons:
        for name in split_equipment(les.get("equipment") or ""):
            key = _norm(name)
            if key not in items:
                items[key] = {"id": hashlib.md5(key.encode()).hexdigest()[:10], "name": name,
                              "category": categorize(name), "sources": []}
            items[key]["sources"].append({"lesson_number": les.get("lesson_number"),
                                          "subject": les.get("subject"),
                                          "original_text": les.get("equipment")})
    cats = []
    for key, emoji, title in CATEGORIES:
        its = [i for i in items.values() if i["category"] == key]
        if its:
            cats.append({"key": key, "emoji": emoji, "title": title, "items": its})
    return {"total": len(items), "categories": cats}
