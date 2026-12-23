# Figuren-Bausatz Kronland

Aus dem Vier-Ansichten-Bogen einer Figur wird in Python ein fertiges GLB: Formen (Abstandsfunktionen) → feines Netz → Spielnetz (rund 30.000 Dreiecke) → Farbe, Relief, Glanz (2048er Texturen) → Skelett, Stoff, Bewegungen. Kein Blender, keine Netzdienste, keine Bildgenerierung.

## Einrichten
`./setup.sh` legt `.venv` an (Python 3.11, Versionen in `requirements.txt`) und druckt den Python-Pfad. Danach immer `PY fig.py <figur> <stufe> --sheet <bogen.png> --work <ordner>`. Der Bogen kann auch in der Variablen `SHEET` stehen oder als `figures/<figur>/sheet.png` liegen, Arbeitsordner ist sonst `work/<figur>`. `--procs 2` ist die Zahl der Prozesse (auf geteilten Rechnern so lassen).

## Was wo liegt
- `engine/` rechnet, dort ändert man für eine Figur nichts: `sdf` Grundformen, `figure` Part/Figure/tool/prop, `hi low tex asm` Netze und Texturen, `rig collide cloth motion clips` Bewegung, `view` Bilder, `check` Messung.
- `blocks/` sind die Bauteile: `mats` Stoffe, Leder, Metall, Holz, Haut und Aufgemaltes (Naht, Nieten, Kratzer) · `head` Kopf Mann, Bart, kurzes Haar · `face` Kopf für Frauen, Mädchen, Jungen · `hair` Strähnen, langes Haar, Zopf, Dutt · `hats` Mützen, Hüte, Kapuze, Helm · `trunk` Rumpf, Hemd, Gürtel, Schnalle, Knöpfe, Schürze, Träger, Halstuch · `wear` Weste, Mantel, Rock/Kittel/Kleid, Umhang, Schnürung, Tasche, Kragen · `arms` Arme, Ärmel, Armschienen, Hände · `legs` Hose, Stulpen, Stiefel · `weapons` Schwert, Scheide, Speer, Stab, Axt, Schild, Bogen.
- `figures/<name>/figure.py` mit `build()` ist die Figur, `shapes.py` eigene Formen, `clips.py` eigene Bewegungen. Vorlagen: `smith` (Mann, Schürze, Hammer, eigene Clips), `nelia` (Frau, Zopf, Umhang, Schwert). `muster` zeigt Hüte, Helm, Kapuze, Kopftuch, langen Mantel, Speer, Axt, Schild, Bogen, Stab: `MUSTER=0..4 PY fig.py muster look f:60_800 s:60_800 --q 3.5`. Diese Teile sind nur als Standbild geprüft, noch in keiner fertigen Figur bewegt.
- `data/motions.json` sind die sechs gemeinsamen Bewegungen (30 Bilder/s).

## Maße
Alles in Figur-Einheiten = Bogenpixel eines 1183 px hohen Bogenmännchens: x nach rechts im Bild (seine linke Seite ist +x), y = Bogenzeile nach unten, Boden bei 1250, z nach vorn. In `Figure(views=dict(front=dict(x=…,box=(…)),side=…,back=…), ground=…, top=…, scale=…)` stehen die Spalten der Körperachse, Bodenzeile und Scheitelzeile des Bogens; bei anderer Größe `scale` so wählen, dass die Figur zur Größe der anderen passt (Schmied: Scheitel 55, Boden 1250). `side` ist die Ansicht, in der die Figur nach rechts schaut; Achse = Spalte, an der z = 0 sein soll (Mitte des Halses/Körpers).

