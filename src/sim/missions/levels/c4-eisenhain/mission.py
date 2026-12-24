# Flow: break the siege of the mining town and open up iron and sulphur. Via Orrin either mercenaries (ready for
# battle at once) or runaway serfs (strengthen the economy) – one of the two. Nelia meets Captain Taran at the front
# camp; once he falls he withdraws – and lets slip that her father lives. After the siege the mine master (hard of
# hearing) hands over the third shard. The way taken (serfs or mercenaries) is remembered for the finale. Whenever
# nobody has spoken for a while, small talk fills the gap.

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
    say("orrin", de="Eisenhain. Eisen, Schwefel und eine Armee davor. In Beaucroix gab es wenigstens Fisch.",
                 en="Eisenhain. Iron, sulphur, and an army outside. At least Beaucroix had fish.",
                 look=place("town") if "town" in places() else None)
    say("nelia", de="So viele Soldaten? Gegen ein paar Bergleute?",
                 en="That many soldiers? Against a few miners?")
    say("orrin", de="Im tiefsten Stollen soll eine Zacke liegen. Die Bergleute sagen, sie wissen von nichts.",
                 en="There’s supposed to be a shard in the deepest gallery. The miners say they know nothing about it.")
    say("nelia", de="Das hat mein Vater auch gesagt.",
                 en="That’s what my father said.")
    say("orrin", de="Wir brauchen Truppen. Söldner sind teuer und kämpfen sofort. Geflohene Leibeigene sind billig und bringen Vorräte mit, aber Truppen musst du dann selbst ausbilden. Such dir eins aus, unter „Angebote“.",
                 en="We need troops. Mercenaries are expensive and fight at once. Runaway serfs are cheap and bring supplies, but then you’ll have to train the troops yourself. Pick one, under “Offers”.")


# ---------- Mercenaries or runaway serfs ----------

@on_event("tribute", id="mercs")
def mercenaries(id):
    spawn(HUMAN, [("sword1", 2, 4), ("bow1", 2, 4)], base)
    remember("mercs")
    say("orrin", de="Bezahlt. Vier Trupps, und keiner hat gefragt, gegen wen.",
                 en="Paid. Four squads, and not one of them asked against whom.")


@on_event("tribute", id="refugees")
def refugees(id):
    spawn_serfs(HUMAN, 8)
    give(HUMAN, wood=600, stone=400, clay=400, iron=400)
    remember("refugees")
    say("villager", de="Sind wir hier richtig bei der Prinzessin?",
                    en="Is this the right place for the princess?")
    say("nelia", de="Ihr seid richtig. Ich bin keine.",
                 en="It’s the right place. I’m not one.")
    say("villager", de="Macht nichts. Gibt’s Suppe?",
                    en="Never mind. Is there soup?")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, iron=300)
    say("miner", de="Ihr habt ja richtige Soldaten! Wir schieben euch Eisen durch den alten Stollen. WAS? Nein, den ALTEN!",
                 en="You’ve got proper soldiers! We’re pushing some iron through the old gallery for you. WHAT? No, the OLD one!")


# The iron pit stands: Orrin introduces research (archers)
@on_objective("iron", "done")
def research(id, status):
    show_objective("bows")
    say("orrin", de="Bogenschützen wären gut. Dafür muss eine Hochschule „Stehendes Heer“ erforschen, danach baust du einen Schießplatz. Und Bogenschützen dürfen hinten stehen. Wie ich.",
                 en="Archers would be good. A university has to research “Standing Army” first, then you build an archery range. And archers get to stand at the back. Like me.")


# ---------- Captain Taran ----------

if "siegeA" in places():
    @on_enter(place("siegeA"), who="nelia")
    def meet_taran(who):
        global met_taran
        # Taran only speaks while he is there: after his retreat the camp is just a camp
        if met_taran or taran_gone:
            return
        met_taran = True
        say("taran", de="Halt. Du bist die Prinzessin.",
                     en="Halt. You’re the princess.")
        say("nelia", de="Nelia. Aus Lindgrund.",
                     en="Nelia. From Lindgrund.")
        say("taran", de="Lindgrund. Wir hatten einen Holzfäller von da.",
                     en="Lindgrund. We had a woodcutter from there.")
        say("nelia", de="Hatten?",
                     en="Had?")
        say("taran", de="Geh nach Hause. Hier wird gekämpft.",
                     en="Go home. There’s fighting here.")
        say("nelia", de="Gegen Bergleute.",
                     en="Against miners.")
        say("taran", de="Die sollen die Zacke rausgeben. Dann gibt es Korn. So ist der Befehl.",
                     en="They hand over the shard, they get grain. Those are the orders.")


