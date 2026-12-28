# Nelia tells the elder first and then speaks to the men herself. At 2.5 minutes
# the spearmen leave. Malvor offers seed in exchange for the shard.
# The villages turn neutral. Deliveries (offers) win them back. With the first delivery (five minutes after the herald at the latest) the herald
# brings Taran the order to burn Moorbrook's farms. Taran says no – and only then he leaves. His men march on Moorbrook
# without him, he himself stands before our camp: Nelia has to go and talk to him, then he and two squads are ours.
# Nothing here solves itself: whoever does nothing loses the farms of Moorbrook. Once the villages are won back,
# Malvor's troops are gone and Taran has joined, the elder of Alderfarm hands over the fourth shard.

shard = False         # the elder has handed over the shard
herald_at = None      # time of the herald's proclamation (seconds)
delivered = False     # a first delivery reached a village
refused = False       # Taran has said no to the herald
taran_joined = False  # Nelia has talked to him: he is one of our heroes
loyalists = []        # Malvor's troops that march on Moorbrook without him
regained = False      # objective "regain" met
driven = False        # objective "drive" met
elder = None          # the elder of Alderfarm (at the end)
fire_at = None        # when the torches of Malvor's men burn (seconds)
deserter = None       # Taran in front of our camp, as long as nobody has talked to him

DEFECTORS = 2         # squads that come along with Taran
LOYAL = 3             # squads that march on Moorbrook
FIRE_AFTER = 90       # seconds from the march to the first burning torch


def allies():
    """Number of villages that are allied again."""
    n = 0
    for name in VILLAGES:
        if diplomacy(HUMAN, player(name)) == "allied":
            n += 1
    return n


def gone(units):
    """How many of these troops are no longer against us (fallen or switched to our side)?"""
    n = 0
    for unit in units:
        if not unit.alive or unit.owner == HUMAN:
            n += 1
    return n


# ---------- Objectives (in the order of the objectives panel) ----------

objective("granaries", lambda: len(granaries) == 0 or alive(granaries) > 0, hold=True, hidden=True,
          de="Schütze die Höfe von Moorbrook",
          en="Protect the farms of Moorbrook")
objective("taran", lambda: taran_joined, hidden=True,
          de="Taran steht vor eurem Lager: Schick Nelia zu ihm",
          en="Taran is standing outside your camp: send Nelia to him")
objective("regain", lambda: (allies(), len(VILLAGES)), hidden=True,
          de="Hilf den drei Dörfern. Wähle die Lieferungen unter „Angebote“.",
          en="Help the three villages. Choose deliveries under Offers.")
objective("drive", lambda: (gone(loyalists), len(loyalists)), hidden=True,
          de="Vertreibe Malvors Truppen aus Moorbrook",
          en="Drive Malvor’s troops out of Moorbrook")
objective("shard", lambda: shard, hidden=True,
          de="Sprich mit der Dorfältesten von Erlenhof",
          en="Talk to the elder of Alderfarm")
objective("farms", lambda: (count("farm"), 4), primary=False,
          de="Optional: Baue 4 eigene Bauernhöfe",
          en="Optional: Build 4 farms of your own")


def visitor_at(name, look, speaker, near):
    """A figure that stands face to face with ours for the length of a conversation."""
    return npc(name, look=look, at=find_open(near, min_r=2, max_r=5) or near, speaker=speaker)


host = visitor_at("host", "npc.elder", "elderErlenhof", hero_of(HUMAN, "nelia") or home)


