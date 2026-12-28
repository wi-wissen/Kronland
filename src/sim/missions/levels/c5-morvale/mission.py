# Flow: the villages follow Nelia as the lost princess – until Malvor's herald reveals both lies (after 2.5 minutes): the
# princess, and that Orrin sold Lindgrund's grain to Malvor. The villages turn neutral, their spearmen go home;
# deliveries (offers) win them back. With the first delivery (five minutes after the herald at the latest) the herald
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
          de="Gewinne die Dörfer durch Lieferungen zurück",
          en="Win back the villages with deliveries")
objective("drive", lambda: (gone(loyalists), len(loyalists)), hidden=True,
          de="Vertreibe Malvors Truppen aus Moorbrook",
          en="Drive Malvor’s troops out of Moorbrook")
objective("shard", lambda: shard, hidden=True,
          de="Sprich mit der Dorfältesten von Erlenhof",
          en="Talk to the elder of Alderfarm")
objective("farms", lambda: (count("farm"), 4), primary=False,
          de="Optional: Baue 4 eigene Bauernhöfe",
          en="Optional: Build 4 farms of your own")


@on_start
def arrival():
    say("elder", de="Hoheit, unsere Speerträger stehen zu Euren Diensten. So wie damals bei Eurem Vater.",
                 en="Your Highness, our spearmen are at your service. Just as they were at your father’s.")
    say("nelia", de="Orrin, die schicken ihre Söhne für mich in den Krieg. Ich muss es ihnen sagen.",
                 en="Orrin, they’re sending their sons to war for me. I have to tell them.")
    say("orrin", de="Dann lass mich mitkommen. Ich hab damit angefangen.",
                 en="Then let me come with you. I started it.")


@on_objective("farms", "done")
def own_farms(id, status):
    give(HUMAN, gold=400)
    say("villager", de="Ihr baut selbst was an? Und wir dachten, ihr wollt unseres. Hier, für den Anfang.",
                    en="You’re growing your own? And there we were thinking you wanted ours. Here, to get you started.")


# ---------- The herald: the princess is a lie ----------

@on_start
def herald():
    global herald_at
    wait_until(lambda: time() >= 150)
    say("herald", de="Leute von Morvale! Der Händler Orrin hat euch belogen. Nelias Vater ist ein Holzfäller aus Lindgrund!",
                  en="People of Morvale! Orrin the merchant has lied to you. Nelia’s father is a woodcutter from Lindgrund!")
    say("elder", de="Nelia, bist du König Edrians Tochter?",
                 en="Nelia, are you King Edrian’s daughter?")
    say("nelia", de="Nein. Orrin wollte damit drei Menschen vor Malvors Eintreibern retten. Ich hätte euch längst die Wahrheit sagen sollen.",
                 en="No. Orrin said it to save three people from Malvor’s collectors. I should have told you long ago.")
    say("elder", de="Dann hole ich unsere Leute zurück.",
                 en="Then I’m calling our people home.")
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
    say("herald", de="Gebt die Zacke dem Statthalter! Wollt ihr etwa dem Händler trauen, der ihm das letzte Korn von Lindgrund verkauft hat?",
                  en="Give the shard to the governor! Would you trust the merchant who sold him the last grain in Lindgrund?")
    say("nelia", de="Das warst du?",
                 en="That was you?")
    say("orrin", de="Ja. Vor drei Wintern hab ich Malvor drei Wagen voll verkauft.",
                 en="Yes. Three winters ago I sold Malvor three cartloads.")
    say("nelia", de="Deshalb mussten Vater und ich ins Kornlager.",
                 en="That’s why Father and I had to go to the granary.")
    say("orrin", de="Ich bin zurückgekommen, um nach euch zu sehen. Das mit dem Karrenrad war gelogen.",
                 en="I went back to see what had become of you. I lied about the wheel.")
    say("nelia", de="Dann hilf mir jetzt, dass es den Leuten hier besser geht. Moorbrook braucht neue Dächer, Schilfheim einen Deich und Erlenhof Saatgut.",
                 en="Then help me make sure these people fare better. Moorbrook needs roofs, Reedham a dyke and Alderfarm seed.")


