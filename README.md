# Kalendarz dostępności – Domki w Dolinie Śmigiel

- `site/index.html` – cały widget (vanilla JS, ~12 KB, bez bibliotek). Parametry URL: `cabin=wyspa|stajnia|dom-w-lesie` (brak = przełącznik wszystkich), `lang=pl|de`, `id` (do auto-wysokości iframe).
- `site/data/busy.json` – zajęte noce per domek: `[od, do)` (do = dzień wyjazdu, jak DTEND w iCal). Dzień wyjazdu jest wolny na przyjazd.
- `scripts/sync_ical.py` – pobiera iCal (Airbnb, Alohacamp, Slowhop, DogInclusive), scala, zapisuje busy.json. Adresy tylko ze zmiennych środowiskowych/sekretów. Gdy feed padnie: zostają poprzednie dane (nigdy "fałszywie wolne").
- `.github/workflows/sync.yml` – co 2 h sync + deploy na GitHub Pages.
- Sekrety repo: `ICAL_WYSPA`, `ICAL_STAJNIA`, `ICAL_DOM_W_LESIE` (po jednym URL w linii; wszystkie feedy danego domku).
- `EMBED_SNIPPETS.html` – kod do Webadora.
- `ical_urls_PRIVATE.txt` – tajne, NIE do repo (jest w .gitignore).
