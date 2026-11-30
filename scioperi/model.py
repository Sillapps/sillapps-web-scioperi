"""What a strike record means for a traveller: sector, places, companies,
hours, status. Built on the archive records of store.py (ISO date strings).

Sector, region and operator rules come from the Scioperi Oggi app
(sillapps-strike-it/lib/src/strikes/domain), extended with the airports and
companies seen in the list since September 2026.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from .mit import norm

MONTHS = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
WEEKDAYS = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]


# --- Sectors -----------------------------------------------------------------

@dataclass(frozen=True)
class Sector:
    key: str
    slug: str
    label: str        # short, in lists: "Treni"
    title: str        # what people type: "Sciopero treni"
    mit: tuple        # normalized MIT "Settore" values
    words: tuple      # how a general strike text names it
    passenger: bool = True
    noun: str = ""    # "dei treni"


SECTORS = [
    Sector("treni", "sciopero-treni", "Treni", "Sciopero treni", ("ferroviario", "appaltiferroviari"),
           ("FERROVIARIO", "FERROVIARIA", "FERROVIARIE", "TRENI"), noun="dei treni"),
    Sector("mezzi", "sciopero-mezzi-pubblici", "Bus, metro e tram", "Sciopero mezzi pubblici", ("trasportopubblicolocale",),
           ("TPL", "TRASPORTO PUBBLICO LOCALE"), noun="di bus, metro e tram"),
    Sector("aerei", "sciopero-aerei", "Aerei", "Sciopero aerei", ("aereo",), ("AEREO", "AEREI", "AEROPORTI"), noun="degli aerei"),
    Sector("traghetti", "sciopero-traghetti", "Traghetti e porti", "Sciopero traghetti e porti", ("marittimo",),
           ("MARITTIMO", "PORTUALE", "PORTI"), noun="di traghetti e porti"),
    Sector("taxi", "sciopero-taxi", "Taxi e NCC", "Sciopero taxi", ("taxi", "ncc", "noleggioconconducente"), ("TAXI",), noun="dei taxi"),
    Sector("autostrade", "sciopero-autostrade", "Autostrade", "Sciopero autostrade",
           ("circolazioneesicurezzastradale", "autostrade", "stradale"), ("AUTOSTRADE", "AUTOSTRADALE"), noun="delle autostrade"),
    Sector("generale", "sciopero-generale", "Sciopero generale", "Sciopero generale", ("generale", "plurisettoriale"), (), noun="generali"),
    Sector("merci", "sciopero-trasporto-merci", "Trasporto merci", "Sciopero trasporto merci",
           ("trasportomerci", "autotrasporto"), (), passenger=False, noun="del trasporto merci"),
    Sector("elicotteri", "", "Elicotteri", "Sciopero elicotteri", ("elicotteri",), (), passenger=False, noun="degli elicotteri"),
]
SECTOR_BY_KEY = {s.key: s for s in SECTORS}
OTHER = Sector("altro", "", "Altro", "Altri scioperi", (), (), passenger=False)
PASSENGER = [s for s in SECTORS if s.passenger and s.key != "generale"]


def label_of(rec: dict) -> str:
    """Sector label of one strike ("Sciopero plurisettoriale" is not general)."""
    if norm(rec["sector"]) == "plurisettoriale":
        return "Sciopero plurisettoriale"
    return sector_of(rec).label


def low(label: str) -> str:
    """A label inside a sentence: "Taxi e NCC" -> "taxi e NCC"."""
    return label.lower().replace("ncc", "NCC")


def sector_of(rec: dict) -> Sector:
    n = norm(rec["sector"])
    for s in SECTORS:
        if n in s.mit:
            return s
    # A sector the MIT adds or renames is shown, never hidden.
    return OTHER


def _upper(*parts: str) -> str:
    return " " + re.sub(r"[^A-Z0-9]+", " ", " ".join(parts).upper()) + " "


def transport_excluded(rec: dict) -> bool:
    """General strike that leaves out transport ("CON ESCLUSIONE DEL SETTORE
    TRASPORTI", or a note excluding rail, air and local transport)."""
    if sector_of(rec).key != "generale":
        return False
    t = _upper(rec["category"], rec["notes"])
    if re.search(r" ESCLUS\w* (DEL |DEI |IL |I )?(SETTOR\w* )?TRASPORTI ", t):
        return True
    n = _upper(rec["notes"])
    return "ESCLUS" in n and all(w in n for w in (" FERROVIARIO ", " AEREO ")) and (" TRASPORTO PUBBLICO LOCALE " in n or " TPL " in n)


def excluded_sectors(rec: dict) -> set[str]:
    """Sectors named after "ESCLUS..." in the category or notes."""
    out = set()
    for text in (rec["category"], rec["notes"]):
        t = text.upper()
        i = t.find("ESCLUS")
        if i < 0:
            continue
        tail = _upper(re.split(r"[;.]", t[i:])[0])
        for s in PASSENGER:
            if any(f" {w} " in tail for w in s.words):
                out.add(s.key)
    return out


def involved_sectors(rec: dict) -> set[str]:
    """Passenger sectors a strike can stop. A general strike involves the
    sectors its text names, or all of them when it names none."""
    sec = sector_of(rec)
    if sec.key != "generale":
        return {sec.key}
    if transport_excluded(rec):
        return set()
    excluded = excluded_sectors(rec)
    named = set()
    t = _upper(rec["modality"], rec["category"])
    for s in PASSENGER:
        if any(f" {w} " in t for w in s.words):
            named.add(s.key)
    named -= excluded
    if not named:
        named = {s.key for s in PASSENGER if s.key not in ("taxi",)} - excluded
    return named


# --- Status ------------------------------------------------------------------

STATUS_TEXT = {
    "revocato": "Revocato",
    "differito": "Differito",
    "tolto": "Tolto dall'elenco",
    "virtuale": "Sciopero virtuale: servizio regolare",
    "esclusi": "Trasporti esclusi",
}


def virtual(rec: dict) -> bool:
    return "VIRTUALE" in f"{rec['category']} {rec['notes']}".upper()


def status(rec: dict) -> str | None:
    """Why the strike does not stop transport, or None when it can."""
    if rec["outcome"] in ("revocato", "differito", "tolto"):
        return rec["outcome"]
    if virtual(rec):
        return "virtuale"
    if transport_excluded(rec):
        return "esclusi"
    return None


def active(rec: dict) -> bool:
    return status(rec) is None


# --- Dates and hours ---------------------------------------------------------

def d(rec: dict, k: str = "start") -> dt.date:
    return dt.date.fromisoformat(rec[k])


def on_day(rec: dict, day: dt.date) -> bool:
    return d(rec) <= day <= d(rec, "end")


def long_date(day: dt.date, year: bool = False) -> str:
    s = f"{WEEKDAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}"
    return f"{s} {day.year}" if year else s


def short_date(day: dt.date) -> str:
    return f"{day.day} {MONTHS[day.month - 1]}"


_WINDOW = re.compile(
    r"DALLE\s+(?:ORE\s+)?(\d{1,2})(?:[.:,](\d{2}))?(?:\s+DEL(?:LO|L')?\s*(\d{1,2})/(\d{1,2})(?:/\d{2,4})?)?"
    r"\s+ALLE\s+(?:ORE\s+)?(\d{1,2})(?:[.:,](\d{2}))?(?:\s+DEL(?:LO|L')?\s*(\d{1,2})/(\d{1,2})(?:/\d{2,4})?)?"
)


def _hm(h: str, m: str | None) -> str:
    return f"{int(h)}:{m or '00'}"


def hours_text(rec: dict) -> tuple[str, bool]:
    """Plain Italian hours and whether they are exact. Falls back to the
    official "Modalità" text, never guesses."""
    text = re.sub(r"\s+", " ", rec["modality"].upper()).strip()
    windows = list(_WINDOW.finditer(text))
    if len(windows) == 1 and text.count(":") <= 1 and ";" not in text and " / " not in text and " - " not in text:
        m = windows[0]
        a, b = _hm(m.group(1), m.group(2)), _hm(m.group(5), m.group(6))
        whole = a in ("0:00", "0:01") and b in ("24:00", "23:59", "0:00") and not m.group(3) and not m.group(7)
        if whole:
            return "Tutto il giorno", True
        a_day = f" del {int(m.group(3))}/{int(m.group(4))}" if m.group(3) else ""
        b_day = f" del {int(m.group(7))}/{int(m.group(8))}" if m.group(7) else ""
        return f"Dalle {a}{a_day} alle {b}{b_day}", True
    if not windows and (text.startswith("INTERA GIORNATA") and len(text) < 20 or re.fullmatch(r"24 ORE", text)):
        return "Tutto il giorno", True
    if re.fullmatch(r"\d+ ORE", text):
        return f"{text.split()[0]} ore, orari non indicati", False
    return "", False


# --- Places ------------------------------------------------------------------

REGIONS = {
    "abruzzo": "Abruzzo", "basilicata": "Basilicata", "calabria": "Calabria", "campania": "Campania",
    "emiliaromagna": "Emilia-Romagna", "friuliveneziagiulia": "Friuli-Venezia Giulia", "lazio": "Lazio",
    "liguria": "Liguria", "lombardia": "Lombardia", "marche": "Marche", "molise": "Molise", "piemonte": "Piemonte",
    "puglia": "Puglia", "sardegna": "Sardegna", "sicilia": "Sicilia", "toscana": "Toscana",
    "trentinoaltoadige": "Trentino-Alto Adige", "umbria": "Umbria", "valledaosta": "Valle d'Aosta", "veneto": "Veneto",
}


def region_id(raw: str) -> str | None:
    n = norm(raw)
    if not n:
        return None
    for rid in REGIONS:
        if n == rid or n.startswith(rid):
            return rid
    for prefix, rid in (("valle", "valledaosta"), ("friuli", "friuliveneziagiulia"), ("trentino", "trentinoaltoadige"), ("emilia", "emiliaromagna")):
        if n.startswith(prefix):
            return rid
    return None


@dataclass(frozen=True)
class City:
    slug: str           # "milano"
    name: str           # "Milano"
    region: str         # region id
    words: tuple = ()   # airports and other names in the list texts
    big: bool = False   # one of the cities named in the brief


# Capoluoghi di provincia as the MIT writes them, the big ones first. A city
# gets a page only when it has enough strikes of its own (pages.CITY_MIN).
_BIG = [
    ("Milano", "lombardia", ("LINATE", "MALPENSA")), ("Roma", "lazio", ("FIUMICINO", "CIAMPINO")),
    ("Napoli", "campania", ("CAPODICHINO",)), ("Torino", "piemonte", ("CASELLE",)),
    ("Bologna", "emiliaromagna", ()), ("Firenze", "toscana", ("PERETOLA",)), ("Genova", "liguria", ()),
    ("Venezia", "veneto", ("MARCO POLO", "TESSERA")), ("Palermo", "sicilia", ("PUNTA RAISI",)), ("Bari", "puglia", ("PALESE",)),
    ("Catania", "sicilia", ("FONTANAROSSA",)), ("Verona", "veneto", ()), ("Padova", "veneto", ()), ("Trieste", "friuliveneziagiulia", ()),
    ("Brescia", "lombardia", ()), ("Cagliari", "sardegna", ("ELMAS",)),
]
_OTHERS = {
    "abruzzo": ["Chieti", "L'Aquila", "Pescara", "Teramo"], "basilicata": ["Matera", "Potenza"],
    "calabria": ["Catanzaro", "Cosenza", "Crotone", "Reggio Calabria", "Vibo Valentia"],
    "campania": ["Avellino", "Benevento", "Caserta", "Salerno"],
    "emiliaromagna": ["Ferrara", "Forlì-Cesena", "Modena", "Parma", "Piacenza", "Ravenna", "Reggio Emilia", "Rimini"],
    "friuliveneziagiulia": ["Gorizia", "Pordenone", "Udine"], "lazio": ["Frosinone", "Latina", "Rieti", "Viterbo"],
    "liguria": ["Imperia", "La Spezia", "Savona"],
    "lombardia": ["Bergamo", "Como", "Cremona", "Lecco", "Lodi", "Mantova", "Monza", "Pavia", "Sondrio", "Varese"],
    "marche": ["Ancona", "Ascoli Piceno", "Macerata", "Pesaro"], "molise": ["Campobasso", "Isernia"],
    "piemonte": ["Alessandria", "Asti", "Biella", "Cuneo", "Novara", "Verbania", "Vercelli"],
    "puglia": ["Barletta", "Brindisi", "Foggia", "Lecce", "Taranto"],
    "sardegna": ["Nuoro", "Oristano", "Sassari", "Olbia"],
    "sicilia": ["Agrigento", "Caltanissetta", "Enna", "Messina", "Ragusa", "Siracusa", "Trapani"],
    "toscana": ["Arezzo", "Grosseto", "Livorno", "Lucca", "Massa", "Pisa", "Pistoia", "Prato", "Siena"],
    "trentinoaltoadige": ["Bolzano", "Trento"], "umbria": ["Perugia", "Terni"], "valledaosta": ["Aosta"],
    "veneto": ["Belluno", "Rovigo", "Treviso", "Vicenza"],
}
_EXTRA_WORDS = {"Bergamo": ("ORIO AL SERIO",), "Pisa": ("GALILEI",), "Olbia": ("COSTA SMERALDA",), "Forlì-Cesena": ("FORLI", "CESENA")}


def slugify(s: str) -> str:
    s = s.replace("'", " ").replace("’", " ")
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", "".join(
        c for c in __import__("unicodedata").normalize("NFKD", s.lower()) if not __import__("unicodedata").combining(c)))).strip("-")


