// Direction for the spoken dialogue of mission 3, see dialogue.mjs.
export default {
  mission: 'c3',
  scenes: [
    { id: 'arrival', lines: [
      ['malvor', 'Wie viel Holz liegt noch am Werk?', 'calm, businesslike'],
      ['guard', 'Für drei Tage, Herr. Der eine aus Lindgrund hackt neuerdings so langsam.', 'dutiful, uneasy'],
      ['malvor', 'Dann nehme ich ihn mit an den Thronsee. Da kann ich ihm zusehen.', 'calm, faintly amused'],
      ['nelia', 'Das ist er. Orrin, die reden von meinem Vater.', 'whispers, shaken'],
      ['orrin', 'Und Malvor hat eine Zacke um den Hals. An einer Kette, wie ein Preisochse.', 'whispers, wry'],
      ['nelia', 'Bis wir da durch sind, ist er weg. Aber sein Werk können wir ihm kaputt machen.', 'low, determined'],
      ['orrin', 'Durch das Tor? Bitte nicht. Da ist noch der Fluss, zugefroren, durch die Schlucht. Schau mit deinem Weitblick nach, wer da steht.', 'low, pleading, then practical'],
      ['orrin', 'Und wenn das Werk kaputt ist, taut der See. Dann rennen wir.', 'low, uneasy'],
    ] },
    { id: 'scouting', lines: [
      ['orrin', 'Nur zwei Trupps am Ausgang der Schlucht. Für 350 Taler wechselt einer davon die Seiten – glaub mir.', 'low, sly'],
      ['nelia', 'Ein Turm und fünf Trupps. Die Schlucht war eigentlich ganz schön.', 'low, dry'],
      ['nelia', 'Da sitzen Leute hinter einem Zaun. Wenn wir die Wachen verjagen, kommen die bestimmt mit.', 'low, urgent'],
      ['villager', 'Du bist die Tochter! Er hat gesagt, die holt mich ab. Wir haben ihm natürlich kein Wort geglaubt.', 'overjoyed'],
      ['nelia', 'Wie geht es ihm?', 'anxious, soft'],
      ['villager', 'Er hat uns gezeigt, wie man Holz stapelt. Oben trocken, unten klatschnass. Das Werk hat tagelang gehustet!', 'gleeful, proud'],
      ['orrin', 'Zwei Trupps Speerträger mehr. Die können wir am Wetterwerk gut gebrauchen.', 'pleased, practical'],
      ['nelia', 'Da, mitten im See. Hörst du, wie das brummt? Und das Eis geht bis hin.', 'awed, hushed'],
      ['guard', 'Alarm! Eindringlinge am Werk! Wache vom Tor, zum See!', 'shouting the alarm'],
    ] },
    { id: 'thaw', lines: [
      ['nelia', 'Es ist still. Hörst du? Das Brummen ist weg … und das Eis knackt.', 'hushed, amazed'],
      ['orrin', 'Runter vom See! In einer Minute ist das hier Wasser!', 'shouting, urgent'],
      ['guard', 'Das Werk brennt! Fangt sie am Ufer ab, bevor sie entkommen!', 'shouting orders'],
      ['orrin', 'Das Eis wird grau! Lauf, Nelia!', 'shouting, frightened'],
      ['nelia', 'Es tropft.', 'whispers, wondering'],
      ['orrin', 'Was?', 'confused'],
      ['nelia', 'Von den Bäumen. Hör mal. Es tropft.', 'soft, moved, smiling'],
      ['orrin', 'Türme, Röhren, Zahlen … Damit kann man so ein Ding nachbauen! Das ist mehr wert als mein ganzer Karren.', 'excited, leafing through papers'],
      ['nelia', 'Dein Karren hat drei Räder. Steck’s ein.', 'amused'],
    ] },
  ],
};
