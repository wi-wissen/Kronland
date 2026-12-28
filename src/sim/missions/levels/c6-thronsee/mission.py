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
called = False        # the rescue objective is open
crossing_over = False # the last words of the rescue or loss have been heard
reunited = False      # the father has explained the gold
reuniting = False      # the conversation with her father has begun
beaten = None          # Malvor as a talk figure once his castle has fallen
last_shard = False    # Malvor has handed it over
crowned = False       # the towns and villages have recognised Nelia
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
objective("crown", lambda: crowned, hidden=True,
          de="Vereine die fünf Zacken der Krone", en="Reunite the five shards of the crown")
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
    say("malvor", de="Vier Zacken, Nelia. Bring sie mir, und dein Vater darf heim.",
                  en="Four shards, Nelia. Bring them to me and your father can go home.", look=isle)
    say("nelia", de="Ich hole ihn selbst. Und die fünfte Zacke gleich mit.",
                 en="I’ll fetch him myself. And the fifth shard too.")
    say("taran", de="Der Zugang zum Schloss ist befestigt. Über den See könnten wir die Wachen umgehen.",
                 en="The approach to the castle is fortified. If we cross the lake, we could get past the guards.")
    say("orrin", de="Auf Hrimgars Plänen war eine kleinere Anlage eingezeichnet. Wenn wir Gelehrte finden, die sie bauen können, lässt sich der See gefrieren.",
                 en="Hrimgar’s plans showed a smaller plant. If we can find scholars to build it, we can freeze the lake.")
    say("taran", de="Aber seht ihr die Anlage auf der kleinen Insel? Ich kenne sie aus dem Dienst am Schloss. Damit kann Malvor das Eis wieder auftauen.",
                 en="But do you see the plant on the little island? I know it from my time at the castle. Malvor can use it to melt the ice again.", look=place("worksIsle"))
    say("orrin", de="Reichen unsere Bögen bis dorthin?",
                 en="Can our bows reach that far?")
    say("taran", de="Wenn wir die Schützen direkt ans Ufer stellen.",
                 en="If we put the archers right on the shore.")


