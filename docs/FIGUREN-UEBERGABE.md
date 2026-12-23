# Figuren verbessern: Stand und Übergabe

Einstieg für jede neue Sitzung, die an den Figuren weiterarbeitet. Technik im Detail: [MODELLE.md](MODELLE.md), Abschnitt „Figuren reparieren“.
Stand: 23.12.2026, Entwurfs-PR 91, Zweig `claude/dreamy-thompson-7s465r`. **Im Spiel ist noch keine Figur ausgetauscht.**

## Vorgaben des Maintainers
- **Keine neuen Bilder per Bild-KI** (23.12.2026, bis zur ausdrücklichen Freigabe). `buildings/ideas.mjs` nicht ausführen.
- **Entscheidung vom 23.12.2026: Alle Gebäude entstehen direkt in 3D aus einer Beschreibung, ohne gezeichneten Entwurf.** Gemeinsame Vorgabe mit
  Maßtabelle, Signaturen und Arbeitsplätzen: `scripts/asset-gen/sculpt/buildings/BRIEF.md`.
- **Kein Meshy** (keine Erzeugung, keine Credits).
- **Entscheidung vom 23.12.2026: Nelia kommt in der reparierten Fassung ins Spiel (`nelia.py`), Orrin in der neu gebauten (`fresh/orrin/`).**
  Beide werden noch nachgebessert. Der Neubau von Nelia bleibt Vorlage für andere Frauenfiguren.
- **Entscheidung vom 23.12.2026: Der neu gebaute Schmied, 3. Fassung (`fresh/v3/`), ist das Vorbild. In dieser Art sollen die übrigen Figuren
  nach ihrem Konzeptblatt neu entstehen.** Die Reparatur (`mend.py`) bleibt Rückfallweg.
- Größte Schwäche waren die Bewegungen. Die Abläufe sind bei fast allen Figuren gleich, also einmal abnehmen und auf alle übertragen.
- Gehen wie im Original, der Kopf bewegt sich mit. Stehen ruhiger als im Original, Arme nah am Körper.
- Helden und normale Figuren gehen denselben Weg.
- Im Spiel erst nach Freigabe austauschen. Der PR bleibt Entwurf.

## Ergebnisse
| Figur | Stand |
|---|---|
| Nelia, repariert | Stehen, Gehen, Rennen, Jubeln und Hieb aus `library.py`. Offen: Westensaum steht im tiefen Ausfallschritt ab, gezackter Umhangrand über den Ärmeln, einzelne magentafarbene Punkte an den Füßen beim Rennen, Schwert springt ohne Ziehen in die Hand |
| Schmied, repariert | Schmieden gefällt. Gehen und Jubeln gefielen nicht, noch nicht auf `library.py` umgestellt |
| Schmied, neu gebaut | 1. Fassung (`fresh/`) wirkte wie Spielzeug. 3. Fassung (`fresh/v3/`, ersetzt die 2.) mit Bewegungen aus `motions.json`, gerechneter Schürze, weitem Ausholen und Faust. Hammertreffer jetzt in Bild 29 statt 24 bei 1,4 s, ein Ton müsste angepasst werden. Offen: Hose dehnt sich beim Rennen, Schürzenkanten zackig, Handschuhe drücken beim Tragen und Schmieden in den Bauch |
| Orrin, repariert | `mend.py`, am Bilderbogen und in Nahaufnahmen geprüft. Der rechte Ärmel hat schon im Original Löcher, darum sind Ärmel, Manschetten, Futter und Stock neu gebaut. Offen: ausgefranste rechte Schulter, unscharfe Manschettenknöpfe, Stock beim Hieb nah am Gesicht (17 cm zur Kopfmitte) |
| Orrin, neu gebaut | Vom Maintainer gewählt. Fertig mit Mimik und Clip `talk`: fein 33.637, nah 15.975, fern 2.089 Dreiecke. **Fernfassung mit vollem Skelett nehmen** (53 Knochen wie nah), weil das Spiel fehlende Knochen sonst dem ersten Knochen zuordnet. Texturdateien noch rund doppelt so groß wie heute, stärker packen. Offen: Hemd beim Rennen steif, Stock verdeckt im Angriff das Gesicht (Bild 17 bis 18), dunkler Ring bei geschlossenen Augen, `motions.json` aus `kit/data/` in den Arbeitsordner legen |
| Siedlerin (`SerfF`) | Neubau und Reparatur mit neuem Kopf verworfen: Kopf und Statur von heute gefallen. Schonende Reparatur läuft |

