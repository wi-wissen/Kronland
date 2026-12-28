// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c3',
  scenes: [
    { id: 'v2-arrival', lines: [
      ['malvor', 'Wie viel Holz liegt noch am Werk?', 'calm, businesslike'],
      ['guard', 'Für drei Tage, Herr. Der eine aus Lindgrund hackt neuerdings so langsam.', 'dutiful, uneasy'],
      ['malvor', 'Dann nehme ich ihn mit an den Thronsee. Da kann ich ihm zusehen.', 'calm, faintly amused'],
      ['nelia', 'Das ist er. Orrin, die reden von meinem Vater.', 'whispers, shaken'],
      ['orrin', 'Siehst du die goldene Kette? Malvor hat selbst schon eine Zacke.', 'easy, conversational'],
      ['nelia', 'Fünf Jahre lang haben wir geglaubt, mit dem König sei der Sommer gestorben. Dabei reicht es, wenn wir diese Maschine abstellen.', 'quiet disbelief'],
      ['orrin', 'Dann lass uns einen Weg ins Tal suchen. Mit deinem Weitblick kannst du bis in die Schlucht sehen.', 'easy, conversational'],
    ] },
    { id: 'v2-gorge-seen', lines: [
      ['orrin', 'Nur zwei Trupps am Ausgang der Schlucht. Für 350 Taler wechselt einer davon die Seiten – glaub mir.', 'low, sly'],
    ] },
    { id: 'v2-gate-seen', lines: [
      ['nelia', 'Ein Turm und fünf Trupps am Tor. Da kommen wir nur mit schweren Verlusten durch.', 'direct, sincere'],
    ] },
    { id: 'v2-prison-seen', lines: [
      ['nelia', 'Da sitzen Leute hinter einem Zaun. Wenn wir die Wachen verjagen, kommen die bestimmt mit.', 'low, urgent'],
    ] },
    { id: 'v2-freed', lines: [
      ['villager', 'Du musst Nelia sein. Dein Vater hat uns erzählt, dass du entkommen bist.', 'relieved'],
      ['nelia', 'Hat er die ganze Zeit für Malvor Holz gehackt?', 'direct, sincere'],
      ['villager', 'Ja. Aber er hat uns gezeigt, wie wir nasses Holz unter das trockene mischen. Manchmal ging das Feuer sogar aus.', 'relieved'],
      ['orrin', 'Zwei Trupps Speerträger mehr. Die können wir am Wetterwerk gut gebrauchen.', 'pleased, practical'],
    ] },
    { id: 'v2-valley-seen', lines: [
      ['nelia', 'Da, mitten im See. Hörst du, wie das brummt? Und das Eis geht bis hin.', 'awed, hushed'],
    ] },
    { id: 'v2-alarm', lines: [
      ['guard', 'Alarm! Eindringlinge am Werk! Wache vom Tor, zum See!', 'shouting the alarm'],
    ] },
    { id: 'v2-works-down', lines: [
      ['nelia', 'Es ist still. Hörst du? Das Brummen ist weg … und das Eis knackt.', 'hushed, amazed'],
      ['orrin', 'Runter vom See! In einer Minute ist das hier Wasser!', 'shouting, urgent'],
    ] },
    { id: 'v2-cut-off', lines: [
      ['guard', 'Das Werk brennt! Fangt sie am Ufer ab, bevor sie entkommen!', 'shouting orders'],
    ] },
    { id: 'v2-thaw-soon', lines: [
      ['orrin', 'Das Eis bricht! Beeilt euch!', 'urgent, shouting'],
    ] },
    { id: 'v2-thaw', lines: [
      ['nelia', 'Es tropft.', 'whispers, wondering'],
      ['orrin', 'Was?', 'confused'],
      ['nelia', 'Von den Bäumen. Hör mal. Es tropft.', 'soft, moved, smiling'],
    ] },
    { id: 'v2-plans', lines: [
      ['orrin', 'Nelia, das sind Hrimgars Baupläne! Damit könnten wir selbst den Winter rufen.', 'easy, conversational'],
      ['nelia', 'Dann kommen wir übers Eis bis zu Malvors Schloss.', 'direct, sincere'],
    ] },
  ],
};
