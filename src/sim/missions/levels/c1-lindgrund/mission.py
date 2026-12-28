# Nelia stayed in Lindgrund. The three quarry workers arrive after the find.
promised = False     # Nelia has promised the quarry workers protection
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


def spokesman():
    """The newcomer who speaks for the three: whoever of the serfs is nearest to Nelia (the view shows this one)."""
    lead = hero_of(HUMAN, "nelia")
    best = None
    for serf in serfs():
        if best is None or (lead is not None and distance(serf, lead) < distance(best, lead)):
            best = serf
    return best or home


# ---------- Objectives (in the order of the objectives panel) ----------

objective("meet", lambda: met,
          de="Wähle Nelia aus und schick sie zum Fremden auf dem Dorfplatz",
          en="Select Nelia and send her to the stranger on the square")
hint("meet", entity=stranger)
objective("root", lambda: len(figures_near(place("oldRoot"), radius=2, kind="nelia", side="own")) > 0, hidden=True,
          de="Schick Nelia zur alten Linde am Waldrand",
          en="Send Nelia to the old lime tree at the edge of the forest")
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
          de="Beschäftige 6 Arbeiter. Baue eine Lehmgrube auf dem markierten Schacht.",
          en="Employ 6 workers. Build a clay pit on the marked shaft.")
hint("workers", area="clayShaft", ui=["build-clayMine", "quick-all"], ui_until=lambda: count("clayMine", placed=True) >= 1)
objective("collectors", lambda: (len([unit for unit in collectors if not unit.alive or unit.owner == HUMAN]), len(collectors)), hidden=True,
          de="Vertreibe Malvors Eintreiber. Rufe in der Burg „Zu den Waffen!“",
          en="Drive off Malvor’s collectors. Choose “To arms!” at the castle.")
objective("neighbors", lambda: helped, primary=False, hidden=True,
          de="Optional: Orrin soll mit der Dorfältesten nebenan reden",
          en="Optional: Have Orrin talk to the elder next door")


@on_start
def arrival():
    say("nelia", de="Hallo? Wer ist da?",
                 en="Hello? Who’s there?")
    say("orrin", de="Hier! Auf dem Dorfplatz!",
                 en="Over here! On the village square!")


@on_talk("stranger")
def meet_orrin(visitor):
    global met
    stranger.stop_talking()
    met = True
    say("orrin", de="Na endlich. Könnt Ihr mir mit meinem Wagen helfen?",
                 en="At last! Could you give me a hand with my cart?")
    say("nelia", de="Was macht Ihr denn hier?",
                 en="What are you doing here?")
    say("orrin", de="Ich war auf dem Weg nach Beaucroix. Dann ist mir das Rad gebrochen. Orrin, übrigens.",
                 en="I was on my way to Beaucroix when my wheel broke. Orrin, by the way.")
    say("nelia", de="Nelia.",
                 en="Nelia.")
    say("orrin", de="Wohnt Ihr hier?",
                 en="Do you live here?")
    say("nelia", de="Vater und ich sind geblieben, als die anderen fortgezogen sind. Jetzt bin ich allein.",
                 en="Father and I stayed when the others left. Now I’m on my own.")
    say("orrin", de="Wo ist Euer Vater?",
                 en="Where’s your father?")
    say("nelia", de="Die Leute des Statthalters Malvor suchten Holzfäller. Vater hat die Arbeit angenommen, damit wir genug Korn haben. Er sollte längst wieder hier sein.",
                 en="Governor Malvor’s men were looking for woodcutters. Father took the job so we’d have enough grain. He should’ve been back long ago.")
    say("orrin", de="Habt Ihr etwas von ihm gehört?",
                 en="Have you heard from him?")
    say("nelia", de="Nichts. Beim Abschied hat er mir gesagt, wo er Gold versteckt hat. Falls er nicht zurückkommt, soll ich es nehmen. Damit kann ich Vorräte kaufen und ihn suchen.",
                 en="Nothing. When we said goodbye, he told me where he’d hidden some gold. If he didn’t come back, I was to take it. I can buy provisions with it and go looking for him.")
    say("orrin", de="Wo ist das Gold? Ich kann Euch sagen, was es wert ist.",
                 en="Where’s the gold? I can tell you what it’s worth.")
    say("nelia", de="Unter der alten Linde. Kommt mit.",
                 en="Under the old lime tree. Come with me.")
    remove(stranger)
    merchant = add_hero(HUMAN, "orrin", place("orrinSeat"))
    merchant.move_to(place("oldRoot"), wait=False)
    show_objective("root")
    reveal(place("oldRoot"), seconds=60)


