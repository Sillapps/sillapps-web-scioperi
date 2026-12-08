"""Every page of the site, and the rules that decide whether a page exists.

A page exists only when it has data of its own. Thresholds (README, "Seuils"):
- city: at least CITY_MIN strikes of its own (local or regional, passenger
  transport or general) in the last 12 months plus the ones announced;
- sector: at least 2 strikes of its own, or 1 of its own plus general
  strikes that name it, for a total of TOPIC_MIN;
- company: at least 2 strikes of its own; 1 is enough, with general strikes
  of its sector for a total of TOPIC_MIN, for a rail company or a company
  whose guaranteed bands we publish (fasce.py);
- day: a national strike of a passenger sector (whatever its outcome, an
  archive page says it was revoked), or at least DAY_MIN strikes that day;
- month: at least MONTH_MIN strikes, from the first month fully covered by
  the archive (ARCHIVE_START).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from . import fasce, model as m
from .render import (SITE, SITE_NAME, MIT_LIST, LICENCE_URL, ad_slot, app_line, e, fasce_box, history_table, layout,
                     month_chart, sector_hours_list, strike_list, tile)

ARCHIVE_START = dt.date(2026, 9, 27)   # first strike recorded by Sillapps
FIRST_FULL_MONTH = dt.date(2026, 10, 1)
CITY_MIN = 3
TOPIC_MIN = 3
DAY_MIN = 3
MONTH_MIN = 3
UPCOMING_DAYS = 14
NATIONAL_ON_CITY_DAYS = 30


@dataclass
class Page:
    path: str
    html: str
    kind: str
    sitemap: bool = True


@dataclass
class Ctx:
    records: list[dict]
    today: dt.date
    checked: dt.datetime            # last successful read of the MIT list (Rome time)
    list_date: dt.date | None
    now: dt.datetime
    css_version: str = ""
    pages: set = field(default_factory=set)   # paths that exist, for links

    @property
    def unsure(self) -> bool:
        """The list is too old to say "no strike" (more than 26 hours)."""
        return self.now - self.checked > dt.timedelta(hours=26)

    def stale_notice(self) -> str:
        if self.now - self.checked <= dt.timedelta(hours=6):
            return ""
        return (f'<p class="warn">L\'elenco ufficiale non è stato letto dal {self.checked:%d/%m/%Y} alle {self.checked:%H:%M}: '
                f'nel frattempo possono esserci scioperi nuovi o revocati. Controlla l\'<a href="{MIT_LIST}">elenco del Ministero</a>.</p>')

    @property
    def since(self) -> dt.date:
        return self.today - dt.timedelta(days=365)


def by_date(recs):
    return sorted(recs, key=lambda r: (r["start"], m.status(r) is not None, [s.key for s in m.SECTORS + [m.OTHER]].index(m.sector_of(r).key), m.where_text(r)))


def visible(r: dict) -> bool:
    """Virtual strikes leave service as usual: listed, never counted."""
    return not m.virtual(r)


def window(ctx: Ctx, recs):
    return [r for r in recs if m.d(r, "end") >= ctx.since]


def upcoming(ctx: Ctx, recs):
    return by_date([r for r in recs if m.d(r, "end") >= ctx.today])


def past(ctx: Ctx, recs):
    return sorted([r for r in recs if m.d(r, "end") < ctx.today and m.d(r) >= ctx.since], key=lambda r: r["start"], reverse=True)


def count_label(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def summary_of(r: dict) -> str:
    sec = m.sector_of(r)
    hrs, _ = m.hours_text(r)
    s = f"{m.label_of(r)} {m.where_phrase(r)}"
    return s + (f", {hrs[0].lower() + hrs[1:]}" if hrs else "")


def months_chart(ctx: Ctx, recs, label: str) -> str:
    start = max(FIRST_FULL_MONTH, (ctx.today.replace(day=1) - dt.timedelta(days=330)).replace(day=1))
    counts = {}
    for r in recs:
        if m.virtual(r) or m.status(r) in ("revocato", "differito", "tolto"):
            continue
        k = m.d(r).replace(day=1)
        counts[k] = counts.get(k, 0) + 1
    last = max([k for k in counts] + [ctx.today.replace(day=1)])
    out, cur = [], start
    while cur <= last:
        out.append((cur, counts.get(cur, 0), cur > ctx.today.replace(day=1)))
        cur = (cur + dt.timedelta(days=32)).replace(day=1)
    return month_chart(out, label)


def archive_note() -> str:
    return (f'<p class="meta">L\'archivio parte dal {ARCHIVE_START.day} settembre {ARCHIVE_START.year}: il Ministero toglie dall\'elenco gli scioperi passati, '
            "quindi lo storico è quello registrato da questo sito.</p>")


def history_start(ctx: Ctx) -> dt.date:
    """First day of the "storico" counts: 12 months back, or the start of the
    archive while it holds less than 12 months."""
    return max(ctx.since, ARCHIVE_START)


def history_opening(ctx: Ctx) -> str:
    start = history_start(ctx)
    if start == ARCHIVE_START:
        return f"Dal {start.day} {m.MONTHS[start.month - 1]} {start.year} (inizio del nostro archivio)"
    return "Negli ultimi 12 mesi"


def counted(ctx: Ctx, recs) -> list[dict]:
    """Strikes of the "storico": started between history_start and today,
    neither virtual nor a general strike that leaves transport out."""
    start = history_start(ctx)
    return [r for r in recs if visible(r) and m.status(r) != "esclusi" and start <= m.d(r) <= ctx.today]


def held(r: dict) -> bool:
    return m.status(r) not in ("revocato", "differito", "tolto")


def plural(n: int, one: str, many: str) -> str:
    return one if n == 1 else many


def history_sentences(ctx: Ctx, recs: list[dict], subject_verb: tuple[str, str]) -> list[str]:
    """Plain sentences with the numbers of the "storico". recs: counted().
    subject_verb: what the strikes did, singular and plural ("ha riguardato
    ATM Milano", "hanno riguardato ATM Milano")."""
    opening = history_opening(ctx)
    n = len(recs)
    if not n:
        return [f"{opening} nessuno sciopero {subject_verb[0]}."]
    out = [f"{opening} {count_label(n, 'sciopero', 'scioperi')} {plural(n, *subject_verb)}."]
    off = {}
    for r in recs:
        st = m.status(r)
        if st in ("revocato", "differito", "tolto"):
            off[st] = off.get(st, 0) + 1
    if off:
        words = {"revocato": ("revocato", "revocati"), "differito": ("rinviato", "rinviati"), "tolto": ("tolto dall'elenco", "tolti dall'elenco")}
        parts = [f"{k} {plural(k, *words[st])}" for st, k in sorted(off.items(), key=lambda kv: -kv[1])]
        total = sum(off.values())
        out.append(f"Di questi, {', '.join(parts[:-1]) + ' e ' + parts[-1] if len(parts) > 1 else parts[0]} prima della data"
                   + (f": gli altri {n - total} sono rimasti in elenco fino al giorno previsto." if n - total > 1 else
                      ": l'altro è rimasto in elenco fino al giorno previsto." if n - total == 1 else "."))
    months = {}
    for r in recs:
        k = m.d(r).replace(day=1)
        if held(r) and k >= FIRST_FULL_MONTH:
            months[k] = months.get(k, 0) + 1
    if len(months) >= 2:
        top = max(months.values())
        best = [k for k, v in months.items() if v == top]
        if len(best) == 1 and top >= 2:
            mo = best[0]
            out.append(f"Il mese con più scioperi è stato {m.MONTHS[mo.month - 1]} {mo.year}, con {top}.")
    return out


def last_held(ctx: Ctx, recs: list[dict]) -> dict | None:
    done = [r for r in recs if held(r) and m.d(r, "end") < ctx.today]
    return max(done, key=lambda r: (r["end"], r["start"])) if done else None


def last_sentence(ctx: Ctx, r: dict | None, what: str) -> str:
    """HTML: "L'ultimo sciopero confermato è stato <what>, <date>." """
    if not r:
        return ""
    day = m.long_date(m.d(r), year=True)
    link = date_slug(m.d(r))
    day_html = f'<a href="{link}">{e(day)}</a>' if link in ctx.pages else e(day)
    return f"L'ultimo sciopero confermato è stato {e(what)}, {day_html}."


def sector_breakdown(recs: list[dict]) -> str:
    """ "6 di bus, metro e tram; 3 dei treni; 2 generali", by count."""
    by = {}
    for r in recs:
        s = m.sector_of(r)
        by[s.key] = by.get(s.key, 0) + 1
    order = [s.key for s in m.SECTORS + [m.OTHER]]
    items = sorted(by.items(), key=lambda kv: (-kv[1], order.index(kv[0])))
    def noun(k: str, n: int) -> str:
        if k == "generale":
            return plural(n, "generale", "generali")
        return (m.SECTOR_BY_KEY.get(k) or m.OTHER).noun or "di altri settori"
    return "; ".join(f"{n} {noun(k, n)}" for k, n in items)


def history_text(sentences: list[str], extra_html: str = "") -> str:
    body = " ".join(e(s) for s in sentences)
    return f'<p class="lead">{body}{" " + extra_html if extra_html else ""}</p>'


# --- Classification helpers ----------------------------------------------------

def city_own(r: dict, city: m.City) -> bool:
    return m.touches_city(r, city) in ("locale", "regionale")


def counts_for_city(r: dict) -> bool:
    """Strikes that make a city page worth having: people's transport only
    (a regional lorry strike is listed on the page, not counted)."""
    return visible(r) and (m.sector_of(r).passenger or m.sector_of(r).key == "generale")


def city_national(r: dict) -> bool:
    return m.reach(r).scope == "nazionale" and m.sector_of(r).passenger


def operator_direct(r: dict, op: m.Operator) -> bool:
    return any(o.slug == op.slug for o in m.operators_of(r))


def general_for(r: dict, sector_key: str, region: str | None = None) -> bool:
    """A general strike that names (or may involve) the sector."""
    if m.sector_of(r).key != "generale" or sector_key not in m.involved_sectors(r):
        return False
    reach = m.reach(r)
    return reach.scope == "nazionale" or (region is not None and reach.region == region)


def day_notable(recs_of_day: list[dict]) -> bool:
    vis = [r for r in recs_of_day if visible(r)]
    if len(vis) >= DAY_MIN:
        return True
    return any(m.reach(r).scope == "nazionale" and m.sector_of(r).passenger for r in vis)


def date_slug(day: dt.date) -> str:
    return f"/sciopero-{day.day}-{m.MONTHS[day.month - 1]}-{day.year}/"


def day_anchor(ctx: "Ctx", day: dt.date) -> str:
    """The day on its month page (every day with a strike has a heading there)."""
    p = month_slug(day.replace(day=1))
    return f"{p}#g{day:%Y%m%d}" if p in ctx.pages else ""


def month_slug(month: dt.date) -> str:
    return f"/scioperi-{m.MONTHS[month.month - 1]}-{month.year}/"


# --- Selection ---------------------------------------------------------------

def strikes_on(ctx: Ctx, day: dt.date):
    return [r for r in ctx.records if m.on_day(r, day)]


def notable_days(ctx: Ctx) -> list[dt.date]:
    days = set()
    for r in ctx.records:
        d = m.d(r)
        while d <= m.d(r, "end"):
            days.add(d)
            d += dt.timedelta(days=1)
    return sorted(d for d in days if day_notable(strikes_on(ctx, d)))


def city_pages(ctx: Ctx) -> list[m.City]:
    out = []
    for c in m.CITIES:
        own = [r for r in window(ctx, ctx.records) if counts_for_city(r) and city_own(r, c)]
        if len(own) >= CITY_MIN:
            out.append(c)
    return out


def topic_ok(direct: list[dict], general: list[dict], major: bool = True) -> bool:
    return len(direct) >= 2 or (major and len(direct) >= 1 and len(direct) + len(general) >= TOPIC_MIN)


def operator_pages(ctx: Ctx) -> list[m.Operator]:
    out = []
    for o in m.OPERATORS:
        recs = [r for r in window(ctx, ctx.records) if visible(r)]
        direct = [r for r in recs if operator_direct(r, o)]
        region = m.CITY_BY_SLUG[o.city].region if o.city else None
        general = [r for r in recs if general_for(r, o.sector, region)]
        # A company with one strike only gets a page when it is a main one
        # (trains, or a company whose guaranteed bands we publish).
        if topic_ok(direct, general, major=o.sector == "treni" or o.slug in fasce.BY_OPERATOR):
            out.append(o)
    return out


def sector_pages(ctx: Ctx) -> list[m.Sector]:
    out = []
    for s in m.SECTORS:
        if not s.slug:
            continue
        recs = [r for r in window(ctx, ctx.records) if visible(r)]
        direct = [r for r in recs if m.sector_of(r).key == s.key]
        general = [r for r in recs if s.key != "generale" and general_for(r, s.key)]
        if topic_ok(direct, general):
            out.append(s)
    return out


def month_pages(ctx: Ctx) -> list[dt.date]:
    counts = {}
    for r in ctx.records:
        k = m.d(r).replace(day=1)
        if k >= FIRST_FULL_MONTH and visible(r):
            counts[k] = counts.get(k, 0) + 1
    return sorted(k for k, n in counts.items() if n >= MONTH_MIN)


# --- Shared blocks -------------------------------------------------------------

def answer_block(ctx: Ctx, recs_today: list[dict], recs_tomorrow: list[dict], where: str) -> str:
    """Today and tomorrow, as the yellow board at the top."""
    def line(label: str, day: dt.date, recs: list[dict]) -> str:
        act = [r for r in recs if m.active(r)]
        off = [r for r in recs if not m.active(r)]
        if ctx.unsure:
            verdict, cls = "Elenco non aggiornato: controlla sul sito del Ministero", "unk"
        elif act:
            verdict, cls = ("Sì, " + count_label(len(act), "sciopero", "scioperi") + " in elenco"), "yes"
        else:
            verdict, cls = "Nessuno sciopero in elenco", "no"
        items = "".join(f"<li>{e(summary_of(r))}</li>" for r in act[:5])
        more = f'<li>e altri {len(act) - 5}, qui sotto</li>' if len(act) > 5 else ""
        offs = f'<p class="board-off">{e(count_label(len(off), "sciopero revocato o senza effetti", "scioperi revocati o senza effetti"))}</p>' if off else ""
        return (f'<div class="board-row {cls}"><p class="board-day">{label} <span>{e(m.long_date(day))}</span></p>'
                f'<p class="board-answer">{e(verdict)}</p>{"<ul>" + items + more + "</ul>" if items else ""}{offs}</div>')
    tomorrow = ctx.today + dt.timedelta(days=1)
    return (f'<section class="board" aria-label="Scioperi di oggi e domani {e(where)}">'
            f'{line("Oggi", ctx.today, recs_today)}{line("Domani", tomorrow, recs_tomorrow)}</section>')


def next_line(ctx: Ctx, recs: list[dict], what: str, sector: str = "") -> str:
    nxt = [r for r in upcoming(ctx, recs) if m.active(r) and m.d(r) > ctx.today]
    if not nxt:
        return f'<p class="next">Nessun altro sciopero {e(what)} in elenco per ora.</p>'
    r = nxt[0]
    link = date_slug(m.d(r))
    day = m.long_date(m.d(r), year=True)
    day_html = f'<a href="{link}">{e(day)}</a>' if link in ctx.pages else e(day)
    extra = ""
    if sector and m.sector_of(r).key == "generale":
        hours = dict(m.sector_hours(r))
        if sector in hours:
            extra = f" ({m.low(m.SECTOR_BY_KEY[sector].label)}: {hours[sector]})"
    return f'<p class="next">Prossimo sciopero {e(what)}: <strong>{day_html}</strong>, {e(summary_of(r)[0].lower() + summary_of(r)[1:])}{e(extra)}.</p>'


def updated_line(ctx: Ctx) -> str:
    ld = f"elenco del Ministero del {ctx.list_date:%d/%m/%Y}" if ctx.list_date else "elenco del Ministero"
    return f'<p class="updated">Dati: {ld}, letto il {ctx.checked:%d/%m/%Y} alle {ctx.checked:%H:%M}.</p>'


def links_block(title: str, items: list[tuple[str, str, str]]) -> str:
    """items: (path, name, detail)."""
    if not items:
        return ""
    lis = "".join(f'<li>{f"<a href={chr(34)}{p}{chr(34)}>{e(n)}</a>" if p else f"<b>{e(n)}</b>"}{f" <span>{e(d)}</span>" if d else ""}</li>' for p, n, d in items)
    return f'<section class="links"><h2>{e(title)}</h2><ul class="linklist">{lis}</ul></section>'


def ics_link(path: str, what: str) -> str:
    return (f'<p class="ics"><a href="{path}">Calendario degli scioperi {e(what)} (.ics)</a>: '
            "aggiungilo al calendario del telefono come abbonamento, si aggiorna da solo.</p>")


def dataset_ld(ctx: Ctx) -> dict:
    return {
        "@context": "https://schema.org", "@type": "Dataset",
        "name": "Scioperi dei trasporti in Italia",
        "description": "Gli scioperi dei trasporti in Italia dall'elenco ufficiale del Ministero delle Infrastrutture e dei Trasporti, con lo storico degli scioperi passati e il loro esito.",
        "url": SITE + "/dati/", "inLanguage": "it", "isAccessibleForFree": True,
        "license": LICENCE_URL,
        "isBasedOn": MIT_LIST,
        "creator": {"@type": "Organization", "name": "Sillapps", "url": "https://sillapps.com/"},
        "temporalCoverage": f"{ARCHIVE_START.isoformat()}/..", "spatialCoverage": "Italia",
        "dateModified": ctx.checked.isoformat(timespec="minutes"),
        "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + "/dati/scioperi.csv"}],
    }


def page(ctx: Ctx, path: str, kind: str, **kw) -> Page:
    return Page(path, layout(path=path, ctx=ctx, css_version=ctx.css_version, **kw), kind, sitemap=not kw.get("noindex", False))


# --- Home --------------------------------------------------------------------------

def home(ctx: Ctx, cities, sectors, operators, months) -> Page:
    today, tomorrow = ctx.today, ctx.today + dt.timedelta(days=1)
    t, tm = by_date(strikes_on(ctx, today)), by_date(strikes_on(ctx, tomorrow))
    n_today = sum(1 for r in t if m.active(r))
    horizon = today + dt.timedelta(days=UPCOMING_DAYS)
    soon = by_date([r for r in ctx.records if tomorrow < m.d(r) <= horizon])
    days_html = []
    for day in sorted({m.d(r) for r in soon}):
        recs = [r for r in soon if m.d(r) == day]
        link = date_slug(day)
        head = f'<a href="{link}">{e(m.long_date(day).capitalize())}</a>' if link in ctx.pages else e(m.long_date(day).capitalize())
        days_html.append(f'<h3 class="dayhead">{head} <span>{e(count_label(len(recs), "sciopero", "scioperi"))}</span></h3>{strike_list(recs, today, ctx.pages, show_date=False)}')
    later = [r for r in upcoming(ctx, ctx.records) if m.d(r) > horizon]
    body = [
        updated_line(ctx),
        answer_block(ctx, t, tm, "in Italia"),
        next_line(ctx, [r for r in ctx.records if m.reach(r).scope == "nazionale" and m.sector_of(r).passenger], "nazionale"),
        app_line(),
    ]
    if t:
        body.append(f'<h2>Oggi, {e(m.long_date(today))}</h2>{strike_list(t, today, ctx.pages, show_date=False)}')
    if tm:
        body.append(f'<h2>Domani, {e(m.long_date(tomorrow))}</h2>{strike_list(tm, today, ctx.pages, show_date=False)}')
    body.append(f'<h2>Nei prossimi {UPCOMING_DAYS} giorni</h2>')
    body.append("".join(days_html) if days_html else f'<p>Nessuno sciopero in elenco fino a {e(m.long_date(horizon))}.</p>')
    body.append(ad_slot("home-top"))
    if later:
        nxt = [(date_slug(d), m.long_date(d, year=True).capitalize(), count_label(sum(1 for r in later if m.d(r) == d), "sciopero", "scioperi"))
               for d in sorted({m.d(r) for r in later})]
        body.append(links_block("Più avanti", [(p if p in ctx.pages else day_anchor(ctx, d), n, x) for (p, n, x), d in zip(nxt[:12], sorted({m.d(r) for r in later}))]))
    body.append(links_block("Sciopero nella tua città", [(f"/sciopero-{c.slug}/", f"Sciopero {c.name}", city_next(ctx, c)) for c in cities]))
    body.append(links_block("Per tipo di trasporto", [(f"/{s.slug}/", s.title, "") for s in sectors]))
    body.append(links_block("Per mese", [(month_slug(mo), f"Scioperi {m.MONTHS[mo.month - 1]} {mo.year}", "") for mo in months]))
    body.append(links_block("Da sapere", [
        ("/come-funziona-sciopero/", "Come funziona uno sciopero", "preavviso, fasce di garanzia, franchigie, revoche"),
        ("/chi-siamo/", "Chi siamo", "chi pubblica il sito, da dove vengono i dati")]))
    verdict = f"{count_label(n_today, 'sciopero', 'scioperi')} dei trasporti in elenco" if n_today else "nessuno sciopero dei trasporti in elenco"
    if ctx.unsure:
        verdict = "controlla l'elenco ufficiale del Ministero"
    nxt = [r for r in upcoming(ctx, ctx.records) if m.active(r) and m.d(r) > today]
    nxt_txt = f" Prossimo: {m.short_date(m.d(nxt[0]))}, {m.low(m.sector_of(nxt[0]).label)}." if nxt else ""
    desc = f"Oggi, {m.long_date(today)}: {verdict}.{nxt_txt} Treni, bus, metro, aerei e traghetti, dall'elenco ufficiale del Ministero."
    return page(ctx, "/", "home",
                title=f"Sciopero oggi, {m.long_date(today)} {today.year}: treni, bus, aerei",
                description=desc, h1=f"Sciopero oggi in Italia, {e(m.long_date(today))}",
                body="\n".join(body), crumbs=None, jsonld=[dataset_ld(ctx), {
                    "@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE + "/", "inLanguage": "it"}])


# --- City --------------------------------------------------------------------------

def city_history(ctx: Ctx, c: m.City, own: list[dict], nat: list[dict]) -> str:
    """The numbers of the archive for one city, in a few sentences."""
    recs = counted(ctx, own)
    s = history_sentences(ctx, recs, (f"locale o regionale ha toccato {c.name}", f"locali o regionali hanno toccato {c.name}"))
    if len(recs) >= 2:
        s.insert(1, f"Per tipo di trasporto: {sector_breakdown(recs)}.")
    nat_n = sum(1 for r in counted(ctx, nat) if held(r))
    tail = ""
    if nat_n:
        tail = (f" Nello stesso periodo {plural(nat_n, 'c' + chr(39) + 'è stato', 'ci sono stati')} anche "
                f"{count_label(nat_n, 'sciopero nazionale', 'scioperi nazionali')} dei trasporti, che {plural(nat_n, 'vale', 'valgono')} "
                f"anche a {c.name} (revocati esclusi).")
    last = last_held(ctx, recs)
    detail = ""
    if last:
        label = m.label_of(last)
        what = label[len("Sciopero "):].lower() if label.startswith("Sciopero ") else m.sector_of(last).noun
        detail = f"quello {what} {m.where_phrase(last)}"
    return history_text(s, (last_sentence(ctx, last, detail) + e(tail)).strip())


def city_page(ctx: Ctx, c: m.City, cities) -> Page:
    today = ctx.today
    own = [r for r in ctx.records if city_own(r, c)]
    nat = [r for r in ctx.records if city_national(r)]
    touching = own + nat
    t = by_date([r for r in touching if m.on_day(r, today)])
    tm = by_date([r for r in touching if m.on_day(r, today + dt.timedelta(days=1))])
    up_own = upcoming(ctx, own)
    up_nat = [r for r in upcoming(ctx, nat) if m.d(r) <= today + dt.timedelta(days=NATIONAL_ON_CITY_DAYS)]
    hist = past(ctx, own)
    ops = {}
    for r in window(ctx, own):
        for o in m.operators_of(r):
            ops[o.slug] = ops.get(o.slug, 0) + 1
    local_ops = [o for o in m.OPERATORS if o.city == c.slug or o.slug in ops]
    body = [updated_line(ctx), answer_block(ctx, t, tm, f"a {c.name}"), next_line(ctx, own, f"locale a {c.name}"),
            next_line(ctx, nat, "nazionale", "mezzi"), app_line()]
    body.append(f'<h2>Scioperi in programma a {e(c.name)}</h2>')
    if up_own:
        body.append(f'<p class="lead">Scioperi locali e regionali che toccano {e(c.name)}: {len(up_own)} in elenco.</p>' + strike_list(up_own, today, ctx.pages))
    else:
        body.append(f"<p>Nessuno sciopero locale o regionale in elenco per {e(c.name)}.</p>")
    body.append(ad_slot("city-top"))
    # Guaranteed bands of the city's companies, only where an official page gives them.
    boxes = [fasce_box(fasce.BY_OPERATOR[o.slug], f"Fasce di garanzia {o.name}") for o in local_ops if o.slug in fasce.BY_OPERATOR]
    if boxes:
        body.append("<h2>Fasce di garanzia</h2>" + "".join(boxes))
    if local_ops:
        items = []
        for o in local_ops:
            p = f"/sciopero-{o.slug}/"
            n = ops.get(o.slug, 0)
            detail = f"{o.note}. {count_label(n, 'sciopero', 'scioperi')} negli ultimi 12 mesi" if n else o.note
            items.append((p if p in ctx.pages else "", o.name, detail))
        lis = "".join(f'<li>{f"<a href={chr(34)}{p}{chr(34)}>{e(n)}</a>" if p else f"<b>{e(n)}</b>"} <span>{e(d)}</span></li>' for p, n, d in items)
        body.append(f'<section class="links"><h2>Aziende negli scioperi di {e(c.name)}</h2><ul class="linklist">{lis}</ul></section>')
    body.append(f"<h2>Storico a {e(c.name)}: ultimi 12 mesi</h2>")
    body.append(city_history(ctx, c, own, nat))
    body.append(months_chart(ctx, [r for r in own if m.status(r) != "esclusi"], f"Scioperi locali e regionali a {c.name} per mese"))
    body.append(history_table(hist, today) if hist else "<p>Nessuno sciopero passato registrato.</p>")
    body.append(archive_note())
    body.append(ad_slot("city-bottom"))
    if up_nat:
        body.append(f'<h2>Scioperi nazionali dei prossimi {NATIONAL_ON_CITY_DAYS} giorni</h2><p class="lead">Valgono anche a {e(c.name)}.</p>'
                    + strike_list(up_nat, today, ctx.pages))
    body.append(ics_link(f"/calendario/{c.slug}.ics", f"di {c.name}"))
    near = [x for x in cities if x.slug != c.slug and x.region == c.region] + [x for x in cities if x.slug != c.slug and x.region != c.region and x.big]
    body.append(links_block("Altre città", [(f"/sciopero-{x.slug}/", x.name, "") for x in near[:12]]))
    n_today = sum(1 for r in t if m.active(r))
    verdict = f"{count_label(n_today, 'sciopero', 'scioperi')} in elenco" if n_today else "nessuno sciopero in elenco"
    ops_names = ", ".join(o.name.replace(f" {c.name}", "") for o in local_ops if o.sector == "mezzi" or o.slug == "trenord")
    ops_names = ", ".join(ops_names.split(", ")[:2])
    nxt = [r for r in up_own if m.active(r) and m.d(r) > today]
    nxt_txt = f" Prossimo sciopero locale: {m.short_date(m.d(nxt[0]))}." if nxt else ""
    title_ops = f"{ops_names}, treni e prossime date" if ops_names else "bus, treni e prossime date"
    return page(ctx, f"/sciopero-{c.slug}/", "città",
                title=f"Sciopero {c.name} oggi: {title_ops}",
                description=f"Oggi a {c.name}: {verdict}.{nxt_txt} {len(window(ctx, own))} scioperi locali negli ultimi 12 mesi, con orari e fasce di garanzia.",
                h1=f"Sciopero a {e(c.name)} oggi e prossime date", body="\n".join(body),
                crumbs=[("Scioperi", "/"), ("Città", "/citta/"), (c.name, f"/sciopero-{c.slug}/")])


# --- Company -------------------------------------------------------------------

def operator_history(ctx: Ctx, o: m.Operator, direct: list[dict], general: list[dict], region: str | None) -> str:
    """The numbers of the archive for one company, in a few sentences."""
    recs = counted(ctx, direct)
    s = history_sentences(ctx, recs, (f"ha riguardato il personale di {o.name}", f"hanno riguardato il personale di {o.name}"))
    if not o.city:
        by_city = {}
        for r in recs:
            for cs in m.reach(r).cities:
                by_city[cs] = by_city.get(cs, 0) + 1
        if len(by_city) >= 2:
            top = sorted(by_city.items(), key=lambda kv: (-kv[1], m.CITY_BY_SLUG[kv[0]].name))
            if max(by_city.values()) == 1:
                s.append("Città toccate: " + m._and([m.CITY_BY_SLUG[k].name for k, _ in top]) + ".")
            else:
                s.append("Le città più toccate: " + ", ".join(f"{m.CITY_BY_SLUG[k].name} ({v})" for k, v in top[:4]) + ".")
    gen = counted(ctx, general)
    if gen:
        where = "in tutta Italia" + (f" o {m.in_region(region)}" if region else "")
        sec = m.low(m.SECTOR_BY_KEY[o.sector].label)
        g_off = sum(1 for r in gen if not held(r))
        s.append(f"Nello stesso periodo {count_label(len(gen), 'sciopero generale', 'scioperi generali')} {where} "
                 f"{plural(len(gen), 'indicava', 'indicavano')} anche il settore {sec}"
                 + (f" ({g_off} poi {plural(g_off, 'revocato o tolto', 'revocati o tolti')} dall'elenco)." if g_off else "."))
    last = last_held(ctx, recs)
    return history_text(s, last_sentence(ctx, last, m.where_phrase(last)) if last else "")


def operator_page(ctx: Ctx, o: m.Operator, operators) -> Page:
    today = ctx.today
    region = m.CITY_BY_SLUG[o.city].region if o.city else None
    direct = [r for r in ctx.records if operator_direct(r, o)]
    general = [r for r in ctx.records if general_for(r, o.sector, region)]
    sec = m.SECTOR_BY_KEY[o.sector]
    city = m.CITY_BY_SLUG.get(o.city)
    up_d, up_g = upcoming(ctx, direct), upcoming(ctx, general)
    t = by_date([r for r in direct + general if m.on_day(r, today)])
    tm = by_date([r for r in direct + general if m.on_day(r, today + dt.timedelta(days=1))])
    body = [updated_line(ctx), answer_block(ctx, t, tm, o.name), next_line(ctx, direct + general, f"che riguarda {o.name}", o.sector), app_line()]
    body.append(f"<h2>Scioperi {e(o.name)} in programma</h2>")
    body.append(strike_list(up_d, today, ctx.pages) if up_d else f"<p>Nessuno sciopero del personale {e(o.name)} in elenco.</p>")
    if up_g:
        body.append(f'<h2>Scioperi generali che possono fermare {e(o.name)}</h2><p class="lead">Scioperi generali che indicano il settore {e(m.low(sec.label))}'
                    f'{" o la regione" if region else ""}.</p>' + strike_list(up_g, today, ctx.pages))
    body.append(ad_slot("operator-top"))
    f = fasce.BY_OPERATOR.get(o.slug)
    if f:
        body.append("<h2>Fasce di garanzia</h2>" + fasce_box(f, f"Servizio garantito {o.name}"))
    elif o.sector == "aerei":
        body.append("<h2>Fasce di garanzia</h2>" + fasce_box(fasce.BY_SECTOR["aerei"], "Voli garantiti in tutti gli scali"))
    else:
        body.append(f"<h2>Fasce di garanzia</h2><p>Non abbiamo trovato le fasce di garanzia di {e(o.name)} su una pagina ufficiale dell'azienda: "
                    "controlla l'avviso di sciopero sul sito dell'azienda.</p>")
    hist = past(ctx, direct)
    body.append(f"<h2>Storico degli scioperi {e(o.name)}</h2>")
    body.append(operator_history(ctx, o, direct, general, region))
    body.append(months_chart(ctx, [r for r in direct if m.status(r) != "esclusi"], f"Scioperi del personale {o.name} per mese"))
    body.append(history_table(hist, today) if hist else "<p>Nessuno sciopero passato registrato.</p>")
    body.append(archive_note())
    body.append(ad_slot("operator-bottom"))
    rel = []
    if city and f"/sciopero-{city.slug}/" in ctx.pages:
        rel.append((f"/sciopero-{city.slug}/", f"Sciopero {city.name}", ""))
    if f"/{sec.slug}/" in ctx.pages:
        rel.append((f"/{sec.slug}/", sec.title, ""))
    rel += [(f"/sciopero-{x.slug}/", f"Sciopero {x.name}", "") for x in operators if x.slug != o.slug and x.sector == o.sector][:8]
    body.append(links_block("Vedi anche", rel))
    nxt = [r for r in up_d + up_g if m.active(r) and m.d(r) >= today]
    nxt = sorted(nxt, key=lambda r: r["start"])
    nxt_txt = f"Prossimo sciopero: {m.long_date(m.d(nxt[0]))}." if nxt else "Nessuno sciopero in elenco per ora."
    # "Sciopero ANM Napoli", "Sciopero ATAC Roma": the city people add to a short name.
    where = f" {city.name}" if city and o.slug in ("anm", "amtab", "sasa", "atac", "gtt", "tper", "actv", "eav", "cotral") else ""
    return page(ctx, f"/sciopero-{o.slug}/", "azienda",
                title=f"Sciopero {o.name}{where}: prossime date e orari",
                description=f"{nxt_txt} Scioperi {o.name} in programma e passati, con orari e fasce di garanzia, dall'elenco del Ministero.",
                h1=f"Sciopero {e(o.name)}{e(where)}", body="\n".join(body),
                crumbs=[("Scioperi", "/"), ("Aziende", "/aziende/"), (o.name, f"/sciopero-{o.slug}/")])


# --- Sector ------------------------------------------------------------------------

def sector_page(ctx: Ctx, s: m.Sector, sectors, operators) -> Page:
    today = ctx.today
    direct = [r for r in ctx.records if m.sector_of(r).key == s.key]
    general = [r for r in ctx.records if s.key != "generale" and general_for(r, s.key)]
    up_d, up_g = upcoming(ctx, direct), upcoming(ctx, general)
    t = by_date([r for r in direct + general if m.on_day(r, today)])
    tm = by_date([r for r in direct + general if m.on_day(r, today + dt.timedelta(days=1))])
    nat = [r for r in direct + general if m.reach(r).scope == "nazionale"]
    body = [updated_line(ctx), answer_block(ctx, t, tm, s.noun), next_line(ctx, nat or direct, f"nazionale {s.noun}" if s.key != "generale" else "generale nazionale", s.key), app_line()]
    body.append(f"<h2>{e(s.title)}: in programma</h2>")
    body.append(strike_list(up_d, today, ctx.pages) if up_d else f"<p>Nessuno sciopero {e(s.noun)} in elenco.</p>")
    if up_g:
        body.append(f'<h2>Scioperi generali che coinvolgono {e(m.low(s.label))}</h2>' + strike_list(up_g, today, ctx.pages))
    body.append(ad_slot("sector-top"))
    f = fasce.BY_SECTOR.get(s.key)
    if f:
        body.append("<h2>Fasce di garanzia</h2>" + fasce_box(f, f"{s.label}: servizi garantiti"))
    body.append(ics_link(f"/calendario/{s.key}.ics", s.noun))
    hist = past(ctx, direct)
    body.append(f"<h2>Storico degli scioperi {e(s.noun)}</h2>")
    body.append(months_chart(ctx, direct, f"Scioperi {s.noun} per mese"))
    body.append(history_table(hist, today) if hist else "<p>Nessuno sciopero passato registrato.</p>")
    body.append(archive_note())
    body.append(ad_slot("sector-bottom"))
    body.append(links_block("Aziende", [(f"/sciopero-{o.slug}/", f"Sciopero {o.name}", "") for o in operators if o.sector == s.key]))
    body.append(links_block("Altri trasporti", [(f"/{x.slug}/", x.title, "") for x in sectors if x.key != s.key]))
    nxt = sorted([r for r in up_d + up_g if m.active(r) and m.d(r) >= today], key=lambda r: r["start"])
    nxt_txt = f"Prossimo: {m.long_date(m.d(nxt[0]), year=True)}." if nxt else "Nessuno sciopero in elenco per ora."
    month = m.MONTHS[(nxt[0] and m.d(nxt[0]).month or today.month) - 1] if nxt else m.MONTHS[today.month - 1]
    year = m.d(nxt[0]).year if nxt else today.year
    return page(ctx, f"/{s.slug}/", "settore",
                title=f"{s.title}: prossime date, {month} {year}",
                description=f"{nxt_txt} {len(up_d)} scioperi {s.noun} in elenco, con orari, città e fasce di garanzia, dall'elenco ufficiale del Ministero.",
                h1=f"{e(s.title)}: prossime date", body="\n".join(body),
                crumbs=[("Scioperi", "/"), (s.title, f"/{s.slug}/")])


# --- Day --------------------------------------------------------------------------

def day_page(ctx: Ctx, day: dt.date, days: list[dt.date], cities) -> Page:
    today = ctx.today
    recs = by_date(strikes_on(ctx, day))
    act = [r for r in recs if m.active(r)]
    secs = []
    for r in act:
        for k in sorted(m.involved_sectors(r), key=lambda k: [s.key for s in m.SECTORS].index(k)):
            lab = m.SECTOR_BY_KEY[k].label
            if lab not in secs:
                secs.append(lab)
    touched = sorted({c for r in act for c in m.reach(r).cities})
    national = [r for r in act if m.reach(r).scope == "nazionale"]
    past_day = day < today
    verb = ("era" if len(act) == 1 else "erano") if past_day else ("è" if len(act) == 1 else "sono")
    if len(act) == 1:
        headline = f"{summary_of(act[0]).split(',')[0]}"
    elif act:
        headline = (("Erano in elenco " if past_day else "") + count_label(len(act), "sciopero", "scioperi") + ("" if past_day else " in elenco")
                    + (f", {len(national)} {'nazionale' if len(national) == 1 else 'nazionali'}" if national else ""))
    else:
        headline = "Nessuno sciopero in programma: quelli annunciati sono stati revocati o tolti dall'elenco"
    items = []
    single = sector_hours_list(act[0]) if len(act) == 1 else ""
    ordered = sorted(act, key=lambda r: m.reach(r).scope != "nazionale")
    for r in ([] if len(act) == 1 else ordered[:6]):
        items.append(f"<li>{e(summary_of(r))}{sector_hours_list(r)}</li>")
    if len(act) > 6:
        items.append(f"<li>e altri {len(act) - 6}, qui sotto</li>")
    sector_txt = ", ".join(m.low(x) for x in secs)
    lead = (f"{m.long_date(day, year=True).capitalize()} {verb} in elenco {count_label(len(act), 'sciopero', 'scioperi')}. Settori: {sector_txt}."
            if act else "")
    city_links = [f'<a href="/sciopero-{c}/">{e(m.CITY_BY_SLUG[c].name)}</a>' if f"/sciopero-{c}/" in ctx.pages else e(m.CITY_BY_SLUG[c].name) for c in touched]
    body = [updated_line(ctx), f'<div class="dayboard {"no" if not act else "past" if past_day else "yes"}">{tile(day)}<div><p class="board-answer">{e(headline)}</p>'
            + (f'<ul>{"".join(items)}</ul>' if items else single)
            + (f'<p>Città con scioperi locali: {", ".join(city_links)}.</p>' if city_links else "") + "</div></div>"]
    if lead:
        body.append(f'<p class="lead">{e(lead)}</p>')
    if past_day:
        body.append(f'<p class="lead">Pagina di archivio: lo sciopero è passato. L\'esito indica se è stato confermato fino al giorno o revocato.</p>')
    body.append(app_line())
    body.append(f"<h2>Chi sciopera {e(m.long_date(day))}</h2>" + strike_list(recs, today, ctx.pages, show_date=True))
    body.append(ad_slot("day-top"))
    involved = {k for r in act for k in m.involved_sectors(r)}
    boxes = [fasce_box(fasce.BY_SECTOR[k], f"{m.SECTOR_BY_KEY[k].label}: servizi garantiti") for k in ("treni", "aerei") if k in involved]
    if "mezzi" in involved:
        cities_tpl = [c for c in cities if f"/sciopero-{c.slug}/" in ctx.pages]
        links = ", ".join(f'<a href="/sciopero-{c.slug}/">{e(c.name)}</a>' for c in cities_tpl)
        boxes.append(f"<p>Bus, metro e tram: le fasce garantite dipendono dall'azienda della città. Le trovi nelle pagine delle città: {links}.</p>")
    if boxes:
        body.append("<h2>Fasce di garanzia</h2>" + "".join(boxes))
    i = days.index(day)
    prev_d, next_d = (days[i - 1] if i > 0 else None), (days[i + 1] if i + 1 < len(days) else None)
    nav = []
    if prev_d:
        nav.append((date_slug(prev_d), f"Sciopero {prev_d.day} {m.MONTHS[prev_d.month - 1]} {prev_d.year}", "data precedente"))
    if next_d:
        nav.append((date_slug(next_d), f"Sciopero {next_d.day} {m.MONTHS[next_d.month - 1]} {next_d.year}", "data successiva"))
    mo = day.replace(day=1)
    if month_slug(mo) in ctx.pages:
        nav.append((month_slug(mo), f"Scioperi {m.MONTHS[day.month - 1]} {day.year}", "tutto il mese"))
    body.append(links_block("Altre date", nav))
    name = f"{day.day} {m.MONTHS[day.month - 1]} {day.year}"
    hours = []
    for r in act:
        for k, txt in m.sector_hours(r):
            label = m.low(m.SECTOR_BY_KEY[k].label)
            if not any(h.startswith(label) for h in hours):
                hours.append(f"{label} {txt}")
    hours_txt = (" " + "; ".join(hours[:3]).capitalize() + ".") if hours else (
        (" " + "; ".join(f"{m.low(m.label_of(r))} {m.where_phrase(r)}" for r in act[:3]).capitalize() + ".") if len(act) > 1 else "")
    desc = (f"{m.long_date(day, year=True).capitalize()}: {headline[0].lower() + headline[1:]}.{hours_txt} Chi sciopera, orari, città e fasce di garanzia."
            if act else f"Lo sciopero del {name} è stato revocato o tolto dall'elenco del Ministero. Dettagli e storico.")
    title_secs = ", ".join(m.low(x) for x in secs[:3])
    return page(ctx, date_slug(day), "data",
                title=f"Sciopero {name}: {title_secs or 'revocato'}, orari e città",
                description=desc.replace("  ", " "), h1=f"Sciopero {e(m.WEEKDAYS[day.weekday()])} {e(name)}", body="\n".join(body),
                crumbs=[("Scioperi", "/"), ("Archivio", "/archivio/"), (f"Sciopero {name}", date_slug(day))])


# --- Month --------------------------------------------------------------------------

def calendar(ctx: Ctx, month: dt.date, recs: list[dict]) -> str:
    counts = {}
    for r in recs:
        d = max(m.d(r), month)
        while d <= m.d(r, "end") and d.month == month.month:
            if m.active(r):
                counts[d] = counts.get(d, 0) + 1
            d += dt.timedelta(days=1)
    cells = ['<span class="cal-h">' + x + "</span>" for x in ("L", "M", "M", "G", "V", "S", "D")]
    cells += ['<span></span>'] * month.weekday()
    d = month
    while d.month == month.month:
        n = counts.get(d, 0)
        link = date_slug(d)
        inner = f"<b>{d.day}</b>" + (f"<i>{n}</i>" if n else "")
        cls = "cal-d" + (" on" if n else "") + (" today" if d == ctx.today else "")
        cells.append(f'<a class="{cls}" href="{link}">{inner}</a>' if link in ctx.pages else f'<span class="{cls}">{inner}</span>')
        d += dt.timedelta(days=1)
    return f'<div class="cal" aria-label="Calendario">{"".join(cells)}</div><p class="meta">Il numero indica gli scioperi attivi quel giorno. Le date con una pagina propria sono cliccabili.</p>'


def month_page(ctx: Ctx, month: dt.date, months: list[dt.date]) -> Page:
    today = ctx.today
    nxt_month = (month + dt.timedelta(days=32)).replace(day=1)
    recs = by_date([r for r in ctx.records if month <= m.d(r) < nxt_month])
    act = [r for r in recs if m.active(r)]
    name = f"{m.MONTHS[month.month - 1]} {month.year}"
    nat = [r for r in act if m.reach(r).scope == "nazionale" and m.sector_of(r).passenger]
    by_sec = {}
    for r in act:
        k = m.sector_of(r).label
        by_sec[k] = by_sec.get(k, 0) + 1
    sec_txt = ", ".join(f"{m.low(k)} {v}" for k, v in sorted(by_sec.items(), key=lambda kv: -kv[1]))
    current = month <= today < nxt_month
    future = month > today
    lead = (f"{'Sono in elenco' if future or current else 'Erano in elenco'} {count_label(len(act), 'sciopero', 'scioperi')} a {name}"
            f"{f', di cui {len(nat)} nazionali' if nat else ''}. Per settore: {sec_txt}.")
    if future or current:
        lead += " Altri scioperi possono essere annunciati nelle prossime settimane."
    body = [updated_line(ctx), f'<p class="board-answer month-lead">{e(lead)}</p>', calendar(ctx, month, recs), app_line()]
    body.append(f"<h2>Tutti gli scioperi di {e(name)}</h2>")
    for day in sorted({m.d(r) for r in recs}):
        drs = [r for r in recs if m.d(r) == day]
        link = date_slug(day)
        head = f'<a href="{link}">{e(m.long_date(day).capitalize())}</a>' if link in ctx.pages else e(m.long_date(day).capitalize())
        body.append(f'<h3 class="dayhead" id="g{day:%Y%m%d}">{head} <span>{e(count_label(len(drs), "sciopero", "scioperi"))}</span></h3>'
                    + strike_list(drs, today, ctx.pages, show_date=False))
    body.append(ad_slot("month-top"))
    i = months.index(month)
    nav = []
    if i > 0:
        p = months[i - 1]
        nav.append((month_slug(p), f"Scioperi {m.MONTHS[p.month - 1]} {p.year}", "mese precedente"))
    if i + 1 < len(months):
        n = months[i + 1]
        nav.append((month_slug(n), f"Scioperi {m.MONTHS[n.month - 1]} {n.year}", "mese successivo"))
    body.append(links_block("Altri mesi", nav))
    return page(ctx, month_slug(month), "mese",
                title=f"Scioperi {name}: calendario di treni, bus e aerei",
                description=f"{count_label(len(act), 'sciopero', 'scioperi')} dei trasporti a {name}{f', {len(nat)} nazionali' if nat else ''}. Calendario giorno per giorno con orari e città.",
                h1=f"Scioperi {e(name)}", body="\n".join(body),
                crumbs=[("Scioperi", "/"), ("Archivio", "/archivio/"), (f"Scioperi {name}", month_slug(month))])


# --- Indexes -------------------------------------------------------------------------

def city_next(ctx: Ctx, c: m.City) -> str:
    nxt = [r for r in upcoming(ctx, [r for r in ctx.records if city_own(r, c)]) if m.active(r)]
    return f"prossimo locale: {m.short_date(m.d(nxt[0]))}" if nxt else "nessuno sciopero locale in programma"


def cities_index(ctx: Ctx, cities) -> Page:
    items = []
    for c in cities:
        own = [r for r in ctx.records if city_own(r, c)]
        nxt = [r for r in upcoming(ctx, own) if m.active(r)]
        detail = f"prossimo: {m.short_date(m.d(nxt[0]))}" if nxt else "nessuno in programma"
        items.append((f"/sciopero-{c.slug}/", c.name, f"{count_label(len(window(ctx, own)), 'sciopero', 'scioperi')} in 12 mesi, {detail}"))
    body = [updated_line(ctx), f'<p class="lead">Le città con almeno {CITY_MIN} scioperi locali o regionali negli ultimi 12 mesi. '
            "Le altre compaiono quando hanno abbastanza dati: gli scioperi nazionali sono nella pagina principale.</p>",
            app_line(), links_block("Città", items)]
    return page(ctx, "/citta/", "indice", title="Sciopero nella tua città: Milano, Roma, Napoli e altre",
                description=f"Scioperi locali di bus, metro, treni e aeroporti in {len(cities)} città italiane, con le prossime date.",
                h1="Scioperi per città", body="\n".join(body), crumbs=[("Scioperi", "/"), ("Città", "/citta/")])


def operators_index(ctx: Ctx, operators, sectors) -> Page:
    groups = []
    for s in m.SECTORS:
        ops = [o for o in operators if o.sector == s.key]
        if ops:
            items = []
            for o in ops:
                n = sum(1 for r in window(ctx, ctx.records) if operator_direct(r, o))
                items.append((f"/sciopero-{o.slug}/", o.name, f"{o.note}. {count_label(n, 'sciopero', 'scioperi')} in 12 mesi"))
            groups.append(links_block(s.label, items))
    body = [updated_line(ctx), '<p class="lead">Le aziende citate negli scioperi dell\'elenco ufficiale, con almeno due scioperi propri '
            'o uno sciopero proprio e scioperi generali del loro settore.</p>', app_line()] + groups
    return page(ctx, "/aziende/", "indice", title="Sciopero ATM, Trenitalia, Italo, ENAV e altre aziende",
                description="Scioperi per azienda di trasporto: treni, bus e metro, aeroporti e traffico aereo, con le prossime date.",
                h1="Scioperi per azienda", body="\n".join(body), crumbs=[("Scioperi", "/"), ("Aziende", "/aziende/")])


def archive_index(ctx: Ctx, days, months) -> Page:
    by_month = {}
    for d in days:
        by_month.setdefault(d.replace(day=1), []).append(d)
    blocks = []
    for mo in sorted(by_month, reverse=True):
        items = [(date_slug(d), f"Sciopero {m.long_date(d)}", "") for d in by_month[mo]]
        title = f"{m.MONTHS[mo.month - 1].capitalize()} {mo.year}"
        head = f'<a href="{month_slug(mo)}">{e(title)}</a>' if month_slug(mo) in ctx.pages else e(title)
        lis = "".join(f'<li><a href="{p}">{e(n)}</a></li>' for p, n, _ in items)
        blocks.append(f'<section class="links"><h2>{head}</h2><ul class="linklist">{lis}</ul></section>')
    body = [updated_line(ctx), f'<p class="lead">Le date con uno sciopero nazionale o con almeno {DAY_MIN} scioperi, e i mesi con almeno {MONTH_MIN} scioperi. '
            "Le pagine restano online dopo la data.</p>", archive_note(), app_line()] + blocks
    return page(ctx, "/archivio/", "indice", title="Archivio degli scioperi dei trasporti in Italia",
                description=f"{len(days)} date di sciopero e {len(months)} mesi, dal {ARCHIVE_START:%d/%m/%Y}: chi ha scioperato, quando e con quale esito.",
                h1="Archivio degli scioperi", body="\n".join(body), crumbs=[("Scioperi", "/"), ("Archivio", "/archivio/")],
                jsonld=[dataset_ld(ctx)])
