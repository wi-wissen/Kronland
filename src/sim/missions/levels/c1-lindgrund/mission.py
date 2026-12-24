# Flow (also the introduction, Orrin explains): meet Orrin → old tree (Nelia's father hid the prong there in his glove;
# Orrin's lie, three serfs return)
# → beams from the rubble → village centre → houses → farms → workers; payday explains taxes; only then Malvor's
# collectors come – they know of the tree from the woodcutter who swore there was none, and he is "up north".
# Whoever is further along fulfils revealed objectives at once.

met = False          # Nelia has talked to the stranger on the square
helped = False       # the neighbouring village sends people and wood
paid = False         # the first payday with workers has been explained
collectors = []      # Malvor's collectors (once they come)
elder = None         # the village elder next door (after the find)


def hauling():
    """Do serfs cut wood (at the beams or at trees)?"""
    for serf in serfs():
        if serf.res == "wood":
            return True
    return False


# ---------- Objectives (in the order of the objectives panel) ----------

objective("meet", lambda: met,
          de="Wähle Nelia aus und schick sie zum Fremden auf dem Dorfplatz",
          en="Select Nelia and send her to the stranger on the square")
hint("meet", entity=stranger)
objective("root", lambda: len(figures_near(place("oldRoot"), radius=2, kind="nelia", side="own")) > 0, hidden=True,
          de="Schick Nelia zum alten Baum am Waldrand",
          en="Send Nelia to the old tree at the edge of the forest")
hint("root", area="oldRoot")
objective("wood", lambda: met and hauling(), hidden=True,
          de="Wähle die Leibeigenen und schick sie an die Balken bei den Trümmern",
          en="Select the serfs and send them to the beams by the ruins")
hint("wood", area="ruins")
objective("center", lambda: (count("villageCenter"), 1), hidden=True,
          de="Bau das Dorfzentrum auf dem Dorfplatz wieder auf",
          en="Rebuild the village centre on the square")
hint("center", area="square", ui=["build-villageCenter", "quick-all"],
     ui_until=lambda: count("villageCenter", placed=True) >= 1)
objective("homes", lambda: (count("residence"), 2), hidden=True,
          de="Baue 2 Wohnhäuser",
          en="Build 2 residences")
hint("homes", ui=["build-residence", "quick-all"], ui_until=lambda: count("residence", placed=True) >= 2)
objective("farms", lambda: (count("farm"), 2), hidden=True,
          de="Baue 2 Bauernhöfe",
          en="Build 2 farms")
hint("farms", ui=["build-farm", "quick-all"], ui_until=lambda: count("farm", placed=True) >= 2)
objective("workers", lambda: (count("worker"), 6), hidden=True,
          de="Gib 6 Arbeitern Bett und Essen",
          en="Give 6 workers a bed and food")
hint("workers", area="clayShaft", ui=["build-clayMine", "quick-all"], ui_until=lambda: count("clayMine", placed=True) >= 1)
objective("collectors", lambda: (len(collectors) - alive(collectors), len(collectors)), hidden=True,
          de="Vertreibe Malvors Eintreiber",
          en="Drive off Malvor’s collectors")
objective("neighbors", lambda: helped, primary=False, hidden=True,
          de="Optional: Orrin soll mit der Dorfältesten nebenan reden",
          en="Optional: Have Orrin talk to the elder next door")


# ---------- Arrival ----------

@on_start
def arrival():
    say("nelia", de="Lindgrund. Kein Rauch, kein Hund, der bellt. Sie sind alle zu Malvor gegangen – für eine Schüssel Korn.",
                 en="Lindgrund. No smoke, no barking dog. They’ve all gone to Malvor – for a bowl of grain.")
    say("orrin", de="He! Du da, mit dem Bündel! Komm her zum Dorfplatz – ich beiße nicht, ich handle nur.",
                 en="Hey! You there, with the bundle! Come over to the square – I don’t bite, I only trade.")


