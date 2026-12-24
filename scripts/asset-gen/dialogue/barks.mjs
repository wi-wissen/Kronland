// Direction for the short calls of the heroes (src/audio/barks.js), same voices as in the dialogues, see dialogue.mjs.
export default {
  mission: 'barks',
  scenes: [
    { id: 'nelia', lines: [
      ['nelia', 'Ich werde angegriffen!', 'alarmed, shouting'],
      ['nelia', 'Ich bin hier.', 'friendly'],
      ['nelia', 'Was nun?', 'ready, curious'],
      ['nelia', 'Hier entlang!', 'brisk, encouraging'],
      ['nelia', 'Ich geh voran.', 'confident'],
      ['nelia', 'Jetzt oder nie!', 'determined, shouting'],
      ['nelia', 'Für die Leute daheim!', 'shouting, rousing'],
    ] },
    { id: 'orrin', lines: [
      ['orrin', 'Hilfe, man will mir ans Leder!', 'frightened, shouting'],
      ['orrin', 'Meine Prinzessin?', 'charming'],
      ['orrin', 'Ein gutes Geschäft in Sicht?', 'curious, sly'],
      ['orrin', 'Bei allen Märkten, meine Füße!', 'grumbling'],
      ['orrin', 'Wenn’s denn sein muss.', 'sighing, resigned'],
      ['orrin', 'Ich bin Händler, kein Krieger!', 'indignant'],
      ['orrin', 'Das kostet extra!', 'shouting, indignant'],
    ] },
    { id: 'taran', lines: [
      ['taran', 'Angriff! Ich halte sie auf!', 'shouting, alert'],
      ['taran', 'Hauptmann Taran.', 'flat, military'],
      ['taran', 'Sprecht.', 'flat'],
      ['taran', 'Vorwärts.', 'firm'],
      ['taran', 'Ich übernehme das.', 'calm, firm'],
      ['taran', 'Formation halten!', 'commanding, shouting'],
      ['taran', 'Zeigt, was ihr könnt!', 'commanding, rousing'],
    ] },
  ],
};
