# Laden, Caching und Datenmengen

Wie das Spiel seine Dateien ausliefert, damit nichts zweimal geladen wird, und wie viele Daten ein Spiel
wirklich braucht. Messwerkzeug: `scripts/load-report.mjs`. Rohdateien der Pipeline: [ROHDATEIEN.md](ROHDATEIEN.md).

## Grundsatz

1. **Nur laden, was gebraucht wird.** Beim Start nur die Gebäude der ersten Stufe, die Leibeigenen, Bäume und
   Texturen der Grafikstufe; alle übrigen Gebäude, Berufe, Truppen, Winterbäume und Musikstücke erst, wenn sie
   auftauchen (`src/render/assets.js`, `src/render/characters.js`, `src/audio/`).
2. **Jede Datei hat einen Inhalts-Hash im Namen.** Gleicher Name = gleicher Inhalt. Darum darf alles für immer
   gecacht werden; eine geänderte Datei bekommt einen neuen Namen und wird als einzige neu geladen.
3. **Service-Worker (PWA) hält alles vor.** Beim zweiten Besuch lädt das Spiel nichts mehr aus dem Netz und
   startet auch offline.

## Inhalts-Hash im Build

Vite hasht seine eigenen Bundles (`assets/play-BySqDWCD.js`), kopiert `public/` aber unverändert. Das Plugin
`scripts/vite-hashed-assets.js` übernimmt das Kopieren im Build:

```
public/models/buildings/castle.lod1.glb  →  dist/models/buildings/castle.lod1.6792949877.glb
public/audio/manifest.json              →  dist/audio/manifest.4b1c…….json
```

- Gehasht werden alle Spiel- und Websitedateien unter `models/`, `textures/`, `audio/`, `icons/`, `portraits/`,
  `art/`, `site/` (Endungen glb, json, webp, png, jpg, mp3, mp4 …). Wurzeldateien (Favicon, App-Symbole fürs
  Manifest) und Lizenztexte bleiben ungehasht. Stimmen-Rohaufnahmen (`*.wav`, `*.src.mp3`) werden nicht ausgeliefert.
- Die Zuordnung logischer Pfad → gehashter Pfad (~850 Einträge, ~15 KB gepackt) landet als `__KRONLAND_ASSETS__`
  im Spielcode. `src/paths.js` löst damit auf:
  - `siteUrl('models/characters/manifest.json')` – Adresse einer Datei relativ zur Website-Wurzel,
  - `assetUrl(\`${base}characters/${f}\`)` – bereits zusammengesetzte Adresse (Ordner + Name),
  - `assetPath(p)` – nur der Pfad (z. B. für Porträts mit eigenem Präfix).
- **Regel:** Jede Adresse einer Datei aus `public/` geht durch eine dieser Funktionen. Wer `fetch('../models/x.glb')`
  direkt schreibt, bekommt im Build einen 404.