Der Neubau des Schmieds kostete rund 320.000 Token für die 1. Fassung und 309.000 für die 2. Fassung, die 3. noch einmal rund 221.000.

## Erkenntnis
Die Originalabläufe sind gut, sie sitzen bei manchen Figuren nur auf falsch liegenden Gelenken. `joints.mjs` misst das: Bei 21 von 45 Figuren liegt
ein Ellbogen über 5 cm neben dem Arm. Am stärksten: Smith 17,6, TreasurerF 14,4, Bandit 13,7, ScholarF 13,0, LightRider 12,0, BanditArcher 11,9,
Treasurer 11,5, Scholar 11,4, BanditArcherF 11,1, Orrin 9,7, WeathermanF 9,2, Taran 7,3. Die Werte sind gemessen, aber nicht an jeder Figur
nachgesehen. Außerdem sind manche Netze selbst kaputt (Orrins Ärmel); vor der Übertragung jede Figur im Stand aus der Nähe ansehen. Knie sind so nicht verlässlich messbar, weil Röcke und Mäntel den Wert verschieben.

## Werkzeug (`scripts/asset-gen/sculpt/`)
1. `node extract.mjs <Modell> <Arbeitsordner>` zerlegt das Spielmodell.
2. Gelenke messen: `checks/plot.py` zeichnet die Figur mit Raster und alten Gelenken.
3. `python mend.py <Modell> <Arbeitsordner>` (allgemeiner Weg, Maße je Figur in `FIG`) oder `nelia.py`, `smith.py` (Einzelfälle).
4. `node pack.mjs <Arbeitsordner>/<modell> <Modell> <ziel.glb>` packt.
5. `checks/` enthält die Prüfskripte (Bilderbögen, Vergleichsseite). Sie liefen in `review/sculpt/` (nicht in Git) und im Zwischenordner der
   Sitzung; Pfade am Anfang der Skripte anpassen. Python braucht numpy, scipy, pillow und trimesh.

Bewegungen immer am Bilderbogen über mehrere Zeitpunkte prüfen, von vorn und von der Seite.

## Baukasten (`scripts/asset-gen/sculpt/kit/`)
Gemeinsame Bauteile und ein Befehl für alle Figuren, Anleitung in `ANLEITUNG.md`, Einrichtung mit `setup.sh`, ohne Blender. Eine Figur wird
in einer Datei beschrieben und in rund 5 min gerechnet (mit Umhang rund 9 min). Der Schmied kommt fast gleich heraus wie die 3. Fassung.
Nelia ist die Probe für Frauenfiguren: Kopf in `blocks/face.py` mit rund 35 offenen Werten (Tabelle in der Anleitung; ohne eigene Werte kommt
immer Nelias Gesicht heraus). Offen: Umhang knittert und franst im Angriff, Lücke am Ärmelloch beim Jubeln, Stiefel schweben beim Sterben,
Haar gröber als gezeichnet; Blinzeln und Sprechen (Knochen `Jaw`, `Lids`, `Brows`) fehlen bei allen neuen Figuren. Hüte, Helm, langer Mantel, Speer, Axt, Schild, Bogen sind nur als Standbild
geprüft; Reiter und Reittiere fehlen. Ergebnisse liegen in `kit/work/` (nicht in Git). Token: Baukasten samt erster Nelia rund 279.000, ihre Überarbeitung rund 321.000.

## Aufteilung
Die übrigen 43 Figuren und das Pferd sind in sechs Gruppen für weitere Sitzungen beschrieben: [AUFTRAG-FIGUREN.md](AUFTRAG-FIGUREN.md).
Frauen sind auf zwei Arten gezeichnet: sieben schlanke mit eigenem Körper wie Nelia (Gruppe F), die übrigen mit dem kräftigen Körper ihres
männlichen Gegenstücks. Nur bei den schlanken ist offen, ob Reparatur oder Neubau besser wirkt.

## Rohdateien in der Cloud
Für Figuren und Gebäude genügen die aktuellen Konzeptbilder und Textdateien. `python scripts/cloud-zip.py` packt genau das, ohne
Zusatzpakete. Das Verkleinern läuft nur unter Windows; ohne es sind die Archive größer. Am 23.12.2026 erprobt: zwei Zips mit 45 MB, alle Konzeptblätter vollständig. Je Sitzung dort hochladen.

