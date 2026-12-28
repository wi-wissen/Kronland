# Nelia returns alone. Three strangers arrive at the castle after the find.
promised = False     # the newcomers have told Nelia about the quarry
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
    say("nelia", de="Hallo? Ist denn hier noch jemand?",
                 en="Hello? Is anybody still here?", seconds=3)
    say("orrin", de="Hier drüben! Auf dem Dorfplatz!",
                 en="Over here! On the village square!", seconds=3)


@on_talk("stranger")
def meet_orrin(visitor):
    global met
    stranger.stop_talking()
    met = True
    say("orrin", de="Endlich Kundschaft! Darf ich Euch ein Band zeigen? Oder braucht Ihr Knöpfe?",
                 en="A customer at last! May I show you a ribbon? Or do you need buttons?", seconds=5)
    say("nelia", de="Ihr wollt hier was verkaufen? In Lindgrund ist schon lange kein Markt mehr. Wir sind vor Jahren alle geflohen.",
                 en="You want to sell things here? Lindgrund hasn’t had a market in years. We all fled a long time ago.", seconds=7)
    say("orrin", de="Aber Ihr seid ja hier?",
                 en="But you’re here, aren’t you?", seconds=2)
    say("nelia", de="Ja, jetzt wieder. Mein Vater hat mir geholfen, aus einem von Malvors Kornarbeitslagern zu fliehen.",
                 en="I am now. My father helped me escape. I was doing forced labour in one of Malvor’s granaries.", seconds=6)
    say("orrin", de="Davon hab ich gehört. Grausig, wie’s da zugeht. Und ich beklag mich, weil ich hier mit einem kaputten Rad festsitze.",
                 en="I’ve heard about those camps. Dreadful places. And here I am complaining about being stranded with a broken wheel.", seconds=7)
    say("nelia", de="Kauft Ihr denn auch was an, Herr …?",
                 en="Do you buy things too, Master …?", seconds=2.5)
    say("orrin", de="Orrin. Kommt drauf an. Was habt Ihr denn, Frau …?",
                 en="Orrin. That depends. What have you got, Mistress …?", seconds=3.5)
    say("nelia", de="Nelia. Und was ich hab, weiß ich selber noch nicht. Vater hat mir unter der alten Linde einen Schatz vergraben. Damit ich neu anfangen kann.",
                 en="Nelia. And I don’t know yet. Father buried a treasure for me under the old lime tree. Something to give me a fresh start.", seconds=8.5)
    say("orrin", de="Wenn Ihr wollt, helf ich Euch suchen.",
                 en="I can help you look, if you like.", seconds=2.5)
    remove(stranger)
    merchant = add_hero(HUMAN, "orrin", place("orrinSeat"))
    merchant.move_to(place("oldRoot"), wait=False)
    show_objective("root")
    reveal(place("oldRoot"), seconds=60)


