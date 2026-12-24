# Flow: research up to the weather plant (or buy the knowledge through Orrin), freeze the Throne Lake, cross the ice.
# Malvor's own weather plant follows the same rules as ours: it charges like three weather technicians, and with a full
# charge he thaws the lake as soon as our people stand on the ice – afterwards he has to recharge and wait. From the
# bank archers and cannons hit it.
# The turning point is played on the island: when the first of our people set foot on it, Malvor sends his reserve to
# the wood yard, and Orrin, who ran after them, falls through the ice (whoever gets to him in time saves him). When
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
    say("malvor", de="Nelia aus Lindgrund. Vier Zacken, ein Händler, ein Hauptmann. Ich habe mitgezählt. Komm gern herüber, der See ist tief.",
                  en="Nelia of Lindgrund. Four shards, one merchant, one captain. I have kept count. Do come over, the lake is deep.",
                  look=isle)
    say("nelia", de="Ich hol meinen Vater ab.",
                 en="I’m here to pick up my father.")
    say("malvor", de="Der hat zu tun.",
                  en="He is busy.")
    say("orrin", de="Hrimgars Pläne! Wir bauen auch so ein Wetterkraftwerk und frieren ihm den See zu. Selbst forschen dauert, kaufen kostet. Ich kenne Gelehrte in Beaucroix.",
                 en="Hrimgar’s plans! We build a weather plant too and freeze his lake for him. Researching takes time, buying takes money. I know some scholars in Beaucroix.")
    say("taran", de="Seins steht auf der kleinen Insel davor. Ist es geladen, taut er, sobald wir aufs Eis gehen. Bogenschützen und Kanonen treffen es vom Ufer aus.",
                 en="His is on the small island in front. Once it’s charged, he thaws as soon as we step on the ice. Archers and cannons can hit it from the shore.",
                 look=place("worksIsle"))


@on_event("tribute", id="scholars")
def scholars(id):
    give_tech(HUMAN, "weatherForecast", "meteorology")
    say("scholar", de="Streng genommen fehlt hier eine Seite. Weniger streng genommen könnt Ihr sofort bauen.",
                   en="Strictly speaking, there is a page missing. Less strictly speaking, you may build at once.")
    say("orrin", de="So viel Geld, und dann fehlt eine Seite.",
                 en="All that money, and there’s a page missing.")


@on_recruited
def trained(troop):
    global recruited
    recruited += 1


@on_objective("army", "done")
def army(id, status):
    give(HUMAN, gold=500)
    say("taran", de="Acht Trupps. Stillstehen können sie noch nicht. Der Rest ist gut.",
                 en="Eight squads. They can’t stand still yet. The rest is good.")


# Our plant stands: Orrin says in one sentence how it is used (explain when it is needed)
@on_objective("plant", "done")
def plant_built(id, status):
    say("orrin", de="Es steht! Jetzt laden es die Wettertechniker auf. Ist es voll, wähl es aus und ruf den Winter.",
                 en="It’s up! Now the weather technicians charge it. Once it’s full, select it and call the winter.")
    say("nelia", de="Dass ich mal Winter bestelle.",
                 en="Me, ordering winter.")


# ---------- Who comes to help: the earlier missions ----------

def from_lindgrund():
    if remembered("c1", "neighbors"):
        spawn_serfs(HUMAN, 3)
        give(HUMAN, wood=500)
        say("elder", de="Ich bin’s, von nebenan. Drei Leute, Balken, und der Händler kriegt Socken.",
                     en="It’s me, from next door. Three hands, some beams, and socks for the merchant.")
    else:
        say("orrin", de="Aus deinem Nachbardorf kommt keiner.",
                     en="Nobody’s coming from the village next to yours.")
        say("nelia", de="Wir haben sie auch nie gefragt.",
                     en="We never asked them, either.")


