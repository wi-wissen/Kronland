# Three fugitives return after the find. Orrin invents the princess to protect them.
challenged = False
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
objective("collectors", lambda: (len(collectors) - alive(collectors), len(collectors)), hidden=True,
          de="Vertreibe Malvors Eintreiber. Rufe in der Burg „Zu den Waffen!“",
          en="Drive off Malvor’s collectors. Choose “To arms!” at the castle.")
objective("neighbors", lambda: helped, primary=False, hidden=True,
          de="Optional: Orrin soll mit der Dorfältesten nebenan reden",
          en="Optional: Have Orrin talk to the elder next door")


# Arrival, the five shards and the reason the three fugitives are waiting in the woods.
@on_start
def arrival():
    say("narrator", de="Als vor fünf Jahren mitten im Juli plötzlich der Winter hereinbrach, stürzte König Edrian vom höchsten Turm seines Schlosses in den Tod. Seine Krone zerbrach in fünf Teile, die seither verschollen sind.",
                    en="Five years ago, winter came without warning in the middle of July. King Edrian fell to his death from the highest tower of his castle. His crown broke into five pieces. All five vanished that day.")
    say("narrator", de="Wer die Krone wieder zusammenfügt, soll nach altem Recht der neue König werden.",
                    en="By ancient law, whoever can piece the crown back together shall be the next king.")
    say("narrator", de="Seitdem durchstreift Statthalter Malvor mit den verbliebenen königlichen Truppen das Land auf der Suche nach der Krone.",
                    en="Ever since, Governor Malvor and what remains of the royal army have been searching the land for the crown.")
    say("nelia", de="Hallo? Ist denn hier noch jemand?",
                 en="Hello? Is anybody still here?")
    say("orrin", de="Hier drüben! Auf dem Dorfplatz!",
                 en="Over here! On the village square!")


@on_talk("stranger")
def meet_orrin(visitor):
    global met
    stranger.stop_talking()
    met = True
    say("orrin", de="Endlich Kundschaft! Darf ich Euch ein Band zeigen? Oder braucht Ihr Knöpfe?",
                 en="A customer at last! May I show you a ribbon? Or do you need buttons?")
    say("nelia", de="Ihr wollt hier was verkaufen? In Lindgrund ist schon lange kein Markt mehr.",
                 en="You came here to sell things? Lindgrund hasn’t had a market in years.")
    say("orrin", de="Ich wär ja längst weitergezogen, aber mir ist ein Rad am Karren gebrochen.",
                 en="I’d have moved on by now, but a wheel broke on my cart.")
    say("nelia", de="Ihr seid doch Händler. Könnt Ihr mir sagen, was mein Schatz wert ist?",
                 en="You’re a merchant? Perhaps you can tell me what my treasure’s worth.")
    say("orrin", de="Ein Schatz? Darf ich ihn sehen?",
                 en="Treasure? Now that I’d like to see!")
    say("nelia", de="Ich muss ihn erst finden. Vater hat ihn unter der alten Linde versteckt, damit ich hier neu anfangen kann.",
                 en="I have to find it first. Father hid it under the old lime tree so I could make a fresh start here.")
    say("orrin", de="Ich bin Orrin. Wenn Ihr wollt, helf ich Euch suchen.",
                 en="I’m Orrin. I could help you look, if you like.")
    remove(stranger)
    add_hero(HUMAN, "orrin", place("orrinSeat"))
    show_objective("root")
    reveal(place("oldRoot"), seconds=60)
    say("narrator", de="In Malvors Kornlager bekam Nelia kaum noch zu essen. Bevor die Soldaten ihren Vater, einen Holzfäller, nach Norden brachten, half er ihr zu fliehen.",
                    en="Nelia was going hungry in Malvor’s granary. Before the soldiers took her father, a woodcutter, north, he helped her escape.")
    say("narrator", de="Drei Geflohene aus den Steinbrüchen warteten im Wald. Nelia hatte versprochen, sie zu rufen, sobald der Weg ins Dorf frei war.",
                    en="Three others who’d escaped from the quarries were waiting in the woods. Nelia had promised to call them once the way was clear.")


