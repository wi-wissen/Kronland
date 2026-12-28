// Dialogue revision 3. Use a fresh take for each scene, including the alternative paths.
export default {
  mission: 'c4',
  scenes: [
    { id: 'rev3-town', lines: [
      ['orrin', 'Die Kornhändler vor der Stadt haben mir erzählt, was los ist. Taran hält ihre Wagen auf. Er verlangt eine Kronenzacke von den Bergleuten.', 'conversational'],
      ['nelia', 'Taran? Der Hauptmann, der Vater mitgenommen hat?', 'direct'],
      ['orrin', 'Genau der.', 'conversational'],
      ['nelia', 'Wenn er hier ist, hat er Vater vielleicht schon zum Schloss gebracht. Und die Leute in Eisenhain können wir nicht hungern lassen.', 'direct'],
    ] },
    { id: 'rev3-mercenaries', lines: [
      ['orrin', 'Vier Trupps stehen bereit. Zwei davon haben Bögen.', 'conversational'],
    ] },
    { id: 'rev3-refugees', lines: [
      ['villager', 'Sind wir hier richtig bei der Prinzessin?', 'plainly'],
      ['nelia', 'Kommt rein. Könnt ihr beim Aufbau helfen?', 'direct'],
      ['villager', 'Ja. Werkzeug und Eisen haben wir mitgebracht.', 'plainly'],
    ] },
    { id: 'rev3-iron', lines: [
      ['miner', 'Wir schicken euch dreihundert Eisen durch den alten Stollen.', 'resolute'],
    ] },
    { id: 'rev3-roadblock', lines: [
      ['nelia', 'Seid Ihr Hauptmann Taran? Ihr habt meinen Vater vom Wetterwerk weggebracht. Den Holzfäller aus Lindgrund. Lebt er noch?', 'direct'],
      ['taran', 'Als ich ihn zum Schloss brachte, lebte er.', 'steady'],
      ['nelia', 'Wie komme ich zum Schloss? Und warum haltet Ihr die Kornwagen auf?', 'direct'],
      ['taran', 'An meiner Sperre kommt niemand vorbei, bis die Bergleute die Zacke herausgeben.', 'steady'],
      ['nelia', 'Und wenn sie sich weigern?', 'direct'],
      ['taran', 'Dann bleiben die Wagen hier.', 'steady'],
      ['nelia', 'Wie lange wollt Ihr die Menschen noch hungern lassen?', 'direct'],
      ['taran', 'Wenn das Land endlich geeint ist, soll damit Schluss sein. Kehrt um.', 'steady'],
    ] },
    { id: 'rev3-retreat', lines: [
      ['taran', 'Rückzug!', 'shouting'],
    ] },
    { id: 'rev3-orders', lines: [
      ['taran', 'Schlagt ihr Lager, bevor es wächst!', 'commanding'],
      ['taran', 'Noch einmal. Bleibt zusammen!', 'commanding'],
      ['guard', 'Haltet die Straße, auch ohne den Hauptmann!', 'commanding'],
      ['guard', 'Ein letzter Versuch! Auf ihr Lager!', 'commanding'],
    ] },
    { id: 'rev3-escort', lines: [
      ['nelia', 'Wo ist der Holzfäller, den Taran vom Wetterwerk weggebracht hat?', 'direct'],
      ['guard', 'Der aus Lindgrund? Der lebt. Der Hauptmann hat ihn zum Schloss gebracht.', 'alert'],
    ] },
    { id: 'rev3-siege', lines: [
      ['miner', 'Die Straße ist frei! Prinzessin, kommt bitte in die Stadt!', 'resolute'],
    ] },
    { id: 'rev3-shard', lines: [
      ['miner', 'Hier. Wir hatten sie tief im Stollen versteckt.', 'resolute'],
      ['nelia', 'Ihr hättet sie gegen Korn tauschen können.', 'direct'],
      ['miner', 'Damit Malvor König wird? Der Mann lässt unsere Kinder hungern. Nein. Bei Euch ist sie besser aufgehoben.', 'resolute'],
    ] },
    { id: 'rev3-spring', lines: [
      ['nelia', 'Schau, da wächst etwas.', 'direct'],
      ['orrin', 'Unkraut.', 'conversational'],
      ['nelia', 'Grünes Unkraut, Orrin.', 'direct'],
    ] },
    { id: 'rev3-visitor', lines: [
      ['miner', 'Die Prinzessin soll selbst kommen.', 'resolute'],
    ] },
  ],
};
