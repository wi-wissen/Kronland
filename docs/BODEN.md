# Bodentexturen

Der Boden besteht aus sechs gemalten, nahtlos kachelbaren Texturen: Gras, Wiese, Erde, Sand, Fels und Schnee.
Sie entstehen per Bild-KI, sind auf die Farbwelt des Spiels angeglichen und liegen als Bilddateien vor.
Fehlt eine Datei, malt das Spiel die Art wie früher im Code (`src/render/textures.js`).

![Vorher/nachher in Spielhöhe](images/ground-desktop-d28.webp)

## Im Spiel

| Was | Wo |
|---|---|
| Dateien | `public/textures/ground/<art>.webp` (1024 px), `<art>-512.webp` (512 px) |
| Laden | `loadAssets()` lädt sie vor dem Spielstart mit (`loadGroundImages`), nur die Größe der Grafikstufe: hoch 1024, mittel und niedrig 512 (≈ 1,3 MB bzw. 0,4 MB) |
| Mischen | Gelände-Shader in `src/render/terrain.js`: Gewichte je Ecke, helle Stellen setzen sich durch, Fels an Klippen von drei Seiten projiziert. Rauschen in drei Maßstäben (`tMacro`: Landschaft, Flecken, Kanten) bricht die geraden Kanten zwischen den Netzpunkten |
| Wiese | zwei große Farbtöne (kühl und satt, sonnig und trocken) mit gebürsteter Grenze, dazu strohfarbene Tupfer; gemalte Blumen nur in Schwaden; neben blanker Erde kurzes, trockenes Gras |
| Wald | unter dichten Bäumen dunklerer, bräunlicher Boden mit kahlen Stellen (`forestCover`, Stand beim Start: ein gerodeter Wald behält ihn) |
| Fels | warmgrau, gebrochen in Bänke, Grate und Rinnen ([Klippen und Berge](#klippen-und-berge)), auf Absätzen und flachen Stellen Gras, am Rand ausgefranst mit Kies aus demselben Stein. Lose Felsen und Gipfel sind im selben Warmgrau bemalt ([MODELLE.md](MODELLE.md#felsen-und-rohstoffhaufen)). Nur wo die Karte eine Klippe hat; kurze steile Stufen in der Wiese sind Böschungen aus Erde und Gras |
| Kachelung | eine Textur deckt 6 Kacheln ab (Fels 9); ab Stufe „mittel“ zweimal gegeneinander gedreht abgetastet, auf „niedrig“ dient die zweite, gröbere Abtastung nur als Hell-Dunkel |
| Rückfall | ohne Datei (oder offline ohne Cache) die im Code gemalte Textur; `texture.userData.painted` zeigt, woher sie kommt |
| Gebäude | stehen direkt im Gras bzw. Schnee, ohne aufgemalten Erdfleck. Blanke Erde entsteht nur durch die Spuren der Simulation (SPIELREGELN.md, Spuren): Vielbesuchte Gebäude bekommen einen Trampelpfad zur Tür, selten besuchte bleiben grün. Gras und Blumen auf und direkt neben der Grundfläche werden ausgeblendet |
| Kosten | auf „niedrig“ 10 statt 12 Texturzugriffe je Bildpunkt |
| Offline | nicht vorab im Cache der PWA (je Gerät nur eine Größe), sondern beim ersten Laden (`textures`) |

## Klippen und Berge

![Vorher/nachher](images/look/rocks.jpg)

Die Simulation kennt nur eine Höhe je Kachel, allein sähe das aus wie Teig. `src/render/cliff.js` bricht den Fels **nur im Bild**; Höhen, Karte und Begehbarkeit bleiben.

| Was | Wie |
|---|---|
| Netz | Zellen auf gesperrten Klippenkacheln werden geteilt (`cliffDetail`: hoch 3, mittel 2, niedrig 1 = gar nicht), aber nur, wo die Form es braucht (`EVEN`). Die neuen Punkte hängen hinten am Geländenetz: gleiches Material, kein zusätzlicher Zeichenaufruf |
| Form (`breakPoint`) | Wände werden **waagerecht nach innen** versetzt (Rippen und Rinnen in Falllinie, schräge, ungleich dicke Bänke), Kämme bekommen Sättel. Ein Versatz in der Höhe würde steile Dreiecke zu Falten strecken |
| Grenzen | An jeder Kante zu einer Kachel, die keine Klippe ist, ist der Versatz genau 0; nichts verlässt die Klippenkacheln. Der gezeichnete Fels ragt höchstens `CREST` (0,3 Kacheln) über die Sim-Höhe, verdeckt also nichts Neues |
| Höhen | `terrain.heightAt()` = Boden der Simulation (Figuren, Gebäude), `terrain.surfaceAt()` = gezeichnete Oberfläche (Anklicken, Kamera, Steine auf dem Fels, Pinsel im Editor) |
| Farbe (`rockGlsl`) | dieselben Bänke wie im Netz (`bedOf`), dazu je Punkt die Krümmung (`splatB.w`): Rinnen dunkel, Kanten hell, wenige gemalte Risse. Niedrig: kräftige gemalte Schichtlinien statt Form |
| Schnee | nur nach der Neigung, mit klarer Kante, dazu Bänder auf den Absätzen; im Winter dunkler Fels |
| Geröll (`rubble`) | Blöcke unter den Wänden, Halme auf Absätzen, nur auf gesperrten Kacheln, nicht im Schnee; auf „niedrig“ keines |

Werte stehen oben in `cliff.js`, Tests in `tests/render/cliff.test.js`.

## Neue Texturen erzeugen

```bash
node scripts/asset-gen/ground.mjs gen all                          # je Art ein Kandidat (Seedream 5.0 Flash, 1K)
node scripts/asset-gen/ground.mjs gen grass --model openai/gpt-image-2 --n 2
node scripts/asset-gen/ground.mjs sheet                            # Übersicht, je Kandidat 2×2 gekachelt
node scripts/asset-gen/ground.mjs use grass 2-gpt-image-2.webp     # übernehmen → public/textures/ground/
```

1. **Erzeugen** (`gen`): Prompt = gemeinsamer Stil (`GROUND_STYLE`: von oben, gemalt wie ein warmer Animationsfilm,
   gleichmäßiges Licht, keine Schatten, kein Rand, kein Raster) plus Inhalt je Art (`GROUND_KINDS`). Kandidaten landen
   unter `assets-src/ground/<art>/<nr>-<modell>.webp`, Prompt, Modell und Kosten in `assets-src/ground/ground.json`.
2. **Auswählen** (`sheet`): `assets-src/ground/candidates.webp` zeigt jeden Kandidaten 2×2 gekachelt. Gut sind
   gleichmäßige Bilder ohne einzelne auffällige Formen (die wiederholen sich sichtbar) und ohne dunklen Rand.
3. **Übernehmen** (`use`):
   - 2 % Rand abschneiden (`--crop`).
   - Mittlere Farbe auf die Farbwelt des Spiels schieben (`GROUND_TARGETS`, gemessen an den früheren, im Code
     gemalten Texturen). Die gemalten Hell-Dunkel-Unterschiede bleiben dabei erhalten; abschalten mit `--keep-colors`.
   - Nahtlos machen (`scripts/asset-gen/groundtex.mjs`).
   - Als WebP in 1024 und 512 px schreiben.

**Nahtlos:** Bildmodelle liefern selten von selbst kachelbare Bilder. Das Bild wird erst waagrecht, dann senkrecht
mit einer um die halbe Kante verschobenen Kopie gemischt. Am Rand zählt nur die Kopie, deren Inhalt dort über den Rand
hinweg stetig ist, in der Mitte nur das Original. In der Übergangszone (22 % der Kante) setzt sich das Hellere durch,
damit kein gleichmäßiger Doppelbelichtungs-Streifen entsteht.

**Modelle und Kosten** (OpenRouter, Bild-Schnittstelle `/api/v1/images`, 1024 px):

| Modell | Kosten je Bild | Eindruck |
|---|---|---|
| `openai/gpt-image-2` | 0,007–0,014 $ | malerisch, satt (wird angeglichen); gewählt für Gras, Wiese, Erde, Fels, Schnee |
| `bytedance-seed/seedream-5-0-flash` | 0,018 $ | weicher, blasser, teils mit dunklem Rand; gewählt für Sand |
| `google/gemini-3-pro-image` | – | brach in der Cloud-Umgebung ab (Antwort nach > 30 s) |

Der erste Satz hat 0,18 $ gekostet (12 Kandidaten).

## Wiese: Rasen, Büschel, Blumen

Von nah ein geschlossener Rasen aus undurchsichtigen Halmen, aus Spielhöhe Zonen aus kurzem und hohem Gras mit Blumeninseln. Alles im Code
gebaut, nur Darstellung (`src/render/sward.js`, `meadow.js`, `nature.js`, `Renderer.buildScatter`).

![Vorher/nachher](images/look/meadow.jpg)

| Was | Wo |
|---|---|
| Karte der Wiese | `Sward.refresh`: 4 Bildpunkte je Kachel. Wo wächst etwas, wie hoch, welchen Schatten wirft hohes Gras. Große, klar getrennte Zonen (`grassPatch`), dazu Säume aus hohem Gras an Waldrand, Felsfuß und hinter dem Ufersand (`tallField`), niedrig zwischen Blumen, kurz mit ausgefranstem Rand neben Häusern, nichts darunter. Neu gerechnet, wenn sich Gelände oder Häuser ändern |
| Kanäle | R wächst etwas, G Höhe, B Kante (0,5 neutral, darüber Schatten, darunter Sonnenrand), A Blumen. Deren Farbe mal Menge liegt in einer zweiten Textur (`Sward.bloomTex`, `DRIFT_COLOURS`) |
| Aus Spielhöhe | trägt der **Boden** die Zonen, nicht die Halme: kurzes Gras hell und warm, hohes dunkel und kühl (`kZoneColour`), sonniger Saum an Pfaden (`kHemColour`) |
| Gleiche Farbe | Boden und Pflanzen nutzen dieselben Shader-Zeilen (`GRASS_TONE_GLSL`, `ZONE_GLSL` in `meadow.js`). Wer die Wiesenfarbe, Nässe am Ufer (`kGroundShade`) oder Erdränder (`kDirtOf`) ändert, ändert sie **dort** und trifft beides |
| Deckung (`coverShader`) | Farbe und Wuchs je Ort, einmal in eine Textur gezeichnet, auch mit den Pinselstrichen der Bodentextur. Halme und Blumen lesen nur diese Textur statt an jeder Ecke neu zu rechnen |
| Halme | Bündel aus 6 bis 7 Halmen. Je Zelle von 2 × 2 Kacheln dieselbe Geometrie, der Vertex-Shader stellt sie aufs Gelände (`Terrain.groundTextures`: Höhe und Normale). Reichweite 32 Kacheln auf „hoch“, 28 auf „mittel“, „niedrig“ keine |
| Kein Rand | Jedes Bündel endet in eigener Entfernung (`shareAt`), die übrigen werden breiter, und alle laufen in die Bodenfarbe aus (`kCalmAt`) |
| Lesbarkeit | Für den Tiefentest liegen die Halme fast flach: Auswahlringe, Münzen und Haufen verschwinden nie im Rasen. Halme bleiben unter Kniehöhe |
| Büschel | hohe Büschel nur in Gruppen in den hohen Zonen (`grassTuft`), mit eingerechnetem Schatten |
| Blumen | Inseln (`flowerDrift`), je zwei bis drei Farben (weiß, gelb, lila, rosa, Klee), am Rand auslaufend. Kein Rot: Spieler- und Markerfarbe. Der Boden malt dieselben Inseln als Tupfen (`BLOOM_GLSL`, per Hash gesetzt, wiederholt sich nicht) in Grüppchen mit Gras dazwischen, darunter ein Hauch ihrer Farbe. Weiß sticht am meisten hervor, ist darum cremig, kleiner und steht auch als Modell in Grüppchen; zwischen Abstand 17 und 9 weichen sie den echten Blumen |
| Fels | auf Klippenkacheln wächst kein Rasen (gezeichnet wird dort `terrain.surfaceAt`, nicht `heightAt`), nur einzelne Büschel in den Ritzen (`cliff.js`) |
| Wege | auf ausgetretenen Spuren wächst nichts (Spurtextur im Vertex-Shader); die Pfade selbst zeichnet der Boden |
| Kiesel | wenige im Rasen, mehr auf blanker Erde |
| Winter, Regen | im Schnee nur trockene Halme (`grassWinter`); bei Regen dieselbe Wiese, dunkler und satter: die Halme folgen der Nässe des Bodens (`uRain` = `uWet`) |
| Niedrig | keine Halme. Die Zonen liegen in den Ecken des Geländenetzes (`Sward.zonesToMesh`, Attribut `aTall`: RGB Blumen, A 1 − Höhe), kosten den Boden also keinen Texturzugriff. Blumenmodelle gibt es nur in Weiß und Rosa, darum bleiben die gemalten Tupfen auch nah stehen, nur kleiner |
| Kosten | Sand, Fels und Laufrichtung der Spuren liest der Boden nur, wo es sie gibt; das wiegt die Zonen und Tupfen auf |

**Wind** (`src/render/wind.js`): eine Richtung, eine Stärke und eine wandernde Böe für alles. Shader: `WIND_GLSL` und `windUniforms`
(`windAt` Ausschlag, `windGust` Böe). JavaScript: `gustAt` dieselbe Böe, `windVelocity` für Teilchen. `blow()` läuft einmal je Bild. Gras,
Büsche und Bäume lesen ihn, ebenso Fahnen, Rauch, Regen und Wolken ([Aufbau](ARCHITEKTUR.md#ufer-und-wetter)). Bei „Bewegung reduzieren“ fast still.

**Falle:** Three.js lädt eine Datentextur schon beim ersten Mal nur in den gemeldeten Zeilen hoch, wenn es welche gibt; der Rest bliebe null.
Zeilen darum erst nach dem ersten Hochladen melden (`Terrain.fillGround`).

## Naturtexturen (Bäume, Büsche, Holz)

Die prozeduralen Bäume und Büsche, Baumstümpfe und Schachtgerüste (`src/render/nature.js`) bekommen gemalte Struktur, ohne ein
Dreieck mehr: drei eigene nahtlose Texturen, triplanar auf die Formen gelegt. Felsen und Rohstoffhaufen sind seit Dezember 2026 eigene
Modelle mit eigener Bemalung ([MODELLE.md](MODELLE.md#felsen-und-rohstoffhaufen)); die frühere Felstextur (`boulder`) ist entfallen.

![Nahaufnahme alt/neu](images/nature-textures-closeup.jpg)

Weitere Vergleiche (Desktop und Handy, nah/mittel/Spielhöhe): `assets-src/previews/natur-texturen-*.jpg`.

| Art | Datei | Liegt auf | Wiederholung |
|---|---|---|---|
| Laub (`leaves`) | `public/textures/nature/leaves-512.webp` | Kronen der Laubbäume und Birken, Büsche | 0,8 je Kachel (≈ 5 Blattbüschel je Krone), Büsche 0,95 |
| Nadeln (`needles`) | `needles-512.webp` | Nadelbäume | 0,65 |
| Rinde (`bark`) | `bark-512.webp` | Stämme und Äste (Birke: helle Rinde mit dunklen Rissen) | 3× bzw. 2× feiner als die Krone |

Erzeugt mit derselben Pipeline (`ground.mjs` kennt die Naturarten, eigener Stil `NATURE_STYLE`: Seitenansicht,
grobe gemalte Formen mit Licht und Schatten statt Rauschen):

```bash
node scripts/asset-gen/ground.mjs gen nature --n 2          # je Art 2 Kandidaten (Seedream 5.0 Flash)
node scripts/asset-gen/ground.mjs sheet nature              # → assets-src/nature/candidates.webp
node scripts/asset-gen/ground.mjs use leaves 1-seedream-5-0-flash.webp   # → public/textures/nature/
```

Kandidaten, Prompts und Kosten: `assets-src/nature/` (`nature.json`). 10 Bilder, 0,18 $ (Nadeln brauchten einen
zweiten Anlauf: der erste Prompt ergab kleine ganze Tannen). Gewählt: Laub 1, Nadeln 3, Rinde 1, Fels 1.

**Im Spiel** (`src/render/naturetex.js`, Shader in `natureMaterial`):
- Nur die Hell-Dunkel-Struktur zählt. Je Art wird die Helligkeit auf Mittelwert 0,5 und gleiche Streuung
  normiert (`normalizedLuminance`) – die Kronen werden im Mittel weder heller noch dunkler, der Farbton und die
  Farbvielfalt bleiben die der Vertexfarben. Dazu ein kleiner Farbakzent: Lichter etwas wärmer, Schatten kühler.
- Zwei Arten teilen sich eine Textur (R = Krone, G = Rinde, `packChannels`): 3 Texturzugriffe je Pixel
  (triplanar) für Krone und Stamm zusammen. Welcher Kanal gilt, entscheidet die Vertexfarbe: Rot über Grün
  ist Stamm (braun, Birke weißlich), sonst Krone.
- Geladen vor dem Spielstart wie die Bodentexturen, immer die 512er-Fassung (≈ 0,2 MB; die 1024er bleiben als
  Vorlage). Fehlt ein Bild, bleibt das Objekt ohne Struktur.
- Stufe „niedrig“ (Handy): aus – nichts geladen, Shader ohne Struktur. Vergleich im Spiel: `?nature=off`.
- Offline: Cache `textures` (beim ersten Laden, wie die Bodentexturen).

## Ideen für später

- Eigene Textur für Wege und Waldboden; Herbst als eigene Wiesen-Textur statt Tönung.
