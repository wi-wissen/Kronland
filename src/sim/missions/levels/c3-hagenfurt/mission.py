# Flow: without a castle into the valley – through the heavily guarded gate or over the frozen river in the gorge
# (a small outpost: fight it or let Orrin bribe a squad). The weatherworks stands on the island in the lake. Once it
# is destroyed, it thaws after 60 seconds – then Nelia and Orrin must stand on firm valley floor, not on the ice and
# not on the island. Hrimgar's plan fragments lie in the ruins at the valley edge. On the road to the gate Nelia learns why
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


@on_start
def arrival():
    # On the near side of the pass: close enough to be overheard, too far off to stand among Nelia's own squads.
    road = find_open(toward(nelia, place("gate"), 13), max_r=3, reachable_from=nelia) or start
    reveal(road, radius=6, seconds=60)
    governor = npc("governor", look="hero.malvor", at=road, speaker="malvor")
    escort = npc("escort", look="soldier.sword.leader", at=toward(road, place("gate"), 2), speaker="guard")
    camera.jump_to(road)
    say("malvor", de="Warum steht das Wetterwerk still?",
                  en="Why have the weatherworks stopped?", look=road)
    say("guard", de="Der Holzfäller aus Lindgrund hat das Feuer gelöscht. Hauptmann Taran ist mit ihm eben zum Thronsee aufgebrochen.",
                 en="The woodcutter from Lindgrund put out the fire. Captain Taran just left with him for Throne Lake.")
    say("malvor", de="Heizt den Ofen wieder an! Ohne das Werk endet der Winter. Dann brauchen die Dörfer bald mein Korn nicht mehr.",
                  en="Light the furnace again! Without the works, winter will end. Then the villages will soon have no need of my grain.")
    remove(governor)
    remove(escort)
    camera.jump_to(nelia)
    say("orrin", de="Hast du das gehört? Der Winter kommt von diesem Werk!",
                 en="Did you hear that? These works are causing the winter!")
    say("nelia", de="Vater muss davon gewusst haben. Deshalb hat er das Feuer gelöscht.",
                 en="Father must have known. That’s why he put out the fire.")
    say("orrin", de="Vielleicht holen wir den Transport noch ein.",
                 en="Maybe we can still catch up with them.")
    say("nelia", de="Dann läuft das Werk wieder, bevor wir zurück sind.",
                 en="Then they’ll have the works running again before we get back.")
    say("orrin", de="Wenn wir jetzt bleiben, erreichen wir den Transport nicht mehr.",
                 en="If we stay now, we’ll never catch them.")
    say("nelia", de="Ich weiß. Aber wenn wir jetzt gehen, war alles umsonst, was er getan hat.",
                 en="I know. But if we leave now, everything he did will have been for nothing.")


# ---------- On the way ----------

@on_enter(place("gorge"), who="army")
def gorge_seen(who):
    if first_time("gorge") and len(ford_guards) == 2 and gone(ford_guards) == 0 and stock("gold") >= 350:
        say("orrin", de="Zwei Trupps. Für dreihundertfünfzig Taler kämpft einer vielleicht auf unserer Seite.",
                     en="Two squads. For three hundred and fifty thalers, one might fight on our side.")


@on_enter(place("gate"), who="army")
def gate_seen(who):
    if first_time("gate") and gate_tower and gate_tower.alive and len(gate_guards) == 5 and gone(gate_guards) == 0:
        say("nelia", de="Ein Turm und fünf Trupps. Frontal kommen wir da kaum durch.",
                     en="One tower and five squads. We’ll never get through head-on.")


if "prisonSight" in places():
    @on_enter(place("prisonSight"), who="army")
    def prison_seen(who):
        if not first_time("prison"):
            return
        reveal(place("prison"), seconds=30)
        show_objective("prisoners")
        say("nelia", de="Dort halten sie Arbeiter fest. Vielleicht kennt jemand Vater.",
                     en="They’re holding workers there. Maybe someone knows Father.", look=place("prison"))