def from_the_market():
    # Only as long as nobody has paid the scholars
    if researched("meteorology"):
        return
    if remembered("c2", "clay"):
        say("merchant", de="Orrin! Dein Lehm war trocken, so was vergess ich nicht. Ich hab den Gelehrten den Preis gedrückt.",
                        en="Orrin! Your clay was dry, I don’t forget a thing like that. I beat the scholars’ price down for you.")
    else:
        say("merchant", de="Achthundert Lehm, Orrin. Ich warte noch. Bei den Gelehrten zahlst du voll.",
                        en="Eight hundred clay, Orrin. I’m still waiting. The scholars will charge you full price.")


def from_the_river_woods():
    if remembered("c2", "bought"):
        spawn(HUMAN, "sword1", base, count=2, soldiers=4)
        say("bandit", de="Kollege! Wir haben gehört, hier wird ein Schloss ausgeräumt!",
                      en="Colleague! We hear there’s a castle being cleared out!")
        say("orrin", de="Ich bin immer noch Händler.",
                     en="I’m still a merchant.")
        say("bandit", de="Wir doch auch.",
                      en="So are we.")
    else:
        say("taran", de="Im Flusswald gibt es Räuber. Die könnten helfen.",
                     en="There are robbers in the river woods. They could help.")
        say("nelia", de="Die haben wir verhauen.",
                     en="We beat them up.")
        say("taran", de="Schade.",
                     en="Pity.")