## Gebäude
66 Modelle ohne Bäume von mehreren Seiten und aus der Spielkamera geprüft (Vorschau, nicht im Spiel). 26 sind als Kopie mit allen Stufen
repariert: `scripts/asset-gen/sculpt/buildings/` (`BWORK` = Arbeitsordner mit diesen Skripten, Aufruf aus dem Projektordner; `jobs.py` je Gebäude
eine Funktion). Ergebnisse lagen in `review/sculpt/buildings/` (nicht in Git). Hauptmodell und Stufen immer gemeinsam übernehmen.
- Behoben: schwebende oder fehlende Fahnen (Gießerei, Kanone, Burg 2/3, Schwefelmine 2), fehlende Spielerfarbe (Lagerhaus, Schießstand 2, Hof 2,
  Universität 2, Dorf 3), doppelte Fahnen, dunkle Dachflicken Hof 3, Turm 2 stand 45° verdreht, Balkenstücke Haus 3, verstreute Farbflecken.
- Hof 2 ist neu gebaut: `scripts/asset-gen/sculpt/buildings/new/` (`blib/` = Bauteile, `farm2.py` = Grundriss, `BWORK=<Kopie des Ordners> go.sh`
  baut alle Stufen in rund 35 s). Größe, Namen und Flügeldrehung wie bisher, Vorschau geprüft, im Spiel noch nicht. Etwas zu regelmäßig, Flügel
  schmal, weil `movingParts.js` die Schnittkästen vorgibt. Kosten rund 322.000 Token samt Bauteilen.
- Sägewerk 1 ist neu gebaut (`new/sawmill/`, eigene, erweiterte Fassung von `blib/` mit Holzplatz, Werkzeug, unregelmäßigeren Ziegeln; später
  zusammenführen). Neu ist ein Trockenofen, damit der Rauch aus einem Schornstein kommt. Kosten rund 254.000 Token.
- Kaserne 2 ist neu gebaut (`new/barracks2/`, am weitesten entwickelte Fassung von `blib/`: L-Dach mit Kehle, Turm, Zinnen, Hof). Kosten rund
  327.000 Token. Die Fassungen von `blib/` haben andere Vorgaben, ein Gebäude immer mit der Fassung aus seinem Ordner bauen.
- Gießerei 2 ist neu gebaut (`new/foundry2/`, `works.py` mit Walmdach, runden Schornsteinen, Öfen, Kran, Kanone). Schornsteine schlanker als
  vorher, weil Grundfläche und Rauchpunkt sie begrenzen. Kosten rund 281.000 Token.
- Alchemist 2 ist neu gebaut (`new/alchemist2/`, `lab.py` mit Kuppel, Rundturm, Destille, Kessel, Flaschen, Rundfenster; `team.py` und `holes.py`
  prüfen Spielerfarbe und Löcher). Kosten rund 362.000 Token. Damit sind alle fünf ersetzt, keins davon ist im Spiel geprüft.
- Im Spielcode: Ausbaustufen wirken kleiner als die Vorstufe (Turm 4,85 → 3,6 → 3,1 Kacheln hoch, Burg 10,9 → 9,2 → 7,6), weil auf die
  Grundfläche skaliert wird. Turm 2 löst das reparierte Modell; für Turm 3 und Burgen `OWN_BUILDING_FILL` in `src/render/assets.js` prüfen.

## Nächste Schritte
1. Orrins Neubau (`fresh/orrin/`, Blatt über `SHEET=`, dazu `motions.json` in den Arbeitsordner) nacharbeiten: Haar grob mit harter Kante an der
   Schläfe, Schärpe sticht beim Rennen durch den Hemdsaum, rechte Hand immer offen, Griffpunkt am Stock je Bewegung verschieden (rutscht beim
   Überblenden), Magenta ist (222, 3, 184). Kosten: rund 361.000 Token ohne Baukasten.
2. Konzeptblätter aller Figuren holen (`scripts/cloud-zip.py`, liegen nur beim Maintainer).
3. Augenlider und Mund für die neuen Figuren in den Baukasten aufnehmen, Orrins Kopf und Mantel übernehmen.
4. Kleine erste Gruppe bauen und zeigen, dann die übrigen in Gruppen.
5. Weitere Abläufe abnehmen: Bogen, Speer, Arbeiten, Reiten. Im Rennen stockt das letzte Fünftel des Originals, beim Schmied ersetzt durch
   den gespiegelten Schritt.