CITIES = [City(slugify(n), n, r, w, True) for n, r, w in _BIG] + [
    City(slugify(n), n, r, _EXTRA_WORDS.get(n, ())) for r, names in _OTHERS.items() for n in names
]
CITY_BY_SLUG = {c.slug: c for c in CITIES}
# A city name that is also a common word in the list texts is matched only
# as the province of the strike, never inside the text ("FERMO SERVIZI").
_TEXT_UNSAFE = {"asti", "massa", "prato", "latina", "como", "enna", "lodi", "terni", "rieti"}
_PROVINCE_ALIASES = {
    "forlicesena": "forli-cesena", "forli": "forli-cesena", "monzaebrianza": "monza", "monzaedellabrianza": "monza",
    "pesaroeurbino": "pesaro", "pesarourbino": "pesaro", "barlettaandriatrani": "barletta", "bat": "barletta",
    "verbanocusioossola": "verbania", "massacarrara": "massa", "reggionellemilia": "reggio-emilia",
    "reggiodicalabria": "reggio-calabria", "bolzanobozen": "bolzano", "bozen": "bolzano", "aostaaoste": "aosta",
    "galluranordestsardegna": "olbia", "olbiatempio": "olbia", "romacapitale": "roma", "spezia": "la-spezia",
}


def _province_city(raw: str) -> City | None:
    n = norm(raw)
    for p in ("cittametropolitanadi", "provinciaautonomadi", "provinciadi", "liberoconsorziocomunaledi"):
        if n.startswith(p) and len(n) > len(p):
            n = n[len(p):]
    if not n or n in ("tutte", "tutti") or n.startswith("tutta"):
        return None
    slug = _PROVINCE_ALIASES.get(n)
    if slug:
        return CITY_BY_SLUG.get(slug)
    for c in CITIES:
        if norm(c.name) == n:
            return c
    return None


