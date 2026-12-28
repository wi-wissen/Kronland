// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c2',
  scenes: [
    { id: 'v2-arrival', lines: [
      ['nelia', 'Orrin, wo sind denn deine Fuhrleute?', 'direct, sincere'],
      ['orrin', 'Die kommen zum Abladen. Sobald wir ein Lager haben, können wir hier selbst Markt halten.', 'easy, conversational'],
    ] },
    { id: 'v2-storehouse-built', lines: [
      ['orrin', 'Das Lager steht. Wähl es aus und bau es zum Marktplatz aus – der Ausbau läuft von selbst.', 'satisfied, helpful'],
    ] },
    { id: 'v2-market-built', lines: [
      ['orrin', 'Der Marktplatz steht! Wähl ihn aus und tausch, was wir übrig haben – Lehm und Stein gegen Taler.', 'proud, helpful'],
    ] },
    { id: 'v2-first-trade-1', lines: [
      ['herald', 'Statthalter Malvor bietet tausend Taler für jede Zacke der Königskrone! Wer von euch ist Nelia aus Lindgrund?', 'projecting to the crowd'],
      ['nelia', 'Das bin ich.', 'direct, sincere'],
      ['herald', 'Dann ist dieser Brief für Euch.', 'projecting to the crowd'],
      ['malvor', 'Nelia, dein Vater fällt für mich die Bäume im Norden. Gib meinem Boten die Zacke und ich lasse ihn frei.', 'reading a letter, smooth threat'],
      ['nelia', 'Sagt Malvor, er soll meinen Vater mitbringen. Dann können wir darüber reden.', 'firm'],
    ] },
    { id: 'v2-first-trade-2', lines: [
      ['orrin', 'Die Fuhrleute sagen, der Räuberhauptmann im Flusswald hat die zweite Zacke. Er will sie verkaufen.', 'easy, conversational'],
      ['nelia', 'Wir müssen Malvor zuvorkommen. Was verlangt der Hauptmann?', 'direct, sincere'],
      ['orrin', 'Zwölfhundert Taler. Ich kann sie ihnen abkaufen. Für einen Angriff brauchen wir eine Kaserne.', 'easy, conversational'],
    ] },
    { id: 'v2-first-trade-3', lines: [
      ['orrin', 'Da drüben steht der Kaufmann, dem ich noch Lehm schulde. Der kennt den Räuberhauptmann.', 'easy, conversational'],
    ] },
    { id: 'v2-merchant-talk-1', lines: [
      ['merchant', 'Orrin! Achthundert Lehm, bezahlt vor einem Monat. Ich stehe hier und sehe keinen.', 'stern, accusing'],
      ['orrin', 'Der ist unterwegs!', 'much too quick'],
    ] },
    { id: 'v2-merchant-talk-2', lines: [
      ['merchant', 'Orrin, vor einem Monat hab ich dich bezahlt. Wo bleibt mein Lehm?', 'businesslike'],
      ['orrin', 'Wenn ich dir heute die achthundert liefere, handelst du uns dann den Preis für die Zacke runter?', 'easy, conversational'],
      ['merchant', 'Abgemacht. Und diesmal sei so pünktlich wie damals mit dem Korn für Malvor.', 'businesslike'],
    ] },
    { id: 'v2-clay-paid', lines: [
      ['merchant', 'Da ist ja mein Lehm! Der Hauptmann gibt euch die Zacke für achthundert Taler.', 'businesslike'],
    ] },
    { id: 'v2-bought', lines: [
      ['bandit', 'Zwölfhundert, wie vereinbart. Hier ist die Zacke.', 'gruff'],
    ] },
    { id: 'v2-bought-cheap', lines: [
      ['bandit', 'Dem Kaufmann schuld ich noch einen Gefallen. Für achthundert gehört die Zacke euch.', 'gruff'],
    ] },
    { id: 'v2-stormed', lines: [
      ['bandit', 'Hört auf! Ihr könnt die Zacke haben!', 'gruff'],
      ['nelia', 'Warum habt ihr es nicht Malvor verkauft?', 'curious'],
      ['bandit', 'Der hängt erst und zahlt dann.', 'bitter'],
    ] },
    { id: 'v2-raids', lines: [
      ['bandit', 'Holt euch, was die Prinzessin hortet!', 'roaring, attacking'],
    ] },
    { id: 'v2-small-talk', lines: [
      ['nelia', 'Der Fischhändler sagt, jede Woche fahren Schlitten nach Norden. Voll mit Holz.', 'thoughtful'],
      ['orrin', 'In den Norden? Da steht doch nur Holz.', 'dismissive'],
      ['nelia', 'Eben.', 'quiet, meaningful'],
    ] },
  ],
};
