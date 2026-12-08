"""HTML layout and the components shared by every page."""

from __future__ import annotations

import datetime as dt
import html
import json

from . import model as m

SITE = "https://scioperi.sillapps.com"
SITE_NAME = "Scioperi in Italia"
MIT_LIST = "https://scioperi.mit.gov.it/mit2/public/scioperi"
MIT_NOTES = "https://www.mit.gov.it/note-legali"
LICENCE_URL = "https://creativecommons.org/licenses/by/3.0/it/"
PLAY_URL = "https://play.google.com/store/apps/details?id=com.sillapps.scioperi&referrer=utm_source%3Dscioperi.sillapps.com%26utm_medium%3Dweb"
APP_STORE_URL = "https://apps.apple.com/it/app/id6822546328"
UPDATED = "<!--UPDATED-->"   # replaced after the content hash (see build.py)

# --- Advertising: the only place for AdSense (active since 2026-11-30) ----------
# Publisher ca-pub-9295141541441834, responsive ad unit 9361932696. Consent is
# Google's certified GDPR message (set up in AdSense, loaded by the same script);
# the footer link "Gestisci i cookie" reopens it. ADS_ENABLED = False removes
# the script, the slots (hidden) and ads.txt.
ADS_ENABLED = True
ADS_CLIENT = "ca-pub-9295141541441834"
ADS_SCRIPT_HOST = "https://pagead2.googlesyndication.com"
ADS_HEAD = (f'<script async src="{ADS_SCRIPT_HOST}/pagead/js/adsbygoogle.js?client={ADS_CLIENT}" crossorigin="anonymous"></script>\n')
ADS_SLOT_CODE = (f'<ins class="adsbygoogle" style="display:block" data-ad-client="{ADS_CLIENT}" data-ad-slot="9361932696" '
                 'data-ad-format="auto" data-full-width-responsive="true"></ins><script>(adsbygoogle = window.adsbygoogle || []).push({});</script>')
ADS_TXT = "google.com, pub-9295141541441834, DIRECT, f08c47fec0942fa0\n"
COOKIE_JS = ("window.googlefc = window.googlefc || {}; googlefc.callbackQueue = googlefc.callbackQueue || []; "
             "googlefc.callbackQueue.push(googlefc.showRevocationMessage);")

MONTH_ABBR = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]
DAY_ABBR = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"]


def e(s) -> str:
    """Escaped text for element content and double-quoted attributes. Dashes of
    the source become plain hyphens (house style). The apostrophe stays as it
    is: html.escape(quote=True) wrote it "&#x27;", which every tool that reads
    the source as text (snippets, readers, copy of the source) shows literally,
    as in "MODALITA&#x27;". Every attribute of the site uses double quotes."""
    s = html.escape(str(s).replace("\u2014", "-").replace("\u2013", "-"), quote=False)
    return s.replace('"', "&quot;")


def ad_slot(name: str) -> str:
    """At most two per page, never next to a link block: the slot keeps its
    height (no layout shift) and says it is an ad."""
    if not ADS_ENABLED:
        return f'<div class="ad-slot" data-slot="{e(name)}"></div>'
    return f'<aside class="ad-slot" data-slot="{e(name)}" aria-label="Pubblicità"><p class="ad-label">Pubblicità</p><div class="ad-box">{ADS_SLOT_CODE}</div></aside>'


def tile(day: dt.date, end: dt.date | None = None) -> str:
    extra = f'<small>al {end.day}/{end.month}</small>' if end and end != day else ""
    return (f'<time class="tile" datetime="{day.isoformat()}"><span class="wd">{DAY_ABBR[day.weekday()]}</span>'
            f'<b>{day.day}</b><span class="mo">{MONTH_ABBR[day.month - 1]}</span>{extra}</time>')


def status_label(rec: dict, today: dt.date) -> str:
    st = m.status(rec)
    if st:
        return f'<strong class="st st-off">{e(m.STATUS_TEXT[st])}</strong>'
    if m.d(rec, "end") < today:
        return '<span class="st st-past">Confermato</span>'
    if m.on_day(rec, today):
        return '<strong class="st st-on">Oggi</strong>'
    return ""


def operator_links(rec: dict, pages: set[str]) -> str:
    links = []
    for o in m.operators_of(rec):
        url = f"/sciopero-{o.slug}/"
        links.append(f'<a href="{url}">{e(o.name)}</a>' if url in pages else e(o.name))
    return f'<p class="ops">Azienda: {", ".join(links)}</p>' if links else ""


