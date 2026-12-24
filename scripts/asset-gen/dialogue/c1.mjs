// Direction for the spoken dialogue of mission 1: scenes recorded in one take each (dialogue.mjs).
// One entry per say() line in the order of the script: [speaker, text as in mission.py, direction, { de, en } spoken
// text if it differs (sentence rhythm, exclamations)]. Directions are short stage words, no tempo orders ("fast, no pauses" made
// the characters sound rushed).
export default {
  mission: 'c1',
  scenes: [
    { id: 'arrival', lines: [
      ['nelia', 'Lindgrund. Kein Rauch, kein Hund, der bellt. Sie sind alle zu Malvor gegangen – für eine Schüssel Korn.', 'quiet, sad, to herself'],
      ['orrin', 'He! Du da, mit dem Bündel! Komm her zum Dorfplatz – ich beiße nicht, ich handle nur.', 'calling out across the square, cheerful'],
    ] },
    { id: 'meet', lines: [
      ['orrin', 'Endlich ein Gesicht! Orrin, Händler in Bändern, Knöpfen und guten Ratschlägen. Mein Karrenrad ist gebrochen – und hier kauft keiner mehr.', 'delighted, chatty'],
      ['nelia', 'Ich bin Nelia. Ich wohne hier. Also – früher.', 'reserved'],
      ['orrin', 'Vor drei Wintern hab ich auf dem Platz noch Kuchen bekommen. Wo sind denn alle?', 'curious'],
      ['nelia', 'In Malvors Kornlager. Ich bin raus, mein Vater hat die Tür aufgehalten. „Lauf heim“, hat er gesagt, „und schau unter den alten Baum.“', 'serious'],
      ['orrin', 'Dann schau, bevor es ein anderer tut. Der goldene Ring zeigt dir, wo.', 'eager'],
    ] },
    { id: 'prong', lines: [
      ['nelia', 'Vaters Handschuh. Und da steckt was drin … Au! Ist das kalt.', 'surprised', { de: 'Vaters Handschuh. Und da steckt was drin… [yelps] Au! Ist das kalt!', en: 'Father’s glove. And there’s something in it… [yelps] Ow! That’s freezing!' }],
      ['orrin', 'Halt es mal ins Licht. – Kind! Das ist eine Zacke von König Edrians Krone! Die liegt doch im Thronsee, mitsamt dem König!', 'eager', { de: 'Halt es mal ins Licht. [gasps] Kind! Das ist eine Zacke von König Edrians Krone! Die liegt doch im Thronsee, mitsamt dem König!', en: 'Hold it up to the light. [gasps] Child! That’s a shard of King Edrian’s crown! That’s supposed to be in the Throne Lake, along with the king!' }],
      ['nelia', 'Die hier lag unter unserem Baum.', 'dry'],
      ['orrin', 'Unter eurem … Moment. He! Ihr da im Wald, ich seh euch doch! Die verlorene Prinzessin ist wieder da!', 'thinking', { de: 'Unter eurem… Moment. [shouting] He! Ihr da im Wald, ich seh euch doch! Die verlorene Prinzessin ist wieder da!', en: 'Under your… Hang on. [shouting] Hey! You in the woods, I can see you! The lost princess is back!' }],
      ['nelia', 'Welche Prinzessin?', 'whispers, baffled'],
      ['orrin', 'Du. Lächeln.', 'whispers, amused'],
      ['villager', 'Eine Prinzessin? In Lindgrund? Ich hab’s immer gesagt! Wartet, wir kommen raus!', 'excited, calling from a distance'],
    ] },
    { id: 'lie', lines: [
      ['nelia', 'Orrin. Mein Vater schlägt Holz.', 'low, urgent'],
      ['orrin', 'Und die drei saßen bis eben im Gebüsch. Jetzt stehen sie hier. Willst du es ihnen sagen?', 'low, calm'],
      ['nelia', '… Morgen.', 'sighs', { de: 'Morgen.', en: 'Tomorrow.' }],
      ['orrin', 'Eben. Und steck das Ding gut weg. Die Krone ist in fünf Zacken zerbrochen. Wer alle fünf hat, den müssen die Provinzen krönen, das ist altes Recht. Malvor sucht sie auch.', 'satisfied, then confiding'],
      ['nelia', 'Wozu? Er hat doch schon alles.', 'puzzled'],
      ['orrin', 'Er ist Statthalter. Den kann man absetzen. Einen König hat man, bis er ertrinkt.', 'wry'],
      ['orrin', 'So, drei Paar Hände. Wähl sie aus und zeig ihnen, wohin: Bei den Trümmern liegen trockene Balken. Ohne Holz kein Dach.', 'brisk, cheerful'],
    ] },
    { id: 'village', lines: [
      ['orrin', 'Jetzt das Dorfzentrum, sonst zieht hier keiner her. Öffne das Baumenü und setz es auf die alten Grundmauern. Wer ausgewählt ist, baut gleich los.', 'cheerful, practical'],
      ['nelia', 'Da oben hing mal die Glocke. Die hat immer zu früh geläutet.', 'smiling, remembering'],
      ['orrin', 'Schön. Jetzt fehlen Betten. Bau zwei Wohnhäuser – wer am Lagerfeuer schläft, schafft am Tag nicht viel.', 'practical'],
      ['orrin', 'Geschlafen haben sie. Jetzt wollen sie essen, das hört bei Leuten nie auf. Zwei Bauernhöfe, bitte. Der Bauer zieht gleich mit ein.', 'amused'],
      ['orrin', 'Arbeiter kommen von selbst, wenn es Arbeit gibt. Da drüben liegt Lehm. Setz eine Lehmgrube drauf.', 'friendly'],
      ['nelia', 'Da ist einer! Er hat gefragt, ob das Bett noch frei ist.', 'happy, surprised'],
      ['orrin', 'Hörst du das Klimpern? Zahltag! Jeder Arbeiter zahlt Steuern, und in der Burg holst du davon neue Leibeigene.', 'delighted'],
      ['orrin', 'Da stellst du auch ein, wie hoch die Steuern sind. Wird’s zu viel, laufen sie weg. Kennst du ja.', 'dry'],
    ] },
    { id: 'collectors', lines: [
      ['collector', 'Eintreibung im Namen des Statthalters! Jeder zehnte Sack Korn. Und ein Stück Metall, gelagert unter einem Baum.', 'loud, official, self-important'],
      ['nelia', 'Woher wisst ihr von dem Baum?', 'alarmed'],
      ['collector', 'Von einem Holzfäller. Der hat drei Wochen lang geschworen, dass da kein Baum ist.', 'smug'],
      ['orrin', 'Reden könnt ihr später! Ruf in der Burg „Zu den Waffen!“, dann nehmen die Leibeigenen ihre Mistgabeln. Und geh mit, das macht ihnen Mut.', 'urgent'],
      ['nelia', 'Halt! Der Holzfäller! Wo ist er?', 'shouting after them'],
      ['collector', 'Im Norden! Da brauchen sie Holz! Und das hier kommt alles in die Liste!', 'shouting back while running away, out of breath'],
      ['orrin', 'Im Norden ist es bloß noch kälter. In Beaucroix ist Markt. Da weiß immer einer was.', 'gentle'],
    ] },
    { id: 'elder', lines: [
      ['elder', 'Schick mir den Händler, Kind. Der redet für zwei.', 'old woman, dry'],
      ['orrin', 'Ehrwürdige Mutter! Die Prinzessin ist zurück, und sie friert in Lindgrund.', 'grand, theatrical'],
      ['elder', 'Das ist die Kleine vom Holzfäller. Der hat mir das Dach gemacht. Was braucht sie?', 'old woman, unimpressed'],
      ['orrin', 'Äh. Holz. Und Leute.', 'caught out, small voice'],
      ['elder', 'Dann sag das doch. Drei Mann und die Balken hinter der Scheune. Die Prinzessin kannst du behalten.', 'old woman, dry'],
    ] },
    { id: 'smalltalk', lines: [
      ['nelia', 'Du könntest das Rad doch reparieren.', 'casual'],
      ['orrin', 'Könnte ich. Aber dann müsste ich ja weiter.', 'gentle'],
      ['orrin', 'Was hat dein Vater eigentlich noch vergraben?', 'curious'],
      ['nelia', 'Eine Axt. Und Rüben. Die Rüben hat er nie wiedergefunden.', 'deadpan'],
    ] },
  ],
};
