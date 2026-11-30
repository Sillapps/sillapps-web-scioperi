"""Legal notice, privacy policy, open data page, 404."""

from __future__ import annotations

from .pages import ARCHIVE_START, Ctx, Page, page, updated_line
from .render import LICENCE_URL, MIT_LIST, MIT_NOTES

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
