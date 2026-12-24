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
    say("elder", de="Prinzessin! Ich hab dir unsere Speerträger vors Lager gestellt. Sie essen viel, aber sie meinen es gut.",
                 en="Princess! I’ve put our spearmen outside your camp. They eat a lot, but they mean well.")
    say("orrin", de="Königsblut! Das öffnet jede Tür. Und jeden Speicher.",
                 en="Royal blood! Opens every door. And every larder.")
    say("nelia", de="Orrin, ich sag es ihnen heute.",
                 en="Orrin, I’m telling them today.")
    say("orrin", de="Heute ist schlecht. Morgen.",
                 en="Today’s no good. Tomorrow.")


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
    say("herald", de="Hört, Leute von Morvale! Erstens: Die Prinzessin ist keine. Sie ist die Tochter eines Holzfällers. Hier ist der Stempel.",
                  en="Hear, people of Morvale! Firstly: the princess is no such thing. She is a woodcutter’s daughter. Here’s the stamp.")
    say("herald", de="Zweitens: Die Zacke in Erlenhof gehört dem Statthalter. Drittens: Erfunden hat das alles der Händler Orrin. Derselbe, der Malvor vor drei Wintern das Korn von Lindgrund verkauft hat.",
                  en="Secondly: the shard in Alderfarm belongs to the governor. Thirdly: all this was invented by the merchant Orrin. The same who sold Malvor Lindgrund’s grain three winters ago.")
    say("nelia", de="Orrin?",
                 en="Orrin?")
    say("orrin", de="Es waren nur zwei Wagen. … Drei.",
                 en="It was only two carts. … Three.")
    say("nelia", de="Das war alles, was wir hatten.",
                 en="That was all we had.")
    say("orrin", de="Das Rad war nie gebrochen, Nelia. Ich wollte nachsehen, ob noch einer da ist.",
                 en="The wheel was never broken, Nelia. I came to see if there was anyone left.")
    say("elder", de="Kind. Ist das wahr, mit der Prinzessin?",
                 en="Child. Is it true, about the princess?")
    say("nelia", de="Ja. Mein Vater ist Holzfäller.",
                 en="Yes. My father’s a woodcutter.")
    say("elder", de="Dann gehen unsere Leute jetzt heim.",
                 en="Then our people are going home now.")
    say("nelia", de="Moorbrook braucht Dächer, Schilfheim einen Deich und Erlenhof Saatgut. Das können wir liefern. Dafür muss ich keine Prinzessin sein.",
                 en="Moorbrook needs roofs, Reedham a dyke, Alderfarm seed. We can deliver that. I don’t have to be a princess for it.")


# ---------- Deliveries win the villages back ----------

@on_event("tribute", id="supplyMoorbrook")
def moorbrook_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("moorbrook"), "allied")
    say("villager", de="Holz und Lehm! Und was wollt ihr dafür?",
                    en="Wood and clay! And what do you want for it?")
    say("nelia", de="Nichts.",
                 en="Nothing.")
    say("villager", de="So fängt es immer an. … Na gut. Danke.",
                    en="That’s how it always starts. … Oh, all right. Thank you.")


@on_event("tribute", id="supplyReedham")
def reedham_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("reedham"), "allied")
    say("villager", de="Der Deich hält! Mein Mann steht seit heute früh drauf und hüpft.",
                    en="The dyke holds! My husband’s been up there jumping on it since this morning.")


@on_event("tribute", id="supplyAlderfarm")
def alderfarm_supplied(id):
    global delivered
    delivered = True
    set_diplomacy(HUMAN, player("alderfarm"), "allied")
    say("elder", de="Saatgut! Der König hat uns damals ein Bild von sich geschickt.",
                 en="Seed! The king once sent us a picture of himself.")


