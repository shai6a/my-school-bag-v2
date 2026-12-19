"""Builds the day view (lessons, homework, checklist) with caching + change detection."""
from __future__ import annotations
import asyncio
import hashlib
import json
import logging
import time
from datetime import date
from pathlib import Path

from . import config
from .dates import default_target_date, en_day, heb_day, now_il, week_bounds
from .equipment import build_checklist
from .parser import is_holiday_day
from .scraper import fetch_week

log = logging.getLogger("msb.service")
_cache: dict[str, tuple[float, dict]] = {}
_lock = asyncio.Lock()
STATE_FILE = Path(__file__).resolve().parent.parent / "data" / "last_hashes.json"

MESSAGES = {
    "not_published": "מערכת השעות לשבוע הבא עדיין לא פורסמה",
    "holiday": "אין לימודים ביום זה (לפי אתר בית הספר)",
    "no_lessons": "לא פורסמו שיעורים ליום זה באתר",
    "no_column": "היום הזה לא מופיע במערכת השעות באתר",
    "unavailable": "לא הצלחנו לקרוא את מערכת השעות מהאתר כרגע",
    "error": "אירעה שגיאה בקריאת האתר",
}


def _load_hashes() -> dict:
    try:
        return json.loads(STATE_FILE.read_text("utf-8"))
    except Exception:
        return {}


def _save_hash(key: str, h: str) -> None:
    d = _load_hashes(); d[key] = h
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf-8")


async def get_day(target: date | None = None, refresh: bool = False) -> dict:
    target = target or default_target_date()
    key = target.isoformat()
    cached = _cache.get(key)
    if cached and not refresh and time.time() - cached[0] < config.CACHE_TTL_SECONDS:
        return cached[1]
    async with _lock:
        try:
            nav = await fetch_week(target)
            result = build_day(target, nav)
        except Exception as e:
            log.exception("fetch failed")
            result = _base(target) | {"status": "error", "message": MESSAGES["error"], "error": str(e)}
            if cached:   # keep showing last good data, clearly flagged as stale
                result = cached[1] | {"stale": True, "stale_reason": str(e)}
                return result
    if result["status"] in ("ok", "holiday", "no_lessons", "not_published"):
        prev = _load_hashes().get(key)
        result["changed_since_last_check"] = bool(prev and prev != result["content_hash"])
        _save_hash(key, result["content_hash"])
    _cache[key] = (time.time(), result)
    return result


def _base(target: date) -> dict:
    ws, we = week_bounds(target)
    return {"requested_date": target.isoformat(), "day_name": heb_day(target), "day": en_day(target),
            "target_week": {"start": ws.isoformat(), "end": we.isoformat()},
            "fetched_at": now_il().isoformat(timespec="seconds"), "source_url": config.SCHOOL_URL,
            "class_name": config.CLASS_NAME, "lessons": [], "homework": [], "notes": [],
            "checklist": {"total": 0, "categories": []}, "stale": False}


def build_day(target: date, nav: dict) -> dict:
    out = _base(target)
    parsed = nav.get("parsed") or {}
    out["navigation"] = {"method": nav.get("method"), "steps": nav.get("steps", []),
                         "reason": nav.get("reason")}
    if parsed.get("week_start"):
        out["displayed_week"] = {"start": str(parsed["week_start"]), "end": str(parsed["week_end"])}
    status = nav["status"]
    if status != "found":
        out |= {"status": status, "message": MESSAGES.get(status, MESSAGES["unavailable"])}
    else:
        days = parsed["days"]
        day = days.get(target.isoformat())
        week_has_lessons = any(d["lessons"] for d in days.values())
        if day is None:
            out |= {"status": "no_column", "message": MESSAGES["no_column"]}
        elif (h := is_holiday_day(day)):
            out |= {"status": "holiday", "message": MESSAGES["holiday"], "holiday_text": h}
        elif not day["lessons"]:
            st = "not_published" if (not week_has_lessons and target > now_il().date()) else "no_lessons"
            out |= {"status": st, "message": MESSAGES[st]}
        else:
            lessons = sorted(day["lessons"], key=lambda l: (l["lesson_number"] or 99, l["start_time"] or ""))
            for l in lessons:
                l["day"] = en_day(target)
            out["lessons"] = lessons
            out["homework"] = [{"lesson_number": l["lesson_number"], "subject": l["subject"], "text": l["homework"]}
                               for l in lessons if l.get("homework")]
            out["notes"] = [{"lesson_number": l["lesson_number"], "subject": l["subject"], "text": l["notes"]}
                            for l in lessons if l.get("notes")]
            out["checklist"] = build_checklist(lessons)
            out |= {"status": "ok", "message": None}
    payload = json.dumps([out["status"], out["lessons"]], ensure_ascii=False, sort_keys=True, default=str)
    out["content_hash"] = hashlib.sha256(payload.encode()).hexdigest()[:16]
    return out
