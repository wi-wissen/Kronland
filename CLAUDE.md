# Kronland – Hinweise für Claude

Aufbau-Strategiespiel im Browser nach dem Gameplay-Vorbild „Die Siedler – Das Erbe der Könige“ (Siedler 5).
Desktop und Handy, Einzelspieler gegen Computergegner, Multiplayer (Lockstep) vorbereitet, aber nicht gebaut.

## Stack
- Reines JavaScript mit JSDoc – **kein TypeScript**.
- Vite, Vue 3 **Options API** (keine Composition API), Three.js, Vitest, Playwright.
- Einstieg: README.md, docs/ARCHITEKTUR.md (Aufbau, Steuerung), docs/SPIELREGELN.md (Mechaniken), docs/MODELLE.md + docs/STIL.md (Figuren), docs/TESTS.md (Tests, CI).

## Befehle
```bash
npm run dev                 # Entwicklungsserver
npm test                    # Vitest (Simulation, Render-Logik)
npm run build               # Produktionsbuild
E2E_PORT=4310 npx playwright test e2e/<spec>.js   # E2E, Desktop + Handy (Pixel 7)
node scripts/ai-match.js 1 60 hard easy           # KI gegen KI
node scripts/campaign-matrix.js                   # alle Missionen auf mehreren Seeds
node scripts/asset-gen/model.mjs all <id>         # Figur per Meshy (siehe docs/MODELLE.md, docs/STIL.md)
node scripts/asset-gen/gamemesh/run.mjs <Modell>   # Spielmodell der Figur aus dem Nahmodell (Blender, xatlas; docs/MODELLE.md)
node scripts/asset-gen/lodbake/lodbake.mjs <name>  # Gebäude-/Baumstufen neu aufbauen und backen (docs/MODELLE.md)
node scripts/asset-gen/weapons.mjs [Modell]         # Waffen fest an die Hand binden (Risse beim Jubeln/Angriff; docs/MODELLE.md)
node scripts/asset-gen/pole.mjs <Modell>            # Speer durch runde Stange ersetzen, danach hold.mjs (docs/MODELLE.md)
node scripts/asset-gen/music.mjs gen|rate|process  # Musik per Lyria 3 (siehe docs/AUDIO.md#musik-lyria-3)
node scripts/asset-gen/sfx-cc0.mjs                # CC0-Effekte (Kenney, Freesound) schneiden (docs/AUDIO.md)
node scripts/load-report.mjs [szenario]           # geladene Datenmengen messen (nach npm run build, docs/PERFORMANCE.md)
node scripts/look/settlement.mjs <ordner> 4 30     # Vergleichssiedlung bauen; Bilder und Kosten: scripts/look/shots.mjs (docs/PERFORMANCE.md#vergleichsbilder)
node scripts/assets-src.mjs status|fetch|pack      # Rohdateien in assets-src/ (nur lokal, nicht in Git, docs/ROHDATEIEN.md)
```
In der Cloud-Umgebung nimmt Node-`fetch` den Proxy (und damit die injizierten API-Schlüssel für OpenRouter/Meshy) nur mit `NODE_USE_ENV_PROXY=1`; `curl` geht direkt.
E2E läuft headless über SwiftShader (Software-WebGL) und ist langsam (passt die Playwright-Version nicht zum vorinstallierten Browser: `PW_CHROMIUM=/opt/pw-browsers/chromium`): großzügige Timeouts, nur betroffene Specs laufen lassen, eigenen Port wählen, wenn mehrere Sitzungen parallel testen.

