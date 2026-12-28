# II.1 „Orrins Abkürzung“: eine Straße nach Osten in drei Etappen (Funktion ohne Parameter), in drei Welten (world.py).
# Die Etappen sind aufeinanderfolgende Wegstücke derselben Karte: dreimal um die Trümmer der Ruine (predict), dreimal um
# den zweiten Teil, wo im Norden eine Dornenhecke steht (hedge), dann die Straße mit Orrins Talern (coins). Das Programm
# bleibt und wächst; nichts wird geladen oder versetzt. Geschichte: Orrins Geldkatze hat ein Loch, seine Taler liegen
# hinter der Ruine – unterwegs (I.2, I.5) hat Nelia schon welche von ihm gefunden.
# Die Taler zählen erst, wenn „Prüfen“ das Programm in allen Welten bestanden hat (all_worlds=True).

STAGES = ["predict", "hedge", "coins"]
ENDED = ("done", "error", "stopped")
# So weit kommt Nelia mit dreimal around_ruin() am Anfang der Ruine (Kacheln östlich vom Start)
AHEAD = 6

PROGRAM = "\n".join([
    "def around_ruin():",
    "    nelia.turn_left()",
    "    nelia.step()",
    "    nelia.turn_right()",
    "    nelia.step(2)",
    "    nelia.turn_right()",
    "    nelia.step()",
    "    nelia.turn_left()",
    "",
    "around_ruin()",
    "around_ruin()",
    "around_ruin()",
    "",
])

npc("trader", look="hero.orrin", at=(2, 3), speaker="orrin")


def predict():
    # Das Programm einmal ausführen genügt (after_run) – Nachdenken, dann Ausführen
    objective("predict", after_run=True,
              de="around_ruin() wird dreimal aufgerufen: Wie viele Kacheln weiter östlich steht Nelia danach? Führe das Programm aus und sieh nach.",
              en="around_ruin() is called three times: how many tiles further east does Nelia stand afterwards? Run the program and have a look.")
    wait_until(lambda: objective_status("predict") == "done")
    walked = nelia.x - place("start").x
    # Erst das nächste Unterziel, dann sprechen: ohne aktives Ziel gäbe es keinen Schnappschuss der Etappe
    say("orrin", de=f"{walked} Kacheln. Unten nur drei Zeilen, die Arbeit steckt oben in der Funktion – das nenne ich eine Abkürzung.",
                 en=f"{walked} tiles. Only three lines below, the work is in the function above – that is what I call a shortcut.", wait=False)


def hedge():
    # Zuerst das Ziel, dann die Worte (das Ziel macht den Schnappschuss der Etappe möglich)
    objective("hedge", lambda: nelia.is_at(place("ruin_end")),
              de="Ändere around_ruin(): Nelia soll rechts herum um die Trümmer gehen. Die drei Aufrufe unten bleiben gleich.",
              en="Change around_ruin(): Nelia should go round the right of the rubble. The three calls below stay the same.")
    say("orrin", de="Vorsicht, da vorn wachsen Dornen! Geht diesmal rechts um die Balken herum.",
                 en="Watch out for those thorns! Go round the beams on the right this time.", wait=False)
    while not nelia.is_at(place("ruin_end")):
        runs = program.runs
        wait_until(lambda: nelia.is_at(place("ruin_end")) or (program.runs > runs and program.status in ENDED))
        if not nelia.is_at(place("ruin_end")):
            say("nelia", de="Hier komme ich nicht weiter. In der Funktion links und rechts tauschen – dann gilt es für alle drei Aufrufe.",
                         en="I cannot go on from here. Swap left and right in the function – then it counts for all three calls.")
    program.stop()
    say("orrin", de="Eine Stelle geändert, und alle drei Schlenker stimmen wieder. Dafür sind Funktionen da.",
                 en="One place changed, and all three swerves are right again. That is what functions are for.", wait=False)