6. Reparierte und neue Gebäude im Spiel prüfen.
7. Vor der Übernahme ins Spiel: Freigabe, Spielauflösungen, Prüfung im Spiel, Tests.
8. Weitere Punkte aus dem Plan: technische Lücken, Mission 5 als Probe, Dialogszene, Testvideo.

## Gebäude: Ausbaustufen und Unterscheidbarkeit
Alle Gebäude im Spielmaßstab verglichen (23.12.2026). Burg (10,9 → 9,2 → 7,3 Felder hoch) und Turm (4,8 → 5,0 → 3,1) schrumpfen und werden neu
gebaut, ebenso alle Bäume. Neu zu bauen: Schmiede 2 (gleicht Lager 1), Bank 2 (gleiche Form und Höhe wie Stufe 1). Anzupassen: Hof 3,
Schießplatz 2, Gießerei 2 (füllen das Feld nicht), Marktplatz ohne Markt, vier Minen Stufe 3 (fast gleich), Uhr (7 Felder, zu hoch).
Aus Spielhöhe sieht man fast nur rote Dächer. **Vorgabe vom 23.12.2026:** Gebäude dürfen ganz frisch gedacht werden, jedes mit eigenem Dach und Umriss, auf einen Blick unterscheidbar. Natur
gern überarbeiten. Dreiecke im heutigen Rahmen, sonst wird der Browser zu langsam. Erster Versuch, inzwischen gestoppt: Beschreibung und Stilbild an die Bild-KI (OpenRouter,
0,02 $ je Bild, `buildings/ideas.mjs`), danach Bau im Code, kein Meshy. Sechs Probereihen überzeugen, die Eisenmine braucht einen neuen Text ohne
Lava. Der Maintainer liest zuerst die Beschreibungen, vorher nicht in 3D bauen (Burg und Turm liefen da schon).
Übersicht mit Urteil und Erkennungszeichen je Gebäude: https://claude.ai/artifact/A96d9n4kSP5XQymEk2Fekz (privat).

**Keine Bodenplatten** (Vorgabe): Wände, Pfosten und Beiwerk stehen direkt auf dem Gelände. Abgetretenes Gras zeichnet das Spiel über die Spuren
(`src/render/ground.js`); reicht das nicht, Erde mit weichem Rand über `splatA` (`dirt`) in `terrain.js` malen. Die alten Modelle haben eine Platte,
weil Meshy es nicht anders konnte.

**Bergwerke:** Im Vorbild sitzt nur der Steinbruch in der Felswand; Lehm, Eisen und Schwefel sind Löcher im flachen Boden (Handbuch S. 19–24,
Kartentutorial im DEdK-Wiki). Vorschlag für uns, Entscheidung offen: Stein und Eisen in den Hang, Lehm und Schwefel nach unten, damit sich alle
vier klar unterscheiden. Am Hang geht die Modellrückseite in den Berg über. Die
Kartenerzeugung legt Schächte schon auf 3×3-Absätze an den Flanken der Erzberge (`mineHills` in `mapgen.js`), Missionen setzen sie teils ins
Flache (`addShaft`); der Fels muss also auch frei stehend wirken. Gebäude haben in der Darstellung bisher keine Drehung: das Bergwerk
bräuchte eine nach dem Hang (nur Darstellung, Grundfläche ist quadratisch).

**Versuch vom 23.12.2026:** Die Entwürfe der Bild-KI überzeugen den Maintainer nicht, am wenigsten die Lehmgrube (Klotz statt Loch). Darum bauen
Unteragenten Schmiede (2 Stufen) und Lehmgrube (3 Stufen) direkt aus der Beschreibung, nur mit dem Wohnhaus als Stilvorbild und ohne Blick auf
heutige Modelle oder Entwürfe. Je nach Ergebnis entstehen so auch die übrigen Gebäude.