@on_objective("prisoners", "done")
def freed(id, status):
    spawn(HUMAN, "spear1", place("prison"), count=2, soldiers=3)
    remember("prisoners")
    say("nelia", de="Habt ihr hier einen Holzfäller aus Lindgrund gesehen?",
                 en="Have you seen a woodcutter from Lindgrund here?")
    say("villager", de="Ja. Bist du Nelia? Er hat uns von dir erzählt.",
                    en="Yes. Are you Nelia? He told us about you.")
    say("nelia", de="Wie geht es ihm?",
                 en="How is he?")
    say("villager", de="Er wollte, dass wir dir sagen, es geht ihm gut.",
                    en="He wanted us to tell you he’s well.")
    say("nelia", de="Und wirklich?",
                 en="And how is he really?")
    say("villager", de="Wir mussten ihn auf dem Weg zum Tor stützen.",
                    en="We had to help him walk to the gate.")


@on_enter(place("valley"), who="army")
def valley_seen(who):
    if first_time("valley") and works and works.alive:
        reveal(place("isle"), seconds=30)
        say("nelia", de="Hörst du das Brummen? Von der Insel.",
                     en="Hear that humming? From the island.", look=place("isle"))


# At the works the gate guard is called to the lake
@on_enter(place("isle"), who="army")
def alarm(who):
    if not first_time("isle") or not works or not works.alive:
        return
    attack(spawn(BANDITS, [("sword1", 2, 4), ("bow1", 1, 3)], place("gateCamp")), place("isle"))
    say("guard", de="Eindringlinge am Werk! Wache vom Tor, zum See!",
                 en="Intruders at the works! Gate guards, to the lake!")


# ---------- The weatherworks falls: the thaw ----------

@on_objective("works", "done")
def works_down(id, status):
    say("nelia", de="Das Eis knackt!",
                 en="The ice is cracking!")
    say("orrin", de="Das Werk hält den See gefroren! Runter vom Eis!",
                 en="The works are keeping the lake frozen! Get off the ice!")


@on_objective("works", "done")
def cut_off(id, status):
    wait(5)
    # They come from the land side (the ruins), not across the lake: heroes waiting on the bank turn towards them on
    # their own, and that must lead them further inland – never back onto the ice that is about to thaw
    inland = toward(place("landing"), place("ruinsArea"), 8)
    inland = find_open(inland, max_r=5) or place("ruinsArea")
    attack(spawn(BANDITS, "spear1", inland, count=2, soldiers=3), place("landing"))
    say("guard", de="Das Werk brennt! Fangt sie am Ufer ab!",
                 en="The works are on fire! Stop them at the shore!")


@on_objective("works", "done")
def thaw_soon(id, status):
    wait(THAW_AFTER - 15)
    for hero in heroes:
        if footing(hero) != "firm":
            say("orrin", de="Beeilt euch! Das Eis bricht!",
                         en="Hurry! The ice is breaking up!")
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
                 en="What?")
    say("nelia", de="Von den Bäumen. Hör mal.",
                 en="The trees. Listen.")


# The scenario's winter cycle must not resume if the plans take longer to find.
@every(1800)
def keep_summer():
    if thawed:
        set_weather("summer", 3600)


@on_objective("plans", "done")
def plans(id, status):
    say("orrin", de="Hrimgars Baupläne. Sieh mal, hier ist eine kleinere Anlage eingezeichnet. Nur für Seen und Flüsse.",
                 en="Hrimgar’s plans. Look, there’s a smaller plant drawn here. Just for lakes and rivers.")
    say("nelia", de="Heb sie auf. Wenn Vater auf der Schlossinsel ist, brauchen wir vielleicht einen Weg übers Wasser.",
                 en="Keep them. If Father’s on the castle island, we might need a way across the water.")
