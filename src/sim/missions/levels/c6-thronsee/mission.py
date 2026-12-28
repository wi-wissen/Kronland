# Flow: research up to the weather plant (or buy the knowledge through Orrin), freeze the Throne Lake, cross the ice.
# Malvor's own weather plant follows the same rules as ours: it charges like three weather technicians, and with a full
# charge he thaws the lake as soon as our people stand on the ice – afterwards he has to recharge and wait. From the
# bank archers and cannons hit it.
# The turning point is played on the island: when the first of our people set foot on it, Malvor sends his reserve to
# the wood yard, and Orrin, guiding the stragglers, falls through the ice (whoever gets to him in time saves him). When
# Nelia reaches her father, Malvor's soldiers hear that his granaries are empty – and turn round.
# What the player did in earlier missions counts here (remembered): who comes to help, and what the scholars charge.

MALVOR_CHARGE = 30    # energy per 5 seconds: three weather technicians
RESCUE = 75           # seconds Orrin holds out in the water
frozen = False        # the lake has frozen once
recruited = 0         # own troops trained since the start
thawed_once = False   # Malvor has thawed the lake once
landed = False        # our people have set foot on the island in winter
reserve = []          # Malvor's last troops, sent to the wood yard when we land
orrin_ice = None      # Orrin in the water, as long as nobody has reached him
orrin_state = "well"  # "well", "ice", "saved", "lost"
called = False        # everybody has heard Orrin call for help
fell_at = 0           # when he broke through (seconds)
turned = False        # Nelia has reached her father: Malvor's soldiers have changed sides


def plant_up():
    """Does Malvor's weather plant still stand?"""
    return malvor_plant is not None and malvor_plant.alive


def on_ice():
    """Do our people (troops, heroes, serfs) stand on the frozen lake around the castle or around the works island?"""
    if weather() != "winter":
        return False
    near = figures_near(isle, radius=isle.r + 7, side="own") + figures_near(place("worksIsle"), radius=place("worksIsle").r + 6, side="own")
    for figure in near:
        if figure.kind != "worker" and world.is_water(figure.x, figure.y):
            return True
    return False


# ---------- Objectives (in the order of the objectives panel) ----------

objective("plant", lambda: (count("weatherPlant"), 1),
          de="Baue ein Wetterkraftwerk (Forschung: erst Wettervorhersage, dann Meteorologie)",
          en="Build a weather plant (research: first Weather Forecast, then Meteorology)")
objective("freeze", lambda: frozen,
          de="Lass den Thronsee zufrieren",
          en="Make the Throne Lake freeze")
objective("father", lambda: turned,
          de="Bring Nelia zu ihrem Vater auf dem Holzplatz vor dem Schloss",
          en="Bring Nelia to her father on the wood yard in front of the castle")
hint("father", area="woodYard")
objective("castle", lambda: hq(ENEMY) is None,
          de="Erobere das Inselschloss",
          en="Take the island castle")
objective("rescue", lambda: (min(RESCUE, int(time() - fell_at)), RESCUE, orrin_state == "saved"), primary=False, hidden=True, clock=True,
          de="Zieh Orrin aus dem Eis: Schick irgendwen hin, schnell",
          en="Pull Orrin out of the ice: send anyone, quickly")
hint("rescue", area="crack")
# The bar shows Malvor's charge as long as his plant stands
objective("malvorPlant", lambda: (stock("energy", ENEMY), 1000, False) if plant_up() else (1, 1, True), primary=False,
          de="Optional: Zerstöre Malvors Wetterkraftwerk (Balken: seine Ladung)",
          en="Optional: Destroy Malvor’s weather plant (bar: its charge)")
objective("tower", lambda: tower is not None and not tower.alive, primary=False, hidden=tower is None,
          de="Optional: Zerstöre Malvors Turm am Ufer der Insel",
          en="Optional: Destroy Malvor’s tower on the island shore")
objective("army", lambda: (recruited, 8), primary=False,
          de="Optional: Stelle ein Heer aus 8 Truppen auf",
          en="Optional: Raise an army of 8 troops")

# Buying the scholars' knowledge is possible, but costs the economy of a while (own research stays cheaper). The
# merchant of Beaucroix beats the price down for whoever paid Orrin's clay debt in mission 2.
offer("scholars", {"gold": 1500 if remembered("c2", "clay") else 1800, "sulfur": 400},
      de="Wissen der Gelehrten kaufen: Wettervorhersage und Meteorologie",
      en="Buy the scholars’ knowledge: Weather Forecast and Meteorology")