@on_objective("root", "done")
def prong(id, status):
    global elder
    say("nelia", de="Was meint Ihr, reicht das für einen Neuanfang?",
                 en="What do you think? Is that enough to start over?", seconds=3)
    say("orrin", de="Mädchen, wisst Ihr überhaupt, was Ihr da gefunden habt?",
                 en="My dear, do you have any idea what you’ve found?", seconds=4)
    say("nelia", de="Gold, hoffe ich.",
                 en="Gold, I hope.", seconds=2)
    say("orrin", de="Eine der fünf Zacken der Königskrone!",
                 en="It’s one of the five shards of the royal crown!", seconds=3)
    say("nelia", de="Wie kommt denn mein Vater an ein Stück von der Königskrone?",
                 en="How did my father get hold of a piece of the royal crown?", seconds=4)
    say("orrin", de="König Edrian ist doch vom höchsten Schlossturm in den Tod gestürzt. Dabei ist seine Krone zerbrochen.",
                 en="Remember how King Edrian fell to his death from the tallest tower of his castle? That’s when his crown broke.", seconds=6)
    say("nelia", de="Damals, als es mitten im Juli begonnen hat zu schneien und seitdem nicht mehr aufgehört hat.",
                 en="That was when it started snowing in the middle of July. It hasn’t stopped since.", seconds=6)
    say("orrin", de="Ja, vor fünf Wintern. Wo Euer Vater die Zacke gefunden hat, müsst Ihr ihn selbst fragen.",
                 en="Yes, five winters ago. As for where your father found the shard, you’d have to ask him.", seconds=5.5)
    say("nelia", de="Das würd ich ja gern. Malvors Leute haben ihn mit den anderen Holzfällern nach Norden gebracht.",
                 en="I wish I could. Malvor’s men took him north with the other woodcutters.", seconds=6.5)
    say("orrin", de="Wollt Ihr ihn suchen?",
                 en="Are you going to look for him?", seconds=2)
    say("nelia", de="Ja. Aber für die Reise brauch ich Geld. Kauft Ihr mir die Zacke ab?",
                 en="Yes. But I’ll need money for the journey. Will you buy the shard?", seconds=4.5)
    say("orrin", de="Ich kann sie Euch nicht bezahlen. Und vor dem, der’s könnte, seid Ihr gerade erst geflohen.",
                 en="I can’t afford it. And the man who could is the very man you just escaped from.", seconds=6)
    say("nelia", de="Der Statthalter? Was will der denn mit einer kaputten Krone?",
                 en="The governor? What does he want with a broken crown?", seconds=4)
    say("orrin", de="König werden. Wer die fünf Zacken zusammenfügt, dem gehört nach altem Recht der Thron. Deshalb suchen seine Soldaten überall danach.",
                 en="He wants to be king. By ancient law, whoever puts the five shards back together wins the throne. That’s why his soldiers are looking everywhere for them.", seconds=8)
    say("nelia", de="Dann sollen sie weitersuchen. Malvor hat uns im Kornlager hungern lassen. Dem geb ich gar nichts.",
                 en="Then let them keep looking. Malvor left us to starve in that camp. He’s not getting a thing from me.", seconds=6.5)

    # The newcomers reach the castle independently, after the private conversation.
    spawn_serfs(HUMAN, 3)
    say("villager", de="Hallo? Ist jemand in der Burg?",
                    en="Hello? Is there anyone in the castle?", seconds=2.5, look=home)
    say("nelia", de="Hier drüben! An der Linde!",
                 en="Over here! By the lime tree!", seconds=2)
    say("villager", de="Habt ihr noch ein Dach für uns? Wir sind zu dritt.",
                    en="Have you got room for us under your roof? There are three of us.", seconds=3.5, look=home)
    say("nelia", de="Platz haben wir genug. Nur das Dach müssen wir selber bauen. Helft ihr mir, die Balken aus den Trümmern zu holen?",
                 en="Plenty of room. But we’ll have to build the roof ourselves. Will you help me get the beams out of the rubble?", seconds=7, look=place("ruins") if "ruins" in places() else home)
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
    say("villager", de="Wenn die Häuser stehen, können wir dann unsere Familien aus dem Wald holen?",
                    en="Once the houses are up, can we bring our families out of the woods?", seconds=5)
    say("nelia", de="Aus dem Wald? Warum habt ihr sie denn nicht gleich mitgebracht?",
                 en="The woods? Why didn’t you bring them with you?", seconds=4)
    say("villager", de="Wir sind aus dem Steinbruch im Norden geflohen. Wir wollten erst sehen, ob hier Eintreiber sind.",
                    en="We escaped from the quarry up north. We wanted to make sure there weren’t any collectors here.", seconds=6)
    say("nelia", de="Nach Norden haben sie auch die Holzfäller aus dem Kornlager gebracht. Habt ihr die unterwegs gesehen?",
                 en="They took the woodcutters from the granary north too. Did you see them on the way?", seconds=6)
    say("villager", de="Bis Beaucroix waren wir zusammen. Von da sind die Holzfäller mit den Fuhrleuten weiter.",
                     en="We travelled together as far as Beaucroix. The woodcutters went on with the carters.")
    say("orrin", de="Ich kenne die Fuhrleute vom Markt in Beaucroix. Sobald das Dorf steht, gehen wir zusammen hin.",
                 en="I know the carters from Beaucroix market. Once the village is rebuilt, we’ll go together.")
    say("villager", de="Und wenn die Eintreiber kommen, während ihr weg seid? Die bringen uns zurück in den Steinbruch.",
                    en="What if the collectors come while you’re away? They’ll take us back to the quarry.")
    say("nelia", de="Wir gehen erst, wenn ihr hier sicher seid. Versprochen.",
                 en="We won’t leave until you’re safe here. I promise.")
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
    say("collector", de="Wir suchen drei Ausreißer aus dem Steinbruch. Die arbeiten doch hier für dich, oder?",
                     en="We’re looking for three runaways from the quarry. We hear they work for you.")
    say("nelia", de="Das stimmt. Und hier bleiben sie.",
                 en="They do. And they’re staying.")
    say("collector", de="Wer bist du denn, dass du dem Statthalter seine Leute wegnimmst?",
                     en="And who are you to take the governor’s people from him?")
    say("orrin", de="Ihr sprecht mit König Edrians Tochter.",
                 en="You’re speaking to King Edrian’s daughter.")
    say("collector", de="Das soll ich dir glauben, Händler?",
                     en="You expect me to believe that, merchant?")
    say("orrin", de="Nelia, zeigt ihm die Zacke. Und Ihr fragt besser erst Malvor, ob Ihr Euch mit der Prinzessin anlegen sollt.",
                 en="Nelia, show him the shard. You’d best ask Malvor first if he wants a quarrel with the princess.")
    say("collector", de="Ich bring ihm lieber gleich die Zacke mit. Und die drei da auch. Vorwärts!",
                     en="I’d sooner bring him the shard. And those three. Forward!")
    collectors = spawn(BANDITS, "spear1", place("collectorFrom"), count=2, soldiers=2)
    attack(collectors, (home.x, home.y))
    show_objective("collectors")
    if collectors:
        reveal(collectors[0], seconds=30)
        camera.jump_to(collectors[0])