## Reihenfolge
1. Ordner anlegen, ähnlichste Figur kopieren, Achsen eintragen, `grid` ansehen. `grid f:55_400_-150_150` zeigt einen Ausschnitt mit Messlinien (`f s b`, Zeilen, Spalten relativ zur Achse).
2. Umrisse ablesen: `rows front 400 450 500` druckt die Kanten des Umrisses je Zeile. Breiten W aus Vorderansicht, Tiefen F und B aus der Seite, als Paare Zeilen/Werte in Torso, Trousers, Head. Gelenke `F.J` (Hüfte, Knie, Knöchel, Schulter, Ellbogen, Handgelenk) auf die Bildmitte der Glieder setzen, `arm.joints()` und `boots.joints()` liefern sie schon.
3. `look` nach jeder Änderung (20–40 s, mit `--parts face,eyes` oder `--q 5` wenige Sekunden). Erst Gesamtumriss, dann Kopf, dann Einzelheiten. Köpfe entscheiden über die Ähnlichkeit: `look f:55_400_-150_150 s:55_400_-150_150 --q 1.5 --parts face,eyes,ears,brows,hair`.
4. `hi low tex static compare` (zusammen rund 3 min). `compare.png` und `compare_head.png` öffnen und streng vergleichen. Die Zahlen: Deckung der Umrisse (über 0,9 gut) und Farbabstand.
5. `rig` (rund 2 min; `rig walk idle` nur einzelne), `clips` für die Bilderbögen, `close walk:31:s:600_1250` für Ausschnitte, `check` für die Messung.
6. `all` macht 4 und 5 in einem Zug. Einzelne Teile neu: `hi --parts hat`, danach `low tex static`.

## Kopf einer Frau (`blocks/face.py`)
`head=Face(…)`, dann `F.add(head.parts(), head.neckpart(body))`. Ohne Angaben ist es Nelias Gesicht, also immer mehrere Werte ändern, sonst sehen sich alle ähnlich. Zuerst Lage und Größe: `row` Bogenzeile der Augen (252), `k` Kopfgröße gegen Nelia, `z` nach vorn. Danach nach Bogen:
| Bereich | Werte (Vorgabe; sinnvoller Bereich) |
|---|---|
| Form | `width` 1 (.92–1.08) · `cheek` 1 (0–1.6 voll) · `jaw` 1 (.86–1.1) · `chin` 1 (.8–1.3) · `chinlen` 0 (−8…10 px) · `forehead` 0 (px höher) |
| Augen | `eye` 1 (.8–1.1) · `eyegap` 0 (±4 px) · `slant` 0 (−3…6 px, außen höher) · `eyeopen` 1 (.7–1.05) · `iris` 1 · `lash` 1 (0 ohne, .5 alte Frau, 1.3 kräftig) · `fold` 1 (Lidfalte) · `iriscol` |
| Nase | `nose` 1 (.85–1.25) · `nosew` 1 (.85–1.3) · `noseup` 0 (Spitze hoch, −3…5) · `bridge` 0 (−3…5) · `hump` 0 (0–4 Höcker) |
| Mund | `mouth` 36 (halbe Breite, 28–42) · `lips` 1 (.6–1.6) · `smile` 7 (0 ernst, 9 lacht) · `mouthrow` 0 · `lipcol` |
| Brauen | `brow` 1 (Dicke) · `browup` · `browarch` · `browgap` · `browcol` (drei Farben) |
| Haut | `skin` · `blush` .75 · `blushcol` · `freckles` 34 (0 ohne) · `age` 0–1 (Falten, Tränensäcke, schmalere Wangen) · `ear` |
Beispiele: `figures/muster` (`MUSTER=1` schmal und dunkel, `2` alt, `3` rund und blauäugig). Stark geändertes Kinn (`jaw` unter .9 mit `chinlen` über 5) von vorn ansehen, es setzt sich sonst knubbelig ab.
Haar darüber: `Combed` als Grundform, dann Strähnen mit `locks([[(x,Zeile,z,Radius),…],…])`; `hair.at(Grad,Zeile,Abstand,Radius)` liefert Punkte auf dem Haar (0 vorn, 90 seine linke Seite, 180 Nacken). Breite Strähnen (Radius 18–26, `flat=.4`) nach hinten, Pony am Scheitel beginnend und von der Stirn abgehoben, 8–12 lose Härchen (Radius 1.7) als eigenes Teil `name='wisps'`, `vox=.6`. Enden mit Radius 1, die Spitze 12–19 px über dem Haar, sonst verschwindet sie in der Lage darunter.
Umhang: zuerst `cape=Cape(…)` anlegen, bei Weste `keep=lambda P:~cape.covers(P)` und beim Ärmel `cape=cape` mitgeben; in Clips mit weit zurückgezogenem Arm `arm_back=8…12`.

