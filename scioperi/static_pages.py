"""Legal notice, privacy policy, open data page, 404, the guide to how a
strike works and the "Chi siamo" page."""

from __future__ import annotations

import datetime as dt

from . import fasce, model as m
from .pages import ARCHIVE_START, CITY_MIN, Ctx, Page, page, updated_line
from .render import LICENCE_URL, MIT_LIST, MIT_NOTES, app_line, e

EDITOR = """<p>Maxime Silla Pellicer, imprenditore individuale (entrepreneur individuel, Francia), nome commerciale Sillapps<br>
19 Rue des Causses, 91940 Les Ulis, Francia<br>
SIREN 843 074 303, partita IVA FR10843074303<br>
E-mail: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a></p>"""


def legal(ctx: Ctx) -> Page:
    body = f"""
<h2>Editore</h2>
{EDITOR}
<p>Direttore della pubblicazione: Maxime Silla Pellicer.</p>
<h2>Hosting</h2>
<p>GitHub Inc., 88 Colin P Kelly Jr St, San Francisco, CA 94107, Stati Uniti (GitHub Pages).</p>
<h2>Dati</h2>
<p>Gli scioperi vengono dall'elenco pubblico del Ministero delle Infrastrutture e dei Trasporti (<a href="{MIT_LIST}">scioperi.mit.gov.it</a>),
pubblicato con <a href="{LICENCE_URL}">licenza Creative Commons Attribuzione 3.0 Italia</a> (<a href="{MIT_NOTES}">note legali del MIT</a>).
Sillapps legge l'elenco ogni ora, lo rielabora (settori, città, aziende, orari) e conserva gli scioperi passati.</p>
<p>Questo sito non è ufficiale e non è affiliato al Ministero né alle aziende di trasporto. Gli orari, le fasce di garanzia e l'adesione possono cambiare:
in caso di dubbio fa fede l'avviso dell'azienda di trasporto.</p>
<p>Le fasce di garanzia sono riportate solo se pubblicate su una pagina ufficiale dell'azienda o dell'autorità, con il link e la data di lettura.</p>
<h2>Mentions légales (en français)</h2>
<p>Éditeur : Maxime Silla Pellicer, entrepreneur individuel, nom commercial Sillapps, 19 Rue des Causses, 91940 Les Ulis, France.
SIREN 843 074 303, TVA intracommunautaire FR10843074303. Contact : contact@sillapps.com.
Directeur de la publication : Maxime Silla Pellicer. Hébergeur : GitHub Inc., 88 Colin P Kelly Jr St, San Francisco, CA 94107, États-Unis.</p>
"""
    return page(ctx, "/note-legali/", "legale", title="Note legali", description="Editore, hosting e fonte dei dati del sito Scioperi in Italia.",
                h1="Note legali", body=body, crumbs=[("Scioperi", "/"), ("Note legali", "/note-legali/")])


