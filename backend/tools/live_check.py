"""Live check against the REAL school site (run on your PC):
    python tools/live_check.py            -> default day (Saturday -> Sunday)
    python tools/live_check.py 2026-12-22 -> specific date
Prints PASS / FAIL / NOT VERIFIED for each stage so you can see exactly what worked."""
import asyncio, json, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.dates import default_target_date
from app.scraper import fetch_week
from app.service import build_day


async def main():
    target = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else default_target_date()
    print("Target date:", target)
    nav = await fetch_week(target)
    p = nav.get("parsed") or {}
    print("[%s] timetable table found on site" % ("PASS" if p.get("found") else "FAIL"))
    print("      displayed week:", p.get("week_start"), "->", p.get("week_end"), "| method:", nav.get("method"))
    print("      navigation clicks:", nav.get("steps"), "| status:", nav["status"], "| reason:", nav.get("reason"))
    day = build_day(target, nav)
    print("[%s] day status: %s %s" % ("PASS" if day["status"] == "ok" else "INFO", day["status"], day.get("message") or ""))
    for l in day["lessons"]:
        print(f'   {l["lesson_number"]} {l["start_time"]}-{l["end_time"]} {l["subject"]} | נושא: {l["topic"]} | אמצעי: {l["equipment"]} | ש"ב: {l["homework"]}')
    print("Checklist:")
    for c in day["checklist"]["categories"]:
        print("  ", c["emoji"], c["title"], "->", ", ".join(i["name"] for i in c["items"]))
    Path("live_check_result.json").write_text(json.dumps(day, ensure_ascii=False, indent=2, default=str), "utf-8")
    print("Full JSON saved to live_check_result.json")

asyncio.run(main())
