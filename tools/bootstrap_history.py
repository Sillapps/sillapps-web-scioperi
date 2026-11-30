#!/usr/bin/env python3
"""One-off: seed data/scioperi/ with the strikes seen before this site existed.

The MIT list drops a strike once its day is over, so the past comes from
what Sillapps already recorded:

1. the MIT feeds saved as test fixtures by the Scioperi Oggi app
   (sillapps-strike-it/test/fixtures, 27 and 29 September 2026);
2. every hourly version of https://sillapps.com/scioperi/ (git history of
   sillapps.github.io, from 29 September 2026): its "Oggi" and "Domani"
   sections list the strikes of that day as the MIT showed them, with the
   revocations of the "Note" column.

Read-only on both repos. Run once: python3 tools/bootstrap_history.py
"""

from __future__ import annotations

import datetime as dt
import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scioperi import mit, store  # noqa: E402

SITE_REPO = Path.home() / "Developer/sillapps.github.io"
APP_FIXTURES = Path.home() / "Developer/sillapps-strike-it/test/fixtures"

# Labels of the old page back to the MIT "Settore".
LABEL_TO_SECTOR = {
    "Treni": "Ferroviario",
    "Bus, metro e tram": "Trasporto pubblico locale",
    "Aerei": "Aereo",
    "Traghetti e porti": "Marittimo",
    "Taxi": "Taxi",
    "NCC": "Noleggio con conducente",
    "Autostrade": "Circolazione e sicurezza stradale",
    "Sciopero generale": "Generale",
    "Plurisettoriale": "Plurisettoriale",
    "Trasporto merci": "Trasporto merci",
    "Elisoccorso": "Elicotteri",
}
DAY_H2 = re.compile(r'<section class="day" id="(oggi|domani)"><h2>[^<]*</h2><ul class="list">(.*?)</ul>', re.S)
CARD = re.compile(r'<li class="s[^"]*"[^>]*>(.*?)</li>', re.S)


def field(card: str, cls: str) -> str:
    m = re.search(rf'<(?:p|span) class="{cls}">(.*?)</(?:p|span)>', card, re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


def card_to_strike(card: str, day: dt.date) -> dict | None:
    label = field(card, "s-sector")
    where = field(card, "s-where")
    if label not in LABEL_TO_SECTOR:
        return None
    if where == "Tutta Italia":
        region, province, relevance = "Italia", "Tutte", "Nazionale"
    elif where == "Italia":
        region, province, relevance = "Italia", "Tutte", ""
    else:
        m = re.match(r"(.+?) \((.+)\)$", where)
        region, province = (m.group(1), m.group(2)) if m else (where, "Tutte")
        relevance = "Locale" if m else "Regionale"
    start = end = day
    days = field(card, "s-days")
    m = re.match(r"Dal (\d\d)/(\d\d) al (\d\d)/(\d\d)", days)
    if m:
        def at(d: str, mo: str) -> dt.date:
            year = day.year + (1 if int(mo) < day.month - 6 else -1 if int(mo) > day.month + 6 else 0)
            return dt.date(year, int(mo), int(d))
        start, end = at(m.group(1), m.group(2)), at(m.group(3), m.group(4))
    notes = field(card, "s-notes")
    if notes.startswith("Note: "):
        notes = notes[6:]
    s = {
        "id": "",
        "start": start,
        "end": end,
        "modality": field(card, "s-hours"),
        "sector": LABEL_TO_SECTOR[label],
        "relevance": relevance,
        "region": region,
        "province": province,
        "unions": field(card, "s-unions"),
        "category": field(card, "s-cat"),
        "proclaimed": None,
        "notes": notes,
    }
    s["id"] = "k" + mit.natural_key(s)
    return s


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(SITE_REPO), *args], capture_output=True, text=True, check=True).stdout


def from_site_history() -> dict[dt.date, list[dict]]:
    """Strikes by day, from the last version of the page of that day (or the
    "Domani" section of the day before when that day has no version)."""
    commits = [line.split() for line in git("log", "--format=%H %aI", "--", "scioperi/index.html").splitlines() if line]
    last_of_day: dict[dt.date, str] = {}
    for sha, _ in commits:  # newest first
        page = git("show", f"{sha}:scioperi/index.html")
        m = re.search(r'data-day="(\d{4}-\d{2}-\d{2})"', page)
        if not m:
            continue
        day = dt.date.fromisoformat(m.group(1))
        if day not in last_of_day:
            last_of_day[day] = page
    by_day: dict[dt.date, list[dict]] = {}
    for day, page in sorted(last_of_day.items()):
        for sec, body in DAY_H2.findall(page):
            d = day if sec == "oggi" else day + dt.timedelta(days=1)
            if sec == "domani" and d in last_of_day:
                continue
            for card in CARD.findall(body):
                s = card_to_strike(card, d)
                if s:
                    by_day.setdefault(d, []).append(s)
    return by_day


def main() -> int:
    seen: dict[str, dict] = {}
    # 1. App fixtures: full MIT records with ids. Only the strikes whose day
    # is before the site history starts are taken from them as past ones;
    # later ones are matched by key to enrich the page records.
    fixtures = []
    for rss_name, list_name, when in (
        ("mit_rss_2026-09-27.xml", "mit_scioperi_2026-09-27.html", dt.date(2026, 9, 27)),
        ("mit_rss_2026-09-29.xml", None, dt.date(2026, 9, 29)),
    ):
        strikes, _ = mit.parse_rss((APP_FIXTURES / rss_name).read_text())
        if list_name:
            notes, _ = mit.parse_notes((APP_FIXTURES / list_name).read_text())
            mit.attach_notes(strikes, notes)
        fixtures.append((when, strikes))
    by_key = {}
    for when, strikes in fixtures:
        for s in strikes:
            by_key[(s["start"], mit.norm(s["category"]), mit.norm(s["unions"]))] = (when, s)

    history = from_site_history()
    first_day = min(history)
    for day, strikes in sorted(history.items()):
        for s in strikes:
            k = (s["start"], mit.norm(s["category"]), mit.norm(s["unions"]))
            full = by_key.get(k)
            if full:  # same strike, with its MIT id and raw fields
                rich = dict(full[1])
                rich["notes"] = s["notes"] or rich["notes"]
                rich["modality"] = rich["modality"] or s["modality"]
                s = rich
            rec = seen.get(s["id"])
            if rec is None:
                seen[s["id"]] = rec = store.new_record(s, first_seen=full[0] if full else day, source="sillapps")
            store.refresh_record(rec, s, day)
    # Strikes of 27-29 September (before the first page of the history).
    for when, strikes in fixtures:
        for s in strikes:
            if s["start"] < first_day:
                rec = seen.get(s["id"]) or seen.setdefault(s["id"], store.new_record(s, first_seen=when, source="mit"))
                store.refresh_record(rec, s, when)
    records = list(seen.values())
    for r in records:
        store.settle(r, today=dt.date(2026, 11, 30), listed=False)
    n = store.save_all(ROOT / "data" / "scioperi", records)
    print(f"bootstrap: {len(records)} strikes from {first_day} written to {n} month files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
