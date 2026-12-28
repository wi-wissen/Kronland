// Direction for dialogue.mjs; hints are scenes of their own, as they come alone.
export default {
  mission: 'm1',
  scenes: [
    { id: 'raid', lines: [
      ['kunz', 'Los, Männer! Auf dem Hof gibt’s Vorräte für den ganzen Winter.', 'gruff, rousing'],
    ] },
    { id: 'defend', lines: [
      ['nelia', 'Wir müssen den Hof verteidigen. Bau eine Kaserne und bilde drei Trupps aus.', 'urgent, direct'],
    ] },
    { id: 'take', lines: [
      ['kunz', 'Holt euch, was ihr tragen könnt!', 'gruff, shouting'],
    ] },
    { id: 'ready', lines: [
      ['nelia', 'Die Truppen stehen bereit. Auf zum Lager!', 'determined'],
    ] },
    { id: 'fled', lines: [
      ['nelia', 'Kunz ist geflohen. Der Hof ist sicher.', 'relieved'],
    ] },
  ],
};
