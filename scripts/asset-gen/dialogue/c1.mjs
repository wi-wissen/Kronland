// Direction for dialogue.mjs. Only v6-* scenes need new recordings for the revised opening.
export default {
  mission: 'c1',
  scenes: [
    { id: 'v2-arrival-2', lines: [
      ['nelia', 'Hallo? Ist denn hier noch jemand?', 'calling into the empty village'],
      ['orrin', 'Hier drüben! Auf dem Dorfplatz!', 'calling back from a distance'],
    ] },
    { id: 'greeting', lines: [
      ['orrin', 'Endlich Kundschaft! Darf ich Euch ein Band zeigen? Oder braucht Ihr Knöpfe?', 'delighted, selling'],
    ] },
    { id: 'v6-market', lines: [
      ['nelia', 'Ihr wollt hier was verkaufen? In Lindgrund ist schon lange kein Markt mehr. Wir sind vor Jahren alle geflohen.', 'puzzled'],
      ['orrin', 'Aber Ihr seid ja hier?', 'curious'],
      ['nelia', 'Ja, jetzt wieder. Mein Vater hat mir geholfen, aus einem von Malvors Kornarbeitslagern zu fliehen.', 'matter-of-fact'],
      ['orrin', 'Davon hab ich gehört. Grausig, wie’s da zugeht. Und ich beklag mich, weil ich hier mit einem kaputten Rad festsitze.', 'sympathetic, then self-deprecating'],
      ['nelia', 'Kauft Ihr denn auch was an, Herr …?', 'fishing for his name'],
      ['orrin', 'Orrin. Kommt drauf an. Was habt Ihr denn, Frau …?', 'returning the question'],
      ['nelia', 'Nelia. Und was ich hab, weiß ich selber noch nicht. Vater hat mir unter der alten Linde einen Schatz vergraben. Damit ich neu anfangen kann.', 'hopeful, slightly unsure'],
      ['orrin', 'Wenn Ihr wollt, helf ich Euch suchen.', 'warm, helpful'],
    ] },
    { id: 'find', lines: [
      ['nelia', 'Was meint Ihr, reicht das für einen Neuanfang?', 'hopeful'],
      ['orrin', 'Mädchen, wisst Ihr überhaupt, was Ihr da gefunden habt?', 'incredulous'],
      ['nelia', 'Gold, hoffe ich.', 'uncertain'],
    ] },
    { id: 'v6-crown', lines: [
      ['orrin', 'Eine der fünf Zacken der Königskrone!', 'astonished'],
      ['nelia', 'Wie kommt denn mein Vater an ein Stück von der Königskrone?', 'bewildered'],
      ['orrin', 'König Edrian ist doch vom höchsten Schlossturm in den Tod gestürzt. Dabei ist seine Krone zerbrochen.', 'explaining'],
      ['nelia', 'Damals, als es mitten im Juli begonnen hat zu schneien und seitdem nicht mehr aufgehört hat.', 'remembering'],
      ['orrin', 'Ja, vor fünf Wintern. Wo Euer Vater die Zacke gefunden hat, müsst Ihr ihn selbst fragen.', 'gentle'],
      ['nelia', 'Das würd ich ja gern. Malvors Leute haben ihn mit den anderen Holzfällern nach Norden gebracht.', 'worried'],
    ] },
    { id: 'v6-buyer', lines: [
      ['orrin', 'Wollt Ihr ihn suchen?', 'concerned'],
      ['nelia', 'Ja. Aber für die Reise brauch ich Geld. Kauft Ihr mir die Zacke ab?', 'hopeful'],
      ['orrin', 'Ich kann sie Euch nicht bezahlen. Und vor dem, der’s könnte, seid Ihr gerade erst geflohen.', 'gently, reluctant to name him'],
      ['nelia', 'Der Statthalter? Was will der denn mit einer kaputten Krone?', 'perplexed'],
      ['orrin', 'König werden. Wer die fünf Zacken zusammenfügt, dem gehört nach altem Recht der Thron. Deshalb suchen seine Soldaten überall danach.', 'plainly'],
      ['nelia', 'Dann sollen sie weitersuchen. Malvor hat uns im Kornlager hungern lassen. Dem geb ich gar nichts.', 'quiet, determined'],
    ] },
    { id: 'v6-shelter', lines: [
      ['villager', 'Hallo? Ist jemand in der Burg?', 'calling out'],
      ['nelia', 'Hier drüben! An der Linde!', 'calling back'],
      ['villager', 'Habt ihr noch ein Dach für uns? Wir sind zu dritt.', 'asking for shelter'],
      ['nelia', 'Platz haben wir genug. Nur das Dach müssen wir selber bauen. Helft ihr mir, die Balken aus den Trümmern zu holen?', 'welcoming, practical'],
    ] },
    { id: 'v6-woodcutters', lines: [
      ['villager', 'Wenn die Häuser stehen, können wir dann unsere Familien aus dem Wald holen?', 'hopeful'],
      ['nelia', 'Aus dem Wald? Warum habt ihr sie denn nicht gleich mitgebracht?', 'concerned'],
      ['villager', 'Wir sind aus dem Steinbruch im Norden geflohen. Wir wollten erst sehen, ob hier Eintreiber sind.', 'cautiously confiding'],
      ['nelia', 'Nach Norden haben sie auch die Holzfäller aus dem Kornlager gebracht. Habt ihr die unterwegs gesehen?', 'anxious for news'],
    ] },
    { id: 'beaucroix', lines: [
      ['villager', 'Bis Beaucroix waren wir zusammen. Von da sind die Holzfäller mit den Fuhrleuten weiter.', 'relieved'],
      ['orrin', 'Ich kenne die Fuhrleute vom Markt in Beaucroix. Sobald das Dorf steht, gehen wir zusammen hin.', 'easy, conversational'],
      ['villager', 'Und wenn die Eintreiber kommen, während ihr weg seid? Die bringen uns zurück in den Steinbruch.', 'quietly, worried'],
      ['nelia', 'Wir gehen erst, wenn ihr hier sicher seid. Versprochen.', 'reassuring'],
    ] },
    { id: 'v2-collectors-come', lines: [
      ['collector', 'Wir suchen drei Ausreißer aus dem Steinbruch. Die arbeiten doch hier für dich, oder?', 'commanding'],
      ['nelia', 'Das stimmt. Und hier bleiben sie.', 'standing her ground'],
      ['collector', 'Wer bist du denn, dass du dem Statthalter seine Leute wegnimmst?', 'commanding'],
      ['orrin', 'Ihr sprecht mit König Edrians Tochter.', 'interrupting, bluffing'],
      ['collector', 'Das soll ich dir glauben, Händler?', 'skeptical'],
      ['orrin', 'Nelia, zeigt ihm die Zacke. Und Ihr fragt besser erst Malvor, ob Ihr Euch mit der Prinzessin anlegen sollt.', 'confident bluff'],
      ['collector', 'Ich bring ihm lieber gleich die Zacke mit. Und die drei da auch. Vorwärts!', 'threatening, then shouting'],
    ] },
    { id: 'v2-driven-off', lines: [
      ['nelia', 'Orrin, Ihr müsst den Leuten sagen, dass ich keine Prinzessin bin.', 'direct, sincere'],
      ['orrin', 'Ich wollte doch nur, dass der Kerl umkehrt!', 'defensive'],
      ['villager', 'Hoheit? Können wir jetzt unsere Familien nachholen?', 'tentatively'],
      ['nelia', 'Ja. Holt sie her.', 'direct, sincere'],
      ['orrin', 'Soll ich’s ihnen jetzt sagen?', 'quietly, checking'],
      ['nelia', 'Wartet, bis die Familien hier sind. Sonst trauen die sich nie aus dem Wald.', 'softly, reconsidering'],
    ] },
    { id: 'v2-elder-talk', lines: [
      ['orrin', 'Nelia will Lindgrund wieder aufbauen. Könnt Ihr ihr helfen?', 'easy, conversational'],
      ['elderNeighbor', 'Ihr Vater hat mir damals das Dach gemacht. Was braucht sie?', 'warm, dignified'],
      ['orrin', 'Holz und ein paar kräftige Leute.', 'easy, conversational'],
      ['elderNeighbor', 'Dann schick ich euch drei Leute und die Balken aus der Scheune.', 'warm, dignified'],
    ] },
    { id: 'v5-wrong-hero', lines: [
      ['elderNeighbor', 'Schick mir den Händler, Kind. Der redet für zwei.', 'dignified, dry'],
    ] },
  ],
};
