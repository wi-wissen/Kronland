// Direction for dialogue.mjs. New take IDs keep previous recordings separate.
export default {
  mission: 'c6',
  scenes: [
    { id: 'v3-arrival', lines: [
      ['malvor', 'Vier Zacken, Nelia. Bring sie mir, und dein Vater kann heim.', 'calm, assured'],
      ['nelia', 'Ich hol ihn selbst. Und die fünfte Zacke gleich mit.', 'direct, sincere'],
      ['orrin', 'Und wenn wir den See zufrieren lassen, Taran? Kann Malvor uns dann noch aufhalten?', 'considering a plan'],
      ['taran', 'Ja. Siehst du das Kraftwerk auf der kleinen Insel? Damit kann er uns das Eis unter den Füßen wegtauen.', 'restrained, military'],
      ['orrin', 'Kommen wir mit unseren Bögen so weit?', 'checking the distance'],
      ['taran', 'Ja, wenn wir die Schützen direkt ans Ufer stellen.', 'restrained, military'],
    ] },
    { id: 'v2-scholars', lines: [
      ['scholar', 'Wir haben Hrimgars Pläne ergänzt. Ihr könnt mit dem Bau beginnen.', 'assured'],
    ] },
    { id: 'v2-army', lines: [
      ['taran', 'Acht Trupps. Das reicht, um den Holzplatz zu halten.', 'restrained, military'],
    ] },
    { id: 'v2-from-lindgrund', lines: [
      ['elderNeighbor', 'Nelia, aus dem Nachbardorf von Lindgrund kommen drei Helfer mit Holz für euch.', 'warm, dignified'],
    ] },
    { id: 'v2-from-the-market-1', lines: [
      ['merchant', 'Orrin, du hast Wort gehalten und den Lehm geliefert. Dafür hab ich euch bei den Gelehrten einen besseren Preis ausgehandelt.', 'businesslike'],
    ] },
    { id: 'v2-from-the-market-2', lines: [
      ['merchant', 'Achthundert Lehm, Orrin. Ich warte noch. Bei den Gelehrten zahlst du voll.', 'gruff, impatient'],
    ] },
    { id: 'v2-from-the-river-woods-1', lines: [
      ['bandit', 'Orrin, du hast uns damals einen guten Preis gezahlt. Heute kämpfen zwei meiner Trupps für dich.', 'gruff'],
    ] },
    { id: 'v2-from-the-river-woods-2', lines: [
      ['taran', 'Im Flusswald gibt es Räuber. Die könnten helfen.', 'flat'],
      ['nelia', 'Wir haben ihr Lager gestürmt. Von denen kommt keiner mehr.', 'direct, sincere'],
    ] },
    { id: 'v2-from-the-valley', lines: [
      ['villager', 'Ihr habt uns am Wetterwerk befreit. Jetzt helfen wir euch, den Holzfäller rauszuholen.', 'relieved'],
    ] },
    { id: 'v2-from-eisenhain-1', lines: [
      ['villager', 'Ihr habt uns in Eisenhain aufgenommen. Wir haben euch Eisen mitgebracht.', 'relieved'],
    ] },
    { id: 'v2-from-eisenhain-2', lines: [
      ['taran', 'Die Söldner aus Eisenhain sind da. Sie wollen vierhundert Taler.', 'flat'],
    ] },
    { id: 'v2-from-eisenhain-3', lines: [
      ['miner', 'Aus Eisenhain kommt Schwefel für eure Kanonen.', 'plainspoken'],
    ] },
    { id: 'v2-from-morvale-1', lines: [
      ['elderErlenhof', 'Beide Höfe in Moorbrook stehen noch. Die Speerträger können euch am See helfen.', 'warm, dignified'],
    ] },
    { id: 'v2-from-morvale-2', lines: [
      ['elderErlenhof', 'Von Moorbrook kommt keiner, Nelia. Die bauen noch auf.', 'old woman, serious'],
    ] },
    { id: 'v2-lake-frozen-1', lines: [
      ['taran', 'Der See trägt. Aber sein Kraftwerk steht noch. Ist es voll, taut er, sobald wir auf dem Eis sind.', 'flat, focused'],
      ['nelia', 'Dann nehmen wir das Kraftwerk vom Ufer aus unter Beschuss.', 'direct, sincere'],
    ] },
    { id: 'v2-lake-frozen-2', lines: [
      ['taran', 'Der See trägt. Sein Kraftwerk ist Schutt. Los.', 'flat, resolute'],
    ] },
    { id: 'v2-landing', lines: [
      ['malvor', 'Die Reserve. Alle. Zum Holzplatz.', 'cold, clipped orders'],
    ] },
    { id: 'v6-crossing', lines: [
      ['narrator', 'Als die Ersten die Insel erreichten, suchte Orrin für die Nachzügler einen sicheren Weg übers Eis.', 'quietly, with growing concern'],
    ] },
    { id: 'v2-orrin-falls', lines: [
      ['orrin', 'Nelia! Das Eis gibt nach!', 'suddenly frightened'],
      ['taran', 'Der Händler ist eingebrochen! Da hinten!', 'shouting, alarmed'],
      ['nelia', 'Helft ihm! Er kann sich nicht mehr halten!', 'desperate, shouting'],
    ] },
    { id: 'v2-orrin-in-the-water', lines: [
      ['taran', 'Er ist weg.', 'low, shaken'],
      ['nelia', 'Orrin? Hörst du mich noch?', 'calling out, in shock'],
    ] },
    { id: 'v3-save-orrin', lines: [
      ['orrin', 'Wo ist Nelia?', 'weak, shivering'],
      ['taran', 'Sie ist hier am See. Bleib wach, Orrin. Hörst du mich?', 'firmly, keeping him conscious'],
    ] },
    { id: 'v4-father-taran', lines: [
      ['father', 'Wohin bringt Ihr mich diesmal, Hauptmann?', 'weary, wary of the captain'],
      ['taran', 'Nach Hause. Ich bin mit Eurer Tochter hier.', 'gently, reassuring'],
      ['father', 'Mit Nelia? Wo ist sie denn?', 'surprised, suddenly hopeful'],
    ] },
    { id: 'v4-father-talk-1', lines: [
      ['father', 'Ist Nelia bei Euch? Könnt Ihr sie zu mir bringen?', 'eager, hopeful'],
    ] },
    { id: 'v3-father-talk-2', lines: [
      ['nelia', 'Papa.', 'whispers, choked up'],
      ['father', 'Da bist du ja. Hast du gegessen?', 'warm, casual, as if nothing happened'],
      ['nelia', 'Ja, Papa. Und du?', 'direct, sincere'],
    ] },
    { id: 'v3-father-talk-3', lines: [
      ['father', 'Ja, mach dir keine Sorgen um mich.', 'weary, warm'],
    ] },
    { id: 'v3-father-talk-4', lines: [
      ['father', 'Ein bisschen Brei. Ich war heute früh im Speicher. Da sind noch drei Säcke Korn, für die ganze Insel.', 'weary, warm'],
      ['guard', 'Drei? Mir allein hat Malvor vier versprochen!', 'shocked, angry'],
      ['father', 'Dann geh und schau nach. Der Speicher ist offen.', 'weary, warm'],
      ['guard', 'Männer, wir lassen uns nicht länger hinhalten. Zum Schloss!', 'shouting an order'],
    ] },
    { id: 'v3-father-talk-5', lines: [
      ['father', 'Hast du das Gold unter der Linde gefunden?', 'weary, warm'],
      ['nelia', 'Ja. Papa, wusstest du, dass es ein Stück von der Königskrone war?', 'direct, sincere'],
      ['father', 'Von der Krone? Ich hab’s nach dem Sturz im Schutt unter dem Turm gefunden. Ich dachte, du könntest dir ein Haus davon kaufen.', 'weary, warm'],
    ] },
    { id: 'v2-malvor-thaws', lines: [
      ['malvor', 'Tauwetter!', 'commanding, triumphant'],
      ['taran', 'Jetzt muss Malvor wieder laden. Friert den See ein, sobald unser Kraftwerk bereit ist!', 'restrained, military'],
    ] },
    { id: 'v2-plant-destroyed', lines: [
      ['taran', 'Das Kraftwerk ist zerstört! Jetzt kann Malvor den See nicht mehr auftauen.', 'restrained, military'],
    ] },
    { id: 'v2-raids', lines: [
      ['malvor', 'Schickt die Garde über Land. Noch sind das da unten wenige.', 'cold, commanding'],
    ] },
    { id: 'v2-castle-hurt', lines: [
      ['malvor', 'Ich habe vierhundert Leute durch fünf Winter gebracht! Ich kenne jeden mit Namen!', 'shouting, desperate, proud'],
      ['nelia', 'Du hast die Winter gemacht.', 'quietly, furious'],
    ] },
    { id: 'v2-castle-fallen', lines: [
      ['malvor', 'Hier hast du die fünfte Zacke. Und wie willst du jetzt all die Leute satt kriegen?', 'defeated'],
      ['nelia', 'Die Bauern haben schon gesät, Malvor. Diesmal lassen wir den Sommer kommen.', 'quiet confidence'],
    ] },
    { id: 'v4-chopping', lines: [
      ['nelia', 'Hörst du das? Da drüben am Schloss hackt jemand Holz.', 'direct, sincere'],
      ['taran', 'Das könnte dein Vater sein. Genau da hab ich ihn hingebracht.', 'quietly, looking across the lake'],
    ] },
  ],
};
