# Offene Punkte der 3D-Erzeugung

Stand: alle Gebäudetypen und Figuren haben eigene Modelle, seit Dezember 2026 auch Felsen, Felsgipfel und Rohstoffhaufen; vom KayKit-Paket ist nichts mehr im Spiel.

## Gebäude

- Alle Gebäude aus zwei Ansichten (Vorder- und Rückansicht, `multi-image-to-3d`), Ausnahme Schießplatz 1:
  dessen Rückansicht hatte andere Maße, darum nur Vorderansicht.
- Schlanke Türme (Turm, Uhr, Windrad, Wetterturm) werden wie alle Gebäude auf ihre Grundfläche eingepasst und dürfen hoch werden (Wunsch: Türme sind hoch).
- Räuberlager trägt ein schwarzes Totenkopftuch statt Magenta (neutral, bleibt so).

## Figuren

- **Händler:** mit Waage bricht das Rig in jeder Bewegung den Kopf weg (zweimal gerigged). Im Spiel jetzt die Fassung
  ohne Waage; die mit Waage liegt in `assets-src/characters/worker_trader/with-scales/`.
- **Pferd:** fertig – Rig von Hand in der Meshy-Oberfläche, Bewegungen selbst geschrieben (`scripts/asset-gen/horse.mjs`,
  docs/MODELLE.md#pferd-reittier), Spielmodell per Meshy-Remesh (~2 000 Dreiecke). Offen: kein eigener Angriffs-Clip
  (Pferd steht). `rigged.glb` ist Handarbeit und nur lokal – sichern.
- **Geschützmannschaft:** Angriff ist noch der Schwerthieb – eigene Lade-Bewegung fehlt.
- **Budget-Buch** (`assets-src/credits.json`) bucht abgelehnte Aufträge mit und steht zu hoch.

## Lückenschluss (offen)

- Symbole für die Fähigkeiten `ab-farsight`, `ab-bribe`, `ab-intimidate` sind noch gezeichnete SVGs (Atlas hat nur
  4 freie Felder – Bogen nach docs/SYMBOLE.md neu erzeugen).
- Herold (Dialog) ohne Porträt; Titel-/Ladebild, Kampagnenbilder fehlen. Website-Bilder (`public/site/*.webp`) sind
  im Oktober 2026 mit Meshy-Pferd und neuer Oberfläche neu aufgenommen (`programming.webp` mit dem geteilten
  Programmierfenster).
- Bäume: Prototyp mit gemalter Struktur (`?nature=off` zum Vergleich) wirkt nur dezent – Entscheidung offen:
  eigene Blatttextur oder Meshy-Bäume (~5 Arten, ~150 Credits).

## Technik

- Gebäude und Figuren werden bei Bedarf nachgeladen; Bewegungsdateien sind auf reine Bewegungsdaten gekürzt.
- **Rohdateien:** `assets-src/` (auch die Meshy-Rohmodelle `raw*.glb`, `rigged*.glb`, `remeshed.glb`) liegt nur lokal
  beim Maintainer und gehört nicht ins Repository; Sicherung siehe [ROHDATEIEN.md](ROHDATEIEN.md).
- KayKit-Modelle vollständig entfernt (Gebäude in Spielerfarben 7 MB, zuletzt Felsen und Felsgipfel).
