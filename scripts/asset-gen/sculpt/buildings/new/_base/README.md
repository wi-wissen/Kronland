# Gemeinsame Basis der direkt gebauten Gebäude

Arbeitsordner je Gebäude: diese Basis kopieren, dann den Ordner `../<id>_text/` darüber (er enthält nur Eigenes und geänderte Teile von `blib/`).
Umgebung: `N` = Ordner mit `heavy`, `BWORK` = Arbeitsordner, `PY` = Python mit numpy und Pillow, `REPO` = Projektordner.
`run.sh <modell>` baut eine Stufe, `k.sh` macht Nahaufnahmen, `r.sh` Reihen im Spielmaßstab. Vorgabe: `../../BRIEF.md`.

**Schnellstart:** `start.sh <Arbeitsordner> <id>…` legt alles an (Python, Basis, Beispiel, Vorgabe mit richtigen Pfaden, Stilbilder in `../../style/`).
