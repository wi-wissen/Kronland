# Auftrag: Figuren neu bauen (für weitere Sitzungen)

Ziel: Die Figuren des Spiels nach ihren Konzeptblättern neu bauen, in der Art des neuen Schmieds (3. Fassung). Jede Sitzung übernimmt **eine
Gruppe**. Gebäude, Pflanzen, Nelia, Orrin und der Schmied laufen in einer anderen Sitzung (Entwurfs-PR 91), dort nichts ändern.

Die Freigabe steht in `STATUS.md` im Ablage-Repo. Maßstab ist der Schmied: Vorlage, leichte Fassungen und Vergleichsbilder liegen dort unter `vorlage/smith/`.

## Start
1. Den Stand nur lesend holen, in einen Ordner neben dem eigenen Ablage-Repo:
   `git clone --depth 1 --branch claude/dreamy-thompson-7s465r https://github.com/wi-wissen/kronland.git`
2. Lesen: `CLAUDE.md`, `docs/FIGUREN-UEBERGABE.md`, `scripts/asset-gen/sculpt/kit/ANLEITUNG.md`, `docs/STIL.md`.
3. Konzeptblatt je Figur im Ablage-Repo unter `konzepte/<id>/sheet.jpg` (vier Ansichten), dazu `spec.json` und `konzepte/casting.md` (Haar, Bart,
   Alter). Die Bilder **nie** in dieses Projekt übernehmen, es ist öffentlich.
4. `scripts/asset-gen/sculpt/kit/setup.sh` ausführen und zur Probe den Schmied bauen.

## Gruppen
| Gruppe | Figuren (`id`) | Besonderes |
|---|---|---|
| A Handwerker | worker_brickmaker, worker_sawyer, worker_mason, worker_miner, worker_farmer, serf | am nächsten am Schmied |
| B Handwerkerinnen und Räuber | worker_smith_f, worker_brickmaker_f, worker_mason_f, worker_miner_f, worker_farmer_f, bandit, bandit_bow | Frauen mit kräftigem Körper |
| C Mäntel und Roben | worker_scholar, worker_scholar_f, worker_priest, worker_trader, worker_treasurer, worker_treasurer_f, worker_alchemist, worker_weatherman, worker_weatherman_f | lange Stoffe, Vorlage Orrins Mantel (`fresh/orrin/`) |
| D Fußsoldaten | soldier_sword, soldier_sword_f, soldier_spear, soldier_spear_f, soldier_bow, soldier_bow_f, gunner, gunner_f | Helm, Schild, Speer, Bogen; eigene Angriffsabläufe |
| E Reiter und Gegner | horse, rider_light, rider_light_f, rider_heavy, rider_heavy_f, taran, malvor | Pferd und Sitz zuerst |
| F Schlanke Frauen | serf_f, worker_sawyer_f, worker_alchemist_f, worker_trader_f, worker_priest_f, bandit_f, bandit_bow_f | gezeichnet wie Nelia, siehe unten: erst beide Wege an einer Figur zeigen |

**Gruppe F, offene Frage:** Bei Nelia gefiel dem Maintainer die reparierte alte Figur besser als der Neubau. Ob das für alle schlanken Frauen gilt, ist
nicht bewiesen. Darum zuerst **nur `serf_f`**, und zwar zweimal: neu gebaut und repariert (`mend.py`, Gesicht mit `face.py`, Bewegungen wie bei den
anderen). Beide neben Original und Konzeptblatt zeigen, dann auf die Entscheidung warten und die übrigen auf dem gewählten Weg bauen. In den Gruppen B
bis E ebenso verfahren, wenn eine schlanke Frau als Neubau nicht überzeugt.

## Ablauf
1. **Erst eine Figur** fertig bauen und zeigen (alt neben neu neben Konzeptblatt, alle Bewegungen als Bilderbogen und als drehbare Seite).
   Danach die übrigen parallel mit Unteragenten, höchstens drei gleichzeitig (ein Bau braucht viel Rechenzeit).
2. Jede Figur selbst aus der Nähe ansehen: Gesicht, Hände, Achseln, Saum, in jeder Bewegung von vorn und von der Seite. Offensichtliche
   Fehler beheben, bevor etwas gezeigt wird. Was nach zwei Runden bleibt, offen nennen.
3. Neue Teile als neue Dateien in `kit/blocks/` und `kit/figures/<id>/` anlegen. Vorhandene Dateien in `kit/engine/` und `kit/blocks/` nur
   ändern, wenn es nicht anders geht, sonst stören sich die Gruppen. Änderungen dort in `NOTIZ.md` nennen.
