#!/usr/bin/env python3
"""Builds scioperi.sillapps.com into _site/.

1. Reads the official MIT strike list (relay first, then the MIT).
2. Updates the archive data/scioperi/*.json (the only memory of past strikes).
3. Writes every page, the calendars, the CSV, sitemap.xml and robots.txt.

If the list cannot be read, the site is rebuilt from the archive as it is,
the pages say since when the list has not been read, and the answer "no
strike" is replaced by "check the Ministry" after 26 hours. The command exits
with 1 only when the last good read is more than 48 hours old.

python3 build.py [--rss FILE --list FILE] [--offline] [--now 2026-11-30T11:00]
Python 3.9+, standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from scioperi import feeds, mit, model as m, pages as P, render, static_pages, store

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "_site"
ROME = ZoneInfo("Europe/Rome")
STATE = DATA / "state.json"
PAGES_STATE = DATA / "pages.json"
FAIL_AFTER = dt.timedelta(hours=48)
HEARTBEAT = dt.timedelta(hours=6)   # how often last_ok is rewritten when nothing else changes


def log(msg: str) -> None:
    print(f"[scioperi] {msg}", file=sys.stderr)


def load_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_if_changed(p: Path, text: str) -> bool:
    if p.exists() and p.read_text(encoding="utf-8") == text:
        return False
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return True


def read_source(args) -> tuple[list[dict], dt.date | None]:
    rss = Path(args.rss).read_text(encoding="utf-8") if args.rss else mit.fetch(mit.RSS_URL)
    page = Path(args.list).read_text(encoding="utf-8") if args.list else mit.fetch(mit.LIST_URL)
    return mit.read_list(rss, page)


def update_data(args, now: dt.datetime) -> tuple[list[dict], dt.datetime | None, dt.date | None, bool]:
    """Returns records, time of the last good read, list date, and whether
    this run read the list."""
    records = store.load_all(DATA / "scioperi")
    state = load_json(STATE, {})
    last_ok = dt.datetime.fromisoformat(state["last_ok"]) if state.get("last_ok") else None
    list_date = dt.date.fromisoformat(state["list_date"]) if state.get("list_date") else None
    if args.offline:
        return records, last_ok, list_date, False
    try:
        strikes, new_list_date = read_source(args)
        today = now.date()
        known_future = [r for r in records if r["outcome"] == "in_programma" and m.d(r) > today]
        # An empty list while strikes were announced is a broken page, not good news.
        if not strikes and len(known_future) >= 3:
            raise ValueError(f"empty list while {len(known_future)} strikes are announced")
    except Exception as err:  # noqa: BLE001 - any failure keeps the last good data
        log(f"list not readable: {err}")
        return records, last_ok, list_date, False
    records = store.merge(records, strikes, now.date())
    changed = store.save_all(DATA / "scioperi", records)
    if changed:
        log(f"archive: {changed} month file(s) updated")
    new_state = dict(state)
    if changed or not last_ok or now - last_ok >= HEARTBEAT or (new_list_date and new_list_date != list_date):
        new_state["last_ok"] = now.isoformat(timespec="minutes")
    if new_list_date:
        new_state["list_date"] = new_list_date.isoformat()
    write_if_changed(STATE, json.dumps(new_state, indent=1, sort_keys=True) + "\n")
    log(f"list of {new_list_date}: {len(strikes)} strikes, archive {len(records)}")
    return records, now, new_list_date, True


def build_site(records: list[dict], checked: dt.datetime, list_date: dt.date | None, now: dt.datetime,
               out_dir: Path = OUT, pages_state: Path = PAGES_STATE) -> int:
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    if not render.ADS_ENABLED:
        css += ".ad-slot{display:none}\n"
    css_version = hashlib.sha1(css.encode()).hexdigest()[:8]
    ctx = P.Ctx(records=records, today=now.date(), checked=checked, list_date=list_date, now=now, css_version=css_version)

    cities, operators, sectors = P.city_pages(ctx), P.operator_pages(ctx), P.sector_pages(ctx)
    days, months = P.notable_days(ctx), P.month_pages(ctx)
    ctx.pages = ({"/", "/citta/", "/aziende/", "/archivio/", static_pages.GUIDE_PATH, static_pages.ABOUT_PATH} | {f"/sciopero-{c.slug}/" for c in cities}
                 | {f"/sciopero-{o.slug}/" for o in operators} | {f"/{s.slug}/" for s in sectors}
                 | {P.date_slug(d) for d in days} | {P.month_slug(mo) for mo in months})

    out: list[P.Page] = [P.home(ctx, cities, sectors, operators, months), P.cities_index(ctx, cities),
                         P.operators_index(ctx, operators, sectors), P.archive_index(ctx, days, months)]
    out += [P.city_page(ctx, c, cities) for c in cities]
    out += [P.operator_page(ctx, o, operators) for o in operators]
    out += [P.sector_page(ctx, s, sectors, operators) for s in sectors]
    out += [P.day_page(ctx, d, days, cities) for d in days]
    out += [P.month_page(ctx, mo, months) for mo in months]
    out += [static_pages.guide(ctx), static_pages.about(ctx, len(records))]
    out += [static_pages.legal(ctx), static_pages.privacy(ctx), static_pages.open_data(ctx, len(records)), static_pages.not_found(ctx)]

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    # lastmod: when the content of the page last changed (the update time excluded).
    seen = load_json(pages_state, {})
    stamp_now = now.isoformat(timespec="minutes")
    updated = f"{checked:%d/%m/%Y} alle {checked:%H:%M}"
    entries, new_seen = [], {}
    for pg in out:
        h = hashlib.sha1(pg.html.encode()).hexdigest()[:16]
        old = seen.get(pg.path)
        lastmod = old["m"] if old and old["h"] == h else stamp_now
        new_seen[pg.path] = {"h": h, "m": lastmod}
        target = out_dir / ("404.html" if pg.path == "/404.html" else pg.path.strip("/") + "/index.html" if pg.path != "/" else "index.html")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(pg.html.replace(render.UPDATED, updated), encoding="utf-8")
        if pg.sitemap:
            entries.append((pg.path, lastmod))
    write_if_changed(pages_state, json.dumps(new_seen, indent=0, sort_keys=True) + "\n")

    # Calendars: one per city page and per passenger sector page.
    cal = out_dir / "calendario"
    cal.mkdir()
    for c in cities:
        recs = [r for r in records if P.city_own(r, c) or P.city_national(r)]
        (cal / f"{c.slug}.ics").write_text(feeds.ics(f"Scioperi {c.name}", recs, f"/sciopero-{c.slug}/", ctx.today), encoding="utf-8")
    for s in sectors:
        recs = [r for r in records if m.sector_of(r).key == s.key or (s.key != "generale" and P.general_for(r, s.key))]
        (cal / f"{s.key}.ics").write_text(feeds.ics(s.title, recs, f"/{s.slug}/", ctx.today), encoding="utf-8")
    (out_dir / "dati").mkdir(exist_ok=True)
    (out_dir / "dati" / "scioperi.csv").write_text(feeds.archive_csv(records), encoding="utf-8")

    assets = out_dir / "assets"
    (assets / "fonts").mkdir(parents=True)
    (assets / "style.css").write_text(css, encoding="utf-8")
    for f in (ROOT / "assets" / "fonts").iterdir():
        shutil.copy(f, assets / "fonts" / f.name)
    for name in ("og.png",):
        if (ROOT / "assets" / name).exists():
            shutil.copy(ROOT / "assets" / name, assets / name)
    shutil.copy(ROOT / "assets" / "favicon.svg", out_dir / "favicon.svg")
    (out_dir / "CNAME").write_text("scioperi.sillapps.com\n")
    (out_dir / "robots.txt").write_text(feeds.robots())
    (out_dir / "sitemap.xml").write_text(feeds.sitemap(entries))
    (out_dir / ".nojekyll").write_text("")
    if render.ADS_ENABLED and render.ADS_TXT:
        (out_dir / "ads.txt").write_text(render.ADS_TXT)  # exactly the AdSense seller line
    kinds = {}
    for pg in out:
        kinds[pg.kind] = kinds.get(pg.kind, 0) + 1
    log("pages: " + ", ".join(f"{k} {v}" for k, v in kinds.items()))
    return len(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rss")
    ap.add_argument("--list")
    ap.add_argument("--offline", action="store_true", help="build from the archive only")
    ap.add_argument("--now", help="Rome time, for tests: 2026-11-30T11:00")
    args = ap.parse_args()
    now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ROME) if args.now else dt.datetime.now(ROME).replace(second=0, microsecond=0)
    records, checked, list_date, fresh = update_data(args, now)
    if not records or checked is None:
        log("no data at all: nothing built")
        return 1
    build_site(records, checked.astimezone(ROME), list_date, now)
    if not fresh and now - checked > FAIL_AFTER:
        log(f"the list has not been read since {checked:%Y-%m-%d %H:%M}: failing")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