# Thalers for the deliveries: taxes alone are slow. If the purse is still too light for Alderfarm four minutes after the
# herald, Orrin names the way out once (a market: stone for thalers) – otherwise a player may wait twenty minutes.
@on_start
def short_of_money():
    wait_until(lambda: herald_at is not None and time() >= herald_at + 240)
    wait_until(lambda: diplomacy(HUMAN, player("alderfarm")) == "allied" or stock("gold") < 300)
    if diplomacy(HUMAN, player("alderfarm")) == "allied":
        return
    say("orrin", de="Für Erlenhof fehlen uns Taler. Bau ein Lager, mach einen Marktplatz draus und tausch Stein gegen Taler. Ich rechne auch richtig ab. Diesmal.",
                 en="We’re short of thalers for Alderfarm. Build a storehouse, turn it into a market and trade stone for thalers. I’ll do honest sums. This time.")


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
        say("herald", de="Hauptmann Taran! Die Dörfer lassen sich von der Holzfällertochter beschenken. Befehl: Die Höfe von Moorbrook sind anzuzünden.",
                      en="Captain Taran! The villages are taking gifts from the woodcutter’s girl. Orders: the farms of Moorbrook are to be set on fire.")
    else:
        say("herald", de="Hauptmann Taran! Die Dörfer rücken die Zacke nicht heraus. Befehl: Die Höfe von Moorbrook sind anzuzünden.",
                      en="Captain Taran! The villages won’t hand over the shard. Orders: the farms of Moorbrook are to be set on fire.")
    say("taran", de="Als bei uns der Speicher leer war, war meine Schwester sieben. Sie ist nicht acht geworden.",
                 en="When our granary was empty, my sister was seven. She never got to eight.")
    say("herald", de="Ach so. Für den Fall hat er mir einen Zettel mitgegeben.",
                  en="Ah. He gave me a note in case you said that.")
    say("malvor", de="Taran. Bei mir bist du satt geworden, du und vierhundert andere. Zünde die Höfe an, dann reicht es für die vierhundert auch dieses Jahr.",
                  en="Taran. With me you ate your fill, you and four hundred others. Burn the farms, and there will be enough for the four hundred this year too.")
    say("taran", de="Nein.",
                 en="No.")
    refused = True
    march_off()
    say("herald", de="Dafür … hab ich keinen Zettel.",
                  en="I … don’t have a note for that.")
    say("guard", de="Will er nicht? Dann machen wir’s ohne ihn. Fackeln!",
                 en="He won’t? Then we’ll do it without him. Torches!")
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
    say("orrin", de="Nelia? Vor dem Lager steht Taran. Er hat angeklopft. Wir haben gar keine Tür.",
                 en="Nelia? Taran’s outside the camp. He knocked. We don’t even have a door.",
                 look=place("campGate"))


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
    say("nelia", de="Wo ist mein Vater?",
                 en="Where’s my father?")
    say("taran", de="Am Thronsee. Er hackt Holz für Malvor. Ich habe ihn hingebracht.",
                 en="At the Throne Lake. Chopping wood for Malvor. I took him there.")
    say("nelia", de="Und jetzt soll ich dir glauben?",
                 en="And now I’m supposed to believe you?")
    say("taran", de="Musst du nicht. Stell mich dahin, wo du mich sehen kannst.",
                 en="You don’t have to. Put me where you can see me.")
    taran_joins()
    say("nelia", de="Du weißt, dass ich keine Prinzessin bin?",
                 en="You know I’m not a princess?")
    say("taran", de="Zu einer Prinzessin wäre ich nicht gekommen.",
                 en="I wouldn’t have come to a princess.")
    say("orrin", de="Das kränkt mich jetzt ein bisschen.",
                 en="Now that hurts a little.")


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
    say("villager", de="Nelia! Die zünden unsere Scheune an! Wir haben nur die eine!",
                    en="Nelia! They’re setting fire to our barn! It’s the only one we’ve got!",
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
    say("herald", de="Neuer Zettel: Verstärkung! Und diesmal ohne Rückfragen!",
                  en="New note: reinforcements! And no questions this time!")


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
    say("taran", de="Die sind weg. Zwei haben mich gegrüßt.",
                 en="They’re gone. Two of them saluted.")
    say("nelia", de="Was hat er unterwegs gesagt? Mein Vater?",
                 en="What did he say on the way? My father?")
    say("taran", de="Dass mein Sattel schief ist.",
                 en="That my saddle was crooked.")
    say("nelia", de="Und?",
                 en="And?")
    say("taran", de="Er war schief.",
                 en="It was crooked.")


def elder_ready():
    global elder
    if not (regained and driven and taran_joined) or elder is not None or "alderfarmArea" not in places():
        return
    if len(granaries) > 0 and alive(granaries) == len(granaries):
        remember("moorbrook")
    show_objective("shard")
    elder = npc("elder", look="npc.elder", at=place("alderfarmArea"), speaker="elder", owner=player("alderfarm"))
    say("elder", de="Nelia! Komm mal nach Erlenhof. Der Herold wollte was von uns, und ihm geb ich’s nicht.",
                 en="Nelia! Come over to Alderfarm. The herald wanted something from us, and he’s not getting it.")


@on_talk("elder")
def elder_talk(visitor):
    global shard
    if visitor.name != "nelia":
        say("elder", de="Nelia soll selbst kommen.",
                     en="Nelia should come herself.")
        return
    elder.stop_talking()
    shard = True
    say("elder", de="Als ich dich gefragt hab, hättest du lügen können. Hast du nicht.",
                 en="When I asked you, you could have lied. You didn’t.")
    say("nelia", de="Ich hatte es vor.",
                 en="I was going to.")
    say("elder", de="Hier, die Zacke. Lag im Saatgut, da sucht keiner. Und der Händler, bleibt der bei dir?",
                 en="Here, the shard. It was in with the seed, nobody looks there. And that merchant, is he staying with you?")
    say("nelia", de="Ja. Er schuldet mir drei Wagen Korn.",
                 en="Yes. He owes me three carts of grain.")


# ---------- Small talk when nobody has spoken for a while ----------

def hammer():
    say("orrin", de="Du redest nicht mehr mit mir.",
                 en="You’re not talking to me any more.")
    say("nelia", de="Doch. Gib mal den Hammer.",
                 en="I am. Pass the hammer.")


def tuesdays():
    if not taran_joined:
        return
    say("orrin", de="Kann der auch lachen?",
                 en="Can he laugh, that one?")
    say("taran", de="Ja.",
                 en="Yes.")
    say("orrin", de="Und wann?",
                 en="And when?")
    say("taran", de="Dienstags.",
                 en="Tuesdays.")


def grain():
    say("nelia", de="Was hast du für das Korn bekommen? Damals?",
                 en="What did you get for the grain? Back then?")
    say("orrin", de="Knöpfe.",
                 en="Buttons.")


def stew():
    if not taran_joined:
        return
    say("taran", de="Die Suppe ist gut.",
                 en="Good soup.")
    say("nelia", de="Das ist Waschwasser, Taran.",
                 en="That’s the washing water, Taran.")
    say("taran", de="Ich hatte schlechtere.",
                 en="I’ve had worse.")


def reading_fee():
    say("orrin", de="Der Herold wollte hundert Taler von mir. Fürs Vorlesen.",
                 en="The herald wanted a hundred thalers off me. For the reading.")
    say("nelia", de="Und du hast bezahlt?",
                 en="And you paid?")
    say("orrin", de="Achtzig. Verhandeln kann ich noch.",
                 en="Eighty. I can still haggle.")


@on_start
def small_talk():
    wait_until(lambda: herald_at is not None)
    for scene in [hammer, tuesdays, grain, stew, reading_fee]:
        wait_until(lambda: quiet() >= 200)
        scene()