def from_the_valley():
    if remembered("c3", "prisoners"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("villager", de="Wir sind die vom Zaun am Wetterwerk! Wo ist der Holzfäller? Wir schulden ihm eine Suppe.",
                        en="We’re the lot from behind the fence at the weatherworks! Where’s the woodcutter? We owe him a soup.")
    else:
        say("taran", de="Am Wetterwerk saßen Gefangene. Habt ihr die rausgeholt?",
                     en="There were prisoners at the weatherworks. Did you get them out?")
        say("nelia", de="Nein.",
                     en="No.")
        say("taran", de="Hm.",
                     en="Hm.")


def from_eisenhain():
    if remembered("c4", "refugees"):
        spawn_serfs(HUMAN, 6)
        give(HUMAN, iron=400)
        say("villager", de="Wir sind’s, die von Eisenhain! Diesmal bringen wir die Suppe mit!",
                        en="It’s us, from Eisenhain! This time we’ve brought the soup!")
    elif remembered("c4", "mercs", False):
        offer("mercs", {"gold": 400},
              de="Die Söldner aus Eisenhain anheuern (2 Trupps)",
              en="Hire the mercenaries from Eisenhain (2 squads)")
        say("taran", de="Die Söldner aus Eisenhain sind da. Sie wollen vierhundert Taler.",
                     en="The mercenaries from Eisenhain are here. They want four hundred thalers.")
        say("orrin", de="Für vierhundert dürfen sie aber fragen, gegen wen.",
                     en="For four hundred they’re allowed to ask against whom.")
    else:
        give(HUMAN, sulfur=300)
        say("miner", de="Wir schicken euch Schwefel! Den trinkt hier keiner mehr!",
                     en="We’re sending you sulphur! Nobody here will drink it any more!")


@on_event("tribute", id="mercs")
def hired(id):
    spawn(HUMAN, "sword1", base, count=2, soldiers=4)


def from_morvale():
    if remembered("c5", "moorbrook"):
        spawn(HUMAN, "spear1", base, count=2, soldiers=4)
        say("elder", de="Moorbrook hat beide Höfe noch. Dafür leihen sie dir die Speerträger. Sie essen viel, du weißt ja.",
                     en="Moorbrook still has both its farms. So they’re lending you the spearmen. They eat a lot, as you know.")
    else:
        say("elder", de="Von Moorbrook kommt keiner, Nelia. Die bauen noch auf.",
                     en="Nobody’s coming from Moorbrook, Nelia. They’re still rebuilding.")


@on_start
def helpers():
    for minute, arrive in [(1, from_the_market), (3, from_lindgrund), (6, from_the_river_woods), (10, from_the_valley), (14, from_eisenhain), (18, from_morvale)]:
        # whoever is quick meets them all before the assault: with the first frost they hurry
        wait_until(lambda: time() >= minute * 60 or frozen)
        if orrin_state == "well" and not landed:
            wait_until(lambda: quiet() >= 6)
            arrive()


# ---------- Winter on the lake ----------

@on_start
def lake_frozen():
    global frozen
    wait_until(lambda: weather() == "winter")
    frozen = True
    # Taran only warns of Malvor's plant while it still stands
    if plant_up():
        say("taran", de="Der See trägt. Aber sein Kraftwerk steht noch. Ist es voll, taut er, sobald wir auf dem Eis sind.",
                     en="The lake holds. But his plant’s still up. Once it’s full, he thaws as soon as we’re on the ice.",
                     look=place("worksIsle"))
        say("nelia", de="Dann schießen wir es vom Ufer aus kaputt. Oder einer läuft vor und ärgert ihn.",
                     en="Then we shoot it to bits from the shore. Or somebody runs ahead and annoys him.")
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
    if reserve and not turned:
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
    orrin_ice = npc("orrinIce", look="hero.orrin", at=place("crack"), speaker="orrin", in_water=True)
    orrin_state = "ice"
    reveal(place("crack"), radius=6, seconds=RESCUE)
    camera.jump_to(place("crack"))
    say("orrin", de="Wartet! Ihr habt die Salbe verg–",
                 en="Wait! You forgot the salv–")
    say("taran", de="Der Händler ist eingebrochen! Da hinten!",
                 en="The merchant’s gone through! Over there!")
    # The clock starts when the player knows what has happened
    fell_at = time()
    show_objective("rescue")
    say("orrin", de="Kalt! Kalt, kalt, kalt …",
                 en="Cold! Cold, cold, cold …")
    say("nelia", de="Holt ihn raus! Irgendwer!",
                 en="Get him out! Anyone!")
    called = True


# Tapping on him sends a hero there; whoever of ours stands next to him pulls him out (orrin_in_the_water)
@on_talk("orrinIce")
def pull_out(visitor):
    pass


@every(0.5)
def orrin_in_the_water():
    global orrin_state, orrin_ice
    if orrin_state != "ice" or not called:
        return
    if len(figures_near(place("crack"), radius=3, side="own")) > 0:
        save_orrin()
    elif time() >= fell_at + RESCUE or weather() != "winter":    # nobody came, or the ice has gone
        orrin_state = "lost"
        remove(orrin_ice)
        fail("rescue")
        ending("orrinLost")
        say("taran", de="Er ist weg.",
                     en="He’s gone.")
        say("nelia", de="Er schuldet mir noch drei Wagen Korn.",
                     en="He still owes me three carts of grain.")


def save_orrin():
    global orrin_state
    orrin_state = "saved"
    remove(orrin_ice)
    say("orrin", de="Die Salbe … ist auch nass.",
                 en="The salve … got wet too.")
    say("taran", de="Er lebt. Viel mehr nicht.",
                 en="He’s alive. Not much more than that.")


# ---------- The turning point: Nelia reaches her father ----------

@on_talk("father")
def father_talk(visitor):
    if visitor.name != "nelia":
        say("father", de="Dich kenn ich nicht. Wo ist Nelia?",
                      en="Don’t know you. Where’s Nelia?")
        return
    father.stop_talking()
    say("nelia", de="Papa.",
                 en="Dad.")
    say("father", de="Da bist du ja. Hast du gegessen?",
                  en="There you are. Have you eaten?")
    if hq(ENEMY) is None:
        turn()
    else:
        say("nelia", de="Papa, hinter dir ist Krieg.",
                     en="Dad, there’s a war behind you.")
        say("father", de="Seh ich. Die Jungs kämpfen für Korn, das es nicht gibt. Ich hab ihm in Hagenfurt den Speicher gefegt. Drei Säcke. In einem wohnen Mäuse.",
                      en="So I see. Those lads are fighting for grain that isn’t there. I swept his granary in Hagenfurt. Three sacks. There’s mice living in one.")
        say("guard", de="Drei? Mir schuldet er allein vier!",
                     en="Three? He owes me four by myself!")
        turn()
        say("guard", de="Umdrehen, Männer! Den Sold holen wir uns selbst!",
                     en="About turn, lads! We’ll fetch our pay ourselves!")
        say("malvor", de="Stehen bleiben! … Ich hätte es euch noch gesagt.",
                      en="Stay where you are! … I was going to tell you.")
    say("father", de="Das Ding unterm Baum. Hast du’s gefunden?",
                  en="That thing under the tree. Did you find it?")
    say("nelia", de="Ja.",
                 en="Yes.")
    say("father", de="Hab ich als Keil probiert. Taugt nichts.",
                  en="Tried it as a wedge. Useless.")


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


# The soldiers have turned round, but the castle still stands
@on_start
def castle_still_stands():
    wait_until(lambda: turned and quiet() >= 90)
    if castle.alive:
        say("father", de="Das Tor ist unten morsch. Hab ich nie gemeldet.",
                      en="The gate’s rotten at the bottom. I never reported it.")
        say("nelia", de="Papa!",
                     en="Dad!")
        say("father", de="Hat ja keiner gefragt.",
                      en="Well, nobody asked.")
    wait_until(lambda: quiet() >= 150)
    if castle.alive:
        say("guard", de="Kriegen wir bei euch Suppe?",
                     en="Do we get soup with you lot?")
        say("nelia", de="Erst das Schloss.",
                     en="Castle first.")
        say("guard", de="Eine kleine vorweg?",
                     en="A small one to start with?")
    wait_until(lambda: weather() != "winter" and quiet() >= 90)
    if castle.alive:
        say("taran", de="Kein Eis, kein Nachschub. Kraftwerk laden, einfrieren, rüber.",
                     en="No ice, no reinforcements. Charge the plant, freeze the lake, cross.")
    wait_until(lambda: quiet() >= 200)
    if castle.alive:
        say("nelia", de="War er schlimm zu dir?",
                     en="Was he bad to you?")
        say("father", de="Er hat gezählt, wie oft ich kaue.",
                      en="He counted how many times I chewed.")
    wait_until(lambda: quiet() >= 200)
    if castle.alive:
        say("malvor", de="Nelia? Ist da unten noch jemand von meinen Leuten?",
                      en="Nelia? Are any of my people still down there?")
        say("nelia", de="Die essen gerade.",
                     en="They’re eating.")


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
        say("taran", de="Jetzt ist sein Kraftwerk leer. Er muss laden und warten, wie wir. Sobald unseres voll ist, wieder einfrieren. Dann kann er nichts machen.",
                     en="Now his plant’s empty. He has to charge and wait, same as us. Freeze it again as soon as ours is full. Then he can’t do a thing.")


@on_objective("malvorPlant", "done")
def plant_destroyed(id, status):
    say("malvor", de="Mein Kraftwerk. Wisst ihr, wie viele Säcke mich das gekostet hat?",
                  en="My weather plant. Do you know how many sacks that cost me?")
    say("nelia", de="Taran? Da war mein Vater nicht drin, oder?",
                 en="Taran? My father wasn’t in there, was he?")
    say("taran", de="Nein. Holzplatz. Vor dem Schloss.",
                 en="No. Wood yard. In front of the castle.")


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
        if n > 1:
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
    say("malvor", de="Nimm sie. Siebenhundert Esser und drei Säcke. Rechne du das mal aus.",
                  en="Take it. Seven hundred mouths and three sacks. You do the sums.")
    say("nelia", de="Im Herbst rechnen wir noch mal.",
                 en="We’ll do them again in autumn.")


# ---------- Small talk when nobody has spoken for a while (never during the assault) ----------

def chopping():
    say("nelia", de="Hörst du das? Vom Schloss her. Tock. … … Tock.",
                 en="Hear that? From the castle. Tock. … … Tock.")
    say("taran", de="Er hackt.",
                 en="He’s chopping.")
    say("nelia", de="So langsam hat er noch nie gehackt.",
                 en="He’s never chopped that slowly.")


def interest():
    say("orrin", de="Ich hab nachgerechnet. Drei Wagen Korn, mit Zinsen.",
                 en="I’ve done the sums. Three carts of grain, with interest.")
    say("nelia", de="Und?",
                 en="And?")
    say("orrin", de="Ich müsste hundertvier werden.",
                 en="I’d have to live to a hundred and four.")


def lists():
    say("malvor", de="Nelia. Wie viele Leute fütterst du da eigentlich? Ich frage aus Interesse.",
                  en="Nelia. How many people are you feeding over there? I ask out of interest.")
    say("nelia", de="Alle, die da sind.",
                 en="Everyone who’s here.")
    say("malvor", de="So habe ich auch angefangen.",
                  en="That is how I started.")


def granary():
    say("taran", de="In Hagenfurt durfte seit dem Herbst keiner mehr in den Speicher.",
                 en="In Hagenfurt nobody’s been allowed in the granary since autumn.")
    say("orrin", de="Weil er so voll war?",
                 en="Because it was so full?")
    say("taran", de="Das haben wir auch gesagt.",
                 en="That’s what we said.")


def cloud():
    if count("weatherPlant") < 1:
        return
    say("orrin", de="Die Wettertechniker streiten, ob die Wolke da oben von uns ist.",
                 en="The weather technicians are arguing about whether that cloud up there is one of ours.")
    say("nelia", de="Und?",
                 en="And?")
    say("orrin", de="Sie sagen ja. Malvors Leute sagen das auch.",
                 en="They say yes. So do Malvor’s people.")


def glove():
    say("malvor", de="Nelia. Dein Vater fragt, ob du den Handschuh noch hast.",
                  en="Nelia. Your father asks if you still have the glove.")
    say("nelia", de="Ja.",
                 en="Yes.")
    say("malvor", de="Er sagt, er hätte noch den rechten.",
                  en="He says he still has the right one.")


def supplier():
    say("orrin", de="Wenn du Königin bist, brauchst du einen Hoflieferanten für Knöpfe.",
                 en="When you’re queen, you’ll need a royal supplier of buttons.")
    say("nelia", de="Du hast einen Knopf, Orrin.",
                 en="You have one button, Orrin.")
    say("orrin", de="Exklusiv.",
                 en="Exclusive.")


def left_bank():
    say("taran", de="Wenn es schiefgeht: Links ist das Ufer flach.",
                 en="If it goes wrong: the bank’s shallow on the left.")
    say("nelia", de="Und wenn es gut geht?",
                 en="And if it goes well?")
    say("taran", de="Auch.",
                 en="Same.")


def same_way():
    say("taran", de="Die Garde kommt immer auf demselben Weg.",
                 en="The guard always comes by the same way.")
    say("nelia", de="Immer?",
                 en="Always?")
    say("taran", de="Steht in der Dienstvorschrift. Die ist von mir.",
                 en="It’s in the regulations. I wrote them.")


def bell():
    say("orrin", de="In Lindgrund hängt die Glocke wieder.",
                 en="They’ve hung the bell again in Lindgrund.")
    say("nelia", de="Läutet sie immer noch zu früh?",
                 en="Does it still ring too early?")
    say("orrin", de="Viel zu früh.",
                 en="Much too early.")


def afterwards():
    say("nelia", de="Was machst du danach, Taran?",
                 en="What will you do afterwards, Taran?")
    say("taran", de="Schlafen.",
                 en="Sleep.")
    say("nelia", de="Und dann?",
                 en="And then?")
    say("taran", de="Aufstehen.",
                 en="Get up.")


@on_start
def small_talk():
    for scene in [chopping, interest, lists, granary, glove, cloud, same_way, supplier, bell, left_bank, afterwards]:
        wait_until(lambda: quiet() >= 200)
        # Nobody chats while it is winter on the lake: then the assault is on
        wait_until(lambda: weather() != "winter")
        if landed:
            return
        scene()
