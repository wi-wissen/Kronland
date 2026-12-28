// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c4',
  scenes: [
    { id: 'v3-arrival', lines: [
      ['narrator', 'Seit der Schnee geschmolzen war, konnten die Bauern wieder säen. Doch in Eisenhain ließ Hauptmann Taran kein Korn durch die Tore, solange die Bergleute ihm die dritte Zacke verweigerten.', 'warm, measured storyteller'],
      ['nelia', 'Taran ist hier? Wo hat er denn meinen Vater gelassen?', 'startled, worried'],
      ['orrin', 'Das wird er uns wohl selbst sagen müssen.', 'quietly, determined'],
    ] },
    { id: 'v2-mercenaries', lines: [
      ['orrin', 'Vier Trupps stehen bereit. Zwei davon haben Bögen.', 'easy, conversational'],
    ] },
    { id: 'v3-refugees', lines: [
      ['villager', 'Sind wir hier richtig bei der Prinzessin?', 'shy, exhausted'],
      ['nelia', 'Ja, kommt rein. Könnt ihr uns beim Aufbau helfen?', 'direct, sincere'],
      ['villager', 'Natürlich. Wir haben sogar Werkzeug und Eisen mitgebracht.', 'relieved'],
    ] },
    { id: 'v2-army', lines: [
      ['miner', 'Für eure Soldaten schicken wir euch dreihundert Eisen durch den alten Stollen.', 'plainspoken'],
    ] },
    { id: 'v2-meet-taran', lines: [
      ['taran', 'Halt! Im Namen des Statthalters ist die Straße gesperrt.', 'restrained, military'],
      ['nelia', 'Dann lasst wenigstens die Wagen mit dem Korn durch. Die Leute da drin hungern!', 'direct, sincere'],
      ['taran', 'Sobald sie mir die Zacke geben. So lautet mein Befehl.', 'restrained, military'],
      ['nelia', 'Und wenn sie die gar nicht haben?', 'direct, sincere'],
      ['taran', 'Dann hoffe ich, dass du sie findest, bevor mir das Korn ausgeht.', 'restrained, military'],
    ] },
    { id: 'v3-taran-falls', lines: [
      ['taran', 'Rückzug!', 'restrained, military'],
      ['nelia', 'Taran! Der Holzfäller aus Lindgrund ist mein Vater. Lebt er noch?', 'calling after him, desperate'],
      ['taran', 'Ja. Ich hab ihn selbst zum Schloss gebracht.', 'restrained, military'],
    ] },
    { id: 'v2-sorties', lines: [
      ['taran', 'Schlagt das Lager dieser Prinzessin, bevor es wächst!', 'commanding'],
      ['taran', 'Noch mal. Und diesmal zusammenbleiben.', 'gruff, weary'],
      ['guard', 'Haltet die Straße, auch ohne den Hauptmann!', 'shouting an order'],
      ['guard', 'Ein letzter Versuch! Auf ihr Lager!', 'shouting an order'],
    ] },
    { id: 'v2-siege-broken', lines: [
      ['miner', 'Die Straße ist frei! Prinzessin, kommt zu mir in die Stadt, bitte!', 'plainspoken'],
    ] },
    { id: 'v2-miner-talk', lines: [
      ['miner', 'Hier, die dritte Zacke. Die haben wir tief unten im Stollen versteckt.', 'plainspoken'],
      ['nelia', 'Ihr hättet sie gegen Korn tauschen können. Warum habt Ihr das nicht getan?', 'direct, sincere'],
      ['miner', 'Wer die Krone zusammensetzt, wird König. Soll das der Mann sein, der unsere Kinder hungern lässt?', 'plainspoken'],
    ] },
    { id: 'v2-weeds', lines: [
      ['nelia', 'Auf dem Feld da vorn kommt was hoch.', 'surprised'],
      ['orrin', 'Unkraut.', 'dismissive'],
      ['nelia', 'Grünes Unkraut, Orrin.', 'quiet, full of hope'],
    ] },
  ],
};
