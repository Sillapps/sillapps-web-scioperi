# scioperi.sillapps.com

Site statique en italien sur les grèves des transports en Italie : aujourd'hui, demain, les 14 prochains jours, puis une page par ville, par entreprise, par secteur, par date de grève et par mois. Il répond d'abord à « c'è sciopero oggi ? », tout en haut de la page, sur mobile.

Généré par `build.py` (Python 3.9+, bibliothèque standard seulement) dans `_site/`, publié par GitHub Pages toutes les heures. Annonces Google AdSense avec le message de consentement de Google.

## Sources et licences

- **Liste officielle des grèves** du Ministero delle Infrastrutture e dei Trasporti (MIT, Osservatorio sui conflitti sindacali) : flux RSS `https://scioperi.mit.gov.it/mit2/public/scioperi/rss` (les grèves) et page `https://scioperi.mit.gov.it/mit2/public/scioperi` (la colonne « Note » : révocations, reports, exclusions, absente du RSS).
  - Le site du MIT ne répond que depuis l'Italie. Le build passe par le relais Cloudflare `scioperi-relay` (compte sillapps.pro, placement Milan) : `https://scioperi-relay.sillapps-pro.workers.dev/rss` et `/list`, puis essaie le MIT en direct.
  - Licence : CC BY 3.0 IT ([note legali del MIT](https://www.mit.gov.it/note-legali)). Attribution en pied de chaque page : « Fonte: Ministero delle Infrastrutture e dei Trasporti (scioperi.mit.gov.it), licenza CC BY 3.0 IT. … Aggiornato il … ».
  - Parsing repris de `sillapps.github.io/scioperi/build_oggi.py` et de l'app Scioperi Oggi (`sillapps-strike-it/lib/src/strikes/domain`) : règles de révocation, grèves virtuelles, grèves générales qui excluent les transports, régions et provinces, entreprises.
- **Plages garanties (fasce di garanzia)** : seulement celles lues sur une page officielle, affichées avec le lien et la date de lecture (`scioperi/fasce.py`). Transports locaux : pages des entreprises lues le 29/09/2026 pour l'app (ATM, ATAC, GTT, ANM, AMT Genova, Tper, ACTV, AMTS, Autolinee Toscane, AMTAB, Cotral, EAV, SASA, Trentino Trasporti). Trains : page Trenitalia et avis Trenord, lus le 30/11/2026. Avions : page ENAC, lue le 30/11/2026. Ailleurs, la page renvoie vers l'avis de l'entreprise. À relire une fois par an (prochaine fois : septembre 2027).

## Fréquence

Workflow `.github/workflows/build.yml` : toutes les heures (minute 7) et à la main. Dépôt public, donc minutes gratuites. Environ 1 minute par run.

À chaque run : lecture de la liste, mise à jour de l'archive `data/`, génération de `_site/`, commit des seuls fichiers de `data/` s'ils ont changé, déploiement Pages.

## Données conservées (`data/`)

Le MIT retire une grève de sa liste une fois sa journée passée : l'archive est la seule mémoire du passé.

- `data/scioperi/AAAA-MM.json` : une grève par ligne (mois de la date de début), avec son issue : `in_programma`, `confermato` (encore dans la liste le jour J, sans note de révocation ; ne dit rien du taux de grévistes), `revocato` ou `differito` (d'après la colonne « Note »), `tolto` (disparue de la liste avant la date sans note, en pratique révoquée).
- `data/state.json` : dernière lecture réussie de la liste (réécrite au plus toutes les 6 h si rien d'autre ne change) et date de la liste.
- `data/pages.json` : empreinte du contenu de chaque page et date de sa dernière vraie modification, pour le `lastmod` exact du sitemap (l'heure de mise à jour affichée en pied de page est exclue de l'empreinte).

Quelques dizaines de Ko par mois : le dépôt grossit de moins de 1 Mo par an.

**Point de départ de l'archive : 27/09/2026.** `tools/bootstrap_history.py` (lancé une fois) a repris les grèves déjà vues par Sillapps : les flux MIT enregistrés comme fixtures par l'app (27 et 29/09) et chaque version horaire de la page sillapps.com/scioperi/ (historique git de sillapps.github.io, sections « Oggi » et « Domani »). Limites de cette reprise : les grèves retirées de la liste avant leur date entre le 27/09 et le 30/11 n'y sont pas, et les journées du 25 au 27/10/2026 manquent (le relais n'existait pas encore). Les 12 mois d'historique se rempliront donc jusqu'en septembre 2027.

## Pages et seuils (jamais de page creuse)

Les seuils sont des constantes en tête de `scioperi/pages.py`.

| Type | URL | Existe si |
|---|---|---|
| Accueil | `/` | toujours : aujourd'hui, demain, 14 jours, puis dates suivantes |
| Ville | `/sciopero-milano/` | au moins `CITY_MIN` = 3 grèves propres à la ville (locales ou régionales, transport de personnes ou grève générale) sur 12 mois glissants + annoncées. Les grèves nationales y sont listées à part, sur 30 jours seulement, pour que le contenu local domine. |
| Entreprise | `/sciopero-atm-milano/` | au moins 2 grèves de son personnel ; 1 suffit pour une entreprise ferroviaire ou une entreprise dont on publie les fasce, si les grèves générales de son secteur portent le total à `TOPIC_MIN` = 3 |
| Secteur | `/sciopero-treni/` | au moins 2 grèves du secteur, ou 1 + grèves générales qui le citent, total 3 |
| Date | `/sciopero-4-dicembre-2026/` | une grève nationale d'un secteur voyageurs (quelle que soit son issue) ou au moins `DAY_MIN` = 3 grèves ce jour-là. Reste en ligne après la date comme archive. |
| Mois | `/scioperi-dicembre-2026/` | au moins `MONTH_MIN` = 3 grèves, à partir d'octobre 2026 (premier mois complet de l'archive) |
| Index | `/citta/`, `/aziende/`, `/archivio/` | toujours |
| Autres | `/come-funziona-sciopero/` (guide : préavis, fasce, franchigies, révocations, précettation, avec les textes officiels), `/chi-siamo/` (éditeur, source, fréquence, signaler une erreur), `/note-legali/`, `/privacy/`, `/dati/` (CSV de l'archive), `/404.html` | toujours |

Pages ville et entreprise : la section « Storico » commence par quelques phrases calculées sur l'archive (`city_history`, `operator_history` dans `pages.py`) : nombre de grèves sur 12 mois glissants (ou depuis le 27/09/2026 tant que l'archive est plus courte), révoquées, mois le plus chargé, répartition par secteur ou par ville, dernière grève confirmée, grèves nationales ou générales de la même période.

La page `/come-funziona-sciopero/` résume la loi 146/1990 et les règles de secteur de la Commission de garantie (TPL, Ferrovie dello Stato, aérien), lues le 08/12/2026 (`GUIDE_CHECKED` dans `static_pages.py`) ; les fasce des entreprises viennent de `fasce.py`. À relire avec les fasce, une fois par an.

Calendriers `.ics` : `/calendario/<ville>.ics` (grèves locales et nationales) et `/calendario/<secteur>.ics`, pour chaque page ville et secteur.

Une ville passe sous le seuil : sa page disparaît du site et du sitemap au build suivant (le 404 renvoie vers l'accueil). Aujourd'hui Torino, Firenze, Venezia, Palermo, Catania, etc. n'ont pas encore assez de grèves locales dans l'archive ; elles apparaîtront seules.

## Lancer

```bash
python3 build.py                       # lit la liste, met à jour data/, écrit _site/
python3 build.py --offline             # reconstruit depuis l'archive seule
python3 build.py --rss f.xml --list f.html --now 2026-11-30T12:00   # sources locales
python3 -m unittest                    # tests
python3 -m http.server 8781 --bind 127.0.0.1 -d _site   # aperçu
```

Les tests couvrent le parsing (échantillon réel du 30/11/2026 dans `tests/fixtures/`), l'archive (révoquée, retirée, confirmée), les heures par secteur, les lieux et entreprises, les seuils, l'absence de tirets cadratins et demi-cadratins dans tout le généré, l'attribution sur chaque page, le sitemap, les liens internes, les budgets (HTML < 80 Ko, CSS < 20 Ko, aucune ressource externe sauf le script AdSense), `ads.txt`, les emplacements d'annonces et le bouton « Gestisci i cookie ».

## Si une source tombe

- Liste illisible (relais et MIT en panne, page tronquée, flux vide alors que des grèves étaient annoncées) : l'archive n'est pas touchée, le site est reconstruit à partir d'elle.
- Après 6 h sans lecture : chaque page affiche depuis quand la liste n'a pas été lue.
- Après 26 h : « Nessuno sciopero in elenco » est remplacé par « Elenco non aggiornato : controlla sul sito del Ministero ».
- Après 48 h : le workflow publie quand même ces pages, puis échoue (e-mail de GitHub).
- Une page publiée et non reconstruite le lendemain s'auto-signale en JavaScript (« Questa pagina è di … »).

## Publicité (AdSense, actif depuis le 30/11/2026)

- Éditeur `ca-pub-9295141541441834`, bloc d'annonces responsive `9361932696`. Tout est dans `scioperi/render.py` (`ADS_ENABLED`, `ADS_HEAD`, `ADS_SLOT_CODE`, `ADS_TXT`) : `ADS_ENABLED = False` retire le script, vide les emplacements et supprime `ads.txt`.
- Le script `adsbygoogle.js` est chargé une fois dans le `<head>` de chaque page. C'est la seule ressource tierce du site (les tests refusent toute autre).
- Emplacements : 2 au plus par page, mention « Pubblicità » au-dessus, hauteur réservée de 280 px (pas de décalage), écart de 44 px. Jamais juste après les liens vers l'app ni collés à une liste de liens : accueil et pages date et mois 1 emplacement (après la liste des grèves) ; ville, entreprise et secteur 2 (après la liste des grèves, puis après l'historique).
- `/ads.txt` : `google.com, pub-9295141541441834, DIRECT, f08c47fec0942fa0`.
- Consentement : message RGPD certifié de Google, configuré dans AdSense et chargé par le même script. Pas de bandeau maison. Le bouton « Gestisci i cookie » du pied de page rouvre le choix (`googlefc.showRevocationMessage`).
- `/privacy/` explique AdSense, les cookies de Google et de ses partenaires, la base légale (consentement, art. 6.1.a RGPD), le retrait du choix et le lien https://policies.google.com/technologies/partner-sites.

## Maintenance mensuelle (10 minutes)

1. Onglet Actions : les runs de la dernière semaine sont verts. Un run rouge = liste illisible depuis plus de 48 h : tester le relais (`curl -s https://scioperi-relay.sillapps-pro.workers.dev/rss | head`).
2. `data/state.json` : `last_ok` date de moins de 6 h.
3. Ouvrir l'accueil et une page date : la réponse du jour est juste (comparer avec scioperi.mit.gov.it depuis un VPN italien ou l'app).
4. `git log --oneline -- data/scioperi | head` : l'archive grossit.
5. Search Console : pages exclues ou en erreur, requêtes « sciopero … » qui montent.
6. Une fois par an : relire les fasce de `scioperi/fasce.py` (liens encore valides, horaires inchangés).

## Mise en ligne (session principale, pas faite ici)

- Créer le dépôt public `Sillapps/sillapps-web-scioperi`, pousser `main`.
- Settings > Pages : source « GitHub Actions » ; domaine personnalisé `scioperi.sillapps.com` (`_site/CNAME` est déjà écrit), HTTPS forcé.
- DNS Cloudflare : `CNAME scioperi → sillapps.github.io`, non proxifié.
- Search Console : ajouter la propriété, soumettre `https://scioperi.sillapps.com/sitemap.xml`.
- À trancher : la page `sillapps.com/scioperi/` (dépôt sillapps.github.io) vise aussi « sciopero oggi ». Deux pages Sillapps se concurrencent sur la même requête ; un lien de l'une vers l'autre, ou une canonical, évite de diviser les signaux.

## Structure

```
build.py                 lecture, archive, génération
scioperi/mit.py          lecture et parsing de la liste MIT (relais, RSS, tableau des notes)
scioperi/store.py        archive mensuelle, issues des grèves
scioperi/model.py        secteurs, lieux, entreprises, heures (texte « Modalità »)
scioperi/fasce.py        plages garanties avec leur source
scioperi/pages.py        pages et seuils
scioperi/render.py       gabarit, composants, emplacement unique de la publicité
scioperi/static_pages.py mentions légales, confidentialité, données ouvertes, 404
scioperi/feeds.py        .ics, CSV, sitemap, robots
assets/                  style.css, police Fira Sans Condensed 700 (OFL, licence à côté), favicon, image de partage
tools/                   reprise de l'historique (une fois), source SVG de l'image de partage
tests/                   python3 -m unittest
```