@on_start
def taran_falls():
    global taran_gone
    wait_until(lambda: taran_foe is not None and not taran_foe.alive)
    remove(taran_foe)
    taran_gone = True
    say("taran", de="Genug. Rückzug! … Du, aus Lindgrund. Dein Vater lebt.",
                 en="Enough. Fall back! … You, from Lindgrund. Your father’s alive.")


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
        elif not guard_spoke:
            guard_spoke = True
            say("guard", de="Der Hauptmann ist weg. Hat er gesagt, wir sollen aufhören? Nein? Dann los!",
                         en="The captain’s gone. Did he say to stop? No? Then off we go!")
        else:
            say("guard", de="Noch mal! Rechts war schlecht, wir probieren links!",
                         en="Again! Right was no good, let’s try left!")


def done_siege():
    return len(siege_guards) > 0 and gone(siege_guards) == len(siege_guards)


# ---------- After the siege: the mine master ----------

@on_objective("siege", "done")
def siege_broken(id, status):
    global miner
    show_objective("shard")
    if "town" in places():
        miner = npc("miner", look="worker.miner", at=place("town"), speaker="miner", owner=player("eisenhain"))
    say("miner", de="Die hauen ab! Kommt rein, Prinzessin, ich hab was für euch. Liegt uns sowieso nur im Weg.",
                 en="They’re clearing off! Come in, princess, I’ve got something for you. It’s only in our way.")


@on_talk("miner")
def miner_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("miner", de="Die Prinzessin soll selbst kommen.",
                     en="The princess should come herself.")
        return
    miner.stop_talking()
    shard = True
    say("nelia", de="Ihr habt eine Zacke gefunden?",
                 en="You found a shard?")
    say("miner", de="Hacken? Haben wir genug.",
                 en="Charred? No, no, nothing’s burnt.")
    say("nelia", de="ZACKE!",
                 en="A SHARD!")
    say("miner", de="Ach, das kalte Ding! Da stellen wir das Bier drauf. Nehmt es ruhig mit.",
                 en="Oh, the cold thing! We stand the beer on it. Go on, take it.")
    say("nelia", de="Und warum habt ihr das nicht Taran gegeben?",
                 en="So why didn’t you give it to Taran?")
    say("miner", de="Der hat nicht gefragt. Der hat belagert.",
                 en="He never asked. He besieged.")


# ---------- Small talk when nobody has spoken for a while ----------

def onions():
    if done_siege():
        return
    say("miner", de="He, ihr da draußen! Habt ihr Zwiebeln?",
                 en="Hey, you out there! Got any onions?")
    say("nelia", de="Ihr werdet belagert und wollt Zwiebeln?",
                 en="You’re under siege and you want onions?")
    say("miner", de="WAS?",
                 en="WHAT?")
    say("nelia", de="ZWIEBELN!",
                 en="ONIONS!")
    say("miner", de="Ja, gern!",
                 en="Yes, please!")


def socks():
    if done_siege():
        return
    say("orrin", de="Die haben warme Socken, drüben bei den Belagerern. Ich hab zwei Paar gekauft.",
                 en="They’ve got warm socks over there, the besiegers. I bought two pairs.")
    say("nelia", de="Vom Feind?",
                 en="From the enemy?")
    say("orrin", de="Von einem Gefreiten. Netter Kerl. Kalte Füße hat er jetzt.",
                 en="From a corporal. Nice fellow. Cold feet now, though.")


def weeds():
    say("nelia", de="Auf dem Feld da vorn kommt was hoch.",
                 en="Something’s coming up in that field.")
    say("orrin", de="Unkraut.",
                 en="Weeds.")
    say("nelia", de="Grünes Unkraut, Orrin.",
                 en="Green weeds, Orrin.")


def tea():
    if done_siege():
        return
    say("miner", de="Uns ist Schwefel in den Tee gefallen! Schmeckt nicht! Nur, dass ihr’s wisst!",
                 en="We dropped sulphur in the tea! Tastes awful! Just so you know!")


def buttons():
    say("orrin", de="Wenn das vorbei ist, verkaufe ich nur noch Knöpfe.",
                 en="When this is over I’m selling buttons and nothing else.")
    say("nelia", de="Wie viele hast du denn noch?",
                 en="How many have you got left?")
    say("orrin", de="Einen.",
                 en="One.")


def ladder():
    if done_siege():
        return
    say("guard", de="Hat einer die Leiter gesehen? Die lange?",
                 en="Has anyone seen the ladder? The long one?")
    say("miner", de="Die ist jetzt bei uns! Danke!",
                 en="We’ve got it now! Thank you!")


def snoring():
    say("orrin", de="Du schnarchst.",
                 en="You snore.")
    say("nelia", de="Das war der Stollen.",
                 en="That was the mine.")


@on_start
def small_talk():
    for scene in [onions, socks, weeds, tea, buttons, ladder, snoring]:
        wait_until(lambda: quiet() >= 200)
        scene()
