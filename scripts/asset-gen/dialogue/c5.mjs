// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c5',
  scenes: [
    { id: 'v2-arrival', lines: [
      ['elder', 'Hoheit, unsere Speerträger stehen zu Euren Diensten. So wie damals bei Eurem Vater.', 'warm, dignified'],
      ['nelia', 'Orrin, die schicken ihre Söhne für mich in den Krieg. Ich muss es ihnen sagen.', 'direct, sincere'],
      ['orrin', 'Dann lass mich mitkommen. Ich hab damit angefangen.', 'easy, conversational'],
    ] },
    { id: 'v2-own-farms', lines: [
      ['villager', 'Ihr baut selbst was an? Und wir dachten, ihr wollt unseres. Hier, für den Anfang.', 'surprised, friendly'],
    ] },
    { id: 'v2-herald-1', lines: [
      ['herald', 'Leute von Morvale! Der Händler Orrin hat euch belogen. Nelias Vater ist ein Holzfäller aus Lindgrund!', 'projecting to the crowd'],
      ['elder', 'Nelia, bist du König Edrians Tochter?', 'warm, dignified'],
      ['nelia', 'Nein. Orrin wollte damit drei Menschen vor Malvors Eintreibern retten. Ich hätte euch längst die Wahrheit sagen sollen.', 'owning up, regretful'],
      ['elder', 'Dann hole ich unsere Leute zurück.', 'disappointed'],
    ] },
    { id: 'v2-herald-2', lines: [
      ['herald', 'Gebt die Zacke dem Statthalter! Wollt ihr etwa dem Händler trauen, der ihm das letzte Korn von Lindgrund verkauft hat?', 'projecting to the crowd'],
      ['nelia', 'Das warst du?', 'stunned'],
      ['orrin', 'Ja. Vor drei Wintern hab ich Malvor drei Wagen voll verkauft.', 'easy, conversational'],
      ['nelia', 'Deshalb mussten Vater und ich ins Kornlager.', 'hurt, quietly'],
      ['orrin', 'Ich bin zurückgekommen, um nach euch zu sehen. Das mit dem Karrenrad war gelogen.', 'ashamed'],
      ['nelia', 'Dann hilf mir jetzt, dass es den Leuten hier besser geht. Moorbrook braucht neue Dächer, Schilfheim einen Deich und Erlenhof Saatgut.', 'direct, sincere'],
    ] },
    { id: 'v2-moorbrook-supplied', lines: [
      ['villager', 'Holz und Lehm! Was schulden wir euch dafür?', 'relieved'],
      ['nelia', 'Nichts. Seht zu, dass ihr die Dächer vor dem nächsten Regen dicht bekommt.', 'direct, sincere'],
    ] },
    { id: 'v2-reedham-supplied', lines: [
      ['villager', 'Der Deich hält wieder. Ihr könnt auf Schilfheim zählen.', 'relieved'],
    ] },
    { id: 'v2-alderfarm-supplied', lines: [
      ['elder', 'Jetzt können wir alle Felder bestellen. Erlenhof steht euch bei, Nelia.', 'warm, dignified'],
    ] },
    { id: 'v2-short-of-money', lines: [
      ['orrin', 'Für das Saatgut fehlen uns Taler. Wenn wir ein Lager zum Markt ausbauen, können wir dort Stein verkaufen.', 'easy, conversational'],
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
    { id: 'v2-gate-talk-5', lines: [
      ['nelia', 'In Eisenhain hast du die Leute noch hungern lassen. Warum hilfst du uns jetzt?', 'direct, sincere'],
      ['taran', 'Ich dachte, wenn ich ihm die Zacke bringe, hat der Hunger ein Ende. Jetzt soll ich die nächste Ernte anzünden.', 'restrained, military'],
    ] },
    { id: 'v2-first-fire', lines: [
      ['villager', 'Nelia! Sie stecken unsere Höfe in Brand!', 'relieved'],
    ] },
    { id: 'v2-reinforce', lines: [
      ['herald', 'Verstärkung für Moorbrook! Zu den Höfen!', 'projecting to the crowd'],
    ] },
    { id: 'v2-ride-talk', lines: [
      ['nelia', 'Taran, wo genau auf der Insel ist mein Vater?', 'direct, sincere'],
      ['taran', 'Auf dem Holzplatz vor dem Schloss. Ich zeig dir den Weg.', 'restrained, military'],
    ] },
    { id: 'v2-elder-ready', lines: [
      ['elder', 'Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.', 'warm, dignified'],
    ] },
    { id: 'v2-elder-talk', lines: [
      ['elder', 'Als ich unsere Leute zurückgeholt hab, dachte ich, jetzt lässt du uns im Stich.', 'warm, dignified'],
      ['nelia', 'Ich weiß, wie das ist, wenn einem das Korn ausgeht.', 'direct, sincere'],
      ['elder', 'Deshalb vertrauen wir dir die Zacke an. Und der Händler? Bleibt er bei dir?', 'warm, dignified'],
      ['nelia', 'Ja. Er schuldet mir drei Wagen Korn.', 'dry, forgiving'],
    ] },
  ],
};