def sector_hours_list(rec: dict) -> str:
    sh = m.sector_hours(rec)
    if not sh:
        return ""
    return '<ul class="sh">' + "".join(f"<li><b>{e(m.SECTOR_BY_KEY[k].label)}</b> {e(txt)}</li>" for k, txt in sh) + "</ul>"


def strike_row(rec: dict, today: dt.date, pages: set[str], show_date: bool = True) -> str:
    sec = m.sector_of(rec)
    hrs, exact = m.hours_text(rec)
    st = m.status(rec)
    hours = f'<p class="hrs">{e(hrs)}</p>' if hrs else ""
    raw = rec["modality"].strip()
    mod = f'<p class="mod">Modalità: {e(raw)}</p>' if raw and not (exact and len(raw) < 60) else ""
    if not raw or m.norm(raw) == m.norm(rec["category"]):  # the MIT sometimes repeats the category here
        mod = '<p class="mod">Orari non indicati nell\'elenco del Ministero.</p>'
    involved = ""
    if sec.key == "generale" and not st:
        involved = sector_hours_list(rec)
        if not involved:
            inv = [m.low(m.SECTOR_BY_KEY[k].label) for k in sorted(m.involved_sectors(rec), key=lambda k: [s.key for s in m.SECTORS].index(k))]
            if inv:
                involved = f'<p class="inv">Trasporti coinvolti: {e(", ".join(inv))}</p>'
    notes = f'<p class="meta">Note del Ministero: {e(rec["notes"])}</p>' if rec["notes"] else ""
    unions = f'<p class="meta">Sindacati: {e(rec["unions"])}</p>' if rec["unions"] else ""
    when = tile(m.d(rec), m.d(rec, "end")) if show_date else ""
    cls = "row" + (" off" if st else "") + ("" if show_date else " nodate")
    return (f'<li class="{cls}">{when}<div class="body">'
            f'<p class="l1"><b class="sec">{e(m.label_of(rec))}</b> <span class="where">{e(m.where_text(rec))}</span> {status_label(rec, today)}</p>'
            f'{hours}<p class="who">{e(rec["category"])}</p>{involved}{mod}{operator_links(rec, pages)}{unions}{notes}</div></li>')


def strike_list(recs: list[dict], today: dt.date, pages: set[str], show_date: bool = True) -> str:
    return '<ul class="rows">' + "".join(strike_row(r, today, pages, show_date) for r in recs) + "</ul>"