# Orrin waits on the square; spoken to, he joins as a hero
@on_talk("stranger")
def meet_orrin(visitor):
    global met
    stranger.stop_talking()
    met = True
    say("orrin", de="Endlich ein Gesicht! Orrin, Händler in Bändern, Knöpfen und guten Ratschlägen. Mein Karrenrad ist gebrochen – und hier kauft keiner mehr.",
                 en="Finally a face! Orrin, merchant of ribbons, buttons and good advice. My cart wheel is broken – and nobody here buys anything.")
    say("nelia", de="Ich bin Nelia. Ich wohne hier. Also – früher.",
                 en="I’m Nelia. I live here. Well – I used to.")
    say("orrin", de="Vor drei Wintern hab ich auf dem Platz noch Kuchen bekommen. Wo sind denn alle?",
                 en="Three winters ago I had cake on this square. Where has everyone gone?")
    say("nelia", de="In Malvors Kornlager. Ich bin raus, mein Vater hat die Tür aufgehalten. „Lauf heim“, hat er gesagt, „und schau unter den alten Baum.“",
                 en="Malvor’s granary. I got out, my father held the door. “Run home,” he said, “and look under the old tree.”")
    say("orrin", de="Dann schau, bevor es ein anderer tut. Der goldene Ring zeigt dir, wo.",
                 en="Then look before somebody else does. The golden ring shows you where.")
    remove(stranger)
    add_hero(HUMAN, "orrin", place("orrinSeat"))
    show_objective("root")
    reveal(place("oldRoot"), seconds=60)


# ---------- The find at the old tree ----------

@on_objective("root", "done")
def prong(id, status):
    # The rumour of the princess reaches the neighbouring village
    global elder
    if "villageArea" in places():
        show_objective("neighbors")
        elder = npc("elder", look="npc.elder", at=place("villageArea"), owner=player("neighbors"))
        reveal(place("villageArea"), seconds=40)
    say("nelia", de="Vaters Handschuh. Und da steckt was drin … Au! Ist das kalt.",
                 en="Father’s glove. And there’s something in it … Ow! That’s freezing.")
    say("orrin", de="Halt es mal ins Licht. – Kind! Das ist eine Zacke von König Edrians Krone! Die liegt doch im Thronsee, mitsamt dem König!",
                 en="Hold it up to the light. – Child! That’s a shard of King Edrian’s crown! That’s supposed to be in the Throne Lake, along with the king!")
    say("nelia", de="Die hier lag unter unserem Baum.",
                 en="This one was under our tree.")
    say("orrin", de="Unter eurem … Moment. He! Ihr da im Wald, ich seh euch doch! Die verlorene Prinzessin ist wieder da!",
                 en="Under your … Hang on. Hey! You in the woods, I can see you! The lost princess is back!")
    say("nelia", de="Welche Prinzessin?", en="What princess?")
    say("orrin", de="Du. Lächeln.", en="You. Smile.")
    spawn_serfs(HUMAN, 3)
    say("villager", de="Eine Prinzessin? In Lindgrund? Ich hab’s immer gesagt! Wartet, wir kommen raus!",
                    en="A princess? In Lindgrund? I’ve always said so! Wait, we’re coming out!")
    # Only now, quietly between the two of them: why the shard matters (and why Malvor wants it)
    say("nelia", de="Orrin. Mein Vater schlägt Holz.",
                 en="Orrin. My father chops wood.")
    say("orrin", de="Und die drei saßen bis eben im Gebüsch. Jetzt stehen sie hier. Willst du es ihnen sagen?",
                 en="And those three were sitting in a bush until just now. Look at them. Do you want to tell them?")
    say("nelia", de="… Morgen.", en="… Tomorrow.")
    say("orrin", de="Eben. Und steck das Ding gut weg. Die Krone ist in fünf Zacken zerbrochen. Wer alle fünf hat, den müssen die Provinzen krönen, das ist altes Recht. Malvor sucht sie auch.",
                 en="Thought so. And keep that thing out of sight. The crown broke into five shards. Whoever has all five, the provinces must crown – old law. Malvor is looking for them too.")
    say("nelia", de="Wozu? Er hat doch schon alles.",
                 en="What for? He’s got everything already.")
    say("orrin", de="Er ist Statthalter. Den kann man absetzen. Einen König hat man, bis er ertrinkt.",
                 en="He’s a governor. You can sack a governor. A king you’re stuck with until he drowns.")
    say("orrin", de="So, drei Paar Hände. Wähl sie aus und zeig ihnen, wohin: Bei den Trümmern liegen trockene Balken. Ohne Holz kein Dach.",
                 en="Right, three pairs of hands. Select them and point where: there are dry beams by the ruins. No wood, no roof.")
    show_objective("wood")


