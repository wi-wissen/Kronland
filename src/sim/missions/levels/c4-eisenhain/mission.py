# Flow: break the siege of the mining town and open up iron and sulphur. Via Orrin either mercenaries (ready for
# battle at once) or runaway serfs (strengthen the economy) – one of the two. Nelia meets Captain Taran at the front
# camp. Once defeated, he withdraws. After the siege the mine master hands
# over the third shard. The way taken (serfs or mercenaries) is remembered for the finale.

shard = False     # the mine master has handed over the shard
recruited = 0     # own troops trained since the start
miner = None      # the mine master in the town (after the siege)
met_taran = False
taran_gone = False   # Taran has been beaten and has withdrawn


def gone(units):
    """How many of these troops are no longer against us (fallen or switched to our side)?"""
    n = 0
    for unit in units:
        if not unit.alive or unit.owner == HUMAN:
            n += 1
    return n


# ---------- Objectives (in the order of the objectives panel) ----------

objective("siege", lambda: (gone(siege_guards), len(siege_guards)),
          de="Brich die Belagerung von Eisenhain",
          en="Break the siege of Eisenhain")
objective("iron", lambda: (count("ironMine"), 1),
          de="Baue eine Eisengrube",
          en="Build an iron pit")
hint("iron", ui=["build-ironMine", "quick-all"], ui_until=lambda: count("ironMine", placed=True) >= 1)
objective("sulfur", lambda: (count("sulfurMine"), 1),
          de="Baue eine Schwefelgrube",
          en="Build a sulphur pit")
hint("sulfur", ui=["build-sulfurMine", "quick-all"], ui_until=lambda: count("sulfurMine", placed=True) >= 1)
objective("shard", lambda: shard, hidden=True,
          de="Sprich mit dem Bergmeister in Eisenhain",
          en="Talk to the mine master in Eisenhain")
objective("bows", lambda: researched("standingArmy"), primary=False, hidden=True,
          de="Optional: Erforsche „Stehendes Heer“ an einer Hochschule – dann bildet der Schießplatz Bogenschützen aus",
          en="Optional: Research “Standing Army” at a university – then the archery range trains archers")
hint("bows", ui=["build-university", "quick-all"], ui_until=lambda: count("university", placed=True) >= 1)
objective("army", lambda: (recruited, 4), primary=False,
          de="Optional: Bilde 4 eigene Truppen aus",
          en="Optional: Train 4 troops of your own")

# Two ways to troops, only one of them (a group)
offer("mercs", {"gold": 1400}, group="help",
      de="Söldner anheuern: 4 kampfbereite Truppen",
      en="Hire mercenaries: 4 battle-ready troops")
offer("refugees", {"gold": 400}, group="help",
      de="Geflohene Leibeigene aufnehmen: 8 Leibeigene und Vorräte",
      en="Take in runaway serfs: 8 serfs and supplies")
if "town" in places():
    reveal(place("town"), seconds=40)
    camera.jump_to(place("town"))


@on_start
def arrival():
    say("narrator", de="Seit der Schnee geschmolzen war, konnten die Bauern wieder säen. Doch in Eisenhain ließ Hauptmann Taran kein Korn durch die Tore, solange die Bergleute ihm die dritte Zacke verweigerten.",
                    en="Now that the snow had melted, the farmers could sow again. But Captain Taran refused to let any grain into Eisenhain until the miners handed over the third shard.", look=place("town") if "town" in places() else None)
    say("nelia", de="Taran ist hier? Ob er meinen Vater lebend zum Schloss gebracht hat?",
                 en="Taran’s here? I wonder if my father made it to the castle alive.")
    say("orrin", de="Das wird er uns wohl selbst sagen müssen.",
                 en="We’ll have to ask him ourselves.")


# ---------- Mercenaries or runaway serfs ----------

@on_event("tribute", id="mercs")
def mercenaries(id):
    spawn(HUMAN, [("sword1", 2, 4), ("bow1", 2, 4)], base)
    remember("mercs")
    say("orrin", de="Vier Trupps stehen bereit. Zwei davon haben Bögen.",
                 en="Four squads ready. Two of them have bows.")


@on_event("tribute", id="refugees")
def refugees(id):
    spawn_serfs(HUMAN, 8)
    give(HUMAN, wood=600, stone=400, clay=400, iron=400)
    remember("refugees")
    say("villager", de="Sind wir hier richtig bei der Prinzessin?",
                    en="Is this the right place for the princess?")
    say("nelia", de="Ja, kommt rein. Könnt ihr uns beim Aufbau helfen?",
                 en="Yes, come in. Can you help us build the camp?")
    say("villager", de="Natürlich. Wir haben sogar Werkzeug und Eisen mitgebracht.",
                    en="Of course. We even brought tools and iron.")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, iron=300)
    say("miner", de="Für eure Soldaten schicken wir euch dreihundert Eisen durch den alten Stollen.",
                 en="We’re sending three hundred iron through the old tunnel for your soldiers.")


# The optional objective explains how to unlock archers.
@on_objective("iron", "done")
def research(id, status):
    show_objective("bows")



# ---------- Captain Taran ----------

