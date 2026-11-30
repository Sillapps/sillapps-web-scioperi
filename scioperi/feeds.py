"""Calendar files (.ics), the CSV of the archive, sitemap and robots."""

from __future__ import annotations

import csv
import datetime as dt
import io

from . import model as m
from .render import SITE
from .store import FIELDS


def _fold(line: str) -> str:
    """RFC 5545: lines of at most 75 octets, continued with a space."""
    out, cur = [], b""
    for ch in line:
        b = ch.encode()
        if len(cur) + len(b) > 74:
            out.append(cur.decode())
            cur = b" " + b
        else:
            cur += b
    out.append(cur.decode())
    return "\r\n".join(out)


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def ics(name: str, recs: list[dict], page_url: str, today: dt.date) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sillapps//scioperi.sillapps.com//IT", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", f"X-WR-CALNAME:{_esc(name)}", "X-WR-TIMEZONE:Europe/Rome",
             "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    since = today - dt.timedelta(days=60)
    for r in sorted(recs, key=lambda r: (r["start"], r["id"])):
        if m.d(r, "end") < since or m.virtual(r):
            continue
        st = m.status(r)
        sec = m.sector_of(r)
        hrs, _ = m.hours_text(r)
        summary = f"Sciopero {sec.label.lower()}: {m.where_text(r)}"
        if st:
            summary = f"{m.STATUS_TEXT[st]}: {summary}"
        desc = "\n".join(x for x in (hrs or r["modality"], r["category"], f"Sindacati: {r['unions']}" if r["unions"] else "",
                                     f"Note: {r['notes']}" if r["notes"] else "",
                                     "Fonte: Ministero delle Infrastrutture e dei Trasporti (scioperi.mit.gov.it), licenza CC BY 3.0 IT.") if x)
        stamp = (r["first_seen"] or r["start"]).replace("-", "") + "T000000Z"
        lines += ["BEGIN:VEVENT", f"UID:{r['id']}@scioperi.sillapps.com", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{m.d(r):%Y%m%d}", f"DTEND;VALUE=DATE:{m.d(r, 'end') + dt.timedelta(days=1):%Y%m%d}",
                  f"SUMMARY:{_esc(summary)}", f"DESCRIPTION:{_esc(desc)}", f"URL:{SITE}{page_url}",
                  "TRANSP:TRANSPARENT", f"STATUS:{'CANCELLED' if st in ('revocato', 'differito', 'tolto') else 'CONFIRMED'}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(_fold(x) for x in lines) + "\r\n"


def archive_csv(records: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    for r in sorted(records, key=lambda r: (r["start"], r["id"])):
        w.writerow([r[k] for k in FIELDS])
    return buf.getvalue()


def sitemap(entries: list[tuple[str, str]]) -> str:
    urls = "".join(f"<url><loc>{SITE}{p}</loc><lastmod>{lm}</lastmod></url>\n" for p, lm in sorted(entries))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'


def robots() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n"
