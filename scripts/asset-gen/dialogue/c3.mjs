// Dialogue revision 3. Use a fresh take for each scene, including the alternative paths.
export default {
  mission: 'c3',
  scenes: [
    { id: 'rev3-gate-road', lines: [
      ['malvor', 'Warum steht das Wetterwerk still?', 'controlled'],
      ['guard', 'Der Holzfäller aus Lindgrund hat das Feuer gelöscht. Hauptmann Taran ist mit ihm eben zum Thronsee aufgebrochen.', 'alert'],
      ['malvor', 'Heizt den Ofen wieder an! Ohne das Werk endet der Winter. Dann brauchen die Dörfer bald mein Korn nicht mehr.', 'controlled'],
      ['orrin', 'Hast du das gehört? Der Winter kommt von diesem Werk!', 'conversational'],
      ['nelia', 'Vater muss davon gewusst haben. Deshalb hat er das Feuer gelöscht.', 'direct'],
      ['orrin', 'Vielleicht holen wir den Transport noch ein.', 'conversational'],
      ['nelia', 'Dann läuft das Werk wieder, bevor wir zurück sind.', 'direct'],
      ['orrin', 'Wenn wir jetzt bleiben, erreichen wir den Transport nicht mehr.', 'conversational'],
      ['nelia', 'Ich weiß. Aber wenn wir jetzt gehen, war alles umsonst, was er getan hat.', 'direct'],
    ] },
    { id: 'rev3-gorge', lines: [
      ['orrin', 'Zwei Trupps. Für dreihundertfünfzig Taler kämpft einer vielleicht auf unserer Seite.', 'conversational'],
    ] },
    { id: 'rev3-gate', lines: [
      ['nelia', 'Ein Turm und fünf Trupps. Frontal kommen wir da kaum durch.', 'quietly'],
    ] },
    { id: 'rev3-prison', lines: [
      ['nelia', 'Dort halten sie Arbeiter fest. Vielleicht kennt jemand Vater.', 'direct'],
    ] },
    { id: 'rev3-freed', lines: [
      ['nelia', 'Habt ihr hier einen Holzfäller aus Lindgrund gesehen?', 'direct'],
      ['villager', 'Ja. Bist du Nelia? Er hat uns von dir erzählt.', 'plainly'],
      ['nelia', 'Wie geht es ihm?', 'direct'],
      ['villager', 'Er wollte, dass wir dir sagen, es geht ihm gut.', 'plainly'],
      ['nelia', 'Und wirklich?', 'direct'],
      ['villager', 'Wir mussten ihn auf dem Weg zum Tor stützen.', 'plainly'],
    ] },
    { id: 'rev3-valley', lines: [
      ['nelia', 'Hörst du das Brummen? Von der Insel.', 'direct'],
    ] },
    { id: 'rev3-alarm', lines: [
      ['guard', 'Eindringlinge am Werk! Wache vom Tor, zum See!', 'alarmed'],
    ] },
    { id: 'rev3-works', lines: [
      ['nelia', 'Das Eis knackt!', 'direct'],
      ['orrin', 'Das Werk hält den See gefroren! Runter vom Eis!', 'conversational'],
    ] },
    { id: 'rev3-reinforcements', lines: [
      ['guard', 'Das Werk brennt! Fangt sie am Ufer ab!', 'alert'],
    ] },
    { id: 'rev3-warning', lines: [
      ['orrin', 'Beeilt euch! Das Eis bricht!', 'urgent'],
    ] },
    { id: 'rev3-thaw', lines: [
      ['nelia', 'Es tropft.', 'direct'],
      ['orrin', 'Was?', 'conversational'],
      ['nelia', 'Von den Bäumen. Hör mal.', 'direct'],
    ] },
    { id: 'rev3-plans', lines: [
      ['orrin', 'Hrimgars Baupläne. Sieh mal, hier ist eine kleinere Anlage eingezeichnet. Nur für Seen und Flüsse.', 'conversational'],
      ['nelia', 'Heb sie auf. Wenn Vater auf der Schlossinsel ist, brauchen wir vielleicht einen Weg übers Wasser.', 'direct'],
    ] },
  ],
};
