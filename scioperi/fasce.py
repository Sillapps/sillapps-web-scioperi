"""Guaranteed bands ("fasce di garanzia"), only as read on an official page,
always shown with that page's link and the date it was read.

Local transport: read on the companies' own pages on 2026-09-29 for the
Scioperi Oggi app (sillapps-strike-it/docs/data_sources.md, section 5).
Trains and planes: read on 2026-11-30 (Trenitalia, Trenord, ENAC).
A company without a reliable official page is left out: the page then sends
the reader to the company. Recheck every year (next: 2027-09).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Fasce:
    bands: str          # "dall'inizio del servizio alle 8:45 e dalle 15:00 alle 18:00"
    scope: str          # what they apply to
    source: str         # name of the document or page
    url: str
    checked: str        # ISO date the page was read


BY_OPERATOR = {
    "trenitalia": Fasce("dalle 6:00 alle 9:00 e dalle 18:00 alle 21:00 nei giorni feriali; dalle 7:00 alle 10:00 e dalle 18:00 alle 21:00 nei festivi",
                        "treni regionali (alcune regioni hanno elenchi propri; per i treni a lunga percorrenza vale l'elenco dei treni garantiti)",
                        "Trenitalia, servizi minimi garantiti in caso di sciopero",
                        "https://www.trenitalia.com/it/informazioni/treni-garantiti-incasodisciopero.html", "2026-11-30"),
    "trenord": Fasce("dalle 6:00 alle 9:00 e dalle 18:00 alle 21:00", "treni dell'elenco dei treni garantiti",
                     "Trenord, avviso di sciopero n. 152/2026", "https://www.trenord.it/fileadmin/contenuti/TRENORD/3-News/Trenord_Informa/Avvisi/2026/AvvisoTrenord_2026_152__Sciopero23_luglio.pdf", "2026-11-30"),
    "atm-milano": Fasce("dall'inizio del servizio alle 8:45 e dalle 15:00 alle 18:00", "metro, tram e bus",
                        "Carta della Mobilità ATM 2026", "https://www.atm.it/it/IlGruppo/ChiSiamo/Documents/Carta%20della%20Mobilit%C3%A0%20ATM%202026.pdf", "2026-09-29"),
    "atac": Fasce("dall'inizio del servizio alle 8:30 e dalle 17:00 alle 20:00", "metro, tram e bus",
                  "Carta dei servizi ATAC 2025", "https://www.atac.roma.it/docs/default-source/pubblicazioni/tpl_carta_dei_servizi_2025.pdf", "2026-09-29"),
    "gtt": Fasce("dalle 6:00 alle 9:00 e dalle 12:00 alle 15:00", "rete urbana e suburbana, metro compresa",
                 "Carta della Mobilità GTT 2025", "https://www.gtt.to.it/cms/risorse/cdm.pdf", "2026-09-29"),
    "anm": Fasce("bus e tram dalle 5:30 alle 8:30 e dalle 17:00 alle 20:00; metro e funicolari dalle 6:30 alle 9:30 e dalle 17:00 alle 20:00",
                 "scioperi di 24 ore", "Carta della Mobilità ANM 2025", "https://www.anm.it/resource/1768990802000/cartadellamobilita25", "2026-09-29"),
    "amt-genova": Fasce("dalle 6:00 alle 9:00 e dalle 17:30 alle 20:30", "rete urbana",
                        "AMT Genova, avviso di sciopero del 3 ottobre 2026", "https://www.amt.genova.it/amt/sciopero-del-trasporto-pubblico-sabato-3-ottobre-2026/", "2026-09-29"),
    "tper": Fasce("dall'inizio del servizio alle 8:30 e dalle 16:30 alle 19:30", "bacino di Bologna",
                  "Tper, avviso di sciopero del 29 maggio 2026", "https://www.tper.it/sciopero29maggio2026", "2026-09-29"),
    "actv": Fasce("dalle 6:00 alle 8:59 e dalle 16:30 alle 19:29", "bus e tram, scioperi di 24 ore",
                  "Carta della Mobilità AVM/ACTV 2024", "https://avm.avmspa.it/sites/default/files/Vela_CartaMobilita_2024_libretto.pdf", "2026-09-29"),
    "amts-catania": Fasce("dalle 6:30 alle 9:30 e dalle 18:00 alle 21:00", "bus urbani",
                          "AMTS Catania, avviso di sciopero", "https://www.amts.ct.it/avviso-di-sciopero-generale-giorno-20-giugno-2025", "2026-09-29"),
    "autolinee-toscane": Fasce("dalle 4:15 alle 8:14 e dalle 12:30 alle 14:29", "bus",
                               "Autolinee Toscane, avviso di sciopero", "https://www.at-bus.it/it/sciopero-bus-tpl-28-novembre-2025", "2026-09-29"),
    "amtab": Fasce("dalle 5:30 alle 8:30 e dalle 12:30 alle 15:30", "bus urbani",
                   "Carta della Mobilità AMTAB 2026", "https://amtab.contrasparenza.it/documenti/allegati/trasparenza/90/carta-della-mobilit-2026.pdf", "2026-09-29"),
    "cotral": Fasce("dall'inizio del servizio alle 8:30 e dalle 17:00 alle 20:00", "bus e ferrovie regionali",
                    "Cotral, servizi minimi in caso di sciopero", "https://cotralspa.it/servizi-minimi-in-caso-di-sciopero/", "2026-09-29"),
    "eav": Fasce("dalle 5:30 alle 8:30 e dalle 16:30 alle 19:30", "treni e bus", "EAV", "https://www.eavsrl.it/", "2026-09-29"),
    "sasa": Fasce("dalle 6:00 alle 9:00 e dalle 12:00 alle 15:00", "bus", "SASA, domande frequenti", "https://www.sasabz.it/it/faq/", "2026-09-29"),
    "trentino-trasporti": Fasce("dalle 5:30 alle 8:30 e dalle 16:00 alle 19:00", "scioperi di 24 ore",
                                "Trentino Trasporti, in caso di sciopero", "https://www.trentinotrasporti.it/it/viaggia-con-noi/in-caso-sciopero", "2026-09-29"),
}

# Sector-wide rules published by the national authority or the main operator.
BY_SECTOR = {
    "treni": BY_OPERATOR["trenitalia"],
    "aerei": Fasce("voli in partenza dalle 7:00 alle 10:00 e dalle 18:00 alle 21:00", "voli nazionali e internazionali in programma in quelle ore",
                   "ENAC, prestazioni minime garantite", "https://www.enac.gov.it/trasporto-aereo/diritto-alla-mobilita/scioperi-nel-trasporto-aereo/prestazioni-minime-garantite/", "2026-11-30"),
}
