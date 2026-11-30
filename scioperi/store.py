"""The archive: every strike ever seen in the MIT list, with its outcome.

One JSON file per month of the strike's first day (data/scioperi/2026-12.json),
one strike per line so that git diffs stay small. The MIT list drops a strike
once its day is over, so this archive is the only memory of the past: it is
committed by the hourly workflow when it changes (at most a few times a day,
as dates are kept to the day).
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from . import mit

FIELDS = [
    "id", "start", "end", "sector", "relevance", "region", "province", "category", "unions",
    "modality", "notes", "proclaimed", "first_seen", "last_seen", "outcome", "source",
]
# outcome: in_programma (still to come and listed), confermato (listed until its
# day, never revoked), revocato, differito (per the "Note" column), tolto
# (dropped from the list before its day without a note: most likely revoked).
OUTCOMES = ("in_programma", "confermato", "revocato", "differito", "tolto")


def _iso(d) -> str:
    return d.isoformat() if isinstance(d, (dt.date, dt.datetime)) else (d or "")


def notes_outcome(notes: str) -> str | None:
    """Revocato / differito read from the "Note" column (same rule as the app:
    a partial revocation, "REVOCATO LIMITATAMENTE A...", is not one)."""
    n = re.sub(r"\s+", " ", (notes or "").upper()).strip()
    if re.search(r"\b(DAL|DEL|PER|LIMITATAMENTE|PARZIAL)", n):
        return None
    m = re.match(r"^(SCIOPERO )?(REVOCATO|REVOCA|DIFFERITO|SOSPESO|ANNULLATO)\b", n)
    if not m:
        return None
    return "differito" if m.group(2) == "DIFFERITO" else "revocato"


def new_record(s: dict, first_seen: dt.date, source: str) -> dict:
    rec = {k: "" for k in FIELDS}
    rec.update(id=s["id"], first_seen=_iso(first_seen), last_seen=_iso(first_seen), source=source, outcome="in_programma")
    return rec


def refresh_record(rec: dict, s: dict, seen: dt.date) -> None:
    """The latest MIT text wins (a notice can change hours or add a note)."""
    for k in ("start", "end", "sector", "relevance", "region", "province", "category", "unions", "modality", "notes", "proclaimed"):
        v = _iso(s.get(k)) if k in ("start", "end", "proclaimed") else (s.get(k) or "")
        if v or k == "notes":
            rec[k] = v
    if _iso(seen) > rec["last_seen"]:
        rec["last_seen"] = _iso(seen)
    if _iso(seen) < rec["first_seen"]:
        rec["first_seen"] = _iso(seen)


def settle(rec: dict, today: dt.date, listed: bool) -> None:
    by_notes = notes_outcome(rec["notes"])
    start, end = dt.date.fromisoformat(rec["start"]), dt.date.fromisoformat(rec["end"])
    if by_notes:
        rec["outcome"] = by_notes
    elif listed:
        rec["outcome"] = "in_programma" if end >= today else "confermato"
    elif rec["outcome"] == "tolto":
        pass
    elif today < start:
        rec["outcome"] = "tolto"
    else:
        rec["outcome"] = "confermato"


def merge(records: list[dict], strikes: list[dict], today: dt.date) -> list[dict]:
    """Records updated with a fresh, complete list read on [today]."""
    by_id = {r["id"]: r for r in records}
    by_key = {(r["start"], mit.norm(r["category"]), mit.norm(r["unions"]), mit.norm(r["region"])): r for r in records}
    listed = set()
    for s in strikes:
        rec = by_id.get(s["id"]) or by_key.get((_iso(s["start"]), mit.norm(s["category"]), mit.norm(s["unions"]), mit.norm(s["region"])))
        if rec is None:
            rec = new_record(s, today, "mit")
            records.append(rec)
            by_id[rec["id"]] = rec
        elif rec["id"] != s["id"] and s["id"].isdigit() and not rec["id"].isdigit():
            rec["id"] = s["id"]  # the MIT id replaces a computed key
            by_id[rec["id"]] = rec
        refresh_record(rec, s, today)
        listed.add(rec["id"])
    for r in records:
        settle(r, today, r["id"] in listed)
    return records


def load_all(folder: Path) -> list[dict]:
    out = []
    for f in sorted(folder.glob("*.json")):
        for rec in json.loads(f.read_text(encoding="utf-8")):
            out.append({k: rec.get(k, "") for k in FIELDS})
    return out


def dump_month(records: list[dict]) -> str:
    rows = sorted(records, key=lambda r: (r["start"], r["end"], r["sector"], r["region"], r["id"]))
    lines = [json.dumps({k: r[k] for k in FIELDS}, ensure_ascii=False, separators=(",", ":")) for r in rows]
    return "[\n" + ",\n".join(lines) + "\n]\n"


def save_all(folder: Path, records: list[dict]) -> int:
    """Writes the month files that changed. Returns the number written."""
    folder.mkdir(parents=True, exist_ok=True)
    months: dict[str, list[dict]] = {}
    for r in records:
        months.setdefault(r["start"][:7], []).append(r)
    written = 0
    for month, recs in months.items():
        f = folder / f"{month}.json"
        text = dump_month(recs)
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
            written += 1
    return written