reveal(isle, seconds=40)
reveal(place("worksIsle"), radius=9, seconds=60)
camera.jump_to(isle)


@on_start
def arrival():
    say("malvor", de="Vier Zacken, Nelia. Bring sie mir, und dein Vater kann heim.",
                  en="Four shards, Nelia. Bring them to me and your father can go home.", look=isle)
    say("nelia", de="Ich hol ihn selbst. Und die fünfte Zacke gleich mit.",
                 en="I’ll come and get him myself. And the fifth shard too.")
    say("orrin", de="Und wenn wir den See zufrieren lassen, Taran? Kann Malvor uns dann noch aufhalten?",
                 en="What if we freeze the lake, Taran? Can Malvor still stop us?")
    say("taran", de="Ja. Siehst du das Kraftwerk auf der kleinen Insel? Damit kann er uns das Eis unter den Füßen wegtauen.",
                 en="Yes. See that plant on the little island? He can use it to melt the ice under our feet.", look=place("worksIsle"))
    say("orrin", de="Kommen wir mit unseren Bögen so weit?",
                 en="Can our bows reach that far?")
    say("taran", de="Ja, wenn wir die Schützen direkt ans Ufer stellen.",
                 en="Yes, if we put the archers right on the shore.")


@on_event("tribute", id="scholars")
def scholars(id):
    give_tech(HUMAN, "weatherForecast", "meteorology")
    say("scholar", de="Wir haben Hrimgars Pläne ergänzt. Ihr könnt mit dem Bau beginnen.",
                   en="We’ve filled in the gaps in Hrimgar’s plans. You can start building.")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, gold=500)
    say("taran", de="Acht Trupps. Das reicht, um den Holzplatz zu halten.",
                 en="Eight squads. Enough to hold the wood yard.")


# Show the controls when the plant is ready.
@on_objective("plant", "done")
def plant_built(id, status):
    message(de="Sobald das Wetterkraftwerk aufgeladen ist, wähle es aus und rufe den Winter.",
            en="Once the weather plant is charged, select it and call for winter.")


# ---------- Who comes to help: the earlier missions ----------

def from_lindgrund():
    if remembered("c1", "neighbors"):
        spawn_serfs(HUMAN, 3)
        give(HUMAN, wood=500)
        say("elderNeighbor", de="Nelia, aus dem Nachbardorf von Lindgrund kommen drei Helfer mit Holz für euch.",
                     en="Nelia, three of us have come from the village next to Lindgrund with timber for you.")


def from_the_market():
    # Only as long as nobody has paid the scholars
    if researched("meteorology"):
        return
    if remembered("c2", "clay"):
        say("merchant", de="Orrin, du hast Wort gehalten und den Lehm geliefert. Dafür hab ich euch bei den Gelehrten einen besseren Preis ausgehandelt.",
                        en="Orrin, you kept your word and delivered the clay. I’ve got you a better price with the scholars.")
    else:
        say("merchant", de="Achthundert Lehm, Orrin. Ich warte noch. Bei den Gelehrten zahlst du voll.",
                        en="Eight hundred clay, Orrin. I’m still waiting. The scholars will charge you full price.")


def from_the_river_woods():
    if remembered("c2", "bought") and not remembered("c2", "stormedAfterPurchase", False):
        spawn(HUMAN, "sword1", base, count=2, soldiers=4)
        say("bandit", de="Orrin, du hast uns damals einen guten Preis gezahlt. Heute kämpfen zwei meiner Trupps für dich.",
                      en="Orrin, you paid us fairly back then. Today two of my squads will fight for you.")
    else:
        say("taran", de="Im Flusswald gibt es Räuber. Die könnten helfen.",
                     en="There are robbers in the river woods. They could help.")
        say("nelia", de="Wir haben ihr Lager gestürmt. Von denen kommt keiner mehr.",
                     en="We stormed their camp. They won’t be coming.")


