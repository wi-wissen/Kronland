# Auftrag: Gebäude direkt in 3D bauen (für weitere Sitzungen)

Ziel: Die übrigen Gebäude des Spiels neu bauen, nur aus der Beschreibung unten, in der Art der abgenommenen Schmiede. Fertig sind Schmiede, Bank,
Lager, Ziegelei, Steinmetz, Hof, Kapelle, Lehmgrube, Burg und Turm 3, dort nichts ändern. Das Wohnhaus bleibt.

## Start
1. Den Stand nur lesend holen, in einen Ordner neben dem eigenen Ablage-Repo:
   `git clone --depth 1 --branch claude/dreamy-thompson-7s465r https://github.com/wi-wissen/kronland.git`
2. `scripts/asset-gen/sculpt/buildings/new/_base/start.sh <Arbeitsordner> sawmill alchemist barracks foundry archery stable university village
   stonemine ironmine sulfurmine` legt je Gebäude einen fertigen Arbeitsordner an, außerhalb beider Repos.
3. Zur Probe das Beispiel bauen: in einem Arbeitsordner `source env.sh; cp $BWORK/example/smithy.py $BWORK/; $BWORK/run.sh smithy`.
   Die Tests laufen mit Playwright; fehlt Chromium: `npx playwright install --with-deps chromium`.
4. `BRIEF.md` im Arbeitsordner ganz lesen. Sie gilt für jedes Gebäude: Stil, Maße, Dreiecke, Arbeitsplätze, Abgabe.

## Ablauf
- **Je Gebäude ein Unteragent**, alle gleichzeitig. Schwere Befehle laufen über `heavy` (höchstens drei zugleich), ein Gebäude dauert rund 40 min
  und braucht rund 300.000 Token.
- Auftrag an den Unteragenten: „Read <Arbeitsordner>/BRIEF.md first and follow it. Your building: …“, dazu der englische Text aus der Tabelle,
  Grundfläche, `id` und Dateinamen.
- Jedes Ergebnis selbst ansehen (`game_scale.png`, `spots.png`, Nahaufnahmen) und **Schwächen gleich selbst beheben**, nicht nur notieren: siehe
  „Abnahme“. Höchstens zwei Nachbesserungsrunden je Gebäude, was dann noch bleibt, kommt in `NOTIZ.md`.
- **Ablage nur im Ablage-Repo, das im Auftrag genannt ist:** je Gebäude `buildings/<id>/` mit dem Inhalt von `final/` (GLB, Bilder, `*.spots.json`,
  `src/`) und `NOTIZ.md` (Idee in zwei Sätzen, Dreiecke, Höhen, Schwächen, Abweichungen). Nach jedem Gebäude committen und pushen.
- In dieses Projekt nichts schreiben: kein Push, kein Fork, kein Pull Request, kein Issue, kein Kommentar. Keine Namen, Mailadressen oder Links zu
  Sitzungen in den Dateien.
- **Kein Meshy** und keine anderen Bild- oder Modellgeneratoren.

## Leben im Gebäude
Jedes Gebäude hat mindestens die wehende Fahne und, wo es passt, ein bis zwei weitere Bewegungen. Das Spiel bewegt die Teile selbst, die Modelle
liefern nur getrennte Teile und Orte:
- **Eigener Knoten je Teil**, Ursprung im Drehpunkt, in Nah- und `lod1`-Fassung (in `lod2` darf es fest sein). In `extras` steht genau eins davon,
  `axis` immer als `{"x":0,"y":0,"z":1}` im eigenen Raum des Knotens:
  - `wave: { "dir": {"x":1,"y":0,"z":0}, "amount": 0.05 }` für Fahnen, Wimpel, Wäsche, Zeltbahnen. Ursprung an der Stange, `dir` zeigt zum freien Ende,
    `amount` in Kacheln. Das Tuch braucht mindestens 6 × 2 Felder, sonst knickt es.
  - `turn: { "axis": …, "speed": 1.2 }` für Mühlenflügel, Wasserrad, Tretrad, Wetterhahn (Bogenmaß je Sekunde). Muster: `new/farm_text/`.
  - `swing: { "axis": …, "angle": 0.15, "speed": 1.5 }` für Glocke, Schild, Laterne, Kranhaken, Blasebalg. Alle drei dürfen `"when": "work"` haben,
    dann laufen sie nur, solange gearbeitet wird.