4. **Ablage nur im Ablage-Repo, das im Auftrag genannt ist.** In dieses Projekt nichts schreiben: kein Push, kein Fork, kein Pull Request, kein
   Issue, kein Kommentar. Je Figur ein Ordner `figures/<id>/` mit Code, fertigen GLB, Bilderbogen und `NOTIZ.md` (Dreiecke, Schwächen, geänderte
   Teile des Baukastens); neue Bausteine unter `kit/` mit demselben Pfad wie hier. Keine Namen, Mailadressen oder Links zu Sitzungen in den Dateien.
   Die fertigen Dateien übernimmt später die andere Sitzung als eigenen Commit, ohne Historie.

## Leichte Fassungen
`scripts/asset-gen/sculpt/light/` macht aus der fertigen Vorlage Nah- und Fernfassung (Erklärung in `USAGE.txt`, Muster `figures/smith.json`):
1. `python suggest.py master.glb <Name>` schreibt eine erste Einstellung. Für nah reicht sie meist, für fern **nicht** (bei Orrin gab es Löcher).
2. Für fern von Hand festlegen, welche Schalen zusammen eine geschlossene Haut werden; lose Stoffe als `sheet`, Handschuhe einzeln.
3. `python light.py figures/<name>.json`, Bilder ansehen, nachstellen. „missing“ unter 0,5 % (nah) und 3 % (fern), Schmied: 0,23 und 1,93 %.

Das Skript beurteilt keine Gesichter: Augenwinkel, Ohren und Mützenrand selbst ansehen. Knochen `Jaw`, `Lids`, `Brows`, Hände und Werkzeug nicht
wegsparen, nah und fern haben dieselben Clips. Werkzeug, das
am Arbeitsplatz im Gebäude schon steht (Amboss, Klotz), braucht einen anderen Knochen als das in der Hand (`bones.apart`). Node-Pakete kommen aus dem Spiel-Repo (`npm ci` dort).

## Abnahme (vor der Ablage, je Figur)
Am besten prüft ein Unteragent, der die Figur nicht gebaut hat, nur anhand der Bilder. Was durchfällt, wird gleich behoben, höchstens zwei Runden.
1. Neben dem Konzeptblatt als dieselbe Person erkennbar: Gesicht, Haar, Alter, Körperbau, Kleidung.
2. Kein Zucken, keine Löcher, nichts steckt ineinander, in keiner Bewegung. Arme liegen im Stehen und Gehen nah am Körper.
3. Die Arbeitsbewegung ergibt Sinn, das Werkzeug trifft dort, wo es soll. Füße rutschen nicht.
4. Alle Clips von heute sind da, auch `die`. Die Mimik passt zur Aktion.
5. Dreiecke, Knochen und Texturgröße stehen in `NOTIZ.md` und halten die Grenzen ein.
6. In Spielgröße (80 px hoch) von den anderen Figuren zu unterscheiden.

## Vorgaben
- **Kein Meshy** und keine anderen Bild- oder Modellgeneratoren.
- Gesicht und Körperbau nach dem Blatt, Frauen sind eigene Figuren und kein umgefärbter Mann.
- Gehen wie im Original, der Kopf bewegt sich mit. Stehen ruhig, Arme nah am Körper. Abläufe aus `motions.json`.
- Knochen `Jaw`, `Lids`, `Brows` für Sprechen und Blinzeln vorsehen (Vorlage: reparierte Nelia in `nelia.py`).
- Magenta ist Spielerfarbe und bleibt Magenta.
- **Drei Fassungen je Figur:** Vorlage bis 34.000 Dreiecke (nur für Dialoge und als Quelle), **Nahfassung fürs Spiel höchstens 16.000** und
  **Fernfassung höchstens 2.100** (`<Name>.lod1.glb`, Aufbau wie heute). Heute sind es rund 11.300 und 2.070. Gespart wird, wo man es nicht sieht,
  das Verlorene kommt in die Normalmap. Texturen nicht größer als heute.
- Mimik passend zur Aktion (Lachen beim Jubeln, angespannt beim Angriff, Blinzeln im Stehen) über Knochen, keine Morph-Ziele. Vorlage: Nelia (`face.py`, Lider, Zähne, Zunge, Clip `talk`).
- Clipnamen und Knochennamen wie im heutigen Modell (`public/models/characters/`), sonst findet das Spiel sie nicht.
- Arbeiter stehen künftig sichtbar an Arbeitsplätzen im Gebäude. Darum: Figur 0,81 Kacheln hoch, die Bewegung `hammer` ist die Arbeit des Berufs
  auf der Stelle, das Werkzeug trifft etwa 0,3 Kacheln vor dem Körper in 0,34 bis 0,45 Kacheln Höhe. Trefferpunkt und Bild in `NOTIZ.md` angeben.