@on_start
def arrival():
    say("elderErlenhof", de="Hoheit, die Männer warten draußen. Sie wollen Euch die Treue schwören, wie einst Eurem Vater.",
                         en="Your Highness, the men are waiting outside. They want to swear allegiance to you, as they once did to your father.")
    say("nelia", de="Wartet. Mein Vater ist Holzfäller. Ich bin nicht Edrians Tochter.",
                 en="Wait. My father’s a woodcutter. I’m not Edrian’s daughter.")
    say("elderErlenhof", de="Was? Ich habe den Leuten mein Wort gegeben!",
                         en="What? I gave them my word!")
    say("nelia", de="Es tut mir leid. Ich wollte meinen Vater finden. Und als alle mich Prinzessin nannten, habe ich sie nicht aufgehalten.",
                 en="I’m sorry. I wanted to find my father. And when everyone called me princess, I didn’t stop them.")
    say("elderErlenhof", de="Dann sag es ihnen selbst.",
                         en="Then tell them yourself.")


@on_objective("farms", "done")
def own_farms(id, status):
    give(HUMAN, gold=400)
    say("villager", de="Ihr baut selbst an? Wir dachten, ihr wollt unser Korn. Hier, etwas für den Anfang.",
                    en="You’re growing your own grain? We thought you wanted ours. Here, something to get you started.")


# ---------- The men go home. The herald tries to buy the shard with seed grain. ----------

@on_start
def herald():
    global herald_at
    wait_until(lambda: time() >= 150)
    say("elderErlenhof", de="Sie gehen heim, Nelia. Keiner will dir heute die Treue schwören.",
                         en="They’re going home, Nelia. No one will swear allegiance to you today.")
    say("orrin", de="Unser Lager steht noch. Wir können bleiben und helfen.",
                 en="Our camp’s still here. We can stay and help.")
    say("nelia", de="Dann tun wir das. Auch wenn sie uns nichts versprechen.",
                 en="Then that’s what we’ll do. Even if they promise us nothing.")
    remove(host)
    herald_at = time()
    for name in VILLAGES:
        set_diplomacy(HUMAN, player(name), "neutral")
    remove(helpers)
    show_objective("regain")
    offer("supplyMoorbrook", {"wood": 500, "clay": 300},
          de="Moorbrook: Holz und Lehm für neue Dächer liefern",
          en="Moorbrook: deliver wood and clay for new roofs")
    offer("supplyReedham", {"stone": 400, "iron": 200},
          de="Schilfheim: Stein und Eisen für den Deich liefern",
          en="Reedham: deliver stone and iron for the dyke")
    offer("supplyAlderfarm", {"gold": 300, "clay": 500},
          de="Erlenhof: Taler für Saatgut und Lehm für die Scheune schicken",
          en="Alderfarm: send thalers for seed and clay for the barn")
    envoy = visitor_at("envoy", "worker", "herald", hero_of(HUMAN, "nelia") or home)
    say("herald", de="Der Statthalter weiß von eurer Zacke. Gebt sie ihm, und ihr bekommt Saatkorn. Diese Frau kann euch nichts versprechen.",
                  en="The governor knows you have a shard. Give it to him and you’ll get seed grain. This woman can promise you nothing.")
    say("nelia", de="Was braucht ihr, damit ihr selbst wieder säen könnt?",
                 en="What do you need to start sowing again yourselves?")
    remove(envoy)


# ---------- Deliveries win the villages back ----------

@on_event("tribute", id="supplyMoorbrook")
def moorbrook_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("moorbrook"), "allied")
    say("villager", de="Holz und Lehm! Was schulden wir euch?",
                    en="Wood and clay! What do we owe you?")
    say("nelia", de="Nichts. Macht die Dächer dicht, bevor es wieder regnet.",
                 en="Nothing. Get those roofs watertight before it rains again.")


@on_event("tribute", id="supplyReedham")
def reedham_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("reedham"), "allied")
    say("villager", de="Der Deich hält wieder. Ihr könnt auf uns zählen.",
                    en="The dyke’s holding again. You can count on Reedham.")


@on_event("tribute", id="supplyAlderfarm")
def alderfarm_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("alderfarm"), "allied")
    say("elderErlenhof", de="Jetzt können wir alle Felder bestellen. Danke, Nelia.",
                         en="Now we can sow all the fields. Thank you, Nelia.")