@on_objective("root", "done")
def prong(id, status):
    global elder
    if "villageArea" in places():
        show_objective("neighbors")
        elder = npc("elder", look="npc.elder", at=place("villageArea"), owner=player("neighbors"), speaker="elderNeighbor")
        reveal(place("villageArea"), seconds=40)
    say("nelia", de="Was meint Ihr, reicht das für einen Neuanfang?",
                 en="What do you think? Is that enough to start over?")
    say("orrin", de="Mädchen, wisst Ihr überhaupt, was Ihr da gefunden habt?",
                 en="My dear, do you have any idea what you’ve found?")
    say("nelia", de="Gold, hoffe ich.",
                 en="Gold, I hope.")
    say("orrin", de="Eine der fünf Zacken der Königskrone! Dafür würde Euch Malvor eine ganze Stadt kaufen.",
                 en="It’s one of the five shards of the royal crown! Malvor would give you a whole town for that.")
    say("nelia", de="Malvor wird von mir überhaupt nichts bekommen.",
                 en="Malvor won’t get a thing from me.")
    say("nelia", de="Ihr könnt runterkommen! Der Weg ist frei!",
                 en="Come on down! It’s safe!")
    spawn_serfs(HUMAN, 3)
    say("villager", de="Und, Nelia? Hast du ein Dach für uns gefunden?",
                    en="Well, Nelia? Did you find us a roof to sleep under?")
    say("nelia", de="Das müssen wir selber bauen. Helft ihr mir, die Balken aus den Trümmern zu holen?",
                 en="We’ll have to build one. Will you help me get those beams out of the rubble?")
    show_objective("wood")


@on_objective("wood", "done")
def beams(id, status):
    show_objective("center")
    say("nelia", de="Mein Vater ist mit den anderen Holzfällern im Norden. Wisst ihr, wohin sie ihn gebracht haben?",
                 en="My father’s in the north with the other woodcutters. Do you know where they took him?")
    say("villager", de="Bis Beaucroix waren wir zusammen. Von da sind die Holzfäller mit den Fuhrleuten weiter.",
                     en="We travelled together as far as Beaucroix. The woodcutters went on with the carters.")
    say("orrin", de="Ich kenne die Fuhrleute vom Markt in Beaucroix. Sobald das Dorf steht, gehen wir zusammen hin.",
                 en="I know the carters from Beaucroix market. Once the village is rebuilt, we’ll go together.")
    say("villager", de="Und wenn die Eintreiber kommen, während ihr weg seid? Die bringen uns zurück in den Steinbruch.",
                    en="What if the collectors come while you’re away? They’ll take us back to the quarry.")
    say("nelia", de="Wir gehen erst, wenn ihr hier sicher seid. Versprochen.",
                 en="We won’t leave until you’re safe here. I promise.")


@on_objective("center", "done")
def centre(id, status):
    show_objective("homes")


@on_objective("homes", "done")
def homes(id, status):
    show_objective("farms")


@on_objective("farms", "done")
def farms(id, status):
    show_objective("workers")
    collectors_come()


@on_event("payday")
def payday(income, wages):
    global paid
    if paid or count("worker") < 1:
        return
    paid = True
    message(de="Zahltag! Von den Steuern der Arbeiter kannst du in der Burg neue Leibeigene anwerben.",
            en="Payday! Use the workers’ taxes to hire more serfs at the castle.")


# Announce the demand BEFORE the attack. The lie buys time, not an alliance.
def collectors_come():
    global collectors, challenged
    if challenged:
        return
    challenged = True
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


@on_start
def deadline():
    # The fugitives have to be in Lindgrund before the collectors can demand them.
    wait_until(lambda: time() >= 1500 and objective_status("wood") == "done")
    collectors_come()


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
