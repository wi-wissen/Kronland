// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c2',
  scenes: [
    { id: 'v3-arrival', lines: [
      ['nelia', 'Siehst du einen von den Fuhrleuten, die du kennst?', 'direct, sincere'],
      ['orrin', 'Noch nicht. Aber wenn wir hier Holz und Lehm anbieten, kommen sie von selbst.', 'easy, conversational'],
    ] },
    { id: 'v3-first-trade-1', lines: [
      ['herald', 'Statthalter Malvor bietet tausend Taler für jede Zacke der Königskrone! Wer von euch ist Nelia aus Lindgrund?', 'projecting to the crowd'],
      ['nelia', 'Das bin ich.', 'direct, sincere'],
      ['herald', 'Dann ist dieser Brief für Euch.', 'projecting to the crowd'],
      ['malvor', 'Nelia, dein Vater fällt für mich die Bäume im Norden. Gib meinem Boten die Zacke und ich lasse ihn frei.', 'reading a letter, smooth threat'],
      ['nelia', 'Sagt Malvor, er soll meinen Vater mitbringen. Dann können wir darüber reden.', 'firm'],
    ] },
    { id: 'v4-first-trade-2', lines: [
      ['nelia', 'Orrin, hast du bei den Fuhrleuten etwas über Vater erfahren?', 'direct, sincere'],
      ['orrin', 'Ja. Am Flusswald haben Malvors Soldaten ihn abgeholt. Der Räuberhauptmann ist ihnen gefolgt.', 'quiet, sharing a lead'],
      ['nelia', 'Wie kriegen wir ihn zum Reden?', 'direct, sincere'],
      ['orrin', 'Er hat eine Zacke zu verkaufen. Wenn wir ihm zwölfhundert Taler bieten, erzählt er uns bestimmt, was er weiß.', 'easy, conversational'],
    ] },
    { id: 'v3-first-trade-3', lines: [
      ['orrin', 'Vielleicht geht’s auch günstiger. Der Kaufmann da drüben kennt ihn gut.', 'easy, conversational'],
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
    { id: 'v3-stormed', lines: [
      ['bandit', 'Hört auf! Ihr könnt die Zacke haben!', 'gruff'],
      ['nelia', 'Warum habt ihr sie nicht längst Malvor verkauft?', 'direct, sincere'],
      ['bandit', 'Der hängt erst und zahlt dann.', 'bitter'],
    ] },
    { id: 'v2-raids', lines: [
      ['bandit', 'Holt euch, was die Prinzessin hortet!', 'roaring, attacking'],
    ] },
    { id: 'v5-wrong-hero', lines: [
      ['merchant', 'Ich warte auf Orrin. Er schuldet mir etwas.', 'gruff, impatient'],
    ] },
  ],
};