# Keep the market hint available without interrupting the conversations at the camp.
@on_start
def short_of_money():
    wait_until(lambda: herald_at is not None and time() >= herald_at + 240)
    wait_until(lambda: diplomacy(HUMAN, player("alderfarm")) == "allied" or stock("gold") < 300)
    if diplomacy(HUMAN, player("alderfarm")) == "allied":
        return
    message(de="Für das Saatgut fehlen Taler. Beschäftige Arbeiter, damit du am Zahltag Steuern einnimmst. Am Markt kannst du auch Stein verkaufen.",
            en="You need more thalers for seed. Employ workers to collect taxes on payday. You can also sell stone at the market.")


# ---------- Malvor's order: Taran says no – and only then changes sides ----------

@on_start
def the_order():
    global refused
    envoy = None
    wait_until(lambda: delivered or (herald_at is not None and time() >= herald_at + 300))
    if "taranCamp" in places():
        reveal(place("taranCamp"), seconds=60)
        camera.jump_to(place("taranCamp"))
        envoy = visitor_at("envoy2", "worker", "herald", taran_foe if taran_foe is not None and taran_foe.alive else place("taranCamp"))
    # Why now: the villages take gifts from Nelia – or, if nothing was delivered, they still keep the shard
    if delivered:
        say("herald", de="Hauptmann Taran! Die Dörfer nehmen Nelias Hilfe an. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.",
                      en="Captain Taran! The villages are accepting Nelia’s help. Malvor orders you to burn down the farms at Moorbrook.")
    else:
        say("herald", de="Hauptmann Taran! Die Dörfer verweigern die Zacke. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.",
                      en="Captain Taran! The villages refuse to hand over the shard. Malvor orders you to burn down the farms at Moorbrook.")
    say("taran", de="Die Bauern brauchen ihre Höfe für die nächste Ernte. Wovon sollen sie leben, wenn wir sie verbrennen?",
                 en="The farmers need those farms for the next harvest. What are they going to live on if we burn them?")
    say("herald", de="Von Malvors Korn. Sobald sie die Zacke herausgeben.",
                  en="Malvor’s grain. As soon as they hand over the shard.")
    say("taran", de="Meine Schwester war sieben, als unser Korn ausging. Sie ist nicht acht geworden.",
                 en="My sister was seven when our grain ran out. She never turned eight.")
    say("herald", de="Führt Ihr den Befehl aus?",
                  en="Will you carry out your orders?")
    say("taran", de="Nein.",
                 en="No.")
    refused = True
    march_off()
    say("guard", de="Dann machen wir es ohne Euch. Holt die Fackeln!",
                 en="Then we’ll do it without you. Get the torches!")
    if envoy is not None:
        remove(envoy)
    # Taran turns up at our camp half a minute after his no
    at_the_gate()
    # Five and a half minutes later Malvor sends reinforcements
    marched = time()
    wait_until(lambda: time() >= marched + 300)
    reinforce()


def march_off():
    """After the no: Taran and the squads that go with him leave the camp, the others march on Moorbrook."""
    global loyalists, taran_foe, fire_at
    fire_at = time() + FIRE_AFTER
    if taran_foe is not None:
        remove(taran_foe)
    taran_foe = None
    guards = [g for g in camp_guards if g.alive and g.owner == BANDITS]
    remove(guards[:DEFECTORS])
    loyalists = guards[DEFECTORS:]
    # Whoever beat up the camp beforehand still has to face an attack: Malvor has more soldiers
    if len(loyalists) < LOYAL and "taranCamp" in places():
        loyalists = loyalists + spawn(BANDITS, "sword1", place("taranCamp"), count=LOYAL - len(loyalists), soldiers=4)
    show_objective("granaries")
    show_objective("drive")
    if loyalists and "moorbrookArea" in places():
        attack(loyalists, place("moorbrookArea"))


# The torches: a minute and a half after the march Malvor's men have them burning, then one squad goes for the farms –
# unless somebody of ours stands in their way. Time enough to fetch Taran, not enough to look on.
torches = {}    # troop → what it was last sent to do: "fight" or the farm


