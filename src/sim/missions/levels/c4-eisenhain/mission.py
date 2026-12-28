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
    say("orrin", de="Die Kornhändler vor der Stadt haben mir erzählt, was los ist. Taran hält ihre Wagen auf. Er verlangt eine Kronenzacke von den Bergleuten.",
                 en="The grain merchants outside the town told me what’s going on. Taran’s holding up their carts. He’s demanding a shard of the crown from the miners.", look=place("town") if "town" in places() else None)
    say("nelia", de="Taran? Der Hauptmann, der Vater mitgenommen hat?",
                 en="Taran? The captain who took Father away?")
    say("orrin", de="Genau der.",
                 en="That’s him.")
    say("nelia", de="Wenn er hier ist, hat er Vater vielleicht schon zum Schloss gebracht. Und die Leute in Eisenhain können wir nicht hungern lassen.",
                 en="If he’s here, he may have taken Father to the castle already. And we can’t let the people of Eisenhain starve.")


# ---------- Mercenaries or runaway serfs ----------

@on_event("tribute", id="mercs")
def mercenaries(id):
    spawn(HUMAN, [("sword1", 2, 4), ("bow1", 2, 4)], base)
    remember("mercs")
    say("orrin", de="Vier Trupps stehen bereit. Zwei davon haben Bögen.",
                 en="Four squads are ready. Two have bows.")


@on_event("tribute", id="refugees")
def refugees(id):
    spawn_serfs(HUMAN, 8)
    give(HUMAN, wood=600, stone=400, clay=400, iron=400)
    remember("refugees")
    say("villager", de="Sind wir hier richtig bei der Prinzessin?",
                    en="Is this where we’ll find the princess?")
    say("nelia", de="Kommt rein. Könnt ihr beim Aufbau helfen?",
                 en="Come in. Can you help us build?")
    say("villager", de="Ja. Werkzeug und Eisen haben wir mitgebracht.",
                    en="Yes. We’ve brought tools and iron.")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, iron=300)
    say("miner", de="Wir schicken euch dreihundert Eisen durch den alten Stollen.",
                 en="We’re sending you three hundred iron through the old tunnel.")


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
        say("nelia", de="Seid Ihr Hauptmann Taran? Ihr habt meinen Vater vom Wetterwerk weggebracht. Den Holzfäller aus Lindgrund. Lebt er noch?",
                     en="Are you Captain Taran? You took my father away from the weatherworks. The woodcutter from Lindgrund. Is he still alive?")
        say("taran", de="Als ich ihn zum Schloss brachte, lebte er.",
                     en="He was alive when I brought him to the castle.")
        say("nelia", de="Wie komme ich zum Schloss? Und warum haltet Ihr die Kornwagen auf?",
                     en="How do I get to the castle? And why are you stopping the grain carts?")
        say("taran", de="An meiner Sperre kommt niemand vorbei, bis die Bergleute die Zacke herausgeben.",
                     en="Nobody gets past my roadblock until the miners hand over the shard.")
        say("nelia", de="Und wenn sie sich weigern?",
                     en="And if they refuse?")
        say("taran", de="Dann bleiben die Wagen hier.",
                     en="Then the carts stay here.")
        say("nelia", de="Wie lange wollt Ihr die Menschen noch hungern lassen?",
                     en="How much longer will you let these people go hungry?")
        say("taran", de="Wenn das Land endlich geeint ist, soll damit Schluss sein. Kehrt um.",
                     en="Once the land is united, that’s supposed to end. Turn back.")


@on_start
def taran_falls():
    wait_until(lambda: taran_gone or (taran_foe is not None and not taran_foe.alive))
    retreat()


def retreat():
    global taran_gone
    if taran_gone or taran_foe is None:
        return
    taran_gone = True
    # The fighter goes at once; a figure in his place finishes a talk at the roadblock and gives the order
    spot = (taran_foe.x, taran_foe.y)
    remove(taran_foe)
    leaving = npc("taranLeaving", look="hero.taran", at=spot, speaker="taran")
    say("taran", de="Rückzug!",
                 en="Fall back!")
    remove(leaving)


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
            say("taran", de="Schlagt ihr Lager, bevor es wächst!",
                         en="Strike their camp before it grows!")
        elif not taran_gone:
            say("taran", de="Noch einmal. Bleibt zusammen!",
                         en="Again. Stay together!")
        elif i < 2 and not guard_spoke:
            guard_spoke = True
            say("guard", de="Haltet die Straße, auch ohne den Hauptmann!",
                         en="Hold the road, even without the captain!")
        elif i == 2:
            say("guard", de="Ein letzter Versuch! Auf ihr Lager!",
                         en="One last try! Attack their camp!")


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
        lead = hero_of(HUMAN, "nelia") or home
        spot = find_open(lead, min_r=2, max_r=4) or lead
        guard = npc("escort", look="soldier.sword.leader", at=spot, speaker="guard")
        say("nelia", de="Wo ist der Holzfäller, den Taran vom Wetterwerk weggebracht hat?",
                     en="Where’s the woodcutter Taran took away from the weatherworks?")
        say("guard", de="Der aus Lindgrund? Der lebt. Der Hauptmann hat ihn zum Schloss gebracht.",
                     en="The one from Lindgrund? He’s alive. The captain took him to the castle.")
        remove(guard)
    say("miner", de="Die Straße ist frei! Prinzessin, kommt bitte in die Stadt!",
                 en="The road is clear! Princess, please come into town!")


@on_talk("miner")
def miner_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("miner", de="Die Prinzessin soll selbst kommen.",
                     en="The princess must come in person.")
        return
    miner.stop_talking()
    shard = True
    say("miner", de="Hier. Wir hatten sie tief im Stollen versteckt.",
                 en="Here. We hid it deep in the tunnels.")
    say("nelia", de="Ihr hättet sie gegen Korn tauschen können.",
                 en="You could have traded it for grain.")
    say("miner", de="Damit Malvor König wird? Der Mann lässt unsere Kinder hungern. Nein. Bei Euch ist sie besser aufgehoben.",
                 en="And let Malvor be king? He’s letting our children starve. No. It’s safer with you.")


# The first sign of spring
@on_start
def weeds():
    wait_until(lambda: quiet() >= 200)
    say("nelia", de="Schau, da wächst etwas.",
                 en="Look, something’s growing.")
    say("orrin", de="Unkraut.",
                 en="Weeds.")
    say("nelia", de="Grünes Unkraut, Orrin.",
                 en="Green weeds, Orrin.")
