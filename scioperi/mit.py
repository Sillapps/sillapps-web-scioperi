"""Reading the official strike list of the Ministero delle Infrastrutture e
dei Trasporti (MIT): the RSS feed for the strikes, the web table for the
"Note" column (revocations, deferrals, exclusions), which the feed lacks.

Copied from sillapps.github.io/scioperi/build_oggi.py (same parsing and the
same traps already solved), with the proclamation date kept for the archive.
"""

from __future__ import annotations

import datetime as dt
import html
import re
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

RSS_URL = "https://scioperi.mit.gov.it/mit2/public/scioperi/rss"
LIST_URL = "https://scioperi.mit.gov.it/mit2/public/scioperi"

# scioperi.mit.gov.it answers only from Italy since 2026-10-23, and GitHub
# runners are not in Italy. The Cloudflare Worker "scioperi-relay" (account
# sillapps.pro, placement Milan) serves these two pages. Since 2026-12-11 the
# MIT URLs answer 404: the relay rebuilds the same two formats from the new
# list scioperi.mit.gov.it/scioperi (code and notes in
# sillapps-strike-it/tools/relay). fetch() tries the relay first, then the MIT
# directly.
RELAY = {
    RSS_URL: "https://scioperi-relay.sillapps-pro.workers.dev/rss",
    LIST_URL: "https://scioperi-relay.sillapps-pro.workers.dev/list",
}
USER_AGENT = "scioperi.sillapps.com (contact@sillapps.com)"


def norm(s: str) -> str:
    """Lowercase ASCII letters and digits only: "Forlì-Cesena" -> "forlicesena"."""
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if c.isascii() and c.isalnum())


def unescape_all(s: str) -> str:
    """Plain text from MIT text that may carry HTML entities once or twice
    ("MODALITA&amp;#x27;" in the feed's description, after the XML parser,
    is still "MODALITA&#x27;"). Stops when nothing changes."""
    s = s or ""
    for _ in range(3):
        u = html.unescape(s)
        if u == s:
            break
        s = u
    return s


def squeeze(s: str) -> str:
    return re.sub(r"\s+", " ", unescape_all(s)).strip()


def parse_date(s: str | None) -> dt.date | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    if not m:
        return None
    try:
        return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def _get(url: str, timeout: int) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def fetch(url: str, attempts: int = 2) -> str:
    sources = [RELAY[url], url] if url in RELAY else [url]
    errors = []
    for src in sources:
        last: Exception | None = None
        for attempt in range(attempts):
            try:
                return _get(src, 40)
            except Exception as e:  # noqa: BLE001 - any network error means "no update"
                last = e
                time.sleep(5 * (attempt + 1))
        errors.append(f"{src}: {last}")
    raise RuntimeError("; ".join(errors))


def parse_rss(xml: str) -> tuple[list[dict], dt.date | None]:
    """Strikes of the feed and the list date. Raises ValueError when the
    document is not the feed, so a broken download never reads as "no strike"."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as e:
        raise ValueError(f"not XML: {e}") from e
    channel = root.find("channel")
    if channel is None:
        raise ValueError("RSS without channel")
    m = re.search(r"data:\s*([\d/]+)", channel.findtext("description") or "")
    list_date = parse_date(m.group(1)) if m else None
    items = channel.findall("item")
    out = []
    for item in items:
        title = squeeze(item.findtext("title") or "")
        fields: dict[str, str] = {}
        for line in re.split(r"<br\s*/?>", item.findtext("description") or "", flags=re.I):
            i = line.find(":")
            if i > 0:
                fields[norm(line[:i])] = squeeze(line[i + 1:])
        start = parse_date((re.search(r"Data inizio:\s*([\d/]+)", title, re.I) or [None, None])[1])
        if start is None:
            continue
        end = parse_date(fields.get("datafine")) or start
        guid = item.findtext("guid") or ""
        gm = re.search(r"(\d+)\s*$", guid)
        proclaimed = parse_date(fields.get("dataproclamazione"))
        s = {
            "id": gm.group(1) if gm else "",
            "start": start,
            "end": max(end, start),
            "modality": fields.get("modalita", ""),
            "sector": fields.get("settore", ""),
            "relevance": fields.get("rilevanza", ""),
            "region": fields.get("regione", ""),
            "province": fields.get("provincia", ""),
            "unions": fields.get("sindacati", ""),
            "category": fields.get("categoriainteressata", ""),
            "proclaimed": proclaimed,
            "notes": "",
        }
        if not s["id"]:
            s["id"] = "k" + natural_key(s)
        out.append(s)
    # Unreadable items mean the format changed: no update rather than a wrong one.
    if items and len(out) * 2 <= len(items):
        raise ValueError(f"unreadable items: {len(items) - len(out)} of {len(items)}")
    return out, list_date


class _Table(HTMLParser):
    """Rows of <table id="scioperiLarge"><tbody>."""

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.in_body = False
        self.rows: list[list[str]] = []
        self.cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.depth or dict(attrs).get("id") == "scioperiLarge":
                self.depth += 1
        elif self.depth == 1 and tag == "tbody":
            self.in_body = True
        elif self.depth == 1 and self.in_body and tag == "tr":
            self.rows.append([])
        elif self.depth == 1 and self.in_body and tag == "td" and self.rows:
            self.cell = []

    def handle_endtag(self, tag):
        if tag == "table" and self.depth:
            self.depth -= 1
        elif tag == "tbody":
            self.in_body = False
        elif tag == "td" and self.cell is not None:
            self.rows[-1].append(squeeze(" ".join(self.cell)))
            self.cell = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def note_key(start: dt.date, sector: str, category: str, unions: str, region: str) -> str:
    return f"{start}|{norm(sector)}|{norm(category)}|{norm(unions)}|{norm(region)}"


def parse_notes(page: str) -> tuple[dict[str, str], int]:
    """Notes of the web table by note_key, and the number of rows read."""
    t = _Table()
    t.feed(page)
    if not t.rows:
        raise ValueError("strike table not found")
    out = {}
    rows = 0
    # "", Inizio, Fine, Sindacati, Settore, Categoria, Modalità, Rilevanza,
    # Note, Data proclamazione, Regione, Provincia, Data ricezione.
    for c in t.rows:
        if len(c) < 13:
            continue
        start = parse_date(c[1])
        if not start:
            continue
        rows += 1
        if c[8]:
            out[note_key(start, c[4], c[5], c[3], c[10])] = c[8]
    return out, rows


def attach_notes(strikes: list[dict], notes: dict[str, str]) -> None:
    for s in strikes:
        s["notes"] = notes.get(note_key(s["start"], s["sector"], s["category"], s["unions"], s["region"]), "")


def natural_key(s: dict) -> str:
    """Stable key of a strike without a MIT id (FNV-1a, as the app)."""
    text = f"{s['start']}|{norm(s['sector'])}|{norm(s['category'])}|{norm(s['unions'])}|{norm(s['region'])}"
    h = 0x811C9DC5
    for ch in text.encode():
        h = ((h ^ ch) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


def read_list(rss: str, page: str) -> tuple[list[dict], dt.date | None]:
    """Both documents together, notes attached. Raises ValueError if either
    is not what we expect, or if they disagree too much (a half page)."""
    strikes, list_date = parse_rss(rss)
    notes, rows = parse_notes(page)
    if strikes and rows * 2 < len(strikes):
        raise ValueError(f"web table has {rows} rows for {len(strikes)} feed items")
    attach_notes(strikes, notes)
    return strikes, list_date
