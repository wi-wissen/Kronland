# Architektur

```
index.html, play/, manual/, compendium/   Seiten der Website (Vite Multi-Page, siehe WEBSITE.md); das Spiel ist play/
src/
  main.js     Einstieg des Spiels (play/index.html); pwa.js registriert den Service-Worker
  paths.js    siteRoot()/siteUrl(): Pfade zur Website-Wurzel (models/, audio/, sw.js) relativ zur Seite
  site/       Startseite, Handbuch, Kompendium (Vue, gemeinsames Layout; Kompendium erzeugt aus sim/data)
  sim/        Spiellogik: reines JS, kein DOM, kein Three.js, deterministisch
    data/     Balancing-Werte (Gebäude, Rohstoffe, Einheiten, Techs)
    systems/  Ablauf pro Takt (Bauen, Ausbau ohne Leibeigene, Abbau, Zahltag, Gebäude-Forschung, Markt, Wetter, Brand/Reparatur, …)
    reasons.js Ablehnungsgründe der neuen Systeme in einer Tabelle (für i18n-Umstellung)
    missions/ Missionslaufzeit (docs/MISSIONEN.md), levels/ (ein Ordner je Level in Python: Kampagne c1–c6, Tutorial, Kursmissionen, Skript-Missionen), Entwicklerkarten showcase.js/stress.js
    scripting/ Python-Skripte in der Simulation: ScriptHost, Spiel-API, Szenario-Format (docs/SKRIPTE.md)
    editor/   Werkzeuge des Welteneditors auf einer Vorschau-Simulation (Gelände, Dinge, Bereiche, Prüfung, Welt aus Code)
    things.js Gebäude und Figuren einer Karte als Daten; ownMap.js: freies Spiel auf eigener Karte
    world.js  Welten: Zufallskarte, flache Grundkarte, gespeicherte Editor-Karte
  script/     Python-Teilmenge: Lexer, Parser, Compiler, Bytecode-VM (kein DOM, keine Sim)
  i18n/       Wörterbücher de.js/en.js, t(key, params), tr({ de, en }), reaktive Sprache
  ai/         Computergegner – erzeugt nur Befehle
  save/       Spielstände: Speicherformat (Umschlag, Prüfung, Migration), Plätze, Kompression, Import/Export
  render/     Three.js-Darstellung, liest den Zustand der Simulation
  game/       Engine (Spielschleife, Auswahl, Bauvorschau) und Eingabe (Maus, Tastatur, Touch);
              buildingUi.js liefert die Gebäude-Daten selection.techs/market/weather/repair
  game/       Engine (Spielschleife, Auswahl, Bauvorschau) und Eingabe (Maus, Tastatur, Touch)
  audio/      Ton: synthetisierte Effekte, generative Musik, Umgebung, Dateien per Manifest (docs/AUDIO.md)
  i18n/       Wörterbücher DE/EN, t(), Namen aus Spieldaten, Ablehnungsgründe
  dev/        Entwicklermodus (nur lesen, nachgeladen): Drahtgitter, A*-Aufnahme, Raster-Overlays, Statistik
  ui/         Vue 3 (Options API): Menüs, Leisten, Panels; ui/hud/ Befehlsleiste, ui/icons/ Symbole,
              ui/mission/ für Kampagne und Tutorial, ui/saves/ Spielstandliste und Bestätigungsdialog,
              ui/script/ Code-Panel (geteilter Bildschirm/Handy-Blatt, splitLayout.js) und Debugger, ui/editor/ Welteneditor (mit game/EditorView.js)
tests/        Vitest (Simulation, KI, Website)
e2e/          Playwright (Desktop und Handy-Viewport, Gruppen und CI-Shards: docs/TESTS.md); Adresse des Spiels zentral in e2e/paths.js, gemeinsames `test` in e2e/fixtures.js
docs/         Spielregeln und Architektur
```

## Leitregeln

1. **Befehle sind der einzige Eingang.** Spieler, KI und später Netzwerk-Mitspieler schicken
   Befehle wie `{ type: 'placeBuilding', player, building, x, y }`. Die Simulation prüft sie
   und wendet sie im nächsten Takt an.
2. **Determinismus.** Gleicher Seed + gleiche Befehle = gleicher Zustand, auf jedem Browser.
   - fester Takt (100 ms), nur Ganzzahlen in der Logik (Positionen in 1/1000 Kachel),
   - eigener Zufallsgenerator (`sim/rng.js`), kein `Math.random`, kein `Date.now`,
   - nur exakt gerundete Rechenarten: `+ − * /`, `Math.sqrt`, `** 2`; keine `Math.hypot/pow/sin/cos/atan2/exp/log`
     (Richtungstabellen in `sim/dirs.js`, Abstände als Quadrat in Milli-Kacheln: `dist2`, `isqrt`, `toward` in `sim/fixed.js`).
     Das gilt auch für den Computergegner (`src/ai`) und die Skript-VM (`src/script`); `tests/sim/rules.test.js` prüft den
     Quelltext, `tests/sim/integers.test.js` prüft, dass im Spielstand nur ganze Zahlen stehen und die KI in zwei Läufen und
     nach dem Laden dieselben Befehle gibt,
   - feste Iterationsreihenfolge (Entities nach ID).
   - `sim/hash.js` bildet pro Takt einen Zustands-Hash; Golden-Tests sichern das ab.
   - Befehle können aus dem Netz kommen: IDs aus Datentabellen nur mit `hasKey()` (sim.js) nachschlagen,
     Koordinaten als Ganzzahlen prüfen. `tests/sim/fuzz.test.js` schickt zufällige und unsinnige Befehle.
3. **Grafik austauschbar.** Die Simulation kennt nur Typen (`residence`, Stufe 2). Welches Modell
   gezeigt wird, steht in einer Zuordnung im Renderer.
4. **Simulation getrennt vom Rendering.** Sie läuft mit festem Takt; der Renderer interpoliert
   zwischen den Takten. Zurzeit im Haupt-Thread (die Rechenlast ist klein); der Umzug in einen
   Web Worker ist vorbereitet, weil die Engine nur über Befehle und Lesezugriffe mit ihr spricht.
5. **Vue fasst keine Three-Objekte an.** Die Engine ist eine eigene Klasse; Vue bekommt nur
   einen kleinen reaktiven Ausschnitt (Rohstoffe, Auswahl), wenige Male pro Sekunde.
6. **Wegsuche:** `findPath` prüft zuerst über `map.regionAt()` (zusammenhängende begehbare Gebiete), ob ein
   Ziel überhaupt erreichbar ist. Die Gebiete werden lazy je `map.version` neu berechnet (zwei Zwischenspeicher:
   ohne und mit Eis). Nach `occupy`/`release` (Bauen, Abriss, Baum gefällt) rechnet `updateRegions` nur die
   berührten Gebiete neu (Freigabe neben genau einem Gebiet: `joinFreed` übernimmt dessen Nummer direkt); die Nummern sind kanonisch (kleinster Kachelindex des Gebiets + 1), also gleich, ob
   ganz oder örtlich gerechnet wurde, und stabil für unberührte Gebiete (`tests/sim/regions.test.js`). Wer
   `map.flags` direkt ändert (Missionsaufbau, Brücken, Editor), muss danach `map.version++` setzen – das erzwingt
   eine vollständige Rechnung.
   `map.landRegionAt()` liefert dieselben Gebiete ohne Eis (für Planungen der KI, die den Winter überdauern).
7. **Sicht** (`sim/systems/vision.js`, Werte `sim/data/vision.js`): je Team `explored`/`visible` (Uint8Array
   je Kachel) und `ghosts` (zuletzt gesehene feindliche Gebäude/Ruinen). Alle `VISION.updateTicks` Takte wird
   `visible` aus allen Sichtquellen neu gestempelt (Kreise als zwischengespeicherte Zeilenbreiten, `fill()`).
   Abfragen: `canSee(sim, spieler, entity)`, `isVisible`, `isExplored`, `knownBuildings`; Missionen:
   `revealArea`. `sim.vision.version` zählt Neuberechnungen (Darstellung/Minikarte cachen darauf). Nebel aus
   (`new Sim({ fog: false })`, Mission `fog: false`): alle Abfragen liefern „sichtbar“. Die Simulation selbst
   (Kampf, Wegsuche) kennt keinen Nebel; Spieler und KI wirken nur über ihre Befehle – die Oberfläche
   (Engine) und `AiPlayer` filtern, was sie wahrnehmen. Gespeichert werden Bitfelder (Base64) und Momentaufnahmen.
8. **Bewegung** (`sim/systems/movement.js`): Jeder Teilschritt geht höchstens in eine Nachbarkachel, diagonal
   nur ohne Eckenschneiden (`canStep`, gleiche Regel wie A*); `moveAlong` verwirft unzulässige Pfade.
   `unstickAll()` setzt zu Beginn jedes Takts Figuren auf gesperrten Kacheln auf die nächste freie Kachel.
9. **Brücken** (`sim/systems/bridges.js`, Daten `sim/data/bridges.js`, Übersicht [ADDON.md](ADDON.md)): Die
   Kartenerzeugung legt Brückenstellen über Flüsse (`sim.bridgeSites`), ihre Brückenköpfe sind `RESERVED`. Eine
   fertige Brücke setzt das Kartenbit `BRIDGE` (begehbar trotz Wasser, Gebiete und Wegsuche übernehmen das
   automatisch) und wird nicht eingeebnet; stürzt sie ein, ertrinkt, wer darauf steht. Brunnen und Denkmal sind
   gewöhnliche Ziergebäude (`motivationEffect`).
