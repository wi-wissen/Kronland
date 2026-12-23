# Grundflächen im Vergleich mit dem Vorbild (23.12.2026)

Quelle: Gebäudedaten im öffentlichen Modding-Repo `mcb5637/s5HEmodification` (`base/config/entities/pb_*.xml`, feste Fläche `Blocked1/2`,
100 Einheiten = 1 m) und das Handbuch. Umrechnung über die Personenhöhe (0,81 Kacheln, angenommen 1,8 bis 2 m): 1 Kachel = rund 2,35 m.
Die Grundfläche bleibt im Vorbild in allen Ausbaustufen gleich.

| Gebäude | Vorbild (m) | umgerechnet (Kacheln) | bei uns | Vorschlag |
|---|---|---|---|---|
| Burg | 12×12 | 5,1×5,1 | 5×5 | bleibt |
| **Dorfzentrum** | 12×11 | 5,1×4,7 | 5×5 (vorher 4×4) | umgesetzt |
| Wohnhaus | 4×5 | 1,7×2,1 | 3×3 | bleibt, bei uns eher groß |
| Hof, Schmiede, Bank, Ziegelei, Steinmetz, Minen | 6×10 bis 12×10 | 3 bis 5 | 3×3, Hof 4×3 | bleibt |
| Lager und Markt | 12×12 | 5,1×5,1 | 3×3 | 4×4 möglich |
| Kaserne | 14×14 | 6×6 | 4×4 | bleibt |
| Hochschule, Kapelle, Schießplatz, Gießerei | 13×15 | 5,5×6,4 | 4×4, 3×4, 4×3, 4×3 | bleibt |
| Stall | 16×18 | 6,8×7,7 | 4×4 | bleibt |

**Dorfzentrum 5×5 (umgesetzt am 23.12.2026):**
- Die Größe steht nur noch in `BUILDINGS.villageCenter.w/h`; Kartenerzeugung, Editor, Skripte, Schaukasten, Pflöcke und Ruine lesen sie dort.
- Jeder Siedlungsplatz trägt seine Größe selbst (`sim.spots[i].w/h`, im Editor-Format `features`). Fehlt sie, stammt der Platz aus einem älteren
  Spielstand oder einer älteren Karte und bleibt 4×4 (`LEGACY_SPOT`, `sizedSpot` in `src/sim/world.js`): Daneben können Bäume, Haufen oder Gebäude
  stehen, größer reservieren ginge nicht ohne Verlust. `Sim.siteSize` gibt dem Dorfzentrum die Größe des Platzes, wie bei Brücken. Alte Stände laufen
  unverändert weiter, `SAVE_VERSION` bleibt. Zum Vergrößern im Editor den Platz löschen und neu setzen.
- Gleiche Startwerte ergeben etwas andere Karten (Bäume, zusätzliche Siedlungsplätze); das betrifft neue Partien und Szenarien mit `base: generate`.
- Die heutigen Modelle sind für 4×4 gebaut und füllen 5×5 nur zu 83 % (`OWN_BUILDING_FILL` in `src/render/assets.js`). Eintrag löschen, sobald ein für
  5×5 entworfenes Modell sie ersetzt.

**Burg 6×6 oder größer:** mittel bis groß (auch KI, Startpunkte, Mission 6), im Vorbild nicht begründet.
