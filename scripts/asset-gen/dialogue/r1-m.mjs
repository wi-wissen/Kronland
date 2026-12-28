// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r1-m',
  scenes: [
    { id: 'way-home', lines: [
      ['nelia', 'Vater hat mir zu Hause etwas hinterlegt. Wenn ich nur wüsste, wo der alte Weg nach Lindgrund ist.', 'thoughtful, a little lost'],
    ] },
    { id: 'clearing', lines: [
      ['nelia', 'Die Lichtung! Aber dahinten gabelt sich das Dickicht – und Sackgassen gibt es sicher auch.', 'relieved, then wary'],
    ] },
    { id: 'right-hand', lines: [
      ['nelia', 'Ich versuch’s mal rechts herum und bleibe immer dicht an den Bäumen.', 'quiet, determined'],
    ] },
    { id: 'village', lines: [
      ['nelia', 'Hallo? Ist denn hier noch jemand?', 'calling out, unsure'],
      ['stranger', 'Hier drüben! Auf dem Dorfplatz!', 'calling from a distance, cheerful'],
    ] },
  ],
};