@on_objective("root", "done")
def prong(id, status):
    global elder
    # Nelia can reach the tree first, or the player may have redirected Orrin.
    merchant = hero_of(HUMAN, "orrin")
    if merchant is not None and distance(merchant, place("oldRoot")) > 3:
        merchant.move_to(place("oldRoot"))
    say("nelia", de="Da ist es. Was meint Ihr, ist das viel wert?",
                 en="There it is. Do you think it’s worth much?")
    say("orrin", de="Woher hat Euer Vater das?",
                 en="Where did your father get this?")
    say("nelia", de="Das hat er mir nicht erzählt.",
                 en="He didn’t say.")
    say("orrin", de="Wartet. Das Wappen hier … Das ist eine Zacke von König Edrians Krone!",
                 en="Wait. This coat of arms … It’s a shard of King Edrian’s crown!")
    say("nelia", de="Die Krone ist doch damals beim Unglück zerbrochen.",
                 en="The crown broke in the accident, didn’t it?")
    say("orrin", de="Ja. Fünf Zacken. Seit fünf Jahren sucht man auch nach seiner Tochter. Keine Spur.",
                 en="Yes. Five shards. And they’ve been looking for his daughter for five years. Not a trace.")
    say("nelia", de="Könnt Ihr mir die Zacke abkaufen?",
                 en="Could you buy the shard from me?")
    say("orrin", de="So viel Geld habe ich nicht. Aber Statthalter Malvor lässt gerade nach den Zacken suchen.",
                 en="I haven’t got that much money. But Governor Malvor has his men looking for the shards right now.")
    say("nelia", de="Was will Malvor mit einer kaputten Krone?",
                 en="What does Malvor want with a broken crown?")
    say("orrin", de="Fünf Jahre ohne Thronerben. Nach altem Brauch darf jetzt jeder, der die Krone wieder vereint, vor den Städten und Dörfern Anspruch auf den Thron erheben.",
                 en="Five years without an heir. By ancient custom, anyone who puts the crown back together can now lay claim to the throne before the towns and villages.")
    say("nelia", de="Vater arbeitet für Malvor. Wenn der meine Zacke will, soll er mir erst sagen, wo Vater ist.",
                 en="Father works for Malvor. If he wants my shard, he can tell me where Father is first.")

    # The newcomers reach the castle independently, after the private conversation.
    spawn_serfs(HUMAN, 3)
    say("villager", de="Hallo? Ist jemand auf der Burg?",
                    en="Hello? Is there anyone at the castle?", look=home)
    say("nelia", de="Hier unten! An der Linde!",
                 en="Down here! By the lime tree!")
    say("villager", de="Wir suchen einen Ort zum Bleiben. Wir sind zu dritt.",
                    en="We need a place to stay. There are three of us.", look=home)
    say("nelia", de="Platz ist genug. Helft ihr mir, die alten Häuser wieder aufzubauen?",
                 en="Plenty of room. Will you help me rebuild the old houses?", look=place("ruins") if "ruins" in places() else home)
    show_objective("wood")

    # Only now do we need hands and timber from the next village.
    if "villageArea" in places():
        show_objective("neighbors")
        elder = npc("elder", look="npc.elder", at=place("villageArea"), owner=player("neighbors"), speaker="elderNeighbor")
        reveal(place("villageArea"), seconds=40)


