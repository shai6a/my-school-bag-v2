import asyncio, sys
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.dates import default_target_date, week_bounds
from app.parser import parse_week
from app.equipment import build_checklist, split_equipment
from app.scraper import navigate_to_week
from app.service import build_day
from tests.fixtures import week_html, FakeDriver

W0 = date(2026, 11, 29)
results = []

def check(name, cond, info=""):
    cond = bool(cond); results.append(cond); print(("PASS " if cond else "FAIL ") + name + (f"  -> {info}" if info else ""))

# dates
check("Saturday 19.12.2026 -> Sunday 20.12.2026", default_target_date(date(2026, 12, 19)) == date(2026, 12, 20))
check("Wednesday stays", default_target_date(date(2026, 12, 16)) == date(2026, 12, 16))
check("week bounds", week_bounds(date(2026, 12, 20)) == (date(2026, 12, 20), date(2026, 12, 26)))

# parser
p = parse_week(week_html(W0))
check("timetable found", p["found"])
check("week dates from page", (p["week_start"], p["week_end"]) == (date(2026, 11, 29), date(2026, 12, 5)), p["week_start"])
sun = p["days"]["2026-11-29"]["lessons"]
check("Sunday 6 lessons", len(sun) == 6, len(sun))
l1 = sun[0]
check("lesson1 fields", (l1["lesson_number"], l1["start_time"], l1["end_time"], l1["subject"], l1["topic"]) ==
      (1, "08:00", "08:50", "עברית (חינוך לשוני)", "הסביבון הגדול"), l1)
check("homework kept", l1["homework"] == "לקרוא את הטקסט הסביבון הגדול")
pe = p["days"]["2026-11-29"]["lessons"][2]
check("'.' homework -> null", pe["homework"] is None)
check("Friday empty 5th cell skipped", len(p["days"]["2026-12-04"]["lessons"]) == 4, len(p["days"]["2026-12-04"]["lessons"]))

# equipment
print("   split:", split_equipment('ספר ומחברת תנ"ך'), split_equipment("כובע שמש ובקבוק מים חובה!"),
      split_equipment("יש להגיע בתלבושת ספורט ובקבוק מים."), split_equipment("חוברת מתמטיקה 1+ מחברת חשבון"))
check("shared qualifier", split_equipment('ספר ומחברת תנ"ך') == ['ספר תנ"ך', 'מחברת תנ"ך'])
check("vav split + חובה", split_equipment("כובע שמש ובקבוק מים חובה!") == ["כובע שמש", "בקבוק מים"])
check("plus split", split_equipment("חוברת מתמטיקה 1+ מחברת חשבון") == ["חוברת מתמטיקה 1", "מחברת חשבון"])
cl = build_checklist(sun)
names = [i["name"] for c in cl["categories"] for i in c["items"]]
print("   Sunday checklist:", [(c["title"], [i["name"] for i in c["items"]]) for c in cl["categories"]])
check("dedupe מחברת שפה", names.count("מחברת שפה") == 1)
check("no invented items (every word comes from the source text)",
      all(all(w in i["sources"][0]["original_text"] for w in i["name"].split())
          for c in cl["categories"] for i in c["items"]))
wed = build_checklist(p["days"]["2026-12-02"]["lessons"])
wn = {i["name"]: c["key"] for c in wed["categories"] for i in c["items"]}
check("מספריים is supplies, ספר תנך is books", wn.get("מספריים") == "supplies" and {i["name"]: c["key"] for c in cl["categories"] for i in c["items"]}['ספר תנ"ך'] == "books")
print("   Wednesday checklist:", [(c["title"], [i["name"] for i in c["items"]]) for c in wed["categories"]])

# navigation (Saturday 19.12 -> Sunday 20.12)
weeks = [week_html(W0 + timedelta(weeks=k)) for k in range(4)]  # 29.11, 6.12, 13.12, 20.12
d = FakeDriver(weeks, 0)
r = asyncio.run(navigate_to_week(d, date(2026, 12, 20), 12))
check("forward navigation to 20.12 week", r["status"] == "found" and d.clicks == ["next"] * 3, d.clicks)
d = FakeDriver(weeks, 3)
r = asyncio.run(navigate_to_week(d, date(2026, 11, 30), 12))
check("backward navigation", r["status"] == "found" and d.clicks == ["prev"] * 3, d.clicks)
d = FakeDriver(weeks[:3], 0)
r = asyncio.run(navigate_to_week(d, date(2026, 12, 20), 12))
check("next week not published", r["status"] == "not_published")
day = build_day(date(2026, 12, 20), r)
check("message", day["message"] == "מערכת השעות לשבוע הבא עדיין לא פורסמה" and day["lessons"] == [])

# published-but-empty future week => not published, never old data
empty_weeks = weeks[:3] + [week_html(W0 + timedelta(weeks=3), empty=True)]
r = asyncio.run(navigate_to_week(FakeDriver(empty_weeks, 0), date(2026, 12, 20), 12))
day = build_day(date(2026, 12, 20), r)
check("empty future week -> not_published", day["status"] == "not_published", day["status"])

# explicit holiday
hw = week_html(W0 + timedelta(weeks=3), header_notes={0: " חופשת חנוכה"}, rows=[[""] * 6] * 6)
r = asyncio.run(navigate_to_week(FakeDriver([hw], 0), date(2026, 12, 20), 12))
day = build_day(date(2026, 12, 20), r)
check("explicit holiday detected", day["status"] == "holiday", day.get("holiday_text"))

# ok day
r = asyncio.run(navigate_to_week(FakeDriver(weeks, 0), date(2026, 12, 20), 12))
day = build_day(date(2026, 12, 20), r)
check("ok day with checklist", day["status"] == "ok" and day["checklist"]["total"] > 0 and day["homework"],
      f'{len(day["lessons"])} lessons, {day["checklist"]["total"]} items, {len(day["homework"])} homework')

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