# ---------- Building up the village ----------

@on_objective("wood", "done")
def beams(id, status):
    say("orrin", de="Jetzt das Dorfzentrum, sonst zieht hier keiner her. Öffne das Baumenü und setz es auf die alten Grundmauern. Wer ausgewählt ist, baut gleich los.",
                 en="Now the village centre, or nobody will move here. Open the build menu and set it on the old foundations. Whoever is selected starts building at once.")
    show_objective("center")


@on_objective("center", "done")
def centre(id, status):
    say("nelia", de="Da oben hing mal die Glocke. Die hat immer zu früh geläutet.",
                 en="The bell used to hang up there. It always rang too early.")
    say("orrin", de="Schön. Jetzt fehlen Betten. Bau zwei Wohnhäuser – wer am Lagerfeuer schläft, schafft am Tag nicht viel.",
                 en="Lovely. Now for beds. Build two residences – anyone who sleeps by a campfire won’t get much done by day.")
    show_objective("homes")


@on_objective("homes", "done")
def homes(id, status):
    say("orrin", de="Geschlafen haben sie. Jetzt wollen sie essen, das hört bei Leuten nie auf. Zwei Bauernhöfe, bitte. Der Bauer zieht gleich mit ein.",
                 en="They’ve slept. Now they want to eat – there’s no end to it with people. Two farms, please. The farmer moves in with them.")
    show_objective("farms")


@on_objective("farms", "done")
def farms(id, status):
    say("orrin", de="Arbeiter kommen von selbst, wenn es Arbeit gibt. Da drüben liegt Lehm. Setz eine Lehmgrube drauf.",
                 en="Workers turn up by themselves when there’s work. There’s clay over there. Put a clay pit on it.")
    show_objective("workers")
    # Only when the village lives again, Malvor's collectors come
    collectors_come()


@on_start
def first_worker():
    # only once there really is a bed and a farm to eat at – the line speaks of both
    wait_until(lambda: count("worker") >= 1 and count("residence") >= 1 and count("farm") >= 1)
    say("nelia", de="Da ist einer! Er hat gefragt, ob das Bett noch frei ist.",
                 en="Here’s one! He asked if the bed was taken.")


# First payday with workers: taxes and new serfs
@on_event("payday")
def payday(income, wages):
    global paid
    if paid or count("worker") < 1:
        return
    paid = True
    say("orrin", de="Hörst du das Klimpern? Zahltag! Jeder Arbeiter zahlt Steuern, und in der Burg holst du davon neue Leibeigene.",
                 en="Hear that jingle? Payday! Every worker pays taxes, and at the castle you get new serfs for it.")
    say("orrin", de="Da stellst du auch ein, wie hoch die Steuern sind. Wird’s zu viel, laufen sie weg. Kennst du ja.",
                 en="That’s where you set the taxes, too. Ask too much and they run away. You know how that goes.")


# ---------- Malvor's collectors ----------