if "siegeA" in places():
    @on_enter(place("siegeA"), who="nelia")
    def meet_taran(who):
        global met_taran
        # Taran only speaks while he is there: after his retreat the camp is just a camp
        if met_taran or taran_gone or done_siege():
            return
        met_taran = True
        say("nelia", de="Hauptmann Taran! Lebt der Holzfäller aus Lindgrund noch?",
                     en="Captain Taran! Is the woodcutter from Lindgrund still alive?")
        say("taran", de="Ja. Ich hab ihn selbst zum Schloss gebracht.",
                     en="Yes. I took him to the castle myself.")
        say("taran", de="Und jetzt kehr um. Die Straße ist gesperrt.",
                     en="Now turn back. The road is closed.")
        say("nelia", de="Dann lasst wenigstens die Wagen mit dem Korn durch. Die Leute da drin hungern!",
                     en="At least let the grain carts through. People in there are starving!")
        say("taran", de="Sobald sie mir die Zacke geben. So lautet mein Befehl.",
                     en="As soon as they hand over the shard. Those are my orders.")
        say("nelia", de="Und wenn sie die gar nicht haben?",
                     en="And if they don’t have it?")
        say("taran", de="Dann hilf ihnen suchen. Ohne die Zacke darf ich keinen Wagen durchlassen.",
                     en="Then help them look. I can’t let a single cart through without that shard.")


@on_start
def taran_falls():
    wait_until(lambda: taran_gone or (taran_foe is not None and not taran_foe.alive))
    retreat()


def retreat():
    global taran_gone
    if taran_gone or taran_foe is None:
        return
    remove(taran_foe)
    taran_gone = True
    say("taran", de="Rückzug!",
                 en="Fall back!")


# Milestone: our first troop (hired or trained) – at the latest after 10 minutes. Two minutes later Taran strikes,
# then every five minutes, three times at most, as long as the siege holds.
@on_start
def sorties():
    wait_until(lambda: count("troop") > 0 or time() >= 600)
    first = time() + 120
    guard_spoke = False
    for i in range(3):
        wait_until(lambda: time() >= first + 300 * i)
        if done_siege() or "siegeB" not in places():
            return
        wave = spawn(BANDITS, "sword1", place("siegeB"), count=2, soldiers=3)
        attack(wave, base)
        # Taran only gives the order as long as he is there; after his retreat his men go on without him
        if not taran_gone and i == 0:
            say("taran", de="Schlagt das Lager dieser Prinzessin, bevor es wächst!",
                         en="Hit this princess’s camp before it grows!")
        elif not taran_gone:
            say("taran", de="Noch mal. Und diesmal zusammenbleiben.",
                         en="Again. And stay together this time.")
        elif i < 2 and not guard_spoke:
            guard_spoke = True
            say("guard", de="Haltet die Straße, auch ohne den Hauptmann!",
                         en="Hold the road, even without the captain!")
        elif i == 2:
            say("guard", de="Ein letzter Versuch! Auf ihr Lager!",
                         en="One last push! Take their camp!")


def done_siege():
    return len(siege_guards) > 0 and gone(siege_guards) == len(siege_guards)


# ---------- After the siege: the mine master ----------

@on_objective("siege", "done")
def siege_broken(id, status):
    global miner
    retreat()
    show_objective("shard")
    if "town" in places():
        miner = npc("miner", look="worker.miner", at=place("town"), speaker="miner", owner=player("eisenhain"))
    # Nelia may never have gone to the roadblock, even if Taran was defeated.
    if not met_taran:
        say("narrator", de="Nach der Schlacht erfuhr Nelia von einem der Soldaten, dass ihr Vater lebend auf der Schlossinsel angekommen war.",
                        en="After the battle, one of the soldiers told Nelia that her father had reached the castle island alive.")
    say("miner", de="Die Straße ist frei! Prinzessin, kommt zu mir in die Stadt, bitte!",
                 en="The road is clear! Princess, please come and see me in town!")


@on_talk("miner")
def miner_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("miner", de="Die Prinzessin soll selbst kommen.",
                     en="The princess should come herself.")
        return
    miner.stop_talking()
    shard = True
    say("miner", de="Hier, die dritte Zacke. Die haben wir tief unten im Stollen versteckt.",
                 en="Here’s the third shard. We hid it deep in the mine.")
    say("nelia", de="Ihr hättet sie gegen Korn tauschen können. Warum habt Ihr das nicht getan?",
                 en="You could have traded it for grain. Why didn’t you?")
    say("miner", de="Wer die Krone zusammensetzt, wird König. Soll das der Mann sein, der unsere Kinder hungern lässt?",
                 en="Whoever puts the crown together becomes king. Should that be the man who starves our children?")


# The first sign of spring
@on_start
def weeds():
    wait_until(lambda: quiet() >= 200)
    say("nelia", de="Auf dem Feld da vorn kommt was hoch.",
                 en="Something’s coming up in that field.")
    say("orrin", de="Unkraut.",
                 en="Weeds.")
    say("nelia", de="Grünes Unkraut, Orrin.",
                 en="Green weeds, Orrin.")