# ---------- Deliveries win the villages back ----------

@on_event("tribute", id="supplyMoorbrook")
def moorbrook_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("moorbrook"), "allied")
    say("villager", de="Holz und Lehm! Was schulden wir euch dafür?",
                    en="Wood and clay! What do we owe you?")
    say("nelia", de="Nichts. Seht zu, dass ihr die Dächer vor dem nächsten Regen dicht bekommt.",
                 en="Nothing. Get those roofs patched before the next rain.")


@on_event("tribute", id="supplyReedham")
def reedham_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("reedham"), "allied")
    say("villager", de="Der Deich hält wieder. Ihr könnt auf Schilfheim zählen.",
                    en="The dyke’s holding again. You can count on Reedham.")


@on_event("tribute", id="supplyAlderfarm")
def alderfarm_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("alderfarm"), "allied")
    say("elder", de="Jetzt können wir alle Felder bestellen. Erlenhof steht euch bei, Nelia.",
                 en="Now we can sow every field. Alderfarm stands with you, Nelia.")


# Thalers for the deliveries: taxes alone are slow. If the purse is still too light for Alderfarm four minutes after the
# herald, Orrin names the way out once (a market: stone for thalers) – otherwise a player may wait twenty minutes.
@on_start
def short_of_money():
    wait_until(lambda: herald_at is not None and time() >= herald_at + 240)
    wait_until(lambda: diplomacy(HUMAN, player("alderfarm")) == "allied" or stock("gold") < 300)
    if diplomacy(HUMAN, player("alderfarm")) == "allied":
        return
    say("orrin", de="Für das Saatgut fehlen uns Taler. Wenn wir ein Lager zum Markt ausbauen, können wir dort Stein verkaufen.",
                 en="We’re short of money for seed. If we upgrade a storehouse to a market, we can sell stone there.")


# ---------- Malvor's order: Taran says no – and only then changes sides ----------

@on_start
def the_order():
    global refused
    wait_until(lambda: delivered or (herald_at is not None and time() >= herald_at + 300))
    if "taranCamp" in places():
        reveal(place("taranCamp"), seconds=60)
        camera.jump_to(place("taranCamp"))
    # Why now: the villages take gifts from Nelia – or, if nothing was delivered, they still keep the shard
    if delivered:
        say("herald", de="Hauptmann Taran! Die Dörfer nehmen Nelias Hilfe an. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.",
                      en="Captain Taran! The villages are taking Nelia’s aid. Malvor orders you to burn the farms of Moorbrook.")
    else:
        say("herald", de="Hauptmann Taran! Die Dörfer geben die Zacke nicht heraus. Malvor befiehlt, die Höfe von Moorbrook niederzubrennen.",
                      en="Captain Taran! The villages refuse to hand over the shard. Malvor orders you to burn the farms of Moorbrook.")
    say("taran", de="Wovon sollen die Leute dann leben?",
                 en="How will the people survive?")
    say("herald", de="Von Malvors Korn. Sobald sie ihm die Zacke bringen.",
                  en="On Malvor’s grain. Once they bring him the shard.")
    say("taran", de="Als bei uns der Speicher leer war, war meine Schwester sieben. Sie ist nicht acht geworden.",
                 en="When our granary ran dry, my sister was seven. She never turned eight.")
    say("herald", de="Führt Ihr den Befehl aus, Hauptmann?",
                  en="Will you carry out your orders, Captain?")
    say("taran", de="Nein.",
                 en="No.")
    refused = True
    march_off()
    say("guard", de="Dann machen wir’s ohne ihn. Holt die Fackeln!",
                 en="Then we’ll do it without him. Get the torches!")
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
    say("orrin", de="Nelia? Vor dem Lager steht Taran. Er will mit dir reden.",
                 en="Nelia? Taran’s outside the camp. He wants to speak to you.", look=place("campGate"))