- Im Entwicklungsserver, in Vitest und in Node-Skripten fehlt die Zuordnung: Pfade bleiben, wie sie sind.
- Die [Soundbanks](AUDIO.md#soundbanks-im-produktionsbuild) ersetzen im Build die einzelnen Effekte und
  Umgebungsschleifen. Jede Bank hat einen eigenen Inhalts-Hash. Bei einer Änderung der Schnittlängen
  erhält auch das Manifest mit dem Index einen neuen Hash.
- Tests in `tests/build/hashedAssets.test.js` und `tests/audio/banks.test.js`.

## Service-Worker

`vite-plugin-pwa` (generateSW, Workbox), Einstellungen in `vite.config.js`:

| Was | Strategie | Wann |
|---|---|---|
| Seitenaufrufe (Navigation) | immer zuerst das Netz (`no-cache`), offline die vorab gecachte Seite | bei jedem Aufruf |
| Code, Seiten, CSS, Oberflächenbilder (Symbol-Atlas, Porträts, Menükulissen) | Vorab-Cache (~4,7 MB) | beim ersten Besuch, im Hintergrund |
| Modelle, Figuren-Manifest | CacheFirst `models` | beim ersten Laden |
| Boden- und Naturtexturen | CacheFirst `textures` | beim ersten Laden (nur die Größe der Grafikstufe) |
| Musik, Soundbanks, Stimmen, Ton-Manifeste | CacheFirst `audio` | beim ersten Laden |
| Website-Bilder | CacheFirst `site-images` | beim ersten Ansehen |

CacheFirst heißt: liegt die Datei im Cache, fragt der Browser nie wieder beim Server nach. Das ist nur mit
Inhalts-Hash richtig – sonst bliebe eine geänderte Datei für immer alt. Nach einem Update liegen die alten
Fassungen noch im Cache; `src/cacheCleanup.js` löscht 30 s nach dem Laden alle gehashten Einträge, die der
aktuelle Build nicht mehr kennt.

**Server-Einstellung (empfohlen):** Gehashte Dateien dürfen auch im HTTP-Cache ewig liegen, z. B. Netlify/
Cloudflare Pages (`_headers`):

```
/assets/*
  Cache-Control: public, max-age=31536000, immutable
/models/*
  Cache-Control: public, max-age=31536000, immutable
/textures/*
  Cache-Control: public, max-age=31536000, immutable
/audio/*
  Cache-Control: public, max-age=31536000, immutable
/sw.js
  Cache-Control: no-cache
```

`sw.js` und die HTML-Seiten dagegen immer frisch (`no-cache`), sonst erfährt der Browser nichts vom Update.
GitHub Pages lässt sich nicht einstellen und schickt für alles `Cache-Control: max-age=600`; darum fragt der
Service-Worker bei Seitenaufrufen selbst mit `no-cache` nach (ETag, meist nur ein 304).

## Updates nach einem Deploy

**Früher:** Auch die HTML-Seiten lagen im Vorab-Cache und kamen von dort (Cache zuerst). Nach einem Deploy lieferte
ein Neuladen also die *alte* Seite mit den *alten* Bundles; erst dabei fand der Browser die neue `sw.js`, die sich
sofort aktivierte (`skipWaiting`, `clientsClaim`) und die alten Bundles aus dem Vorab-Cache löschte. Die offene
alte Seite lud danach nachgeladene Teile (Code-Panel, Welteneditor, Entwicklermodus, Befehlskarten) vergeblich –
auf dem Server sind sie weg (404) – daher „komische Fehler“; erst das zweite Neuladen zeigte die neue Fassung.
Außerdem räumte `cacheCleanup.js` auf so einer alten Seite die Dateien der *neuen* Fassung als „veraltet“ ab.

**Jetzt** (`scripts/sw-pages.js`, `src/pwa.js`) – das übliche Muster „Netz zuerst für Seiten, neuer Worker wartet,
die Seite entscheidet“ (vite-plugin-pwa `registerType: 'prompt'`, `skipWaiting: false`):

- **Seiten aus dem Netz:** Navigationen beantwortet der Service-Worker nicht aus dem Vorab-Cache
  (`directoryIndex: null`), sondern mit einer Netzanfrage (`no-cache`, an der 10-Minuten-Frist von GitHub Pages
  vorbei). Ein normales Neuladen zeigt nach einem Deploy sofort die neue Fassung; deren Bundles haben neue Namen
  und kommen am alten Vorab-Cache vorbei aus dem Netz. Der Vorab-Cache ist nur der Offline-Ersatz (die Seite passt
  zu den vorab gecachten Bundles). Umleitungen (`/play` → `/play/`) gibt der Worker als Umleitung weiter.
- **Neuer Worker wartet:** Nach einem Deploy installiert sich die neue `sw.js` und bleibt in `registration.waiting`.
  Der alte Worker bedient weiter – samt seinem Vorab-Cache –, eine noch laufende alte Seite verliert also keine
  nachladbaren Teile. Erst wenn die Seite es will, schickt sie `{ type: 'SKIP_WAITING' }`; auf `controllerchange`
  lädt sie dann genau einmal neu.
- **Wann:** Die Seite holt ihre eigene HTML-Datei frisch vom Server und vergleicht die Bundle-Namen
  (`checkForUpdate`) – beim Start, wenn ein neuer Worker fertig installiert ist, wenn ein anderer Tab ihn übernommen
  hat (`controllerchange`) und wenn der Tab nach mehr als 10 Minuten wieder in den Vordergrund kommt. Ist die Seite
  veraltet:
  - in den Menüs (Hauptmenü, Kampagne, Abenteuer, Sonderkarten; kein Entwurf im Welteneditor): neuen Worker
    übernehmen lassen, einmal neu laden,
  - im laufenden Spiel: nichts unterbrechen. Hinweis „Neue Version verfügbar“ und im Spielmenü
    **„Speichern und neu laden“** (schreibt den Autosave-Platz, auch wenn Autosave aus ist, dann Worker übernehmen
    lassen, Hauptmenü mit „Weiterspielen“); spätestens beim Verlassen des Spiels lädt die neue Fassung.
  - Ist die Seite schon aktuell (kam aus dem Netz), übernimmt der wartende Worker still, ohne Neuladen, sobald
    die Seite in den Menüs ist.
- **Nachladefehler:** Schlägt ein nachgeladenes Bundle fehl (Vites Ereignis `vite:preloadError`), lädt die Seite in
  den Menüs einmal neu, im Spiel prüft sie auf ein Update (Hinweis statt Spielverlust).
- Höchstens ein automatisches Neuladen je Minute (`sessionStorage`), damit ein Server, der weiter die alte Seite
  liefert, keine Schleife auslöst.
- Das Aufräumen alter Spieldateien in den Laufzeit-Caches (`cacheCleanup.js`; Modelle, Texturen, Ton) läuft nur auf
  einer nachweislich aktuellen Seite und nur, wenn kein neuer Worker wartet – sonst könnte in einem anderen Tab noch
  die alte Fassung laufen.

**Übergang:** Der zuvor ausgelieferte Worker aktivierte sich sofort (`skipWaiting`, `clientsClaim`). Er ersetzt sich
beim ersten Deploy dieses Musters noch selbst nicht – der neue Worker wartet, bis eine Seite der neuen Fassung ihn
übernehmen lässt (in den Menüs sofort) oder alle Tabs zu sind. Alte offene Tabs merken das wie bisher am
Bundle-Vergleich. Dieser einmalige Übergang ist in Kauf genommen.

**Prüfen:** `tests/build/update.test.js` (Erkennung, Antwort des Workers), `e2e/update.spec.js` (echter Deploy:
Build A ausliefern, Service-Worker installieren, auf Build B mit `KRONLAND_BUILD=b` umschalten – Neuladen zeigt B,
ein Tab im Menü lässt den neuen Worker übernehmen und lädt sich genau einmal neu, ein laufendes Spiel behält den
alten Worker samt Vorab-Cache und zeigt den Hinweis). Der Testserver
(`e2e/static-server.js`) schickt dieselben Kopfzeilen wie GitHub Pages. Von Hand: Seite offen lassen, deployen,
einmal neu laden → neue Fassung (in den Entwicklerwerkzeugen unter „Application → Service Workers“ wartet der neue
Worker bzw. ist nach dem Wechsel in die Menüs aktiv, im Netzwerk-Reiter kommt `play/` vom Server).

## Wie viele Daten braucht ein Spiel?

Gemessen mit `npm run build && node scripts/load-report.mjs` (Chromium, Oktober 2026). Größen sind die
Dateigrößen; Code und JSON gehen zusätzlich gepackt über die Leitung (gzip: Spielcode 1,4 MB → 0,4 MB), Modelle,
Bilder und Ton sind schon komprimiert. Ton fehlt in der Messung (startet erst nach der ersten Berührung):
Effekte 0,2 MB, je Musikstück ~2 MB, je Satz einer Stimme ~30 KB.

| Szenario | 1. Besuch | vorher (Nahmodelle sofort) | davon Figuren | 2. Besuch: aus dem Netz |
|---|--:|--:|--:|--:|
| Startmenü (Spiel noch nicht begonnen) | 2,9 MB | 2,9 MB | – | 0 |
| Freies Spiel, 2 Spieler, Desktop „hoch“ | **19 MB** | 35 MB | 6,5 MB | 0 |
| Freies Spiel, Handy „niedrig“ | **14,5 MB** | 19 MB | 2,1 MB | 0 |
| Freies Spiel, 4 Spieler, Desktop „hoch“ | **19 MB** | 35 MB | 6,5 MB | 0 |
| Kampagne Mission 1 | **25 MB** | 43 MB | 7,3 MB | 0 |
| Schaukasten (fast alles einmal) | **116 MB** | 192 MB | 31,1 MB (Pferd +0,6) | 0 |
| Gewimmel (Belastungsprobe) | **79 MB** | 164 MB | 34,8 MB | 0 |

„vorher“: Messung vor dem Umbau der Figuren (Nahmodelle wurden mit jeder Rolle sofort geladen). Ein Nahmodell
(~2,2 MB) kommt jetzt erst, wenn eine Figur dieses Modells nah genug für die Nahstufe ist (siehe unten).

**Neue Spielmodelle und Detailstufen** (gamemesh/lodbake, [MODELLE.md](MODELLE.md#detailstufen-neu-aufbauen-lodbake),
Oktober 2026; gleiche Messung vorher/nachher, 1. Besuch):

| Szenario | vorher | nachher | Figuren | Gebäude, Felsen | Bäume, Büsche |
|---|--:|--:|--:|--:|--:|
| Freies Spiel, Desktop „hoch“ | 21,8 MB | **20,8 MB** | 6,5 → 6,2 | 6,4 → 5,6 (31 → 25 Dateien) | 3,8 → 3,9 |
| Freies Spiel, Handy „niedrig“ | 16,2 MB | **15,5 MB** | 2,1 → 2,1 | 6,4 → 5,6 | 3,8 → 3,9 |
| Kampagne Mission 1 | 26,1 MB | **25,1 MB** | 7,3 → 7,0 | 6,4 → 5,6 | 7,3 → 7,3 |
| Schaukasten | 120,2 MB | **118,3 MB** | 32,9 → 31,3 | 78,3 → 78,0 | 3,8 → 3,9 |

Spielmodelle aus dem Nahmodell sind ~5 % kleiner als der Remesh. Die texturierten lod2 kosten je Gebäude 15–25 KB mehr,
die neun neuen lod1 sparen dafür; beim Start entfallen die nie gezeichneten Stufen von Ruine und Lagerfeuer
(`ownAsset` lädt keine Stufen mehr). Die neuen `.lod3` der Bäume bringen je eine 128er-Textur mit (+0,1 MB).

Bei längerem Spiel kommen nach und nach weitere Gebäudestufen, Berufe und Truppen dazu (Obergrenze: alles
zusammen, ~250 MB). Zum Vergleich: Alles in `public/` sind ~250 MB – geladen wird davon beim Start weniger als ein
Zehntel.

Aufteilung beim freien Spiel (Desktop):

| Art | Dateien | MB |
|---|--:|--:|
| Figuren, Spielmodell (mit Skelett und Animationen) | 7 | 6,5 |
| Gebäude der ersten Stufe, Gerüst, Felsen (je mit 2 Detailstufen) | 25 | 4,5 |
| Bäume und Büsche (Sommer, 3 Stufen) | 18 | 1,1 |
| Code, Seiten | 8 | 2,0 |
| Boden- und Naturtexturen | 12 | 1,6 |
| Oberflächenbilder | 8 | 1,0 |

### Nahmodelle der Figuren erst bei Bedarf

Früher war die Hälfte der Startdaten die **Nahmodelle** der Figuren (~2,4 MB je Figur: 2048×2080-JPEG plus
Normalen-Textur), obwohl sie erst beim Heranzoomen sichtbar werden (Figur über ~80 px hoch). Sie wurden sofort
geladen, weil nur sie Skelett und Animationen enthielten. Jetzt liegen die Animationen im Spielmodell; das
Nahmodell lädt `requestNearModel` beim ersten Heranzoomen nach (Ablauf und Prüfung: [MODELLE.md](MODELLE.md#zwei-darstellungen-je-figur)).

Weitere Kandidaten: Animationen quantisieren (sie sind Float32, ~0,2–0,4 MB je Figur), Texturen als KTX2
(weniger Grafikspeicher), Musik als Opus statt MP3 (~40 % kleiner).

### Zweiter Besuch: was kommt woher, wohin geht die Zeit?

Frage aus dem Spiel: „Lade ich bei jedem Start alle Modelle neu?“ – **Nein.** Gemessen im selben Browserprofil
(Chromium, Software-Grafik, Testserver mit GitHub-Pages-Kopfzeilen, der jedes ausgelieferte Byte zählt,
Oktober 2026):

| Szenario | 1. Besuch vom Server | 2./3. Besuch vom Server | 2. Besuch aus dem Service-Worker-Cache |
|---|--:|--:|--:|
| Freies Spiel, Desktop „hoch“ | 23,2 MB | 3 KB (nur die HTML-Seite) | 66 Dateien beim Laden + 3 bei Bedarf |
| Kampagne Mission 1, „hoch“ | 27,6 MB | 3 KB | 85 + 3 Dateien |
| Schaukasten, „niedrig“ | 119,8 MB | 3 KB (+ 40 KB Ton) | 175 + 47 Dateien (~70 MB) |

Alle Modelle, Texturen und Figuren kommen beim zweiten Besuch aus dem Cache (`fromServiceWorker`, 0 Byte vom
Server). Die Ladezeit ist dann fast nur **Entpacken und Aufbauen**, nicht Herunterladen: Die 30 MB der
Schaukasten-Startdateien lesen sich in 1,7 s aus dem Cache, der Ladebildschirm braucht 8–9 s (meshopt-Geometrie
entpacken, Bilder dekodieren, Modelle einpassen, erstes Bild mit Shadern) – unter Software-Grafik; auf echter
Grafikkarte ist alles schneller, das Verhältnis ähnlich.

**Warum trotzdem kurz Platzhalter?** Beim Start lädt das Spiel nur Gebäude der ersten Stufe (Burg, Dorfzentrum,
Haus), Bäume und die Leibeigenen. Alles andere – höhere Gebäudestufen, Werkstätten, Minen, Berufe, Truppen,
Ruinen, Lagerfeuer – fordert erst das erste gezeichnete Bild an; bis es da ist, stehen einfache Ersatzmodelle.
Auf normalen Karten sind das 3 Dateien (Ruinen, Lagerfeuer), auf dem Schaukasten 47 Dateien (40 MB). Aus dem
Cache kommen sie in Millisekunden, aber eben erst *nach* dem ersten Bild. Beim Gewimmel fällt das nicht auf:
dort braucht schon das erste Bild so lange, dass die Modelle bis dahin da sind.

**Schneller Weg (jetzt):** Nach dem Aufbau zeichnet das Spiel die ersten Bilder hinter dem Ladebildschirm
(Spiel pausiert) und sieht nach, welche Modelle dabei nachgefordert wurden (`src/render/lazyLoads.js`). Liegen
**alle** schon im Cache, bleibt der Ladebildschirm, bis sie da sind (höchstens 3 s nach den ersten zwei Bildern,
auch nachgeladene Folgestufen); sonst – erster Besuch – geht es sofort los wie bisher. Ergebnis je Start in
`__kronland.startupWait` (`none` | `cold` | `done` | `timeout`, Millisekunden).

Gemessen am Schaukasten (Software-Grafik): 1. Besuch `cold` – keine zusätzliche Wartezeit, die Modelle
kommen wie bisher nach und nach. 2. Besuch (kleines Fenster): `done` – alle 47 nachgeforderten Dateien kamen in
~10–60 ms je Datei aus dem Cache, das erste sichtbare Bild zeigt die echten Modelle. Unter Software-Grafik dauern
schon die zwei verdeckten Bilder Sekunden (bei 1440×900 endet das Warten darum oft mit `timeout`); auf echter
Grafikkarte sind es Millisekunden.

Messskript dazu: wie `load-report.mjs`, zusätzlich Resource Timing (`encodedBodySize`, Zeitpunkte relativ zum
Spielstart) und die Bytezählung des Testservers `e2e/static-server.js`.

## Messwerkzeug: `scripts/load-report.mjs`

```bash
npm run build
node scripts/load-report.mjs                    # alle Szenarien (menu, game, phone, four, c1, showcase, bustle)
node scripts/load-report.mjs game phone         # nur diese
node scripts/load-report.mjs game --list        # jede geladene Datei einzeln
node scripts/load-report.mjs --json b.json      # Rohdaten speichern; --from-json b.json gibt die Tabellen neu aus
```

Startet `vite preview` (Port `--port`, Standard 4311), öffnet jedes Szenario dreimal in einem Browserprofil:
leer (1. Besuch), nach Installation des Service-Workers (2. Besuch) und noch einmal (3. Besuch, alles aus dem
Cache). Gezählt wird jede Antwort nach Art (Pfad). Passt die Playwright-Version nicht zum vorinstallierten
Browser: `PW_CHROMIUM=/opt/pw-browsers/chromium`.

### Fernstufe der Gebäude mit Eckfarben

Seit die lod2 der Gebäude Eckfarben statt UV trägt (docs/MODELLE.md#detailstufen-erzeugen), sind die
Detailstufen aller 66 eigenen Gebäudemodelle neu erzeugt: lod2 zusammen 6,00 → 6,15 MB, lod1 (UV stärker
gewichtet, weniger Verschmieren) 13,5 → 15,0 MB. Je Gebäude im Spiel ~+20 KB bei lod1, lod2 etwa gleich
(Burg: lod1 139 → 150 KB, lod2 57 → 53 KB). Geladen wird wie bisher (Original und Stufen bei Bedarf).

## Aufgeräumt

Nie geladen und darum entfernt: `chapel3_old` (ersetzt durch `chapel3`), die `.lod1`-Stufen der Bäume und des
Buschs (benutzt werden Original, `.lod2`, `.lod3`), die 1024er-Naturtexturen (geladen wird nur `-512`; die große
Fassung schreibt `ground.mjs` jetzt nach `assets-src/nature/`). Zusammen ~3 MB.

## Große Karten im laufenden Spiel (Gewimmel)

Belastungsprobe „Gewimmel“ (`?mission=bustle`, ~2500 Entities, vier Computergegner, zwei Dauerschlachten).
Messung ohne Grafik: `node scripts/stress-run.js bustle 20` (je Spielminute Takt Ø/max, Figuren, Gebiete,
Spielstand); `--build=5` lässt den Spieler zusätzlich alle 5 s ein Gebäude setzen. Werte Node 22, Cloud-Rechner:

| | vorher | nachher |
|---|---|---|
| Takt Ø nach 10 Spielminuten | 19,9 ms | ~7 ms |
| Gesamtlauf 10 Spielminuten (allein auf dem Rechner) | 80 s | 29 s |
| Anteil `nearestEnemy` an der Rechenzeit | 42 % | 16 % |
| Gebietsrechnungen, KI-Dauerlauf 20 min (843×) | 468 ms | 129 ms |

Zustands-Hashes nach jeder Spielminute (Gewimmel 10 min, KI-Dauerlauf 20 min) sind vorher und nachher gleich: Das
Spiel verhält sich genau wie zuvor, es rechnet nur weniger.

- **Feindsuche** (`nearestEnemy`, heißester Pfad im Getümmel): Feindschaft je Besitzer einmal je Aufruf, Doppelte
  nur bei Gebäuden prüfen, Abstand quadratisch vorfiltern, `targetable` erst für mögliche Bestwerte. Gleiches
  Ergebnis wie die einfache Fassung (Test in `tests/sim/stress.test.js`).
- **Gebiete** (`map.regionAt`): nicht mehr die ganze Karte nach jedem Bauen/Abriss/Baumfällen. Freigaben, die an
  genau ein Gebiet grenzen (Baum gefällt), bekommen dessen Nummer direkt (`joinFreed`); sonst werden nur die
  berührten Gebiete neu geflutet (`updateRegions`). Zahlenschlüssel statt Text je Aufruf, Puffer wiederverwendet.
  Eine vollständige Rechnung kostet auf 160×160 ~0,5–1 ms.
- **Autosave**: Text ohne tiefe Kopie (vorher `structuredClone` + `JSON.stringify`, jetzt nur `JSON.stringify`),
  ~0,7 MB Text, ~20 ms auf dem Hauptfaden im Browser (`engine.autosaveStats`), Kompression asynchron (~170 ms bis
  zur fertigen Ablage). Das Vorschaubild entsteht auf einer Zeichenfläche im Hauptspeicher (`willReadFrequently`):
  `toDataURL` auf einer GPU-Zeichenfläche wartete auf alle anstehenden WebGL-Bilder und hielt das Spiel im
  Browserprofil sekundenlang an (64 % eines 35-s-Bildes unter Software-Grafik).
- **Shader mitten im Spiel**: Modelle, die erst später auftauchen (Lagerfeuer, Baustellenphasen, Gerüst, Ruine),
  werden beim Aufwärmen einmal mitgezeichnet; ein neu zu übersetzender Shader hielt sonst das Spiel an (im Profil
  `getShaderInfoLog`, unter Software-Grafik bis 70 s, auf echten Grafikkarten Bruchteile einer Sekunde bis Sekunden).
- **Spielschleife**: Zeitbudget je Bild und verworfener Rückstand statt Todesspirale, Fehler abgefangen
  (docs/ARCHITEKTUR.md#spielschleife-und-fehler).

## Wasser

Das Wasser rechnet kaum noch Rauschen je Pixel, sondern liest es aus einer Mustertextur (256², „niedrig“ 128²), und das
Material ist Lambert statt PBR. Felder der Wasserebene ohne Wasser werden weggelassen. Gemessen wurde die Zeit für das
Wasser allein (Median aus 15 Bildern mit `readPixels`, alles andere ausgeblendet, Szene ohne Wasser abgezogen) unter
SwiftShader, Handyansicht „niedrig“ bzw. 960×600 „hoch“; nur das Verhältnis zählt, die Maschine war nebenbei belastet:

| Ansicht | niedrig vorher → nachher | hoch vorher → nachher |
|---|---|---|
| See | 21,5 → 19,1 ms | 109 → 74 ms |
| Meer | 21,9 → 17,2 ms | 105 → 74 ms |
| Meer, Winter | 58,7 → 38,1 ms | 132 → 42 ms |
| Meer, Regen | 22,8 → 23,7 ms | 105 → 62 ms |
| Fluss | 27,5 → 7,4 ms | 156 → 62 ms |

Zeichenaufrufe je Bild: „niedrig“ gleich bis +2, „hoch“ −5 bis +1. Ohne den Geländetest zählt vorher auch verdecktes
Wasser unter Land mit (Fluss); See und Meer sind der faire Vergleich.

**Ufer und Wetter** (Wellenauslauf, Pfützen, Regen um die Kamera, Wolkenschatten; [Aufbau](ARCHITEKTUR.md#ufer-und-wetter)), gemessen mit
`shots.mjs --time`, 960×600, SwiftShader, alt und neu im Wechsel, Mittel aus zwei Läufen („mittel“):

| Ansicht | Bildzeit vorher → nachher | Zeichenaufrufe |
|---|---|---|
| Siedlung, Sommer | 1549 → 1358 ms | 311 → 311 |
| Ufer, Sommer | 727 → 726 ms | 54 → 54 |
| Siedlung, Regen | 1480 → 1554 ms | 312 → 313 |
| Ufer, Regen | 763 → 695 ms | 55 → 57 |

Einzelne Läufe streuen um bis zu 15 %. „Niedrig“ liegt im Rahmen der Streuung; im Winter kommt dort ein Zeichenaufruf für den Schneefall
dazu. Auf echter Grafikkarte nicht gemessen.

## Schnell neu starten (je Etappe und Weltwechsel)

„Ausführen“ ab dem zweiten Lauf einer Etappe und der Weltumschalter tauschen die Simulation und bauten bis dahin den
ganzen Renderer neu: neuer `WebGLRenderer`, alle Shader neu übersetzt, Figuren neu gebacken, Bäume und Dekoration neu
erzeugt. Gemessen an Mission r1-4 (20×28 Kacheln, Winter) im Browser unter Software-Grafik (SwiftShader, 1440×900,
Hauptfaden-Zeit von `scriptRun`/`switchWorld`, also ohne die folgenden Bilder; absolute Werte schwanken stark, nur
Vorher/Nachher vergleichen):

| | vorher | nachher |
|---|---|---|
| Neustart je Etappe, `?no-models` | 0,9 – 1,9 s | 80 – 220 ms (erster 220, danach ~80–100) |
| Neustart je Etappe, mit Modellen | 1,5 – 2,5 s | 110 – 235 ms |
| Weltwechsel, `?no-models` | 0,6 – 0,8 s | 70 – 125 ms |
| Weltwechsel, mit Modellen | 4,6 – 4,8 s | 120 – 160 ms |
| neu übersetzte Shader je Neustart (Modelle) | ~20 | 0 (beim ersten nur der Taler-Shader) |

Wohin die Zeit ging (Profil, `?no-models`, 1,6 s je Neustart): `new WebGLRenderer` auf der alten Zeichenfläche 1,5 s
(`getParameter`, Zustand des Kontexts), davon unabhängig `warmUp` 0,5 s (Shader übersetzen). Die Simulation selbst ist
billig: `createDefSim` samt `world.py` ~15 ms, `saveGame` ~1 ms, `loadGame` ~17 ms (Node).

Was jetzt gilt:

- **Der WebGL-Renderer bleibt** (`new Renderer(canvas, sim, { from })`). Mit ihm bleiben die übersetzten Shader; zwei
  Materialinstanzen mit gleichem Quelltext teilen sich ein Programm. Szene, Gelände, Wasser, Nebel, Spuren und Items
  werden neu gebaut (sie hängen an der Simulation).
- **Figuren** (`CharacterSystem.adoptVariants`): Geometrie, gebackene Animationen, Materialien und Instanzmeshes sind
  weltunabhängig und werden übernommen; die Figuren (`records`) beginnen leer. Nur bei gleicher Einstellung
  `characterModels`.
- **Bäume und Dekoration** (`Renderer.natureCache`, mit `natureUniforms` weitergereicht): Varianten und Materialien
  werden einmal je Grafikstufe gebaut; sie kosteten mit Modellen ~90 ms je Aufbau – auch bei jedem `natureChanged`.
- **Aufwärmen** auf übernommenem Renderer: ein kleiner Viewport statt zweimal die Zeichenpuffer umzustellen (das war
  der Löwenanteil, 1,4 s von 1,7 s), und ohne die Zusatzmodelle, deren Shader schon übersetzt sind. Die Puffer der
  Zusatzmodelle werden nach dem Zeichnen freigegeben (sie blieben vorher bis zum Spielende im Kontext).
- **Alte Welt freigeben** (`Renderer.dispose({ successor })`, `Engine.retire`): erst nach 2,5 s und nur, was nicht
  gemeinsam genutzt wird (`src/render/retain.js`). Ein freigegebenes gemeinsames Material gäbe sein Shaderprogramm
  frei und kostete die Übersetzung von vorn. Speicherprobe: nach acht Neustarts/Wechseln bleiben Geometrien,
  Texturen und Programme gleich (`renderer.info`).

Die Simulation ist unverändert (Zustands-Hashes, `tests/sim/stage.test.js`); alles, was der Renderer braucht, liest er
nur aus ihr. Tests ohne WebGL: `tests/render/restartReuse.test.js`.

## Stufe Hoch: Zeichenreihenfolge

Die neue Optik (Licht bis Fernsicht) kostete auf „hoch“ gegen den Stand davor +20 % Bildzeit nah, +18 % in Spielhöhe, +5 % weit, fast
alles davon der Eckenschatten des Bildabschlusses. Ausgeglichen hat das allein die Reihenfolge (`DRAW_ORDER` in `environment.js`):
erst Halme, Häuser, Bäume und Figuren, **dann der Boden, zuletzt der Himmel**. Was schon verdeckt ist, rechnet der teure Bodenshader
nicht mehr; das Bild bleibt gleich. Durchscheinendes (Wasser, Ringe, Nebel des Krieges, Rauch) kommt ohnehin immer danach. Neue feste
Teile brauchen keine eigene Reihenfolge; nur ohne Tiefentest müssten sie hinter den Himmel (`e2e/lod.spec.js` prüft das).

| Hoch, Sommer (`ab.mjs`, Software-WebGL) | nah | Spiel | Wiese | weit |
|---|---|---|---|---|
| Bildzeit gegen vorher | −20 % | −10 % | −24 % | −16 % |

- Gegen den Stand vor der neuen Optik: nah −6 %, Spiel +4 %, weit −12 %. „Mittel“ gewinnt 14–16 %, „niedrig“ 9–15 %. Grafikchips, die
  Verdecktes selbst aussortieren (viele Handys), gewinnen vermutlich weniger.
- **Reserve, nicht umgesetzt:** Eckenschatten auf „hoch“ immer in halber Größe mit 14 Proben (`Finish.resize`): weitere 11–13 %, feinste Fugen
  werden etwas weicher. Über 2,6 Mio. Pixeln läuft er schon so.
- **Lohnt nicht:** Schattenkarte 3072 statt 4096 (0–3 %), 2- statt 4-fache Kantenglättung (kein Gewinn), ein Viertel weniger Halme (kein
  klarer Gewinn), Halme erst nach den Häusern (kein Gewinn).

## Vergleichsbilder

Dieselbe Siedlung aus festen Blickpunkten, vorher und nachher, in Sommer, Regen und Winter:

```bash
node scripts/look/settlement.mjs test-results/look 4 30          # 30 Spielminuten bauen, drei Spielstände schreiben
npm run build
node scripts/look/shots.mjs dist test-results/look test-results/look/neu --tier high   # Bilder und costs.json
python3 scripts/look/sheet.py bogen.jpg 2 900 vorher=alt/summer-play.png nachher=neu/summer-play.png
```

- Blickpunkte: `far` (Abstand 68), `play` (28), `near` (11), `flat` und `meadow` (6, flach über den Boden); weitere mit `--more`.
- **Bildzeit:** `node scripts/look/ab.mjs <alt>,<neu> test-results/look --tier medium --views far,play` zeichnet mehrere Builds in einem
  Browser Bild für Bild im Wechsel und nennt Median und Minimum. Getrennte Läufe desselben Builds unterscheiden sich ohne Grafikkarte um bis
  zu ein Viertel, im Wechsel bleiben einige Prozent Unschärfe. Nichts anderes nebenher laufen lassen.
- Eine Neigung (`pitch`) aus `--more` gilt auch für die folgenden Blickpunkte: flache Ansichten zuletzt nennen.
- `costs.json`: Zeichenaufrufe und Dreiecke je Bild. `--time` misst die Bildzeit mit; ohne Grafikkarte zählt davon nur das
  Verhältnis zweier Builds auf derselben, sonst unbelasteten Maschine.
- Der Zufall ist festgelegt: Rauch und Haltungen sind in beiden Fassungen gleich. Ein älterer Build kommt aus einer Kopie von `dist/`.
