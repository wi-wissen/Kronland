// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c5',
  scenes: [
    { id: 'v3-arrival', lines: [
      ['elderErlenhof', 'Hoheit, die Männer warten draußen. Sie wollen Euch die Treue schwören, wie damals Eurem Vater.', 'warm, formal'],
      ['nelia', 'Dann muss ich vorher etwas richtigstellen. Mein Vater ist Holzfäller in Lindgrund. Ich bin nicht die Tochter des Königs.', 'nervous but determined'],
      ['elderErlenhof', 'Nelia, ich bin von Haus zu Haus gegangen. Ich hab den Leuten mein Wort gegeben, dass du es bist.', 'hurt, struggling to take it in'],
      ['nelia', 'Ich weiß.', 'quiet, ashamed'],
      ['elderErlenhof', 'Warum hast du mich denn nicht aufgehalten?', 'hurt, not angry'],
      ['nelia', 'Weil Malvor meinen Vater gefangen hält. Und weil ich dachte, für eine Prinzessin ziehen sie los. Für meinen Vater nicht.', 'trying to explain'],
      ['elderErlenhof', 'Dann komm mit raus.', 'firm, encouraging'],
      ['nelia', 'Was soll ich ihnen denn sagen?', 'anxious'],
      ['elderErlenhof', 'Genau das, was du mir gerade gesagt hast.', 'gently, insisting'],
    ] },
    { id: 'v2-own-farms', lines: [
      ['villager', 'Ihr baut selbst was an? Und wir dachten, ihr wollt unseres. Hier, für den Anfang.', 'surprised, friendly'],
    ] },
    { id: 'v3-herald-1', lines: [
      ['narrator', 'Nelia erzählte den Männern, wie sie in Lindgrund zur Prinzessin geworden war. An diesem Tag schwor ihr keiner von ihnen die Treue. Einer nach dem anderen ging nach Hause.', 'warm, measured storyteller'],
    ] },
    { id: 'v3-herald-2', lines: [
      ['herald', 'Leute von Erlenhof! Gebt dem Statthalter die Zacke und er liefert euch Saatkorn. Orrin hier kennt sich mit solchen Geschäften aus.', 'projecting to the crowd'],
      ['nelia', 'Was hat Orrin damit zu tun?', 'direct, sincere'],
      ['herald', 'Er hat uns vor drei Wintern das letzte Korn von Lindgrund verkauft.', 'projecting to the crowd'],
      ['nelia', 'Orrin, stimmt das?', 'in disbelief'],
      ['orrin', 'Ja. Alle drei Wagen.', 'reluctant, subdued'],
      ['nelia', 'Wir hatten nichts mehr zu essen. Vater und ich mussten ins Kornlager.', 'quietly, hurt'],
      ['orrin', 'Ich weiß. Ich bin nach Lindgrund zurückgefahren, um euch zu suchen.', 'quiet, ashamed'],
      ['nelia', 'Deshalb warst du in Lindgrund? Und das kaputte Rad?', 'putting it together'],
      ['orrin', 'Mit dem Rad war alles in Ordnung. Ich hab mich geschämt, Nelia.', 'quiet, ashamed'],
    ] },
    { id: 'v4-after-the-herald', lines: [
      ['nelia', 'Wenn der Herold heute nicht gekommen wär, hättest du’s mir je erzählt?', 'hurt, asking quietly'],
      ['orrin', 'Ich hab’s mir jeden Morgen vorgenommen.', 'ashamed, after a pause'],
      ['nelia', 'Lass mich bitte eine Weile allein, Orrin.', 'hurt, holding back tears'],
    ] },
    { id: 'v2-moorbrook-supplied', lines: [
      ['villager', 'Holz und Lehm! Was schulden wir euch dafür?', 'relieved'],
      ['nelia', 'Nichts. Seht zu, dass ihr die Dächer vor dem nächsten Regen dicht bekommt.', 'direct, sincere'],
    ] },
    { id: 'v2-reedham-supplied', lines: [
      ['villager', 'Der Deich hält wieder. Ihr könnt auf Schilfheim zählen.', 'relieved'],
    ] },
    { id: 'v2-alderfarm-supplied', lines: [
      ['elderErlenhof', 'Jetzt können wir alle Felder bestellen. Erlenhof steht euch bei, Nelia.', 'warm, dignified'],
    ] },
    { id: 'v2-the-order-1', lines: [
      ['herald', 'Hauptmann Taran! Die Dörfer nehmen Nelias Hilfe an. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.', 'projecting to the crowd'],
    ] },
    { id: 'v2-the-order-2', lines: [
      ['herald', 'Hauptmann Taran! Die Dörfer geben die Zacke nicht heraus. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.', 'projecting to the crowd'],
    ] },
    { id: 'v2-the-order-3', lines: [
      ['taran', 'Wovon sollen die Leute dann leben?', 'restrained, military'],
      ['herald', 'Von Malvors Korn. Sobald sie ihm die Zacke bringen.', 'projecting to the crowd'],
      ['taran', 'Als bei uns der Speicher leer war, war meine Schwester sieben. Sie ist nicht acht geworden.', 'low, restrained grief'],
      ['herald', 'Führt Ihr den Befehl aus, Hauptmann?', 'projecting to the crowd'],
      ['taran', 'Nein.', 'flat, final'],
      ['guard', 'Dann machen wir’s ohne ihn. Holt die Fackeln!', 'shouting an order'],
    ] },
    { id: 'v2-at-the-gate', lines: [
      ['orrin', 'Nelia? Vor dem Lager steht Taran. Er will mit dir reden.', 'easy, conversational'],
    ] },
    { id: 'v2-gate-talk-1', lines: [
      ['orrin', 'Nelia liegt verletzt da draußen!', 'alarmed'],
      ['taran', 'Wo?', 'sharp'],
    ] },
    { id: 'v2-gate-talk-2', lines: [
      ['taran', 'Ich warte auf Nelia.', 'flat'],
    ] },
    { id: 'v2-gate-talk-3', lines: [
      ['taran', 'Ihr wart schneller als ich. Gut. Zwei Trupps sind mit mir gekommen.', 'flat, slightly impressed'],
    ] },
    { id: 'v2-gate-talk-4', lines: [
      ['taran', 'Drei Trupps sind nach Moorbrook unterwegs. Mit Fackeln. Zwei sind mit mir gekommen.', 'flat, urgent'],
    ] },
    { id: 'v4-gate-talk-late', lines: [
      ['taran', 'Ich hab zwei Trupps mitgebracht. Wir müssen die Höfe von Moorbrook schützen.', 'urgent, ready to help'],
    ] },
    { id: 'v2-gate-talk-5', lines: [
      ['nelia', 'In Eisenhain hast du die Leute noch hungern lassen. Warum hilfst du uns jetzt?', 'direct, sincere'],
      ['taran', 'Ich dachte, wenn ich ihm die Zacke bringe, hat der Hunger ein Ende. Jetzt soll ich die nächste Ernte anzünden.', 'restrained, military'],
    ] },
    { id: 'v2-first-fire', lines: [
      ['villager', 'Nelia! Sie stecken unsere Höfe in Brand!', 'terrified, shouting for help'],
    ] },
    { id: 'v2-reinforce', lines: [
      ['herald', 'Verstärkung für Moorbrook! Zu den Höfen!', 'projecting to the crowd'],
    ] },
    { id: 'v4-ride-talk', lines: [
      ['nelia', 'Taran, der Holzfäller aus Lindgrund ist mein Vater. Wo genau finde ich ihn?', 'quietly, asking for directions'],
      ['taran', 'Auf dem Holzplatz vor dem Schloss. Ich zeig dir den Weg.', 'restrained, military'],
    ] },
    { id: 'v4-leaving-morvale', lines: [
      ['orrin', 'Nelia? Wenn ihr zum Thronsee aufbrecht, bleib ich wohl besser hier.', 'tentative, expecting rejection'],
      ['nelia', 'Willst du meinem Vater aus dem Weg gehen?', 'wary'],
      ['orrin', 'Nein. Ich dachte, du willst mich nicht mehr dabeihaben.', 'quietly, vulnerable'],
      ['nelia', 'Ich bin immer noch wütend auf dich, Orrin. Aber ich möchte, dass du mitkommst.', 'still hurt, softening'],
    ] },
    { id: 'v2-elder-ready', lines: [
      ['elderErlenhof', 'Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.', 'warm, dignified'],
    ] },
    { id: 'v3-elder-talk', lines: [
      ['elderErlenhof', 'Ich bin noch mal von Haus zu Haus gegangen, Nelia.', 'warmly'],
      ['nelia', 'Du hast doch hoffentlich nicht wieder für mich gebürgt?', 'worried'],
      ['elderErlenhof', 'Nein. Ich hab sie nur gefragt, wem wir die Zacke geben sollen.', 'quiet, resolute'],
      ['nelia', 'Und?', 'direct, sincere'],
      ['elderErlenhof', 'Der Tochter vom Holzfäller. Hier, nimm sie.', 'affectionate'],
    ] },
    { id: 'v5-wrong-hero', lines: [
      ['elderErlenhof', 'Nelia soll selbst kommen.', 'dignified, firm'],
    ] },
  ],
};