def privacy(ctx: Ctx) -> Page:
    body = f"""
<p>Ultimo aggiornamento: 30 novembre 2026.</p>
<h2>In breve</h2>
<p>Il sito mostra annunci pubblicitari di Google AdSense. Il sito in sé non raccoglie dati personali, non ha moduli né account
e non usa altri strumenti di analisi o di tracciamento.</p>
<h2>Annunci di Google AdSense</h2>
<p>Google e i suoi partner possono salvare e leggere cookie o altri identificatori sul tuo dispositivo per mostrare gli annunci e misurarne i risultati.
Gli annunci sono personalizzati solo se lo accetti nel messaggio di Google che compare alla prima visita.
Base giuridica: il tuo consenso (art. 6, paragrafo 1, lettera a, del Regolamento UE 2016/679, GDPR).</p>
<p>Puoi cambiare o ritirare la tua scelta quando vuoi con il link «Gestisci i cookie» in fondo a ogni pagina.</p>
<p>Come Google usa i dati raccolti sui siti dei suoi partner:
<a href="https://policies.google.com/technologies/partner-sites">policies.google.com/technologies/partner-sites</a>.</p>
<h2>Hosting</h2>
<p>Il sito è ospitato da GitHub Pages (GitHub Inc.). Per la sicurezza del servizio GitHub registra l'indirizzo IP dei visitatori nei suoi log tecnici.
Sillapps non ha accesso a questi dati. Vedi l'<a href="https://docs.github.com/it/site-policy/privacy-policies/github-general-privacy-statement">informativa di GitHub</a>.</p>
<h2>Link esterni</h2>
<p>I link verso Google Play, App Store, il Ministero o le aziende di trasporto portano su altri siti, con le loro regole sulla privacy.
Il calendario (.ics) si scarica da questo sito: il tuo calendario lo rilegge di tanto in tanto, come una normale pagina.</p>
<h2>Titolare e contatti</h2>
{EDITOR}
<h2>I tuoi diritti</h2>
<p>Per qualsiasi domanda scrivi a contact@sillapps.com. Puoi presentare un reclamo all'autorità di controllo francese:
CNIL, 3 Place de Fontenoy, TSA 80715, 75334 Paris Cedex 07, Francia, <a href="https://www.cnil.fr">www.cnil.fr</a>,
oppure al Garante per la protezione dei dati personali in Italia.</p>
"""
    return page(ctx, "/privacy/", "legale", title="Privacy e cookie",
                description="Il sito mostra annunci Google AdSense, personalizzati solo con il tuo consenso. Il sito non raccoglie dati personali.",
                h1="Privacy e cookie", body=body, crumbs=[("Scioperi", "/"), ("Privacy", "/privacy/")])


def open_data(ctx: Ctx, n: int) -> Page:
    body = f"""
{updated_line(ctx)}
<p class="lead">Tutti gli scioperi registrati dal {ARCHIVE_START:%d/%m/%Y}, {n} righe, in un file CSV aggiornato ogni ora.</p>
<p class="ics"><a href="/dati/scioperi.csv">Scarica scioperi.csv</a></p>
<h2>Colonne</h2>
<p>id (numero del Ministero, o un codice calcolato se manca), start e end (date), sector, relevance, region, province, category, unions, modality, notes (come nell'elenco del Ministero),
proclaimed (data di proclamazione), first_seen e last_seen (prima e ultima volta che lo sciopero è stato visto nell'elenco),
outcome (in_programma, confermato, revocato, differito, tolto), source.</p>
<h2>Esito</h2>
<p>«Confermato» vuol dire che lo sciopero era ancora nell'elenco il giorno previsto, senza nota di revoca: non dice quante persone hanno scioperato.
«Tolto» vuol dire che lo sciopero è sparito dall'elenco prima della data senza una nota: di solito è stato revocato.</p>
<h2>Licenza</h2>
<p>Fonte: Ministero delle Infrastrutture e dei Trasporti (<a href="{MIT_LIST}">scioperi.mit.gov.it</a>), <a href="{LICENCE_URL}">licenza CC BY 3.0 IT</a>.
Se riusi il file cita il Ministero e scioperi.sillapps.com.</p>
"""
    return page(ctx, "/dati/", "legale", title="Dati aperti: scioperi dei trasporti in Italia (CSV)",
                description=f"Archivio degli scioperi dei trasporti in Italia dal {ARCHIVE_START:%d/%m/%Y}, in CSV, licenza CC BY 3.0 IT.",
                h1="Dati aperti", body=body, crumbs=[("Scioperi", "/"), ("Dati aperti", "/dati/")])


def not_found(ctx: Ctx) -> Page:
    body = """<p class="lead">Questa pagina non esiste, o non esiste più.</p>
<p>Vai agli <a href="/">scioperi di oggi</a>, alle <a href="/citta/">città</a> o all'<a href="/archivio/">archivio</a>.</p>"""
    p = page(ctx, "/404.html", "404", title="Pagina non trovata", description="Pagina non trovata.", h1="Pagina non trovata",
             body=body, crumbs=None, noindex=True)
    return p