@on_objective("wood", "done")
def beams(id, status):
    global promised
    show_objective("center")
    say("villager", de="Unsere Familien warten im Wald. Können wir sie holen, wenn die Häuser stehen?",
                    en="Our families are waiting in the woods. Can we go and get them once the houses are up?", look=spokesman())
    say("nelia", de="Natürlich. Wo kommt ihr her?",
                 en="Of course. Where have you come from?")
    say("villager", de="Wir haben in Malvors Steinbruch gearbeitet. Seit Wochen warten wir auf unseren Lohn. Die Eintreiber wollten uns nicht gehen lassen. Wir sind trotzdem gegangen.",
                    en="We worked in Malvor’s quarry. We’ve been waiting weeks for our wages. The collectors wouldn’t let us leave. We left anyway.", look=spokesman())
    say("nelia", de="Mein Vater arbeitet auch für Malvor. Ein Holzfäller aus Lindgrund. Ist euch so jemand begegnet?",
                 en="My father works for Malvor too. A woodcutter from Lindgrund. Have you met anyone like that?")
    say("villager", de="Ja! Er hat von seiner Tochter Nelia erzählt. Wir waren mit den Holzfällern unterwegs nach Beaucroix.",
                    en="Yes! He told us about his daughter Nelia. We travelled with the woodcutters to Beaucroix.", look=spokesman())
    say("nelia", de="Habt ihr ihn dort zuletzt gesehen?",
                 en="Was that where you last saw him?")
    say("villager", de="Ja. Fuhrleute haben die Holzfäller übernommen. Wohin sie wollten, weiß ich nicht.",
                    en="Yes. Some carters took the woodcutters on from there. I don’t know where they were headed.", look=spokesman())
    say("orrin", de="Dann fragen wir auf dem Markt in Beaucroix nach ihnen.",
                 en="Then let’s ask around for them at the market in Beaucroix.")
    say("villager", de="Und wenn die Eintreiber kommen, während ihr fort seid?",
                    en="What if the collectors come while you’re away?", look=spokesman())
    say("nelia", de="Wir lassen euch erst allein, wenn ihr euch hier verteidigen könnt.",
                 en="We’ll stay until you can defend yourselves.")
    promised = True


@on_objective("center", "done")
def centre(id, status):
    show_objective("homes")


@on_objective("homes", "done")
def homes(id, status):
    show_objective("farms")


@on_objective("farms", "done")
def farms(id, status):
    show_objective("workers")


@on_event("payday")
def payday(income, wages):
    global paid
    if paid or count("worker") < 1:
        return
    paid = True
    message(de="Zahltag! Von den Steuern der Arbeiter kannst du in der Burg neue Leibeigene anwerben.",
            en="Payday! Use the workers’ taxes to hire more serfs at the castle.")


