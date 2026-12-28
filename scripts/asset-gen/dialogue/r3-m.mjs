// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r3-m',
  scenes: [
    { id: 'families', lines: [
      ['elder', 'Die ersten Familien sind zurück. Wir brauchen zwei Häuser, zwei Höfe und ein Dorfzentrum.', 'warm, dignified'],
    ] },
    { id: 'piles', lines: [
      ['elder', 'Wenn das Holz und der Lehm knapp werden, schick die Leibeigenen zu den Haufen neben der Burg.', 'warm, practical'],
    ] },
    { id: 'lindgrund', lines: [
      ['elder', 'Lindgrund steht wieder. Das hätte ich nicht mehr zu sehen geglaubt.', 'moved, quiet'],
    ] },
    { id: 'market', lines: [
      ['orrin', 'Morgen ist Markt in Beaucroix. Soll ich dich mitnehmen?', 'easy, conversational'],
      ['nelia', 'Ja, bitte. Vielleicht weiß dort jemand, wo mein Vater ist.', 'hopeful, sincere'],
    ] },
  ],
};
