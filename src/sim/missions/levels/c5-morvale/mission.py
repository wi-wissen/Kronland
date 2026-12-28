# Nelia tells the elder first and then speaks to the men herself. At 2.5 minutes
# the spearmen leave. Malvor’s herald exploits their departure to discredit Orrin.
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


@on_start
def arrival():
    say("elderErlenhof", de="Hoheit, die Männer warten draußen. Sie wollen Euch die Treue schwören, wie damals Eurem Vater.",
                 en="Your Highness, the men are waiting outside. They want to swear allegiance to you, just as they did to your father.")
    say("nelia", de="Dann muss ich vorher etwas richtigstellen. Mein Vater ist Holzfäller in Lindgrund. Ich bin nicht die Tochter des Königs.",
                 en="Then there’s something I need to tell you first. My father’s a woodcutter from Lindgrund. I’m not the king’s daughter.")
    say("elderErlenhof", de="Nelia, ich bin von Haus zu Haus gegangen. Ich hab den Leuten mein Wort gegeben, dass du es bist.",
                 en="Nelia, I went from door to door. I gave those people my word that you were.")
    say("nelia", de="Ich weiß.",
                 en="I know.")
    say("elderErlenhof", de="Warum hast du mich denn nicht aufgehalten?",
                 en="Why didn’t you stop me?")
    say("nelia", de="Weil Malvor meinen Vater gefangen hält. Und weil ich dachte, für eine Prinzessin ziehen sie los. Für meinen Vater nicht.",
                 en="Because Malvor has my father. And I thought they’d march for a princess. They wouldn’t march for him.")
    say("elderErlenhof", de="Dann komm mit raus.",
                 en="Come outside with me.")
    say("nelia", de="Was soll ich ihnen denn sagen?",
                 en="What do I tell them?")
    say("elderErlenhof", de="Genau das, was du mir gerade gesagt hast.",
                 en="Exactly what you just told me.")


@on_objective("farms", "done")
def own_farms(id, status):
    give(HUMAN, gold=400)
    say("villager", de="Ihr baut selbst was an? Und wir dachten, ihr wollt unseres. Hier, für den Anfang.",
                    en="You’re growing your own? And there we were thinking you wanted ours. Here, to get you started.")


# ---------- The men go home. The herald knows who sold the grain. ----------

@on_start
def herald():
    global herald_at
    wait_until(lambda: time() >= 150)
    say("narrator", de="Nelia erzählte den Männern, wie sie in Lindgrund zur Prinzessin geworden war. An diesem Tag schwor ihr keiner von ihnen die Treue. Einer nach dem anderen ging nach Hause.",
                    en="Nelia told the men how she’d come to be called a princess in Lindgrund. Not one of them swore allegiance to her that day. One by one, they went home.")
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
    say("herald", de="Leute von Erlenhof! Gebt dem Statthalter die Zacke und er liefert euch Saatkorn. Orrin hier kennt sich mit solchen Geschäften aus.",
                  en="People of Alderfarm! Give the governor the shard and he’ll send you seed grain. Orrin here knows all about such deals.")
    say("nelia", de="Was hat Orrin damit zu tun?",
                 en="What’s Orrin got to do with it?")
    say("herald", de="Er hat uns vor drei Wintern das letzte Korn von Lindgrund verkauft.",
                  en="Three winters ago he sold us the last of Lindgrund’s grain.")
    say("nelia", de="Orrin, stimmt das?",
                 en="Orrin, is that true?")
    say("orrin", de="Ja. Alle drei Wagen.",
                 en="Yes. All three cartloads.")
    say("nelia", de="Wir hatten nichts mehr zu essen. Vater und ich mussten ins Kornlager.",
                 en="We had nothing left to eat. Father and I had to go to the granary.")
    say("orrin", de="Ich weiß. Ich bin nach Lindgrund zurückgefahren, um euch zu suchen.",
                 en="I know. I went back to Lindgrund to look for you.")
    say("nelia", de="Deshalb warst du in Lindgrund? Und das kaputte Rad?",
                 en="That’s why you were in Lindgrund? What about the broken wheel?")
    say("orrin", de="Mit dem Rad war alles in Ordnung. Ich hab mich geschämt, Nelia.",
                 en="There was nothing wrong with the wheel. I was ashamed, Nelia.")
    say("nelia", de="Wenn der Herold heute nicht gekommen wär, hättest du’s mir je erzählt?",
                 en="If the herald hadn’t come today, would you ever have told me?")
    say("orrin", de="Ich hab’s mir jeden Morgen vorgenommen.",
                 en="Every morning I told myself I would.")
    say("nelia", de="Lass mich bitte eine Weile allein, Orrin.",
                 en="I’d like to be alone for a while, Orrin.")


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
    say("elderErlenhof", de="Jetzt können wir alle Felder bestellen. Erlenhof steht euch bei, Nelia.",
                 en="Now we can sow every field. Alderfarm stands with you, Nelia.")