# --- Guide: how a transport strike works -------------------------------------------
# Every rule below was read on the official texts on 2026-12-08 (GUIDE_CHECKED):
# law 146/1990 as amended (arts. 2, 8, 12, 13), and the sector rules published
# by the Commissione di garanzia: national agreement of 28/02/2018 for local
# transport (arts. 4, 11, 12), the Ferrovie dello Stato text (points 3.1, 3.5,
# 4.2), the air transport provisional rules (delibera 14/387, arts. 8, 9).
# Recheck them with fasce.py, once a year.

GUIDE_PATH = "/come-funziona-sciopero/"
ABOUT_PATH = "/chi-siamo/"
GUIDE_CHECKED = "2026-12-08"
LAW_URL = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:1990-06-12;146"
CGS_URL = "https://cgsse.it/"
CGS_CALENDAR = "https://cgsse.it/calendario-scioperi"
CGS_RULES = "https://cgsse.it/discipline-settore/regolamentazioni-provvisorie"
CGS_TPL = "https://cgsse.it/sites/default/files/2026-11/Disciplina%20di%20settore%20Trasporto%20pubblico%20locale.pdf"
CGS_FS = "https://cgsse.it/sites/default/files/2025-06/testo%20coordinato%20disciplina%20sciopero%20Ferrovie%20dello%20Stato_2.pdf"
CGS_AIR = "https://cgsse.it/sites/default/files/2020-04/PDF_DisciplineDiSettore_RegolProvv_9.pdf"

# Periods without strikes, as written in each sector's rules.
FRANCHIGIE = [
    ("Natale e Capodanno", "dal 17 dicembre al 7 gennaio", "dal 18 dicembre al 7 gennaio", "dal 18 dicembre al 7 gennaio"),
    ("Pasqua", "le 5 giornate che precedono e seguono la Pasqua", "dal giovedì prima al giovedì dopo Pasqua", "dal giovedì prima al giovedì dopo Pasqua"),
    ("25 aprile e 1° maggio", "nessuna franchigia nazionale", "dal 24 aprile al 2 maggio", "dal 24 aprile al 2 maggio"),
    ("Inizio dell'estate", "dal 27 giugno al 4 luglio", "dal 27 giugno al 4 luglio", "dal 27 giugno al 4 luglio"),
    ("Esodo estivo", "dal 28 luglio al 3 settembre", "dal 27 luglio al 3 settembre", "dal 27 luglio al 5 settembre"),
    ("Ognissanti", "dal 30 ottobre al 5 novembre", "dal 30 ottobre al 5 novembre", "dal 30 ottobre al 5 novembre"),
    ("Elezioni e referendum", "i giorni intorno al voto", "i giorni intorno al voto", "i giorni intorno al voto"),
]


def local_bands(ctx: Ctx) -> str:
    """Bus, metro and tram: the bands of each company, from fasce.py."""
    items = []
    for o in m.OPERATORS:
        f = fasce.BY_OPERATOR.get(o.slug)
        if not f or o.sector != "mezzi":
            continue
        p = f"/sciopero-{o.slug}/"
        name = f'<a href="{p}">{e(o.name)}</a>' if p in ctx.pages else f"<b>{e(o.name)}</b>"
        checked = dt.date.fromisoformat(f.checked)
        items.append(f'<li>{name}: {e(f.bands)} ({e(f.scope)}). <span>Fonte: <a href="{e(f.url)}" rel="nofollow">{e(f.source)}</a>, '
                     f"letta il {checked:%d/%m/%Y}.</span></li>")
    return f'<ul class="guide-list">{"".join(items)}</ul>'


