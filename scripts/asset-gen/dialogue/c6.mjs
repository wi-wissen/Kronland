// Dialogue revision 3. Use a fresh take for each scene, including the alternative paths.
export default {
  mission: 'c6',
  scenes: [
    { id: 'rev3-offer', lines: [
      ['malvor', 'Vier Zacken, Nelia. Bring sie mir, und dein Vater darf heim.', 'controlled'],
      ['nelia', 'Ich hole ihn selbst. Und die fünfte Zacke gleich mit.', 'direct'],
      ['taran', 'Der Zugang zum Schloss ist befestigt. Über den See könnten wir die Wachen umgehen.', 'steady'],
      ['orrin', 'Auf Hrimgars Plänen war eine kleinere Anlage eingezeichnet. Wenn wir Gelehrte finden, die sie bauen können, lässt sich der See gefrieren.', 'conversational'],
      ['taran', 'Aber seht ihr die Anlage auf der kleinen Insel? Ich kenne sie aus dem Dienst am Schloss. Damit kann Malvor das Eis wieder auftauen.', 'steady'],
      ['orrin', 'Reichen unsere Bögen bis dorthin?', 'conversational'],
      ['taran', 'Wenn wir die Schützen direkt ans Ufer stellen.', 'steady'],
    ] },
    { id: 'rev3-scholars', lines: [
      ['scholar', 'Wir haben Hrimgars Pläne ergänzt. Die kleine Anlage reicht für den See. Ihr könnt mit dem Bau beginnen.', 'matter-of-fact'],
    ] },
    { id: 'rev3-army', lines: [
      ['taran', 'Acht Trupps. Damit können wir den Holzplatz halten.', 'steady'],
    ] },
    { id: 'rev3-lindgrund', lines: [
      ['elderNeighbor', 'Drei Helfer aus unserem Dorf. Wir haben Holz für euch mitgebracht.', 'warm'],
    ] },
    { id: 'rev3-clay-paid', lines: [
      ['merchant', 'Orrin, du hast geliefert. Dafür habe ich euch bei den Gelehrten einen besseren Preis ausgehandelt.', 'brisk'],
    ] },
    { id: 'rev3-clay-due', lines: [
      ['merchant', 'Achthundert Lehm, Orrin. Ich warte noch. Bei den Gelehrten zahlst du voll.', 'brisk'],
    ] },
    { id: 'rev3-purchase', lines: [
      ['bandit', 'Ihr habt damals ehrlich bezahlt. Heute kämpfen zwei meiner Trupps für euch.', 'gruff'],
    ] },
    { id: 'rev3-assault', lines: [
      ['taran', 'Im Flusswald gibt es Räuber. Vielleicht könnten sie helfen.', 'steady'],
      ['nelia', 'Wir haben ihr Lager gestürmt. Von denen kommt keiner.', 'direct'],
    ] },
    { id: 'rev3-prisoners', lines: [
      ['villager', 'Ihr habt uns am Wetterwerk befreit. Jetzt helfen wir euch, den Holzfäller herauszuholen.', 'plainly'],
    ] },
    { id: 'rev3-refugees', lines: [
      ['villager', 'Ihr habt uns in Eisenhain aufgenommen. Wir bringen euch Eisen.', 'plainly'],
    ] },
    { id: 'rev3-mercenaries', lines: [
      ['taran', 'Die Söldner aus Eisenhain sind da. Sie wollen vierhundert Taler.', 'steady'],
    ] },
    { id: 'rev3-sulphur', lines: [
      ['miner', 'Schwefel aus Eisenhain. Für eure Kanonen.', 'resolute'],
    ] },
    { id: 'rev3-moorbrook', lines: [
      ['elderErlenhof', 'Beide Höfe stehen noch. Die Speerträger aus Moorbrook kommen euch zu Hilfe.', 'measured'],
    ] },
    { id: 'rev3-rebuild', lines: [
      ['elderErlenhof', 'Aus Moorbrook kommt niemand. Sie bauen ihre Höfe wieder auf.', 'measured'],
    ] },
    { id: 'rev3-chopping', lines: [
      ['nelia', 'Hörst du das? Am Schloss hackt jemand Holz.', 'listening closely'],
      ['taran', 'Dort habe ich deinen Vater hingebracht.', 'listening closely'],
    ] },
    { id: 'rev3-ice-danger', lines: [
      ['taran', 'Der See trägt. Aber Malvors Anlage steht noch. Sobald sie geladen ist, kann er das Eis auftauen.', 'steady'],
      ['nelia', 'Dann nehmen wir sie vom Ufer aus unter Beschuss.', 'direct'],
    ] },
    { id: 'rev3-ice-safe', lines: [
      ['taran', 'Der See trägt. Seine Anlage ist zerstört. Los! Bleibt auf der dicken Eisfläche.', 'steady'],
    ] },
    { id: 'rev3-landing', lines: [
      ['malvor', 'Die Reserve! Alle zum Holzplatz!', 'commanding'],
    ] },
    { id: 'rev3-crossing', lines: [
      ['orrin', 'Geht schon vor! Ich zeige den Nachzüglern den Weg. Hier am Rand ist das Eis dünner.', 'calling out'],
    ] },
    { id: 'rev3-break', lines: [
      ['orrin', 'Nelia! Das Eis gibt nach!', 'alarmed'],
      ['taran', 'Orrin ist eingebrochen! Da hinten!', 'alarmed'],
      ['nelia', 'Helft ihm! Er kann sich nicht halten!', 'alarmed'],
    ] },
    { id: 'rev3-loss', lines: [
      ['taran', 'Er ist weg.', 'in shock'],
      ['nelia', 'Orrin? Orrin!', 'in shock'],
    ] },
    { id: 'rev3-rescue', lines: [
      ['orrin', 'Wo ist Nelia?', 'conversational'],
      ['taran', 'Hier am See. Bleib wach, Orrin!', 'steady'],
    ] },
    { id: 'rev3-taran', lines: [
      ['father', 'Wohin bringt Ihr mich diesmal, Hauptmann?', 'gently'],
      ['taran', 'Nach Hause. Eure Tochter ist hier.', 'steady'],
      ['father', 'Nelia? Wo ist sie?', 'gently'],
    ] },
    { id: 'rev3-visitor', lines: [
      ['father', 'Ist Nelia bei Euch? Bringt mich bitte zu ihr.', 'gently'],
    ] },
    { id: 'rev3-reunion', lines: [
      ['nelia', 'Papa.', 'tenderly'],
      ['father', 'Da bist du ja. Hast du gegessen?', 'tenderly'],
      ['nelia', 'Ja, Papa. Und du?', 'tenderly'],
    ] },
    { id: 'rev3-fallen', lines: [
      ['father', 'Ja. Mach dir keine Sorgen um mich.', 'gently'],
    ] },
    { id: 'rev3-granary', lines: [
      ['father', 'Ein bisschen Brei. Heute früh waren nur noch drei Säcke im Speicher. Für die ganze Insel.', 'gently'],
      ['guard', 'Drei Säcke? Uns hat Malvor Vorräte für Wochen versprochen!', 'alert'],
      ['father', 'Geh und sieh selbst. Der Speicher ist offen.', 'gently'],
      ['guard', 'Männer! Prüft den Speicher! Wir müssen wissen, ob das stimmt.', 'alert'],
    ] },
    { id: 'rev3-gold', lines: [
      ['father', 'Hast du das Gold gefunden?', 'gently'],
      ['nelia', 'Ja. Wusstest du, dass es ein Stück von Edrians Krone war?', 'gently'],
      ['father', 'Nein. Ich fand es damals in den Trümmern der königlichen Kutsche. Ich dachte, du könntest dir davon ein Haus kaufen.', 'gently'],
    ] },
    { id: 'rev3-thaw', lines: [
      ['malvor', 'Tauwetter!', 'controlled'],
      ['taran', 'Seine Anlage muss wieder laden. Friert den See ein, sobald unsere bereit ist!', 'steady'],
    ] },
    { id: 'rev3-plant', lines: [
      ['taran', 'Die Anlage ist zerstört! Er kann den See nicht mehr auftauen.', 'steady'],
    ] },
    { id: 'rev3-guard', lines: [
      ['malvor', 'Schickt die Garde über den Landweg! Haltet sie vom Schloss fern!', 'controlled'],
    ] },
    { id: 'rev3-confession', lines: [
      ['malvor', 'Fünf Winter lang habe ich dieses Land zusammengehalten!', 'controlled'],
      ['nelia', 'Du hast den Winter gemacht.', 'direct'],
      ['malvor', 'Edrian ließ die Menschen hungern. Die reichen Städte behielten ihr Korn. Er hätte nie etwas geändert.', 'controlled'],
      ['nelia', 'Deshalb hast du das Wetterwerk in Gang gesetzt?', 'direct'],
      ['malvor', 'Seine Kutsche sollte den Pass nie erreichen. Danach hätte das Land mir folgen müssen. Ein Winter hätte genügt, wenn sie nicht alle so stur gewesen wären.', 'controlled'],
      ['nelia', 'Fünf Jahre, Malvor. Und du gibst immer noch den anderen die Schuld.', 'direct'],
    ] },
    { id: 'rev3-shard', lines: [
      ['nelia', 'Deine Verteidigung ist durchbrochen. Gib mir die Zacke.', 'direct'],
      ['malvor', 'Hier. Nimm sie. Glaubst du, die Krone macht die Speicher voll?', 'controlled'],
      ['nelia', 'Nein. Was noch da ist, müssen wir gemeinsam verteilen. Und aus dem Süden brauchen wir Korn, bis die Felder wieder tragen.', 'direct'],
      ['malvor', 'Sie werden sich wieder streiten. Genau wie damals.', 'controlled'],
      ['nelia', 'Dann müssen wir miteinander reden. Nicht den nächsten Winter herbeirufen.', 'direct'],
    ] },
    { id: 'rev3-epilogue', lines: [
      ['elderErlenhof', 'Die Krone ist wieder ganz. Die Dörfer und Städte haben dich anerkannt, Nelia.', 'quiet confidence'],
      ['nelia', 'Dann sorgen wir dafür, dass alle bis zur Ernte genug zu essen haben.', 'quiet confidence'],
      ['father', 'Und danach?', 'quiet confidence'],
      ['nelia', 'Danach lassen wir den Sommer kommen.', 'quiet confidence'],
    ] },
  ],
};
