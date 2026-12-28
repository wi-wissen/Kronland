# Flow: without a castle into the valley – through the heavily guarded gate or over the frozen river in the gorge
# (a small outpost: fight it or let Orrin bribe a squad). The weatherworks stands on the island in the lake. Once it
# is destroyed, it thaws after 60 seconds – then Nelia and Orrin must stand on firm valley floor, not on the ice and
# not on the island. Hrimgar's plan fragments lie in the ruins at the valley edge. At the gate Nelia learns why
# her father was taken away and chooses to finish what he started.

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
# Appears only once the camp is in sight: the objective explains the reward
objective("prisoners", lambda: (gone(prison_guards), len(prison_guards)), primary=False, hidden=True,
          de="Optional: Vertreibe die Wachen am Gefangenenlager – die Befreiten kämpfen mit dir",
          en="Optional: Drive off the guards at the prison camp – the freed prisoners will fight with you")
if "prison" in places():
    hint("prisoners", area="prison")

reveal(place("gate"), seconds=35)
camera.jump_to(place("gate"))


@on_start
def arrival():
    say("narrator", de="In Kronland hieß es, mit König Edrian sei auch der Sommer gestorben. Dabei hatte Malvor Hrimgars altes Wetterwerk wieder in Gang gesetzt. Am Tor von Hagenfurt belauschten Nelia und Orrin den Statthalter.",
                    en="They said summer had died with King Edrian. In fact, Malvor had set Hrimgar’s ancient weatherworks running again. At the gate of Hagenfurt, Nelia and Orrin overheard the governor.", look=place("gate"))
    say("malvor", de="Wer hat das Feuer gelöscht?",
                  en="Who put the fire out?")
    say("guard", de="Der Holzfäller aus Lindgrund, Herr. Hauptmann Taran hat ihn gleich mit zum Thronsee genommen.",
                 en="The woodcutter from Lindgrund, sir. Captain Taran took him along to Throne Lake.")
    say("malvor", de="Und worauf wartet ihr dann noch? Heizt den Ofen wieder an!",
                  en="Then what are you waiting for? Get that fire going again!")
    say("orrin", de="Komm, Nelia. Vielleicht können wir sie noch einholen.",
                 en="Come on, Nelia. We might still catch up with them.")
    say("nelia", de="Und während wir ihnen hinterherlaufen, heizen die hier wieder an.",
                 en="And while we’re chasing after them, the guards will get that furnace going again.")
    say("orrin", de="Du willst hierbleiben? Wir sind doch wegen deines Vaters gekommen.",
                 en="You want to stay here? We came all this way for your father.")
    say("nelia", de="Ich will ihn nach Hause holen, Orrin. Aber ich will auch, dass bei uns wieder was wächst.",
                 en="I want to take him home, Orrin. But I want things to grow there again, too.")


# ---------- On the way ----------

@on_enter(place("gorge"), who="army")
def gorge_seen(who):
    if first_time("gorge") and len(ford_guards) == 2 and gone(ford_guards) == 0 and stock("gold") >= 350:
        say("orrin", de="Nur zwei Trupps am Ausgang der Schlucht. Für 350 Taler wechselt einer davon die Seiten – glaub mir.",
                     en="Only two squads at the end of the gorge. For 350 thalers one of them will switch sides – trust me.")


@on_enter(place("gate"), who="army")
def gate_seen(who):
    if first_time("gate") and gate_tower and gate_tower.alive and len(gate_guards) == 5 and gone(gate_guards) == 0:
        say("nelia", de="Ein Turm und fünf Trupps am Tor. Da kommen wir nur mit schweren Verlusten durch.",
                     en="A tower and five squads at the gate. We’d lose a lot of people getting through there.")


if "prisonSight" in places():
    @on_enter(place("prisonSight"), who="army")
    def prison_seen(who):
        if not first_time("prison"):
            return
        reveal(place("prison"), seconds=30)
        show_objective("prisoners")
        say("nelia", de="Da drüben halten sie Leute gefangen. Vielleicht kennt einer von ihnen meinen Vater.",
                     en="They’re holding people prisoner over there. Maybe one of them knows my father.",
                     look=place("prison"))


@on_objective("prisoners", "done")
def freed(id, status):
    spawn(HUMAN, "spear1", place("prison"), count=2, soldiers=3)
    remember("prisoners")
    say("villager", de="Du bist Nelia, stimmt’s? Dein Vater hat uns erzählt, wie du aus dem Kornlager entkommen bist.",
                    en="You’re Nelia, aren’t you? Your father told us how you got out of the granary.")
    say("nelia", de="Warst du dabei, als sie ihn abgeholt haben? Hat er noch was gesagt?",
                 en="Were you there when they took him away? Did he say anything?")
    say("villager", de="Ja. Wir sollen dir sagen, dass es ihm gut geht.",
                    en="Yes. He told us to tell you he’s all right.")
    say("nelia", de="Und wie geht’s ihm wirklich?",
                 en="And how is he really?")
    say("villager", de="Auf dem Weg zum Tor mussten wir ihn stützen.",
                    en="We had to help him walk to the gate.")


@on_enter(place("valley"), who="army")
def valley_seen(who):
    if first_time("valley") and works and works.alive:
        reveal(place("isle"), seconds=30)
        say("nelia", de="Hörst du das Brummen? Das kommt von der Insel.",
                     en="Hear that humming? It’s coming from the island.",
                     look=place("isle"))


# At the works the gate guard is called to the lake
@on_enter(place("isle"), who="army")
def alarm(who):
    if not first_time("isle") or not works or not works.alive:
        return
    attack(spawn(BANDITS, [("sword1", 2, 4), ("bow1", 1, 3)], place("gateCamp")), place("isle"))
    say("guard", de="Alarm! Eindringlinge am Werk! Wache vom Tor, zum See!",
                 en="Alarm! Intruders at the works! Gate guard, to the lake!")


# ---------- The weatherworks falls: the thaw ----------

@on_objective("works", "done")
def works_down(id, status):
    say("nelia", de="Orrin, das Eis knackt!",
                 en="Orrin, the ice is cracking!")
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


# The scenario's winter cycle must not resume if the plans take longer to find.
@every(1800)
def keep_summer():
    if thawed:
        set_weather("summer", 3600)


@on_objective("plans", "done")
def plans(id, status):
    say("orrin", de="Nelia, das sind Hrimgars Baupläne! Damit könnten wir selbst den Winter rufen.",
                 en="Nelia, these are Hrimgar’s plans! We could bring on winter ourselves.")
    say("nelia", de="Dann kommen wir übers Eis bis zu Malvors Schloss.",
                 en="Then we can cross the ice to Malvor’s castle.")