**Bildmodelle verglichen** (23.12.2026, je zwei Bilder, `buildings/ideas2.mjs`): `openai/gpt-image-2.6-sunburst` (rund 0,03 $ je Bild) trifft den
Spielstil am besten, `google/gemini-nano-banana-3` (0,05 $) zeichnet feiner, eher wie eine Illustration. Beide zeigen die Lehmgrube als echtes Loch
und halten Dach und Bodenplatte ein. Seedream 5.0 Flash ist verworfen. Weitere Bilder erst nach Freigabe.

## Pflanzen
Alle fünf Baumarten und der Busch, Sommer und Winter (auch das bisher fehlende `bush_winter`), sind im Code neu gebaut
(`scripts/asset-gen/sculpt/flora/`, `build.sh`, `FLORA` = Arbeitsordner). Kein Modell hat mehr Dreiecke oder Punkte als vorher (`LIM` in
`trees.py`), zusammen 2,5 statt 7,2 MB. Zweite Fassung (rund 533.000 Token für beide zusammen): Fichte mit Quirlen aus schmalen Ästen, Kiefer mit
flachen Nadelpolstern, Laubkronen als wenige runde Massen. Schwächen: reiner Eichenwald verschmilzt, Fichtenäste ganz nah etwas federartig,
Winter-Eiche als Impostor mit losen Stückchen am Stamm. Beim Einbau `cross: true` in `src/render/treeModels.js` entfernen (sonst doppelte Dreiecke),
Wind-Biegehöhen senken (Kiefer 2,2, Buche 1,1, Birke 1,0), MODELLE.md und CREDITS.md anpassen.
**Ergebnis Schmiede ohne Bild** (`buildings/new/smithy_text/`, rund 282.000 Token, 8.247 und 11.954 Dreiecke): eigenständige Form mit runder
Glutschale, schwarzem Dach und schiefem Schornstein, in Spielgröße sofort erkennbar. Schwächen: Hof der Stufe 2 überladen, Rückseite schlicht,
Steine feiner als beim Wohnhaus. Zum Vergleich wird die Schmiede auch nach dem ChatGPT-Bild gebaut.

**Lehmgrube ohne Bild** (`buildings/new/claypit_text/`, rund 318.000 Token): 3.234, 5.691 und 6.984 Dreiecke, halb so viele wie heute. Echtes Loch im
Boden. Empfohlener Einbau: das Geländenetz im 3×3-Bauplatz mit dem Umriss (`*.pit.json`) neu vernetzen, unter 0,3 ms, kein Shader-Eingriff.
Stencil ist zweite Wahl, `discard` im Geländeshader zu teuer fürs Handy. Offen: Grasrand im Winter, Glanzflecken, Tretrad dreht sich nicht.

**Arbeiter am Arbeitsplatz** (Idee des Maintainers): Die Simulation blendet Arbeiter über `inside` aus, das bleibt so. Nur die Darstellung zeigt sie
bei `state === 'working'` an den Plätzen aus `<name>.spots.json` (Ort, Blickrichtung, Bewegung), Eingriff in `Renderer.syncUnit`. Figuren haben alle
schon die Bewegung `hammer`. Bergwerke haben 5 bis 7 Arbeiter, dort nur so viele zeigen, wie es Plätze gibt. Bildrate auf dem Handy prüfen.

**Wellen:** 1. Lager, Bank, Ziegelei, Steinmetz, Hof, Kapelle, Schmiede fertigstellen. 2. Sägewerk, Alchemist, Kaserne, Gießerei, Schießplatz, Stall,
Dorfzentrum, Hochschule, Steinbruch, Eisenmine, Schwefelmine. **Welle 2 ist freigegeben** (Schmiede abgenommen) und läuft nach `docs/AUFTRAG-GEBAEUDE.md` in weiteren Sitzungen, das Dorfzentrum mit 5×5 Kacheln (`docs/GRUNDFLAECHEN.md`). Danach im Spiel erproben (sichtbare Arbeiter, Bildrate). Burg und Turm laufen getrennt. Wohnhaus bleibt.

**Burg 1–3 und Kanonenturm** (`buildings/new/keep3/`, `go.sh castle|castle2|castle3|tower3`): Höhe 6,4 / 8,4 / 10,3 und 6,0 Kacheln, alle Stufen unter
den heutigen Dreieckszahlen, ohne Bodenplatte. Beim Einbau um 0,1 Kacheln einsenken (nicht über `OWN_BUILDING_PIT`, das zeichnet eine Grube).
Offen: Turm 1 und 2 stehen noch auf einer Steinplatte, die Kanonen drehen sich nicht.