## Feste Regeln
- **Simulation (`src/sim`) ist deterministisch**: nur Ganzzahlen (Milli-Kacheln, `isqrt`), seeded RNG (`src/sim/rng.js`), kein `Math.random`, kein `Date`, fester 100-ms-Tick. Einzige Eingabe sind Befehle. Darstellung und UI lesen den Zustand nur, sie ändern ihn nie direkt. Neuer Sim-Zustand gehört in `src/sim/serialize.js` und in den State-Hash. Gilt auch für `src/ai` und `src/script`: nur exakt gerundete Rechenarten (kein `Math.hypot/pow/sin/…`, Abstände als Quadrat), Zahlen aus Python nur über `toInt`/`toTicks` (`tests/sim/rules.test.js`).
- Balance-Werte in `src/sim/data/` (BALANCE, Gebäude, Einheiten …), nicht im Code verstreut – das Wiki liest sie von dort.
- **Alle Texte zweisprachig** über `src/i18n` (de.js, en.js, `t()`); Ablehnungsgründe der Sim sind Codes `err.*`.
- **Handy mitdenken**: Touch, kein Hover, kleine Bildschirme.
- Spieldateien in `public/` immer über `siteUrl()`/`assetUrl()` (`src/paths.js`) adressieren – nur so greift der Inhalts-Hash im Build. Rohdateien der Asset-Pipeline liegen in `assets-src/` **außerhalb von Git** (`.gitignore`), nur lokal beim Maintainer; nichts in Spiel, Tests oder Build darf davon abhängen, Pipeline-Skripte brechen ohne den Ordner mit Hinweis ab (docs/ROHDATEIEN.md).
- **Nur freie (CC0) oder selbst generierte Assets** (eigene Bildgenerierung, Meshy), Herkunft in CREDITS.md; keine gekauften Asset-Pakete. Keine Namen, Texte oder Grafiken aus Siedler – Mechaniken nachbauen ja, Benennung eigen.
- **Sprache:** Code, Bezeichner, Kommentare, Dateinamen, Commit-Nachrichten sowie Titel und Beschreibung von Pull Requests auf **Englisch**. Markdown-Doku (README, docs/, CLAUDE.md) und Spielertexte (Werte in `src/i18n/de.js`, Anzeigenamen in `src/sim/data/`, Handbuch, Blog) bleiben **Deutsch** (Spielertexte zusätzlich englisch in `en.js`). Kompakt schreiben. Neue Funktionen in README/docs nachtragen.
- Neue Logik bekommt Vitest-Tests, sichtbare Funktionen eine Playwright-Spec. Vor dem PR: `npm test` grün, `npm run build` ok, betroffene E2E-Tests grün.
- **Gezielt testen, E2E sparsam:** Während der Arbeit nur die Vitest-Ordner der Änderung (`npx vitest run tests/audio`), `npm test` komplett einmal vor dem PR. E2E nur, wenn sich Sichtbares geändert hat, und dann nur die betroffenen Tests per Zeile (`e2e/hud.spec.js:223`), Handy-Projekt (`--project=mobile`) nur bei Handy-Layout, `--workers=1` und nie parallel zu anderen schweren Läufen (sonst SwiftShader-Timeouts, die wie Fehler aussehen). Logikfehler erst mit Vitest oder einem Node-Skript gegen die Sim eingrenzen, nicht per Browser. CI (`.github/workflows/ci.yml`, Aufbau in docs/TESTS.md): Vitest und Build bei jedem Push auf einen PR, die volle E2E-Suite erst, wenn der PR kein Entwurf mehr ist (oder per „Run workflow“) – in parallelen Shards (leicht/schwer, `E2E_GROUP`), Ergebnis abwarten, bevor gemergt wird. Kleine Fixes, deren betroffene Specs lokal grün liefen, bekommen das Label `skip-e2e` (Regeln in docs/TESTS.md#wann-die-browser-tests-laufen); reine Doku- oder Vitest-Änderungen überspringen E2E von selbst.

## Arbeitsweise
- Eigener Branch je Aufgabe, Pull Request gegen `main`. Vor dem PR `main` hineinmergen.
- PRs werden per **Squash** in `main` übernommen: ein Commit je PR, der englische PR-Titel ist die Commit-Nachricht.
- Fehlende Punkte selbst erkennen und mit umsetzen; nicht unfertig aufhören.
- Ergebnisse mit Screenshots (Desktop 1440×900 und Handy) belegen.
- Veröffentlichung: jeder Push auf `main` geht per GitHub Pages nach https://kronland.wi7.net/ (docs/WEBSITE.md).
- **Entscheidungen verständlich vorlegen:** Der Projektinhaber liest ohne Kenntnis von Code und Gedankengang. Jede
  Frage so stellen, dass klar ist, was entschieden werden soll: was der Spieler davon merkt, ein Beispiel aus dem Spiel,
  was ohne die Änderung passiert, Aufwand. Fachwörter und interne Kürzel (E1, K1, Funktionsnamen) nicht ohne Erklärung.
  Zahlen mit Einheit und Abgrenzung („347 gesprochene Sätze, davon 31 Bedienhinweise“), nicht „~340 Zeilen“.
- **Längere Markdown-Dokumente** (Konzepte, Drehbücher, Berichte) zum Lesen zusätzlich als Artefakt bereitstellen;
  die Datei im Repo allein reicht nicht.
- **Eigene Annahmen offenlegen:** Regeln und Vorgaben, die nicht vom Projektinhaber oder aus dem Repo stammen (z. B.
  Längengrenzen für Texte), vor der Verwendung als eigene Annahme kennzeichnen und bestätigen lassen; nie still an
  Agenten weitergeben.