def coins(fly):
    total = len(items("coin"))
    seen = program.runs
    objective("coins", lambda: (total - len(items("coin")), total), all_worlds=True,
              de="Schreib eigene Befehle: turn_around() dreht Nelia um, fetch_left() und fetch_right() holen einen Taler neben dem Weg und kehren zurück. Damit sammelt sie bis zum Waldrand alle ein – in allen Welten (Prüfen).",
              en="Write your own commands: turn_around() turns Nelia round, fetch_left() and fetch_right() fetch a coin beside the path and return. With them she collects all of them up to the forest edge – in every world (Check).")
    nelia.turn_to("east")
    if fly:
        camera.fly_to(place("view_road"), seconds=1.5)
    say("orrin", de="Da vorn liegen sie, links und rechts vom Weg, bis zum Waldrand. Von dort bin ich gekommen.",
                 en="There they are, left and right of the path, all the way to the forest edge. That is where I came from.", wait=False)
    say("nelia", de="Ich seh sie. Hoffentlich liegen nicht noch mehr im Wald.",
                 en="I see them. I hope there aren’t more in the woods.", wait=False)
    # Warten, bis „Prüfen“ die Etappe in allen Welten gelöst hat; nach jedem Lauf ein Tipp
    while objective_status("coins") != "done":
        wait_until(lambda: objective_status("coins") == "done" or (program.runs > seen and program.status in ENDED))
        seen = program.runs
        if objective_status("coins") == "done":
            break
        if len(items("coin")) == 0:
            say(None, de="Hier hat es geklappt! Drück jetzt „Prüfen“ – klappt es auch in den anderen Welten?",
                         en="It worked here! Now press “Check” – does it work in the other worlds too?")
        else:
            say("nelia", de="Es liegen noch Taler neben dem Weg. Schau bei jedem Schritt nach links und nach rechts.",
                         en="There are still coins beside the path. Look left and right at every step.")
            say(None, de="Tipp: nelia.left() und nelia.right() sagen \"coin\", wenn dort ein Taler liegt.",
                      en="Tip: nelia.left() and nelia.right() say \"coin\" when a coin lies there.")
    program.stop()
    # Hat „Prüfen“ die Etappe gelöst, ohne dass Nelia hier alle einsammelte: Orrin holt die übrigen selbst
    if len(items("coin")) > 0:
        say("orrin", de="Dein Programm findet sie alle – die übrigen hole ich selbst.", en="Your program finds them all – I will fetch the rest myself.")
        for c in items("coin"):
            remove_item(c[0], c[1])
            give(HUMAN, gold=1)
    say("orrin", de="Da sind ja meine Taler! Danke, Nelia. Jetzt muss ich erst mal den Beutel flicken.",
                 en="There are my coins! Thank you, Nelia. I’d better mend that purse.")


@on_start
def story():
    # Umschalter und „Prüfen“ starten eine Welt bei einer Etappe (world.stage): Nelia steht schon dort (world.py)
    first = STAGES.index(world.stage) if world.stage in STAGES else 0
    camera.jump_to(place("view_road") if first == 2 else place("view_ruin"))
    if first == 0:
        if world.stage is None:
            say("orrin", de="Könnt Ihr mir helfen? Mein Beutel hat ein Loch. Ich hab die halbe Tageskasse auf der Straße verloren.",
                         en="Could you help me? There’s a hole in my purse. I lost half the day’s takings on the road.")
            say("nelia", de="Dann seh ich hinter der Ruine nach. Wisst Ihr, wie ich an den Balken vorbeikomme?",
                         en="I’ll look beyond the ruin. Do you know how to get past the beams?")
            say("orrin", de="Ja, der Umweg ist jedes Mal derselbe. Ich hab ihn Euch aufgeschrieben.",
                         en="Yes, it’s the same detour every time. I’ve written it down for you.")
        program.load(PROGRAM)
        predict()
    if first <= 1:
        hedge()
    coins(first <= 1)
    victory()