@on_objective("collectors", "done")
def driven_off(id, status):
    say("nelia", de="Orrin, Ihr müsst den Leuten sagen, dass ich keine Prinzessin bin.",
                 en="Orrin, you have to tell them I’m no princess.")
    say("orrin", de="Ich wollte doch nur, dass der Kerl umkehrt!",
                 en="I was only trying to make him turn back!")
    say("villager", de="Hoheit? Können wir jetzt unsere Familien nachholen?",
                    en="Your Highness? Can we send for our families now?")
    say("nelia", de="Ja. Holt sie her.",
                 en="Yes. Bring them home.")
    say("orrin", de="Soll ich’s ihnen jetzt sagen?",
                 en="Shall I tell them now?")
    say("nelia", de="Wartet, bis die Familien hier sind. Sonst trauen die sich nie aus dem Wald.",
                 en="Wait till their families get here. Otherwise they’ll never dare come out of the woods.")


@on_talk("elder")
def elder_talk(visitor):
    global helped
    if visitor.name != "orrin":
        say("elderNeighbor", de="Schick mir den Händler, Kind. Der redet für zwei.",
                     en="Send me the merchant, child. He talks for two.")
        return
    elder.stop_talking()
    say("orrin", de="Nelia will Lindgrund wieder aufbauen. Könnt Ihr ihr helfen?",
                 en="Nelia is rebuilding Lindgrund. Could you spare her a hand?")
    say("elderNeighbor", de="Ihr Vater hat mir damals das Dach gemacht. Was braucht sie?",
                 en="Her father put a roof over my head. What does she need?")
    say("orrin", de="Holz und ein paar kräftige Leute.",
                 en="Timber and a few strong backs.")
    say("elderNeighbor", de="Dann schick ich euch drei Leute und die Balken aus der Scheune.",
                 en="Then I’ll send three people and the beams from the barn.")
    set_diplomacy(HUMAN, player("neighbors"), "allied")
    spawn_serfs(HUMAN, 3)
    give(HUMAN, wood=300)
    helped = True
    remember("neighbors")
