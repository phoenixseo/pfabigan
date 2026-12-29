# pfabigan.de

Familienseite der Familie Pfabigan aus Lübeck – gebaut mit Astro und Tailwind CSS 4.

- `/` – Startseite „Familie Pfabigan aus Lübeck“
- `/frank/` – öffentliches Profil von Frank Pfabigan (JSON-LD `Person` mit `sameAs`)
- `/stammbaum/` – Ahnentafel (4 Generationen), **datenschutzfreundlich** aufbereitet

## Datenschutz im Stammbaum

`scripts/genealogy.py` liest den Gramps-Export (Ordner `original/` – **nicht im Repo**, ist git-ignoriert)
und schreibt `src/data/stammbaum.json`:

- öffentlich: Personen mit Sterbedatum, mit Geburtsjahr ≤ 1915 oder ab Generation 2 (Großeltern und älter)
- Frank selbst: Name ja, Geburtsdatum nein
- freigegebene Lebende (`NAME_ONLY` in `scripts/genealogy.py`): nur Name, keine Lebensdaten (aktuell Mutter und Schwester)
- alle übrigen: `privat` (Name, Daten, Orte werden nicht ausgegeben)
- Adressen, Telefonnummern, Quellen, Notizen: werden nie übernommen

Neu erzeugen (braucht `beautifulsoup4`, `lxml`):

```bash
python3 scripts/genealogy.py
```

## Bauen

```bash
npm install
npm run build     # dist/
npm run dev       # lokal
```

## Deployment

Push auf `main` → GitHub Action `.github/workflows/deploy.yml` baut (Node 22) und synchronisiert `dist/`
per rsync nach `/home/u206548916/domains/pfabigan.de/public_html/` (Hostinger).
`/genealogy/` leitet per Redirect in `astro.config.mjs` auf `/stammbaum/` um.

Inhalt © Familie Pfabigan – keine Lizenz vergeben.
