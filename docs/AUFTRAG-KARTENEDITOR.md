# Auftrag: Welteneditor zum Karteneditor ausbauen

Kronland hat schon einen Welteneditor (Startmenü → Programmier-Abenteuer → Welteneditor). Er formt Gelände und setzt
Bäume, Vorkommen, Startplätze und Orte. Er ist für Lernabenteuer gedacht. Ziel dieses Auftrags: Damit soll man auch
**ganze Karten** bauen, für freie Spiele gegen Computergegner und als Bühne für Missionen. Die Handlung einer Mission
bleibt ein Python-Skript.

Zuerst lesen: `CLAUDE.md`, `docs/ARCHITEKTUR.md`, `docs/SKRIPTE.md` (Abschnitt Welteneditor und Szenarioformat),
`docs/TESTS.md`. Wichtigste Dateien: `src/sim/editor/edit.js` (Werkzeuge), `src/sim/world.js` (`terrainOf`, `buildWorld`),
`src/sim/scripting/scenario.js`, `src/game/EditorView.js`, `src/ui/editor/`, `tests/sim/editor.test.js`,
`e2e/editor-*.spec.js`.

## Was dazukommen soll (in dieser Reihenfolge, jede Stufe für sich nutzbar)

1. **Dinge setzen, wählen, verschieben, löschen:** Gebäude (Art, Stufe, Spieler, fertig oder Ruine), Helden, Leibeigene,
   Truppen, Räuber, Gesprächsfiguren, einzelne Bäume. Auswählen per Klick, Verschieben per Ziehen, Eigenschaften im Panel.
   Platzregeln der Simulation gelten; ein ungültiger Platz wird rot gezeigt und nicht gesetzt.
2. **Als Daten speichern:** Diese Dinge stehen in der Karte (`world.terrain` oder daneben), nicht als erzeugter Code. Jedes kann
   einen Namen bekommen, über den ein Missionsskript es findet. Alte Level und Spielstände laden unverändert weiter.
3. **Karte prüfen:** Knopf mit Liste der Probleme und Sprung zur Stelle: Startplatz ohne genug Bauland, Siedlungsplatz oder
   Vorkommen nicht erreichbar, Startplätze voneinander getrennt, Rohstoffe stark ungleich verteilt.
4. **Freies Spiel auf eigener Karte:** Im Startmenü neben der Zufallskarte eine eigene Karte wählen oder als Datei öffnen, mit
   Gegnern, Schwierigkeit und Held wie bisher. Eigener Eintrag „Karteneditor“ im Startmenü.
5. **Große Karten bequem bauen:** Übersichtskarte mit Sprung, Bereich kopieren und einfügen, Spiegeln und Drehen für faire
   Karten, Pinsel für Ufer, Fluss, Bergkamm und Rampe, Zufallskarte als Ausgangspunkt.
6. **Kampagnenkarten als Vorlage öffnen:** Deren Welt entsteht aus Code (`world.py`). „Ins Gelände übernehmen“ gibt es schon;
   nach Stufe 1 und 2 müssen dabei auch Gebäude und Figuren erhalten bleiben.

## Grenzen
- Die Simulation bleibt deterministisch: nur Ganzzahlen, kein `Math.random`, kein `Date`. Neuer Zustand gehört in
  `serialize.js` und in den State-Hash.
- Der Editor ändert die Welt nur über `applyEdit()` oder eine Funktion gleicher Art, mit Rückgängig und Wiederholen.
- Keine neuen Grafiken: vorhandene Modelle und Symbole verwenden.
- Darstellung von Boden, Wasser und Figuren sowie die Missionen der Kampagne nicht umbauen, daran wird parallel gearbeitet.
- Alle Texte deutsch und englisch, Bedienung auch mit dem Finger auf dem Handy.

## Fertig heißt
- Eine Karte 96×96 mit zwei Startplätzen, Fluss, Brückenplatz, Vorkommen und einem Räuberlager lässt sich ohne Code bauen,
  prüfen, speichern, wieder öffnen und als freies Spiel gegen einen Computergegner zu Ende spielen.
- Speichern und Öffnen ergibt dieselbe Welt (Test über den State-Hash). Vorhandene Level haben denselben Hash wie vorher.
- Vitest-Tests für die Logik, eine Playwright-Spec für Desktop und Handy, `npm test` und `npm run build` ohne neue Fehler.
- `docs/SKRIPTE.md` und `README.md` nachgetragen, Bilder von Desktop (1440×900) und Handy im Pull Request.