# Keep the market hint available without interrupting the fallout from the grain sale.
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
    elif time() < fire_at and len(loyalists) - gone(loyalists) == LOYAL:
        say("taran", de="Drei Trupps sind nach Moorbrook unterwegs. Mit Fackeln. Zwei sind mit mir gekommen.",
                     en="Three squads are on their way to Moorbrook. With torches. Two came with me.")
    else:
        say("taran", de="Ich hab zwei Trupps mitgebracht. Wir müssen die Höfe von Moorbrook schützen.",
                     en="I brought two squads with me. We have to protect the farms at Moorbrook.")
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
    # The attack may have been intercepted before anyone reached the farms.
    wait_until(lambda: driven or len([f for f in granaries if not f.alive or f.hp < f.max_hp]) > 0)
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
    elder_ready()


@on_objective("taran", "done")
def taran_in(id, status):
    elder_ready()


def ride_talk():
    say("nelia", de="Taran, der Holzfäller aus Lindgrund ist mein Vater. Wo genau finde ich ihn?",
                 en="Taran, the woodcutter from Lindgrund is my father. Where exactly can I find him?")
    say("taran", de="Auf dem Holzplatz vor dem Schloss. Ich zeig dir den Weg.",
                 en="In the wood yard outside the castle. I’ll show you the way.")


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
    say("orrin", de="Nelia? Wenn ihr zum Thronsee aufbrecht, bleib ich wohl besser hier.",
                 en="Nelia? When you leave for Throne Lake, I’d better stay here.")
    say("nelia", de="Willst du meinem Vater aus dem Weg gehen?",
                 en="Are you trying to avoid my father?")
    say("orrin", de="Nein. Ich dachte, du willst mich nicht mehr dabeihaben.",
                 en="No. I thought you wouldn’t want me along anymore.")
    say("nelia", de="Ich bin immer noch wütend auf dich, Orrin. Aber ich möchte, dass du mitkommst.",
                 en="I’m still angry with you, Orrin. But I want you to come with me.")
    say("elderErlenhof", de="Nelia, komm bitte nach Erlenhof. Wir haben über die Zacke entschieden.",
                 en="Nelia, please come to Alderfarm. We’ve decided what to do with the shard.")


@on_talk("elder")
def elder_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("elderErlenhof", de="Nelia soll selbst kommen.",
                     en="Nelia should come herself.")
        return
    elder.stop_talking()
    shard = True
    say("elderErlenhof", de="Ich bin noch mal von Haus zu Haus gegangen, Nelia.",
                 en="I went from door to door again, Nelia.")
    say("nelia", de="Du hast doch hoffentlich nicht wieder für mich gebürgt?",
                 en="You didn’t vouch for me again, did you?")
    say("elderErlenhof", de="Nein. Ich hab sie nur gefragt, wem wir die Zacke geben sollen.",
                 en="No. I just asked them who should have the shard.")
    say("nelia", de="Und?",
                 en="And?")
    say("elderErlenhof", de="Der Tochter vom Holzfäller. Hier, nimm sie.",
                 en="The woodcutter’s daughter. Here, take it.")
