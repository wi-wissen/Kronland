// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r1-2',
  scenes: [
    { id: 'maids-coins', lines: [
      ['maid', 'Nimm meine Taler, Nelia. Der Wind verweht deine Spuren, aber die Taler sehen wir auch bei Mondlicht.', 'low voice, caring'],
    ] },
    { id: 'slope', lines: [
      ['nelia', 'Oben am Hang kann ich auf die beiden warten. Ich muss im Zickzack zwischen den Bäumen durch.', 'quiet, planning the way'],
    ] },
    { id: 'hint-top', lines: [
      ['nelia', 'Oben bin ich – aber das Programm wollte noch weiter. Wie oft genau?', 'thinking aloud, patient'],
    ] },
    { id: 'hint-stuck', lines: [
      ['nelia', 'Hier komme ich nicht weiter. Schritt, links drehen, Schritt, rechts drehen – wie oft?', 'thinking aloud, patient'],
    ] },
    { id: 'hint-ring', lines: [
      ['nelia', 'Das Rechteck ist noch nicht zu. Jede Seite: Schritt, Taler, Schritt, Taler – dann links drehen.', 'thinking aloud, patient'],
    ] },
    { id: 'found', lines: [
      ['hedda', 'Da glänzt es! Nelia, wir sind da – ohne deine Taler hätten wir dich nie gefunden.', 'relieved, out of breath'],
      ['ilse', 'Und der Aufseher schnarcht noch. Bis er etwas merkt, sind wir über alle Berge.', 'amused, hushed'],
    ] },
  ],
};
