# Auftrag: Figuren neu bauen (für weitere Sitzungen)

Ziel: Die Figuren des Spiels nach ihren Konzeptblättern neu bauen, in der Art des neuen Schmieds (3. Fassung). Jede Sitzung übernimmt **eine
Gruppe**. Gebäude, Pflanzen, Nelia, Orrin und der Schmied laufen in einer anderen Sitzung (Entwurfs-PR 91), dort nichts ändern.

**Noch nicht starten:** Erst läuft hier der Probedurchlauf (Schmied arbeitet im Spiel in seiner Schmiede) bis zum Ende. Die Freigabe steht in `STATUS.md` im Ablage-Repo.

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
| F Schlanke Frauen | serf_f, worker_sawyer_f, worker_alchemist_f, worker_trader_f, worker_priest_f, bandit_f, bandit_bow_f | gezeichnet wie Nelia: je Figur auch die Reparatur (`mend.py`) zeigen, der Maintainer wählt |

## Ablauf
1. **Erst eine Figur** fertig bauen und zeigen (alt neben neu neben Konzeptblatt, alle Bewegungen als Bilderbogen und als drehbare Seite).
   Danach die übrigen parallel mit Unteragenten, höchstens drei gleichzeitig (ein Bau braucht viel Rechenzeit).
2. Jede Figur selbst aus der Nähe ansehen: Gesicht, Hände, Achseln, Saum, in jeder Bewegung von vorn und von der Seite. Offensichtliche
   Fehler beheben, bevor etwas gezeigt wird. Schwächen offen nennen.
3. Neue Teile als neue Dateien in `kit/blocks/` und `kit/figures/<id>/` anlegen. Vorhandene Dateien in `kit/engine/` und `kit/blocks/` nur
   ändern, wenn es nicht anders geht, sonst stören sich die Gruppen. Änderungen dort in `NOTIZ.md` nennen.
4. **Ablage nur im Ablage-Repo, das im Auftrag genannt ist.** In dieses Projekt nichts schreiben: kein Push, kein Fork, kein Pull Request, kein
   Issue, kein Kommentar. Je Figur ein Ordner `figures/<id>/` mit Code, fertigen GLB, Bilderbogen und `NOTIZ.md` (Dreiecke, Schwächen, geänderte
   Teile des Baukastens); neue Bausteine unter `kit/` mit demselben Pfad wie hier. Keine Namen, Mailadressen oder Links zu Sitzungen in den Dateien.
   Die fertigen Dateien übernimmt später die andere Sitzung als eigenen Commit, ohne Historie.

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