def collectors_come():
    global collectors
    if collectors:
        return
    collectors = spawn(BANDITS, "spear1", place("collectorFrom"), count=2, soldiers=2)
    attack(collectors, (home.x, home.y))
    show_objective("collectors")
    if collectors:
        reveal(collectors[0], seconds=30)
        camera.jump_to(collectors[0])
    say("collector", de="Eintreibung im Namen des Statthalters! Jeder zehnte Sack Korn. Und ein Stück Metall, gelagert unter einem Baum.",
                     en="Collection in the name of the governor! Every tenth sack of grain. And one piece of metal, stored under a tree.")
    say("nelia", de="Woher wisst ihr von dem Baum?",
                 en="How do you know about the tree?")
    say("collector", de="Von einem Holzfäller. Der hat drei Wochen lang geschworen, dass da kein Baum ist.",
                     en="From a woodcutter. He swore for three weeks that there was no tree.")
    say("orrin", de="Reden könnt ihr später! Ruf in der Burg „Zu den Waffen!“, dann nehmen die Leibeigenen ihre Mistgabeln. Und geh mit, das macht ihnen Mut.",
                 en="Chat later! Call “To arms!” at the castle and the serfs will grab their pitchforks. And go with them, it’ll give them courage.")


# After 25 minutes they come in any case
@on_start
def deadline():
    wait_until(lambda: time() >= 1500)
    collectors_come()


@on_objective("collectors", "done")
def driven_off(id, status):
    say("nelia", de="Halt! Der Holzfäller! Wo ist er?",
                 en="Wait! The woodcutter! Where is he?")
    say("collector", de="Im Norden! Da brauchen sie Holz! Und das hier kommt alles in die Liste!",
                     en="Up north! They need wood there! And all of this is going on the list!")
    say("orrin", de="Im Norden ist es bloß noch kälter. In Beaucroix ist Markt. Da weiß immer einer was.",
                 en="Up north it’s only colder. In Beaucroix there’s a market. Somebody there always knows something.")


# ---------- The neighbouring village ----------

@on_talk("elder")
def elder_talk(visitor):
    global helped
    if visitor.name != "orrin":
        say("elder", de="Schick mir den Händler, Kind. Der redet für zwei.",
                     en="Send me the merchant, child. He talks enough for two.")
        return
    elder.stop_talking()
    say("orrin", de="Ehrwürdige Mutter! Die Prinzessin ist zurück, und sie friert in Lindgrund.",
                 en="Honoured mother! The princess has returned, and she is freezing in Lindgrund.")
    say("elder", de="Das ist die Kleine vom Holzfäller. Der hat mir das Dach gemacht. Was braucht sie?",
                 en="That’s the woodcutter’s little one. He did my roof. What does she need?")
    say("orrin", de="Äh. Holz. Und Leute.",
                 en="Er. Wood. And people.")
    say("elder", de="Dann sag das doch. Drei Mann und die Balken hinter der Scheune. Die Prinzessin kannst du behalten.",
                 en="Then say so. Three hands and the beams behind the barn. You can keep the princess.")
    set_diplomacy(HUMAN, player("neighbors"), "allied")
    spawn_serfs(HUMAN, 3)
    give(HUMAN, wood=300)
    helped = True
    remember("neighbors")


# ---------- Small talk when nobody has spoken for a while ----------

@on_start
def small_talk():
    wait_until(lambda: met and quiet() >= 200)
    say("nelia", de="Du könntest das Rad doch reparieren.",
                 en="You could always mend that wheel.")
    say("orrin", de="Könnte ich. Aber dann müsste ich ja weiter.",
                 en="I could. But then I’d have to move on.")
    wait_until(lambda: quiet() >= 200)
    say("orrin", de="Was hat dein Vater eigentlich noch vergraben?",
                 en="What else has your father buried, by the way?")
    say("nelia", de="Eine Axt. Und Rüben. Die Rüben hat er nie wiedergefunden.",
                 en="An axe. And turnips. He never found the turnips again.")
