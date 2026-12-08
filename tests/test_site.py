"""python3 -m unittest  (from the repository root)"""

from __future__ import annotations

import copy
import datetime as dt
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
from scioperi import mit, model as m, pages as P, store  # noqa: E402

FIX = ROOT / "tests" / "fixtures"
ROME = ZoneInfo("Europe/Rome")
TODAY = dt.date(2026, 11, 30)


def fixture_strikes():
    return mit.read_list((FIX / "mit_rss_2026-11-30.xml").read_text(), (FIX / "mit_list_2026-11-30.html").read_text())


def rec(**kw) -> dict:
    base = {k: "" for k in store.FIELDS}
    base.update(id="1", start="2026-12-04", end="2026-12-04", sector="Trasporto pubblico locale", relevance="Locale",
                region="Lombardia", province="Milano", category="PERSONALE SOCC. GRUPPO ATM DI MILANO", unions="X",
                modality="4 ORE: DALLE 8.45 ALLE 12.45", first_seen="2026-11-01", last_seen="2026-11-30", outcome="in_programma")
    base.update(kw)
    return base


class ParseTest(unittest.TestCase):
    def test_feed_and_table(self):
        strikes, list_date = fixture_strikes()
        self.assertEqual(list_date, TODAY)
        self.assertEqual(len(strikes), 32)
        first = strikes[0]
        self.assertEqual(first["id"], "8575")
        self.assertEqual(first["start"], dt.date(2026, 12, 4))
        self.assertEqual(first["sector"], "Generale")
        self.assertEqual(first["notes"], "ADESIONE OO.SS. AL-COBAS, LMO, ORSA E USB LAVORO PRIVATO")
        self.assertTrue(all(s["category"] and s["modality"] for s in strikes))

    def test_entities_become_plain_text(self):
        # The feed's description is XML-escaped HTML: an apostrophe written as an
        # entity arrives as "&#x27;" after the XML parser, or "&amp;#x27;" twice.
        item = ("<item><title>Data inizio: 01/02/2027</title><guid>1</guid><description>Modalita: 4 ORE CON MODALITA&amp;#x27; TERRITORIALI"
                "&lt;br/&gt;Settore: Generale&lt;br/&gt;Categoria interessata: L&amp;amp;#39;INTERO SETTORE&lt;br/&gt;Data fine: 01/02/2027</description></item>")
        rss = f'<rss><channel><description>data: 30/11/2026</description>{item}</channel></rss>'
        s = mit.parse_rss(rss)[0][0]
        self.assertEqual(s["modality"], "4 ORE CON MODALITA' TERRITORIALI")
        self.assertEqual(s["category"], "L'INTERO SETTORE")
        self.assertEqual(m.norm("x"), "x")
        from scioperi import render
        self.assertEqual(render.e("MODALITA' <b> \"x\" & y"), "MODALITA' &lt;b&gt; &quot;x&quot; &amp; y")

    def test_broken_documents_raise(self):
        with self.assertRaises(ValueError):
            mit.parse_rss("<html>Service unavailable</html>")
        with self.assertRaises(ValueError):
            mit.parse_rss("not xml at all")
        with self.assertRaises(ValueError):
            mit.read_list((FIX / "mit_rss_2026-11-30.xml").read_text(), "<html><body>Access denied</body></html>")