def from_the_valley():
    if remembered("c3", "prisoners"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("villager", de="Ihr habt uns am Wetterwerk befreit. Jetzt helfen wir euch, den Holzfäller rauszuholen.",
                        en="You freed us at the weatherworks. Now we’ll help you get the woodcutter out.")


def from_eisenhain():
    if remembered("c4", "refugees"):
        spawn_serfs(HUMAN, 6)
        give(HUMAN, iron=400)
        say("villager", de="Ihr habt uns in Eisenhain aufgenommen. Wir haben euch Eisen mitgebracht.",
                        en="You took us in at Eisenhain. We’ve brought you iron.")
    elif remembered("c4", "mercs", False):
        offer("mercs", {"gold": 400},
              de="Die Söldner aus Eisenhain anheuern (2 Trupps)",
              en="Hire the mercenaries from Eisenhain (2 squads)")
        say("taran", de="Die Söldner aus Eisenhain sind da. Sie wollen vierhundert Taler.",
                     en="The mercenaries from Eisenhain are here. They want four hundred thalers.")
    else:
        give(HUMAN, sulfur=300)
        say("miner", de="Aus Eisenhain kommt Schwefel für eure Kanonen.",
                     en="We’re sending sulphur from Eisenhain for your cannons.")


@on_event("tribute", id="mercs")
def hired(id):
    spawn(HUMAN, "sword1", base, count=2, soldiers=4)


def from_morvale():
    if remembered("c5", "moorbrook"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("elderErlenhof", de="Beide Höfe in Moorbrook stehen noch. Die Speerträger können euch am See helfen.",
                     en="Both farms in Moorbrook are safe. The spearmen can help you at the lake.")
    else:
        say("elderErlenhof", de="Von Moorbrook kommt keiner, Nelia. Die bauen noch auf.",
                     en="Nobody’s coming from Moorbrook, Nelia. They’re still rebuilding.")


@on_start
def helpers():
    for minute, arrive in [(1, from_the_market), (3, from_lindgrund), (6, from_the_river_woods), (10, from_the_valley), (14, from_eisenhain), (18, from_morvale)]:
        # whoever is quick meets them all before the assault: with the first frost they hurry
        wait_until(lambda: time() >= minute * 60 or frozen)
        if orrin_state == "well" and not landed:
            wait_until(lambda: quiet() >= 6)
            if not landed:
                arrive()


# ---------- Winter on the lake ----------

@on_start
def lake_frozen():
    global frozen
    wait_until(lambda: weather() == "winter")
    frozen = True
    # Do not queue a crossing order behind a conversation if the crossing is already over by then.
    wait_until(lambda: quiet() >= 10 or landed or weather() != "winter")
    if landed or weather() != "winter":
        return
    # Taran only warns of Malvor's plant while it still stands
    if plant_up():
        say("taran", de="Der See trägt. Aber sein Kraftwerk steht noch. Ist es voll, taut er, sobald wir auf dem Eis sind.",
                     en="The lake holds. But his plant’s still up. Once it’s full, he thaws as soon as we’re on the ice.",
                     look=place("worksIsle"))
        if plant_up() and weather() == "winter":
            say("nelia", de="Dann nehmen wir das Kraftwerk vom Ufer aus unter Beschuss.",
                         en="Then let’s fire on the plant from the shore.")
    else:
        say("taran", de="Der See trägt. Sein Kraftwerk ist Schutt. Los.",
                     en="The lake holds. His plant is rubble. Go.",
                     look=isle)


# ---------- The assault: Malvor's reserve, and Orrin on the ice ----------

@on_start
def landing():
    global landed, reserve
    wait_until(lambda: weather() == "winter" and len(figures_near(isle, isle.r, kind="troop", side="own") + figures_near(isle, isle.r, kind="hero", side="own")) > 0)
    landed = True
    # Nelia may have slipped through to her father already: then there is nobody left who would follow Malvor
    if not turned and hq(ENEMY) is not None:
        reserve = spawn(ENEMY, [("sword1", 3, 4), ("bow1", 1, 4)], toward(place("woodYard"), castle, 3))
        attack(reserve, place("woodYard"))
    orrin_falls()
    if reserve and not turned and castle.alive:
        say("malvor", de="Die Reserve. Alle. Zum Holzplatz.",
                      en="The reserve. All of them. To the wood yard.")


def orrin_falls():
    global orrin_ice, orrin_state, fell_at, called
    trader = hero_of(HUMAN, "orrin")
    if trader is None:
        return
    remove(trader)
    # Where the fewest of ours are near: somebody has to turn back for him
    best = None
    for spot in cracks:
        near = 30
        for figure in figures_near(spot, radius=30, side="own"):
            near = min(near, int(distance(figure, spot)))
        if best is None or near > best:
            best = near
            make_place("crack", spot.x, spot.y, 2)
    say("narrator", de="Als die Ersten die Insel erreichten, suchte Orrin für die Nachzügler einen sicheren Weg übers Eis.",
                    en="As the first of them reached the island, Orrin went looking for a safe way across the ice for those still behind.", look=place("crack"))
    # The crossing may have ended while another conversation was still playing.
    if weather() == "winter":
        orrin_ice = npc("orrinIce", look="hero.orrin", at=place("crack"), speaker="orrin", in_water=True)
        orrin_state = "ice"
        reveal(place("crack"), radius=6, seconds=RESCUE)
        camera.jump_to(place("crack"))
        say("orrin", de="Nelia! Das Eis gibt nach!",
                     en="Nelia! The ice is giving way!")
    say("taran", de="Der Händler ist eingebrochen! Da hinten!",
                 en="The merchant’s gone through! Over there!")
    if orrin_ice is None or weather() != "winter":
        lose_orrin()
        return
    # The clock starts when the player knows what has happened
    fell_at = time()
    show_objective("rescue")
    called = True
    say("nelia", de="Helft ihm! Er kann sich nicht mehr halten!",
                 en="Help him! He can’t hold on!")


# Tapping on him sends a hero there; whoever of ours stands next to him pulls him out (orrin_in_the_water)
@on_talk("orrinIce")
def pull_out(visitor):
    pass


@every(0.5)
def orrin_in_the_water():
    if orrin_state != "ice" or not called:
        return
    if weather() != "winter":
        lose_orrin()
    elif len(figures_near(place("crack"), radius=3, side="own")) > 0:
        save_orrin()
    elif time() >= fell_at + RESCUE:
        lose_orrin()


def lose_orrin():
    global orrin_state
    orrin_state = "lost"
    if orrin_ice is not None:
        remove(orrin_ice)
    if objective_status("rescue") == "active":
        fail("rescue")
    ending("orrinLost")
    say("taran", de="Er ist weg.",
                 en="He’s gone.")
    say("nelia", de="Orrin? Hörst du mich noch?",
                 en="Orrin? Can you hear me?")


def save_orrin():
    global orrin_state
    orrin_state = "saved"
    remove(orrin_ice)
    say("orrin", de="Wo ist Nelia?",
                 en="Where’s Nelia?")
    say("taran", de="Sie ist hier am See. Bleib wach, Orrin. Hörst du mich?",
                 en="She’s here at the lake. Stay awake, Orrin. Can you hear me?")


# ---------- The turning point: Nelia reaches her father ----------

@on_talk("father")
def father_talk(visitor):
    if visitor.name == "taran":
        say("father", de="Wohin bringt Ihr mich diesmal, Hauptmann?",
                      en="Where are you taking me this time, Captain?")
        say("taran", de="Nach Hause. Ich bin mit Eurer Tochter hier.",
                     en="Home. I came here with your daughter.")
        say("father", de="Mit Nelia? Wo ist sie denn?",
                      en="With Nelia? Where is she?")
        return
    if visitor.name != "nelia":
        say("father", de="Ist Nelia bei Euch? Könnt Ihr sie zu mir bringen?",
                      en="Is Nelia with you? Could you bring her to me?")
        return
    father.stop_talking()
    say("nelia", de="Papa.",
                 en="Dad.")
    say("father", de="Da bist du ja. Hast du gegessen?",
                  en="There you are. Have you eaten?")
    say("nelia", de="Ja, Papa. Und du?",
                 en="Yes, Dad. Have you?")
    if hq(ENEMY) is None:
        say("father", de="Ja, mach dir keine Sorgen um mich.",
                      en="Yes, don’t worry about me.")
        turn()
    else:
        say("father", de="Ein bisschen Brei. Ich war heute früh im Speicher. Da sind noch drei Säcke Korn, für die ganze Insel.",
                      en="A little porridge. I was in the granary this morning. Three sacks of grain left for the whole island.")
        say("guard", de="Drei? Mir allein hat Malvor vier versprochen!",
                     en="Three? Malvor promised me four!")
        say("father", de="Dann geh und schau nach. Der Speicher ist offen.",
                      en="Go and see for yourself. The granary’s open.")
        turn()
        say("guard", de="Männer, wir lassen uns nicht länger hinhalten. Zum Schloss!",
                     en="Men, we’ve waited long enough. To the castle!")
    say("father", de="Hast du das Gold unter der Linde gefunden?",
                  en="Did you find the gold under the lime tree?")
    say("nelia", de="Ja. Papa, wusstest du, dass es ein Stück von der Königskrone war?",
                 en="Yes. Father, did you know it was a piece of the royal crown?")
    say("father", de="Von der Krone? Ich hab’s nach dem Sturz im Schutt unter dem Turm gefunden. Ich dachte, du könntest dir ein Haus davon kaufen.",
                  en="The crown? I found it in the rubble below the tower after the fall. I thought it might buy you a house.")


def turn():
    """Malvor's people on the island hear that the granaries are empty: soldiers and serfs join us, the tower too."""
    global turned
    turned = True
    if tower is not None and tower.alive:
        x, y = tower.x, tower.y
        remove(tower)
        place_building(HUMAN, "tower", (x, y), radius=2, level=1, margin=0)
    convert(figures_near(isle, radius=isle.r + 3, kind="serf", side="enemy"), HUMAN)
    soldiers = figures_near(isle, radius=isle.r + 3, kind="troop", side="enemy") + [t for t in reserve if t.alive and t.owner == ENEMY]
    convert(soldiers, HUMAN)
    if castle.alive:
        attack(soldiers, castle)



# ---------- Malvor's weather plant: the same rules as ours ----------

@every(5)
def malvor_charges():
    if plant_up():
        give(ENEMY, energy=MALVOR_CHARGE)


# If our people stand on the ice and he is ready (charge, waiting time), he thaws the lake – the same command as ours.
# Checked every tick: whoever steps onto the ice is seen at once.
@every(0.1)
def malvor_thaws():
    global thawed_once
    if not plant_up() or not on_ice() or not malvor_plant.can_change_weather("summer"):
        return
    malvor_plant.change_weather("summer")
    first = not thawed_once
    thawed_once = True
    say("malvor", de="Tauwetter!",
                  en="Thaw!")
    if first:
        say("taran", de="Jetzt muss Malvor wieder laden. Friert den See ein, sobald unser Kraftwerk bereit ist!",
                     en="Now Malvor has to recharge. Freeze the lake as soon as our plant is ready!")


@on_objective("malvorPlant", "done")
def plant_destroyed(id, status):
    say("taran", de="Das Kraftwerk ist zerstört! Jetzt kann Malvor den See nicht mehr auftauen.",
                 en="The plant’s down! Malvor can’t melt the ice under us now.")


# ---------- Malvor's guard from Hagenfurt ----------

# Milestone: weather research started to pay off (or bought) – at the latest after 10 minutes; then every 5 minutes,
# until his soldiers know that there is nothing left to be paid with
@on_start
def raids():
    wait_until(lambda: researched("weatherForecast") or time() >= 600)
    # knowledge bought in the first minute: still time to put up a guard
    wait_until(lambda: time() >= 240)
    first = time()
    n = 0
    while not turned:
        wait_until(lambda: turned or time() >= first + 300 * n)
        if turned:
            return
        n += 1
        attack(spawn(ENEMY, [("sword1", 2, 4), ("bow1", 1, 4)], place("northGate")), base)
        # Malvor announces his guard once – the same sentence every five minutes for forty minutes wears thin
        if n > 1 or not castle.alive:
            continue
        say("malvor", de="Schickt die Garde über Land. Noch sind das da unten wenige.",
                      en="Send the guard round by land. There are still only a few of them down there.")


@on_start
def castle_hurt():
    wait_until(lambda: castle.alive and castle.hp * 2 < castle.max_hp)
    say("malvor", de="Ich habe vierhundert Leute durch fünf Winter gebracht! Ich kenne jeden mit Namen!",
                  en="I brought four hundred people through five winters! I know every one by name!")
    say("nelia", de="Du hast die Winter gemacht.",
                 en="You made the winters.")


# ---------- The castle falls: Malvor's last words before the epilogue ----------
@on_objective("castle", "done")
def castle_fallen(id, status):
    say("malvor", de="Hier hast du die fünfte Zacke. Und wie willst du jetzt all die Leute satt kriegen?",
                  en="Here’s the fifth shard. Now how are you going to feed all these people?")
    say("nelia", de="Die Bauern haben schon gesät, Malvor. Diesmal lassen wir den Sommer kommen.",
                 en="The farmers have already sown their fields, Malvor. This time we’ll let summer come.")


# The sound locates the wood yard. From across the lake, Taran cannot tell who is there.
@on_start
def chopping():
    wait_until(lambda: quiet() >= 200 and weather() != "winter")
    if landed or turned:
        return
    say("nelia", de="Hörst du das? Da drüben am Schloss hackt jemand Holz.",
                 en="Do you hear that? Someone’s chopping wood over by the castle.")
    say("taran", de="Das könnte dein Vater sein. Genau da hab ich ihn hingebracht.",
                 en="It could be your father. That’s exactly where I took him.", look=place("woodYard"))