def _cities_in_text(text: str) -> set[str]:
    t = _upper(text)
    found = set()
    for c in CITIES:
        words = list(c.words)
        if norm(c.name) not in _TEXT_UNSAFE:
            words.append(re.sub(r"[^A-Z0-9]+", " ", c.name.upper()).strip())
        if any(f" {w} " in t for w in words if len(w) >= 4):
            found.add(c.slug)
    return found


@dataclass
class Reach:
    """Where a strike is felt. scope: "nazionale", "regionale", "locale"."""
    scope: str
    cities: set = field(default_factory=set)   # city slugs touched directly
    region: str | None = None


def reach(rec: dict) -> Reach:
    rid = region_id(rec["region"])
    prov = _province_city(rec["province"])
    named = _cities_in_text(rec["category"])
    if prov:
        return Reach("locale", {prov.slug} | {c for c in named if CITY_BY_SLUG[c].region == prov.region}, prov.region)
    if rid:
        local = {c for c in named if CITY_BY_SLUG[c].region == rid}
        if local:
            return Reach("locale", local, rid)
        return Reach("regionale", set(), rid)
    if named:
        return Reach("locale", named, None)
    return Reach("nazionale" if norm(rec["relevance"]) in ("nazionale", "") else "italia", set(), None)


def touches_city(rec: dict, city: City) -> str | None:
    """How a strike touches a city: "locale", "regionale", "nazionale" or None."""
    r = reach(rec)
    if r.scope == "locale":
        return "locale" if city.slug in r.cities else None
    if r.scope == "regionale":
        return "regionale" if r.region == city.region else None
    if r.scope == "nazionale":
        return "nazionale"
    return None


