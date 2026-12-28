# Flow: without a castle into the valley – through the heavily guarded gate or over the frozen river in the gorge
# (a small outpost: fight it or let Orrin bribe a squad). The weatherworks stands on the island in the lake. Once it
# is destroyed, it thaws after 60 seconds – then Nelia and Orrin must stand on firm valley floor, not on the ice and
# not on the island. Hrimgar's plan fragments lie in the ruins at the valley edge. At the start Malvor inspects the
# gate: Nelia hears that he takes her father along to the Throne Lake – they just miss him.

THAW_AFTER = 60       # seconds between the fall of the weatherworks and the thaw
thaw_from = None      # time the weatherworks fell
thawed = False        # the thaw is over and both stood on firm ground
seen = []             # sights already commented on


def gone(units):
    """How many of these troops are no longer against us (fallen or switched to our side)?"""
    n = 0
    for unit in units:
        if not unit.alive or unit.owner == HUMAN:
            n += 1
    return n


def first_time(sight):
    """True the first time a sight is reached."""
    if sight in seen:
        return False
    seen.append(sight)
    return True


def footing(hero):
    """Where does a hero stand at the thaw? "ice" (water), "island" or "firm"."""
    if world.is_water(hero.x, hero.y):
        return "ice"
    if (hero.x - isle.x) ** 2 + (hero.y - isle.y) ** 2 <= (isle.r + 1) ** 2:
        return "island"
    return "firm"


# ---------- Objectives (in the order of the objectives panel) ----------

objective("works", lambda: works is not None and not works.alive,
          de="Zerstöre das Wetterwerk auf der Insel",
          en="Destroy the weatherworks on the island")
if works:
    hint("works", entity=works)
objective("escape", lambda: (min(THAW_AFTER, int(time() - thaw_from)), THAW_AFTER, thawed), hidden=True, clock=True,
          de="Tauwetter! Bring Nelia und Orrin auf festen Talboden – runter vom Eis und von der Insel",
          en="Thaw! Get Nelia and Orrin onto firm valley ground – off the ice and off the island")
hint("escape", area="landing")
objective("plans", lambda: len(figures_near(place("ruinsArea"), place("ruinsArea").r, kind="hero", side="own")) > 0,
          de="Sichere Hrimgars Bauplan-Bruchstücke in den Ruinen am Talrand",
          en="Secure Hrimgar’s plan fragments in the ruins at the valley edge")
objective("heroes", lambda: alive(heroes) > 0, hold=True,
          de="Nelia und Orrin dürfen nicht beide fallen",
          en="Nelia and Orrin must not both fall")
# Appears only once the camp is in sight: then Nelia says what it is for
objective("prisoners", lambda: (gone(prison_guards), len(prison_guards)), primary=False, hidden=True,
          de="Optional: Vertreibe die Wachen am Gefangenenlager – die Befreiten kämpfen mit dir",
          en="Optional: Drive off the guards at the prison camp – the freed prisoners will fight with you")
if "prison" in places():
    hint("prisoners", area="prison")

reveal(place("gate"), seconds=20)
camera.jump_to(place("gate"))


@on_start
def arrival():
    # Overheard at the gate: Malvor in person, and where Nelia's father goes
    say("malvor", de="Wie viel Holz liegt noch am Werk?",
                  en="How much wood is left at the works?")
    say("guard", de="Für drei Tage, Herr. Der eine aus Lindgrund hackt neuerdings so langsam.",
                 en="Three days’ worth, sir. The one from Lindgrund has got awfully slow lately.")
    say("malvor", de="Dann nehme ich ihn mit an den Thronsee. Da kann ich ihm zusehen.",
                  en="Then I’ll take him along to the Throne Lake. I can watch him there.")
    say("nelia", de="Das ist er. Orrin, die reden von meinem Vater.",
                 en="That’s him. Orrin, they’re talking about my father.")
    say("orrin", de="Siehst du die goldene Kette? Malvor hat selbst schon eine Zacke.",
                 en="See that gold chain? Malvor already has a shard of his own.")
    say("nelia", de="Fünf Jahre lang haben wir geglaubt, mit dem König sei der Sommer gestorben. Dabei reicht es, wenn wir diese Maschine abstellen.",
                 en="For five years we thought summer died with the king. And all we have to do is stop that machine.")
    say("orrin", de="Dann lass uns einen Weg ins Tal suchen. Mit deinem Weitblick kannst du bis in die Schlucht sehen.",
                 en="Then let’s find a way in. Your farsight should reach right into the gorge.")


# ---------- On the way ----------

@on_enter(place("gorge"), who="army")
def gorge_seen(who):
    if first_time("gorge"):
        say("orrin", de="Nur zwei Trupps am Ausgang der Schlucht. Für 350 Taler wechselt einer davon die Seiten – glaub mir.",
                     en="Only two squads at the end of the gorge. For 350 thalers one of them will switch sides – trust me.")


