// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r2-1',
  scenes: [
    { id: 'purse', lines: [
      ['orrin', 'Könnt Ihr mir helfen? Mein Beutel hat ein Loch. Ich hab die halbe Tageskasse auf der Straße verloren.', 'embarrassed, charming'],
      ['nelia', 'Dann seh ich hinter der Ruine nach. Wisst Ihr, wie ich an den Balken vorbeikomme?', 'friendly, direct'],
      ['orrin', 'Ja, der Umweg ist jedes Mal derselbe. Ich hab ihn Euch aufgeschrieben.', 'easy, conversational'],
    ] },
    { id: 'thorns', lines: [
      ['orrin', 'Vorsicht, da vorn wachsen Dornen! Geht diesmal rechts um die Balken herum.', 'quick warning'],
    ] },
    { id: 'hint-swap', lines: [
      ['nelia', 'Hier komme ich nicht weiter. In der Funktion links und rechts tauschen – dann gilt es für alle drei Aufrufe.', 'thinking aloud, patient'],
    ] },
    { id: 'functions', lines: [
      ['orrin', 'Eine Stelle geändert, und alle drei Schlenker stimmen wieder. Dafür sind Funktionen da.', 'impressed'],
    ] },
    { id: 'coins', lines: [
      ['orrin', 'Da vorn liegen sie, links und rechts vom Weg, bis zum Waldrand. Von dort bin ich gekommen.', 'easy, conversational'],
      ['nelia', 'Ich seh sie. Hoffentlich liegen nicht noch mehr im Wald.', 'dry'],
    ] },
    { id: 'hint-look', lines: [
      ['nelia', 'Es liegen noch Taler neben dem Weg. Schau bei jedem Schritt nach links und nach rechts.', 'thinking aloud, patient'],
    ] },
    { id: 'rest', lines: [
      ['orrin', 'Dein Programm findet sie alle – die übrigen hole ich selbst.', 'easy, conversational'],
    ] },
    { id: 'thanks', lines: [
      ['orrin', 'Da sind ja meine Taler! Danke, Nelia. Jetzt muss ich erst mal den Beutel flicken.', 'relieved, cheerful'],
    ] },
  ],
};