## Teile anlegen
`Part(name, f, stoff, uv, bind, mirror, tri, dens, vox, deco, …)`. `f(x,y,z)` ist der Abstand (innen negativ). `mirror=True` baut nur seine rechte Seite (x<0; in f mit |x| rechnen). `bind` sagt, welche Knochen ziehen: `head`, `neck`, `chest`, `hips` starr · `trunk` Rumpf · `('arm',(-22,18,.1))` Ärmel, letzter Wert Anteil des Unterarms (1 bei langen Ärmeln) · `forearm` · `hand` mit Fingern · `legs` · `shin` · `boot` · `drape` Umhang über den Schultern (geht mit dem Ärmel darunter mit) · `tool:<name>` fest in der Hand · `prop:<name>` nur in bestimmten Clips · `trunk+<tuch>` oben Rumpf, unten Stoff · `cloth:<tuch>` ganz Stoff. Dazu gehört `F.cloth.append(Panel(name, rest, …))` oder `Strand(name, punkte)`; `rest(u,v)` ist die ruhende Fläche, `hits` die Knochen, auf denen sie liegt.
Werkzeug: `F.tool(name,'R',grip=Punkt,axis=Richtung zum Kopf,face=Schneide,hide=(…))`, mit `only=('attack',)` nur in diesen Clips sichtbar (Schwert); Hand mit `Hand(grip=Radius)`; `grip_point()` und `grip_axis()` liefern Ort und Richtung des Griffs. Eigene Clips: `F.clips['sägen']=dict(own=f,frames=40)` mit `f(p,t)` (siehe `smith/clips.py`); geteilte Clips übernehmen Einstellungen aus `engine/clips.py: STANDARD`, einzelne Werte überschreiben mit `F.clips['walk']=dict(press=30)`.

## Abnahme
Bilder ansehen, nicht nur Zahlen. Jede Bewegung in mehreren Momenten von vorn, Seite und hinten.
- Ähnlich in allen Ansichten: Kopfform, Augen, Haar, Verhältnisse, Farben.
- Magenta bleibt reines Magenta (`team()`), nichts anderes ist magenta: das Spiel färbt es in die Teamfarbe um.
- Keine Löcher, keine Innenseiten sichtbar, nichts sticht durch (Kleidung an Achsel, Schritt, Knie, Gürtel).
- Füße rutschen nicht und stecken nicht im Boden, Werkzeug fest in der Hand, Finger geschlossen darum.
- Gehen: Kopf geht mit. Stehen: ruhig, Arme nah am Körper. Schleifen schließen ohne Ruck.
- Vorlage unter 34.000 Dreiecke, `check` ohne unerklärte `!!`. Fürs Spiel daraus Nahfassung ≤ 16.000 und Fernfassung ≤ 2.100 Dreiecke.

## Fallen
- Mehrere Ausschnitte mit Leerzeichen trennen (`f:55_400 s:55_400`), Kommas nur ohne Zeilenangabe (`f,s,b`).
- Umhang an den Schultern mindestens 10 Einheiten weiter als der Ärmel, sonst franst die Kante aus. Vorgaben der Hüte passen zu diesen beiden Köpfen, bei anderen `row`, `crown`, `r` anpassen.
- Bilder erst öffnen, wenn die Stufe fertig ist (`total` im Protokoll), sonst sieht man den alten Stand.
- Zwei Lagen mit weniger als 4 Einheiten Abstand stechen in Bewegung durch. Untere Lage weglassen (`keep`) oder beide gleich binden.
- Lose Teile (Schürze, Halstuch, Umhang) brauchen `loose=True`, sonst wird entfernt, was sie verdecken, und in Bewegung klafft ein Loch.
- Körper darunter immer weiter bauen als sichtbar (Hals in den Kragen, Unterarm in den Ärmel, Bein in den Stiefel).
- Falten mit `folds`/`vnoise` nur mit Koordinaten, die am Übergang (hinten, x=0) stetig sind, sonst sieht man eine Naht; rundum `wr()` nehmen.
- Mütze und Haar nicht auf den nackten Schädel, sondern auf dieselbe Haarform legen, sonst schaut Haut durch.
- Zu helle Farben im Bogen sind Licht, nicht Stoff: Farbe aus mittelhellen Stellen lesen. Das Licht im Spiel kommt dazu.
- Schultergelenk eher tief und innen (Mitte des Oberarms), sonst reißt die Achsel beim Jubeln.
- `maximum.at`/Python-Schleifen über Punkte vermeiden, `f` wird millionenfach ausgewertet.
- Der Collider entsteht aus den Teilen: ein großer Gegenstand am Gürtel hält die Arme fern (`solid=False` nimmt ihn heraus).