- **Feuer, Rauch, Funken** kommen vom Spiel, nicht aus dem Modell: Glut und Holzscheite modellieren, **keine festen Flammen**. Die Orte stehen in
  `<name>.effects.json`: `[{ "kind": "fire", "x": 0.4, "y": 0.5, "z": 0.3, "size": 0.25, "when": "work" }]`, in Kacheln, Achsen wie `spots.json`.
  Arten: `fire` (Esse, Ofen, Feuerstelle), `smoke` (Schornstein), `steam` (Kessel), `sparks` (Amboss, Guss), `glow` (Fenster, Kristall, Schmelze).
- Nichts darf beim Bewegen in Wand, Dach oder Arbeiter stoßen: die Endstellungen mit ansehen.

## Abnahme (vor der Ablage, je Gebäude)
Ein frischer Blick hilft: Am besten prüft ein Unteragent, der das Gebäude nicht gebaut hat, nur anhand der Bilder. Fällt ein Punkt durch, wird nachgebessert.
1. **Auf einen Blick:** In `small.png` erkennt man Gebäude und Stufe sofort, und keins sieht einem anderen ähnlich.
2. **Arbeiter frei sichtbar:** In `spots.png` ist jeder Stellvertreter mindestens ab der Hüfte zu sehen. Dach, Pfosten, Stapel oder Turm verdecken ihn nicht.
3. **Erkennungszeichen frei:** Tür, Rad, Glocke, Kran, Statue sind aus der Spielkamera nicht verdeckt.
4. **Es ergibt Sinn:** Ein Ausguck hat eine Leiter, ein Tor ist breit genug, Räder haben Lager, Seile hängen an etwas, nichts schwebt, auch in `lod2`.
5. **Platz im Hof:** wenige große Dinge, dazwischen freies Gras.
6. **Gesichter und Tiere** wirken aus der Nähe richtig (der erste Löwe sah wie ein trauriger Bär aus).
7. **Farbe:** nicht alles gleich braun, eine eigene Farbe trägt das Gebäude. Magenta nur an der Fahne.
8. **Dreiecke:** Jede Datei, auch `lod1` und `lod2`, hat **nicht mehr als die heutige gleichnamige Datei** in `public/models/buildings/`, und `lod1` höchstens
   60 %, `lod2` höchstens 30 % der Nahfassung. Messen mit `python _base/tris.py <dateien>`. Zahlen neu und heute in `NOTIZ.md`.
9. **Richtige Bewegung:** `clip` in `*.spots.json` passt zur Arbeit. Bogenschützen bekommen `attack`, Soldaten an Puppen auch, wer steht, `idle`.
10. **Leben:** Fahne als `wave`-Knoten, drehende und schwingende Teile getrennt, Feuer- und Rauchorte in `<name>.effects.json`, keine festen Flammen.

## Gebäude
Dateinamen wie in `public/models/buildings/`, je Stufe die Datei selbst, `.lod1` und `.lod2`.

