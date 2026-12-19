"""Parse the tik-tak 'תוכנית דינאמית' weekly timetable HTML.

Structure observed on the class page: a table whose header row holds
'ראשון 29.11.2026', 'שני 30.11.2026' ...; each body row starts with the lesson
number and 'HH:MM-HH:MM'; each day cell holds the subject followed by labelled
fields 'נושא השיעור:', 'אמצעי:', 'שיעורי בית:'.  The parser is label/regex based
(not CSS-class based) so it survives cosmetic changes to the site.
"""
from __future__ import annotations
import re
from datetime import date
from bs4 import BeautifulSoup, Tag

DATE_RE = re.compile(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})")
TIME_RANGE_RE = re.compile(r"(\d{1,2}:\d{2})\s*[-–—]\s*(\d{1,2}:\d{2})")
LESSON_NO_RE = re.compile(r"^\s*(\d{1,2})(?!\d|:)")
DAY_NAMES = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"]
LABELS = {
    "topic": r"נושא\s*השיעור|נושא",
    "equipment": r"אמצעים|אמצעי|ציוד\s*נדרש|ציוד",
    "homework": r"שיעורי\s*בית|ש\.?\s*ב\.?",
    "notes": r"הערות|הערה|מטרה",
}
LABEL_RE = re.compile("(" + "|".join(f"(?P<{k}>{v})" for k, v in LABELS.items()) + r")\s*:")
HOLIDAY_RE = re.compile(r"חופש|חופשה|חג\b|חג |אין\s+לימודים|יום\s+בחירות|שביתה|ערב\s+חג|גשר")
EMPTY_VALUES = {"", "אין", "-", "--", "לא", "אין ש\"ב", "אין שיעורי בית"}


def _clean(s: str | None) -> str:
    if not s:
        return ""
    s = s.replace("\xa0", " ").replace("\u200f", "").replace("\u200e", "")
    return re.sub(r"\s+", " ", s).strip()


def _meaningful(v: str) -> str | None:
    v = _clean(v)
    if not re.sub(r"[\s.,;:!\-–_…]+", "", v):
        return None          # '.', '..', '-' => nothing written
    return v


def parse_date(text: str) -> date | None:
    m = DATE_RE.search(text or "")
    if not m:
        return None
    d, mth, y = map(int, m.groups())
    try:
        return date(y, mth, d)
    except ValueError:
        return None


def table_to_grid(table: Tag) -> list[list[Tag | None]]:
    """Expand rowspan/colspan into a rectangular grid of cell tags."""
    grid: list[list[Tag | None]] = []
    pending: dict[tuple[int, int], Tag] = {}
    rows = [tr for tr in table.find_all("tr") if tr.find_parent("table") is table]
    for r, tr in enumerate(rows):
        row: list[Tag | None] = []
        c = 0
        for cell in tr.find_all(["td", "th"], recursive=False):
            while (r, c) in pending:
                row.append(pending.pop((r, c))); c += 1
            rs = int(cell.get("rowspan", 1) or 1); cs = int(cell.get("colspan", 1) or 1)
            for i in range(cs):
                row.append(cell)
                for k in range(1, rs):
                    pending[(r + k, c + i)] = cell
            c += cs
        while (r, c) in pending:
            row.append(pending.pop((r, c))); c += 1
        grid.append(row)
    return grid


def _cell_text(cell: Tag | None) -> str:
    return _clean(cell.get_text(" ", strip=True)) if cell is not None else ""


def find_timetable(soup: BeautifulSoup):
    """Return (table, header_row_index, {col: date}) for the weekly timetable."""
    best = None
    for table in soup.find_all("table"):
        grid = table_to_grid(table)
        for ri, row in enumerate(grid[:4]):
            cols = {}
            for ci, cell in enumerate(row):
                t = _cell_text(cell)
                d = parse_date(t)
                if d and any(n in t for n in DAY_NAMES) and d not in cols.values():
                    cols[ci] = d
            if len(cols) >= 3 and (best is None or len(cols) > len(best[2])):
                best = (table, ri, cols)
    return best