@every(5)
def burn_farms():
    if fire_at is None or time() < fire_at or driven or "moorbrookArea" not in places():
        return
    # Until the torches burn Malvor's men left the village alone: from here on they are Moorbrook's enemies
    if diplomacy(BANDITS, player("moorbrook")) != "hostile":
        set_diplomacy(BANDITS, player("moorbrook"), "hostile")
    farms = [f for f in granaries if f.alive]
    if len(farms) == 0:
        return
    ours = figures_near(place("moorbrookArea"), radius=12, side="own")
    for troop in loyalists:
        if not troop.alive or troop.owner == HUMAN or distance(troop, place("moorbrookArea")) > 14:
            continue
        job = "fight" if len(ours) > 0 else str(farms[0].id)
        if torches.get(troop.id) == job and not troop.idle:
            if len(ours) == 0:
                return
            continue
        torches[troop.id] = job
        attack(troop, place("moorbrookArea") if len(ours) > 0 else farms[0])
        if len(ours) == 0:
            return    # one squad holds the torches


def at_the_gate():
    global deserter
    deserter = npc("deserter", look="hero.taran", at=place("campGate"), speaker="taran")
    show_objective("taran")
    hint("taran", entity=deserter)
    reveal(place("campGate"), seconds=30)
    say("orrin", de="Nelia? Taran steht vor dem Lager. Er will mit dir reden.",
                 en="Nelia? Taran’s outside the camp. He wants to talk to you.", look=place("campGate"))


@on_talk("deserter")
def gate_talk(visitor):
    if visitor.name != "nelia":
        # Nelia lies wounded somewhere out there: then there is no time for a conversation
        lead = hero_of(HUMAN, "nelia")
        if lead is None or lead.down:
            deserter.stop_talking()
            say("orrin", de="Nelia ist verletzt! Da draußen!",
                         en="Nelia’s hurt! Out there!")
            say("taran", de="Wo?",
                         en="Where?")
            taran_joins()
            return
        say("taran", de="Ich muss mit Nelia sprechen.",
                     en="I need to speak to Nelia.")
        return
    deserter.stop_talking()
    if driven:
        say("taran", de="Ihr wart schneller als ich. Zwei Trupps sind mit mir gekommen.",
                     en="You beat me to it. Two squads came with me.")
    elif time() < fire_at and len(loyalists) - gone(loyalists) == LOYAL:
        say("taran", de="Drei Trupps ziehen nach Moorbrook. Mit Fackeln. Zwei sind mit mir gekommen.",
                     en="Three squads are heading for Moorbrook. With torches. Two came with me.")
    else:
        say("taran", de="Ich habe zwei Trupps mitgebracht. Wir müssen die Höfe schützen.",
                     en="I brought two squads with me. We have to protect the farms.")
    say("nelia", de="In Eisenhain hast du die Kornwagen aufgehalten. Warum hilfst du uns jetzt?",
                 en="You stopped the grain carts at Eisenhain. Why help us now?")
    say("taran", de="Ich glaubte, Malvor würde den Hunger beenden, sobald er König ist. Jetzt soll ich die nächste Ernte verbrennen.",
                 en="I believed Malvor would put an end to hunger once he was king. Now he wants me to burn the next harvest.")
    if not driven:
        say("nelia", de="Dann hilf uns, sie zu retten.",
                     en="Then help us save it.")
    taran_joins()


def taran_joins():
    """Nelia takes him in: Taran as our hero, the squads that came along as our troops."""
    global taran_joined
    at = (deserter.x, deserter.y)
    remove(deserter)
    add_hero(HUMAN, "taran", at)
    spawn(HUMAN, "sword1", at, count=DEFECTORS, soldiers=4)
    taran_joined = True