| `id`, Dateien, Felder | Beschreibung für den Unteragenten |
|---|---|
| `sawmill` (`sawmill`, `sawmill2`), 3×3 | Level 1: open shed with big honey-coloured wooden shingles, a saw horse with a half-sawn log, a few huge logs. Level 2: a tall saw mill with a big WATER WHEEL on its side (no water needed, a wooden flume feeds it), a log ramp up to the saw floor, high stacks of planks; the old shed survives as a wing. Signature from above: honey-coloured wood, water wheel, logs. The wheel is an own node that can turn (see farm_text, `extras.turn`). |
| `alchemist` (`alchemist`, `alchemist2`), 3×3 | Level 1: a crooked little house with a small copper roof and one big copper cauldron in front. Level 2: a round tower with a large copper dome, big glass balloons glowing GREEN, thick bent pipes between them; the crooked house leans against the tower. Copper stays warm orange-brown with only traces of patina, because the green dome belongs to the university. |
| `barracks` (`barracks`, `barracks2`), 4×4 | Level 1: a longhouse behind a wooden palisade with a small drill yard and straw training dummies. Level 2: a fortified square court with battlements, two stout corner towers and weapon racks around an open drill yard; the longhouse forms its back. Signature: palisade or battlements around a square yard. Work places are drill places (dummy, weapon rack). Lower and wider than the castle. |
| `foundry` (`foundry`, `foundry2`), 4×3 | Level 1: a low brick building with one fat smelting furnace, embers visible in its mouth, a cannon in the yard. Level 2: a broad hall with a dark roof and TWO massive, stout smelting towers with glowing tops, a casting pit with a glowing mould, several finished cannons. Dark sooty brick, clearly not the raw orange brick and tall slim chimney of the brickworks. |
| `archery` (`archery`, `archery2`), 4×3 | Level 1: a long narrow shooting lane with three big round straw targets and an open hut at its near end. Level 2: a roofed gallery along the lane, five large targets at different heights, a slim look-out tower; the hut becomes the foot of the tower. Signature from above: long lane, round targets with rings (no red-tile look, no magenta). |
| `stable` (`stable`, `stable2`), 4×4 | Level 1: a fenced paddock with two horses and a hay shelter. Level 2: a horseshoe-shaped stable around a sand paddock, several horses looking out of their boxes, a hay loft with a hoist beam. Signature from above: U shape around pale sand with horses. The roof must differ from the farm's golden thatch and the storehouse's silver shingles (choose own: e.g. broad reddish-brown planks laid lengthwise). |
| `university` (`university`, `university2`), 4×4 | Level 1: a half-timbered house with a herb garden and a small GREEN copper turret. Level 2: four wings around a cloister garden, one large green copper dome, a big brass celestial globe on a terrace; the first house is one of the wings. Work places: globe, reading desk, garden bed. |
| `village` (`village`, `village2`, `village3`), **5×5** (neu, bisher 4×4) | Level 1: a small house with a linden tree and a well on a village green. Level 2: a community house with a bell and a small market green, a few thin ragged flagstones. Level 3: a town hall with a tall CLOCK TOWER and arcades, tree and well still standing in front. Signature from above: bright red tiles like the dwelling house, but with bell, well, tree and clock tower; clearly wider and lower than the castle, much larger than a house. Do not fill the plot with buildings: the open green is part of the design. Work places are gathering places (well, bench, notice board, `idle`). |
| `stonemine` (`stone_mine`, `stone_mine2`, `stone_mine3`), 3×3 | A quarry cut into a mountainside: a pale limestone face at the back, floor in front. Level 1: low face with a first step, ladders, wedges, blocks. Level 2: two steps, a swing crane on the ledge. Level 3: a high wall with three steps, scaffolding, an inclined slideway with a giant block. The back and both sides taper into natural rock and grass so that the model blends into a slope and also stands believably on flat ground. |
| `ironmine` (`iron_mine`, `iron_mine2`, `iron_mine3`), 3×3 | A tunnel into a dark, RUST-RED mountainside. Level 1: timber-framed mouth, ore heap. Level 2: larger mouth with lanterns, rails with a mine cart, wooden headframe. Level 3: stone portal, big winding wheel, several carts, a second gallery above. No lava, no glow except the lanterns. Back and sides blend into the slope as with the quarry. |
| `sulfurmine` (`sulfur_mine`, `sulfur_mine2`, `sulfur_mine3`), 3×3 | A deep CRATER in the ground with a yellow-crusted rim, bleached earth, dead shrubs. Real depth below y = 0 and the rim outline per level as `*.pit.json`, exactly as in `new/claypit_text/` (read it, also for the viewer with the cut ground). Level 1: wooden winch. Level 2: larger crater, roofed winch, chute with yellow lumps. Level 3: masonry vents at the rim, treadwheel crane, yellow heaps. It goes down, not into the mountain, and must not look like the clay pit (orange, round terraces). |

