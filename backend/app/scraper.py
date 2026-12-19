"""Fetch the real timetable from the school site and navigate to the correct week.

Method: the page is rendered with JavaScript and week navigation is done by
'שבוע קודם' / 'שבוע הבא' controls, so Playwright (headless Chromium) is used.
The week is ALWAYS verified from the dates printed in the timetable header –
never assumed.  All frames (iframes) are searched.
"""
from __future__ import annotations
import asyncio
import logging
import time
from datetime import date

import httpx

from . import config
from .dates import week_bounds
from .parser import parse_week

log = logging.getLogger("msb.scraper")


class NavigationResult(dict):
    pass


def _week_of(parsed: dict) -> tuple[date | None, date | None]:
    if not parsed.get("found") and not parsed.get("week_start"):
        return None, None
    return parsed.get("week_start"), parsed.get("week_end")


async def navigate_to_week(driver, target: date, max_steps: int) -> dict:
    """Generic navigation loop. `driver` provides: async html() -> str,
    async click(direction: 'next'|'prev') -> bool.  Returns a dict with
    status in {'found','not_published','unavailable'} plus the parsed week."""
    tw_start, _ = week_bounds(target)
    steps: list[str] = []
    parsed = parse_week(await driver.html())
    for _ in range(max_steps + 1):
        ws, we = _week_of(parsed)
        if ws is None:
            return {"status": "unavailable", "reason": "timetable_not_found", "parsed": parsed, "steps": steps}
        shown_start, _ = week_bounds(ws)
        if shown_start == tw_start:
            return {"status": "found", "parsed": parsed, "steps": steps}
        direction = "next" if shown_start < tw_start else "prev"
        if len(steps) >= max_steps:
            break
        before = shown_start
        ok = await driver.click(direction)
        steps.append(direction)
        new = parse_week(await driver.html()) if ok else parsed
        nws, _ = _week_of(new)
        if not ok or nws is None or week_bounds(nws)[0] == before:
            # The site would not move to the requested week.
            status = "not_published" if direction == "next" else "unavailable"
            return {"status": status, "reason": "week_not_reachable", "parsed": parsed, "steps": steps}
        parsed = new
    return {"status": "unavailable", "reason": "max_steps", "parsed": parsed, "steps": steps}


class PlaywrightDriver:
    def __init__(self, page):
        self.page = page
        self.frame = None

    async def _frames(self):
        return [self.frame] if self.frame else self.page.frames

    async def locate_timetable_frame(self):
        for fr in self.page.frames:
            try:
                if parse_week(await fr.content()).get("found"):
                    self.frame = fr
                    return
            except Exception:  # detached frame etc.
                continue

    async def html(self) -> str:
        if self.frame is None:
            await self.locate_timetable_frame()
        fr = self.frame or self.page.main_frame
        return await fr.content()

    async def click(self, direction: str) -> bool:
        text = config.NEXT_WEEK_TEXT if direction == "next" else config.PREV_WEEK_TEXT
        fr = self.frame or self.page.main_frame
        before = parse_week(await fr.content())
        loc = fr.get_by_text(text, exact=False)
        count = await loc.count()
        target = None
        for i in range(count):           # innermost visible element containing the text
            el = loc.nth(i)
            if await el.is_visible():
                target = el
        if target is None:
            return False
        try:
            await target.click(timeout=config.NAV_TIMEOUT_MS)
        except Exception as e:
            log.warning("click %s failed: %s", direction, e)
            return False
        deadline = time.monotonic() + config.WEEK_CHANGE_TIMEOUT_S
        while time.monotonic() < deadline:   # wait until the header dates really change
            await asyncio.sleep(0.4)
            try:
                if self.frame is not None and self.frame.is_detached():
                    self.frame = None
                cur = parse_week(await self.html())
            except Exception:
                continue
            if cur.get("week_start") and cur.get("week_start") != before.get("week_start"):
                return True
        return False


async def fetch_week(target: date) -> dict:
    """Return navigation result for the week that contains `target`."""
    if not config.USE_BROWSER:
        return await _fetch_static(target)
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return await _fetch_static(target)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=config.HEADLESS, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
        try:
            page = await browser.new_page(locale="he-IL", timezone_id=config.TIMEZONE)
            await page.goto(config.SCHOOL_URL, wait_until="networkidle", timeout=config.NAV_TIMEOUT_MS)
            driver = PlaywrightDriver(page)
            for _ in range(20):                       # timetable may render late
                await driver.locate_timetable_frame()
                if driver.frame:
                    break
                await asyncio.sleep(0.5)
            res = await navigate_to_week(driver, target, config.MAX_WEEK_STEPS)
            res["method"] = "playwright"
            return res
        finally:
            await browser.close()


async def _fetch_static(target: date) -> dict:
    """Fallback without a browser: can only read the week shown by default."""
    async with httpx.AsyncClient(timeout=30, follow_redirects=True,
                                 headers={"User-Agent": "Mozilla/5.0 MySchoolBag"}) as c:
        r = await c.get(config.SCHOOL_URL)
        r.raise_for_status()

    class Static:
        async def html(self): return r.text
        async def click(self, d): return False
    res = await navigate_to_week(Static(), target, 0)
    if res["status"] != "found":
        res["status"] = "unavailable"
        res["reason"] = "browser_needed_to_change_week"
    res["method"] = "static"
    return res
