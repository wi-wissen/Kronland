# Kampagne „Krone aus Eis“

Story-Vorgabe vom 4. Okt. 2026 (Julian Dorn) und ihre Umsetzung mit Siedler-5-Mechanik. Grundsatz: **nur
Mechanik aus dem Grundspiel**; fehlt etwas, wird die Geschichte angepasst oder die Mechanik des Originals
nachgebaut, nie eine eigene erfunden. Level-Ordner in Python: `src/sim/missions/levels/c1-lindgrund/` … `c6-thronsee/`,
Bausteine: [Missionen](MISSIONEN.md), [Skripte](SKRIPTE.md#kampagne-in-python).

## Welt und Figuren (Kurzfassung)

Das Kronland hat keinen König mehr: König Edrian ertrank in einem Sturm über dem Thronsee, die Krone zerbrach
in fünf Zacken. Malvor, Statthalter von Hagenfurt, hat Hrimgars altes Wetterwerk wieder angeworfen – seitdem
herrscht Winter, und nur er hat Korn. Nelia, Tochter eines Leibeigenen aus Lindgrund, findet die erste Zacke.
Der Händler Orrin erfindet daraus die „verlorene Prinzessin“; in Mission 5 fliegt die Lüge auf, und Nelia gibt sie zu.

**Das alte Recht:** Wer alle fünf Zacken vereint, den müssen die Provinzen krönen. Malvor herrscht, ist aber nur
Statthalter – für die Krone braucht er die Zacken. Orrin erklärt das in Mission 1 gleich nach dem Fund. Damit ist
jede Zacke ein **Wettlauf** gegen Malvor (siehe unten); eine eigene Anzeige für die Zacken gibt es nicht.

| Figur | Rolle | Im Spiel |
|---|---|---|
| Nelia | Heldin | alle Missionen |
| Orrin | Händler, Mentor, Kauf-Optionen | Missionen 1–6, bricht im Finale im Eis ein (rettbar), stirbt im Abspann |
| Taran | Malvors Hauptmann, läuft über | Gegner in 4 und 5 (Mitte), dann spielbar |
| Malvor | Endgegner | Sprecher ab Mission 2 (Brief, Tor, Zettel); Held des Computergegners in Mission 6 |
| Nelias Vater | Holzfäller aus Lindgrund | Spur durch alle Missionen, Gesprächsfigur in Mission 6 (`father`; Porträt und Stimme des Gefangenen) |
| Nebenfiguren | Dorfälteste, Bergmeister, Herold, Kaufmann, Räuberhauptmann, Gelehrte … | namenlos (`speakers.js`) |

## Die Geschichte auf einer Seite

**Wer will was, wer verschweigt was**

| Figur | will | verschweigt | klingt so |
|---|---|---|---|
| Nelia | ihren Vater zurück | dass sie die Prinzessinnen-Lüge stehen lässt | kurz, konkret, fragt nach |
| Orrin | es wiedergutmachen, ohne es sagen zu müssen | dass er vor drei Wintern Lindgrunds Korn an Malvor verkauft hat (drei Wagen); sein Rad war nie gebrochen | plaudert, rechnet, weicht aus |
| Vater | dass Nelia in Ruhe gelassen wird | wo die Zacke lag; dass er Malvors Werk mit nassem Holz und langsamem Hacken bremst | wortkarg, Holz und Essen |
| Taran | dass niemand mehr verhungert (seine Schwester war sieben) | dass er den Vater zum Thronsee gebracht hat | Meldungen, kaum ein Nebensatz |
| Malvor | die Krone: einen Statthalter kann man absetzen, einen König nicht | dass seine Speicher leer sind (drei Säcke) | höflich, zählt alles |

Nebenfiguren: Herold (liest vor, „Erstens, zweitens“, Zettel), Eintreiber (Liste), Dorfälteste (durchschaut jeden),
Kaufmann (Quittung), Räuberhauptmann („Kollege“), Bergmeister (schwerhörig), Gelehrte („Streng genommen“).

**Der Bogen**

1. **Lindgrund:** Der Vater hat Nelia die Lagertür aufgehalten und ist geblieben. Unter dem Baum liegt sein Handschuh mit
   der Zacke. Orrin ruft die Prinzessin aus. Die Eintreiber wissen von dem Baum: Ein Holzfäller hat drei Wochen lang
   geschworen, dass da keiner ist. Er ist jetzt „im Norden“.
2. **Beaucroix:** Malvor schreibt Nelia: Metall gegen Vater. Der Kaufmann erwähnt Orrins Korn, Orrin lenkt ab.
3. **Wetterwerk:** Am Tor steht Malvor selbst und nimmt den langsamen Holzfäller mit an den Thronsee – Nelia hört es und
   kommt zu spät. Die Gefangenen erzählen vom nassen Holz und von der Tochter, die ihn abholt.
4. **Eisenhain:** Taran, geschlagen: „Dein Vater lebt.“
5. **Morvale:** Der Herold enthüllt beides, die Prinzessin und Orrins Korn. Nelia gibt es zu. Taran soll Höfe anzünden,
   sagt Nein und steht dann vor Nelias Lager. Sie entscheidet mit einem Gespräch, ob er dazugehört.
6. **Thronsee:** Orrin läuft hinterher und bricht ein. Nelia erreicht ihren Vater auf dem Holzplatz; er hat in Hagenfurt den
   Speicher gefegt und sagt laut, was darin ist. Malvors Leute drehen um. Bei der Krönung fragt der Herold, wessen
   Tochter sie ist. „Meine.“

### Was ins Finale mitgeht

`remember("…")` merkt sich eine Tat, `remembered("c4", "refugees")` fragt sie ab ([Missionen](MISSIONEN.md#entscheidungen-merken)).
Es zählt der letzte Sieg je Kapitel. Kapitel ohne bekannte Vergangenheit (alter Fortschritt, Direktstart) zählen als
günstig entschieden. Mission 6 ist auch ganz ohne Verbündete zu gewinnen (`campaign-matrix.js c6 --alone`).

| Tat | Merker | im Finale | sonst |
|---|---|---|---|
| 1: Nachbardorf gewonnen | `neighbors` | 3 Leibeigene, 500 Holz | niemand |
| 2: Orrins Lehmschuld bezahlt | `clay` | Gelehrte nehmen 1500 statt 1800 Taler | voller Preis |
| 2: Zacke gekauft, nicht erstürmt | `bought` | 2 Räubertrupps | niemand |
| 3: Gefangene befreit | `prisoners` | 2 Trupps Speerträger | niemand |
| 4: Flüchtlinge aufgenommen | `refugees` | 6 Leibeigene, 400 Eisen | – |
| 4: Söldner bezahlt | `mercs` | 2 Trupps für 400 Taler im Angebot | 300 Schwefel, wenn weder noch |
| 5: beide Höfe von Moorbrook stehen | `moorbrook` | 2 Trupps Speerträger | niemand |

## Helden und Fähigkeiten

Mechanik nach dem Vorbild der Helden aus Siedler 5, Namen eigen (Werte: [Spielregeln](SPIELREGELN.md)).
Die alten Helden (Bertram, Hedda, Gerold, Falk, Morla) sind entfernt – Figuren und Fähigkeitsnamen lagen zu
nah am Original.

| Held | Fähigkeit 1 | Fähigkeit 2 | Vorbild |
|---|---|---|---|
| Nelia | Weitblick: deckt ein großes Gebiet auf | Mut machen: Angriff naher Truppen ×2 | Falke des Kundschafters, Aura der Stärke |
| Orrin | Bestechen: feindliche Truppe läuft gegen Taler über | Wundsalbe: heilt nahe Truppen | Überzeugung des Priesters, Heilen |
| Taran | Schildstoß: Rundumschlag | Einschüchtern: Feinde fliehen kurz | Wirbelschlag, Einheiten vertreiben |
| Malvor | Feldgeschütz: Geschütz mit 4 Schuss | Fußangeln: Falle | Selbstschuss-Kanone, Falle |

- „Mut machen“ ohne Motivationsteil – die Aura im Original stärkt nur den Angriff.
- „Feilschen“ (bessere Marktkurse) gibt es im Original nicht und entfällt; Orrin hat stattdessen die Wundsalbe.
- Taran hat nicht die Stärke-Aura (die ist Nelias), sondern Einschüchtern.
- **Figuren:** Konzeptbögen in `assets-src/characters/<hero>/` (Prompts: `hero-prompts.json`, Stil:
  `style-reference-prompt.md`, Modell `openai/gpt-5.4-image-2`). Im Spiel eigene 3D-Figuren (`Nelia.glb` …,
  Rollen `hero.<id>` in `public/models/characters/manifest.json`); Porträts in `public/portraits/hero-<id>.webp`,
  aus den Vorderansichten geschnitten (`scripts/portraits.py`). Nelia ist aus dem Bogen der Leibeigenen
  entstanden (gleiche zierliche Statur): blonder Zopf und ein knielanger Kapuzenumhang in Spielerfarbe, damit sie
  sich von oben von den Leibeigenen abhebt.

## Story → Mechanik

| Vorgabe | Umsetzung |
|---|---|
| Nahrung, Korn, Kornspeicher | Es gibt keinen Nahrungsrohstoff (wie im Original): Höfe versorgen Arbeiter direkt. Ziele heißen „Bett und Essen für Arbeiter“, „Bauernhöfe bauen“, „Höfe schützen“; Korn bleibt Erzählung. |
| Kronenzacken, Baupläne | Missionsmerker (`flag`), keine Anzeige, kein Inventar – wie im Original. Stand und Bedeutung stehen in Dialogen und Zielen. |
| Kaufen oder Kämpfen | Tribute (Angebote) wie im Original: zwei Angebote einer Gruppe schließen einander aus. |
| Neutrale/verbündete Dörfer | Diplomatie feindlich/neutral/verbündet, per Aktion änderbar; Dörfer als Spielerplätze ohne Burg. |
| Mit Figuren reden | Gesprächsfiguren mit Ausrufezeichen, bestimmter Held spricht sie an. |
| Taran wechselt die Seite | Gespielt: Er sagt Nein, verlässt sein Lager und steht als Gesprächsfigur vor unserem; erst nach dem Gespräch mit Nelia ist er unser Held (Mission 5). |
| Orrins Tod | Beim Sturm bricht er im Eis ein; wer ihn binnen 75 s erreicht, rettet ihn (Nebenziel). Gerettet stirbt er nach der Krönung, sonst im See – zwei Nachgeschichten (`orrinLost`). |
| Malvors Leute drehen um | Nelias Gespräch mit ihrem Vater: Truppen, Leibeigene und Turm der Insel wechseln die Seite (`convert`), die Garde kommt nicht mehr. |
| Wetterturm der Vorgabe, Tauwetter | heißt im Spiel durchgehend **Wetterkraftwerk** (der Wetterturm ist ein anderes Gebäude: die Vorhersage; Hrimgars altes Werk heißt „das Wetterwerk“) (Alchimist: Wettervorhersage → Meteorologie); bei Tauwetter ertrinkt, wer auf dem Eis steht. Malvor hat in Mission 6 ein eigenes Kraftwerk und dieselben Regeln (Ladung, Wartezeit). |
| Söldner | Tribut „Söldner anheuern“ (Truppen erscheinen sofort), kein Wirtshaus. |

## Die sechs Karten

| # | Karte | Akt | Wetter | Zacke | Helden | Ziele (Hauptziele, Nebenziel) |
|---|---|---|---|---|---|---|
| 1 | Lindgrund | Winter | Winter | 1 | Nelia, ab Dorfplatz Orrin | Einführung im verlassenen Dorf: Orrin treffen, Nelia zum alten Baum am Waldrand (Fund unter der Wurzel, Orrins Lüge), Balken holen, Dorfzentrum wieder aufbauen, 2 Wohnhäuser, 2 Höfe, 6 Arbeiter, Eintreiber vertreiben; *Orrin gewinnt das Nachbardorf* |
| 2 | Beaucroix | Winter | Winter | 2 | Nelia, Orrin | 3 Höfe, Marktplatz, ein Tausch; danach Malvors Herold: Zacke freikaufen (1200 Taler, über den Markt verdient) **oder** Räuberlager stürmen; *Lehmschuld liefern → Rabatt* |
| 3 | Das Wetterwerk | Winter | Winter → Sommer | – | Nelia, Orrin + Trupp | ohne Burg ins Tal: Tor (stark bewacht) **oder** zugefrorener Fluss durch die Schlucht (kleiner Posten, besiegen oder mit Orrin bestechen); Wetterwerk auf der Insel zerstören, danach in 60 s auf festen Talboden; Baupläne in den Ruinen; *Gefangene befreien* |
| 4 | Eisenhain | Krieg | wechselnd | 3 | Nelia, Orrin | Belagerung brechen (Taran zieht sich geschlagen zurück), Eisen- und Schwefelgrube, Bergmeister; Söldner **oder** Leibeigene; *4 eigene Truppen* |
| 5 | Morvale | Krieg | wechselnd | 4 | Nelia, Orrin, ab Mitte Taran | Herold enthüllt die Lüge, Dörfer neutral; Taran verweigert den Befehl, Nelia holt ihn vor dem Lager ab; Höfe schützen, Dörfer per Lieferung zurückgewinnen, Malvors Truppen vertreiben, Dorfälteste; *4 eigene Höfe* |
| 6 | Der Thronsee | Wissen | Sommer, Winter per Wetterkraftwerk | 5 | Nelia, Orrin, Taran | Wetterkraftwerk (selbst forschen **oder** Wissen kaufen), See zufrieren lassen, Nelia zu ihrem Vater bringen, Inselschloss erobern; Malvors eigenes Kraftwerk taut den See, sobald wir auf dem Eis stehen; *Orrin aus dem Eis ziehen, sein Kraftwerk vom Ufer aus zerstören, Turm, 8 Truppen* |

Jede Karte hat ein Ziel ohne Kampf (Aufbau, Handel, Versorgung, Forschung oder Gespräch).

## Leitlinien

Festgelegt am 7. Okt. 2026 nach Spielerrückmeldungen zu Mission 1 und 2; übliche Muster aus Kampagnen von
Aufbau- und Echtzeitstrategiespielen.

1. **Ein Gegenspieler mit Ziel:** Malvor will die Zacken selbst, jede ist umkämpft.
2. **Erst Ruhe, dann Druck:** Der Gegner legt erst los, wenn der Spieler einen Meilenstein erreicht hat (keine Uhr
   zu Beginn); eine späte Obergrenze nur, wo man sonst ewig warten könnte.
3. **Neues schrittweise, Kommendes sichtbar:** Jede Mission schaltet wenige Gebäude, Forschungen und Grubenplätze
   frei; der Rest steht **ausgegraut** mit Schloss im Menü („In dieser Mission nicht verfügbar“).
4. **Erklären, wenn es gebraucht wird:** Eine Figur sagt in einem Satz, wozu das Neue dient, ein Ziel nennt es,
   ein Zeiger zeigt auf den Knopf. Alles gesprochen, überspringbar.
5. **Eine Technik für Tutorial und Kampagne:** Zeiger (`hint.ui`), Zielort-Ring und Sperren sind Missionsbausteine
   ([Missionen](MISSIONEN.md#ziele)).

### Der Wettlauf um die Krone

| Zacke | Wo | Malvors Anteil | Weg |
|---|---|---|---|
| 1 | Lindgrund, unter dem alten Baum | Eintreiber fordern „ein Stück Metall, gelagert unter einem Baum“ | Fund, Eintreiber vertreiben |
| 2 | Beaucroix, Räuber im Flusswald | Herold bietet 1000 Taler und bringt Malvors Brief; die Räuber verkaufen trotzdem lieber an Orrin (Malvor hängt Räuber, bevor er zahlt) und überfallen das Lager der „Prinzessin“ | freikaufen oder stürmen |
| – | Wetterwerk | Malvor steht zu Beginn am Tor, eine Zacke an der Kette | – |
| 3 | Eisenhain, tiefster Stollen | Taran belagert die Stadt, damit die Bergleute sie herausgeben | Belagerung brechen, Bergmeister |
| 4 | Morvale, Dorfälteste | Herold verlangt sie nach der Enthüllung der Lüge | Dörfer halten und zurückgewinnen |
| 5 | Thronsee, an Malvors Hals | „Vier Zacken, ein Händler, ein Hauptmann. Ich habe mitgezählt.“ | Inselschloss erobern |

### Druck nach Meilensteinen

| Mission | Ruhige Phase | Meilenstein | Danach |
|---|---|---|---|
| 1 | Dorf aufbauen | 2 Höfe (spätestens 25 min) | Eintreiber |
| 2 | Höfe, Markt, Tausch | erster Tausch | Herold, Zacke käuflich, Kaserne frei; Überfälle ab 5 min danach, alle 5 min (3 ×), bis man die Zacke hat |
| 3 | Weg wählen | Wetterwerk zerstört | 60 s bis zum Tauwetter |
| 4 | Gruben, Truppen | erste eigene oder gekaufte Truppe (spätestens 10 min) | Tarans Ausfälle 2 min später, alle 5 min (3 ×) |
| 5 | Herold (Erzählung) | erste Lieferung (spätestens 5 min nach dem Herold) | Befehl an Taran, sein Nein, drei Trupps nach Moorbrook; Fackeln nach 90 s; Verstärkung 5 min später |
| 6 | Forschung, Heer | Wettervorhersage erforscht oder gekauft (frühestens 4, spätestens 10 min) | Garde aus Hagenfurt alle 5 min, bis Nelia bei ihrem Vater ist |

### Freischalten je Mission

| Mission | Gebäude | Forschung | Grubenplätze | Neu vorgestellt |
|---|---|---|---|---|
| 1 | Dorfzentrum, Wohnhaus, Bauernhof, Lehmgrube | – | Lehm | Grundlagen (Orrin, Zeiger auf jedes Gebäude) |
| 2 | + Lager/Marktplatz, Steingrube; Kaserne ab dem Herold | – | Lehm, Stein | Markt und Tausch (Orrin), Kaserne (Nelia) |
| 3 | keine Burg | – | – | Weitblick, Bestechen, Eis |
| 4 | + Eisen-, Schwefelgrube, Hochschule, Schießplatz, Turm | Stehendes Heer | Lehm, Stein, Eisen, Schwefel | Hochschule und Forschung für Bogenschützen (Orrin, nach der Eisengrube) |
| 5 | wie 4 | Stehendes Heer | Lehm, Stein, Eisen | Lieferungen an Dörfer |
| 6 | alles | alles | alle | Wetterforschung, Kraftwerk vom Ufer beschießen |

**Preise:** Kaufen kostet Arbeit. Mission 2 startet mit 300 Talern (Zacke 1200, mit Rabatt 800), Mission 5 mit
kleinem Vorrat (Eisen für die Lieferung muss erst gefördert werden), Mission 6 mit 1500 Talern und 600 Schwefel
(Wissen der Gelehrten: 1800 Taler, 400 Schwefel; 1500 Taler, wenn in Mission 2 die Lehmschuld bezahlt wurde). Mission 4 startet mit 900 Talern: Flüchtlinge (400) gehen sofort, Söldner (1400) erst nach etwas Wirtschaft – und wer nur spart, steht ohne Truppen vor Tarans Ausfällen.

## Mission 1: Lindgrund (Einführung)

Die erste Mission erklärt die Grundlagen selbst – gesprochen, ohne eigenen Erzähler: **Orrin** ist der Mentor
(ein Händler, der viele Dörfer gesehen hat), er erklärt jeweils das Warum und kurz das Wie. Jedes Gespräch lässt
sich überspringen (einzelner Satz: ✕, ganzes Gespräch: „Gespräch überspringen“).

Nelia ist aus Malvors Kornlager davongelaufen und kommt in ihr **verlassenes Heimatdorf**: Die Burg steht leer,
vom Dorfzentrum sind nur Grundmauern übrig (Platzhalter-Ruine, bis ein eigenes Modell da ist), zwei Häuser sind
eingestürzt; ihre Balken liegen als **Holzhaufen** daneben (Rohstoffhaufen wie im Vorbild – die Ruinen selbst
sind Kulisse und lassen sich nicht abbauen). Keine Leibeigenen, kein Arbeiter.

| Schritt | Ziel | Lernt man |
|---|---|---|
| 1 | Nelia zum Fremden auf dem Dorfplatz (Orrin, Ausrufezeichen; schließt sich als Held an) | Held auswählen, laufen, Gesprächsfiguren |
| 2 | Nelia zum alten Baum am Waldrand: Zacke, Orrins Lüge, das Gerücht bringt 3 Leibeigene zurück | Zielorte (Ring, Knopf im Zielpanel) |
| 3 | Leibeigene an die Balken bei den Trümmern | Leibeigene auswählen, Rohstoffe abbauen |
| 4 | Dorfzentrum auf den alten Grundmauern | Baumenü, Siedlungsplatz; ohne Dorfzentrum kommen keine Arbeiter |
| 5 | 2 Wohnhäuser | Arbeiter brauchen Betten (sonst Lagerfeuer) |
| 6 | 2 Höfe | … und Essen; Höfe bringen die ersten Arbeiter |
| 7 | 6 Arbeiter (Lehmgrube) | Arbeiter kommen von selbst, wenn es Arbeit gibt |
| – | erster Zahltag mit Arbeitern | Steuern, Leibeigene in der Burg kaufen |
| 8 | Eintreiber vertreiben (kommen erst, wenn die Höfe stehen; spätestens nach 25 min) | „Zu den Waffen!“, Kampf, Heldin |

Aufgedeckte Ziele, die schon erfüllt sind (wer vorausbaut), sind sofort erledigt. Das eigenständige Tutorial
bleibt unverändert als Übungsmission.

## Mission 3: Das Wetterwerk

Die Karte ist fest geformt (Werkzeuge in `setupApi.js`: `axis`, `soften`, `ridge`, `ridgeGap`, `channel`,
`lakeIsland`, `addRuin`): Vom Startplatz aus sperrt ein **Bergkamm** aus Steilhängen das Tal ab, ganz hinten
schließt das Gebirge. Zwei Wege führen hinein:

- das **Tor** – ein Pass mit Lager (fünf Trupps) und Ballistaturm, für die kleine Gruppe zu stark;
- die **Schlucht**, durch die der zugefrorene Fluss ins Tal läuft – nur im Winter begehbar, am Ausgang ein
  kleiner **Posten** (zwei Trupps). Orrin kann mit seinen 400 Talern einen davon bestechen (*Bestechen* kostet
  200 Taler + 50 je Soldat).

Im Tal liegt der See mit dem **Wetterwerk** auf der Insel. Ist es zerstört, taut es nach **60 Sekunden**: Wer dann
auf dem Eis steht, ertrinkt; stehen Nelia oder Orrin auf dem Eis oder auf der Insel, ist die Mission verloren
(eigene Niederlagentexte). Hrimgars Baupläne liegen in den Ruinen am anderen Talrand, Gefangene in einem Lager
am Rand gegenüber (optional: erscheint als Ziel, sobald man das Lager sieht; Nelia erklärt, dass die Befreiten mitkämpfen – zwei Speerträger-Trupps schließen sich an). Orrin warnt gleich zu Beginn vor dem Tauwetter.

## Mission 5: Tarans Seitenwechsel

1. Erste Lieferung (spätestens 5 min nach dem Herold): Kamera in Tarans Lager. Der Herold liest den Befehl vor, Taran sagt
   Nein. Bis dahin ist er Gegner.
2. Erst danach verschwindet er mit zwei Trupps aus dem Lager; drei Trupps ziehen ohne ihn nach Moorbrook. Wer sein Lager
   vorher zerschlagen hat, bekommt sie trotzdem (Malvor hat mehr Soldaten).
3. Taran steht vor unserem Lager, Hauptziel „Schick Nelia zu ihm“. Nach dem Gespräch gehören er und die zwei Trupps uns.
   Liegt Nelia verletzt am Boden, genügt Orrin.
4. 90 Sekunden nach dem Abmarsch brennen die Fackeln: Steht niemand von uns bei den Höfen, geht ein Trupp auf sie los.

**Nichts erledigt sich von selbst:** Ohne Eingabe brennen die Höfe, die Mission ist nach etwa 12 Minuten verloren (Test).

## Mission 6: Malvors Wetterkraftwerk

Malvor hält sich an dieselben Regeln wie der Spieler:

- Sein **Wetterkraftwerk** steht auf einer kleinen Werkinsel vor dem Schloss und lädt wie drei Wettertechniker
  (30 Energie je 5 s, voll nach knapp 3 Minuten). Die Ladung zeigt das Nebenziel als Balken.
- Steht jemand von uns (Truppen, Helden, Leibeigene) auf dem zugefrorenen See und ist sein Kraftwerk bereit
  (volle Ladung, keine Wartezeit), taut er den See – über denselben Befehl wie ein Spieler. Danach muss er
  nachladen und 3 Minuten warten.
- Im Sommer kommt niemand auf die Werkinsel (auch seine Leibeigenen nicht, also keine Reparatur), vom Ufer aus
  treffen sie aber Bogenschützen und Kanonen. Fernkämpfer suchen sich dafür selbst eine Uferstelle in Reichweite.

Wege zum Sieg: das Kraftwerk vom Ufer aus zerstören und dann einfrieren, **oder** Malvor mit einem Leibeigenen auf
dem Eis zum Tauen verleiten und den See wieder einfrieren, sobald das eigene Kraftwerk bereit ist.

## Mission 6: Der Wendepunkt auf der Insel

- **Landung:** Betritt der Erste von uns im Winter die Insel, schickt Malvor seine Reserve (4 Trupps) zum Holzplatz, und
  Orrin, der hinterherlief, bricht dort ein, wo die wenigsten von uns stehen (75 s, irgendjemand muss hin).
- **Der Vater:** Er steht von Beginn an auf dem Holzplatz vor dem Schloss. Nur Nelia kann mit ihm reden. Danach wechseln
  Malvors Soldaten und Leibeigene der Insel samt Turm die Seite und greifen das Schloss an; die Garde über Land hört auf.
- Wer das Schloss vorher einnimmt, holt den Vater danach ab (kurze Fassung des Gesprächs).

## Stimmigkeit (Durchsicht vom 24. Dez. 2026)

Regeln, die beim Überarbeiten galten und für neue Zeilen weiter gelten:

- **Niemand redet über etwas, das noch nicht geschehen ist.** Die Dorfälteste in Mission 1 hilft, weil Nelia davongelaufen
  ist und ihr Dorf aufbaut – nicht, weil sie „Malvor die Stirn geboten“ hat (das Gespräch kann vor den Eintreibern liegen).
- **Wer fort ist, spricht nicht mehr.** Tarans Ausfälle in Mission 4 befiehlt nach seinem Rückzug ein Wachposten; nach der
  Landung in Mission 6 kommt keine Szene mehr mit Orrin.
- **Erst das Wort, dann die Tat:** Taran sagt Nein, bevor er geht; er redet mit Nelia, bevor er unser Held ist.
- **An der Stimme zu erkennen:** Verdeckt man den Namen, muss die Zeile noch zur Figur gehören (Tabelle oben). Keine Reden,
  keine Merksätze; die Leute wollen etwas, weichen aus, reden aneinander vorbei. Englisch ist eine eigene Fassung.
- **Jede Wendung hat einen Anlass.** Die drei Leibeigenen in Mission 1 hatten sich im Wald versteckt (das Dorf ist sonst
  leer); Malvors Brandbefehl in Mission 5 nennt seinen Grund (Lieferungen bzw. die verweigerte Zacke); die Räuber in
  Mission 2 verkaufen nicht an Malvor, weil er Räuber hängt.
- **Ein Name je Sache:** Zacke, Wetterwerk (Hrimgars), Wetterkraftwerk (Gebäude). König Edrian ertrank, nicht die Königin.
- **Erst erklären, dann brauchen:** Im Tutorial kommt „Mut machen“ vor dem Gefecht, nicht nach dem letzten Räuber.
- Mission 6 endet mit Malvors letzten Worten, erst dann folgt die Nachgeschichte.
- **Zwei Schritte, zwei Sätze:** In Mission 2 sagt Orrin, sobald das Lager steht, dass der Marktplatz dessen Ausbau ist,
  und sobald der Marktplatz steht, wie man tauscht.
- **Keine Stille:** Hat 200 Sekunden niemand gesprochen (`quiet()`), kommt eine kurze Szene, in der nichts erklärt wird
  (`small_talk` am Ende jeder `mission.py`). Die Matrix misst die längste Stille (Spalte „Silent“).
- **Kein stilles Warten:** In Mission 5 nennt Orrin den Marktplatz (Stein gegen Taler), wenn vier Minuten nach dem Herold
  die Taler für Erlenhof fehlen – Steuern allein bringen sie erst nach vielen Zahltagen.

## Offene Punkte

- [x] Eigene 3D-Figuren für Nelia, Orrin, Taran, Malvor (Meshy, siehe [Modelle](MODELLE.md)), Heldenporträts aus
  den Konzeptbögen (auch für die Sprecher in Dialogen).
- [ ] Balancing der Kauf-oder-Kampf-Entscheidungen mit echten Spielern (der Test-Bot nimmt jeweils einen Weg,
  der andere ist durch Tests abgedeckt).
- [x] Erweiterungsinhalte ausgedünnt: nur Brücken, Brunnen und Denkmal bleiben (Wirtshaus, Dieb, Kundschafter, Lagerstätten, Büchsenschützen entfernt).

## Bilder

Aufgenommen mit `python3 scripts/campaign-screens.py <vorschau-url> [filter]` (siehe [WEBSITE.md](WEBSITE.md#bildschirmfotos)).

| | Desktop | Handy |
|---|---|---|
| Heldenwahl | ![Startmenü](images/campaign/start-heroes-desktop.webp) | ![Startmenü Handy](images/campaign/start-heroes-phone.webp) |
| Mission 1: verlassener Dorfplatz, Orrin ruft (Desktop); sein Gespräch mit „Gespräch überspringen“ (Handy) | ![Mission 1 Dorfplatz](images/campaign/c1-square-desktop.webp) | ![Mission 1 Dorfplatz Handy](images/campaign/c1-square-phone.webp) |
| Mission 1: Dorfälteste mit Ausrufezeichen | ![Mission 1](images/campaign/c1-elder-desktop.webp) | ![Mission 1 Handy](images/campaign/c1-elder-phone.webp) |
| Mission 2: Baumenü mit Zeiger auf den Bauernhof (Gebäude späterer Missionen sind in den anderen Reitern gesperrt) | ![Mission 2 Freischaltung](images/campaign/c2-unlocks-desktop.webp) | ![Mission 2 Freischaltung Handy](images/campaign/c2-unlocks-phone.webp) |
| Mission 4: Angebote (Söldner oder Leibeigene) | ![Mission 4](images/campaign/c4-offers-desktop.webp) | ![Mission 4 Handy](images/campaign/c4-offers-phone.webp) |
| Mission 3: Bergkamm mit Schlucht (zugefrorener Fluss) | ![Mission 3](images/campaign/c3-gorge-desktop.webp) | ![Mission 3 Handy](images/campaign/c3-gorge-phone.webp) |
| Mission 3: Wetterwerk zerstört, die Uhr läuft bis zum Tauwetter | ![Mission 3 Tauwetter](images/campaign/c3-thaw-desktop.webp) | ![Mission 3 Tauwetter Handy](images/campaign/c3-thaw-phone.webp) |
| Mission 6: Malvors Wetterkraftwerk auf der Werkinsel, Ladebalken im Nebenziel | ![Mission 6](images/campaign/c6-plant-desktop.webp) | ![Mission 6 Handy](images/campaign/c6-plant-phone.webp) |