@on_enter(place("gate"), who="army")
def gate_seen(who):
    if first_time("gate"):
        say("nelia", de="Ein Turm und fünf Trupps am Tor. Da kommen wir nur mit schweren Verlusten durch.",
                     en="A tower and five squads at the gate. We’d lose a lot of people getting through there.")


if "prisonSight" in places():
    @on_enter(place("prisonSight"), who="army")
    def prison_seen(who):
        if not first_time("prison"):
            return
        reveal(place("prison"), seconds=30)
        show_objective("prisoners")
        say("nelia", de="Da sitzen Leute hinter einem Zaun. Wenn wir die Wachen verjagen, kommen die bestimmt mit.",
                     en="There are people sitting behind a fence. If we chase off the guards, I bet they’ll come with us.",
                     look=place("prison"))


@on_objective("prisoners", "done")
def freed(id, status):
    spawn(HUMAN, "spear1", place("prison"), count=2, soldiers=3)
    remember("prisoners")
    say("villager", de="Du musst Nelia sein. Dein Vater hat uns erzählt, dass du entkommen bist.",
                    en="You must be Nelia. Your father told us you got away.")
    say("nelia", de="Hat er die ganze Zeit für Malvor Holz gehackt?",
                 en="Has he been cutting timber for Malvor all this time?")
    say("villager", de="Ja. Aber er hat uns gezeigt, wie wir nasses Holz unter das trockene mischen. Manchmal ging das Feuer sogar aus.",
                    en="Yes. But he showed us how to slip wet wood in among the dry logs. Sometimes the fire went out altogether.")
    say("orrin", de="Zwei Trupps Speerträger mehr. Die können wir am Wetterwerk gut gebrauchen.",
                 en="Two more squads of spearmen. We can put them to good use at the weatherworks.")


@on_enter(place("valley"), who="army")
def valley_seen(who):
    if first_time("valley"):
        reveal(place("isle"), seconds=30)
        say("nelia", de="Da, mitten im See. Hörst du, wie das brummt? Und das Eis geht bis hin.",
                     en="There, in the middle of the lake. Can you hear it humming? And the ice goes all the way.",
                     look=place("isle"))


# At the works the gate guard is called to the lake
@on_enter(place("isle"), who="army")
def alarm(who):
    if not first_time("isle"):
        return
    attack(spawn(BANDITS, [("sword1", 2, 4), ("bow1", 1, 3)], place("gateCamp")), place("isle"))
    say("guard", de="Alarm! Eindringlinge am Werk! Wache vom Tor, zum See!",
                 en="Alarm! Intruders at the works! Gate guard, to the lake!")


# ---------- The weatherworks falls: the thaw ----------

@on_objective("works", "done")
def works_down(id, status):
    say("nelia", de="Es ist still. Hörst du? Das Brummen ist weg … und das Eis knackt.",
                 en="It’s quiet. Hear that? The humming is gone … and the ice is cracking.")
    say("orrin", de="Runter vom See! In einer Minute ist das hier Wasser!",
                 en="Off the lake! In a minute this will all be water!")


@on_objective("works", "done")
def cut_off(id, status):
    wait(5)
    # They come from the land side (the ruins), not across the lake: heroes waiting on the bank turn towards them on
    # their own, and that must lead them further inland – never back onto the ice that is about to thaw
    inland = toward(place("landing"), place("ruinsArea"), 8)
    inland = find_open(inland, max_r=5) or place("ruinsArea")
    attack(spawn(BANDITS, "spear1", inland, count=2, soldiers=3), place("landing"))
    say("guard", de="Das Werk brennt! Fangt sie am Ufer ab, bevor sie entkommen!",
                 en="The works is burning! Catch them at the shore before they escape!")


@on_objective("works", "done")
def thaw_soon(id, status):
    wait(THAW_AFTER - 15)
    for hero in heroes:
        if footing(hero) != "firm":
            say("orrin", de="Das Eis bricht! Beeilt euch!",
                         en="The ice is breaking up! Hurry!")
            return


@on_objective("works", "done")
def thaw(id, status):
    global thaw_from, thawed
    thaw_from = time()
    show_objective("escape")
    wait(THAW_AFTER)
    # Whoever stands on the ice or on the island now loses
    for hero in heroes:
        where = footing(hero)
        if where != "firm":
            defeat(where)
            return
    set_weather("summer", 3600)
    thawed = True
    say("nelia", de="Es tropft.",
                 en="It’s dripping.")
    say("orrin", de="Was?",
                 en="What is?")
    say("nelia", de="Von den Bäumen. Hör mal. Es tropft.",
                 en="The trees. Listen. They’re dripping.")


@on_objective("plans", "done")
def plans(id, status):
    say("orrin", de="Nelia, das sind Hrimgars Baupläne! Damit könnten wir selbst den Winter rufen.",
                 en="Nelia, these are Hrimgar’s plans! We could bring on winter ourselves.")
    say("nelia", de="Dann kommen wir übers Eis bis zu Malvors Schloss.",
                 en="Then we can cross the ice to Malvor’s castle.")