def history_table(recs: list[dict], today: dt.date) -> str:
    """Past strikes: two columns so that it fits a phone."""
    rows = []
    for r in recs:
        st = m.status(r)
        outcome = m.STATUS_TEXT[st] if st else ("In programma" if m.d(r, "end") >= today else "Confermato")
        rows.append(
            f'<tr{" class=off" if st else ""}><td class="num">{m.d(r):%d/%m/%y}<br><small>{e(outcome)}</small></td>'
            f'<td><b>{e(m.label_of(r))}</b> {e(m.where_text(r))}<br><span class="who">{e(r["category"])}</span></td></tr>')
    return ('<div class="tbl"><table><thead><tr><th>Data ed esito</th><th>Sciopero</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def month_chart(counts: list[tuple[dt.date, int, bool]], label: str) -> str:
    """Bars per month, server-side SVG. counts: (first day, n, future)."""
    if not counts:
        return ""
    w, h, pad, top = 34, 110, 22, 16
    width = len(counts) * w
    peak = max(1, max(n for _, n, _ in counts))
    bars = []
    for i, (month, n, future) in enumerate(counts):
        bh = round((h - pad - top) * n / peak)
        x = i * w + 5
        y = h - pad - bh
        cls = "bar fut" if future else "bar"
        bars.append(
            f'<rect class="{cls}" x="{x}" y="{y}" width="{w - 10}" height="{max(bh, 1)}"><title>{e(m.MONTHS[month.month - 1])} {month.year}: {n}</title></rect>'
            f'<text class="v" x="{x + (w - 10) / 2}" y="{y - 4}">{n}</text>'
            f'<text class="m" x="{x + (w - 10) / 2}" y="{h - 6}">{MONTH_ABBR[month.month - 1]}</text>')
    return (f'<figure class="chart"><svg viewBox="0 0 {width} {h}" width="{width}" height="{h}" role="img" aria-label="{e(label)}">'
            f'{"".join(bars)}</svg><figcaption>{e(label)}. In giallo i mesi a venire (scioperi già in elenco).</figcaption></figure>')


def fasce_box(f, title: str) -> str:
    checked = dt.date.fromisoformat(f.checked)
    return (f'<div class="fasce"><h3>{e(title)}</h3><p class="band">{e(f.bands[0].upper() + f.bands[1:])}.</p>'
            f'<p class="meta">Vale per: {e(f.scope)}. Fonte: <a href="{e(f.url)}" rel="nofollow">{e(f.source)}</a>, letta il {checked:%d/%m/%Y}. '
            f"Ogni avviso di sciopero può indicare fasce diverse: controlla l'avviso dell'azienda.</p></div>")


def app_line() -> str:
    return (f'<p class="app">Ricevi un avviso prima di ogni sciopero: app Scioperi Oggi per '
            f'<a href="{e(PLAY_URL)}">Android</a> e <a href="{e(APP_STORE_URL)}">iPhone</a>.</p>')


def breadcrumbs(items: list[tuple[str, str]]) -> tuple[str, dict]:
    """items: (name, path). Returns the visible trail and its JSON-LD."""
    parts = []
    for i, (name, path) in enumerate(items):
        parts.append(f'<a href="{e(path)}">{e(name)}</a>' if i < len(items) - 1 else f'<span aria-current="page">{e(name)}</span>')
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": name, "item": SITE + path} for i, (name, path) in enumerate(items)]}
    return '<nav class="crumbs" aria-label="Percorso">' + " <span>/</span> ".join(parts) + "</nav>", ld


NAV = [("/", "Oggi"), ("/citta/", "Città"), ("/sciopero-treni/", "Treni"), ("/aziende/", "Aziende"), ("/archivio/", "Archivio")]


def layout(*, path: str, title: str, description: str, h1: str, body: str, crumbs: list[tuple[str, str]] | None,
           ctx, jsonld: list[dict] | None = None, noindex: bool = False, css_version: str = "") -> str:
    trail, crumb_ld = breadcrumbs(crumbs) if crumbs else ("", None)
    lds = ([crumb_ld] if crumb_ld else []) + (jsonld or [])
    ld_html = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False, separators=(",", ":"))}</script>' for x in lds)
    nav = "".join(f'<a href="{u}"{" aria-current=page" if u == path else ""}>{n}</a>' for u, n in NAV)
    robots = '<meta name="robots" content="noindex">' if noindex else ""
    canonical = f'<link rel="canonical" href="{SITE}{path}">' if not noindex else ""
    stale = ctx.stale_notice()
    cookie_button = f'<button type="button" class="linkbtn" onclick="{e(COOKIE_JS)}">Gestisci i cookie</button>' if ADS_ENABLED else ""
    return f"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
{canonical}{robots}
<meta name="theme-color" content="#ffd100">
<meta property="og:type" content="website">
<meta property="og:locale" content="it_IT">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/assets/og.png">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/firasanscondensed-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/style.css?v={css_version}">
{ADS_HEAD if ADS_ENABLED else ""}{ld_html}
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/"><span class="mark" aria-hidden="true"></span>Scioperi <span>in Italia</span></a>
<nav class="nav" aria-label="Sezioni">{nav}</nav></div></header>
<main class="wrap" data-day="{ctx.today.isoformat()}">
{trail}
<p class="old" id="old" hidden>Questa pagina è di {e(m.long_date(ctx.today))} e non è ancora stata aggiornata oggi. Controlla l'<a href="{MIT_LIST}">elenco del Ministero</a>.</p>
{stale}
<h1>{h1}</h1>
{body}
</main>
<footer class="foot"><div class="wrap">
<p><strong>Sito indipendente, non ufficiale. Controlla sempre con l'azienda di trasporto.</strong></p>
<p>Fonte: Ministero delle Infrastrutture e dei Trasporti (<a href="{MIT_LIST}">scioperi.mit.gov.it</a>), <a href="{LICENCE_URL}">licenza CC BY 3.0 IT</a> (<a href="{MIT_NOTES}">note legali del MIT</a>). Dati rielaborati da Sillapps. Aggiornato il {UPDATED}.</p>
<p class="links"><a href="/come-funziona-sciopero/">Come funziona uno sciopero</a><a href="/chi-siamo/">Chi siamo</a><a href="/dati/">Dati aperti</a><a href="/note-legali/">Note legali</a><a href="/privacy/">Privacy</a>{cookie_button}<a href="mailto:contact@sillapps.com">contact@sillapps.com</a><a href="https://sillapps.com/">Un sito Sillapps</a></p>
</div></footer>
<script>(function(){{try{{var p={{}};new Intl.DateTimeFormat("en-CA",{{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"}}).formatToParts(new Date()).forEach(function(x){{p[x.type]=x.value}});if(p.year+"-"+p.month+"-"+p.day>document.querySelector("main").getAttribute("data-day"))document.getElementById("old").hidden=false}}catch(e){{}}}})();</script>
</body>
</html>
"""
