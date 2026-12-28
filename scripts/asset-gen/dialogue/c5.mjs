// Dialogue revision 3. Use a fresh take for each scene, including the alternative paths.
export default {
  mission: 'c5',
  scenes: [
    { id: 'rev3-oath', lines: [
      ['elderErlenhof', 'Hoheit, die Männer warten draußen. Sie wollen Euch die Treue schwören, wie einst Eurem Vater.', 'measured'],
      ['nelia', 'Wartet. Mein Vater ist Holzfäller. Ich bin nicht Edrians Tochter.', 'direct'],
      ['elderErlenhof', 'Was? Ich habe den Leuten mein Wort gegeben!', 'measured'],
      ['nelia', 'Es tut mir leid. Ich wollte meinen Vater finden. Und als alle mich Prinzessin nannten, habe ich sie nicht aufgehalten.', 'direct'],
      ['elderErlenhof', 'Dann sag es ihnen selbst.', 'measured'],
    ] },
    { id: 'rev3-departure', lines: [
      ['elderErlenhof', 'Sie gehen heim, Nelia. Keiner will dir heute die Treue schwören.', 'measured'],
      ['orrin', 'Unser Lager steht noch. Wir können bleiben und helfen.', 'conversational'],
      ['nelia', 'Dann tun wir das. Auch wenn sie uns nichts versprechen.', 'direct'],
    ] },
    { id: 'rev3-farms', lines: [
      ['villager', 'Ihr baut selbst an? Wir dachten, ihr wollt unser Korn. Hier, etwas für den Anfang.', 'plainly'],
    ] },
    { id: 'rev3-herald', lines: [
      ['herald', 'Der Statthalter weiß von eurer Zacke. Gebt sie ihm, und ihr bekommt Saatkorn. Diese Frau kann euch nichts versprechen.', 'projecting'],
      ['nelia', 'Was braucht ihr, damit ihr selbst wieder säen könnt?', 'direct'],
    ] },
    { id: 'rev3-moorbrook', lines: [
      ['villager', 'Holz und Lehm! Was schulden wir euch?', 'plainly'],
      ['nelia', 'Nichts. Macht die Dächer dicht, bevor es wieder regnet.', 'direct'],
    ] },
    { id: 'rev3-reedham', lines: [
      ['villager', 'Der Deich hält wieder. Ihr könnt auf uns zählen.', 'plainly'],
    ] },
    { id: 'rev3-alderfarm', lines: [
      ['elderErlenhof', 'Jetzt können wir alle Felder bestellen. Danke, Nelia.', 'measured'],
    ] },
    { id: 'rev3-order-after-supply', lines: [
      ['herald', 'Hauptmann Taran! Die Dörfer nehmen Nelias Hilfe an. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.', 'projecting'],
    ] },
    { id: 'rev3-order-before-supply', lines: [
      ['herald', 'Hauptmann Taran! Die Dörfer verweigern die Zacke. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.', 'projecting'],
    ] },
    { id: 'rev3-refusal', lines: [
      ['taran', 'Die Bauern brauchen ihre Höfe für die nächste Ernte. Wovon sollen sie leben, wenn wir sie verbrennen?', 'steady'],
      ['herald', 'Von Malvors Korn. Sobald sie die Zacke herausgeben.', 'projecting'],
      ['taran', 'Meine Schwester war sieben, als unser Korn ausging. Sie ist nicht acht geworden.', 'steady'],
      ['herald', 'Führt Ihr den Befehl aus?', 'projecting'],
      ['taran', 'Nein.', 'steady'],
      ['guard', 'Dann machen wir es ohne Euch. Holt die Fackeln!', 'alert'],
    ] },
    { id: 'rev3-gate', lines: [
      ['orrin', 'Nelia? Taran steht vor dem Lager. Er will mit dir reden.', 'conversational'],
    ] },
    { id: 'rev3-wounded', lines: [
      ['orrin', 'Nelia ist verletzt! Da draußen!', 'alarmed'],
      ['taran', 'Wo?', 'alarmed'],
    ] },
    { id: 'rev3-orrin', lines: [
      ['taran', 'Ich muss mit Nelia sprechen.', 'steady'],
    ] },
    { id: 'rev3-late', lines: [
      ['taran', 'Ihr wart schneller als ich. Zwei Trupps sind mit mir gekommen.', 'steady'],
    ] },
    { id: 'rev3-march', lines: [
      ['taran', 'Drei Trupps ziehen nach Moorbrook. Mit Fackeln. Zwei sind mit mir gekommen.', 'steady'],
    ] },
    { id: 'rev3-battle', lines: [
      ['taran', 'Ich habe zwei Trupps mitgebracht. Wir müssen die Höfe schützen.', 'steady'],
    ] },
    { id: 'rev3-reasons', lines: [
      ['nelia', 'In Eisenhain hast du die Kornwagen aufgehalten. Warum hilfst du uns jetzt?', 'direct'],
      ['taran', 'Ich glaubte, Malvor würde den Hunger beenden, sobald er König ist. Jetzt soll ich die nächste Ernte verbrennen.', 'steady'],
      ['nelia', 'Dann hilf uns, sie zu retten.', 'direct'],
    ] },
    { id: 'rev3-fire', lines: [
      ['villager', 'Nelia! Unsere Höfe brennen!', 'urgent'],
    ] },
    { id: 'rev3-reinforcements', lines: [
      ['herald', 'Verstärkung für Moorbrook! Zu den Höfen!', 'projecting'],
    ] },
    { id: 'rev3-yard', lines: [
      ['nelia', 'Du hast meinen Vater zum Schloss gebracht. Wo genau finde ich ihn?', 'direct'],
      ['taran', 'Auf dem Holzplatz vor dem Schloss. Ich zeige dir den Weg. Und Malvors Kronenzacke liegt im Schloss.', 'steady'],
    ] },
    { id: 'rev3-departure-road', lines: [
      ['orrin', 'Weißt du noch, wie ich dich in Lindgrund zur Prinzessin gemacht habe?', 'gently'],
      ['nelia', 'Wie könnte ich das vergessen?', 'gently'],
      ['orrin', 'Hätte ich besser den Mund gehalten.', 'gently'],
      ['nelia', 'Komm. Jetzt bringen wir die Sache zu Ende.', 'gently'],
    ] },
    { id: 'rev3-invitation', lines: [
      ['elderErlenhof', 'Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.', 'measured'],
    ] },
    { id: 'rev3-shard', lines: [
      ['elderErlenhof', 'Ich habe noch einmal mit allen gesprochen.', 'measured'],
      ['nelia', 'Sie wissen, wer ich bin?', 'direct'],
      ['elderErlenhof', 'Ja. Und sie wollen, dass du die Zacke bekommst. Du, die Tochter des Holzfällers.', 'measured'],
      ['nelia', 'Danke. Dann holen wir auch die letzte. Malvor darf nicht König werden.', 'direct'],
    ] },
    { id: 'rev3-visitor', lines: [
      ['elderErlenhof', 'Nelia soll selbst kommen.', 'measured'],
    ] },
  ],
};