def guide(ctx: Ctx) -> Page:
    checked = dt.date.fromisoformat(GUIDE_CHECKED)
    rows = "".join(f"<tr><th scope=\"row\">{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td><td>{e(d)}</td></tr>" for a, b, c, d in FRANCHIGIE)
    treni = f'<a href="/sciopero-treni/">treni</a>' if "/sciopero-treni/" in ctx.pages else "treni"
    aerei = f'<a href="/sciopero-aerei/">aerei</a>' if "/sciopero-aerei/" in ctx.pages else "aerei"
    fs_list = fasce.BY_OPERATOR["trenitalia"].url
    body = f"""
<p class="lead">In Italia i trasporti sono un servizio pubblico essenziale: chi ci lavora può scioperare, ma con regole precise.
Le fissa la <a href="{LAW_URL}">legge 146 del 1990</a> (cambiata nel 2000 dalla legge 83), insieme alle regole di ogni settore
approvate dalla <a href="{CGS_URL}">Commissione di garanzia</a>. Ecco le regole principali, con il link ai testi.</p>
{app_line()}
<h2>Il preavviso: almeno 10 giorni</h2>
<p>Chi proclama uno sciopero deve annunciarlo per iscritto almeno 10 giorni prima, con la data, la durata, le modalità e i motivi
(legge 146/1990, articolo 2, commi 1 e 5). Le regole di settore possono chiedere di più: nel trasporto aereo il preavviso minimo è di 12 giorni.</p>
<p>Uno sciopero non si può nemmeno annunciare troppo presto: al massimo 45 giorni prima per bus, metro e tram, 60 giorni prima per gli aerei.</p>
<p>Almeno 5 giorni prima dello sciopero l'azienda deve dire ai passeggeri quali servizi funzioneranno e quando riparte il servizio
(articolo 2, comma 6). Per questo l'avviso dell'azienda è la fonte più precisa sugli orari.</p>
<p>Il preavviso non serve in due casi soltanto: gli scioperi in difesa dell'ordine costituzionale e quelli di protesta per fatti gravi
che mettono in pericolo la sicurezza dei lavoratori (articolo 2, comma 7).</p>
<h2>Le fasce di garanzia</h2>
<p>Durante uno sciopero alcune ore restano coperte: sono le fasce di garanzia. In quelle ore il servizio deve funzionare come in un giorno normale.
Fuori dalle fasce può fermarsi in tutto o in parte: dipende da quante persone scioperano.</p>
<h3>Treni</h3>
<p>Per i treni del Gruppo Ferrovie dello Stato: dalle 6 alle 9 e dalle 18 alle 21 nei giorni feriali, dalle 7 alle 10 e dalle 18 alle 21 nei festivi.
Circolano anche alcuni Intercity e treni ad alta velocità sulle linee principali, garantiti fino all'arrivo: Trenitalia ne pubblica
<a href="{e(fs_list)}" rel="nofollow">l'elenco sul suo sito</a>. Per Trenord, Italo e le altre imprese ferroviarie
fa fede l'avviso di sciopero dell'azienda. Vedi la pagina {treni}.</p>
<h3>Aerei</h3>
<p>Sono garantiti i voli in partenza e in arrivo dalle 7 alle 10 e dalle 18 alle 21, in tutti gli aeroporti. Vedi la pagina {aerei}.</p>
<h3>Bus, metro e tram</h3>
<p>L'accordo nazionale chiede il servizio completo in due fasce, per un totale di 6 ore, nelle ore in cui viaggiano più persone.
Gli orari precisi li decide ogni azienda con i sindacati, quindi cambiano da città a città. Quelli che abbiamo trovato su una pagina ufficiale:</p>
{local_bands(ctx)}
<h2>Quando non si può scioperare: le franchigie</h2>
<p>Nei periodi di traffico più intenso gli scioperi dei trasporti sono vietati. Le date cambiano un po' da un settore all'altro:</p>
<div class="tbl"><table><thead><tr><th>Periodo</th><th>Bus, metro e tram</th><th>Treni</th><th>Aerei</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="meta">Per le elezioni il numero di giorni cambia secondo il tipo di voto e il settore: i dettagli sono nei testi della Commissione, linkati in fondo.</p>
<h2>Durata e intervallo tra due scioperi</h2>
<p>Per bus, metro e tram il primo sciopero di una vertenza dura al massimo 4 ore; i successivi al massimo una giornata di lavoro.
Tra due scioperi che toccano la stessa zona devono passare almeno 10 giorni, chiunque li abbia proclamati. Anche treni e aerei hanno
intervalli minimi, fissati dalle loro regole di settore. Lo scopo è evitare che lo stesso servizio si fermi troppe volte di seguito.</p>
<h2>La Commissione di garanzia</h2>
<p>È un'autorità indipendente di 9 esperti, nominati dal Presidente della Repubblica su indicazione dei Presidenti di Camera e Senato
(articolo 12). Controlla che ogni sciopero rispetti le regole. Se trova un errore (preavviso troppo corto, durata eccessiva, franchigia,
intervallo non rispettato) lo segnala subito a chi ha proclamato lo sciopero e può chiedere di spostarlo (articolo 13). Pubblica anche
un <a href="{CGS_CALENDAR}">calendario degli scioperi</a>.</p>
<h2>Revoche, rinvii e precettazione</h2>
<p>Uno sciopero può essere revocato, per esempio quando si trova un accordo. La legge però considera «forma sleale di azione sindacale»
la revoca decisa da soli dopo che i passeggeri sono già stati informati, salvo che ci sia un accordo tra le parti o una richiesta
della Commissione o dell'autorità (articolo 2, comma 6).</p>
<p>Se uno sciopero rischia di causare un danno grave e imminente ai diritti delle persone, può arrivare un'ordinanza, chiamata di solito
precettazione (articolo 8). La firma il Presidente del Consiglio o un ministro delegato per gli scioperi nazionali o di più regioni,
il prefetto negli altri casi. L'ordinanza può rinviare lo sciopero, ridurne la durata o imporre un servizio minimo, e va adottata
almeno 48 ore prima, salvo urgenza.</p>
<p>Su questo sito uno sciopero revocato o rinviato resta visibile con la scritta «Revocato» o «Differito», secondo la nota del Ministero.
«Tolto dall'elenco» vuol dire che è sparito dall'elenco prima della data senza una nota: di solito è stato revocato.
Come leggiamo questi dati: <a href="/dati/">Dati aperti</a>.</p>
<h2>Da dove viene l'elenco ufficiale</h2>
<p>Chi proclama uno sciopero lo comunica all'azienda e all'autorità competente, che lo trasmette alla Commissione di garanzia (articolo 2, comma 1).
Il Ministero delle Infrastrutture e dei Trasporti raccoglie gli scioperi dei trasporti e li pubblica nel suo elenco,
<a href="{MIT_LIST}">scioperi.mit.gov.it</a>. Questo sito legge quell'elenco ogni ora: vedi <a href="{ABOUT_PATH}">Chi siamo</a>.</p>
<h2>Fonti</h2>
<ul class="guide-list">
<li><a href="{LAW_URL}">Legge 12 giugno 1990, n. 146</a>, testo aggiornato (Normattiva).</li>
<li>Commissione di garanzia, <a href="{CGS_TPL}">disciplina del trasporto pubblico locale</a> (accordo nazionale del 28 febbraio 2018 e regolamentazioni provvisorie).</li>
<li>Commissione di garanzia, <a href="{CGS_FS}">disciplina dello sciopero nel Gruppo Ferrovie dello Stato</a> (testo coordinato).</li>
<li>Commissione di garanzia, <a href="{CGS_AIR}">regolamentazione provvisoria del trasporto aereo</a> (delibera n. 14/387 del 13 ottobre 2014).</li>
<li>Tutte le regole di settore: <a href="{CGS_RULES}">cgsse.it, discipline di settore</a>.</li>
</ul>
<p class="meta">Testi letti il {checked:%d/%m/%Y}. Questa pagina riassume le regole generali: per uno sciopero preciso fa fede l'avviso dell'azienda di trasporto.</p>
"""
    return page(ctx, GUIDE_PATH, "guida",
                title="Come funziona uno sciopero dei trasporti: preavviso, fasce di garanzia, franchigie",
                description="Preavviso di 10 giorni, fasce di garanzia di treni, aerei, bus e metro, periodi senza scioperi, revoche e precettazione: le regole della legge 146/1990, con le fonti.",
                h1="Come funziona uno sciopero dei trasporti in Italia", body=body,
                crumbs=[("Scioperi", "/"), ("Come funziona uno sciopero", GUIDE_PATH)])


