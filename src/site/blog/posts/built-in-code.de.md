---
title: Ein Dorf aus Formeln, Szenen statt Sätze, Karten zum Selberbauen
date: 2026-12-24T18:00:00+01:00
teaser: Gebäude, Bäume und Felsen entstehen jetzt als Code aus einer Beschreibung, alle 46 Figuren haben neue Körper unter dem alten Gesicht, Dialoge sind als ganze Gespräche aufgenommen, und jeder kann eigene Karten bauen. Wie man mit Abstandsfunktionen modelliert, wo man ein Gespräch zerschneidet und wie ein Editor weiß, ob eine Karte spielbar ist.
---

## Worum es geht {#what}

Dieser Stand ist der größte Umbau seit [„Eigene Grafik statt KayKit“](blog/own-art/). Fast alles, was man im Spiel sieht
und hört, ist neu:

- **Alle Gebäude** sind neu gebaut, jedes mit eigenem Dach, eigener Farbe und einem Erkennungszeichen.
- **Bäume, Büsche, Felsen und Rohstoffhaufen** kommen aus Code, Wasser und Wiese sind neu gemalt.
- **Alle 46 Figuren** sind erneuert, vom Bauern bis zum Statthalter Malvor. Jeder Beruf hat jetzt sein eigenes Werkzeug.
- **Die Kampagne** ist neu geschrieben und auf Deutsch und Englisch in ganzen Gesprächen aufgenommen.
- **Ein Karteneditor** steht im Startmenü, und auf eigenen Karten kann man frei spielen.

![Mission 4 „Eisenhain“ vorher: der Stand nach dem Artikel „Eigene Grafik statt KayKit“.](blog/built-in-code/c4-before.webp)

![Dieselbe Stelle jetzt.](blog/built-in-code/c4-now.webp)

## Gebäude aus einem Text {#buildings}

Bisher malte ein Bildmodell ein Gebäude, und ein zweites Modell machte daraus 3D. Jetzt gibt es kein Bild mehr. Am Anfang
steht eine Beschreibung in Worten, und ein KI-Agent schreibt daraus ein Programm, das das Gebäude baut: Pfosten, Balken,
Steinreihen, Dachziegel, jedes Teil mit Maßen.

Die Beschreibung legt vor allem fest, woran man das Gebäude erkennt. In einem Aufbauspiel sieht man Häuser steil von oben
und klein, am Handy oft kaum einen Zentimeter breit. Deshalb hat jedes Gebäude seine eigene **Signatur**, die kein anderes
benutzen darf: Die Schmiede hat ein schwarzes Schieferdach und offenes Feuer, die Hochschule eine grüne Kupferkuppel, der
Hof goldenes Stroh und eine Mühle, die Bank einen weißen Steinwürfel mit goldener Kuppel. Auch die Ausbaustufen folgen
einer Regel: Jede ist größer und reicher als die vorige, und die erste bleibt in der nächsten sichtbar.

![Der Schaukasten von oben: Jedes Gebäude hat ein eigenes Dach und einen eigenen Umriss.](blog/built-in-code/showcase.webp)

Ein Programm als Modell hat praktische Vorteile. Ist ein Pfosten zu dünn, ändert man eine Zahl. Fahnen, Mühlenflügel und
Glocken sind von Anfang an getrennte Teile, die das Spiel bewegen kann. Und zu jedem Gebäude gehört eine kleine Datei mit
**Arbeitsplätzen**: Ort, Blickrichtung, Bewegung. Deshalb steht der Schmied jetzt wirklich am Amboss, statt im Haus zu
verschwinden.

![Der Schmied an seinem Platz. Feuer, Rauch und Funken setzt das Spiel an Orte aus der Datei des Gebäudes.](blog/built-in-code/smithy.webp)

## Formen aus Abständen {#sdf}

