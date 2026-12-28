// Dialogue revision 3. Use a fresh take for each scene, including the alternative paths.
export default {
  mission: 'c2',
  scenes: [
    { id: 'rev3-market', lines: [
      ['nelia', 'Siehst du die Fuhrleute irgendwo?', 'conversational'],
      ['orrin', 'Noch nicht. Bieten wir Holz und Lehm an. Dann kommen sie zu uns.', 'conversational'],
    ] },
    { id: 'rev3-letter', lines: [
      ['herald', 'Der Statthalter zahlt tausend Taler für jede Kronenzacke! Wer von euch ist Nelia aus Lindgrund?', 'projecting'],
      ['nelia', 'Ich.', 'direct'],
      ['herald', 'Ein Brief für Euch.', 'projecting'],
      ['herald', 'Nelia aus Lindgrund. Meine Eintreiber berichten, du gibst dich als Edrians Tochter aus. Dein Vater steht auf meiner Liste der Holzfäller aus Lindgrund. Gib meinem Boten die Zacke, und ich lasse ihn heimkehren.', 'reading the governor’s letter aloud'],
      ['nelia', 'Bringt mir erst meinen Vater. Dann reden wir über die Zacke.', 'direct'],
    ] },
    { id: 'rev3-carters', lines: [
      ['orrin', 'Ich habe mit den Fuhrleuten gesprochen. Sie erinnern sich an die Holzfäller. Am Flusswald haben Soldaten sie übernommen.', 'intent'],
      ['nelia', 'Wohin?', 'intent'],
      ['orrin', 'Das weiß der Räuberhauptmann vielleicht. Er ist ihnen gefolgt.', 'intent'],
      ['orrin', 'Und er bietet eine Kronenzacke für zwölfhundert Taler an.', 'intent'],
      ['nelia', 'Dann müssen wir mit ihm reden. Wenn wir seine Zacke bekommen, könnten wir damit Vater freikaufen und unsere behalten.', 'intent'],
    ] },
    { id: 'rev3-merchant-tip', lines: [
      ['orrin', 'Der Kaufmann dort kennt den Hauptmann. Vielleicht handelt er uns den Preis herunter.', 'conversational'],
    ] },
    { id: 'rev3-merchant-late', lines: [
      ['merchant', 'Orrin! Achthundert Lehm. Vor einem Monat bezahlt!', 'brisk'],
      ['orrin', 'Ich habe dich nicht vergessen. Wirklich nicht.', 'conversational'],
    ] },
    { id: 'rev3-merchant-offer', lines: [
      ['merchant', 'Orrin! Wo bleibt mein Lehm?', 'brisk'],
      ['orrin', 'Wenn ich dir heute die achthundert liefere, handelst du uns einen besseren Preis für die Zacke aus?', 'conversational'],
      ['merchant', 'Abgemacht. Aber diesmal lieferst du wirklich.', 'brisk'],
    ] },
    { id: 'rev3-delivery', lines: [
      ['merchant', 'Endlich! Der Hauptmann gibt euch die Zacke für achthundert Taler.', 'brisk'],
    ] },
    { id: 'rev3-purchase', lines: [
      ['bandit', 'Zwölfhundert. Hier ist die Zacke.', 'gruff'],
    ] },
    { id: 'rev3-discount', lines: [
      ['bandit', 'Dem Kaufmann schulde ich einen Gefallen. Achthundert, dann gehört sie euch.', 'gruff'],
    ] },
    { id: 'rev3-assault', lines: [
      ['bandit', 'Genug! Nehmt die Zacke!', 'breathless'],
      ['nelia', 'Warum habt Ihr sie nicht Malvor verkauft?', 'breathless'],
      ['bandit', 'Der hängt erst und zahlt dann.', 'breathless'],
    ] },
    { id: 'rev3-captain', lines: [
      ['nelia', 'Ihr seid den Soldaten am Flusswald gefolgt. Wohin haben sie die Holzfäller gebracht?', 'direct'],
      ['bandit', 'Nach Hagenfurt. Hinter der Schlucht steht ein altes Werk. Dorthin bringen sie Wagen voller Brennholz.', 'gruff'],
      ['nelia', 'Dann müssen wir nach Hagenfurt.', 'direct'],
    ] },
    { id: 'rev3-witness', lines: [
      ['nelia', 'Euer Hauptmann ist den Soldaten am Flusswald gefolgt. Wisst Ihr, wohin sie die Holzfäller gebracht haben?', 'direct'],
      ['robber', 'Nach Hagenfurt. Dort steht hinter der Schlucht ein altes Werk. Wir haben die Brennholzwagen bis dorthin verfolgt.', 'wary'],
      ['nelia', 'Dann müssen wir nach Hagenfurt.', 'direct'],
    ] },
    { id: 'rev3-raid', lines: [
      ['bandit', 'Holt euch, was die Prinzessin hortet!', 'gruff'],
    ] },
    { id: 'rev3-merchant-visitor', lines: [
      ['merchant', 'Ich warte auf Orrin. Er schuldet mir etwas.', 'brisk'],
    ] },
  ],
};