# The player hears it when the first farm is in danger
@on_start
def first_fire():
    wait_until(lambda: fire_at is not None and time() >= fire_at)
    # The attack may have been intercepted before anyone reached the farms.
    wait_until(lambda: driven or len([f for f in granaries if not f.alive or f.hp < f.max_hp]) > 0)
    if driven or "moorbrookArea" not in places():
        return
    reveal(place("moorbrookArea"), seconds=40)
    say("villager", de="Nelia! Unsere Höfe brennen!",
                    en="Nelia! Our farms are burning!", look=place("moorbrookArea"))


def reinforce():
    global loyalists
    # No reinforcements once Malvor's troops have been driven off: the objective is done and stays done
    if driven or "taranCamp" not in places():
        return
    wave = spawn(BANDITS, "sword1", place("taranCamp"), count=2, soldiers=4)
    loyalists = loyalists + wave
    if "moorbrookArea" in places():
        attack(wave, place("moorbrookArea"))
        say("herald", de="Verstärkung für Moorbrook! Zu den Höfen!",
                      en="Reinforcements for Moorbrook! To the farms!")


# ---------- The fourth shard ----------

@on_objective("regain", "done")
def villages_back(id, status):
    global regained
    regained = True
    elder_ready()


@on_objective("drive", "done")
def troops_gone(id, status):
    global driven
    driven = True
    elder_ready()


@on_objective("taran", "done")
def taran_in(id, status):
    elder_ready()


def ride_talk():
    say("nelia", de="Du hast meinen Vater zum Schloss gebracht. Wo genau finde ich ihn?",
                 en="You took my father to the castle. Where exactly can I find him?")
    say("taran", de="Auf dem Holzplatz vor dem Schloss. Ich zeige dir den Weg. Und Malvors Kronenzacke liegt im Schloss.",
                 en="In the wood yard outside the castle. I’ll show you the way. And Malvor’s shard is inside the castle.")


def elder_ready():
    global elder
    if not (regained and driven and taran_joined) or elder is not None or "alderfarmArea" not in places():
        return
    if len(granaries) > 0 and alive(granaries) == len(granaries):
        remember("moorbrook")
    show_objective("shard")
    elder = npc("elder", look="npc.elder", at=place("alderfarmArea"), speaker="elderErlenhof", owner=player("alderfarm"))
    # All three objectives can finish in any order. The elder is set before anyone
    # speaks, so two simultaneous completions cannot start the same exchange twice.
    lead = hero_of(HUMAN, "nelia")
    if lead is not None and lead.down:
        wait_until(lambda: not lead.down)
    ride_talk()
    say("orrin", de="Weißt du noch, wie ich dich in Lindgrund zur Prinzessin gemacht habe?",
                 en="Remember when I made you a princess in Lindgrund?")
    say("nelia", de="Wie könnte ich das vergessen?",
                 en="How could I forget?")
    say("orrin", de="Hätte ich besser den Mund gehalten.",
                 en="I should’ve kept my mouth shut.")
    say("nelia", de="Komm. Jetzt bringen wir die Sache zu Ende.",
                 en="Come on. Let’s finish this.")
    say("elderErlenhof", de="Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.",
                         en="Nelia, please come to Alderfarm. We’ve made a decision about the shard.")


@on_talk("elder")
def elder_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("elderErlenhof", de="Nelia soll selbst kommen.",
                             en="Nelia must come in person.")
        return
    elder.stop_talking()
    shard = True
    say("elderErlenhof", de="Ich habe noch einmal mit allen gesprochen.",
                         en="I spoke to everyone again.")
    say("nelia", de="Sie wissen, wer ich bin?",
                 en="They know who I am?")
    say("elderErlenhof", de="Ja. Und sie wollen, dass du die Zacke bekommst. Du, die Tochter des Holzfällers.",
                         en="Yes. And they want you to have the shard. You, the woodcutter’s daughter.")
    say("nelia", de="Danke. Dann holen wir auch die letzte. Malvor darf nicht König werden.",
                 en="Thank you. Then let’s get the last one too. Malvor must never be king.")