# Even after the time limit, let the newcomers explain who is after them first.
@on_start
def collectors_come():
    global collectors
    wait_until(lambda: promised and (time() >= 1500 or objective_status("farms") == "done"))
    # Their leader comes up to Nelia; his men wait at the edge of the village and attack after the talk
    lead = hero_of(HUMAN, "nelia") or home
    leader = npc("collector", look="soldier.spear.leader", at=find_open(lead, min_r=2, max_r=5) or home, speaker="collector")
    say("collector", de="Drei Arbeiter aus dem Steinbruch. Sie sollen hier sein.",
                     en="Three workers from the quarry. We hear they’re here.")
    say("nelia", de="Sind sie. Sie wollen hierbleiben.",
                 en="They are. They want to stay.")
    say("collector", de="Sie sind für den Steinbruch verpflichtet. Der Statthalter braucht sie. Wer bist du überhaupt?",
                     en="They’re bound to the quarry. The governor needs them. Who are you, anyway?")
    say("nelia", de="Nelia. Ich bin von hier.",
                 en="Nelia. I’m from here.")
    say("orrin", de="Und wenn Ihr wüsstet, mit wem Ihr redet, würdet Ihr den Ton ändern. Das ist König Edrians Tochter.",
                 en="And if you knew who you were talking to, you’d change your tone. This is King Edrian’s daughter.")
    say("collector", de="Die Prinzessin? Die ist seit fünf Jahren verschwunden.",
                     en="The princess? She’s been missing for five years.")
    say("orrin", de="Seht Euch ihre Kronenzacke an. Wollt Ihr wirklich riskieren, die Königstochter anzugreifen?",
                 en="Look at the shard of the crown she has. Do you really want to risk attacking the king’s daughter?")
    say("collector", de="Ob Prinzessin oder nicht, die Zacke nehme ich mit. Vorwärts!",
                     en="Princess or not, I’m taking that shard. Forward!")
    remove(leader)
    collectors = spawn(BANDITS, "spear1", place("collectorFrom"), count=2, soldiers=2)
    attack(collectors, (home.x, home.y))
    show_objective("collectors")
    if collectors:
        reveal(collectors[0], seconds=30)
        camera.jump_to(collectors[0])


@on_objective("collectors", "done")
def driven_off(id, status):
    say("villager", de="Prinzessin? Ihr habt doch selbst nach Eurem Vater gefragt.",
                    en="Princess? But you asked us about your father yourself.", look=spokesman())
    say("orrin", de="Ich dachte, die Eintreiber würden vor einer Königstochter zurückschrecken.",
                 en="I thought the collectors might think twice about taking on the king’s daughter.")
    say("nelia", de="Hat ja wunderbar funktioniert, Orrin.",
                 en="Well, that worked beautifully, Orrin.")
    say("villager", de="Die Geschichte von der Prinzessin wird sich herumsprechen. Was soll ich meinen Leuten erzählen?",
                    en="Word about the princess will get around. What do I tell my people?", look=spokesman())
    say("nelia", de="Dass sie nach Hause kommen können.",
                 en="That they can come home.")
    say("orrin", de="Und die Sache mit der Prinzessin?",
                 en="And what about the princess?")
    say("nelia", de="Wenn die Leute glauben, dass ich die Prinzessin bin, helfen sie uns vielleicht, Vater zu finden.",
                 en="If people think I’m the princess, they might help us find Father.")
    say("orrin", de="Du willst das Gerücht stehen lassen?",
                 en="You want to let the rumour stand?")
    say("nelia", de="Fürs Erste, ja.",
                 en="For now, yes.")


@on_talk("elder")
def elder_talk(visitor):
    global helped
    if visitor.name != "orrin":
        say("elderNeighbor", de="Schick mir den Händler, Kind. Mit dem kann ich über Holz verhandeln.",
                             en="Send me the merchant, child. I can bargain with him for timber.")
        return
    elder.stop_talking()
    say("orrin", de="Nelia baut Lindgrund wieder auf. Könnt Ihr ihr helfen?",
                 en="Nelia’s rebuilding Lindgrund. Can you help her?")
    say("elderNeighbor", de="Ihr Vater hat mir einst das Dach gedeckt. Was braucht sie?",
                         en="Her father put a roof over my head once. What does she need?")
    say("orrin", de="Holz und ein paar kräftige Leute.",
                 en="Timber and a few strong arms.")
    say("elderNeighbor", de="Drei Leute kann ich entbehren. Und die Balken aus der Scheune.",
                         en="I can spare three people. And the beams from the barn.")
    set_diplomacy(HUMAN, player("neighbors"), "allied")
    spawn_serfs(HUMAN, 3)
    give(HUMAN, wood=300)
    helped = True
    remember("neighbors")