10. **Gelände** (`sim/systems/terrain.js`): `createBuilding` ebnet die Grundfläche in `map.heights` ein
   (`levelSite`, gerundeter Mittelwert, 1 Kachel Übergangsrand, Flags bleiben), zählt `map.heightVersion` hoch und
   meldet `terrainChanged` (Rechteck). `padPreview()` liefert der Bauvorschau Zielhöhe und Abweichung, ohne etwas
   zu ändern. Höhen stehen im Spielstand und im Zustands-Hash. Regeln: [Spielregeln §6a](SPIELREGELN.md#6a-bauen-am-hang).

## Darstellung (src/render)

| Datei | Aufgabe |
|---|---|
| `Renderer.js` | liest den Zustand, ordnet Entities Darstellungen zu, Ereignisse (Schüsse, Zerstörung, Bau fertig) |
| `grid.js` | Kachelraster (`Renderer.setGrid`): Linien folgen dem Boden, jede fünfte kräftig; `overviewDist` für die Übersicht kleiner Karten |
| `lod.js` | Detailstufen nach Abstand/Sichtfeld bzw. Bildschirmhöhe mit Hysterese, Chunk-Raster mit Sichtprüfung für Instanzen |
| `characters.js` | Figuren aus `manifest.json`, gebackene Animationen, GPU-Skinning, instanziert |
| `effects.js` | Partikel (Staub, Rauch, Feuer, Spuren), Lebens- und Baufortschrittsbalken, Auswahlmarkierungen |
| `terrain.js`, `water.js`, `environment.js`, `nature.js` | Gelände, Wasser (siehe unten), Himmel/Licht, Bäume und Deko. Wasser im Winter: Eis ohne Bewegung (keine Wellen, kein Funkeln), klar blau nach Tiefe mit Schollen-Bruchlinien, Reif und Bläschen – deutlich dunkler als Schnee, damit man sieht, wo das Eis endet |
| `horizon.js` | Fernsicht: Dunst in allen Materialien (Shader-Baustein `fog_fragment`, nach dem Kriegsnebel, deckt also nichts auf; Farbe und Reichweite je Wetter in `MOODS`), offenes Meer hinter dem Gelände (`FarSea`, ein Zeichenaufruf, nur wenn im Bild), Himmel nur gezeichnet, wenn man ihn sieht (`skyInView`). Das Land fällt hinter der Karte als zerklüftete Küste ins Meer (`terrain.js`, `outer`); fernes Meer und Eis beruhigen sich (`water.js`, `wEye`). Vorher/nachher: [Bild](images/look/horizon.jpg) |
| `sward.js`, `meadow.js`, `wind.js` | Wiese: Rasen um die Kamera, Zonen und gemeinsame Farbe von Boden und Pflanzen, ein Wind für alles ([BODEN.md](BODEN.md#wiese-rasen-büschel-blumen)) |
| `water.js`, `waterField.js`, `waterDecor.js` | Gemaltes Wasser (nur Darstellung). `waterField.js` rechnet beim Start eine Feldkarte (2 Werte je Kachel, Halbgenauigkeit: Tiefe, gerundeter Abstand zum Ufer, Fließrichtung zum Kartenrand) und eine kachelbare Mustertextur. Die Wasserfläche liegt 0,08 über der Wasserlinie des Geländes (`terrain.surfaceY`); wo das Wasser endet, entscheidet der Shader nach dem Uferabstand – runde, ausgefranste Kante ohne Kachelstufen, auch auf Stufe „niedrig“. Darauf: Türkis bis Blaugrün, Lichtnetz im Flachen, gemalte Wellenstriche, Schaumsaum und auflaufende Linien, nasser Sand, Regenringe; nur mit `waterDetail` Strömung, Funkelsterne und Schaumringe. `waterDecor.js` setzt Seerosen und Steine (ein Netz je Bereich, Brückenstellen bleiben frei) und Schaum um Brückenpfeiler (Schnitt des Modells mit der Wasserfläche). Im Winter verweht Schnee auf den Eisrand, Seerosen verschwinden, Figuren laufen auf dem Eis (`Renderer.groundY`). Farben: `WATER_LOOK`. Tests `tests/render/water.test.js`, `e2e/winter.spec.js`. |
| `shore.js`, `puddles.js`, `rain.js`, `cloudShadow.js`, `lightning.js` | Ufer und Wetter im Bild (siehe [Ufer und Wetter](#ufer-und-wetter)) |
| `textures.js` | Bodentexturen: gemalte Bilddateien (vor dem Start geladen, [BODEN.md](BODEN.md)), sonst im Code gemalt |
| `mineGround.js` | Löcher der vier Bergwerke im Boden (nur Darstellung): Bodenstück mit Loch statt der groben Dreiecke ([MODELLE.md](MODELLE.md#bergwerke-in-der-landschaft)) |
| `cliff.js` | gebrochener Fels auf Klippenkacheln, nur im Bild (Netz und Shader-Funktionen); `terrain.surfaceAt()` ist die gezeichnete Höhe, `heightAt()` der Boden der Simulation ([BODEN.md](BODEN.md#klippen-und-berge)) |
| `terrain.js` `updateArea()` | übernimmt geänderte Sim-Höhen: Ecken, Catmull-Rom-Raster, Normalen, Texturgewichte im Bereich; `setPad/clearPad` legen die Rand-Ecken lebender Gebäude exakt auf ihre Ebene. `Renderer.reshapeGround()` setzt Bäume, Deko, Stümpfe, Haufen und Markierungen nach; `terrainChanged` im Nebel wird erst bei Sicht übernommen |
| `fog.js` | Nebel des Krieges: Datentextur (1 Texel je Kachel, R sichtbar, G erkundet, weichgezeichnet und überblendet), Shader-Zusatz `patchFog()` für alle Weltmaterialien |
| `wildlife.js`, `wildlifePose.js`, `wildlifeLayer.js` | Wildtiere als reine Zierde: Rehe und Hirsche, Hasen, Ringeltauben, Enten, Schmetterlinge. Lesen die Simulation nur, kein Sim-Zustand, kein Hash, kein Spielstand, nicht anklickbar, blockieren nichts. `wildlife.js` (ohne WebGL): Reviere je Karten-Seed (höchstens eine Gruppe je 13×13 Kacheln, Dichte `DENSITY` je Grafikstufe), nur auf passendem Boden und mit Abstand zu Gebäuden; weiden, wandern, aufmerken, fliehen (`KINDS`: `notice`, `flee`), beruhigen, heimkehren. Neue Gebäude vertreiben sie, verschwinden tun sie erst außerhalb des Bildes. `wildlifePose.js`: Schritte und Beine; ein aufgesetzter Huf bleibt bis zum nächsten Schritt fest am Ort (IK), daher kein Rutschen. `wildlifeLayer.js`: ein Zeichenaufruf je sichtbarer Art und Stufe (nah zusätzlich Schatten), gemeinsame Knochentextur; lädt das Modell erst 1,5 s nach Spielstart. Nebel: gezeichnet nur auf sichtbaren Kacheln, und Tiere reagieren nur auf Figuren, die der Spieler sieht – sonst verrieten sie versteckte Gegner. Winter: weiße Hasen, keine Enten und Schmetterlinge. Pause hält sie an. Keine Tiere auf Karten unter 48 Kacheln (Lernabenteuer), auf „niedrig“ weniger und keine Schmetterlinge. Tests `tests/render/wildlife.test.js`, `e2e/wildlife.spec.js`. |
| `snow.js` | Schnee auf Gebäuden im Winter: Shader-Zusatz `snowObject()` auf einer Kopie der Materialien (Gebäude samt LOD-Stufen, Baustellen, Gerüste, Brücken, Ruinen). Weiß wird, was nach oben zeigt (Dächer, Mauerkronen, Simse), mit ausgefranstem Rand aus Rauschen in Weltkoordinaten; steile Dächer nur dünn, Wände und die Spielerfarbe (`kTeamW` aus `teamMaterial`) bleiben frei. Ein gemeinsamer Wert `snowUniforms.uBldSnow` (0…1): Beim Wetterwechsel im laufenden Spiel legt sich der Schnee in `SNOW_SETTLE_S` Sekunden von den flachsten Stellen her und taut ebenso (`applyWeather(state, true)`), geladene Spielstände zeigen ihn sofort. Verkohlte Gebäude verlieren ihn (`setSnowMelt`). Keine Assets, alle Grafikstufen. Tests `tests/render/snow.test.js`, `e2e/winter.spec.js`. |
| `models.js`, `assets.js` | prozedurale Modelle und das Laden der GLB-Modelle |
| `playerColors.js` | Spielerfarben: einzige Abbildung Spieler → Farbe (siehe unten) |
| `jitter.js` | Darstellungs-Versatz: Figuren am selben Sim-Punkt werden je ID fest um bis zu 0,16 Kacheln versetzt gezeichnet (siehe unten) |
| `separation.js` | Ausweichen nur in der Darstellung: Figuren, die sich näher als 0,42 Kacheln kommen, treten seitlich zur Seite (siehe unten) |
| `workSpots.js` | Sichtbare Arbeiter: feste Arbeitsplätze je Gebäude und Stufe, an denen Arbeitende gezeichnet werden (siehe unten) |
| `buildingData/`, `buildingData.js` | Dateien je Gebäudemodell: Arbeitsplätze (`*.spots.json`), Feuer-, Rauch- und Funkenorte (`*.effects.json`) |
| `buildingEffects.js`, `wave.js` | Leben im Gebäude: Partikel an festen Orten, Tuch im Wind; Drehen und Pendeln in `movingParts.js` ([MODELLE.md](MODELLE.md#leben-im-gebäude)) |
| `devHook` | Haken des Entwicklermodus (`src/dev/`, [ENTWICKLERMODUS.md](ENTWICKLERMODUS.md)): vor/nach dem Zeichnen, sonst `null` |

Pro Bild: Kamera → Sichtprüfung (Frustum) → Entities abgleichen → Detailstufen wählen → Instanzdaten
schreiben → zeichnen. Die Simulation bleibt unberührt. Siehe [MODELLE.md](MODELLE.md).

Darstellungs-Versatz (`jitter.js`, nur Renderer): Die Simulation trennt Figuren nicht (keine Kollision), zwei
Leibeigene auf demselben Weg oder Soldaten im Gedränge stünden sonst genau übereinander. `Renderer.jitter()`
verschiebt jede Figur um einen festen Versatz aus ihrer ID (Hash, Betrag 0,06–0,16 Kacheln). Ohne Versatz
(genaue Lage): Helden (Zwischensequenzen, Skriptschritte), NPC, Fallen und Geschütze, Leibeigene bei der Arbeit
(Auftrag, kein Weg mehr) und Arbeiter am Arbeitsplatz, im Haus, am Feuer und auf ihrem Kreisplatz vor einem
Gebäude (genauer Punkt aus `src/sim/systems/spots.js`, Blick zur Gebäudemitte). Der Wechsel wird weich überblendet
(Gewicht 0…1 je Figur, `JITTER_FADE` je Sekunde). Auswahlringe, Lebensbalken, Picking (`pickEntity`),
Rahmenauswahl (`Engine.selectBox`), Treffer-Funken und die Blickrichtung zum Ziel lesen die gezeichnete Lage
(`chars.records`), damit alles zusammenpasst. Der State-Hash bleibt unberührt.

Ausweichen (`separation.js`, nur Renderer): Dazu kommt ein weicher Ausweich-Versatz (`Renderer.drawOffset()`).
Nach dem Abgleich aller Figuren sucht `updateSeparation` über ein grobes Raster Paare näher als `SEP_RADIUS`
(0,42 Kacheln, unter dem Abstand der Soldaten in der Reihe) und schiebt sie auseinander, höchstens `SEP_MAX`
(0,26 Kacheln), weich nachgeführt (`SEP_RATE`), wirksam ab dem nächsten Bild. Laufende Figuren weichen vor
allem quer zur Laufrichtung aus, auf die Seite ohne Nachbarn, frontal beide nach rechts, so dass Begegnungen
wie ein Ausweichen statt eines Durchlaufens aussehen; stehende Figuren rücken nebeneinander. Das Gewicht des
Versatzes (`jitterTarget`) gilt auch hier: Wer genau stehen muss (Arbeit, Helden), bleibt stehen, der andere
weicht allein aus. Tempo und Laufzeit in der Sim ändern sich nicht.

Sichtbare Arbeiter (`workSpots.js`, nur Renderer): Wer in der Sim im Gebäude arbeitet (`inside`, Zustand `working`),
steht an einem festen Platz auf dem Grundstück, statt zu verschwinden – bisher an der Schmiede (Amboss, Feuer,
Blasebalg). Essende und Schlafende bleiben unsichtbar, ebenso Arbeiter ohne freien Platz. `WorkPlaces` vergibt je
Gebäude den ersten freien Platz; wer einen hat, behält ihn, solange er arbeitet. `Renderer.syncAtWork()` zeichnet die
Figur dort (Höhe und Drehung vom Gebäude, ohne Versatz und Ausweichen), sobald das Gebäudemodell geladen ist; im Umbau,
bei zuletzt gesehenen Feindgebäuden und nach der Zerstörung steht niemand da. Kommen und Gehen: siehe
Türen. Ein Klick auf die Figur meint das Gebäude (sie gilt als drinnen und ist nicht angreifbar). Am
sichtbaren Amboss folgt der Ton dem Hammer. Neue Gebäude: [MODELLE.md](MODELLE.md#arbeitsplätze-am-gebäude).

Türen (`src/sim/data/doors.js`, je Gebäudeart und Stufe Seite, Lage und Tiefe der Schwelle): Arbeiter betreten und
verlassen ein Gebäude auf der Kachel vor der Tür (`src/sim/systems/doors.js`), neue Siedler und Rekruten treten dort
heraus. Ist die Kachel verbaut oder nicht erreichbar, gilt wie früher jede Seite. Gebäude ohne Eintrag (Burg, Türme,
Brunnen) sind rundum offen. Die Darstellung (`doorWalk.js`) führt die Spur der Kachel vor der Tür auf dem Grundstück bis
zur Schwelle weiter (`tracksToDoors`, nur Bild, nie Abnutzung ohne Schritte) und lässt die Arbeiter die letzten Schritte
bis zur Tür und zum Arbeitsplatz gehen (`DoorWalks`). Neues Modell mit anderer Tür: Eintrag dort anpassen.

Nebel des Krieges in der Darstellung: Der Renderer zeichnet aus Sicht von `opts.player`. Feindliche Figuren,
Fallen, Geschosse, Treffer und Explosionen nur in sichtbaren Kacheln; feindliche Gebäude außerhalb der Sicht
aus der Momentaufnahme (`ghostEntity`, ohne Rauch/Feuer/Staub, nicht wählbar, `pickGhost` für Angriffsbewegungen).
`patchFog(material)` hängt sich an ein bestehendes `onBeforeCompile` an (Programmschlüssel `…|kfow1`), Instanzen
im Unerkundeten verwirft der Vertex-Shader. Neue Weltobjekte mit `patchFogTree(obj)` versehen. Die Uniforms
(`fowUniforms`) sind modulweit, damit gemeinsam zwischengespeicherte Materialien keinen alten Renderer festhalten.
Kosten: ein Texturzugriff und zwei Rauschwerte je Pixel; die Textur (≤ 160×160) wird nur hochgeladen, solange
sie überblendet.

Spielerfarben (`playerColors.js`, ohne Three.js): Alles, was eine Spielerfarbe zeigt – Teamflächen der Figuren
(`playerHex`), prozedurale Modelle und Teamfarben-Shader (`teamMaterial`, zwischengespeichert je Farbe),
Minikarte, Auswahlkarte und Spielstand-Vorschau
(`playerColor` = `playerCss`) – fragt hier. Standard: Spieler 0–3 Blau, Rot, Grün, Ocker. Der Mensch wählt seine
Farbe unter Einstellungen → „Spielerfarbe“ (`playerColor` 0–3 in `kronland-settings`); wer sonst diese Farbe hätte,
tauscht mit ihm. Spieler ab Nummer 4 (Räuber, Dörfer) bekommen reihum die drei übrigen Farben, nie die des
Menschen. Übernommen wird beim Spielstart (`applyPlayerColor()` in App vor `loadAssets`, Engine, Welteditor);
die Simulation kennt nur Spielernummern, der State-Hash bleibt gleich.

Grafikstufe im laufenden Spiel: `setQuality()` meldet `kronland-quality`, die Engine ruft
`Renderer.applyQuality()` (Pixeldichte, Schatten, Deko-Dichte, Detailstufen sofort; Kantenglättung, Texturen,
Gelände-/Wasser-/Baumdetail erst beim nächsten Start). Kamerasprünge, bei denen das Ziel sichtbar bleiben soll,
gehen über `Engine.focusPoint()` (auf Handys über dem Kontextpanel, `CameraRig.lookAtScreen`).

Kamera und Nahzoom (`CameraRig`): Abstand `MIN_DIST` (3) bis `MAX_DIST` (75) Kacheln. Unter `TILT_START` (18)
wird der Blick weich flacher bis `NEAR_PITCH` (≈ 17°) wie in Siedler 5, der Blickpunkt hebt sich leicht über
den Boden, die nahe Schnittebene rückt von 0,3 auf 0,08; die eingestellte Neigung bleibt erhalten und kehrt
beim Herauszoomen zurück. Die Höhe des Zielpunkts ist das räumlich geglättete Gelände (Radius 2,5–10 Kacheln,
mit dem Abstand wachsend) – ohne zeitliche Verzögerung, also ohne Nachwippen. Bodenfreiheit: Kamera und ein
Ring um sie bleiben über dem Gelände (nah 0,45, weit 1,5) und über Gebäuden (`Renderer.buildingTopAt`:
Grundriss mit Haushöhe, weicher Rand, damit die Kamera stetig steigt statt hineinzufahren); Hügel zwischen
Kamera und Ziel heben sie an.
Weil die Kamera der Geländehöhe folgt, gleicht `holdUnder()` beim Ziehen und Drehen den Rest begrenzt aus
(nur solange er kleiner wird, nie weiter als der Schritt selbst). Strahlen nahe am Horizont sind auf eine
Reichweite begrenzt (`rayPlane`), nichts schießt ins Unendliche. Detailstufen: bis `NEAR_FULL_DETAIL` (14 Kacheln echter
Abstand, `lod.js`) gilt für Gebäude auf jeder Grafikstufe Stufe 0, dahinter stetiger Übergang; Figuren und Bäume
wählen nach ihrer Bildschirmhöhe und sind ganz nah ohnehin groß genug für Stufe 0. Der Schattenausschnitt wird
nah dran kleiner und nach vorn verschoben (`Environment.follow`), damit Schatten scharf bleiben.

Spielende/neues Spiel/Laden: `Engine.stop()` ruft `Renderer.dispose()`. Jedes Spiel bekommt einen neuen
Canvas und WebGL-Kontext; `dispose()` gibt Szene, modulweite Zwischenspeicher (Modelle, Materialien,
Texturen) und den Kontext frei. Neue modulweite three.js-Ressourcen dort mit aufnehmen, sonst hält ihr
`dispose`-Zuhörer den alten Renderer samt Spielzustand im Speicher (siehe docs/QA-BERICHT.md).

## URL-Parameter

Das Spiel (`play/`) liest beim Laden die Abfrage (`src/ui/startLink.js`: `parseStartLink`, `buildStartLink`).
Jeder Spielbeginn mit festem Start schreibt per `history.replaceState` (kein neuer Verlaufseintrag) den
**kanonischen Start-Link** in die Adresszeile; „Zum Hauptmenü“ entfernt die Abfrage wieder. Das Spielmenü zeigt
die Karte und „Link kopieren“ (am Handy „Link teilen“ über `navigator.share`; ohne Clipboard-API ein markiertes
Textfeld). Der geteilte Link wird über `siteUrl('play/')` aufgelöst und funktioniert daher unter jeder Basis-URL.
Ein Link beschreibt nur den **Start** einer Karte, nie den laufenden Stand.

| Parameter | Werte | Standard / ungültig | Im Start-Link |
|---|---|---|---|
| `seed` | Ganzzahl 1–2147483647 | 1 | ja (freies Spiel; Mission nur bei abweichendem Seed) |
| `ai` | `easy`, `normal`, `hard` | `normal` | ja |
| `players` | 2–4 (eigene Burg + Gegner) | 2, außerhalb geklemmt | ja |
| `hero` | `nelia`, `orrin`, `taran`, `malvor` | `nelia` | ja |
| `fog` | `off` (auch `0`, `no`, `false`) | an | nur `fog=off` |
| `mission` | Kennung aus `src/sim/missions/registry.js` (Kampagne, Tutorial, Kursmissionen, Sonderkarten) | unbekannt: freies Spiel, falls `seed` da, sonst Startmenü | ja |
| `level` | Adresse einer Level-`.zip` oder eines Level-Ordners (`http(s)` oder Pfad dieser Seite, docs/SKRIPTE.md#level-ordner); geht vor `mission`/`seed` | nicht ladbar: Abenteuer-Menü mit Grund | ja |
| `quality` (`low`/`medium`/`high`), `nature` (`off`), `dev`/`debug`, `no-models` | Darstellung, Fehlersuche | – | nein (bleiben nur in der Adresszeile) |

- Freies Spiel: `?seed=62921&ai=hard&players=3&hero=orrin&fog=off`. Missionen haben einen festen Seed
  (`def.seed`), ihr Link ist nur `?mission=<id>`.
- **Kein Link** für geladene Spielstände (nicht aus einem Seed nachbaubar) und Level-Dateien/Welteneditor
  (in keinem Verzeichnis): die Abfrage wird geleert, das Spielmenü zeigt keine Karte. Ein per `?level=` geöffnetes
  Level behält seinen Link.
- Freischaltung: `?mission=c5` startet ein Kampagnenkapitel auch ohne die Vorgänger gewonnen zu haben (wie schon
  bisher). Bewusst so belassen – ein geteilter Link soll für jeden funktionieren; der Fortschritt wird nur durch
  einen Sieg eingetragen, spätere Kapitel bleiben im Kampagnenmenü gesperrt, bis die Vorgänger gewonnen sind.

## Sprache und Oberfläche

- **Die Simulation kennt keine Texte.** Ablehnungen sind Codes mit Parametern
  (`sim.reject(cmd, 'err.techFirst', { tech: 'education' })`, Ereignis `{ type: 'rejected', reason, params }`),
  `check…()`-Funktionen liefern `null`, einen Code oder `{ code, params }`. Parameter sind IDs.
- `src/i18n/index.js`: `t(key, params)`, `tr({ de, en })`, `reasonText(reason)`, Namen aus Spieldaten
  (`buildingName(typ, stufe)`, `techName`, `unitName` …). Wörterbücher `de.js`/`en.js` mit flachen
  Schlüsseln (`building.residence.1`, `err.popLimit`, `toast.buildingDone`); ein Test prüft gleiche
  Schlüssel, keine leeren Werte, gleiche Platzhalter und dass jeder `err.*`-Code im Code übersetzt ist.
  Fehlt ein Schlüssel für neue Daten, erscheint der deutsche Name aus der Datendatei.
- Sprache: reaktiv (`i18n.lang`), gespeichert in `localStorage['kronland-lang']`; in Komponenten
  `$t`, `$tr`, `$reason`, `$name.building(…)` (globales Plugin `src/ui/plugin.js`).
- **Modale Dialoge** (`.scrim` + `.dialog`: Spielstände, Einstellungen, Spielmenü, Spielende, Absturz,
  Missionsergebnis, Rückfragen) hängen per `<Teleport to="body">` direkt an `<body>`. Im Startmenü würde
  `.backdrop > *` sie sonst als Inhalt unter das Menü setzen, im Spiel sperrt `.game.split` (`contain: layout`) sie
  auf die Spielfläche neben dem Code-Fenster ein. `e2e/modals.spec.js` prüft, dass sie den Bildschirm bedecken.
  HUD-Teile (`position: fixed` in `.game`) bemessen Breiten deshalb in `%` der Spielfläche statt `vw`. Die Ziele-Ansicht
  auf dem Handy liegt wie `.scrim` auf Ebene 30, also über dem Laufstreifen des Code-Fensters (29).
- Meldungen: `engine.toast(key, params, { icon, tone, pos, ttl, cat })`; mit `pos` springt ein Klick dorthin, das ×
  schließt (`dismissToast`). Logik rein in `src/game/notices.js` (Test `tests/game/notices.test.js`):
  - **Kategorien** mit Vorrang und Grenze (`CATEGORIES`, Zuordnung je Schlüssel `categoryOf`, `err.*` = feedback):
    alarm (Angriff, zerstört, Held) > fire (Brand) > feedback (Antwort auf Eingaben, `err.*`) > system (Speichern) >
    build (fertig, repariert) > research > economy (Handel, Rohstoffe, Lagerfeuer) > military (rekrutiert, befördert)
    > world (Wetter, Brücke eingestürzt) > info > script (`notify()` eines Programms). Je Kategorie höchstens `limit` flüchtige Einträge, die älteste fällt weg.
  - **Bündeln** (`addNotice`): gleiche Meldung (Schlüssel + Parameter) zählt hoch („×3“); Schlüssel in `MERGE`
    (Beförderung, Rekrutiert, Gebäude fertig, Handel, `notify()`) bündeln auch mit anderen Parametern zu einem Text mit `{n}`
    („12 Beförderungen – zuletzt …“), Ort und Text der neuesten.
  - **Dauermeldungen** baut `Engine.persistentNotices()` bei jedem `uiState` aus dem Zustand (nur kleine Listen, kein
    Entity-Scan): Angriffsstellen aus `alerts.js` (dieselben wie der Minikarten-Puls, höchstens 2, Text nach dem
    ranghöchsten Ziel Burg > Gebäude > Siedler > Truppen; steht bis `ALERT_MS` = 8 s nach dem letzten Treffer),
    brennende Gebäude (IDs aus `buildingBurning`/`buildingExtinguished`, gebündelt) und bewusstlose Helden (aus
    `quickInfo`). Ein Sprung lässt sie stehen; × blendet sie aus, bis der Anlass endet oder neu auftritt (neue
    Angriffsstelle, weiteres brennendes Gebäude). Bewusst **nicht** dauerhaft: Lagerfeuer/fehlende Häuser und Höfe
    (normaler Wirtschaftszustand, Minikarte zeigt die Feuer) und Missionsziele (stehen im Ziele-Panel).
  - **Auswahl** (`pickVisible`, höchstens 5, Touch 4): erst Dauermeldungen (höchstens max − 1, solange Flüchtiges
    wartet), dann je Kategorie die neueste, dann der Rest nach Vorrang; oben die wichtigste Kategorie.
- Nebel des Krieges in der Engine: `canSee(e)`, `tileVisible`, `tileExplored`, `fogLifted()` (Nebel aus, Spielende,
  ausgeschieden); `selectable()` liefert für Unsichtbares `null`; `minimapFog()` liefert die Nebel-Ebene der Minikarte.
- Einstellungen: `src/ui/settings.js` (`get`, `set`, `onChange`, Fenster-Ereignis `kronland-settings`;
  Lautstärken `master`/`music`/`effects`, `uiScale`, `edgeScroll`, `hints`, `playerColor`, Sprache, Grafikstufe).
- Erweiterungen im Gebäudepanel: `registerBuildingSection((engine, building) => ({ id, title, actions }))`
  aus `src/game/Engine.js`; Aktionen schicken ihren `cmd` als normalen Befehl. Neue Gebäude im Baumenü:
  `BUILD_MENU` + `BUILD_CATEGORY` (Gruppen `home`, `raw`, `refine`, `military`, `admin`, alle gleichzeitig sichtbar).
- Leibeigene ausgewählt: `CommandBar.vue` zeigt die Aktionsleiste `hud/SerfActions.vue` (Bauen, Zu den Waffen =
  `Engine.armSelected(true)`, Gruppe = `assignGroup`) oder das Baumenü mit „‹ Zurück“; die Einstellung
  `serfBuildView` (Standard `true` = Baumenü, still gespeichert, nicht im Einstellungsdialog) merkt die Ansicht über
  Auswahl, Platzieren und Neuladen. Esc geht schrittweise zurück (`escapeStep()` in `src/game/escape.js`, genutzt von
  `Input.escape()`). Gebäude-Infos: `hud/BuildInfo.vue` hängt als Infoleiste an der Oberkante der Tafel (Maus:
  Hover/Fokus, Touch: Langdruck über `createLongPress`, Loslassen blendet aus, der Klick danach wird verworfen);
  Zeilen aus `hud/buildInfo.js` (`buildSeconds`: `buildTime` = Sekunden mit einem Leibeigenen, n Bauende teilen sie,
  höchstens `builders`), Daten aus `uiState().buildOptions` (nur gelesen: Größe, Bauplatz, Bauzeit, Bauplätze,
  Arbeiter, Betten, Essplätze, Bevölkerung, `researchAt`). Baukacheln haben deshalb keinen `v-tip`.
  Aufteilung des Baumenüs nach gemessener Breite: `wide` = alle Gruppen nebeneinander mit zwei Kachelreihen; passen
  sie nicht in eine Zeile (gemessen: brechen die Gruppen um, `groupsWrap()` in `hudLayout.js`, erneut bei
  Fenstergröße, Oberflächengröße, Sprache), zeigt es `tabs`: eine Reiterzeile (aktiver Reiter goldgefüllt) und nur
  die Gebäude dieser Gruppe; am Handy immer Reiter (fünf gleich breite Spalten, Symbol über Kurzname, Kachelfläche
  zwei Reihen hoch, damit die Tafel beim Wechseln nicht springt). Der Reiter wird in `serfBuildTab` gemerkt;
  Reiter anderer Gruppen tragen `data-hint-for` für den Tutorial-Leuchtrahmen.
- Gestaltung: Tokens in `src/ui/style.css` (Holz, Pergament, Messing/Gold, Abstände in rem, skaliert
  über `--ui-scale`), Symbole in `src/ui/icons/` (`<Icon name="gold" />`; bunte aus dem KI-Atlas
  `public/icons/symbols.webp`, SVG als Rückfall, siehe [SYMBOLE.md](SYMBOLE.md)), Tooltips
  über `v-tip="{ title, text, notes, cost, reason, key }"` (`src/ui/tooltip.js`). Touch: Langdruck
  (`LONG_PRESS_MS`) öffnet den Tooltip und verwirft den folgenden Klick; er bleibt bis zum nächsten Tippen.
  Jedes Bedienelement mit Symbol braucht deshalb einen `v-tip` mit Titel und Erklärung (DE/EN).
- Beschriftungen: Regel „ständig sichtbar = Symbol mit Tooltip, nur bei Auswahl sichtbar = immer beschriftet“
  (Baumenü-Kacheln, Befehlskacheln `.act` in `style.css`). Die Einstellung `labels` (Standard: an bei
  `pointer: coarse`) setzt `.show-labels` auf `.game` und blendet zusätzlich Namen unter dem Schnellzugriff ein.
- Spieloberfläche (HUD): `TopBar.vue` (drei freistehende Schilder mit Abstand zum Rand – nichts dockt am Bildrand an: Rohstoffe, Wappen mit Zahltag-Medaillon,
  Münzknöpfe; Raster mit gleich breiten Seitenspalten, damit das Wappen genau mittig sitzt – passt das nicht,
  misst `TopBar.measure()`: zuerst fällt der Jahreszeitname weg (`.terse`), reicht das nicht, setzt es `.tight` und das Wappen bekommt eine eigene, mittige zweite Reihe mit Namen), `hud/CommandBar.vue` als Raster `Karte | Tafel | Porträt` (`minmax(max-content, 1fr) auto
  minmax(max-content, 1fr)` – die Tafel bekommt den Rest und bricht um, nichts überlappt), `hud/SelectionCard.vue`
  (Porträt im Messingrahmen, gemalte Porträts unter `public/portraits/`), `hud/BuildMenu.vue` (Gruppen
  nebeneinander, wo sie nicht passen als Reiter). Breitenstufen setzt `App.vue` als Klassen auf `.game`
  (Breite geteilt durch Oberflächengröße): `narrow` < 1500 px (Porträt ohne Schild, Kennzahlen in der Tafel,
  Baumenü ggf. als Reiter), `mid` < 1100 px (kleinere Karte, kurze Reiternamen), `compact` < 760 px oder Höhe < 560 px
  (Handy: Tafel als Schublade; unten rechts nur der Kartenknopf `minimap-toggle`, der `.cb-pop` mit Minikarte und
  Schnellzugriff aufklappt – Schnellzugriff klappt sie wieder zu; der Tutorial-Leuchtrahmen findet ihn über
  `data-hint-for`; Ziele als Knopf, Liste bildschirmfüllend per Teleport an `<body>`). Unten links eine Kartentafel (`.cb-map.frame`): Schnellzugriff als
  Spalte eckiger Knöpfe, rechts die eckige Minikarte (`MAP_CORNER`); Helden (rund) und Steuergruppen darüber.
  Kopfleiste: `shortAmount()` kürzt Rohstoffe ab 10 000 (Kürzel `num.*` in i18n), `topbarMode()` wählt einzeilig,
  zweizeilig (`.tb-res.two`) oder Wappen in eigener Zeile (`tight`). Gemalte Porträts (`img.ico.portrait`) füllen
  runde Rahmen innerhalb des Rings (`border-radius: 50%`). Reine Hilfen (Minikarten-Geometrie, Gruppen, Trennstellen, Kopfleiste)
  in `hud/hudLayout.js`. Schnellzugriff-Daten aus der Engine: `ui.idleSerfs`, `ui.heroes` (`quickInfo()`),
  `ui.groups`, `ui.group`, Aktionen `selectHero(id)`, `selectAllArmy()`, `assignGroup(n)`, `selectGroup(n)`.
- Steuergruppen: `src/game/groups.js` (`ControlGroups`) – reiner Oberflächenzustand des Spielers, kein
  Sim-Zustand und nicht im State-Hash; die Zahltasten verarbeitet `Input.keydown` über `e.code`
  (unabhängig vom Tastaturlayout). Strg+Zahl wechselt in Chrome die Tabs, darum merkt Umschalt+Zahl.
- Bildschirmfotos zur Gestaltungsprüfung: `python3 scripts/ui-screens.py http://localhost:4211`
  (Ergebnis in `review/`, nicht im Repository). Bilder für Startseite/Handbuch: `scripts/site-screens.py`.
- Dateien aus `public/` (Modelle, Ton) nie mit festen Pfaden laden, sondern über `siteUrl()` aus `src/paths.js` –
  das Spiel liegt unter `play/`, die Dateien in der Wurzel. In CSS geht das über Variablen: `src/ui/art.js` setzt
  `--art-title`/`--art-loading` (gemalte Menükulissen `public/art/*.webp`), die `.backdrop` in `StartMenu.vue`
  über einen abdunkelnden Verlauf legt; die alten Verläufe bleiben als Rückfall darunter.
- Spielsysteme im HUD (`src/ui/hud/systems/`): Gebäude-Technologien, Marktplatz, Wetterturm/-kraftwerk,
  Reparatur/Brand. Daten liefert `src/game/buildingUi.js` (nur IDs, Zahlen und `err.*`-Codes, z. B.
  `selection.techs`, `selection.market`, `selection.weather`, `selection.repair`); Hauptleute mit
  Erfahrungssternen stehen in `selection.leaders` (Rang als Index → `rank.<n>`).

## Spielstände (src/save)

Drei Schichten, jede einzeln getestet (`tests/save/`):

| Datei | Aufgabe |
|---|---|
| `sim/serialize.js` | `saveGame(sim, extra)` → reiner JSON-Zustand der Simulation, `loadGame(state)` → `Sim`. Karte als Base64 (Int32/Uint8), Nebel als Bitfelder, KI-Gedächtnis (`ai`) als Teil der Simulation; Kamera und Etappe in `extra` (ältere Stände mit `extra.ais` werden übernommen). Siedlungsplätze ohne Größe (ältere Stände) bleiben 4×4 (`sizedSpot`). |
| `save/format.js` | Umschlag mit Kennzeichen und Versionen, Metadaten, Prüfung (`parseSaveText`), Migration, Dateiname. Fehler als `SaveError` mit i18n-Code `saves.err.*`. |
| `save/store.js`, `backends.js`, `codec.js` | Mehrere Plätze: `index` (Liste mit Vorschaubild) + `slot:<id>` (komprimierter Umschlag). Schreibvorgänge in einer Warteschlange; Platz und Liste werden gemeinsam geschrieben (`backend.atomic`). |

Eigene Karten des Editors liegen getrennt davon in der Datenbank `kronland-maps` (`save/maps.js`, gleiche Ablage).

**Ablage.** IndexedDB (Datenbank `kronland`, Objektspeicher `saves`) – großes Kontingent und asynchron,
blockiert das Spiel beim Schreiben nicht. Ohne IndexedDB: `localStorage` (Präfix `kronland-saves:`), sonst nur
Arbeitsspeicher mit Hinweis „exportiere als Datei“. Gespeichert wird immer gzip-komprimiert (`CompressionStream`)
und Base64-kodiert (Präfix `gz:`, ohne gzip `js:`): ein früher Spielstand schrumpft von ~160 kB auf ~25 kB.
Speicher voll (`QuotaExceededError`) und gesperrter Speicher (privates Fenster) werden zu `saves.err.quota`
bzw. `saves.err.storage`; ein gescheiterter Schreibvorgang lässt vorhandene Stände unverändert.
Platz und Liste ändern sich immer zusammen: bei IndexedDB in *einer* Transaktion (die Liste wird darin gelesen
und neu geschrieben – zwei offene Tabs überschreiben sich so keine Einträge), bei localStorage/Arbeitsspeicher
der Reihe nach mit Rücknahme bei Fehlern. Geht die IndexedDB-Verbindung verloren (Safari im Hintergrund,
`versionchange` aus einem anderen Tab), wird sie einmal neu geöffnet. Die Liste zeigt die Belegung laut
`navigator.storage.estimate()`; nach dem ersten Speichern wird `navigator.storage.persist()` erbeten, damit der
Browser die Stände bei Platzmangel nicht räumt.
Der frühere Einzelspielstand (`localStorage['kronland-save-1']`) wird beim ersten Öffnen übernommen, ebenso
Stände aus einer Sitzung, in der IndexedDB nicht ging (`adoptFrom`, bei gleicher ID gewinnt der neuere).
Die Frist für `indexedDB.open()` (~8 s) zählt in 250-ms-Schritten: Ist der Hauptthread beim Spielstart lange
belegt, wird eine längst eingetroffene Antwort nicht als „hängt“ gewertet (sonst landete man fälschlich im
localStorage).

**Vorschaubild.** `ui/saves/thumb.js` zeichnet die Minikarte (Gelände, Nebel, Gebäude) auf 96×96 px
(WebP, sonst PNG, wenige kB) – kein Bildschirmfoto der 3D-Szene, das bräuchte `preserveDrawingBuffer`. Mit Nebel
zeigt es nur den erkundeten Bereich (quadratischer Ausschnitt, `ui/saves/crop.js`).
Importierte Dateien bekommen ihr Bild aus dem probeweise geladenen Zustand (`thumbFromState`, Sicht von Spieler 0).

**Autosave.** Platz `auto` (fest): 30 Spielsekunden nach Start bzw. Laden (`AUTOSAVE_FIRST_TICKS`), danach alle
2 Spielminuten (`AUTOSAVE_TICKS` = 1200 Takte), beim Verlassen ins Hauptmenü und wenn die Seite verborgen wird
(`visibilitychange`/`pagehide`). Einstellung `autosave` (an/aus) im Einstellungsmenü. Beendete Partien und
Partien nach einem Absturz (`engine.crash`) werden nicht mehr gesichert – der letzte gute Stand bleibt.
„Weiterspielen“ im Startmenü lädt den neuesten Platz (mit Hinweis „Autosave“).
Ablauf: der regelmäßige Autosave wartet auf eine Lücke zwischen zwei Bildern (`requestIdleCallback`), verwandelt
den Zustand dann **ohne tiefe Kopie** sofort in Text (`saveGame(…, { clone: false })` + `snapshotText`, ein
Schritt im selben Takt, daher konsistent) und zeichnet das Vorschaubild auf einer Zeichenfläche im Hauptspeicher.
Kompression (`CompressionStream`) und Ablage laufen danach asynchron über die Warteschlange (`store.saveText`);
derselbe Takt wird nicht doppelt gesichert (`visibilitychange` + `pagehide`). Messwerte: docs/PERFORMANCE.md.

### Spielschleife und Fehler

`Engine.start()` fordert den nächsten Frame an, **bevor** es rechnet und zeichnet – eine Ausnahme kann das Bild
nicht mehr für immer anhalten. `src/game/loop.js`:

- `runSteps()` rechnet die fälligen Takte eines Bildes mit Zeitbudget (45 ms, höchstens 8 Takte, mindestens
  einer). Was danach aufgelaufen ist, wird verworfen (`engine.droppedTicks`): Ist die Simulation langsamer als die
  Uhr, läuft das Spiel langsamer, statt mit immer mehr Nachholtakten je Bild in eine Todesspirale zu geraten.
- `frameTimes()` begrenzt die Bildzeit getrennt: Animationen höchstens 0,1 s je Bild, Spielzeit erst nach 0,8 s
  (8 Takte). Bei langsamer Darstellung (unter 10 Bildern/s, etwa Software-WebGL) bleibt das Spiel so in Echtzeit,
  statt nur einen Takt je Bild zu rechnen; nur längere Lücken (Tab im Hintergrund) werden abgeschnitten.
- `FaultGuard` fängt Fehler je Bereich ab (`sim`, `ai`, `render`, `audio`, `ui`, `dev`), protokolliert gedrosselt
  und zählt Fehler in Folge. KI-Fehler fängt die Simulation selbst ab (Ereignis `aiError`, siehe Multiplayer), die
  Engine protokolliert sie nur. KI, Ton und Entwicklermodus geben nie auf (die Partie läuft weiter); die Simulation
  nach 3 fehlgeschlagenen Takten in Folge, Darstellung und Oberfläche nach 30 Bildern. Dann hält die Engine das
  Spiel an (`engine.crash`, `onCrash`) und die Oberfläche zeigt den Fehlerdialog: „Letzten Spielstand laden“
  (neuester Platz, meist der Autosave), „Seite neu laden“ (setzt `sessionStorage['kronland-crash']`, das
  Startmenü zeigt danach einen Hinweis auf „Weiterspielen“) oder „Zum Hauptmenü“.
- Dauerläufe ohne Grafik: `node scripts/stress-run.js [mission] [minuten] [--build=S]` misst je Spielminute die
  Rechenzeit pro Takt, Figuren, Gebietsrechnungen und die Kosten eines Spielstands.

**Was (nicht) im Spielstand steht.** Alles, was die Simulation braucht – auch die durch Einebnung beim Bauen
am Hang geänderten Geländehöhen (`map.heights`, stehen ohnehin im Zustands-Hash). Nicht gespeichert werden
Zwischenspeicher (`heightVersion`, Gebietsnummern) und alles aus dem Entwicklermodus (Schalter in
`localStorage['kronland-dev']`, Werkzeuge lesen nur). Der Roundtrip-Test prüft gleichen Hash nach weiteren
Takten für Freies Spiel und Mission mit Nebel, Markthandel und eingeebnetem Gelände (`tests/save/roundtrip.test.js`).

**Dateiformat (Export/Import).** Dateiname `kronland-<name>-<YYYY-MM-DD>.json`, standardmäßig eingerückt
(lesbar – im Unterricht lässt sich der Spielzustand ansehen), wahlweise kompakt. Ausschnitt:

```json
{
  "format": "kronland-save",
  "formatVersion": 1,
  "gameVersion": "1.0.0",
  "meta": {
    "name": "Mission 2 – 42:10",
    "savedAt": "2026-10-04T12:00:00.000Z",
    "tick": 25300, "mode": "mission", "mission": "c2", "seed": 7, "players": 3, "fog": true
  },
  "state": {
    "version": 1, "seed": 7, "tick": 25300, "nextId": 4711, "rng": [1130501896, -297207299, 816914994, 2217],
    "map": { "width": 96, "height": 96, "frozen": false, "heights": "AAAAAP…", "flags": "AQEB…", "owner": "AAAA…" },
    "players": [ { "id": 0, "stock": { "gold": 1300, "clay": 1800, "wood": 2200, "stone": 1200, "iron": 600, "sulfur": 0 },
                   "taxLevel": 2, "techs": ["construction"], "faith": 0, "team": 0, "defeated": false } ],
    "entities": [ { "id": 140, "kind": "building", "type": "headquarters", "owner": 0, "x": 14, "y": 14, "w": 5, "h": 5,
                    "level": 0, "done": true, "hp": 2500, "workers": [], "trade": null, "burning": false } ],
    "market": { "prices": { "gold": 1000, "clay": 800, "wood": 800, "stone": 900, "iron": 1200, "sulfur": 1200 } },
    "mission": { "id": "c2", "objectives": [], "flags": {}, "messages": [] },
    "vision": { "enabled": true, "teams": [ { "team": 0, "explored": "…", "visible": "…", "ghosts": [] } ] },
    "extra": { "ais": [], "camera": { "x": 41.5, "z": 33, "yaw": 0.6, "dist": 30 } }
  }
}
```

`meta` dient Liste und Dateiname und wird beim Einlesen aus `state` nachgezogen; maßgeblich ist `state`.
Positionen bewegter Figuren (`px`, `py`) stehen in Tausendstel Kacheln (Festkomma, siehe Leitregel 2).

**Prüfung beim Import** (`readSaveFile` → `parseSaveText(text, { deep: true })`): kein JSON → `notJson`;
fremdes Objekt → `wrongFormat`; `formatVersion` größer als bekannt → `newer` (nennt Spiel- und Formatversion);
fehlende/falsche Felder → `broken` (mit Feldname); unbekannte Mission → `unknownMission`; Datei > 32 MB →
`tooLarge`. Die tiefe Prüfung lädt den Zustand probeweise (`loadGame`) und findet so auch kaputtes Base64.

**Migration.** `MIGRATIONS[v]` hebt ein Dokument von Formatversion `v` auf `v + 1`; `migrate()` wendet die
Schritte nacheinander an und prüft jede Zielversion. Version 0 ist der frühere Zustand ohne Umschlag.
Neue Formatversion: `FORMAT_VERSION` erhöhen, `MIGRATIONS[alt]` ergänzen, Test in `tests/save/format.test.js`.
Ändert sich nur der Simulationszustand (`state.version`), gehört die Umstellung ebenfalls in eine Migration.

**Oberfläche.** `ui/saves/SaveBrowser.vue` (Modus `save` im Spielmenü, `load` im Spielmenü und Startmenü →
„Spielstände“): Liste mit Vorschaubild, Datum, Spielzeit, Modus; Speichern unter neuem Namen (Vorschlag
„Mission 2 – 0:42:10“ / „Freies Spiel Seed 42 – 12:30“), Überschreiben, Umbenennen, Löschen, Export, Import per
Dateiauswahl (auf Touch-Geräten ohne Typfilter, weil Android/iOS `.json` sonst oft ausgrauen) und Ziehen &
Ablegen (fensterweit, damit eine danebengeworfene Datei nicht das Spiel verlässt). Rückfragen über `ConfirmDialog.vue` (kein `window.confirm`).

## Multiplayer (später)

Lockstep: Alle Clients rechnen dieselbe Simulation, ausgetauscht werden nur Befehle pro Takt.
Ein kleiner WebSocket-Relay genügt. Desyncs erkennt der Zustands-Hash.

**Computergegner in der Simulation** (`src/ai/runner.js`). Die KI ist Teil des Takts, nicht der Engine; jeder Client
rechnet ihre Entscheidungen selbst, übers Netz gehen nur die Befehle der Menschen.
- **Zustand:** `sim.ai` – je KI-Spieler ein reiner JSON-Datensatz (nach Spieler sortiert): `player`, `difficulty`,
  `rng` (eigener Zufallsgenerator), `armyState` (`gather`/`attack`/`defend`), `attackStrength`, `attackNowSeen`,
  `forceAttack`, `errors`, `disabled`. Keine Objektverweise, nur IDs; gespeichert von `serialize.js`, im Hash
  (`hashAi`, nur wenn es KIs gibt). Alles andere (Lagebild, Erreichbarkeit, Bauplan, Puffer) rechnet `AiPlayer` bei
  jeder Entscheidung neu aus dem Zustand; die `AiPlayer`-Objekte sind nur ein Zwischenspeicher je Simulation
  (`aiOf(sim, p)`) ohne eigenes Gedächtnis.
- **Einstellungen:** freie Partie `new Sim({ ai: [null, 'normal', …] })` bzw. `addAi(sim, p, stufe)`; Missionen legen
  KIs für Spieler der Art `ai` beim Erzeugen an (`createMissionSim(id, { ai: false })` ohne). Missionsvorgaben
  (`ai(…)` im Skript, `startDelay`, `forbid`, Aggressivität, Leibeigenen-Zahl) stehen im Missionszustand
  (`sim.mission.state.ai`); die KI leitet ihre Werte daraus bei jedem Takt ab.
- **Ablauf:** `Sim.step` ruft zuerst `runAi()` – auf dem Stand nach dem vorigen Takt. Jede KI denkt in ihrem Takt
  (`DIFFICULTY.think`, je Spieler um `7·Spieler` Takte versetzt, damit sich die Last verteilt). Ihre Befehle gehen
  über `sim.command` in `pending` und werden **im selben Takt** geprüft und angewendet wie jeder andere Befehl:
  zuerst die der KI (nach Spieler), dann die an `step` übergebenen. Regeln lassen sich so nicht umgehen. Bonus-Taler
  der Stufe „Schwer“ (`Sim.setAi`) stehen ebenfalls im Spielstand und im Hash.
- **Fehler:** Eine Ausnahme im KI-Code ist deterministisch (gleicher Code, gleicher Zustand). Die Entscheidung
  verfällt (keine Befehle), die Simulation meldet `aiError` und zählt `errors`; nach `AI_ERROR_LIMIT` (3) Fehlern in
  Folge schaltet sie die KI ab (`disabled`, Ereignis `aiDisabled`) – auf jedem Client gleich. Nicht abgedeckt sind
  Fehler, die nur auf einem Rechner auftreten (Speicher, Stapelüberlauf); die erkennt der Hash als Desync.
- **Messung:** Die Engine setzt `sim.clock` (Wanduhr, nicht im Zustand); `runAi` legt die KI-Zeit in `sim.aiMs` ab
  (Entwicklermodus „KI-Zeit“, `scripts/stress-run.js`).
- **Tests:** `tests/sim/aiLockstep.test.js` (Hash in jedem Takt nach Laden zur Halbzeit gleich, zwei Simulationen mit
  gleichem Befehlslog gleich, JSON-Rundreise, Fehlerbehandlung, Missions-KI), `tests/sim/integers.test.js`
  (gleiche Befehle in zwei Läufen und nach dem Laden).

## JavaScript mit Typ-Hinweisen

Es ist normales JavaScript. Typen stehen als JSDoc-Kommentare; `jsconfig.json` aktiviert die
Prüfung im Editor, ohne Build-Schritt.

## Steuerung

| | Desktop | Touch |
|---|---|---|
| Auswählen | Linksklick, Rahmen ziehen, Umschalt oder Strg fügt hinzu bzw. nimmt heraus | Tippen |
| Alle sichtbaren derselben Art | Doppelklick auf eigene Figur (Umschalt/Strg: hinzufügen) | doppelt tippen |
| Befehl (laufen, bauen, abbauen) | Rechtsklick | Tippen mit Auswahl |
| Kamera verschieben | mittlere Taste ziehen (greift den Boden), Touchpad: mit zwei Fingern wischen, WASD/Pfeile, Bildschirmrand | 1 Finger ziehen (greift den Boden) |
| Kamera drehen | Q/E, Einfg/Entf, rechte Taste seitlich ziehen, Alt + linke Taste ziehen (Touchpad), Kompass-Knöpfe | 2 Finger umeinander drehen (ab 25 px Drehweg) |
| Kamera neigen | R/F, Pos1/Ende, rechte Taste hoch/runter, Alt + linke Taste hoch/runter, Umschalt+Mausrad, Kompass-Knöpfe | 2 Finger parallel hoch/runter |
| Zoomen (bis ganz nah, Blick dann flacher) | Mausrad zum Mauszeiger, Touchpad: Spreizen, Bild↑/↓ zur Bildmitte | 2 Finger spreizen, zur Fingermitte |
| Kamera-Knöpfe | Kompassnadel oben auf dem Rahmen der Minikarte: Klick blendet acht runde Messingknöpfe im Rahmen ein oder aus (Drehen oben, Neigen und Zoom rechts, Burg und Norden unten); Tippen = ein Schritt, Halten = fortlaufend; Hover zeigt, wie es ohne Knopf geht. Eine normale Karte startet zu, der Zustand wird gemerkt (`cameraKnobs`), die Einstellung „Kompass an der Minikarte“ blendet alles aus. Ein Tutorial-Schritt öffnet sie mit `hint={"ui": ["compass-toggle"]}` | kleines N an der Minikarte (Karte aufklappen), öffnet ein Menü mit denselben Aktionen |
| Bauen | Leibeigene: Aktionsleiste „Bauen“ (B) → Baumenü, Klick setzt, Rechtsklick bricht ab | „Bauen“ → Baumenü, Tippen, „Hier bauen“ |
| Gebäude-Infos (Infoleiste über der Tafel) | Maus über die Kachel | Kachel lang drücken, Loslassen blendet aus |
| Untätige Leibeigene | Taste . | Knopf „Untätige“ |
| Pause (Spiel und Animationen stehen, Welt in Graustufen, Schild „Pausiert“ unten; Befehle bleiben möglich) | Leertaste | Knopf |
| Baumenü-Gruppe | Reiter (nur wenn nicht alle Gruppen nebeneinander passen) | Reiter |
| Heldenfähigkeit | X, C – nur wenn ein Held allein ausgewählt ist (bei gemischter Auswahl Hinweis statt Knöpfen) | Knopf |
| Steuergruppe merken | Umschalt+1–9 (Strg+1–9, wo der Browser es durchlässt) | Knopf „Als Gruppe merken“ |
| Steuergruppe abrufen | 1–9, zweimal: Kamera hin | Gruppenschild über der Karte |
| Zur Burg | H | Knopf „Burg“ |
| Leibeigene greifen an | Rechtsklick auf einen Gegner (wie auf einen Baum) | Gegner antippen |
| Held finden | Porträt über der Karte | Porträt |
| Alle Truppen | Knopf „Truppen“ | Knopf „Truppen“ |
| Minikarte | Klick/Ziehen | Tippen (Kartenknopf unten rechts klappt Minikarte und Schnellzugriff auf) |
| Figuren über die Minikarte schicken | Rechtsklick auf die Minikarte (Strg: Angriffsbewegung) | Tippen auf die Minikarte, solange Figuren ausgewählt sind |
| Einen Schritt zurück (Platzieren → Baumenü → Aktionsleiste → Auswahl aufheben → Menü) | Esc | „‹ Zurück“, „Abbrechen“, ✕ |
| Symbol erklären | Maus darüber halten | lang drücken (löst nichts aus) |

**Mauszeiger und Klickbestätigung** (wie im Vorbild): Über der Karte ist der Zeiger ein gemalter Ritterhandschuh
im warmen Silber der übrigen Werkzeuge. Mit ausgewählten Figuren zeigt er, was ein Rechtsklick bewirkt: Axt über einem Baum, Spitzhacke über
einem Haufen, Hammer über einer eigenen Baustelle oder einem beschädigten Gebäude, Schwert über einem Gegner und im
Angriffsmodus (`src/game/cursors.js`, Bilder aus `scripts/art/`, siehe docs/SYMBOLE.md). Zeiger und Befehl kommen aus
derselben Planung (`Engine.planCommandAt`). Nur ein Laufbefehl bekommt am Ziel eine Bestätigung: ein Ring wie der
Auswahlring, aber dunkel, breitet sich wie ein Tropfen im Wasser einmal nach außen aus und verblasst (0,45 s, `src/render/orderMarker.js`, über
`GroundMarks`, am Hang geneigt, wächst mit dem Kameraabstand), auch bei Befehlen über die Minikarte. Auf
Touch-Geräten gibt es keinen Zeiger, die Bestätigung beim Laufen bleibt.

**Auswahlrahmen** (`src/game/boxSelect.js`, `Input.showBox`): Ab 8 px Zug erscheint der Rahmen. Er ist ein einziges
Element mit eigener Compositor-Ebene (`will-change: transform`), das dauerhaft in der Seite bleibt; Ziehen verschiebt es
per `transform` und ändert nur die Größe, Ein-/Ausblenden schaltet eine Klasse. Während des Ziehens wird nichts
gerechnet – welche eigenen Figuren drin liegen (`unitsInBox`, projiziert nur Leibeigene, Hauptleute und Helden), ermittelt
`Engine.selectBox` erst beim Loslassen. Ein Zug pro Mausbewegung kostet so unter 1 ms.
Die Karte bricht den `mousedown` der linken (und mittleren) Taste ab: Firefox verfolgt sonst bei jedem Linksklick eine
eigene Drag-and-Drop-/Markier-Geste (bis zur Zugschwelle mit erzwungenem Layout je Mausbewegung) und wertet sie nach
wenigen Pixeln aus – genau dann, wenn der Rahmen startet. Weil damit auch der Fokuswechsel entfällt, gibt `releaseFocus`
den Fokus aus Eingabefeldern (Code-Editor) selbst ab, damit die Tastenkürzel nach einem Klick auf die Karte wieder greifen.

**Doppelklick/Doppeltippen** (bewusste Abweichung vom Vorbild, übliche RTS-Steuerung): Zwei Klicks bzw.
Tipper binnen 400 ms und 24 px auf eine eigene Figur wählen alle eigenen Figuren derselben Art, deren Fußpunkt
im sichtbaren Kartenausschnitt liegt (Bild ohne die von Leisten verdeckten Ränder oben/unten). Gleiche Art:
Leibeigene, Miliz, Hauptleute mit demselben Einheitentyp (samt Trupp) – alle Helden gelten als eine Art, weil
jeder Held einzigartig ist. Gegner, Gebäude und Figuren außerhalb des Bildes bleiben außen vor; ein
Doppelklick auf etwas anderes wirkt wie zwei einfache Klicks. Reine Rechenfunktionen in
`src/game/sameType.js`, die Auswahl bleibt Oberflächenzustand (kein Befehl an die Simulation).

**Picking** (`Renderer.pickEntity`): Figuren sind instanziert und nicht per Raycast treffbar. Gewählt wird im
Bildraum über die Achse Fuß–Kopf jeder Figur (gezeichnete Lage samt Versatz), Regeln als reine Funktion
`pickFigure` in `src/render/pick.js`: nur in diesem Bild gezeichnete Figuren (`meshLvl ≥ 0`, nicht
weggeschnitten, nicht im Nebel), Fuß- und Kopfpunkt im Sichtvolumen (NDC-Tiefe −1…1), getroffener Achsenpunkt
im Bild, Fangradius 0,32 × Bildhöhe der Figur, mindestens 9 px (Touch 16 px), höchstens 64 px; die dem Zeiger
nächste gewinnt. Gebäude, Fallen und Geschütze per Raycast (nur sichtbare Netze), das Nähere gewinnt.
Früherer Fehler: Eine Figur knapp unter bzw. hinter der Kamera (Tiefe vor der nahen Schnittebene) bekam
riesige Bildkoordinaten und damit einen riesigen Fangradius – ein Klick auf leeren Boden wählte sie, sie lief
von außerhalb des Bildes heran (häufiger bei vielen Figuren, z. B. „Gewimmel“). `Renderer.project()` meldet
solche Punkte als `behind`.

Die Kamera folgt der Hand direkt wie ein Kartenprogramm (Vorbild three.js `MapControls`, Gesten wie
MapLibre), ohne Nachgleiten oder Nachwippen: Die Kameralage ist eine reine Funktion von Ziel, Drehung,
Neigung und Abstand (`CameraRig.pose()`). Ziehen greift den Boden, der Punkt unter Maus bzw. Finger wandert
mit. Mausrad und Zwei-Finger-Zoom fahren entlang des Strahls durch Zeiger bzw. Fingermitte
(wie `OrbitControls.zoomToCursor`). Zwei Finger legen die Geste einmal fest: Neigen nur, wenn beide Finger
parallel senkrecht gleiten; sonst Zoomen und Verschieben, Drehen erst ab 25 px Drehweg (wie MapLibre), damit
ein Zoom nicht nebenbei dreht. Randscrollen läuft sanft an und endet, sobald die Maus das Fenster verlässt
(auch nach oben in die Browserleiste). Es wirkt nur im Spielbereich und nie mit gedrückter Taste; ein Druck
außerhalb des Spielbereichs (z. B. Trennlinie des Programmfensters) sperrt es, und kommt der Zeiger von dort
direkt in den Randstreifen, scrollt es erst, nachdem er einmal auf der Karte war (`src/game/edgeScroll.js`).

### Maus oder Touchpad

Der Browser meldet Mausrad und Touchpad-Wischen gleich als `wheel`. `src/game/wheelKind.js` unterscheidet sie nach der
Form der Ereignisse: ganze, große Schritte (≥ 50 px) oder Zeilenmodus = Mausrad (zoomt), kleine oder bruchzahlige
Schritte und seitliche Bewegung = Touchpad (verschiebt die Karte, Alt + Wischen dreht), Strg = Spreizen (zoomt). Ein
laufendes Wischen bleibt 600 ms ein Touchpad (Auslaufen). Das bleibt eine Schätzung: Die Einstellung `wheelDevice`
(Automatisch, Maus, Touchpad) legt es fest. Alt + linke Taste ziehen dreht und neigt wie die rechte Taste, damit
Laptops ohne mittlere und bequeme rechte Taste die Kamera ganz steuern können.

## Licht und Bildabschluss

- **Stimmung je Wetter** (`MOODS` in `src/render/environment.js`): warme Sonne gegen kühles Himmelslicht, gilt auf allen Grafikstufen.
- **Fenster und Nässe** (`src/render/snow.js`, im selben Shader wie der Schnee): Scheiben leuchten je Wetter (`LAMPS`), im Regen sind
  Dächer dunkler und spiegeln den Himmel. Was leuchtet, sagt die Maske der Modelle
  ([MODELLE.md](MODELLE.md#relief-und-lichtmaske-relief)); ohne Maske (lod2, „niedrig“) gelten Flächen als Scheibe, die gelb sind **und** genau senkrecht stehen. Verkohlte Häuser sind dunkel.
- **Bildabschluss** (`src/render/finish.js`, `finishShaders.js`), nur „mittel“ und „hoch“: Die Szene wird in ein Zwischenbild mit Tiefe
  gezeichnet, danach folgen sieben Vollbild-Schritte: weicher Schatten in Ecken (`shade`, auf „mittel“ in halber Größe), Leuchten von
  Feuer und Fenstern (`glow`), Farbstimmung (`tone`, `FINISH_MOODS`). „Niedrig“ zeichnet direkt auf den Schirm.
- **Wer am Eckenschatten teilnimmt**, steht im Alpha des Zwischenbilds: 1 feste Dinge, 0,5 dünne (`material.userData.thin = true`, z. B.
  Gras: nimmt Schatten an, wirft keinen), 0 was darüberliegt. Rauch, Balken und Marker löschen ihn von selbst (`markMaterial`), der Nebel
  des Krieges blendet ihn aus (`fog.js`). Die Zeichenfläche ist deshalb undurchsichtig angelegt.
- **Ausprobieren:** `?finish=0` ohne alles, `?finish=shade,glow,tone` einzelne Teile.
- **Kosten** (Vergleichssiedlung, 960×600, ohne Grafikkarte): „mittel“ +7 Zeichenaufrufe, Dreiecke und Bildzeit gleich
  (984 → 982 ms), „niedrig“ unverändert. Auf echter Grafikkarte und echtem Handy nicht gemessen.

## Ufer und Wetter

Nur Darstellung, die Regeln stehen in [SPIELREGELN.md](SPIELREGELN.md#9-wetter). Vorher/nachher: [Bildbogen](images/look/water.jpg).

- **Ufer** (`shore.js`, „mittel“ und „hoch“): Wasser und Boden lesen dieselbe Feldkarte (`waterField.js`) und dieselbe Uhr. Schaumlinien
  rollen heran (`water.js`), am Rand läuft die Welle als dünner Film den Boden hinauf (`kBeach` in `puddles.js`), dahinter bleibt nasser
  Sand, der langsam trocknet. Kleine Gewässer schwappen kaum (`landStretch`), am steilen Ufer wird nur der Fuß nass und dunkel.
- **Nasser Boden** (`puddles.js`): eine GLSL-Funktion `kGroundWater()`, `terrain.js` ruft sie nur auf. Pfützen stehen in den Mulden des
  Bodenrauschens auf blanker Erde, Gras wird dort nur dunkel. `uWet` steigt in 8 s und fällt in 25 s (`settleWet`).
- **Regen und Schneefall** (`rain.js`): ein Zeichenaufruf, die Bewegung rechnet der Vertex-Shader. Der Kasten folgt der Kamera und wächst in
  Zweierstufen mit dem Abstand; zwei Stufen blenden ineinander (`fallSteps`), darum springt beim Zoomen nichts. Spritzer (zweiter Aufruf)
  nur unter Abstand 24 und nicht auf „niedrig“. Mengen in `FALL`.
  Wege und Uhren falten sich auf der CPU (`foldWay`, `SHORE_TURN`, `REPEAT` der Wolken): Der Shader bekommt auch nach Stunden kleine Zahlen.
- **Wolkenschatten** (`cloudShadow.js`): dämpfen das Sonnenlicht im Shaderbaustein `lights_fragment_begin` von three.js, also für alle
  beleuchteten Materialien gleich. `installClouds()` läuft beim Laden des Moduls, vor dem ersten Material; findet es die Stelle nach einem
  three.js-Update nicht mehr, schlägt `tests/render/weather.test.js` an. Aus auf „niedrig“ und im Winter (Eis bleibt unbewegt).
- **Winter** ([Bildbogen](images/look/winter.jpg)): Das Eis ist ein blasses, gemaltes Blau (`iceColour` in `water.js`) mit wenigen auslaufenden
  Rissen und verwehtem Pulverschnee, alles ohne Zeit, denn Eis bewegt sich nicht. Häuser (`snow.js`): Stroh hält am Hang etwas mehr Schnee als
  Ziegel, die gelben Markisen fast keinen, Laub in Gärten und an Hausbäumen ist bereift (alles erkannt an der gemalten Farbe, Teamfarben ausgenommen), am Fuß der Wände liegt eine
  Verwehung. Die Höhe über dem Boden kommt aus `aFoot` (`measureFoot`), weil komprimierte Netze ihren Ursprung in der Mitte haben.
- **Striche auf offenem Wasser**: zwei feste Muster im rechten Winkel; je nach Kameradrehung blendet das liegende ein und das stehende aus.
- **Ferne Blitze** (`lightning.js`): alle 25–70 s Regen ein weiches Aufhellen des Himmelslichts, nie bei `prefers-reduced-motion`.
- **Ein Wind** (`wind.js`, [BODEN.md](BODEN.md)): Außer Gras und Bäumen folgen ihm Fahnen und Wäsche (`wave.js`), Rauch, Dampf und Flammen
  (`wind` je Teilchen in `effects.js`), die Schräge von Regen und Schnee (`FALLS`) und die Wolkenschatten (`CLOUD_SPEED`). Regen und Wolken
  zählen ihren Weg Bild für Bild weiter, darum springt bei Böen oder Windwechsel nichts. Der übliche Wind (`USUAL_WIND`) quert
  das Bild der Startkamera schräg, sonst sähe man Fahnen nur von der Kante und ohne Teamfarbe. Die Striche auf offenem Wasser haben eine
  eigene feste Richtung (`SWELL` in `water.js`), grob mit dem Wind. Mühlenflügel und Wetterhähne folgen ihm nicht.
- **„Niedrig“** behält das einfache Ufer; Pfützen ohne Ringe, weniger Tropfen und Flocken.