**Dreiecke der Figuren, nachgemessen:** Heute Nahmodell rund 11.300 und Fernmodell 2.070. Orrin repariert 16.709, neu gebaut 29.887 (60 statt 24
Knochen), Schmied neu 29.645, Nelia repariert 36.030, im Zwischenstand der Nachbesserung 51.188. Das ist zu schwer. Darum gibt es künftig drei
Fassungen: Vorlage, Nahfassung ≤ 16.000, Fernfassung ≤ 2.100. Für keine neue Figur gibt es bisher eine Fernfassung; beim Schmied steht das noch aus.

**Nelia, leichte Fassungen** (`nelia/build.sh`, `lod.py`, `drape.py`, `clean.py`): Vorlage 57.678, nah 15.948 / 14.102 Punkte, fern 2.091 / 2.421, 53 Knochen,
Texturen nicht größer als heute. Nah- und Ferndatei nur zusammen einbauen (das Spiel nimmt die Bewegungen aus der Ferndatei). Jubeln dauert 6,9 statt
9,4 s. **Mimik** (`face.py`) über `Jaw`, `Lids`, `Brows`, `BrowL/R`, `MouthL/R`, `LipUp`: Lider folgen dem Augapfel, Zähne, Zunge, eigener Clip `talk` (3 s,
im Spiel erst in `CLIP_KEYS` eintragen). Das ist die Vorlage für alle Gesichter. Offen: Hemdecke im Angriff, Zopfband ausgefranst, Fernfassung ohne Mimik.

## Direkt gebaute Gebäude, Ergebnisse
Basis und Anleitung: `buildings/new/_base/`, je Gebäude `buildings/new/<id>_text/` mit Arbeitsplätzen (`*.spots.json`).
| Gebäude | Dreiecke je Stufe | Token | Schwächen |
|---|---|---|---|
| Bank | 7.051 / 11.794 | 294.000 | Stufe 2: Waage und ein Arbeiter halb unter dem Vordach, Säule verdeckt den Rand der Tresortür |
| Lager und Markt | 6.900 / 8.426 | 299.000 | Stufe 2: vorderer Stand verdeckt etwas vom Platz, Pfosten dünn, Halle schmaler als in Stufe 1 |
| Schmiede | 7.441 / 10.857 | 261.000 | Mann am Blasebalg steht nur (keine Pumpbewegung), Tür in Stufe 2 kaum zu sehen |
| Ziegelei | 7.464 / 11.857 | 274.000 | Stufe 2: Hof eng, Arbeiter verdecken sich teils, lod2 etwas unscharf |
| Kapelle, Kirche, Kathedrale | 6.548 / 11.764 / 13.683 | 339.000 | Glocke oben vom Dach verdeckt, in Stufe 2 Kerzenständer halb hinter dem Turm, Arbeitsplätze in Stufe 3 liegen auf y = 0,30 |
| Steinmetz | 4.282 / 10.321 | 307.000 + Löwe | Löwe nachgebessert. Schwanz von der Spielkamera kaum zu sehen, Arbeiter rechts vom Löwen teils hinter dem Pfosten |
| Hof | 6.801 / 11.284 / 11.882 | 343.000 | Kornfeld klein, Stufe 3 vorn voll, dritter Arbeiter halb verdeckt. Einbau: `farm2`/`farm3` aus `MOVING_PARTS` löschen (Flügel sind eigener Knoten mit `extras.turn`), `OWN_BUILDING_FILL` 0,99 / 1,014 / 1,014 |
| Schießplatz | 4.400 / 7.975 | – | Bahnen kurz (1,4 bis 1,6 Felder), Laubengang fast nur Dach, Ausguck ohne Leiter. Schützen brauchen im Spiel die Bogenbewegung statt `hammer` |

**Schmied am Amboss** (`smithy_text/`, `check.py` rechnet alle 43 Bilder gegen das Gebäude): Schlag bei Bild 29, Hammer 0,001 Kacheln über dem Eisen.
Ambosshöhe 0,294 (0,318 mit Eisen), weil der Clip dort trifft. Im Spiel an diesen Plätzen die eigenen Knochen `anvil`, `block`, `workpiece` des
Schmieds nach jedem Animationsschritt auf Größe 0 setzen, `tongs` sichtbar lassen. Das glühende Eisen gehört zum Gebäude.