def week_range_text(soup: BeautifulSoup) -> tuple[date | None, date | None]:
    """Fallback: the 'שבוע קודם 29-11-2026 ... - 05-12-2026 ... שבוע הבא' banner."""
    txt = _clean(soup.get_text(" "))
    m = re.search(r"שבוע\s*קודם(.{0,120}?)שבוע\s*הבא", txt)
    if m:
        ds = [parse_date(x.group(0)) for x in DATE_RE.finditer(m.group(1))]
        ds = [d for d in ds if d]
        if len(ds) >= 2:
            return ds[0], ds[-1]
    return None, None


def parse_cell(cell: Tag | None) -> dict | None:
    if cell is None:
        return None
    raw = _clean(cell.get_text(" ", strip=True))
    if not _meaningful(raw):
        return None
    fields = {"topic": None, "equipment": None, "homework": None, "notes": None}
    matches = list(LABEL_RE.finditer(raw))
    subject = raw[: matches[0].start()] if matches else raw
    homework_explicit_none = False
    for i, m in enumerate(matches):
        key = next(k for k in LABELS if m.group(k))
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        val = _clean(raw[m.end():end])
        if key == "homework" and val in EMPTY_VALUES - {""}:
            homework_explicit_none = True
            continue
        v = _meaningful(val)
        if v:
            fields[key] = v if not fields[key] else f"{fields[key]} {v}"
    return {
        "subject": _clean(subject) or None,
        **fields,
        "homework_explicit_none": homework_explicit_none,
        "raw": raw,
    }


def parse_week(html: str) -> dict:
    """Parse a whole page/frame. Returns week dates and lessons per ISO date."""
    soup = BeautifulSoup(html, "html.parser")
    found = find_timetable(soup)
    rs, re_ = week_range_text(soup)
    if not found:
        return {"found": False, "week_start": rs, "week_end": re_, "days": {}}
    table, hri, cols = found
    grid = table_to_grid(table)
    days: dict[str, dict] = {}
    for ci, d in cols.items():
        header = _cell_text(grid[hri][ci])
        extra = _clean(DATE_RE.sub("", header))
        for n in DAY_NAMES:
            extra = extra.replace(n, "")
        days[d.isoformat()] = {"date": d.isoformat(), "header_note": _meaningful(extra),
                               "lessons": [], "raw_cells": []}
    seen_cells: dict[str, set] = {k: set() for k in days}
    for row in grid[hri + 1:]:
        lesson_no, start, end = None, None, None
        for ci, cell in enumerate(row):
            if ci in cols:
                continue
            t = _cell_text(cell)
            if lesson_no is None and (m := LESSON_NO_RE.match(t)):
                lesson_no = int(m.group(1))
            if start is None and (m := TIME_RANGE_RE.search(t)):
                start, end = m.group(1).zfill(5), m.group(2).zfill(5)
        if lesson_no is None and start is None:
            continue    # break / spacer row
        for ci, d in cols.items():
            if ci >= len(row):
                continue
            cell = row[ci]
            key = d.isoformat()
            if cell is not None and id(cell) in seen_cells[key]:
                continue          # rowspan continuation – same lesson
            if cell is not None:
                seen_cells[key].add(id(cell))
            parsed = parse_cell(cell)
            if not parsed:
                continue
            days[key]["raw_cells"].append(parsed["raw"])
            days[key]["lessons"].append({
                "date": key, "lesson_number": lesson_no,
                "start_time": start, "end_time": end, **parsed,
            })
    ws = min(cols.values()); we = max(cols.values())
    return {"found": True, "week_start": rs or ws, "week_end": re_ or we,
            "header_first": ws, "header_last": we, "days": days}


def is_holiday_day(day: dict) -> str | None:
    """Return the published holiday text when the site explicitly marks a non-school day."""
    if day.get("header_note") and HOLIDAY_RE.search(day["header_note"]):
        return day["header_note"]
    lessons = day.get("lessons", [])
    if lessons and all(HOLIDAY_RE.search(l["raw"]) and not l.get("equipment") for l in lessons):
        return lessons[0]["raw"]
    return None
