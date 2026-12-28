// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c1',
  scenes: [
    { id: 'v2-arrival-1', lines: [
      ['narrator', 'Als vor fünf Jahren mitten im Juli plötzlich der Winter hereinbrach, stürzte König Edrian vom höchsten Turm seines Schlosses in den Tod. Seine Krone zerbrach in fünf Teile, die seither verschollen sind.', 'warm, measured storyteller'],
      ['narrator', 'Wer die Krone wieder zusammenfügt, soll nach altem Recht der neue König werden.', 'warm, measured storyteller'],
      ['narrator', 'Seitdem durchstreift Statthalter Malvor mit den verbliebenen königlichen Truppen das Land auf der Suche nach der Krone.', 'warm, measured storyteller'],
    ] },
    { id: 'v2-arrival-2', lines: [
      ['nelia', 'Hallo? Ist denn hier noch jemand?', 'calling into the empty village'],
      ['orrin', 'Hier drüben! Auf dem Dorfplatz!', 'calling back from a distance'],
    ] },
    { id: 'v2-meet-orrin-1', lines: [
      ['orrin', 'Endlich Kundschaft! Darf ich Euch ein Band zeigen? Oder braucht Ihr Knöpfe?', 'delighted, selling'],
      ['nelia', 'Ihr wollt hier was verkaufen? In Lindgrund ist schon lange kein Markt mehr.', 'puzzled'],
      ['orrin', 'Ich wär ja längst weitergezogen, aber mir ist ein Rad am Karren gebrochen.', 'making an excuse'],
      ['nelia', 'Ihr seid doch Händler. Könnt Ihr mir sagen, was mein Schatz wert ist?', 'direct, sincere'],
      ['orrin', 'Ein Schatz? Darf ich ihn sehen?', 'intrigued'],
      ['nelia', 'Ich muss ihn erst finden. Vater hat ihn unter der alten Linde versteckt, damit ich hier neu anfangen kann.', 'confiding'],
      ['orrin', 'Ich bin Orrin. Wenn Ihr wollt, helf ich Euch suchen.', 'easy, conversational'],
    ] },
    { id: 'v2-meet-orrin-2', lines: [
      ['narrator', 'In Malvors Kornlager bekam Nelia kaum noch zu essen. Bevor die Soldaten ihren Vater, einen Holzfäller, nach Norden brachten, half er ihr zu fliehen.', 'warm, measured storyteller'],
      ['narrator', 'Drei Geflohene aus den Steinbrüchen warteten im Wald. Nelia hatte versprochen, sie zu rufen, sobald der Weg ins Dorf frei war.', 'warm, measured storyteller'],
    ] },
    { id: 'v2-prong', lines: [
      ['nelia', 'Was meint Ihr, reicht das für einen Neuanfang?', 'hopeful'],
      ['orrin', 'Mädchen, wisst Ihr überhaupt, was Ihr da gefunden habt?', 'incredulous'],
      ['nelia', 'Gold, hoffe ich.', 'uncertain'],
      ['orrin', 'Eine der fünf Zacken der Königskrone! Dafür würde Euch Malvor eine ganze Stadt kaufen.', 'amazed'],
      ['nelia', 'Malvor wird von mir überhaupt nichts bekommen.', 'firm, suddenly cold'],
      ['nelia', 'Ihr könnt runterkommen! Der Weg ist frei!', 'calling to the woods'],
      ['villager', 'Und, Nelia? Hast du ein Dach für uns gefunden?', 'hopeful'],
      ['nelia', 'Das müssen wir selber bauen. Helft ihr mir, die Balken aus den Trümmern zu holen?', 'direct, sincere'],
    ] },
    { id: 'v3-beams', lines: [
      ['nelia', 'Mein Vater ist mit den anderen Holzfällern im Norden. Wisst ihr, wohin sie ihn gebracht haben?', 'direct, sincere'],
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
