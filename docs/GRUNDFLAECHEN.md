# Grundflächen im Vergleich mit dem Vorbild (23.12.2026)

Quelle: Gebäudedaten im öffentlichen Modding-Repo `mcb5637/s5HEmodification` (`base/config/entities/pb_*.xml`, feste Fläche `Blocked1/2`,
100 Einheiten = 1 m) und das Handbuch. Umrechnung über die Personenhöhe (0,81 Kacheln, angenommen 1,8 bis 2 m): 1 Kachel = rund 2,35 m.
Die Grundfläche bleibt im Vorbild in allen Ausbaustufen gleich.

| Gebäude | Vorbild (m) | umgerechnet (Kacheln) | bei uns | Vorschlag |
|---|---|---|---|---|
| Burg | 12×12 | 5,1×5,1 | 5×5 | bleibt |
| **Dorfzentrum** | 12×11 | 5,1×4,7 | 4×4 | **5×5** (Entscheidung offen) |
| Wohnhaus | 4×5 | 1,7×2,1 | 3×3 | bleibt, bei uns eher groß |
| Hof, Schmiede, Bank, Ziegelei, Steinmetz, Minen | 6×10 bis 12×10 | 3 bis 5 | 3×3, Hof 4×3 | bleibt |
| Lager und Markt | 12×12 | 5,1×5,1 | 3×3 | 4×4 möglich |
| Kaserne | 14×14 | 6×6 | 4×4 | bleibt |
| Hochschule, Kapelle, Schießplatz, Gießerei | 13×15 | 5,5×6,4 | 4×4, 3×4, 4×3, 4×3 | bleibt |
| Stall | 16×18 | 6,8×7,7 | 4×4 | bleibt |

**Dorfzentrum 5×5, Aufwand klein bis mittel:** feste Vieren in `mapgen.js`, `world.js`, `setupApi.js`, `showcase.js`, `editor/edit.js`, `EditorView.js`,
`Renderer.js` (Ruine), `nature.js` (Pflöcke) durch `BUILDINGS.villageCenter.w/h` ersetzen. Im Versuch blieben die Kampagnentests grün (26 von 26), von 1041
übrigen schlug einer fehl (`tests/render/terrain.test.js:40`, Ursache offen). Folgen: gleiche Startwerte ergeben andere Karten, Balance neu prüfen;
alte Spielstände und Editor-Karten haben nur 4×4 reserviert und brauchen eine Umstellung.
**Burg 6×6 oder größer:** mittel bis groß (auch KI, Startpunkte, Mission 6), im Vorbild nicht begründet.