@on_talk("deserter")
def gate_talk(visitor):
    if visitor.name != "nelia":
        # Nelia lies wounded somewhere out there: then there is no time for a conversation
        lead = hero_of(HUMAN, "nelia")
        if lead is None or lead.down:
            deserter.stop_talking()
            say("orrin", de="Nelia liegt verletzt da draußen!",
                         en="Nelia’s lying hurt out there!")
            say("taran", de="Wo?",
                         en="Where?")
            taran_joins()
            return
        say("taran", de="Ich warte auf Nelia.",
                     en="I’m waiting for Nelia.")
        return
    deserter.stop_talking()
    if driven:
        say("taran", de="Ihr wart schneller als ich. Gut. Zwei Trupps sind mit mir gekommen.",
                     en="You were quicker than me. Good. Two squads came with me.")
    else:
        say("taran", de="Drei Trupps sind nach Moorbrook unterwegs. Mit Fackeln. Zwei sind mit mir gekommen.",
                     en="Three squads are on their way to Moorbrook. With torches. Two came with me.")
    say("nelia", de="In Eisenhain hast du die Leute noch hungern lassen. Warum hilfst du uns jetzt?",
                 en="You let people starve in Eisenhain. Why help us now?")
    say("taran", de="Ich dachte, wenn ich ihm die Zacke bringe, hat der Hunger ein Ende. Jetzt soll ich die nächste Ernte anzünden.",
                 en="I thought if I brought him the shard, the hunger would end. Now I’m to set fire to the next harvest.")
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
    if driven or "moorbrookArea" not in places():
        return
    reveal(place("moorbrookArea"), seconds=40)
    say("villager", de="Nelia! Sie stecken unsere Höfe in Brand!",
                    en="Nelia! They’re setting our farms on fire!",
                    look=place("moorbrookArea"))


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
    if taran_joined:
        ride_talk()
    elder_ready()


@on_objective("taran", "done")
def taran_in(id, status):
    if driven:
        ride_talk()
    elder_ready()


def ride_talk():
    say("nelia", de="Taran, wo genau auf der Insel ist mein Vater?",
                 en="Taran, where on the island is my father?")
    say("taran", de="Auf dem Holzplatz vor dem Schloss. Ich zeig dir den Weg.",
                 en="In the wood yard outside the castle. I’ll show you the way.")


def elder_ready():
    global elder
    if not (regained and driven and taran_joined) or elder is not None or "alderfarmArea" not in places():
        return
    if len(granaries) > 0 and alive(granaries) == len(granaries):
        remember("moorbrook")
    show_objective("shard")
    elder = npc("elder", look="npc.elder", at=place("alderfarmArea"), speaker="elder", owner=player("alderfarm"))
    say("elder", de="Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.",
                 en="Nelia, please come to Alderfarm. We’ve decided what to do with the shard.")


@on_talk("elder")
def elder_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("elder", de="Nelia soll selbst kommen.",
                     en="Nelia should come herself.")
        return
    elder.stop_talking()
    shard = True
    say("elder", de="Als ich unsere Leute zurückgeholt hab, dachte ich, jetzt lässt du uns im Stich.",
                 en="When I called our people home I thought you’d abandon us.")
    say("nelia", de="Ich weiß, wie das ist, wenn einem das Korn ausgeht.",
                 en="I know what it’s like to run out of grain.")
    say("elder", de="Deshalb vertrauen wir dir die Zacke an. Und der Händler? Bleibt er bei dir?",
                 en="That’s why we’re trusting you with the shard. And the merchant? Will he stay with you?")
    say("nelia", de="Ja. Er schuldet mir drei Wagen Korn.",
                 en="Yes. He owes me three carts of grain.")