def in_region(rid: str) -> str:
    """ "in Lombardia", but "nel Lazio", "nelle Marche"."""
    return {"lazio": "nel Lazio", "marche": "nelle Marche", "trentinoaltoadige": "in Trentino-Alto Adige"}.get(rid, f"in {REGIONS.get(rid, rid)}")


def _and(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " e " + names[-1]


def where_phrase(rec: dict) -> str:
    """Where, inside a sentence: "in tutta Italia", "a Milano", "nel Lazio"."""
    r = reach(rec)
    if r.scope == "nazionale":
        return "in tutta Italia"
    if r.scope == "locale":
        return "a " + _and(sorted(CITY_BY_SLUG[c].name for c in r.cities))
    if r.scope == "regionale":
        return in_region(r.region)
    return "in più sedi"


def where_text(rec: dict) -> str:
    r = reach(rec)
    region = rec["region"].strip()
    if r.scope == "nazionale":
        return "Tutta Italia"
    prov = rec["province"].strip()
    if r.scope == "locale":
        names = sorted(CITY_BY_SLUG[c].name for c in r.cities)
        return ", ".join(names) + (f" ({REGIONS[r.region]})" if r.region and len(names) == 1 else "")
    if r.scope == "regionale":
        return f"{REGIONS.get(r.region, region)}, tutta la regione"
    return region if norm(region) not in ("", "italia") else (prov if norm(prov) not in ("", "tutte") else "Italia, più sedi")


# --- Companies ---------------------------------------------------------------

@dataclass(frozen=True)
class Operator:
    slug: str
    name: str
    keywords: tuple
    sector: str            # sector key whose general strikes concern it
    city: str = ""         # city slug when local
    note: str = ""         # what it runs, in a few words


OPERATORS = [
    Operator("trenitalia", "Trenitalia", ("TRENITALIA", "FERROVIE DELLO STATO", "GRUPPO FS"), "treni", note="Treni regionali, Intercity e Frecce (Gruppo FS)"),
    Operator("italo", "Italo", ("ITALO", "NTV"), "treni", note="Treni alta velocità"),
    Operator("trenord", "Trenord", ("TRENORD",), "treni", "milano", "Treni regionali e suburbani della Lombardia"),
    Operator("rfi", "RFI", ("RFI",), "treni", note="Rete ferroviaria, stazioni e manutenzione"),
    Operator("ferrovie-sud-est", "Ferrovie del Sud Est", ("FERROVIE SUD EST", "FERROVIE DEL SUD EST", "FS SUD EST", "FSE"), "mezzi", "bari", "Treni e bus in Puglia"),
    Operator("atm-milano", "ATM Milano", ("ATM DI MILANO", "GRUPPO ATM", "ATM MILANO"), "mezzi", "milano", "Metro, tram e bus di Milano"),
    Operator("atac", "ATAC", ("ATAC",), "mezzi", "roma", "Metro, tram e bus di Roma"),
    Operator("cotral", "Cotral", ("COTRAL",), "mezzi", "roma", "Bus e ferrovie regionali del Lazio"),
    Operator("anm", "ANM", ("ANM",), "mezzi", "napoli", "Metro, funicolari e bus di Napoli"),
    Operator("eav", "EAV", ("EAV",), "mezzi", "napoli", "Circumvesuviana, Cumana e bus in Campania"),
    Operator("air-campania", "Air Campania", ("AIR CAMPANIA",), "mezzi", "napoli", "Bus regionali in Campania"),
    Operator("gtt", "GTT", ("GTT",), "mezzi", "torino", "Metro, tram e bus di Torino"),
    Operator("amt-genova", "AMT Genova", ("AMT DI GENOVA", "AMT GENOVA"), "mezzi", "genova", "Bus, metro e funicolari di Genova"),
    Operator("tper", "Tper", ("TPER",), "mezzi", "bologna", "Bus di Bologna e Ferrara"),
    Operator("actv", "ACTV", ("ACTV", "AVM"), "mezzi", "venezia", "Vaporetti, bus e tram di Venezia"),
    Operator("atvo", "ATVO", ("ATVO",), "mezzi", "venezia", "Bus extraurbani della Venezia orientale"),
    Operator("autolinee-toscane", "Autolinee Toscane", ("AUTOLINEE TOSCANE",), "mezzi", "firenze", "Bus in Toscana"),
    Operator("gest", "Gest (tranvia di Firenze)", ("GEST",), "mezzi", "firenze", "Tranvia di Firenze"),
    Operator("amat-palermo", "AMAT Palermo", ("AMAT DI PALERMO", "AMAT PALERMO"), "mezzi", "palermo", "Bus e tram di Palermo"),
    Operator("amts-catania", "AMTS Catania", ("AMTS",), "mezzi", "catania", "Bus di Catania"),
    Operator("amtab", "AMTAB", ("AMTAB",), "mezzi", "bari", "Bus di Bari"),
    Operator("start-romagna", "Start Romagna", ("START ROMAGNA",), "mezzi", "forli-cesena", "Bus di Forlì-Cesena, Ravenna e Rimini"),
    Operator("arriva", "Arriva Italia", ("ARRIVA",), "mezzi", note="Bus in più regioni"),
    Operator("busitalia", "Busitalia", ("BUSITALIA",), "mezzi", note="Bus in più regioni (Gruppo FS)"),
    Operator("sasa", "SASA", ("SASA",), "mezzi", "bolzano", "Bus di Bolzano e Merano"),
    Operator("trentino-trasporti", "Trentino Trasporti", ("TRENTINO TRASPORTI",), "mezzi", "trento", "Bus e treni in Trentino"),
    Operator("ctm-cagliari", "CTM Cagliari", ("CTM",), "mezzi", "cagliari", "Bus di Cagliari"),
    Operator("enav", "ENAV", ("ENAV",), "aerei", note="Controllo del traffico aereo"),
    Operator("techno-sky", "Techno Sky", ("TECHNO SKY",), "aerei", note="Manutenzione degli impianti di ENAV"),
    Operator("aeroporti-roma", "Aeroporti di Roma Fiumicino e Ciampino", ("ADR", "AEROPORTI DI ROMA", "FIUMICINO", "CIAMPINO"), "aerei", "roma", "Chi lavora negli scali di Fiumicino e Ciampino"),
    Operator("aeroporti-milano", "Aeroporti di Milano Linate e Malpensa", ("LINATE", "MALPENSA", "SEA SPA"), "aerei", "milano", "Chi lavora negli scali di Linate e Malpensa"),
    Operator("aeroporto-bologna", "Aeroporto di Bologna", ("APT BOLOGNA", "AEROPORTO DI BOLOGNA"), "aerei", "bologna", "Chi lavora nello scalo di Bologna"),
    Operator("aeroporto-napoli", "Aeroporto di Napoli", ("APT NAPOLI", "AEROPORTO DI NAPOLI", "CAPODICHINO"), "aerei", "napoli", "Chi lavora nello scalo di Capodichino"),
    Operator("aeroporto-venezia", "Aeroporto di Venezia", ("MARCO POLO", "TESSERA", "APT VENEZIA"), "aerei", "venezia", "Chi lavora nello scalo Marco Polo"),
    Operator("aeroporto-bari", "Aeroporto di Bari", ("APT BARI", "AEROPORTO DI BARI", "PALESE"), "aerei", "bari", "Chi lavora nello scalo di Bari"),
    Operator("ita-airways", "ITA Airways", ("ITA AIRWAYS",), "aerei", note="Compagnia aerea"),
    Operator("easyjet", "easyJet", ("EASYJET",), "aerei", note="Compagnia aerea"),
    Operator("ryanair", "Ryanair", ("RYANAIR",), "aerei", note="Compagnia aerea"),
    Operator("vueling", "Vueling", ("VUELING",), "aerei", note="Compagnia aerea"),
    Operator("volotea", "Volotea", ("VOLOTEA",), "aerei", note="Compagnia aerea"),
    Operator("sbb-cargo", "SBB Cargo Italia", ("SBB CARGO",), "merci", note="Treni merci"),
    Operator("mercitalia", "Mercitalia", ("MERCITALIA",), "merci", note="Treni merci (Gruppo FS)"),
    Operator("tirrenia", "Tirrenia", ("TIRRENIA",), "traghetti", note="Traghetti"),
    Operator("moby", "Moby", ("MOBY",), "traghetti", note="Traghetti"),
    Operator("gnv", "GNV", ("GNV",), "traghetti", note="Traghetti"),
    Operator("caronte", "Caronte & Tourist", ("CARONTE",), "traghetti", note="Traghetti sullo Stretto di Messina"),
]
OPERATOR_BY_SLUG = {o.slug: o for o in OPERATORS}


def operators_of(rec: dict) -> list[Operator]:
    t = _upper(rec["category"])
    out = []
    for o in OPERATORS:
        if any(f" {re.sub(r'[^A-Z0-9]+', ' ', k).strip()} " in t for k in o.keywords):
            out.append(o)
    # "FS SUD EST" is not Trenitalia; "ATM DI MESSINA" is not ATM Milano.
    if any(o.slug == "ferrovie-sud-est" for o in out):
        out = [o for o in out if o.slug != "trenitalia"]
    return out


def sector_hours(rec: dict) -> list[tuple[str, str]]:
    """Hours per sector of a general or multi-sector strike, read from the
    "Modalità" text: [("treni", "dalle 21:00 del 3/12 alle 21:00 del 4/12"),
    ("mezzi", "orari decisi a livello locale"), ...]. Empty when the text
    names no sector."""
    text = re.sub(r"\s+", " ", rec["modality"].upper()).strip()
    sector_colon = r",\s+(?=(?:TPL|AEREO|FERROVIARIO|MARITTIMO|AUTOSTRADE|TAXI)\b[^,;]*:)"
    parts = re.split(r";|\s+/\s+|\s+-\s+|" + sector_colon, text)
    out: list[tuple[str, str]] = []
    for part in parts:
        t = _upper(part)
        keys = [s.key for s in PASSENGER if any(f" {w} " in t for w in s.words)]
        if not keys:
            continue
        w = _WINDOW.search(part)
        if w:
            a, b = _hm(w.group(1), w.group(2)), _hm(w.group(5), w.group(6))
            a_day = f" del {int(w.group(3))}/{int(w.group(4))}" if w.group(3) else ""
            b_day = f" del {int(w.group(7))}/{int(w.group(8))}" if w.group(7) else ""
            whole = a in ("0:00", "0:01") and b in ("23:59", "24:00") and not a_day and not b_day
            txt = "tutto il giorno" if whole else f"dalle {a}{a_day} alle {b}{b_day}"
        elif "TERRITORIAL" in t or "VARIE MODALIT" in t:
            hours = re.search(r" (\d+) ORE ", t)
            txt = (f"{hours.group(1)} ore, " if hours else "") + ("orari decisi città per città" if "TERRITORIAL" in t else "orari diversi secondo l'azienda")
        elif "INTERA GIORNATA" in t or "INTERA PRESTAZIONE" in t:
            txt = "tutta la giornata"
        else:
            txt = "orari non indicati"
        for k in keys:
            if k not in [x for x, _ in out]:
                out.append((k, txt))
    return out