Für weiche, gewachsene Formen wie die Rehe und Hasen am Waldrand oder den Körper des neuen Schmieds sind Kisten und Zylinder
zu eckig. Hier hilft eine andere Art, Körper zu beschreiben: die
[Abstandsfunktion](https://de.wikipedia.org/wiki/Vorzeichenbehaftete_Distanzfunktion) (englisch *signed distance function*).
Sie beantwortet für jeden Punkt im Raum nur eine Frage: Wie weit ist es bis zur Oberfläche? Außen ist die Zahl positiv, innen
negativ, auf der Oberfläche null.

Für eine Kugel ist das eine einzige Zeile: Abstand zum Mittelpunkt minus Radius. Der eigentliche Gewinn kommt beim
Zusammensetzen. Das **Minimum** zweier Abstände ist die Vereinigung beider Körper, mit einer scharfen Kante dazwischen. Rundet
man das Minimum dort ab, wo beide Abstände fast gleich sind, wachsen die Körper weich ineinander:

```python scripts/asset-gen/sculpt/sdf.py
def ball(p, c, r): return np.sqrt(((p - np.asarray(c, F)) ** 2).sum(-1)) - r

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)          # scharfe Kante
    h = np.maximum(k - np.abs(a - b), 0) / k    # 1 mitten im Übergang, 0 weit davon weg
    return np.minimum(a, b) - h * h * k * F(0.25)
```

`k` sagt, wie breit der Übergang ist. Ein Reh besteht so aus ein paar Ellipsoiden und Kegeln, die mit passendem `k`
verschmelzen. Danach tastet das Programm den Raum in einem feinen Gitter ab, legt dort Dreiecke hin, wo der Abstand null
ist ([Marching Cubes](https://de.wikipedia.org/wiki/Marching_Cubes)), verringert ihre Zahl und bemalt die Oberfläche.

![Links das Minimum, rechts das geglättete Minimum zweier Kreise. Die Linien verbinden Punkte mit gleichem Abstand.](blog/built-in-code/smin-de.svg)

## Neue Körper, alte Gesichter {#figures}

Die Gesichter der bisherigen Figuren sollten bleiben, ihre Körper nicht: Gelenke saßen neben den Gliedern, Werkzeuge waren
mit der Hand verwachsen, Ärmel rissen auf. Darum werden Figuren **abgeformt**, so wie man einen Gipsabdruck nimmt. Über die
heutige Form legt sich eine neue, geschlossene Oberfläche, und die Farbe wird Punkt für Punkt übertragen. Darunter kommt ein
nachgemessenes Skelett.

Waffen und Werkzeuge sind eigene, starre Teile, die an der Hand hängen. Das Spiel kann sie einzeln zeigen: Der Bauer hackt
mit der Hacke und trägt danach eine Garbe, der Steinmetz schlägt mit Schlägel und Meißel und trägt einen Quader, der
Gelehrte schreibt mit einer Feder, der Händler wiegt seine Ware, und der Priester bringt Kerzen in die Kapelle. Der
Zimmermannshammer und das Holzbündel gehören nur noch den Leibeigenen. Bei den Kämpfern sind Speer, Bogen, Schwert und Schild ebenso eigene Teile.

![Vorn arbeitet das Dorf, dahinter stehen Soldaten, Taran, Malvor und eine Räuberin: 15 der 46 Figuren.](blog/built-in-code/figures.webp)

Ob eine Bewegung stimmt, prüft zuerst ein Skript: Wie weit knickt ein Gelenk, rutscht ein Fuß, der stehen sollte, zeigt die
Schneide beim Schlag nach vorn? Erst danach schaut jemand auf die Bilder.

## Türen und Wege {#doors}

Früher betraten Arbeiter ein Gebäude von irgendeiner Seite. Jetzt hat jedes seine Tür, auch in der Simulation: Wer arbeitet,
isst oder schläft, geht durch sie hinein. Zusammen mit den [Trampelpfaden](blog/footpaths/) ergibt das etwas, das niemand
malen muss: Vor vielbesuchten Türen entsteht von selbst ein Weg, und die Rückseite des Hauses bleibt grün.

## Ein Gespräch in einem Stück {#dialogue}

Bisher wurde jeder Satz der Dialoge einzeln vertont (siehe [„Stimmen, Musik und Einführungsmission“](blog/voices-music/)). Jeder
Satz klang für sich gut, aber niemand antwortete dem anderen. Jetzt entstehen Dialoge **szenenweise**: Das Sprachmodell
Eleven v4 bekommt das ganze Gespräch mit allen Sprechern auf einmal und spricht es am Stück. So reagiert eine trockene Antwort
hörbar auf die Frage davor.

Zu jeder Zeile gehört eine kurze Regieanweisung:

```js scripts/asset-gen/dialogue/c5.mjs
['orrin', 'Kann der auch lachen?', 'low, curious'],
['taran', 'Ja.', 'flat'],
['orrin', 'Und wann?', 'curious'],
['taran', 'Dienstags.', 'deadpan'],
```

### Wo man schneidet

Das Spiel braucht trotzdem eine Datei je Zeile, denn man kann Dialoge weiterklicken. Die Aufnahme muss also genau zwischen
zwei Sprechern geteilt werden. Das Modell liefert dazu Zeiten, die aber bis zu einer Sekunde neben dem wirklichen Wechsel
liegen. Einfach dort zu schneiden, würde Wörter treffen.

Das Skript sucht deshalb zuerst alle Stellen, an denen es wirklich still ist. Dann muss es jedem Sprecherwechsel eine dieser
Pausen zuordnen, in der richtigen Reihenfolge und keine doppelt. „Nimm immer die nächste Pause“ reicht nicht: Bei einem kurzen
„Ja.“ liegen zwei Wechsel dicht beieinander, und beide würden dieselbe Pause wählen. Gesucht ist die **beste Zuordnung
insgesamt**. Sie bekommt für jeden Wechsel Strafpunkte:

- je weiter die Pause von der gemeldeten Zeit entfernt ist,
- je kürzer sie ist, denn zwischen zwei Sprechern ist meist mehr Luft als mitten im Satz,
- je stärker sich die Abweichung gegenüber dem vorigen Wechsel ändert. Die gemeldeten Zeiten laufen gleichmäßig davon, ein
  plötzlicher Sprung ist verdächtig.

![Vier Zeilen, vier Pausen: Die gemeldeten Zeiten (gestrichelt) treffen die Stille nicht. Die Zuordnung mit den wenigsten Strafpunkten schneidet richtig und lässt die Pause mitten im Satz in Ruhe.](blog/built-in-code/cuts-de.svg)

Alle Möglichkeiten durchzuprobieren, dauert bei langen Szenen viel zu lange. Es genügt aber, sich für jede Pause den besten
Weg bis dorthin zu merken und daraus den nächsten Schritt zu berechnen. Das ist wieder
[dynamische Programmierung](https://de.wikipedia.org/wiki/Dynamische_Programmierung), dieselbe Idee wie beim Vergleich von
Wortfolgen im früheren Artikel. Zum Schluss schreibt eine Spracherkennung mit, was sie hört, und das Ergebnis wird mit dem
Text verglichen.

## Eigene Karten {#editor}

Der Karteneditor im Startmenü nutzt dieselben Regeln wie das Spiel. Wer ein Haus auf einen Hang setzen will, bekommt dieselbe
Antwort wie im Spiel. Es gibt Pinsel für Flüsse, Bergkämme und Rampen, Bereiche lassen sich kopieren, und eine Hälfte der Karte
kann auf die andere gespiegelt werden, damit es fair bleibt.

![Der Karteneditor: Werkzeuge links, Übersichtskarte und Eigenschaften rechts. „Prüfen“ meldet, woran eine Partie scheitern könnte.](blog/built-in-code/editor.webp)

Ob eine Karte *spielbar* ist, sieht man ihr nicht an. Der Knopf **Prüfen** untersucht sie:

- Hat jeder Startplatz genug Bauland und Bäume?
- Kommt man von jedem Start zu jedem anderen, und zu jedem Schacht?
- Sind die Rohstoffe ungefähr gleich verteilt?
- Steht etwas vor einer Tür?

Die Frage nach dem Weg beantwortet eine [Breitensuche](https://de.wikipedia.org/wiki/Breitensuche): Vom Startplatz aus werden
alle Nachbarkacheln besucht, dann deren Nachbarn und so weiter, bis nichts Neues mehr dazukommt. Was dann nicht besucht ist, ist
nicht erreichbar. Führt der einzige Weg über eine Brückenstelle, meldet die Prüfung das als Hinweis. Der Computergegner weiß
damit umzugehen: Er baut dann zuerst die Brücke.

## Zum Nachmachen {#tips}

- Beschreibe zuerst, woran man etwas aus der Ferne erkennt, und erst danach die Einzelheiten.
- Ein Modell als Programm lohnt sich, sobald man es öfter ändert: Eine Zahl anpassen geht schneller als neu erzeugen.
- Mit einem geglätteten Minimum werden aus einfachen Körpern weiche Formen, und dafür reichen drei Zeilen.
- Nimm Gespräche als Ganzes auf und schneide nur dort, wo es wirklich still ist.
- Sind viele kleine Entscheidungen voneinander abhängig, suche die beste Gesamtlösung statt jedes Mal die nächstbeste.
- Lass einen Editor dieselben Regeln benutzen wie das Spiel, dann stimmen beide immer überein.
