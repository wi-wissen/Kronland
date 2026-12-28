// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c4',
  scenes: [
    { id: 'v3-arrival', lines: [
      ['narrator', 'Seit der Schnee geschmolzen war, konnten die Bauern wieder säen. Doch in Eisenhain ließ Hauptmann Taran kein Korn durch die Tore, solange die Bergleute ihm die dritte Zacke verweigerten.', 'warm, measured storyteller'],
    ] },
    { id: 'v6-taran', lines: [
      ['nelia', 'Taran ist hier? Ob er meinen Vater lebend zum Schloss gebracht hat?', 'startled, worried'],
    ] },
    { id: 'arrival-reply', lines: [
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
    { id: 'v4-meet-taran', lines: [
      ['nelia', 'Hauptmann Taran! Lebt der Holzfäller aus Lindgrund noch?', 'calling out, anxious'],
      ['taran', 'Ja. Ich hab ihn selbst zum Schloss gebracht.', 'matter-of-fact'],
      ['taran', 'Und jetzt kehr um. Die Straße ist gesperrt.', 'firm, dismissing her'],
      ['nelia', 'Dann lasst wenigstens die Wagen mit dem Korn durch. Die Leute da drin hungern!', 'direct, sincere'],
      ['taran', 'Sobald sie mir die Zacke geben. So lautet mein Befehl.', 'restrained, military'],
      ['nelia', 'Und wenn sie die gar nicht haben?', 'direct, sincere'],
      ['taran', 'Dann hilf ihnen suchen. Ohne die Zacke darf ich keinen Wagen durchlassen.', 'impatient, bound by orders'],
    ] },
    { id: 'v4-taran-falls', lines: [
      ['taran', 'Rückzug!', 'restrained, military'],
    ] },
    { id: 'v2-sorties', lines: [
      ['taran', 'Schlagt das Lager dieser Prinzessin, bevor es wächst!', 'commanding'],
      ['taran', 'Noch mal. Und diesmal zusammenbleiben.', 'gruff, weary'],
      ['guard', 'Haltet die Straße, auch ohne den Hauptmann!', 'shouting an order'],
      ['guard', 'Ein letzter Versuch! Auf ihr Lager!', 'shouting an order'],
    ] },
    { id: 'v4-news-after-siege', lines: [
      ['narrator', 'Nach der Schlacht erfuhr Nelia von einem der Soldaten, dass ihr Vater lebend auf der Schlossinsel angekommen war.', 'quiet relief'],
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
    { id: 'v5-wrong-hero', lines: [
      ['miner', 'Die Prinzessin soll selbst kommen.', 'plainspoken, wary'],
    ] },
  ],
};
