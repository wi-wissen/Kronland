# Modelle, Figuren und Detailstufen

Wie Modelle ins Spiel kommen, welches Format eigene Figuren (z. B. aus Tripo) haben müssen und wie die
Detailstufen (LOD) funktionieren.

## Überblick

| Was | Wo | Wie gezeichnet |
|---|---|---|
| Gebäude | `public/models/buildings/*.glb` (+ `.lod1.glb`, `.lod2.glb`) | eigenes Objekt je Gebäude, Stufe nach Abstand |
| Bäume, Busch | eigene, im Code gebaute Modelle `public/models/buildings/tree_*.glb`, `bush.glb` (+ Winterfassung, `.lod2`/`.lod3`), siehe [Bäume und Büsche](#bäume-und-büsche); ohne Modelle prozedural (`src/render/nature.js`) | instanziert in Chunks (8×8 Kacheln), Stufe je Chunk |
| Deko | Felsen, Felsgipfel und Kiesel eigene, im Code gebaute Modelle (`public/models/buildings/rocks.glb`, siehe [Felsen und Rohstoffhaufen](#felsen-und-rohstoffhaufen)); Gras, Blumen, Schilf prozedural (`src/render/nature.js`); Stümpfe und Schachtgerüste mit gemalter Rinde (`natureDetail`, triplanar, [Naturtexturen](BODEN.md#naturtexturen-bäume-büsche-holz); Vergleich: `?nature=off`) | instanziert in Chunks (12×12 bzw. 6×6 Kacheln) |
| Figuren | `public/models/characters/*.glb` + `manifest.json` | instanziert, GPU-Skinning aus gebackener Knochen-Textur |
| Rückfall | `src/render/models.js` (prozedurale Figuren) | dieselbe Instanzierung, Körperteile als „Knochen“ |

## Detailstufen (LOD)

Code: `src/render/lod.js`. Gebäude und Deko bekommen einen *effektiven Abstand*: echter Abstand zur
Kamera, korrigiert um das Sichtfeld (Handy hochkant = weiteres Sichtfeld = Objekte kleiner) und die Grafikstufe
(`niedrig` vereinfacht früher). **Figuren und Bäume** richten sich nach ihrer **Bildschirmhöhe**
(`screenHeightPx`, wie Unitys „Screen Relative Transition Height“): Gleich groß auf dem Bildschirm heißt gleiche
Stufe, auf Handy wie Desktop. Bäume rechnen in CSS-Pixeln, Figuren in **gerenderten Pixeln** (CSS-Pixel × Pixelfaktor des
Renderers, `maxPixelRatio`: hoch 2, mittel 1,5, niedrig 1,25) – sonst zeigte ein Handy oder ein skalierter Bildschirm das
Spielmodell bis zu doppelt so groß wie vorgesehen (Handy „hoch“, Zoom „nah“: 80 CSS-px = 160 gerenderte px). Ein Faktor unter 1 (Software-Grafik rendert mit 0,5) zählt als 1 (`lodViewHeight`): Die Figur ist auf dem Bildschirm nicht kleiner, das Nahmodell bleibt beim Heranzoomen erreichbar. Eine Hysterese von ±10–12 % verhindert Flackern an den Grenzen.

| Gruppe | Grenzen (Kacheln, Stufe „hoch“) | Stufen |
|---|---|---|
| Gebäude | 38 / 72 (niedrig: lod1 ab 21) | Original → lod1 (meist ~50–80 % mit der Textur des Originals; 9 stark reduzierte Modelle mit **eigener gebackener Textur**, [lodbake](#detailstufen-neu-aufbauen-lodbake)) → lod2 (~25–45 %, **eigene 256er-Textur**, eigenständig). Ist das Original noch nicht geladen, die lod2 aber schon, steht sie für das ganze Gebäude (`assetState` = 1). Ruinen, Brücke, Lagerfeuer und Kanone haben keine Stufen (`ownAsset` lädt keine); der [Händlerkarren](#händlerkarren-sculptcart) zählt 1,6-mal so weit entfernt |
| Bäume | Bildschirmhöhe 80 / 40 px, gerechnet mit einem Teil der Baumhöhe (`TREE_LOD_HEIGHT`: hoch 0,5, mittel 0,4, niedrig 0,6) – Modellbäume sind doppelt so hoch wie die früheren und wechseln so bei denselben Abständen (Desktop ~30 / 62 Kacheln), mittel früher; niedrig spart über die gröberen Stufen und den Stufenfaktor 0,8 (0,6 · 0,8 ≈ 0,5), sonst wären auf dem Handy hochkant in Spielhöhe alle Bäume Fernform | Modell (~1000–2100 Dreiecke) → `.lod2` (~550–1400) → **Impostor** (Bildtafel, 2 Dreiecke, ohne Schattenwurf; siehe [unten](#ferne-bäume-als-impostor); Rückfall `.lod3` mit eigener 128er-Textur). Auf „niedrig“ fehlt das Original: `.lod2`, dann Impostor. Prozeduraler Rückfall: detailliert → einfach → Fernform (≈20–40 Dreiecke) |
| Busch (Modell) | 26 | `.lod2` (~950 Dreiecke, mit Schatten) → Impostor (2 Dreiecke, ohne Schattenwurf; Rückfall `.lod3`) |
| Figuren | Bildschirmhöhe 80 / 28 / 12 gerenderte px (unter 3 px weg) | **Nahmodell**, flüssig → **Spielmodell** (lod1), 24 Bilder/s ohne Mischung → unter 12 px 12 Bilder/s. Wechsel Nah ↔ Spiel mit 0,35 s Dither-Überblendung |
| Felsen | 45 | Modell (~40–80 Dreiecke, mit Schatten) → Fernform (~12–57, ohne Schattenwurf). Rückfall ohne Modelle und prozedurale Büsche: 62, gleiche Geometrie ohne Schattenwurf |
| Kleine Deko (Gras, Blumen, Kiesel) | 21, ab 66 weg | Gras und Blumen: voll → einfache Halme (7 Dreiecke, auf „niedrig“ immer); der Rasen dazwischen in [BODEN.md](BODEN.md#wiese-rasen-büschel-blumen); schrumpft vorher im Shader in den Boden (kein Aufploppen); ein Chunk fällt weg, sobald er ganz hinter dem Ende des Schrumpfens liegt |

Faktor je Grafikstufe: hoch 1, mittel 0,8, niedrig 0,55 (Figuren, Bäume, Felsen und Büsche mindestens 0,8).
Werte stehen in `LOD_PROFILES` und `LOD_TIERS`. Hat eine Gruppe weniger Geometrien als Stufen, fallen die
feinsten weg (`[einfach, fern]` = Stufe 1 und 2).

Gelände und Wasser sind in Kacheln geteilt (`splitGridMesh`), damit die Sichtprüfung ganze Bereiche verwirft.
Bäume und Deko liegen je Chunk zusammen; sichtbare Chunks werden nur bei Kamerabewegung neu eingesammelt
und in ein InstancedMesh je Stufe kopiert (wenige Zeichenaufrufe, egal wie viele Chunks).

**Messen:** `?debug=1` zeigt Bilder/s, Zeichenaufrufe, Dreiecke und die Anzahl je Gruppe und Stufe.
Im Code: `window.__kronland.renderer.lodStats()`.

## Bäume und Büsche

Eigene, vollständig im Code gebaute Modelle (`scripts/asset-gen/sculpt/flora/`: `trees.py` je Art, `build.sh` baut alle zwölf
samt `.lod2`/`.lod3`), ohne Bild- oder 3D-Generator. Tabelle und Auswahl-Logik in `src/render/treeModels.js`, Geometrie und Material in `src/render/nature.js`
(`treeModelVariants`, `bushModelVariant`):

| Art | Modell | Winter | Höhe im Spiel (Kacheln, ×0,78–1,22) |
|---|---|---|---|
| Eiche (Laub) | `tree_oak` | `tree_oak_winter` (kahl) | 3,4 |
| Buche (Laub) | `tree_beech` | `tree_beech_winter` (kahl) | 3,8 |
| Birke (Laub, jeder 5.) | `tree_birch` | `tree_birch_winter` (kahl) | 3,0 |
| Fichte (Nadel) | `tree_spruce` | `tree_spruce_winter` (verschneit) | 4,4 |
| Kiefer (Nadel) | `tree_pine` | `tree_pine_winter` (verschneit) | 4,8 |
| Busch (Deko) | `bush` | `bush_winter` (verschneit) | 0,95 |

Maßstab: Wohnhaus Stufe 1/2/3 ist auf 3×3 Kacheln 3,1 / 3,8 / 4,3 hoch (ohne Fahne); Laubbäume
etwa so hoch wie das zweistöckige Wohnhaus, Nadelbäume höher. Die Modelle werden beim Laden auf den Boden gestellt,
mittig ausgerichtet und auf diese Höhe gebracht (`fitNatureGeometry`, Maß vom Original, damit alle Stufen
deckungsgleich sind).

- **Art je Baum**: Die Simulation kennt Bäume nur als Kachel. Die Darstellung wählt die Art aus Höhe über dem
  Wasser (Nadelanteil 10 % im Tal bis 100 % hoch oben) und einem Hash aus Kennung und Kachel (`treeHash`,
  `pickTreeVariant`) – derselbe Baum hat immer dieselbe Art; Drehung, Größe (0,78–1,22) und Farbton aus demselben
  Hash. Gefällte Bäume hinterlassen an derselben Stelle einen Stumpf (bei Modellbäumen 1,8× größer).
- **Farbton je Baum** (`treeTint`): Laubbäume streuen weit in Helligkeit und Grünton (Eichen am weitesten, 0,74–1,22), damit ein
  reiner Eichenwald nicht zu einer Masse verschmilzt; Nadelbäume nur wenig.
- **Kreuz für flache Modelle** (`cross`, `crossGeometry`): Original und eine um 90° gedrehte Kopie in einer Geometrie, doppelte
  Dreiecke. Die heutigen Modelle sind rundum gebaut und brauchen es nicht mehr.
- **Detailstufen**: `.lod2` (Textur des Originals), als Fernstufe der [Impostor](#ferne-bäume-als-impostor);
  `.lod3` (Rückfall mit `?impostor=off` und ohne Render-Ziele, eigene 128er-Textur). Alle Stufen kommen aus `flora/build.sh`.
- **Material**: Textur und Normalen-Textur des Modells, weich schattiert, beidseitig; Wind über `natureMaterial`
  (Krone wiegt ab der Biegehöhe `bend`, der Stamm darunter steht fest), Farbton je Instanz. Eine Stufe mit eigener
  Textur (`.lod3`) bekommt ein eigenes Material gleicher Art (`levelMaterials`, `materials[i]` je Stufe); Winter-Tausch
  (`applySeason`) und Renderer nehmen je Stufe ihr Material.
- **Winter**: `applyWeather` → `setNatureSeason` tauscht je Chunk-Gruppe nur Geometrie und Material der
  Stufen (`applySeason`); Instanz-Matrizen und Farben bleiben, keine Arbeit pro Bild. Die Winterfassungen werden
  beim ersten Winter nachgeladen (`loadNatureModels`, ~1,4 MB); bis dahin – oder ohne Datei –
  trägt die Sommerfassung die Schneekappe des Shaders. Die Winterfassungen selbst haben Schnee im Modell (Shader-Schnee
  aus) und eine nur schwache Farbvariation (kein gelb getönter Schnee).
- **Leistung** (Karte Seed 42, 611 Bäume, Burg im Blick, Dreiecke samt Schattenpass, Zoom 28): hoch Desktop
  ~1,4 Mio. (vorher ~0,33 Mio.), niedrig Handy ~48 000 (vorher ~27 000), niedrig Desktop ~140 000 (vorher ~36 000) – vor allem die Bäume der mittleren
  Stufe. Download: Sommerfassungen (Original, `.lod2`, `.lod3`) 1,1 MB beim Start, Winterfassungen 1,4 MB beim
  ersten Winter (vorher 3,8 und 3,4 MB). Die neuen Modelle zeichnen im Wald rund ein Drittel weniger Dreiecke als die alten.
- **Rückfall**: Fehlt ein Sommermodell (`?no-models`, Ladefehler), zeichnet das Spiel die prozeduralen Bäume
  und Büsche wie früher.


### Ferne Bäume als Impostor

Eine Baumkrone aus Kugelbüscheln lässt sich nicht sinnvoll auf ~250 Dreiecke reduzieren: Die alte `.lod3` sah aus wie
zerknülltes Papier, der Eiche fehlte der Stamm. Darum ist die Fernstufe der Modellbäume und des Busches ein **Impostor**
(`src/render/impostor.js`): Beim Aufbau der Welt fotografiert das Spiel jedes Modell (Sommer, Winterfassung beim ersten
Winter) einmal aus 8 × 8 Richtungen über die ganze obere Halbkugel in zwei Atlanten – Farbe und Normalen
(hemi-oktaedrisch angeordnet, damit jede Drehung und Neigung der freien Kamera abgedeckt ist, auch die flache Nahansicht).
Gezeichnet wird je Baum ein zur Kamera gedrehtes Viereck; der Shader mischt die vier nächsten Aufnahmen (bezogen auf die
Drehung des einzelnen Baums), projiziert den Bildpunkt in die Bildebene jeder Aufnahme (kein Verschwimmen) und beleuchtet die
gespeicherten Normalen mit dem Spiellicht; Nebel und Farbton je Baum wirken wie beim Modell (Winter: Farbton abgeschwächt).

- Kosten: 2 statt ~250 Dreiecke je fernem Baum; kein Download (Atlas wird zur Laufzeit gerendert, 768² auf „hoch“, 512²
  sonst, je Modell zwei Atlanten; ohne echte GPU 256² ohne Kantenglättung, ~0,1 statt ~0,8 s für alle Arten). Auf „niedrig“ (Handy) im mittleren Zoom 281 000 → 90 000 Dreiecke, flach 523 000 → 325 000.
- Vergleich: `?impostor=off` (wird beim Laden des Moduls gelesen, die App räumt die Adresse danach auf).
- Prüfung: `tests/render/impostor.test.js` (Abbildung der Halbkugel, Auswahl der Aufnahmen), `e2e/winter.spec.js`,
  `e2e/camera.spec.js` (Natur-Detailstufen).


**Verteilung der Arten** (`treeSpecies` in `src/render/treeModels.js`, nur Darstellung): gleiche Arten stehen in
Beständen (glattes Rauschen, etwa 7 Kacheln), nur ~12 % tanzen aus der Reihe; der Nadelanteil steigt mit der Höhe;
Waldtyp der Welt (`forestType`): normal Laub- und Mischwald, Nadelwald erst im Gebirge; in kalten Welten (≥ 40 % Winter im
Wetterzyklus) oder mit `forest: 'conifer'` in der Mission überwiegend Nadelwald (`'leafy'`: fast nur Laub);
Kiefern (kahler Stamm, Krone oben) nur im dichten Wald (≥ 8 Nachbarbäume im Umkreis von 2 Kacheln), sonst Fichten;
einzeln stehende Bäume sind meist Eichen, an Waldrändern Birken.

## Felsen und Rohstoffhaufen

Vollständig im Code gebaut wie die Bäume (`scripts/asset-gen/sculpt/rocks/`), ohne Bild- oder 3D-Generator. **Eine** Datei
`public/models/buildings/rocks.glb` mit allen Modellen auf **einem** gemeinsamen Atlas (Farbe 1024, Normalen 512); jedes Modell ist ein
Netz mit eigenem Namen, `<name>_far` die Fernform mit denselben Ecken. Namen und Sitz im Boden: `src/render/rockModels.js`.

| Modelle | Was | Dreiecke nah / fern |
|---|---|---|
| `boulder_slab`, `_split`, `_lean`, `_round`, `_group` | breite Platte, gespaltener Block, lehnendes Paar, runder bemooster, kleine Gruppe | 49–77 / 18–23 |
| `peak_tooth`, `_ridge`, `_steps` | Felsgipfel auf hohen Kämmen: fünf bis sechs ungleich hohe, gebrochene Zacken (`Kit.crag`), fein geschichtet bemalt | 85–91 / 50–57 |
| `rock`, `rockB`, `pebbles` | kleine Steine, Kiesel | 39, 56, 23 / 12, 17, – |
| `pile_clay`, `_stone`, `_iron`, `_sulfur`, `_gold` | Lehmklumpen (orange, rund), helle behauene Blöcke, dunkle Brocken mit rostrotem Erz, gelbe Kristalle, Goldklumpen (nur aus Skripten) | 190–245 |

- **Bauweise** (`rocks.py`): Ein Stein ist eine Menge von Ebenen (`Kit.block`, `round`, `crystal`, `mound`). Das Spielnetz ist seine
  Hülle mit wenigen Ecken; weiche Kanten, Bänke, behauene Flächen, Risse, Moos, Flechten, Schatten und dunkler Fuß stehen in Farbe und
  Normalen des Atlas. Die Unterseite fehlt, die Seiten reichen in den Boden. Neu bauen (~30 s, Python mit numpy, scipy, numba, Pillow):

  ```bash
  PY=python REPO=$PWD scripts/asset-gen/sculpt/rocks/build.sh   # → rocks/out/rocks.glb, nach public/models/buildings/ kopieren
  ```
- **Im Gelände** (`Renderer.buildScatter`, `rockSeat`): Felsen legen sich mit dem Hang schräg und sinken am steilen Hang tiefer ein, damit
  nichts schwebt. An steilen Wänden liegen **keine** Felsen (`BOULDER_SLOPE`: Abfall des Bodens rund um den Stein), nur auf flachen Stellen
  und am Fuß; auf Schneekuppen auch nicht. Dass die Kachel gesperrt ist, zeigt der Felsboden selbst – die Felsen sind reine Deko, die Sperre
  ist das `CLIFF`-Flag der Simulation. **Gipfel** sucht `peakSpot` bis 5 Kacheln um ihre Stelle auf dem Kamm: längs ausgerichtet, nur wo der
  Boden auf beiden Seiten etwa gleich abfällt (`peakSeat`), so tief, dass der Fuß ringsum im Boden bleibt, auf schmalen Kämmen kleiner,
  sonst gar nicht. Dazu Geröll am Fuß der Wände und auf Absätzen (`rubble` in `cliff.js`, ab „mittel“); Maß ist immer die gezeichnete
  Oberfläche (`terrain.surfaceAt`). Haufen folgen dem Hang ebenso und schrumpfen beim Abbau (0,55–1).
- **Winter**: keine eigene Fassung. Der Schnee des Shaders richtet sich hier nach der Normalen-Textur (`normalSnow` in `natureMaterial`),
  liegt also auf Oberseiten und Simsen mit scharfer Kante; auf Rohstoffhaufen nur halb (`uSnowCap` 0,5), am Schacht gar nicht,
  damit die Farbe lesbar bleibt.
- **Schacht**: Steinring und Rohstoffhaufen aus denselben Modellen, der Wimpel nimmt ein Farbfeld am unteren Rand des Atlas (`swatchUv`).
- **Rückfall**: Fehlt die Datei (`?no-models`, Ladefehler), zeichnet das Spiel einfache Vielflächner in Grau bzw. Rohstofffarbe.

## Detailstufen erzeugen

```bash
node scripts/build-lods.mjs                                  # alle Gebäude und Figuren
node scripts/build-lods.mjs public/models/characters/Neu.glb # nur eine Datei
node scripts/build-lods.mjs --ratios 0.5,0.2 --errors 0.01,0.04 datei.glb
```

Vereinfacht wird mit meshoptimizer (`simplifyWithAttributes`, Normalen und UV gewichtet, damit Farben der
Paletten-Textur nicht verrutschen). Skinning bleibt erhalten. Die LOD-Dateien enthalten keine Animationen
und keine Texturbilder – das Spiel nimmt Material und Clips vom Original. Optionen: `--keep-textures` (Stufe behält eine eigene Textur),
`--strict-seams` (UV-Nähte nicht verschieben, sonst Farbstreifen über Inselgrenzen), `--bake` (letzte Stufe mit
Eckfarben, siehe unten), `--out pfad/x.lod{n}.glb`. Gewicht der UV beim Vereinfachen: Gebäude 5, Figuren 2
(`LOD_UV_WEIGHT` überschreibt).

**Fernstufe der Gebäude (lod2, „bake“)**: Die Meshy-Gebäude haben einen Texturatlas mit Hunderten UV-Inseln. Bei
starker Vereinfachung zog meshoptimizer („Permissive“) Kanten über die Inselgrenzen – Streifen in fremden Farben,
besonders an Burg und Dächern, von oben am deutlichsten. Mit `--strict-seams` bleibt das Netz dagegen fast so groß
wie das Original (Burg 12 082 → 7 009 Dreiecke). Darum backt das Skript die letzte Gebäudestufe (Standard
`[0.12, 0.02, 'bake']`): Texturfarbe je Dreiecksecke (etwas zur Dreiecksmitte hin abgetastet, nie auf dem Inselrand,
256er-Verkleinerung, linear), Ecken gleicher Lage und Normale verschmolzen (Nähte verschwinden, harte Kanten
bleiben), dann nach Lage, Normale und Farbe vereinfacht. Die Datei hat `COLOR_0`, kein UV und keine Textur; das
Spiel übernimmt dafür nicht das Material des Originals (`isBakedGeometry` in `assets.js`), die Teamfarbe
(Magenta in den Eckfarben) wirkt trotzdem. Burg: 2 171 Dreiecke mit Streifen → 2 533 sauber, 57 → 53 KB.
Inzwischen ersetzt [lodbake](#detailstufen-neu-aufbauen-lodbake) diese Stufe fast überall durch eine mit eigener
gebackener Textur; die Eckfarben-Variante bleibt Rückfall (`--bake`).

## Figuren: das Manifest

`public/models/characters/manifest.json` ordnet **Rollen** einem **Modell** zu. Fehlt ein Modell oder kann es
nicht geladen werden, nimmt das Spiel die prozedurale Figur (`procedural`), ebenfalls instanziert.

```jsonc
{
  "fps": 24,                         // Abtastrate beim Backen der Animationen
  "models": {
    "Farmer": {
      "file": "Farmer.glb",           // optional, Standard: <Name>.glb
      "lods": 1,                     // Anzahl Farmer.lod1.glb … (Pipeline-Figuren: 1 = Spielmodell)
      "height": 0.95,                // Zielhöhe in Kacheln (1 Kachel ≈ 1 m im Spiel); oder "scale"
      "yaw": 0,                      // Drehung, falls das Modell nicht nach +Z schaut (Bogenmaß)
      "uvGrid": [8, 4],              // Raster für uvCells (z. B. 8×4 Farbfelder)
      "clips": {                     // Spiel-Schlüssel → Clip-Name in der GLB
        "idle": "Idle", "walk": "Walk", "run": "Run",
        "chop": "Chop", "mine": "Pickaxe", "hammer": "Hammer", "build": "Build", "carry": "Carry",
        "attack": "Attack", "shoot": "Shoot", "die": "Death", "sit": "Sit", "ride": "Ride", "cheer": "Cheer"
      },
      "include": ["Axe"],            // starre Teile (Waffen, Hüte), die sichtbar sein sollen; "Modell:Teil" leiht von anderen Modellen
      "team": { "materials": ["Team"] },          // Spielerfarbe: Material-Name, Teilnamen ("parts"), "uvCells" oder "uvRects"
      "tint": { "uvCells": [[0, 1]], "color": "#b08452" }, // zweite Färbung (Berufskittel, Räuber); Farbe pro Instanz überschreibbar
      "mask": ["Farmer.mask.png", null], // Masken-Textur je Stufe (R = Spielerfarbe, G = Tönung); ein Name gilt für alle
      "rim": 0,                      // optional: Randlicht an den Kanten (Standard aus – wirkte als helle Linien)
      "props": { "Axe": ["chop"], "Hammer": ["hammer", "build"] } // Werkzeuge: nur in diesen Clips sichtbar
      // optional: "clipHide" (abgeleiteter Clip ohne eigenen Amboss), siehe „Arbeitsplätze am Gebäude“
    }
  },
  "roles": {
    "serf":                 { "variants": [{ "model": "Farmer", "weight": 1 }, { "model": "FarmerF", "weight": 1 }],
                              "procedural": "serf" },
    "soldier.sword.leader": { "fallback": "soldier.sword" },
    "soldier.heavyCav":     { "model": "Ritter", "seatOffset": -0.26, "clipAlias": { "walk": "ride", "idle": "ride" },
                              "attach": [{ "role": "mount.horse", "offset": [0, 0, 0.1], "scale": 1.06 }] },
    "mount.horse":          { "model": "Horse", "procedural": "horse", "procScale": 1.7 } // Reittier: Sattel im Modell (unten)
  }
}
```

**Varianten:** Eine Rolle mit `variants` wählt je Einheit eine Variante, gewichtet und über einen Hash
der Einheiten-ID. Das wirkt zufällig, bleibt aber über Laden und Wiederholung gleich. Es betrifft nur die
Darstellung, die Simulation kennt keine Varianten. Jeder Eintrag darf Rollenfelder überschreiben (`include`,
`tint`, `clips` …). Fehlt das Modell einer Variante, wird die nächste verfügbare genommen. Helden sind
feste Rollen (`hero.nelia` …) mit eigenen Figuren (Konzeptbögen in `assets-src/characters/<hero>/`, siehe [STIL.md](STIL.md)).

### Varianten und Geschlecht

Jede Variante trägt `"sex": "m"` oder `"f"` (Rollen ohne Varianten optional, z. B. `hero.nelia`; fehlt es, gilt
männlich). Alle Rollen mit Varianten (Leibeigene, alle Berufe, Kanoniere, Schwert-, Speer-, Bogenkämpfer, leichte und
schwere Reiter, Räuber, Bogenräuber) haben genau ein Paar m/f; Hauptleute sind feste männliche Modelle.
Die Wahl steckt in reinen Funktionen in `src/render/variants.js`, die Darstellung, Oberfläche und Ton teilen:

- `figureRole(e, players, UNITS)` – Rolle wie in der Darstellung (`Renderer.roleOf`),
- `figureVariant(manifest, rolle, id)` – derselbe Index wie der Darstellungsschlüssel `<rolle>#<i>` (`pickVariant`),
- `figureSex(manifest, rolle, id)` – `'m'`/`'f'`. Ohne geladenes Manifest (`?no-models`, prozedurale Figuren) `'m'`.

Die Simulation bleibt unberührt (kein Zustand, kein Hash). `Engine.sexOf(e)` liefert der Auswahl `sex`
(einzelne Figur) bzw. `female`/`sex` (Leibeigenen-Gruppe; `sex: null` = gemischt). Daraus folgen:

- **Titel** über `sexKey(key, sex)` (`src/i18n`): weibliche Form unter `<key>.f` – `serfs.one.f` („1 Leibeigene“),
  `foreign.serf.f`, `foreign.worker.f`, `foreign.soldier.f`, `foreign.hero.f`, `prof.<beruf>.f` („Schmiedin“),
  `figure.<gattung>[.f]` (eine Figur einer Truppe, „Schwertkämpferin“; Mehrzahl weiter `line.*`). Gruppen heißen
  immer in der Mehrzahl („3 Leibeigene“), auch gemischt. Ein ausgewählter Arbeiter heißt nach seinem Beruf.
- **Porträt** (`selectionPortrait`): `portraits/serf.webp` / `serf-f.webp`, Arbeiter `worker-<beruf>[-f].webp`;
  gemischte Gruppe: Porträt der Mehrheit (Gleichstand männlich).
- **Stimme** (`GameAudio.voiceOf`): Feld `voice` der Variante, sonst nach Geschlecht – Leibeigene und Arbeiter
  `serf`/`serfF` (auch der Warnruf einer angegriffenen Arbeiterin), Miliz `sword`/`soldierF` (für die Miliz-Sätze
  fehlen Aufnahmen in `soldierF`, sie schweigt dann).

Porträts schneidet `scripts/portraits.py` aus den Vorderansichten (`node scripts/asset-gen/views.mjs <id>` erzeugt
`view-1.png` aus `sheet.png`, nicht in Git): `python3 scripts/portraits.py serf serf-f worker-smith worker-smith-f …`
(Spieler-Blau statt Magenta). Neue Rolle mit Paar: `sex` an beide Varianten, weibliche Namen `<key>.f` in de/en,
Porträts in `WORKER_PORTRAITS` bzw. `PORTRAITS` – `tests/render/figureSex.test.js` prüft das.

**Masken-Textur:** Statt Zellen oder Rechtecken kann eine Bilddatei die Spielerfarbe (Rotkanal) und die
Tönung (Grünkanal) festlegen. Der Shader liest sie je Bildpunkt (`uMaskMap`). Die Pipeline erzeugt sie aus
der Markerfarbe Magenta. Als Liste gilt je Detailstufe eine eigene Datei (Lücken erben die Stufe davor).

**Eigene Darstellung je Stufe:** Bringt eine LOD-Datei eine eigene Textur mit, nutzt das Spiel für diese Stufe
ein eigenes Material (Textur + Maske der Stufe). So kann das Spielmodell flach gefärbt sein, während das
Nahmodell die Detailtextur trägt. Skelett und Animationen teilen sich alle Stufen.

**Werkzeuge mit Clip-Sichtbarkeit (`props`):** Starre Teile (Kind der Hand), die nur in bestimmten Clips
erscheinen. Beim Backen bekommt jedes Werkzeug einen eigenen „Knochen“: die Lage des Werkzeug-Knotens
(darf eigene Animation haben, z. B. zwischen beiden Händen ausgerichtet). In anderen Clips wird er auf
einen Punkt zusammengezogen. Kein Shader-Zweig, keine zusätzlichen Zeichenaufrufe.

**Fertige Figur einbauen:** `node scripts/asset-gen/install-figure.mjs <Ordner> <Modell>` übernimmt Nah- und Ferndatei
(Skelett und Bewegungen nur in der Ferndatei) und trägt Clips und Werkzeuge ins Manifest ein. Das Netz `Load` ist die Last
und nur beim Tragen (`carry`) zu sehen; Arbeiter mit eigener Last tragen den Rohstoff damit sichtbar vom Lager zur Werkstatt.
Steckt die Last im Körpernetz (Knochen `prop_*`, nur in `carry` sichtbar), setzt das Skript `load: true`; bei älteren Figuren von Hand eintragen. Bringt das Gebäude das Werkstück mit (Amboss), braucht die Figur einen Eintrag `clipHide` für `forge` (Vorbild `Smith`).

**Bögen und Armbrüste** sind bei allen heutigen Figuren eigene Teile (`Bow` mit Sehne, `Arrow`, `Crossbow` in `props`). Der Rest dieses Absatzes gilt nur für die älteren Meshy-Fassungen. Dort waren sie Teil des Netzes (kein `props`-Teil, an die Hand gewichtet): Form und Lage
in der Hand kommen aus Konzept und Meshy-Modell. Der Bogen der Bogenschützen und Bogenräuber ist ein flaches, geknicktes
Band ohne Sehne, der Griff sitzt im oberen Drittel. Im Spielmodell (lod1) ist er mit Hand und Körper zu einem Netz
verschweißt, ein sauberer Tausch geht nur über die Rohdateien (`assets-src/`, lokal): Bogen im Nahmodell abtrennen bzw.
Konzept ohne Bogen neu erzeugen, dann einen Bogen als Werkzeug (`TOOLS` in `props.mjs`, Griff in der linken Hand, Wurfarme
quer zur Schussrichtung) über `spec.props` anhängen und `postprocess.mjs` neu laufen lassen. Ausrichtung und Takt des
Schusses regelt das Spiel unabhängig davon (`shots`, unten). Achtung: `assets-src/characters/<id>/` enthält für die
meisten Figuren nur Konzept, `spec.json` und `job.json`; die Meshy-Netze (`rigged.glb`) müssen dafür erst mit
`MESHY_API_KEY` aus den Aufträgen in `job.json` neu geladen werden (`model.mjs`).

**Waffen an der Hand** (`scripts/asset-gen/weapons.mjs`): Meshy liefert jede Figur als **ein** zusammenhängendes Netz
und gewichtet nach Abstand. Wo Klinge, Speer, Bogen oder Werkzeug in der Grundhaltung am Oberschenkel anliegen, folgt
dieser Teil dem Bein; hebt die Figur den Arm (Angriff, Jubeln), wird die Waffe zu einer langen Haut gedehnt und wirkt
zersplittert. Das Skript spielt alle Clips (außer `die`) und repariert nur Hände, an denen etwas mehr als 6-fach reißt:
Die Teile klar an der Hand, weiter vom Handgelenk als die Finger, geben die Achse der Waffe (Hauptachse, zweimal aus
dem Gefundenen verfeinert); von dort sammelt eine Suche über die Oberfläche alles im Radius um diese Achse (höchstens
5 % der Figurenhöhe, nie etwas vom anderen Arm) und bindet es zu 100 % an die Hand. Danach fallen die Dreiecke weg, die
Hand und Körper noch verbinden und sich stark dehnen (Kante > 2,5-fach oder Fläche > 3-fach; am Handgelenk nicht) – die
Schweißnaht zwischen Waffe und Bein. Nur Gewichte und Dreiecksliste ändern sich, Positionen und Speicherformat bleiben.
Nahmodell und Spielmodell, nach `gamemesh/run.mjs` erneut ausführen:

```bash
node scripts/asset-gen/weapons.mjs [Modell …] [--dry]
```

Stand Oktober 2026: 46 Dateien von 27 Figuren angepasst (u. a. Schwertkämpfer, schwere und leichte Reiter, Bogenschützen,
Taran, Orrin, Malvor, Steinmetz, Schmiedin); Figuren ohne Riss bleiben unverändert. Sägewerker und Schmied bleiben im
Meshy-Stand (Bügelsäge zerfiel, der Hammer schwebte); ohne Modellangabe lässt das Skript sie aus.

**Speer als Stange** (`scripts/asset-gen/pole.mjs`): Meshys Speere sind flache, gebogene Bretter, auch an der Hand
gebunden wirken sie seltsam. Das Skript sucht die Waffe wie `weapons.mjs` und schneidet sie heraus: jedes Dreieck mit
einem Waffenpunkt jenseits der Faust (13 % der Figurenhöhe ums Handgelenk – Meshys Faust ist groß), alles nah an der
Achse, an der Faust nur die alten Schaftteile außerhalb der Faust oder an anderen Knochen, lange Splitter von der
Faust zum Fuß und kleine abgetrennte Reste (Speerspitze am Fuß). Entlang derselben Achse setzt es eine runde Stange
(8 Seiten) mit Metallspitze ein, 100 % an der Hand; Farben aus der Textur der alten Waffe (UV), danach wieder
quantisiert. Nah- und Spielmodell:

```bash
node scripts/asset-gen/pole.mjs <Modell> [RightHand]
node scripts/asset-gen/hold.mjs <Modell> [RightHand]
```

**Haltung der Stange** (`scripts/asset-gen/hold.mjs`): Die Meshy-Clips sind für die leere Hand gemacht – beim Jubeln
dreht die Hand so weit, dass der Speer kopfüber hängt, im Angriff schwingt die Spitze nach hinten. Eine feste Haltung
in der Hand passt nicht für alle Clips. Das Skript dreht deshalb nur die Schlüssel der Hand (kleinste Drehung, der Arm
bleibt): Jubeln – Spitze nach oben; Angriff – sobald der Speer nicht mehr aufrecht steht, Spitze dorthin, wohin die
Brust zeigt (Stoß von oben). Clips stehen nur im Spielmodell. Erst `pole.mjs`, dann `hold.mjs`.

Tests: `tests/tools/weapons.test.js`, `characterBake.test.js`, `shooters.test.js`.

**Rollen**, die das Spiel verwendet (Schlüssel werden von hinten gekürzt, bis einer passt:
`soldier.bow.leader` → `soldier.bow` → `soldier`):

| Rolle | Wer |
|---|---|
| `serf` | Leibeigener |
| `worker` | Arbeiter (Kittelfarbe je Beruf über `tint`) |
| `soldier.<line>` / `soldier.<line>.leader` | `sword`, `spear`, `bow`, `lightCav`, `heavyCav`, `cannon` |
| `hero.<id>` | `nelia`, `orrin`, `taran`, `malvor` |
| Gesprächsfigur | Rolle aus `look` der Mission (`serf`, `worker` …) |
| `bandit`, `bandit.bow` | Räuber (neutraler Missionsspieler) |
| `mount.horse`, `crew` | Reittier, Kanonenmannschaft (über `attach`) |

**Animations-Schlüssel** und Rückfälle (fehlt einer, wird der nächste genommen):
`mine → chop → attack → idle`, `build → hammer → chop`, `run → walk → idle`, `carry → walk`,
`shoot → attack`, `cheer/sit → idle`. `die` wird einmal abgespielt und bleibt auf dem letzten Bild.

**Schuss-Clips (`shots`):** Schützen (Bogen, Armbrust zu Pferd, Bogenräuber) spielen im Gefecht den Schuss-Clip in
Schleife – ein Durchlauf je Schuss (Abstand der letzten beiden Schüsse, sonst `cooldown`), der Lösezeitpunkt fällt auf
den Abflug des Pfeils (`syncShot`). Erst im Gefecht, beim Laufen nicht. `shots: { <Animation>: { release, yaw } }` im
Manifest: `release` = Anteil des Clips beim Lösen, `yaw` = Drehung der Figur, damit der Schuss zum Ziel geht – die
Meshy-Bogenschützen stehen seitlich und zielen über die linke Schulter (~95° zur Seite, `aimYaw`, mit der
Clip-Überblendung). `node scripts/asset-gen/shots.mjs` misst beides (Bogen: Hände auf Kopfhöhe am weitesten auseinander,
Ende dieses Auszugs, Richtung Zughand → Bogenhand) und schreibt das Manifest; nach neuen Clips erneut laufen lassen.

## Format für eigene Figuren (Tripo u. a.)

| Punkt | Vorgabe |
|---|---|
| Dateiformat | glTF 2.0 binär (`.glb`), eine Figur je Datei, ein Skelett (`skin`) |
| Achsen | Y nach oben, Figur schaut nach **+Z**, steht mit den Füßen auf y = 0 (Ursprung zwischen den Füßen) |
| Einheiten | Meter; die Größe wird über `height` im Manifest angepasst. **Alle Figuren gleich hoch (0,81 Kachel)** – auch Helden und Hauptleute (kein Rollen-`scale`); gemessen wird das erste Bild von `idle` ohne Werkzeuge (`props`); die Grundhaltung (Bild 0) ist bei Helden und Soldaten gebückt und machte sie früher ~20 % zu groß. Lauftempo: siehe „Lauftempo“ unten |
| Skelett | ≤ 64 Knochen (Humanoid, z. B. Mixamo-/Tripo-Rig), max. 4 Gewichte je Ecke; alle Teile am **selben** Skelett |
| Waffen, Hüte | als eigene Netze an Knochen gehängt (Kind eines Hand-/Kopf-Knochens) oder mitgeskinnt; Namen eindeutig, im Manifest unter `include` |
| Animationen | in derselben GLB, Namen frei (Zuordnung im Manifest). Schleifen (Idle, Walk, Run, Arbeit) nahtlos, 0,6–2 s; Death einmalig |
| Material | ein Material mit Basisfarb-Textur (PNG/JPG, ≤ 2048²; die niedrige Grafikstufe verkleinert beim Laden auf 1024, `characterTexture`), unbeleuchtet wirkende Bemalung ist ok (Licht kommt vom Spiel) |
| Spielerfarbe | **eines** davon: eigenes Material `Team` (empfohlen), eigene Teile (Umhang, Wappen) unter `team.parts`, oder Texturbereiche (`uvRects`). Die Fläche sollte in der Textur mittelhell und wenig gesättigt sein (wird umgefärbt, Helligkeit bleibt) |
| Zweitfarbe | optional wie oben unter `tint` (Kittel je Beruf, Räuberkleidung) |
| Polygone (LOD0) | Leibeigener/Arbeiter ≈ 10 000 Dreiecke, Soldat ≤ 12 000, Held/Reiter ≤ 15 000 (Nahansicht; weiter weg greifen die Detailstufen) |
| Detailstufen | Pipeline-Figuren: lod1 = eigenes Spielmodell (≈ 1 500–2 000 Dreiecke, siehe unten). Sonst per `build-lods.mjs`: lod1 ≈ 35 %, lod2 ≈ 15 %, lod3 ≈ 6 % |
| Texturen in LODs | optional eigene (Spielmodell flach gefärbt); ohne eigene Textur gilt die des Originals (UV müssen dann gleich bleiben – das Skript sorgt dafür) |

Tripo-Ausgabe ist oft hochaufgelöst (20–50 k Dreiecke). Vorher auf das LOD0-Budget reduzieren:

```bash
npx gltf-transform simplify roh.glb mittel.glb --ratio 0.25 --error 0.002
npx gltf-transform optimize mittel.glb public/models/characters/Farmer.glb --compress meshopt --texture-compress false --simplify false
```

## Eigene Figuren erzeugen (Pipeline `scripts/asset-gen/`)

Ablauf: Konzeptbogen → Ansichten → Meshy (Mehransichten → 3D, Auto-Rig, Animationen) → Nachbearbeitung →
Manifest. Alles je Figur unter `assets-src/characters/<id>/`. Stimmen der Figuren entstehen nach demselben
Muster (Ausgangsquelle unter `assets-src/voices/<rolle>/`), siehe [AUDIO.md](AUDIO.md#stimmen):

| Datei | Inhalt |
|---|---|
| `sheet.png` (+ `sheet-vN.*`) | Konzeptbogen, vier Ansichten (Stil: [STIL.md](STIL.md)); ältere Fassungen bleiben |
| `concept.json` | Bildmodell, Prompts, Kosten der Bildschritte |
| `spec.json` | Modellname, Rolle, Polygonzahl, Texturgröße, Höhe, Animations-Satz, Werkzeuge |
| `job.json` | Meshy-Task-IDs (Modell, Rig, je Clip), damit jeder Schritt wiederholbar ist |
| `previews/` | Vorschauen und Spiel-Ausschnitte (WebP) – die Bildersammlung zur Figur |
| `*.glb`, `view-*.png` | Zwischenstände, nicht in Git (aus `job.json` bzw. `sheet.png` wieder erzeugbar) |

Animations-Sätze (Spiel-Schlüssel → Meshy-Bibliothek oder Text → Bewegung) stehen in
`assets-src/characters/animations.json`, das Credit-Budget in `assets-src/credits.json`
(`limit`, oder `ASSET_CREDIT_LIMIT`). Jeder kostenpflichtige Schritt wird vorher gebucht und bricht über der
Grenze ab. Schlüssel: `MESHY_API_KEY`, `OPENROUTER_API_KEY` (oder ein Proxy, der sie ergänzt).

```bash
node scripts/asset-gen/concept.mjs edit|new|female <id> …      # Konzeptbogen (OpenRouter-Bildmodell)
node scripts/asset-gen/views.mjs <id>                          # Bogen → view-1…4.png
node scripts/asset-gen/model.mjs all <id>                      # Meshy: Modell, Rig, Bewegungen, Clips
node scripts/asset-gen/postprocess.mjs <id>                    # → public/models/characters/<Modell>.glb (+ Maske, LODs)
node scripts/asset-gen/render.mjs out.png <glb> [--clip chop --ts 0,0.25,0.5 --team 2f6fd6 --hide Axe]
node scripts/asset-gen/lineup.mjs out.png a.glb b.glb [--px 40]       # nur die Figuren, Spielgröße auf Gras und Erde
node scripts/asset-gen/ingame.mjs [ordner] [--army lightCav1 --march]  # Spiel-Screenshots Desktop + Handy (Trupp, laufend)
```

### Zwei Darstellungen je Figur

Jede Figur hat ein **Nahmodell** und ein **Spielmodell** – mit eigenem Netz und eigenem Aussehen, aber demselben
Skelett und denselben Animationen:

| | Nahmodell (Stufe 0) | Spielmodell (Stufe 1, darunter nur gedrosselt) |
|---|---|---|
| wann | Figur über ~80 px hoch (Zoom „nah“, auch am Handy) | mittlerer Zoom und weiter (Standardzoom: ~25 px) |
| Netz | Meshy 7.1 mit PBR, ~11 000 Dreiecke | das Nahmodell vereinfacht auf ~2 000 Dreiecke ([gamemesh](#spielmodell-aus-dem-nahmodell-gamemesh), Kopf mit ~40 % der Dreiecke), Gewichte exakt vom Nahmodell; nur LightRiderF noch Meshy-Remesh |
| Aussehen | Textur 2048 + Normal-Map, Farben wie von Meshy | Textur 1024 + Normal-Map vom Nahmodell gebacken (MikkTSpace-Tangenten) |
| Datei | `<Modell>.glb` (ohne Animationen) | `<Modell>.lod1.glb` (mit Skelett, Werkzeugen und **allen Animationen**) |
| geladen | erst, wenn eine Figur die Nahstufe bräuchte (heranzoomen, Dialogkamera) | sobald die Rolle auftaucht |

### Spielmodell aus dem Nahmodell (`gamemesh/`)

Der Meshy-Remesh (`<id>_far`) verliert Form: Hutkrempen, Kopfsilhouette und Nase werden eckig, und seine eigene Textur
weicht in Farbe und Licht ab. `scripts/asset-gen/gamemesh/run.mjs` baut das Spielmodell stattdessen aus dem Nahmodell,
mit gleich vielen Dreiecken wie bisher:

1. `simplify.mjs`: Nahmodell nach Lage verschweißen, mit meshoptimizer vereinfachen (`Permissive`, `Regularize`). Der Kopf
   (Skin-Gewicht auf Head/neck) zählt im Fehlermaß ×2,5 und behält so ~40 % der Dreiecke; die Ecken sind Ecken des
   Nahmodells, die Form bleibt.
2. `uv.py`: neue UV mit xatlas, Kopf-Inseln ×1,6 größer (mehr Texel fürs Gesicht).
3. `bake.py` (Blender): Farbe und Normal-Map vom Nahmodell backen (Selected to Active, Käfig 1,5 %; größer gibt dunkle
   Streifen am Bart), Export mit Normalen und MikkTSpace-Tangenten.
4. `assemble.mjs`: Netz und Bilder (1024, JPEG) in eine Kopie von `<Modell>.lod1.glb`; Skelett, Animationen, Material
   und Teamfarbe (Magenta mitgebacken) bleiben, Gewichte vom nächsten Nahmodell-Punkt (`farmesh.mjs`).

```bash
BLENDER=/pfad/blender node scripts/asset-gen/gamemesh/run.mjs Taran Swordsman [--out review/x] [--tris 2000]
node scripts/asset-gen/gamemesh/sheet.mjs …   # Vergleichsbild Nah- / Spielmodell
```

Voraussetzungen: Blender 4.x (headless, Cycles auf der CPU), Python mit `pip install xatlas numpy`. Braucht nur die Dateien
in `public/models/characters/`, keine Rohdateien. ~20 s je Figur, keine Meshy-Credits. Zwischenstände in `review/gamemesh/`.
Ohne Blender-Download (z. B. Cloud-Umgebung): das Python-Modul `bpy` 4.5 aus PyPI (`python3.11 -m venv … && pip install
bpy==4.5.14 xatlas numpy`) und ein kleines Skript `blender`, das `-P <skript> -- …` mit diesem Python ausführt.

**Sonderfälle:** Werkzeugstreifen (Serf, SerfF: Textur 1024×1040, Werkzeug-Netze `*_netz` nutzen die unteren Zeilen) –
`assemble.mjs` legt die neue Textur in das obere Quadrat, behält die Streifenzeilen und staucht die Körper-UV darauf.
Spielmodelle ohne Normal-Map bekommen eine. Werkzeuge im Körpernetz (Schwert, Zange, Armbrust) haben die Gewichte des
Nahmodells; splittern sie in einer Animation, tut das Nahmodell es genauso (Meshy-Rig, z. B. SwordsmanF: Klinge zum Teil am
Oberschenkel) – der alte Remesh verdeckte das durch gemittelte Gewichte.

**Ausrollen (Oktober 2026):** 43 von 44 Figuren (ohne Pferd) haben das neue Spielmodell; jede mit Vergleichsbild Nah / alt /
neu (Spielzoom, Kopf, Seite, Rücken, Gehen und Arbeits-/Angriffsbild) geprüft und stichprobenartig gegengeprüft.
Gewinn vor allem im Gesicht (der Remesh zerschnitt Nasen und Augen) und an Werkzeugen im Spielzoom; Magenta-Sprenkel des
Remesh auf Hosen und Schürzen sind weg. LightRiderF bleibt beim Remesh (die Armbrust zerfällt im neuen Netz in
Splitter). Zusammen 1,7 MB kleiner (36,6 → 34,9 MB für alle Spielmodelle). Übersicht: `docs/img/lod/figuren.jpg`.

**Nahmodell bei Bedarf.** Das Spiel backt die Knochen-Textur aus der Datei mit den Animationen – das ist das
Spielmodell (~0,8 MB statt 0,6 MB + 2,4 MB). Das Nahmodell (2048er-Textur, ~2,2 MB) fordert `requestNearModel`
an, sobald eine Figur dieses Modells die Stufe 0 erreicht; bis dahin zeigt sie auch nah das Spielmodell. Kommt
die Datei an, baut `variantStale` die Darstellung mit beiden Stufen neu (gleiche Knochen-Textur, gleiche Größe –
Maß ist immer das Modell mit den Animationen). Ältere Figuren mit Animationen nur im Nahmodell laden es wie
früher gleich mit. Umstellung bestehender Dateien: `node scripts/asset-gen/anims-to-game.mjs [Modell …]`
(postprocess.mjs ruft es für neue Figuren selbst auf). Dabei rückt das Skript bei animierten Werkzeug-Knoten die
Entquantisierung in einen Kindknoten (`<Teil>_mesh`), sonst überschriebe die Animation sie und das Werkzeug säße
falsch in der Hand. Prüfung: `tests/render/characterBake.test.js` vergleicht für jede Figur die gebackene Pose
des Nahmodells mit dem CPU-Skinning von three.js (Körper exakt, Werkzeuge auch im Spielmodell an derselben Stelle).

Teamfläche: Magenta in der Textur (Manifest `teamMarker: true`), der Shader färbt sie beim Zeichnen in die
Spielerfarbe (`charMarker`, gleiche Regel wie `markerWeight`). Die Lücken zwischen den UV-Inseln sind vollständig
gefüllt, damit beim Verkleinern über Mipmaps keine fremden Farben in die Kanten laufen.

Älterer Weg (ohne `keepColors`, noch im Code): eigenes vereinfachtes Fernmodell aus einem Fernkonzept mit flachen
Eckfarben je Dreieck und Masken-Datei `<Modell>.mask.png`. Für Meshy-7.1-Modelle nicht mehr nötig: Das reduzierte
Nahmodell liest sich in Spielgröße genauso gut und springt beim Umschalten nicht.

**Alter Weg – Kleidung ohne Grün** (`spec.greenToBrown: { hue: 62, maxChroma: 38 }`): Das Konzept bleibt
maßgeblich – Helligkeit, Schattierung und gedämpfte Farben werden übernommen, nichts wird verstärkt. Nur grüne und
olivfarbene Kleidung dreht `postprocess.mjs` im Farbton (Lab) zu Braun, in Nah- und Spielmodell gleich. Grün tarnt
auf Gras und ist eine Spielerfarbe (Blau, Rot, Grün, Ocker); kräftige Farbe gehört nur in die Teamfläche. Kopf und
Haut bleiben unberührt. `postprocess.mjs <id> --game-only --out-dir review/x --spec '{…}'` erzeugt schnell
Varianten des Spielmodells, `lineup.mjs` zeigt Figuren in Spielgröße auf Gras und Erde.

`postprocess.mjs` übernimmt die Clips (nur Drehungen + Hüfte), hält Schleifen auf der Stelle, blendet die
Naht weich und glättet die Normalen (Meshy liefert facettiert). Für das Spielmodell setzt es das Fernmodell
auf die Ruhelage des Nahmodells (gleiche Höhe und Mitte) und überträgt die Skin-Gewichte von den nächsten Ecken
des Nahmodells (`farmesh.mjs`).

**Texturen aus den Dreiecken** (`texraster.mjs`): Jedes Dreieck wird in die Textur gerastert, jeder Bildpunkt weiß
also, zu welchem Dreieck er gehört. Daraus:
- **Teamfarben-Maske:** Dreiecke mit reiner Markerfarbe sind der Keim; angrenzende Dreiecke mit der von Meshy
  abgedunkelten Markerfarbe (Karmin, Weinrot) wachsen dazu (`growMarker`). Rote Flächen ohne Verbindung zur
  Teamfläche bleiben unberührt; Magenta-Sprenkel in anderen Dreiecken werden mit deren Grundfarbe übermalt.
  Inselränder füllen sich aus der eigenen Insel – keine Farbe läuft in fremde Bereiche.
- **Teamfläche des Spielmodells** je Dreieck (als Eckattribut `_TEAM`).
- **Bereiche** (`regions.mjs`): Kopf über die Skin-Gewichte, Gesicht (vorn, unter dem Haaransatz), Haare
  (hinten), Bart (vorn unten, dunkel). `spec.beard = "hair"` gleicht den Bart per Lab-Verschiebung an die
  Haarfarbe an.

Werkzeuge: Zweihändige (`aim` in `spec.props`) werden je Bild ausgerichtet: Stiel von der Brust durch die Hände,
Klinge in Schlagrichtung; einhändige (`aim` = eigene Hand, `hands: 0`) zeigen von der Brust durch die Hand.
Generierte Bewegungen kennen kein Werkzeug, eine feste Lage in der Hand sähe falsch aus.

`spec.json` (Auszug): `model`, `polycount`, `textureSize`, `height`, `animations`, `props`, `far` (Ordner des
Fernmodells), `beard`, `greenToBrown`, `flat` (Palette des Spielmodells), `markerHueMin` (violett verschobene
Teamfläche auf Magenta drehen, z. B. 275 – Nelia). Das Fernmodell hat ein eigenes `spec.json` mit `"rig": false`.

### Checkliste: erfolgreicher Durchlauf (Stand: Meshy 7.1)

Der schlanke Weg, mit dem die Leibeigenen jetzt entstehen (`spec.keepColors`). Billig vor teuer prüfen:
Konzept → Vorschau (`render.mjs`, `lineup.mjs`) → Spiel (`ingame.mjs`). Nach jedem Konzeptschritt gibt der Nutzer frei.

1. **Vorbereitung:** `npm install`; Schlüssel `MESHY_API_KEY`, `OPENROUTER_API_KEY` (oder ein Proxy, der sie
   ergänzt). Budget in `assets-src/credits.json` (`limit`); eine Figur kostet rund 65 Credits.
2. **Konzept** (`concept.mjs new <id> --ref serf,serf_f "…"`, weiblich: `female`): vier Ansichten in A-Pose,
   Magenta nur auf Stoff an **Kopfbedeckung** (Mütze, Haarband – von oben sichtbar) und Halstuch, nicht am Gürtel;
   keine Werkzeuge. Fernkonzept entfällt. Freigabe. Danach `views.mjs <id>`.
3. **`spec.json`** nach Vorlage `assets-src/characters/serf_m/spec.json`: `aiModel: "meshy-7.1"`, `enablePbr: true`,
   `polycount` 11000, `keepColors: true`, `height`, `animations`, `props`, `far: "<id>_far"`, `farTextureSize` 1024.
   Fernmodell: `assets-src/characters/<id>_far/spec.json` = `{ "remeshOf": "<id>", "polycount": 2000, "rig": false }`.
4. **Meshy:** `model.mjs all <id>` (Modell 30, Rig 5, je Clip 3 Credits; Text-Bewegungen hält Meshy nur 3 Tage),
   dann `model.mjs remesh <id>_far` (5 Credits). Jeder Schritt steht in `job.json` und wird fortgesetzt statt neu bezahlt.
   Dauer: Modell ~4 min, Rig ~1 min, Clips je ~1 min.
5. **Nachbearbeitung** (`postprocess.mjs <id>`): Farben und Normal-Map bleiben wie von Meshy; Lücken zwischen den
   UV-Inseln werden vollständig gefüllt (keine hellen Linien beim Verkleinern), Werkzeuge kommen an die Hände.
   Schreibt `<Modell>.glb` und `<Modell>.lod1.glb` und gibt den Manifest-Eintrag aus (`teamMarker: true`: das Spiel
   färbt Magenta beim Zeichnen in die Spielerfarbe, keine Masken-Datei).
6. **Manifest:** Eintrag unter `models`, Rolle unter `roles` – Paare als `variants` (wie `serf`).
7. **Prüfen:** `render.mjs out.png <glb> --clip chop --ts 0,0.3,0.55,0.8 --hide Hammer,Pickaxe` (Werkzeug in der
   Hand?), `render.mjs … --zoom head` (Gesicht), `ingame.mjs <ordner>` (Spielfotos je Zoomstufe, Desktop und Handy).
8. **Tests und Ablage:** `npm test`, `npm run build`, `e2e/figures.spec.js` (mit `PW_CHROMIUM=/opt/pw-browsers/chromium`).
   Vorschauen als WebP nach `assets-src/characters/<id>/previews/`, Herkunft in CREDITS.md.

**Warum so (Vergleich Oktober 2026, gleiche Ansichten):** Meshy 7.1 mit PBR liefert glatte Gesichter und eine
Normal-Map; das ältere Modell ohne PBR zeigte sichtbare Polygone. Ob Meshy direkt reduziert oder erst in voller
Auflösung erzeugt und danach reduziert, macht keinen sichtbaren Unterschied – der direkte Weg ist billiger. Ein eigenes
vereinfachtes Fernkonzept brachte in Spielgröße nichts gegenüber dem reduzierten Nahmodell (die Details stecken in der
Textur). Flache Eckfarben, Grün → Braun und Bart-Angleichung (alter Weg, ohne `keepColors`) gibt es weiter, werden aber
für neue Figuren nicht mehr gebraucht.

**Stolperfallen:**
- Meshy verschiebt Magenta Richtung Karmin – die Maske wächst aus reinen Magenta-Keimen (`growMarker`); mit
  `render.mjs --team` prüfen, ob die ganze Fläche umfärbt.
- Kleine Text-Bewegungen (Hämmern) wirken aus Spielhöhe nicht – dann eine Bibliotheks-Aktion nehmen.
  Generierte Bewegungen kennen kein Werkzeug, deshalb richtet `aim` es je Bild aus: zweihändig läuft der Stiel durch
  beide Handflächen (Handgelenk + 35 % der Unterarmlänge, `palm`), einhändig von der Brust durch die Hand.
- Ruheclip: Bibliothek 0 („Idle“) steht gebückt, 338 („Short_Breathe_and_Look_Around“) aufrecht.
- Meshys Texturen bestehen aus Hunderten kleiner UV-Inseln; ungefüllte Lücken ergeben beim Verkleinern helle Linien.
- Spielmodell **nie mit Textur** (Mipmaps lassen Farbinseln ineinanderlaufen: helle Linien) und **nicht sättigen**
  (aus Oliv wird grelles Grün) – die gedämpften Konzeptfarben übernehmen, nur Grün → Braun.
- Kein Randlicht auf Figuren (wirkte als helle Kanten).
- Ohne echte GPU zeigt das Spiel prozedurale Figuren – Prüfungen mit `?quality=high`. Das Spiel liegt unter `play/`.
- Figuren nur in Spielgröße beurteilen (Lineup, Spielfotos); in der Großansicht fällt Rauschen nicht auf.

Kosten (Stand Leibeigene): Modell 30, Rig 5, je Clip 3, je Text-Bewegung 10 Credits (einmal je Satz, 3 Tage
nutzbar), Fernmodell 30. Eine Figur mit 9 Clips und Fernmodell kostet rund 95 Credits, ein Paar rund 190.
Arbeitsbewegungen: Holzhacken und Spitzhacke als Text-Bewegung, Hämmern aus der Meshy-Bibliothek
(„Heavy_Hammer_Swing“) – Text-Bewegungen fürs Hämmern blieben zu klein, um aus Spielhöhe zu wirken.

## Figuren reparieren (`scripts/asset-gen/sculpt/`)

Behebt Fehler an vorhandenen Figuren ohne Bild-zu-3D-Generator. **Probestand:** Die Ergebnisse liegen nur in `review/sculpt/`
(nicht in Git), im Spiel sind weiterhin die bisherigen Figuren. Netz, Gesicht und Bemalung der Figur bleiben erhalten.

- `repaint.py` + `grade.py`: Farbabgleich mit dem Konzeptblatt (`sheet.png`, Rohdatei). `repaint.py` legt die vier Ansichten auf
  das Modell, `grade.py` misst daran nur, wie weit jedes Material danebenliegt, und verschiebt es als Ganzes. Die Projektion selbst
  wird nicht verwendet, sie hinterlässt Kanten und Flecken.
- `nelia`: verfeinert die Gesichtsdreiecke an Ort und Stelle (Nase glatt, Strähne aus dem Auge, Mund zu öffnen, Lider), gibt Umhang
  und Zopf eigene Knochen, trennt Umhang, Arme und Rumpf in eigene Schalen, ersetzt die Ärmel und ergänzt Finger-Knochen, Schwert
  und Scheide (`Sword` nur im Angriff sichtbar, `Hilt` sonst).
- `smith`: Ellbogen und Handgelenke dort, wo man sie sieht, Hammer starr in der Faust, Schürze am Rumpf, Schmiede-Clip mit
  Amboss und Zange, Kopf als ein starres Stück.
- `moves.py`: die Bewegungen beider Figuren (Stehen, Gehen, Tragen, beim Schmied auch Rennen und Jubeln), gerechnet statt aus dem Generator:
  Füße bleiben am Boden, Arme und Beine per IK. Nur `die` stammt noch aus dem alten Clip.
- `library.py` + `motions.json`: **gemeinsame Bewegungen**. Fast alle Figuren teilen Skelett und Abläufe. Stehen, Gehen, Rennen, Jubeln
  und Schwerthieb sind von Figuren mit passendem Skelett (`Serf`, `Swordsman`) abgenommen und unabhängig vom Skelett gespeichert; `play(J, clip)` setzt sie
  auf jede Figur mit gemessenen Gelenken um. Neue Abläufe in `CLIPS` eintragen.
- `joints.mjs`: misst bei allen Figuren, wie weit Ellbogen und Knie neben dem Körper liegen (Ellbogen über 5 cm = Reparaturfall).
- `mend.py`: allgemeiner Weg für weitere Figuren, Maße je Figur in `FIG`. Verwachsene Stellen zwischen Arm und Mantel werden verdoppelt statt
  gelöscht (`part`), kaputte Ärmel und Werkzeuge neu gebaut (`sleeves`, `stick` bei Orrin). Stand und nächste Schritte: [FIGUREN-UEBERGABE.md](FIGUREN-UEBERGABE.md).
- `fresh/`: **Schmied ganz neu nach dem Konzeptblatt** (`worker_smith`), ohne altes Netz. `head.py`/`body.py` sind die Formen als Volumen,
  `headcol.py`/`bodycol.py` die gerechnete Bemalung, `bake.py` macht daraus ein Netz mit Textur (braucht zusätzlich `bpy`),
  `rig.py` gibt ihm Gelenke, Gewichte, Amboss und dieselben Bewegungen aus `moves.py`.
- `fresh/v3/`: **aktuelle Fassung des neuen Schmieds**, eigenständig (eigenes Skelett, Normal- und Rauheitskarte, gerechnete Schürze aus
  `cloth.py` auf 20 Knochen, Holzkiste beim Tragen). `library3.py` spielt die gemeinsamen Bewegungen ab. Ordner und `motions.json` in ein
  Arbeitsverzeichnis kopieren, dort `SHEET=<sheet.png> bash all.sh`, dann `python clips.py` (→ `smith_v3.glb`); `verify.py`/`check.py` messen Fußrutschen, Hammertreffer und Durchdringungen.

Fallen: Die Knochen der generierten Skelette liegen beim Schmied bis zu 10 cm neben dem Körper. Darum dreht alles um Gelenke, die am
Netz gemessen sind (`J` in `smith.py`/`nelia.py`), und die Gewichte werden daran neu berechnet. Tangenten mitschreiben, sonst wirkt das Gesicht facettiert. Figuren immer in Nahaufnahme aus mehreren Winkeln neben der
heutigen Fassung prüfen.

```bash
pip install numpy scipy numba scikit-image trimesh embreex fast-simplification xatlas pillow opencv-python-headless  # Python 3.11
node scripts/asset-gen/sculpt/extract.mjs Smith <arbeit>                       # Skelett, Clips, Nahmodell
python scripts/asset-gen/sculpt/repaint.py <arbeit> Smith <sheet.png>          # Farben messen ...
python scripts/asset-gen/sculpt/grade.py <arbeit> Smith                        # ... und sanft angleichen
python scripts/asset-gen/sculpt/build.py smith <arbeit>                        # oder nelia
node scripts/asset-gen/sculpt/pack.mjs <arbeit>/smith Smith review/sculpt/SmithPlus.glb
python scripts/asset-gen/sculpt/fresh/bake.py <arbeit> && python scripts/asset-gen/sculpt/fresh/rig.py <arbeit>   # Schmied neu
node scripts/asset-gen/sculpt/pack.mjs <arbeit>/fresh Smith review/sculpt/SmithFresh.glb
```

## Neue Figur einbauen

1. GLB nach `public/models/characters/` legen (Format siehe oben).
2. Im Manifest unter `models` eintragen (Clips, Größe, Teamfarbe) und die Rolle(n) unter `roles` darauf zeigen lassen.
3. `node scripts/trim-animations.mjs public/models/characters/Farmer.glb` – entfernt Clips, die das Manifest nicht nennt.
4. Spielmodell: Pipeline-Figuren (Meshy) mit `BLENDER=… node scripts/asset-gen/gamemesh/run.mjs Farmer --out review/x`
   aus dem Nahmodell bauen, mit `gamemesh/sheet.mjs` gegen das bisherige vergleichen (Spielzoom, Kopf, Animation, Magenta)
   und übernehmen; fremde Figuren `node scripts/build-lods.mjs public/models/characters/Farmer.glb` (`Farmer.lod1…3.glb`,
   `"lods": 3` im Manifest).
5. `node scripts/asset-gen/anims-to-game.mjs Farmer` – Animationen ins Spielmodell, damit das Nahmodell erst bei
   Bedarf geladen wird.
6. Prüfen: `npx vitest run tests/render` (Manifest gültig, Posen stimmen?), Spiel mit `?debug=1&quality=high` öffnen.

## Technik der Figuren

- Beim ersten Auftreten einer Rolle werden alle benötigten Clips mit 24 Bildern/s abgetastet und als
  Matrizen in eine Float-Textur geschrieben (Breite = Knochen × 4, Höhe = Bilder). Das kostet einmalig
  wenige Millisekunden je Modell.
- Teile und Detailstufen werden zu **einem** Netz mit Knochen-Index/-Gewicht je Ecke zusammengeführt
  (starre Teile hängen mit Gewicht 1 an ihrem Knochen).
- Pro Bild schreibt die CPU je Figur nur Matrix, Animationsbild A/B + Mischung und zwei Farben in ein
  InstancedMesh je (Rolle, Stufe). Der Vertex-Shader liest die Knochen per `texelFetch` (WebGL 2).
- Sichtprüfung je Figur (Kugel gegen Frustum), Stufe nach Bildschirmhöhe mit Hysterese,
  Animation ab Stufe 1 ohne Bildmischung, Stufe 3 mit 12 Bildern/s; nie starr (die Pose kommt aus der Textur, Stillstand spart nichts
  und die Figur gleitet).
- Tangenten: Die Normal-Maps sind gegen die MikkTSpace-Tangenten der Datei gebacken; `mergeCharacterGeometry` übernimmt sie, und
  der Shader dreht sie mit den Knochen mit. Ohne sie leitet three.js die Tangente je Dreieck aus Bildschirm-Ableitungen
  her, Gesichter wirken dann facettiert. Teile ohne Tangente (Werkzeuge) bekommen eine neutrale.
- Wechselt eine Figur das Netz (Nah- ↔ Spielmodell), zeichnet das Spiel 0,35 s lang beide: Die kommende Stufe
  zeigt die Bildpunkte unter dem Überblendwert eines 4×4-Bayer-Musters, die gehende die übrigen (`aFade`).
  Ohne Transparenz und ohne Sortierung, kein sichtbares Umschalten.
- Schatten wirft nur Stufe 0; auf der niedrigen Grafikstufe gibt es stattdessen weiche Blob-Schatten.
- Ohne echte GPU (Software-Rasterizer) nutzt das Spiel die prozeduralen Figuren (wenige Dreiecke).

## Gebäude aus den Symbolen (`scripts/asset-gen/building.mjs`)

Vorlagen: das Gebäudesymbol aus dem Atlas (`public/icons/symbols.webp`, z. B. `b-residence`) für den Entwurf und
`assets-src/buildings/style-house.webp` für den Stil (polierte, handgemalte Spielgrafik – nicht Knete, nicht Pastell).
Bildmodell: Seedream 5.0 Flash über `/api/v1/images` (0,02 $ je Bild).

```bash
node scripts/asset-gen/building.mjs concept house   # Konzept → assets-src/buildings/house/concept.png (Freigabe)
node scripts/asset-gen/building.mjs concept house --out x [--model …]   # Variante zum Vergleich, pick house x übernimmt
node scripts/asset-gen/building.mjs model house     # Meshy 7.1, ein Bild → 3D mit PBR (~30 Credits, ~4 min)
node scripts/asset-gen/building.mjs build house     # → public/models/buildings/wohnhaus_<farbe>.glb + .lod1/.lod2
```

- `assets-src/buildings/<id>/spec.json`: `icon` (Atlasname) oder `from` (Ordner der Vorstufe), `file` (Dateiname im
  Spiel), `level` (1–3), `polycount`, `describe` (kurz, englisch, ohne Gebäudenamen – sonst malt das Modell Schrift).
- **Alle Stufen in einem Bild** (`set castle,castle2,castle3`): gleiche Bauweise und gleicher Maßstab, Vorlagen Symbol,
  Stilbild und das fertige Wohnhaus; das Bild (`set-vN.png`) wird in Inhaltsspalten zerlegt (Beschriftungen unter den
  Gebäuden fallen weg) und je Stufe als `concept.png` abgelegt. Stufen im Prompt nach Lage benennen („left building“),
  nicht „Level 1“ – sonst schreibt das Modell Beschriftungen ins Bild.
- **Ausbaumuster** (`SET_PATTERN`, für alle Gebäude gleich): gleiche Grundfläche, gleiche Terrakotta-Ziegel, je Stufe
  ein Geschoss mehr und wertiger – Stufe 1 Holz und Putz, Stufe 2 Steinsockelgeschoss mit Läden und Laternen, Stufe 3
  überwiegend behauener Stein, geschnitzte Balken, kleine goldene Spitzen.
- **Hof-Muster** (`spec.layout: "yard"`, `spec.footprint` aus den Spieldaten): Stufe 1 belegt nur etwa die Hälfte des
  Grundstücks, daneben ein Hof mit passenden Dingen (Kirchhof mit Glocke, Pferde am Stall, Zielscheiben am
  Schießplatz); Stufe 2 drei Viertel, Stufe 3 alles. So wird der Ausbau auch von oben deutlich. Grundstücksboden
  ebenerdig (festgetretene Erde), keine erhöhte Platte. `cut a,b,c set-vN.png` schneidet einen gewählten Satz erneut aus.
- **Einheitliche Dächer:** `build` färbt Blau (Schiefer aus den Symbolen; Blau ist Spielerfarbe) zu Terrakotta
  (`blueToTerracotta`, abschaltbar mit `spec.keepBlue`). `spec.rotate` dreht ein Modell um die Hochachse, falls Meshy
  den Eingang nicht nach vorn legt (vorher mit `render.mjs <raw.glb>` prüfen: Ansicht 1 = vorn).
  Das Spiel skaliert jedes Modell auf seine Grundfläche; die Höhe ergibt sich nur aus den Proportionen des Konzepts –
  deshalb Geschosse benennen, keine Zahlen. Einzelstufen (`concept`) nutzen `LEVEL_RULES` und `from` (Vorstufe).
- Feste Regeln im Prompt: freigestellt, kein Boden und keine Bodenplatte, kein Rauch, keine Schrift, nur eine Tür,
  ein Wimpel in Magenta (Teamfarbe).
- Teamfarbe: `build` färbt den Wimpel je Spielerfarbe um (Blau, Rot, Grün, Ocker) und schreibt vier Dateien.
  Lücken zwischen den UV-Inseln werden gefüllt.
- Einbinden: `BUILDING_ASSETS` in `src/render/assets.js` (Typ → Datei je Stufe) und `OWN_BUILDING_MODELS` (eigene
  Modelle stehen ohne den grauen Steinsockel, den das Spiel unter prozedurale Gebäude legt).
- Detailstufen: `build` schreibt `.lod1`/`.lod2` mit `build-lods.mjs`; danach `lodbake.mjs <name> --out review/lodbake` und
  je Stufe mit `lodbake/sheet.mjs` entscheiden (lod2 neu fast immer; lod1 neu nur bei Rissen/Fremdfarben in der alten oder
  starker Reduktion), gewählte Dateien nach `public/models/buildings/`.
- Prüfen: `node scripts/asset-gen/ingame.mjs <ordner> --build residence --levels 3` stellt Stufe 1–3 nebeneinander.
- Alle Konzeptbilder samt Vorgängerfassungen bleiben in `assets-src/buildings/<id>/` (Artwork-Ablage).
- **Zwei Ansichten:** `back <id>` erzeugt eine Rückansicht (`concept-back.png`); `model` schickt dann beide Bilder an
  `multi-image-to-3d` (gleicher Preis, echte Rückseite). Meshy dreht solche Modelle um 90°, `build` gleicht das aus.
  Passt die Rückansicht nicht zur Vorderansicht (anderes Seitenverhältnis), nur aus der Vorderansicht bauen.
- **Ohne Wimpel** (`spec.banner: false`): Ruinen und neutrale Objekte. **Ohne Symbol** (kein `spec.icon`): Bild 1 bleibt
  leer, die Beschreibung trägt allein (Brücke, Lagerfeuer).
- **Einpassen im Spiel:** je Achse auf die Grundfläche; Modelle in Kacheln (`OWN_BUILDING_ZERO`) stehen in eigener Größe, Burg und
  Kanonenturm reichen 0,1 Kacheln in den Boden (`OWN_BUILDING_SINK`; ohne Bodenplatte),
  Bergwerke siehe unten.
- **Baustelle und Trümmer** (`scaffolding`, `stage_A`–`stage_C`, `destroyed`): eigene bemalte Modelle ohne Detailstufen, beim Start geladen.
  Die drei Bauphasen zeigen dasselbe Haus; sie werden nach der kürzeren Seite eingepasst, damit die Ecken auch auf 4×3 stehen bleiben.
  Der Trümmerhaufen wächst mit dem Bauplatz.
- **Sonderfälle:** Brücke (`bridge`) als ganzes Modell, nur der Mittelteil wird gestreckt (`bridgeAssetModel`);
  Ruinen je Typ (`RUIN_ASSETS`: `village_ruin`, `house_ruin`, sonst Trümmer); Siedlungsplätze (nur dort darf ein
  Dorfzentrum stehen) zeigen die Dorfzentrum-Ruine – wie im Vorbild ein verlassenes Dorfzentrum zum Wiederaufbau; Lagerfeuer (`campfire`) mit Flammen als
  Partikel. Alle werden bei Bedarf nachgeladen. Die Fahnen der Brücke wehen, die Mitte streckt sich auf 2 bis 9 Felder
  (Punkte dafür als Kommazahlen, `floatGeometry`; gepackte Werte rissen ab 8 Feldern). Ruinen und Lagerfeuer behalten ihren Boden bei y = 0,
  werden aber mit dem Platz skaliert. Zerstörte Gebäude rauchen, bis die Ruine verschwindet; Siedlungsplätze und Grundmauern in Missionen nicht.

### Händlerkarren (`sculpt/cart/`)
Orrins Karren, reine Zierde: Wegpunkt einer Mission in `landmarks`. Zwei Modelle mit je drei Stufen: `"model": "cartBroken"` (`cart_broken*.glb`, Kapitel 1)
mit gebrochenem Rad auf der Seite von Fass und Säcken – Lücke in der Felge, zwei Speichen ab, eine angebrochen, der Reifen aufgesprungen, Bruchstücke am
Boden, der Karren neigt sich um 3,5° –, und `"model": "cart"` (`cart*.glb`, Kapitel 5), repariert mit zwei heilen Rädern.
Vollständig per Programm gebaut und bemalt, mit dem Baukasten der Gebäude (`buildings/new/_base/blib`):
- `paints.py` Farben (Felgen, Reifen, Dauben, Plane mit Flicken und Knopf-Zeichen, Bänder, Knöpfe), `cart.py` Form, Stufen, gebackene Farbe,
  Relief und Lichtmaske (nur die Laterne leuchtet), `pack.mjs` packt nach GLB (Meshopt, WebP). `build.sh` macht alles in unter einer Minute und
  kopiert nach `public/models/buildings/`: `PY=<python> scripts/asset-gen/sculpt/cart/build.sh [broken]` (Python mit numpy, scipy, numba, pillow, xatlas, trimesh,
  embreex). `cart.py draft` zeigt nur die Form, `quick` backt grob.
- Maße in Kacheln, Mitte des Karrens im Ursprung, Boden y = 0, Deichsel nach +x. Ein Netz, ein Material (ein Zeichenaufruf).

| Stufe | Dreiecke heil / gebrochen | Datei heil / gebrochen | Textur |
|---|---|---|---|
| Original | 8.168 / 8.874 | 298 / 315 KB | 1024 Farbe und Relief, 256 Maske |
| lod1 (ab ~24 Kacheln, niedrig ~16) | 4.211 / 4.423 | 59 / 68 KB | die des Originals |
| lod2 (ab ~45 Kacheln) | 1.905 / 2.009 | 45 / 48 KB | eigene 256er |

Im Spiel (`src/render/cart.js`): jedes Modell nur geladen, wenn die Mission es hat; bis dahin steht ein einfacher Platzhalter aus dem Code da. Material, Schnee
und Nebel wie bei den Häusern. Unter der Plane und auf der Theke liegt kein Schnee (`sheltered`, je zusammenhängendem Stück), ebenso auf dem gebrochenen Rad und seinen Teilen – im Weiß wären sie sonst nicht zu sehen. Ringsum bleiben
Büsche und Gras weg (`clearCart`); der Karren folgt der Neigung des Bodens.

### Bergwerke in der Landschaft

Nur Darstellung (`src/render/mineGround.js`); Simulation, Begehbarkeit und Kartenhöhen bleiben unberührt. Alle vier Bergwerke
(Lehm, Schwefel, Stein, Eisen) sind **Gruben** mit einem echten Loch im Gelände:
- `src/render/buildingData/<modell>.pit.json` enthält `outline` (Umriss des Lochs in Feldern ab Platzmitte, höchstens 1,45 weit).
  Boden des Modells bei y = 0, Schacht darunter; der Rand des Modells überdeckt die Schnittkante.
- Offen, sobald der Baukörper steht; neuer Umriss beim Ausbau, zu nach dem Abriss. Leere Schächte zeigen eine Markierung auf ebenem Boden.
- **Technik:** Unter der Grube werden die groben Dreiecke feldweise herausgenommen und durch ein Bodenstück mit Loch und
  demselben Material ersetzt. `Terrain.heightAt()` liefert weiter den geschlossenen Boden (Auswahl, Bauvorschau, Figuren am Rand);
  tiefer liegende Arbeitsplätze geben ihr `y` selbst an (Rampe in `stone_mine3`).
- **Am Ufer** läge der Schacht unter der Wasserfläche: Ein unsichtbarer Deckel mit dem Umriss des Lochs (nur Tiefenpuffer, `lid()`)
  hält das Wasser aus dem Bild.

### Detailstufen neu aufbauen (`lodbake/`)

Die Meshy-Gebäude sind aus einem Bild geschätzt: Auch ebene Wände sind im Netz leicht wellig, und der Texturatlas hat
Hunderte Inseln. `build-lods.mjs` muss die Inseln schonen und verschmiert sonst Farben (Risse, fremde Flecken, besonders
bei stark reduzierten Modellen wie der Burg). `scripts/asset-gen/lodbake/lodbake.mjs` baut die Stufen neu auf und backt
die Textur darauf:

1. `lowmesh.mjs`: Original nur nach Lage verschweißen, Quadrik-Vereinfachung mit verschobenen Ecken (meshoptimizer
   `simplifyWithUpdate`), echte Wimpelflächen (Teamfarbe) gesperrt.
2. `uv_xatlas.py`: neuer UV-Atlas (xatlas).
3. `bake.py` (Blender): Farbe (lod1 auch Normal-Map) vom Original backen, Käfig knapp über dem Vereinfachungsfehler
   (größer: Strahlen treffen Nachbarteile).
4. `finalize.mjs`: Lücken im Atlas füllen (sonst läuft Schwarz über die Mipmaps in die Kanten), Magenta außerhalb der
   Wimpel löschen, JPEG oder WebP, meshopt.

Budget nach Bildschirmgröße beim Umschalten (38 / 72 Kacheln, auf „niedrig“ ab 21, Retina doppelt): Formfehler ≤ 1,5 px
(`PX_ERR`), lod1 ≤ 40 % der Dreiecke, lod2 so viele Dreiecke wie die bisherige lod2 (sonst 35 %), Textur ~3,5 Texel je
Pixel Modellhöhe (lod1 ≤ 512 + Normal-Map 256, lod2 ≤ 256). Jede Stufe bringt damit ihre eigene Textur mit.

```bash
BLENDER=/pfad/blender node scripts/asset-gen/lodbake/lodbake.mjs castle house --out review/lodbake
node scripts/asset-gen/lodbake/lodbake.mjs all --out review/lodbake            # alle in OWN_BUILDING_ASSETS
node scripts/asset-gen/lodbake/lodbake.mjs tree_oak --levels lod3:250:128 --fp 2,2   # Stufen von Hand
node scripts/asset-gen/lodbake/sheet.mjs out.png --fp 3,3 "Original=public/models/buildings/house.glb" "neu|lod2=review/lodbake/house.lod2.glb"
node scripts/asset-gen/lodbake/withmat.mjs house.glb house.lod1.glb alt1.glb   # alte lod1 mit dem Material des Originals (zum Vergleich)
```

**Im Spiel:** Eine Stufe mit eigenem `material.map` behält ihr Material (`hasOwnLook`, `shareMaterials` in
`src/render/assets.js`) und gilt wie die Eckfarben-Stufe als eigenständig: Die texturierte lod2 steht für das Gebäude,
solange das Original lädt (`standalone`, `assetState` = 1). Teamfarbe: `teamMaterial` klont je Ausgangsmaterial und
Spielerfarbe, wirkt also auf jede Stufe mit Magenta in ihrer Textur (`finalize.mjs` löscht Magenta außerhalb der Wimpel).

**Entscheidung je Gebäude und Stufe (Oktober 2026):** Jede Stufe jedes Gebäudes per Vergleichsbild (Original / alt / neu
in Spielzoom, Nahaufnahme und Wechselgröße, SSIM, Dreiecke, KB) nach festen Kriterien (Risse, fremde Farbflecken,
verlorene Teile, Back-Flecken, Ähnlichkeit in Wechselgröße, Kosten) entschieden und stichprobenartig gegengeprüft:
- **lod2: 58 von 61 neu.** Erster Versuch mit ≤ 25 % (max. 2 000) Dreiecken verlor oft gegen die alte Eckfarben-Stufe
  (Form ging stärker verloren, als die Textur gewann); mit gleich vielen Dreiecken wie die alte lod2 gewinnt die neue fast
  immer (SSIM in Wechselgröße +0,02 bis +0,13, keine zerfetzten Dachfacetten und Magenta-Flecken mehr), +15–25 KB je
  Datei. Alt blieben smithy2, stable2, weather_plant (gleichwertig, aber größer).
- **lod1: 9 von 61 neu** (castle, castle2, village, village3, bank2, clay_mine, iron_mine, tower2, clock): wo die alte Stufe
  Risse oder verschmierte Atlasfarben hat oder stark reduziert ist. Sonst ist die alte lod1 (~50–80 % der Dreiecke mit der
  vollen Textur des Originals) in Wechselgröße näher am Original (SSIM 0,05–0,15 höher) – die neue wäre nur ein Tausch.
- Tabelle aller Entscheidungen mit Begründung im Pull Request (better-model-reduction), Übersicht `docs/img/lod/gebaeude.jpg`.

Instant Meshes (Quad-Remesh) und Blender-Decimate waren schlechter.

**MikkTSpace-Tangenten für Gebäude und Bäume** (gltf-transform `tangents()` mit `mikktspace`, wie bei den Figuren):
geprüft an Burg, Wohnhaus und Eiche – auch in der extremen Nahaufnahme kein sichtbarer Unterschied (SSIM ≥ 0,995), aber
+10–14 % Dateigröße. Die Normal-Maps der Meshy-Gebäude sind schwach und die Flächen meist eben; der Natur-Shader verwirft
Tangenten ohnehin (`bareParts`). Nicht übernommen.

### Relief und Lichtmaske (`relief/`)

Die Bauskripte malten nur feine Körnung ins Relief-Bild; Kanten, Fugen und Ziegelreihen fehlten darin, aus Spielhöhe war es unsichtbar.
`scripts/asset-gen/relief/` rechnet die Bilder fertiger Modelle neu. Netz, Knoten, Teamfarbe und bewegliche Teile bleiben unverändert.

```bash
scripts/asset-gen/sculpt/kit/setup.sh /tmp/venv                                   # einmal: Python mit Embree
PY=/tmp/venv/bin/python node scripts/asset-gen/relief/relief.mjs house farm       # oder all; ~30 s je Modell, vier zugleich, alle ~9 min
```

- **Höhenbild aus der echten Form:** Von jedem Texel tasten Strahlen die Umgebung ab (Umkreis 0,03 und 0,10 Kacheln). Daraus werden runde Kanten
  und Fugen im Relief, dunkle Fugen und helle Kanten in der Farbe. Aufgemalte Maserung zählt über ihre Helligkeit mit.
- **Aus Spielhöhe wirkt vor allem:** Schatten unter jeder Ziegel- und Strohreihe und unter der Traufe, dazu bei Ziegeln und Steinen je Stück eine eigene leichte
  Neigung und Helligkeit. Feines Relief allein sieht man dort nicht.
- **Warm und satt bleiben:** Jedes Material behält seine mittlere Helligkeit. Auf roten Ziegeln sind Fugen schwächer und rotbraun (`ROOF`), auf Schiefer und
  Stroh deutlich schwächer (`SLATE`, `STRAW`). Einlagige Planen zählen mit ihrer helleren Seite, Blätter werfen keinen gemalten Schatten.
- **Modelle, die schon gut wirken**, stehen in `GENTLE` mit ihrem Anteil (Lager und Markt 0,3; Wetterturm 0,5). Falsch erkanntes Licht steht in `DARK`.
- **Neues Gebäude:** ins Spiel eintragen, Skript laufen lassen, in der Schau-Mission (`?mission=showcase`) nah und aus Spielhöhe ansehen, auch im Regen.
- **Maske** (`mask`, 512er-Bild, in glTF das Bild für Metall und Rauheit): Rot = gibt Licht, Grün = Rauheit, Blau = Metall. Das Skript erkennt Scheiben
  (heller Kern, orangefarbener Rand), Glut, Lampen und Buntglas an der Malerei. `snow.js` liest Rot; ohne Maske gilt die Erkennung nach Farbe.
  „Niedrig“ lässt die Maske weg (`teamMaterial`). Ruinen und Brücke haben Relief, aber keine Maske; Baustufen, Gerüst, Lagerfeuer und Kanone sind unverändert.
- **Stufen:** lod1 teilt die Bilder des Originals; eigene Bilder (Burg-lod1, alle lod2) bekommen dieselbe Farbänderung, lod1 dazu Relief (halbe Größe) und Maske.
- Alle Bilder sind WebP, das gleicht die Zusatzbilder fast aus. Stärken stehen oben in `relief.py`.
- **Nie zweimal anwenden:** Fertige Dateien tragen `asset.extras.relief`; das Skript holt den Ausgangsstand dann aus Git (`--ref`).

### Fahnen heraustrennen (`flags/`)

Alle Fahnen drehen sich in den gemeinsamen Wind (`src/render/wave.js`); dafür braucht das Tuch einen eigenen Knoten `flag` mit `extras.wave`.
Bei Burg, Türmen und Lehmgruben steckte es im Netz des Hauses.

```bash
node scripts/asset-gen/flags/flags.mjs [name…] [--check]   # Tabelle WELDED im Skript, fertige Modelle werden übersprungen
```

- Das Skript findet das alte Tuch an der Teamfarbe und ersetzt es durch das Tuch der übrigen Häuser: gleiche Stelle und Größe, Farbe aus der eigenen
  Textur. Am Wach- und Ballistenturm war es mit dem Mast verschweißt; dort schließt es den Schnitt mit Holz.
- Nahmodell und lod1 bekommen den Knoten (ein Zeichenaufruf mehr). Im Fernmodell bleibt das Tuch ein loses Stück im Netz, `prepareFarFlags` findet es.
- Den Takt gibt der Fuß des Mastes vor, darum schwingen nahe und ferne Fahne gleich. `relief.mjs` ruft das Skript selbst auf.

### Bewegliche Teile (Flügel, Räder, Wetterhahn)

Jedes bewegliche Teil ist ein eigener Knoten im Modell und trägt seine Bewegung in den `extras`, siehe [Leben im Gebäude](#leben-im-gebäude).
Der Renderer dreht die Knoten mit der Animationszeit (`src/render/movingParts.js`) – bei Pause und auf Baustellen stehen sie, bei zuletzt gesehenen
Feindgebäuden auch. Die alte Schneidetabelle für Meshy-Modelle aus einem Netz (`MOVING_PARTS`) gibt es nicht mehr.

### Arbeitsplätze am Gebäude

Eine Datei je Modell (Stufe): `src/render/buildingData/<name>.spots.json`, wichtigster Platz zuerst (`x`, `z` in Kacheln von
der Mitte des Grundstücks, `y` über dem Boden, `yaw`, `clip`). Ein weiteres Gebäude braucht
1. diese Dateien aus dem Gebäudebau (kein Eintrag im Code, `buildingData.js` liest den Ordner),
2. Modelle in Kacheln: Mitte im Ursprung, Boden bei y = 0, rund 0,92 × Grundstück breit
   (`tests/render/workSpots.test.js` prüft das), und die Namen in `OWN_BUILDING_ZERO` (`assets.js`): Solche Modelle zeichnet
   `fittedModel` unverändert in eigener Größe, darum dürfen Fahnen und Flügel über das Grundstück ragen.

Bringt das Gebäude das Werkzeug mit (Amboss), leitet das Manifest einen Clip ab, in dem die Knochen der Figur
verschwinden: `"clips": { "forge": "forge" }` und `"clipHide": { "forge": { "from": "hammer", "bones": ["anvil", …] } }`.
Genauso lässt sich ein eigenes Teil aus `props` weglassen (`"bones": ["Work"]`: Zähltisch, Kessel, Sägebock, Steinblock).
Er wird beim Backen erzeugt und kostet nur Zeilen in der Knochentextur. Plätze mit einem solchen Clip bekommen nur Figuren, die
ihn haben, darum tragen ihn auch die Frauen dieser Berufe, die noch kein eigenes Werkstück haben. Am Amboss der Schmiede, an
Sägebock, Steinblock, Ziegeltisch, Zähltisch und Kessel steht in der Datei darum `forge`, nicht `hammer`.

### Leben im Gebäude

Neue Modelle liefern bewegliche Teile als eigene Knoten (Ursprung im Drehpunkt), das glTF-Feld `extras` sagt, wie sie sich
bewegen. Muster: die Schmiede (`scripts/asset-gen/sculpt/buildings/new/smithy_text/`).

| `extras` | Wirkung |
|---|---|
| `wave: { dir, amount }` | Fahne, Tuch: weht im Vertex-Shader (`wave.js`), auch im Schatten. `dir` zeigt zum freien Ende, `amount` in Kacheln. Knoten namens `flag…` oder `banner…` drehen sich um die Stange in den gemeinsamen Wind, alles andere (Wäsche, Markisen) wird nur zur Seite gedrückt; Böen verstärken beides. In der Fernstufe (ein Netz) findet `prepareFarFlags` die Fahne am Ort der nahen und lässt sie genauso wehen |
| `turn: { axis, speed }` | dreht stetig (Bogenmaß je Sekunde): Flügel, Räder |
| `swing: { axis, angle, speed }` | pendelt um ± `angle`: Blasebalg, Glocke, Schild |

Mit `"when": "work"` läuft ein Teil nur, solange jemand im Gebäude arbeitet, mit weichem An- und Auslauf. Achsen gelten im
eigenen Raum des Knotens.
Komprimiert wird das Netz in einem Kindknoten (`<teil>_mesh`), sonst landet die Skalierung der Komprimierung im bewegten Knoten.

Feuer, Rauch, Dampf, Funken, Glühen und Wasserstrahlen kommen aus `src/render/buildingData/<name>.effects.json` (Achsen und Maße wie bei den
Arbeitsplätzen, `size` in Kacheln, `when` wahlfrei) über die vorhandenen Partikel (`buildingEffects.js`, `effects.js`); im Modell
liegt nur die Glut. Funken an einem Arbeitsplatz sprühen genau beim Hammerschlag der Figur dort, ohne Figur in Abständen.
Ein `smoke`-Ort ersetzt den Eintrag in `CHIMNEY` (`Renderer.js`). `glow` nimmt eine `color` (Wetterkraftwerk: kühl weiß). `water` (Brunnen) fliegt als
Wurfbogen von `x, y, z` in Richtung `dir` nach `to`. Lagerfeuer und Ruinen haben eigene Dateien (`campfire`, `house_ruin`, `village_ruin`, `destroyed`).

Alles folgt der Spielzeit und steht in der Pause still. Außerhalb des Bildes, im Bau und bei nur erinnerten Feindgebäuden bewegt sich
nichts, in der Fernstufe bleibt nur der Rauch. Die Grafikstufe dünnt die Partikel aus, „Niedrig“ lässt `glow` weg. Beschädigte
Gebäude unter 50 % zeigen nur noch Rauch und Brand des Schadens. Jeder bewegte Knoten kostet je
sichtbarem Gebäude einen Zeichenaufruf, mit Schatten zwei (große Schmiede mit Fahne und Blasebalg: vier). Darum sparsam: ein bis drei Knoten.

## Pferd (Reittier)

Alle Reiter (leichte und schwere Reiterei, Hauptleute) sitzen auf `Horse` (Rolle `mount.horse`, als `attach` der
Reiter-Rollen). Modell aus der Figuren-Pipeline (Meshy 7.1, `assets-src/characters/horse/`), **Rig von Hand in der
Meshy-Oberfläche** (die Schnittstelle riggt nur Menschengestalten), **Bewegungen selbst geschrieben**:

```bash
node scripts/asset-gen/horse.mjs                    # rigged.glb → Horse.glb (Nahmodell) + Horse.lod1.glb (Spielmodell, Clips)
node scripts/asset-gen/horse.mjs --preview out.glb  # nur Rig + Clips (für render.mjs … --clip gallop --ts 0,0.25,0.5 --az 1.57)
```

- **Knochen** (`RIG` in `horse.mjs`): Meshy nennt sie `Bone_000`…`Bone_064`; zugeordnet nach Lage und Hierarchie –
  Wurzel/Becken `Bone_000/001`, Rücken `Bone_010` (davor `009`, `008`), Schweif `Bone_007`→`002`, Hals `Bone_040/039/038`,
  Kopf `Bone_037`, Ohren `Bone_062/064`; Beine (Schulter/Hüfte, Ellbogen/Knie, Vorderfußwurzel/Sprunggelenk, Fessel, Huf):
  links vorn `033, 047, 046, 045, 044`, rechts vorn `035, 054, 053, 052, 051`, links hinten `022…018`, rechts hinten
  `016…012` (+x ist die linke Seite des Pferds). Steigbügel, Zügel und kleine Nebenäste bleiben starr.
- **Clips:** `idle` (4 s: Atmen, Kopf schaut umher, Schweif schlägt, Ohren zucken), `walk` (Viertakt-Schritt, 0,75 s,
  1 Einheit/s), `gallop` (Dreitakt-Galopp mit Schwebephase, 0,5 s, 3,4 Einheiten/s; Manifest-Schlüssel `run`), `die`
  (knickt ein, kippt zur Seite). Gangarten, Hufbahnen und Körperkurven in `scripts/asset-gen/gait.mjs`.
- **Beine per IK:** Je Bild bekommt jeder Huf ein Ziel – in der Standphase gleitet er linear mit der Bodengeschwindigkeit
  nach hinten (kein Rutschen), in der Schwungphase hebt er im Bogen ab. Ein kleiner Löser (gedämpfte kleinste
  Quadrate in der Seitenebene) setzt Schulter/Hüfte und die Gelenke so, dass der Huf trifft und die Gelenke nah an
  einer Wunschbeugung bleiben (Vorderfußwurzel klappt nach hinten, Sprunggelenk nach vorn, Fessel und Huf rollen ab).
  Der Huf steht in der Standphase flach. Weil die Vorderbeine in Ruhe fast gestreckt sind, geht der Rumpf im Schritt und
  Galopp etwas tiefer.
- **Tempo:** `stride` im Manifest (Modelleinheiten/s je Clip-Schlüssel) ersetzt die Messung (`strideSpeed` wird bei
  vier Hufen ungenau). Das Abspieltempo des Reiters und des Pferds richtet sich nach dem Pferd (`Variant.moveSpeed`).
  Die Reiterei schreitet bis 1,3 Kacheln/s und galoppiert ab 1,7 (`cavalryGait`, dazwischen bleibt die Gangart).
- **Sattel:** `saddle: { bone, at }` – Sattelpunkt in Modellkoordinaten am Rückenknochen. Daraus Sattelhöhe (Welt)
  und je gebackenem Bild das Heben/Senken (`saddleTrack`); der Reiter folgt dem Rücken. Sitzhöhe des Reiters = Sattel
  × Maßstab des Anhangs + `seatOffset` der Reiter-Rolle (−0,26: Gesäß im Sattel, Füße darunter). Größe: Pferd 1,1 Kacheln
  bis zu den Ohren (schwere Reiterei ×1,06), Figuren 0,81.
- **Angriff im Sattel:** Die Meshy-Angriffe der Reiter sind im Stehen aufgenommen (Hüfte dreht bis ~40°, Beine stehen) –
  auf dem Pferd saßen Reiter damit quer. `node scripts/asset-gen/ride-clips.mjs` schreibt je Reiter-Figur den Clip
  `rideAttack` (Oberkörper aus `attack`, Hüfte und Beine aus der Reitpose, Brustdrehung auf 30 % gedämpft); die
  schwere Reiterei nimmt ihn für `attack`/`shoot`, Jubeln wird zur Reitpose. Prüfung: Hüfte und Brust weichen in keinem
  Sattel-Clip mehr als 25° vom Pferd ab (`mount.test.js`, `CharacterSystem.facing` im E2E).
- **Schuss im Sattel:** Die leichten Reiter tragen eine Armbrust (rechte Hand); ihr Meshy-`attack` reißt sie über den Kopf.
  Dasselbe Skript schreibt `rideShoot` (2 s): Reitpose, die Arme heben die Waffe per IK vor das Gesicht, sie zeigt nach vorn
  (leicht abwärts), die linke Hand stützt den Schaft, Rückstoß beim Lösen (50 %), dann sinkt sie wieder. Die Lage der Waffe
  in der Hand misst `heldAxis` aus den Ecken an der Hand (Mitte → Schaft, Streuung quer → Bogen der Armbrust). Rollen
  `soldier.lightCav*`: `shoot → rideShoot`. Der Pfeil startet auf Sitzhöhe (`variant.seat` + 0,6).
- **Sitz neben dem Pferd:** Die Meshy-Reitpose (`ride`) saß seitlich versetzt (±4 cm), teils 5 cm zu tief, und Knie und Füße
  steckten 5–7 cm im Pferdeleib (Figuren 0,81 hoch, das Pferd 0,4 breit). `ride-clips.mjs` richtet vor `rideAttack` den
  Clip `ride` ein (`fitSeat`/`applySeat`, Spielmaße aus dem Manifest, Rumpf des Pferds als Querschnitt je Höhe und Länge,
  `barrel`): Hüfte mittig über dem Sattel, Hüftgelenke `SEAT_LIFT` (2 cm) darüber; je Bein liegt das Knie seitlich am Rumpf
  vor der Hüfte, der Unterschenkel hängt an der Flanke herab, der Fuß behält seine Lage. Der Abstand zur Flanke wächst, bis
  unter dem Sattelpolster (`PAD`) keine Bein-Ecke mehr im Pferd liegt (98,5-%-Quantil, einzelne Riemen zählen nicht), für
  beide Beine gleich. Wiederholbar: ein zweiter Lauf ändert nichts. Prüfung: `tests/render/shooters.test.js`.
  Vorschau Reiter auf Pferd: `node scripts/asset-gen/render.mjs out.png public/models/characters/LightRider.lod1.glb
  --mount public/models/characters/Horse.lod1.glb --clip rideShoot --t 0.4`.
- **Teamfarbe:** Satteldecke in Magenta (`teamMarker`). Magenta-Sprenkel von Meshy außerhalb der Decke (Mähne,
  Schweif, Hufe) übermalt `cleanMarker` (Bereich `CLOTH_BOX`), auch die Lücken zwischen den UV-Inseln.
- **Dateien:** Nahmodell 11 400 Dreiecke, Textur und Normal-Map 2048 (~1,6 MB, erst beim Heranzoomen); Spielmodell
  2 065 Dreiecke aus einem Meshy-Remesh des gerigten Modells (`assets-src/characters/horse_far/`, `model.mjs remesh
  horse_far`, 5 Credits): eingepasst auf die Ruhelage des Rigs, Gewichte von den nächsten Rig-Ecken (`farmesh.mjs`),
  eigene UV und Textur (1024), alle Clips (~0,6 MB). Ohne Remesh (`--no-remesh`) vereinfacht `horse.mjs` das
  Nahmodell (feste UV-Nähte, ~5 500 Dreiecke). Rückfall bis zum Laden: prozedurales Pferd (`procScale` 1,7).
- **Prüfen:** `tests/tools/gait.test.js` (Hufbahnen, Fußfolge, IK), `tests/render/mount.test.js` (Sattel, Tempo, Hufe der
  Datei rutschen nicht), `e2e/cavalry.spec.js`; Spielfotos: `node scripts/asset-gen/ingame.mjs <ordner> --army lightCav1 --march`.

## Wildtiere

Alle Tiere stecken in einer Datei, `public/models/nature/wildlife.glb` (180 KB, ein Atlas 1024×512). Sie sind nicht generiert, sondern im
Code modelliert (Distanzfelder aus `sculpt/sdf.py`), reduziert, abgewickelt und bemalt:

```bash
<python> scripts/asset-gen/sculpt/animals.py [aus.glb]   # numpy, scipy, scikit-image, xatlas, fast_simplification, pillow; rund 15 s
```

- **Netze:** `deer` (1350 Dreiecke) und `deer.far` (368), `hare` (554), `bird` (348), `duck` (352), `butterfly` (20).
- **Fell und Gefieder:** `skins` in den `extras` verschiebt die Texturkoordinaten: Hirsch/Ricke, braun/weiß (Hase, Winter),
  graue/weiße Taube, Erpel/Ente, vier Schmetterlinge. Ricken und Kitze sind dasselbe Netz: Geweihknochen auf null, andere Größe.
- **Knochen:** Ruhelage in `extras.bones`, Sohlen in `extras.feet`; kein glTF-Skin und keine Clips. Die Bewegung rechnet
  `src/render/wildlifePose.js` (Gangarten in `GAITS`, Haltungen in `POSTURES`).

## Lauf- und Arbeitstempo

Die Beine laufen mit der Bodengeschwindigkeit mit (`strideSpeed`/`strideRate` in `src/render/characters.js`):
Beim Laden wird je Lauf-Clip (`walk`, `run`, `carry`) gemessen, wie schnell der Standfuß relativ zum Körper nach
hinten gleitet (Median über alle Bildpaare). Abspieltempo = tatsächliche Geschwindigkeit (Weg je Takt × Spieltempo)
/ diese natürliche Geschwindigkeit, geglättet und ohne Phasensprung.

- **Gangart zu Fuß** (`footGait`): Alltagswege (1,2–1,5 Kacheln/s) gehen alle zügig (`stride`), gerannt (`run`) wird nur auf einen
  Gegner zu oder ab 2,3 Kacheln/s (doppeltes Spieltempo). Unter 0,5 Kacheln/s bleibt das Schlendern aus der Datei (`walk`,
  `carry`). Geschützmannschaften rennen nie, Reiter haben `cavalryGait`.
- **Zügiges Gehen** (`stride`): kein Clip in der Datei, sondern beim Laden gemischt (`strideClip`). Der `walk` der Dateien geht mit
  kurzen Schritten fast auf der Stelle (0,2–0,3 Kacheln/s), `run` beugt sich vor und wirft die Fersen hoch. Also: Haltung aus `walk`, Beine
  halb Richtung Stand (`idle`) gestreckt, darauf ein Teil des Schwungs aus `run` (`SWING`: Schenkel fast ganz, Knie und Füße 60 %,
  Arme und Rumpf 40 %). Beim Backen wird die Figur je Bild so abgesenkt, dass der tiefere Fuß am Boden bleibt. Das natürliche
  Tempo kommt aus dem Weg eines Fußes (`natural`), höchstens ×1,5; bei den kleinsten Schritten bleibt ein Rest Gleiten.
- **Gehen mit Last** (`haul`, `haulClip`): Hüfte, Beine und Rock aus `stride`, Arme, Last und Kopf ruhig und aufrecht aus `carry`. Neue
  Figuren brauchen für beides nur die Clips `walk`, `run`, `carry` und Beinknochen nach einem der zwei Namensschemata.
- **Arbeitsschläge** (`workRate`, `WORK_PERIOD`): Hämmern und Schmieden 1,05 s, Hacken und Abbau 1,3 s je Schlag, gleich wie lang der
  Clip ist; bei höherem Spieltempo bis ×1,5 schneller. Clips über 3 s sind andere Tätigkeiten (Schreiben, Segnen) und bleiben.
  Nur Bild und Ton, die Dauer der Arbeit steht in der Simulation.

## Leben im Gebäude
Jedes Gebäude hat mindestens die wehende Fahne und, wo es passt, ein bis zwei weitere Bewegungen. Das Spiel bewegt die Teile selbst, die Modelle
liefern nur getrennte Teile und Orte:
- **Eigener Knoten je Teil**, Ursprung im Drehpunkt, in Nah- und `lod1`-Fassung (in `lod2` darf es fest sein). In `extras` steht genau eins davon,
  `axis` immer als `{"x":0,"y":0,"z":1}` im eigenen Raum des Knotens:
  - `wave: { "dir": {"x":1,"y":0,"z":0}, "amount": 0.05 }` für Fahnen, Wimpel, Wäsche, Zeltbahnen. Ursprung an der Stange, `dir` zeigt zum freien Ende,
    `amount` in Kacheln. Das Tuch braucht mindestens 6 × 2 Felder, sonst knickt es.
  - `turn: { "axis": …, "speed": 1.2 }` für Mühlenflügel, Wasserrad, Tretrad, Wetterhahn (Bogenmaß je Sekunde). Muster: `new/farm_text/`.
  - `swing: { "axis": …, "angle": 0.15, "speed": 1.5 }` für Glocke, Schild, Laterne, Kranhaken, Blasebalg. Alle drei dürfen `"when": "work"` haben,
    dann laufen sie nur, solange gearbeitet wird.
- **Feuer, Rauch, Funken** kommen vom Spiel, nicht aus dem Modell: Glut und Holzscheite modellieren, **keine festen Flammen**. Die Orte stehen in
  `<name>.effects.json`: `[{ "kind": "fire", "x": 0.4, "y": 0.5, "z": 0.3, "size": 0.25, "when": "work" }]`, in Kacheln, Achsen wie `spots.json`.
  Arten: `fire` (Esse, Ofen, Feuerstelle), `smoke` (Schornstein), `steam` (Kessel), `sparks` (Amboss, Guss), `glow` (Fenster, Kristall, Schmelze).
- Nichts darf beim Bewegen in Wand, Dach oder Arbeiter stoßen: die Endstellungen mit ansehen.