**Dorfzentrum:** Grundfläche jetzt **5×5** (wie die Burg, siehe [GRUNDFLAECHEN.md](GRUNDFLAECHEN.md)), im Spiel schon umgesetzt. Beim Einbau der neuen Modelle die Einträge
`village*` in `OWN_BUILDING_FILL` (`src/render/assets.js`) löschen.

## Zweite Liste: die übrigen Bauwerke
Gleiche Regeln, gleiche Abnahme. Die heutigen Modelle liegen in `public/models/buildings/`, dort Maße, Verwendung und Dreiecke ablesen (`src/render/assets.js`,
`src/render/models.js`). Schmuckbauten haben keine Arbeiter, also kein `spots.json` und keine Fahne, wenn heute keine da ist.

| `id`, Dateien, Felder | Beschreibung für den Unteragenten |
|---|---|
| `fountain` (`fountain`), 2×2 | A round stone village fountain with two bowls, a carved fish spouting water, worn steps on one side. Water surface as its own material part, water jets from the game (`effects`, kind `steam` is NOT right: list the spout places as kind `water`). |
| `statue` (`statue`), 2×2 | A monument of a proud unknown king on a rearing, slightly too fat horse, weathered bronze on a pale stone block. Funny from close up, noble from afar. Own invention, no resemblance to known statues. |
| `clock` (`clock`), 2×2 | A free-standing town clock: crooked timber and stone pillar, four big faces, brass gears visible in an open side, little roof. Hands and one gear are `turn`. Must not look like the village clock tower: slim, single, gears. |
| `windwheel` (`windwheel`), 2×2 | A tall slim wind wheel with many cloth-covered blades on a stone and wood tower with a tail vane, clearly unlike the farm's four-armed windmill. The wheel is `turn`. |
| `weathertower` (`weather_tower`), 2×2 | A slim observatory tower: weathercock, spinning cup anemometer, brass barometer dial, small platform with a telescope. Weathercock and cups are `turn` with different speeds. |
| `weatherplant` (`weather_plant`), 4×3, 3 workers | A fantastic brass and copper weather machine: big coil tower with a glowing cloud sphere, bellows, pipes, dials, a crank platform. Glow cool white-blue, not the alchemist's green. Work places with `spots.json`. |
| `banditcamp` (`bandit_camp`), 3×3 | A ragged bandit camp: patched tents, a lookout made of a broken mast, stolen crates, a fire place, a crude skull banner. Dark, dirty, no tidy fences. |
| `campfire` (`campfire`) | A small ring of stones with logs and embers, two log seats. Flames from the game. Keep today's size. |
| `bridge` (`bridge`), 2 tiles wide | A sturdy wooden bridge on stone piers with a slightly arched deck. Used at different lengths, so look first at how the game scales or repeats it, and keep connection height, walking surface and outline exactly as today. |
| `ruins` (`house_ruin`, `village_ruin` 5×5, `destroyed`) | House: burnt lower walls and roof beams of the dwelling house (`house.glb`, stays as it is). Village: the walls of the new `village` with its well and a charred tree trunk. `destroyed`: a low rubble heap that suits every building. |
| `site` (`scaffolding`, `stage_A`, `stage_B`, `stage_C`) | Construction site pieces in the style of the new buildings: scaffolding, then three stages from marked-out ground to raw walls. Look first at how the game stacks and stretches them, keep origin, size and names exactly. |

Wohnhaus, Burg und Turm sind nicht dabei: Das Wohnhaus bleibt, Burg und Turm sind schon fertig. Den Einbau der vier Bergwerke ins Gelände macht die andere Sitzung.

## Was sich in der ersten Runde bewährt hat
- Eine starke eigene Idee je Gebäude, und die erste Stufe bleibt in der nächsten sichtbar stehen.
- Häufigster Fehler ist ein zu voller Hof: Dach, Pfosten oder Stapel verdecken die Arbeiter. Früh mit Stellvertretern aus der Spielkamera prüfen.
- Gesichter von Statuen und Tieren brauchen mehr Zeit als Mauern.
- Modelle in Kacheln bauen, Mitte des Bauplatzes im Ursprung, Boden bei y = 0.
- Bewegliche Teile und Feuer: siehe „Leben im Gebäude“.
