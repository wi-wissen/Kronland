// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r1-4',
  scenes: [
    { id: 'maid-stays', lines: [
      ['maid', 'Ich bleibe bei Ilse. Hinter dem Wald haben sich Leute in einer Hütte versteckt. Findest du sie, Nelia?', 'worried, hushed'],
    ] },
    { id: 'coin', lines: [
      ['nelia', 'Da vorne glitzert ein Taler im Schnee! Vielleicht hat ihn jemand aus der Hütte verloren.', 'surprised, curious'],
    ] },
    { id: 'tracks', lines: [
      ['nelia', 'Gleich neben dem Taler sind Fußspuren. Die führen bestimmt zur Hütte.', 'quiet, hopeful'],
    ] },
    { id: 'hut', lines: [
      ['runaways', 'Nelia? Die Tochter vom Holzfäller aus Lindgrund! Wir dachten, du schuftest noch im Kornlager.', 'astonished'],
      ['nelia', 'Nicht mehr. Draußen im Schnee warten Hedda und Ilse – habt ihr Platz für drei?', 'direct, sincere'],
      ['runaways', 'Platz schon. Nur kein Holz mehr für den Ofen.', 'dry'],
    ] },
  ],
};
