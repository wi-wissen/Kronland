// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'r1-5',
  scenes: [
    { id: 'price', lines: [
      ['woodcutter', 'Ein Scheit kostet einen Taler. Wenn du die Münzen einsammelst, die der Händler unterwegs verloren hat, zahlt er dir Finderlohn.', 'plainspoken'],
    ] },
    { id: 'hint-snow', lines: [
      ['nelia', 'Es liegt noch etwas im Schnee. Geh, solange vorn frei ist, und schau bei jedem Schritt nach, was unter dir liegt.', 'thinking aloud, patient'],
    ] },
    { id: 'roses', lines: [
      ['nelia', 'Christrosen zwischen den Talern! Die Taler sind für den Händler, die Christrosen nehme ich mit in die Hütte – aber wie viele sind es von jedem?', 'delighted, then practical'],
    ] },
    { id: 'nothing', lines: [
      ['nelia', 'Hier liegt gar nichts bis zum Baum. Null Taler, null Christrosen – auch das hat mein Programm richtig gezählt.', 'content'],
    ] },
    { id: 'hint-tree', lines: [
      ['nelia', 'Vor mir steht der Baum. Der Pfad zum Bach biegt nach Süden ab – erst nach rechts drehen.', 'thinking aloud, patient'],
    ] },
    { id: 'water', lines: [
      ['woodcutter', 'Unter dem Eis am Bach findet ihr Trinkwasser. Zähl mal die Schritte von der Kreuzung bis zum Bach und komm dann zurück.', 'plainspoken'],
    ] },
    { id: 'brook', lines: [
      ['nelia', 'Der Bach liegt gleich neben dem Weg: kein Schritt hin, keiner zurück.', 'pleased'],
    ] },
    { id: 'six-coins', lines: [
      ['woodcutter', 'Der Händler hat dir sechs Taler versprochen. Nimm sie dir von den Münzen auf dem Weg nach Norden.', 'plainspoken'],
    ] },
    { id: 'six-logs', lines: [
      ['woodcutter', 'Sechs Taler, sechs Scheite. Heute Nacht friert in der Hütte niemand.', 'warm, plainspoken'],
      ['nelia', 'Danke! Dann bring ich das Holz gleich zu Ilse und Hedda.', 'warm, grateful'],
    ] },
  ],
};