@on_event("tribute", id="scholars")
def scholars(id):
    give_tech(HUMAN, "weatherForecast", "meteorology")
    say("scholar", de="Wir haben Hrimgars Pläne ergänzt. Die kleine Anlage reicht für den See. Ihr könnt mit dem Bau beginnen.",
                   en="We’ve filled in the gaps in Hrimgar’s plans. The small plant will do for the lake. You can start building.")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, gold=500)
    if count("troop") >= 8:
        say("taran", de="Acht Trupps. Damit können wir den Holzplatz halten.",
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
        say("elderNeighbor", de="Drei Helfer aus unserem Dorf. Wir haben Holz für euch mitgebracht.",
                             en="Three helpers from our village. We’ve brought you timber.")


def from_the_market():
    # Only as long as nobody has paid the scholars
    if researched("meteorology"):
        return
    if remembered("c2", "clay"):
        say("merchant", de="Orrin, du hast geliefert. Dafür habe ich euch bei den Gelehrten einen besseren Preis ausgehandelt.",
                        en="Orrin, you delivered the clay. So I got you a better price with the scholars.")
    else:
        say("merchant", de="Achthundert Lehm, Orrin. Ich warte noch. Bei den Gelehrten zahlst du voll.",
                        en="Eight hundred clay, Orrin. I’m still waiting. The scholars will charge you full price.")


def from_the_river_woods():
    if remembered("c2", "bought") and not remembered("c2", "stormedAfterPurchase", False):
        spawn(HUMAN, "sword1", base, count=2, soldiers=4)
        say("bandit", de="Ihr habt damals ehrlich bezahlt. Heute kämpfen zwei meiner Trupps für euch.",
                      en="You paid us fair and square. Today two of my squads will fight for you.")
    else:
        say("taran", de="Im Flusswald gibt es Räuber. Vielleicht könnten sie helfen.",
                     en="There are bandits in the river woods. Maybe they could help.")
        say("nelia", de="Wir haben ihr Lager gestürmt. Von denen kommt keiner.",
                     en="We stormed their camp. None of them will come.")


def from_the_valley():
    if remembered("c3", "prisoners"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("villager", de="Ihr habt uns am Wetterwerk befreit. Jetzt helfen wir euch, den Holzfäller herauszuholen.",
                        en="You freed us at the weatherworks. We’ll help you get the woodcutter out.")


def from_eisenhain():
    if remembered("c4", "refugees"):
        spawn_serfs(HUMAN, 6)
        give(HUMAN, iron=400)
        say("villager", de="Ihr habt uns in Eisenhain aufgenommen. Wir bringen euch Eisen.",
                        en="You took us in at Eisenhain. We’ve brought you iron.")
    elif remembered("c4", "mercs", False):
        offer("mercs", {"gold": 400},
              de="Die Söldner aus Eisenhain anheuern (2 Trupps)",
              en="Hire the mercenaries from Eisenhain (2 squads)")
        say("taran", de="Die Söldner aus Eisenhain sind da. Sie wollen vierhundert Taler.",
                     en="The mercenaries from Eisenhain are here. They want four hundred thalers.")
    else:
        give(HUMAN, sulfur=300)
        say("miner", de="Schwefel aus Eisenhain. Für eure Kanonen.",
                     en="Sulphur from Eisenhain. For your cannons.")


@on_event("tribute", id="mercs")
def hired(id):
    spawn(HUMAN, "sword1", base, count=2, soldiers=4)


def from_morvale():
    if remembered("c5", "moorbrook"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("elderErlenhof", de="Beide Höfe stehen noch. Die Speerträger aus Moorbrook kommen euch zu Hilfe.",
                             en="Both farms are still standing. The spearmen of Moorbrook are coming to help you.")
    else:
        say("elderErlenhof", de="Aus Moorbrook kommt niemand. Sie bauen ihre Höfe wieder auf.",
                             en="No one’s coming from Moorbrook. They’re rebuilding their farms.")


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
        say("taran", de="Der See trägt. Aber Malvors Anlage steht noch. Sobald sie geladen ist, kann er das Eis auftauen.",
                     en="The lake will hold. But Malvor’s plant is still there. Once it’s charged, he can melt the ice.", look=place("worksIsle"))
        if plant_up() and weather() == "winter":
            say("nelia", de="Dann nehmen wir sie vom Ufer aus unter Beschuss.",
                         en="Then we’ll fire on it from the shore.")
    else:
        say("taran", de="Der See trägt. Seine Anlage ist zerstört. Los! Bleibt auf der dicken Eisfläche.",
                     en="The lake will hold. His plant’s destroyed. Go! Stick to the thick ice.", look=isle)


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


def orrin_falls():
    global orrin_ice, orrin_state, fell_at, called, crossing_over
    trader = hero_of(HUMAN, "orrin")
    if trader is None:
        crossing_over = True
        return
    remove(trader)
    if reserve and not turned and castle.alive:
        say("malvor", de="Die Reserve! Alle zum Holzplatz!",
                      en="The reserve! Everyone to the wood yard!")
    # Where the fewest of ours are near: somebody has to turn back for him
    best = None
    for spot in cracks:
        near = 30
        for figure in figures_near(spot, radius=30, side="own"):
            near = min(near, int(distance(figure, spot)))
        if best is None or near > best:
            best = near
            make_place("crack", spot.x, spot.y, 2)
    # He is still on his feet: the figure stands there while he waves the others past
    reveal(place("crack"), radius=6, seconds=RESCUE)
    guide = npc("orrinEdge", look="hero.orrin", at=place("crack"), speaker="orrin", on_ice=True)
    say("orrin", de="Geht schon vor! Ich zeige den Nachzüglern den Weg. Hier am Rand ist das Eis dünner.",
                 en="Go on ahead! I’ll show the stragglers the way. The ice is thinner here at the edge.", look=place("crack"))
    remove(guide)
    # The crossing may have ended while another conversation was still playing.
    if weather() == "winter":
        orrin_ice = npc("orrinIce", look="hero.orrin", at=place("crack"), speaker="orrin", in_water=True)
        orrin_state = "ice"
        camera.jump_to(place("crack"))
        say("orrin", de="Nelia! Das Eis gibt nach!",
                     en="Nelia! The ice is giving way!")
    say("taran", de="Orrin ist eingebrochen! Da hinten!",
                 en="Orrin’s gone through the ice! Over there!")
    if orrin_ice is None or weather() != "winter":
        lose_orrin()
        return
    # The clock starts when the player knows what has happened
    fell_at = time()
    show_objective("rescue")
    called = True
    say("nelia", de="Helft ihm! Er kann sich nicht halten!",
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
    global orrin_state, crossing_over
    orrin_state = "lost"
    if orrin_ice is not None:
        remove(orrin_ice)
    if objective_status("rescue") == "active":
        fail("rescue")
    ending("orrinLost")
    say("taran", de="Er ist weg.",
                 en="He’s gone.")
    say("nelia", de="Orrin? Orrin!",
                 en="Orrin? Orrin!")
    crossing_over = True


def save_orrin():
    global orrin_state, crossing_over
    orrin_state = "saved"
    # Pulled out, he sits on firm ice next to whoever helped him; afterwards he is carried to safety
    helpers_near = figures_near(place("crack"), radius=3, side="own")
    remove(orrin_ice)
    dry = npc("orrinDry", look="hero.orrin", at=helpers_near[0] if helpers_near else place("crack"), speaker="orrin", on_ice=True)
    say("orrin", de="Wo ist Nelia?",
                 en="Where’s Nelia?")
    say("taran", de="Hier am See. Bleib wach, Orrin!",
                 en="Here at the lake. Stay awake, Orrin!")
    remove(dry)
    crossing_over = True


# ---------- The turning point: Nelia reaches her father ----------

@on_talk("father")
def father_talk(visitor):
    global reunited, reuniting
    # A visitor can reach the yard while Orrin is still calling for help.
    wait_until(lambda: crossing_over)
    # Several taps while he waited: the conversation takes place once
    if reuniting:
        return
    if visitor.name == "taran":
        say("father", de="Wohin bringt Ihr mich diesmal, Hauptmann?",
                      en="Where are you taking me this time, Captain?")
        say("taran", de="Nach Hause. Eure Tochter ist hier.",
                     en="Home. Your daughter’s here.")
        say("father", de="Nelia? Wo ist sie?",
                      en="Nelia? Where is she?")
        return
    if visitor.name != "nelia":
        say("father", de="Ist Nelia bei Euch? Bringt mich bitte zu ihr.",
                      en="Is Nelia with you? Please take me to her.")
        return
    reuniting = True
    father.stop_talking()
    guard = npc("yardGuard", look="soldier.sword.leader", at=find_open(father, min_r=2, max_r=4) or father, speaker="guard") if hq(ENEMY) is not None else None
    say("nelia", de="Papa.",
                 en="Dad.")
    say("father", de="Da bist du ja. Hast du gegessen?",
                  en="There you are. Have you eaten?")
    say("nelia", de="Ja, Papa. Und du?",
                 en="Yes, Dad. Have you?")
    if hq(ENEMY) is None:
        say("father", de="Ja. Mach dir keine Sorgen um mich.",
                      en="Yes. Don’t worry about me.")
    else:
        say("father", de="Ein bisschen Brei. Heute früh waren nur noch drei Säcke im Speicher. Für die ganze Insel.",
                      en="A little porridge. This morning there were only three sacks left in the granary. For the whole island.")
        say("guard", de="Drei Säcke? Uns hat Malvor Vorräte für Wochen versprochen!",
                     en="Three sacks? Malvor promised us weeks of supplies!")
        say("father", de="Geh und sieh selbst. Der Speicher ist offen.",
                      en="Go and see for yourself. The granary’s open.")
        say("guard", de="Männer! Prüft den Speicher! Wir müssen wissen, ob das stimmt.",
                     en="Men! Check the granary! We need to know if it’s true.")
        if guard is not None:
            remove(guard)
            guard = None
    say("father", de="Hast du das Gold gefunden?",
                  en="Did you find the gold?")
    say("nelia", de="Ja. Wusstest du, dass es ein Stück von Edrians Krone war?",
                 en="Yes. Did you know it was a piece of Edrian’s crown?")
    say("father", de="Nein. Ich fand es damals in den Trümmern der königlichen Kutsche. Ich dachte, du könntest dir davon ein Haus kaufen.",
                  en="No. I found it in the wreckage of the royal carriage back then. I thought it might buy you a house.")
    # Give the guards time to check the granary while Nelia and her father talk.
    if guard is not None:
        remove(guard)
    turn()
    reunited = True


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
        say("taran", de="Seine Anlage muss wieder laden. Friert den See ein, sobald unsere bereit ist!",
                     en="His plant needs to recharge. Freeze the lake as soon as ours is ready!")


@on_objective("malvorPlant", "done")
def plant_destroyed(id, status):
    say("taran", de="Die Anlage ist zerstört! Er kann den See nicht mehr auftauen.",
                 en="The plant’s destroyed! He can’t thaw the lake any more.")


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
        say("malvor", de="Schickt die Garde über den Landweg! Haltet sie vom Schloss fern!",
                      en="Send the guard overland! Keep them away from the castle!")



# The sound locates the wood yard. From across the lake, Taran cannot tell who is there.
@on_start
def chopping():
    wait_until(lambda: quiet() >= 200 and weather() != "winter")
    if landed or turned:
        return
    say("nelia", de="Hörst du das? Am Schloss hackt jemand Holz.",
                 en="Hear that? Someone’s chopping wood by the castle.")
    say("taran", de="Dort habe ich deinen Vater hingebracht.",
                 en="That’s where I took your father.", look=place("woodYard"))


# With his castle Malvor's hero is gone: a figure is brought before Nelia, wherever she is, for the end of the conversation
@every(0.5)
def malvor_before_nelia():
    global beaten
    if beaten is None and crossing_over and not last_shard and hq(ENEMY) is None and hero_of(ENEMY, "malvor") is None:
        lead = hero_of(HUMAN, "nelia") or place("woodYard")
        beaten = npc("malvorBeaten", look="hero.malvor", at=find_open(lead, min_r=2, max_r=5) or place("woodYard"), speaker="malvor")


# The castle can fall in one hit. Keep the confession and handover in one conversation in either case.
@on_start
def last_stand():
    global last_shard
    wait_until(lambda: crossing_over and (not castle.alive or castle.hp * 2 < castle.max_hp))
    say("malvor", de="Fünf Winter lang habe ich dieses Land zusammengehalten!",
                  en="I held this land together for five winters!")
    say("nelia", de="Du hast den Winter gemacht.",
                 en="You made the winter.")
    say("malvor", de="Edrian ließ die Menschen hungern. Die reichen Städte behielten ihr Korn. Er hätte nie etwas geändert.",
                  en="Edrian let people starve. The rich towns kept their grain. He’d never have changed a thing.")
    say("nelia", de="Deshalb hast du das Wetterwerk in Gang gesetzt?",
                 en="Is that why you started up the weatherworks?")
    say("malvor", de="Seine Kutsche sollte den Pass nie erreichen. Danach hätte das Land mir folgen müssen. Ein Winter hätte genügt, wenn sie nicht alle so stur gewesen wären.",
                  en="His carriage was never meant to reach the pass. The country should have followed me after that. One winter would’ve been enough if they hadn’t all been so stubborn.")
    say("nelia", de="Fünf Jahre, Malvor. Und du gibst immer noch den anderen die Schuld.",
                 en="Five years, Malvor. And you’re still blaming everyone else.")
    wait_until(lambda: hq(ENEMY) is None)
    say("nelia", de="Deine Verteidigung ist durchbrochen. Gib mir die Zacke.",
                 en="We’ve broken through your defences. Give me the shard.")
    say("malvor", de="Hier. Nimm sie. Glaubst du, die Krone macht die Speicher voll?",
                  en="Here. Take it. Do you think the crown will fill the granaries?")
    say("nelia", de="Nein. Was noch da ist, müssen wir gemeinsam verteilen. Und aus dem Süden brauchen wir Korn, bis die Felder wieder tragen.",
                 en="No. We’ll have to share what’s left. And we’ll need grain from the south until the fields yield a crop again.")
    say("malvor", de="Sie werden sich wieder streiten. Genau wie damals.",
                  en="They’ll quarrel again. Just like they did back then.")
    say("nelia", de="Dann müssen wir miteinander reden. Nicht den nächsten Winter herbeirufen.",
                 en="Then we’ll have to talk to one another. Not bring on another winter.")
    last_shard = True


# This scene is a primary objective. A fast assault cannot skip a conversation or decide Orrin’s fate.
@on_start
def coronation():
    global crowned
    wait_until(lambda: last_shard and reunited and crossing_over and frozen and objective_status("plant") == "done")
    show_objective("crown")
    npc("delegate", look="npc.elder", at=place("woodYard"), speaker="elderErlenhof")
    reveal(place("woodYard"), radius=8, seconds=30)
    camera.jump_to(place("woodYard"))
    say("elderErlenhof", de="Die Krone ist wieder ganz. Die Dörfer und Städte haben dich anerkannt, Nelia.",
                         en="The crown is whole again. The towns and villages have recognised you, Nelia.", look=place("woodYard"))
    say("nelia", de="Dann sorgen wir dafür, dass alle bis zur Ernte genug zu essen haben.",
                 en="Then let’s make sure everyone has enough to eat until harvest.")
    say("father", de="Und danach?",
                  en="And after that?")
    say("nelia", de="Danach lassen wir den Sommer kommen.",
                 en="Then we’ll let summer come.")
    crowned = True