class ArchiveTest(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(store.notes_outcome("SCIOPERO REVOCATO"), "revocato")
        self.assertEqual(store.notes_outcome("DIFFERITO AL 15/01/2027"), "differito")
        self.assertIsNone(store.notes_outcome("REVOCATO LIMITATAMENTE AL SETTORE AEREO"))
        self.assertIsNone(store.notes_outcome("ADESIONE USB"))

    def test_merge_marks_dropped_and_past_strikes(self):
        strikes, _ = fixture_strikes()
        records = store.merge([], copy.deepcopy(strikes), TODAY)
        self.assertEqual(len(records), 32)
        self.assertTrue(all(r["outcome"] == "in_programma" for r in records))
        # Next day the list lacks one future strike and the 4 December ones are over.
        later = [s for s in strikes if s["id"] != "8626" and s["start"] != dt.date(2026, 12, 4)]
        dropped_future = strikes[-1]["id"]
        later = [s for s in later if s["id"] != dropped_future]
        records = store.merge(records, copy.deepcopy(later), dt.date(2026, 12, 5))
        by_id = {r["id"]: r for r in records}
        self.assertEqual(by_id["8575"]["outcome"], "confermato")
        self.assertEqual(by_id[dropped_future]["outcome"], "tolto")
        # A revocation note wins.
        s = copy.deepcopy(later[0])
        s["notes"] = "REVOCATO"
        records = store.merge(records, [s] + copy.deepcopy(later[1:]), dt.date(2026, 12, 5))
        self.assertEqual({r["id"]: r for r in records}[s["id"]]["outcome"], "revocato")

    def test_month_files_round_trip(self):
        strikes, _ = fixture_strikes()
        records = store.merge([], strikes, TODAY)
        with tempfile.TemporaryDirectory() as d:
            self.assertGreater(store.save_all(Path(d), records), 0)
            self.assertEqual(store.save_all(Path(d), records), 0)  # unchanged: nothing written
            self.assertEqual(len(store.load_all(Path(d))), 32)


class ModelTest(unittest.TestCase):
    def test_hours(self):
        self.assertEqual(m.hours_text(rec(modality="4 ORE: DALLE 10.59 ALLE 14.59"))[0], "Dalle 10:59 alle 14:59")
        self.assertEqual(m.hours_text(rec(modality="24 ORE: DALLE 00.00 ALLE 24.00"))[0], "Tutto il giorno")
        self.assertEqual(m.hours_text(rec(modality="23 ORE: DALLE 3.00 DEL 16/12 ALLE 2.00 DEL 17/12"))[0],
                         "Dalle 3:00 del 16/12 alle 2:00 del 17/12")
        self.assertEqual(m.hours_text(rec(modality="4 ORE VARIE MODALITA'"))[0], "")

    def test_general_strike_hours_by_sector(self):
        strikes, _ = fixture_strikes()
        g = store.merge([], strikes, TODAY)[0]
        hours = dict(m.sector_hours(g))
        self.assertEqual(hours["treni"], "dalle 21:00 del 3/12 alle 21:00 del 4/12")
        self.assertEqual(hours["aerei"], "tutto il giorno")
        self.assertEqual(hours["mezzi"], "orari decisi città per città")

    def test_places_and_companies(self):
        linate = rec(sector="Aereo", region="Italia", province="Tutte", category="PERSONALE SOC. ENAV APT LINATE", relevance="Nazionale")
        self.assertEqual(m.reach(linate).cities, {"milano"})
        fermo = rec(sector="Trasporto merci", region="Calabria", province="Tutte", category="FERMO SERVIZIO TRASPORTO MERCI REGIONE CALABRIA")
        self.assertEqual(m.reach(fermo).scope, "regionale")
        messina = rec(region="Sicilia", province="Messina", category="PERSONALE SOC. ATM DI MESSINA")
        self.assertEqual([o.slug for o in m.operators_of(messina)], [])
        self.assertEqual([o.slug for o in m.operators_of(rec())], ["atm-milano"])
        usi = rec(sector="Generale", region="Italia", province="Tutte", relevance="Nazionale",
                  category="SCIOPERO GENERALE ... CON ESCLUSIONE DEL SETTORE TRASPORTI")
        self.assertEqual(m.status(usi), "esclusi")


class SiteTest(unittest.TestCase):
    """Builds the whole site from the committed archive into a temp folder."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name) / "_site"
        cls.records = store.load_all(ROOT / "data" / "scioperi")
        now = dt.datetime(2026, 11, 30, 12, 0, tzinfo=ROME)
        build.build_site(cls.records, now, TODAY, now, out_dir=cls.out, pages_state=Path(cls.tmp.name) / "pages.json")
        cls.html = {p: p.read_text(encoding="utf-8") for p in cls.out.rglob("*.html")}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_em_or_en_dash_anywhere(self):
        for p in list(self.out.rglob("*.html")) + list(self.out.rglob("*.ics")) + list(self.out.rglob("*.xml")) + list(self.out.rglob("*.css")):
            text = p.read_text(encoding="utf-8")
            self.assertNotIn("—", text, p)
            self.assertNotIn("–", text, p)

    def test_attribution_on_every_page(self):
        for p, text in self.html.items():
            self.assertIn("Fonte: Ministero delle Infrastrutture e dei Trasporti (", text, p)
            self.assertIn("licenza CC BY 3.0 IT", text, p)
            self.assertIn("Sito indipendente, non ufficiale. Controlla sempre con l'azienda di trasporto.", text, p)
            self.assertIn("Un sito Sillapps", text, p)
            self.assertIn("Aggiornato il 30/11/2026 alle 12:00", text, p)
            self.assertNotIn(build.render.UPDATED, text, p)

    def test_apostrophes_are_plain(self):
        # Sources showed "MODALITA&#x27;" literally (sciopero-arriva, 8/12/2026).
        files = list(self.out.rglob("*.html")) + list(self.out.rglob("*.ics")) + list(self.out.rglob("*.csv")) + list(self.out.rglob("*.xml"))
        for p in files:
            text = p.read_text(encoding="utf-8")
            for bad in ("&#x27;", "&#39;", "&amp;#", "&amp;amp;"):
                self.assertNotIn(bad, text, p)
        arriva = (self.out / "sciopero-arriva" / "index.html").read_text()
        self.assertIn("MODALITA' TERRITORIALI", arriva)
        self.assertIn("dall'elenco del Ministero", arriva)

    def test_history_sentences(self):
        milano = (self.out / "sciopero-milano" / "index.html").read_text()
        self.assertIn("Dal 27 settembre 2026 (inizio del nostro archivio) ", milano)
        self.assertRegex(milano, r"\d+ scioperi locali o regionali hanno toccato Milano\.")
        self.assertIn("Per tipo di trasporto: ", milano)
        atm = (self.out / "sciopero-atm-milano" / "index.html").read_text()
        self.assertRegex(atm, r"\d+ scioper[io] ha(nno)? riguardato il personale di ATM Milano\.")
        self.assertIn("L'ultimo sciopero confermato è stato", atm)

    def test_history_counts(self):
        now = dt.datetime(2026, 12, 8, 12, tzinfo=ROME)
        ctx = P.Ctx(records=[], today=now.date(), checked=now, list_date=now.date(), now=now)
        recs = [rec(id="1", start="2026-10-05", end="2026-10-05", outcome="confermato"),
                rec(id="2", start="2026-10-20", end="2026-10-20", outcome="confermato"),
                rec(id="3", start="2026-11-10", end="2026-11-10", outcome="revocato", notes="REVOCATO"),
                rec(id="4", start="2026-11-12", end="2026-11-12", sector="Generale", relevance="Regionale", province="Tutte",
                    category="SCIOPERO GENERALE REGIONALE", outcome="confermato"),
                rec(id="5", start="2026-12-20", end="2026-12-20"),                       # future: not counted
                rec(id="6", start="2026-09-01", end="2026-09-01", outcome="confermato"),  # before the archive
                rec(id="7", start="2026-10-07", end="2026-10-07", category="SCIOPERO VIRTUALE ATM", outcome="confermato")]
        counted = P.counted(ctx, recs)
        self.assertEqual([r["id"] for r in counted], ["1", "2", "3", "4"])
        text = " ".join(P.history_sentences(ctx, counted, ("ha toccato Milano", "hanno toccato Milano")))
        self.assertIn("Dal 27 settembre 2026 (inizio del nostro archivio) 4 scioperi hanno toccato Milano.", text)
        self.assertIn("Di questi, 1 revocato prima della data: gli altri 3 sono rimasti in elenco fino al giorno previsto.", text)
        self.assertIn("Il mese con più scioperi è stato ottobre 2026, con 2.", text)
        self.assertEqual(P.sector_breakdown(counted), "3 di bus, metro e tram; 1 generale")
        self.assertEqual(P.last_held(ctx, counted)["id"], "4")
        # A year later the count covers the last 12 months only.
        later = dt.datetime(2027, 11, 11, 12, tzinfo=ROME)
        ctx2 = P.Ctx(records=[], today=later.date(), checked=later, list_date=later.date(), now=later)
        self.assertTrue(P.history_opening(ctx2).startswith("Negli ultimi 12 mesi"))
        self.assertEqual([r["id"] for r in P.counted(ctx2, recs)], ["4", "5"])

    def test_guide_and_about(self):
        guide = (self.out / "come-funziona-sciopero" / "index.html").read_text()
        about = (self.out / "chi-siamo" / "index.html").read_text()
        self.assertIn("almeno 10 giorni", guide)
        self.assertIn("normattiva.it", guide)
        self.assertIn("dal 17 dicembre al 7 gennaio", guide)
        self.assertIn("cgsse.it", guide)
        self.assertIn("contact@sillapps.com", about)
        self.assertIn("https://sillapps.com/legal.html", about)
        self.assertNotIn("Les Ulis", about)
        self.assertNotIn("Causses", about)
        home = (self.out / "index.html").read_text()
        self.assertIn('href="/come-funziona-sciopero/"', home.split("<footer")[0])
        for p, text in self.html.items():
            footer = text.split('<footer class="foot">')[1]
            self.assertIn('href="/chi-siamo/"', footer, p)
            self.assertIn('href="/come-funziona-sciopero/"', footer, p)
        sitemap = (self.out / "sitemap.xml").read_text()
        self.assertIn("https://scioperi.sillapps.com/come-funziona-sciopero/", sitemap)
        self.assertIn("https://scioperi.sillapps.com/chi-siamo/", sitemap)

    def test_app_link_on_every_content_page(self):
        for p, text in self.html.items():
            if p.parent.name in ("note-legali", "privacy", "dati") or p.name == "404.html":
                continue
            self.assertIn("Ricevi un avviso prima di ogni sciopero", text, p)
            self.assertIn("id=com.sillapps.scioperi", text, p)
            self.assertIn("apps.apple.com/it/app/id6822546328", text, p)

    def test_sitemap(self):
        root = ET.fromstring((self.out / "sitemap.xml").read_text())
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        urls = root.findall("s:url", ns)
        self.assertGreater(len(urls), 20)
        for u in urls:
            loc = u.find("s:loc", ns).text
            lastmod = u.find("s:lastmod", ns).text
            self.assertTrue(loc.startswith("https://scioperi.sillapps.com/"), loc)
            dt.datetime.fromisoformat(lastmod)
            path = loc.removeprefix("https://scioperi.sillapps.com/")
            self.assertTrue((self.out / path / "index.html").exists() if path else (self.out / "index.html").exists(), loc)
        self.assertNotIn("404", (self.out / "sitemap.xml").read_text())
        self.assertIn("Sitemap: https://scioperi.sillapps.com/sitemap.xml", (self.out / "robots.txt").read_text())
        self.assertEqual((self.out / "CNAME").read_text().strip(), "scioperi.sillapps.com")

    def test_internal_links_resolve(self):
        for p, text in self.html.items():
            for href in re.findall(r'href="(/[^"#?]*)', text):
                target = self.out / href.lstrip("/")
                ok = target.is_file() or (target / "index.html").is_file()
                self.assertTrue(ok, f"{p}: {href}")

    def test_no_empty_pages(self):
        for p, text in self.html.items():
            rel = "/" + str(p.relative_to(self.out).parent).strip(".") + "/"
            rel = rel.replace("//", "/")
            if rel.startswith("/sciopero-") and re.search(r"-\d{4}/$", rel):
                self.assertIn('<li class="row', text, rel)          # a day page lists its strikes
            if rel.startswith("/scioperi-"):
                self.assertGreaterEqual(text.count('<li class="row'), P.MONTH_MIN, rel)
        ctx = P.Ctx(records=self.records, today=TODAY, checked=dt.datetime(2026, 11, 30, 12, tzinfo=ROME), list_date=TODAY,
                    now=dt.datetime(2026, 11, 30, 12, tzinfo=ROME))
        for c in P.city_pages(ctx):
            own = [r for r in P.window(ctx, self.records) if P.counts_for_city(r) and P.city_own(r, c)]
            self.assertGreaterEqual(len(own), P.CITY_MIN, c.slug)
        # A city below the threshold has no page.
        self.assertFalse((self.out / "sciopero-torino").exists())

    def test_budgets(self):
        for p, text in self.html.items():
            self.assertLess(len(text.encode()), 80_000, p)
        self.assertLess((self.out / "assets" / "style.css").stat().st_size, 20_000)
        # The AdSense script is the only third-party resource allowed.
        for p, text in self.html.items():
            for src in re.findall(r'<script[^>]+src="([^"]+)"', text):
                self.assertTrue(src.startswith("https://pagead2.googlesyndication.com/"), f"{p}: {src}")
            for href in re.findall(r'<link[^>]+href="(https?://[^"]+)"', text):
                self.assertTrue(href.startswith("https://scioperi.sillapps.com/"), f"{p}: {href}")
            self.assertNotIn("fonts.googleapis", text, p)

    def test_ads(self):
        head_script = '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9295141541441834" crossorigin="anonymous"></script>'
        for p, text in self.html.items():
            self.assertEqual(text.count(head_script), 1, p)
            self.assertLess(text.index(head_script), text.index("</head>"), p)
            self.assertLessEqual(text.count('class="ad-slot"'), 2, p)
            self.assertEqual(text.count('class="ad-slot"'), text.count('data-ad-slot="9361932696"'), p)
            # Never right after the app links.
            self.assertNotRegex(text, r'class="app">.*?</p>\s*<aside class="ad-slot"', p)
        self.assertGreater(sum(t.count('data-ad-slot="9361932696"') for t in self.html.values()), 50)

    def test_ads_txt(self):
        self.assertEqual((self.out / "ads.txt").read_text(), "google.com, pub-9295141541441834, DIRECT, f08c47fec0942fa0\n")

    def test_cookie_choice_link(self):
        for p, text in self.html.items():
            self.assertIn('<button type="button" class="linkbtn" onclick="', text, p)
            self.assertIn(">Gestisci i cookie</button>", text, p)
            self.assertIn("googlefc.callbackQueue.push(googlefc.showRevocationMessage)", text, p)
        privacy = (self.out / "privacy" / "index.html").read_text()
        self.assertIn("https://policies.google.com/technologies/partner-sites", privacy)
        self.assertIn("art. 6, paragrafo 1, lettera a", privacy)
        self.assertNotIn("non usa cookie", privacy)

    def test_unsure_when_list_is_old(self):
        with tempfile.TemporaryDirectory() as d:
            now = dt.datetime(2026, 12, 2, 12, 0, tzinfo=ROME)
            checked = now - dt.timedelta(hours=30)
            build.build_site(self.records, checked, TODAY, now, out_dir=Path(d) / "s", pages_state=Path(d) / "p.json")
            home = (Path(d) / "s" / "index.html").read_text()
            self.assertNotIn("Nessuno sciopero in elenco", home)
            self.assertIn("non è stato letto dal", home)

    def test_ics(self):
        ics = (self.out / "calendario" / "milano.ics").read_bytes().decode()
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertIn("BEGIN:VEVENT", ics)
        self.assertTrue(all(len(line.encode()) <= 75 for line in ics.split("\r\n")))


if __name__ == "__main__":
    unittest.main()