def about(ctx: Ctx, n: int) -> Page:
    body = f"""
<p class="lead">Questo sito risponde a una domanda semplice: c'è sciopero oggi? Mostra gli scioperi dei trasporti in Italia
dall'elenco ufficiale del Ministero, per città, per azienda e per data, e tiene lo storico di quelli passati.</p>
<h2>Chi pubblica il sito</h2>
<p>Il sito è pubblicato da Sillapps, il nome commerciale di Maxime Silla Pellicer, imprenditore individuale in Francia, che sviluppa app e siti
di servizio.</p>
{app_line()}
<p>Il sito è indipendente: non è del Ministero né di un'azienda di trasporto. Mostra annunci pubblicitari
(vedi <a href="/privacy/">Privacy e cookie</a>).</p>
<p>Contatto: <a href="mailto:contact@sillapps.com">contact@sillapps.com</a>. Note legali: <a href="/note-legali/">di questo sito</a>
e <a href="https://sillapps.com/legal.html">di Sillapps</a>.</p>
<h2>Da dove vengono i dati</h2>
<p>Tutti gli scioperi vengono dall'elenco pubblico del Ministero delle Infrastrutture e dei Trasporti (<a href="{MIT_LIST}">scioperi.mit.gov.it</a>),
pubblicato con <a href="{LICENCE_URL}">licenza Creative Commons Attribuzione 3.0 Italia</a> (<a href="{MIT_NOTES}">note legali del MIT</a>).
Non aggiungiamo scioperi presi da giornali o social.</p>
<p>Le fasce di garanzia vengono solo da pagine ufficiali delle aziende o delle autorità: ognuna è mostrata con il link e la data in cui l'abbiamo letta.
Le regole generali (preavviso, franchigie, revoche) sono spiegate in <a href="{GUIDE_PATH}">Come funziona uno sciopero</a>, con i testi di legge.</p>
<h2>Ogni quanto si aggiorna</h2>
<p>Ogni ora. Un programma legge l'elenco del Ministero e la colonna delle note (revoche, rinvii), aggiorna l'archivio e rigenera tutte le pagine.
In alto in ogni pagina c'è la data dell'elenco e l'ora della lettura. Se l'elenco non si riesce a leggere per più di 6 ore, le pagine lo dicono.</p>
<h2>Come sono fatte le pagine</h2>
<p>Il Ministero toglie uno sciopero dall'elenco quando la sua giornata è passata. Per questo il sito tiene un archivio proprio:
{n} scioperi dal {ARCHIVE_START:%d/%m/%Y}, scaricabili in CSV nella pagina <a href="/dati/">Dati aperti</a>.</p>
<p>Ogni sciopero è collegato a un settore, ai luoghi e alle aziende citate nel testo del Ministero. Una pagina per città o per azienda esiste solo
quando ci sono abbastanza scioperi (per una città almeno {CITY_MIN} scioperi locali in 12 mesi): niente pagine vuote.
I numeri dello storico di ogni città e azienda vengono da questo archivio e coprono gli ultimi 12 mesi
(finché l'archivio è più corto, partono dal {ARCHIVE_START:%d/%m/%Y}).</p>
<p>«Confermato» vuol dire che lo sciopero era ancora nell'elenco il giorno previsto, senza nota di revoca: non dice quante persone hanno scioperato.</p>
<h2>Segnala un errore</h2>
<p>Hai visto un orario sbagliato, uno sciopero che manca o una fascia di garanzia cambiata? Scrivi a
<a href="mailto:contact@sillapps.com?subject=Errore%20su%20scioperi.sillapps.com">contact@sillapps.com</a> con il link della pagina.
Se l'errore è nostro correggiamo il programma, così non si ripete sulle altre pagine.</p>
"""
    return page(ctx, ABOUT_PATH, "legale", title="Chi siamo: chi pubblica Scioperi in Italia e da dove vengono i dati",
                description="Scioperi in Italia è pubblicato da Sillapps. Dati dall'elenco ufficiale del Ministero, aggiornati ogni ora, con archivio aperto e contatto per segnalare errori.",
                h1="Chi siamo", body=body, crumbs=[("Scioperi", "/"), ("Chi siamo", ABOUT_PATH)])
