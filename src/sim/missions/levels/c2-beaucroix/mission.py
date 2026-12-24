# Flow: farms, a market (a storehouse upgraded) and the first trade. The trade brings Malvor's herald – and with him
# the robbers' shard: buy it through Orrin (cheaper once the merchant has his clay) or storm the camp. Until then the
# gang raids the camp. The herald also carries a letter: Malvor's voice for the first time – he has Nelia's father.
# The epilogue follows the way taken (ending("stormed")); remember() keeps clay and purchase for the finale.

base = (home.x, home.y)  # where the raids march to
traded = False           # first trade at the market
offered_at = None        # time of the herald's offer (seconds)
shard = False            # the second shard is ours
clay_delivered = False   # Orrin's clay debt is paid
merchant = None          # the merchant at the market of Beaucroix (after the herald)


# ---------- Objectives (in the order of the objectives panel) ----------

objective("farms", lambda: (count("farm"), 3),
          de="Sichere Nahrung: Baue 3 Bauernhöfe",
          en="Secure food: build 3 farms")
hint("farms", ui=["build-farm", "quick-all"], ui_until=lambda: count("farm", placed=True) >= 3)
objective("market", lambda: (count("storehouse", level=1), 1),
          de="Errichte einen Marktplatz (baue ein Lager und baue es aus)",
          en="Set up a marketplace (build a storehouse and upgrade it)")
hint("market", ui=["build-storehouse", "quick-all"], ui_until=lambda: count("storehouse", placed=True) >= 1)
objective("trade", lambda: traded,
          de="Tausche Waren am Markt",
          en="Trade goods at the market")
# Pointer at the newly unlocked barracks for a while (the way with swords), ring at the camp
objective("shard", lambda: shard, hidden=True,
          de="Hol die zweite Zacke: über Orrin freikaufen oder das Räuberlager stürmen",
          en="Get the second shard: buy it through Orrin or storm the robbers’ camp")
hint("shard", area="robbers", ui=["build-barracks", "quick-all"],
     ui_until=lambda: count("barracks", placed=True) >= 1 or time() >= offered_at + 90)
objective("clay", lambda: clay_delivered, primary=False, hidden=True,
          de="Optional: Liefere dem Kaufmann den Lehm, den Orrin verkauft hat",
          en="Optional: Deliver the clay Orrin sold to the merchant")


@on_start
def arrival():
    say("orrin", de="Beaucroix! Hier riecht sogar der Schnee nach Geld. Wir brauchen einen eigenen Markt, Nelia.",
                 en="Beaucroix! Even the snow smells of money here. We need a market of our own, Nelia.")
    say("nelia", de="Riecht eher nach Fisch. Wen frag ich hier nach einem Holzfäller?",
                 en="Smells more like fish. Who do I ask about a woodcutter?")
    say("orrin", de="Keinen. Du stellst einen Stand hin und wartest, bis sie reden. Erst ein Lager, das bauen wir dann zum Marktplatz aus.",
                 en="Nobody. You put up a stall and wait until they talk. A storehouse first, then we upgrade it to a marketplace.")
    say("nelia", de="Und drei Höfe. Hungrig hör ich schlecht.",
                 en="And three farms. I don’t listen well when I’m hungry.")


# The storehouse stands: the market is its upgrade – said once, when it is needed
storehouse_said = False


@on_building_done("storehouse")
def storehouse_built(building):
    global storehouse_said
    if storehouse_said or count("storehouse", level=1) >= 1:
        return
    storehouse_said = True
    say("orrin", de="Das Lager steht. Wähl es aus und bau es zum Marktplatz aus – der Ausbau läuft von selbst.",
                 en="The storehouse stands. Select it and upgrade it to a market – the upgrade runs on its own.")


# The market stands: Orrin says in one sentence how trading works (explain when it is needed)
@on_objective("market", "done")
def market_built(id, status):
    if not traded:
        say("orrin", de="Der Marktplatz steht! Wähl ihn aus und tausch, was wir übrig haben – Lehm und Stein gegen Taler.",
                     en="The market stands! Select it and trade what we have to spare – clay and stone for thalers.")


# ---------- Milestone: the first trade. Only now does Malvor's herald come – and with him the robbers' shard ----------

@on_event("trade")
def first_trade(give, take, amount):
    global traded, offered_at, merchant
    if traded:
        return
    traded = True
    offered_at = time()
    unlock("barracks")
    show_objective("shard")
    # whoever stormed the camp before the first trade already has the shard: nothing left to buy
    if not shard:
        offer("buyShard", {"gold": 1200}, group="shard",
              de="Zacke freikaufen (Orrin verhandelt mit den Räubern)",
              en="Buy the shard free (Orrin bargains with the robbers)")
    reveal(place("robbers"), seconds=30)
    if "townArea" in places():
        merchant = npc("merchant", look="worker", at=place("townArea"), speaker="merchant", owner=player("beaucroix"))
    say("orrin", de="Taler! Hör dir das an. Da kommt kein Vogel mit.",
                 en="Thalers! Listen to that. No bird comes close.")
    say("herald", de="Hört, Leute von Beaucroix! Statthalter Malvor zahlt tausend Taler für jedes Stück der alten Krone! Und dann hab ich hier noch einen Brief. An eine … Prinzessin?",
                  en="Hear, people of Beaucroix! Governor Malvor pays a thousand thalers for every piece of the old crown! And then I’ve got a letter here. For a … princess?")
    say("nelia", de="Das bin … Gib her.",
                 en="That’s … Give it here.")
    # The letter: Malvor's own voice, long before he is seen
    say("malvor", de="An Nelia aus Lindgrund. Dein Vater isst zweimal am Tag und hackt vier Klafter in der Woche. Bring mir, was er unter dem Baum hatte, dann hackt er wieder zu Hause. Hochachtungsvoll, Malvor, Statthalter.",
                  en="To Nelia of Lindgrund. Your father eats twice a day and cuts four cords a week. Bring me what he kept under the tree, and he may go back to cutting at home. Yours faithfully, Malvor, Governor.")
    say("nelia", de="Vier Klafter? Bei uns hat er zwei geschafft und dann drei Tage vom Rücken geredet.",
                 en="Four cords? At home he managed two and then talked about his back for three days.")
    if not shard:
        say("orrin", de="Die Räuber im Flusswald haben auch so eine Zacke. Ich kann sie freikaufen, das kostet. Oder du baust eine Kaserne und holst sie mit Schwertern.",
                     en="The robbers in the river woods have a shard too. I can buy it, that’ll cost us. Or you build a barracks and fetch it with swords.")
    # The merchant now stands at the market of Beaucroix: the player learns why he waves
    if merchant is not None:
        reveal(place("townArea"), seconds=40)
        say("orrin", de="Und der Kaufmann da drüben winkt. Nicht hinsehen! … Zu spät. Ich geh besser mal rüber, ich schulde ihm eine Kleinigkeit.",
                     en="And that merchant over there is waving. Don’t look! … Too late. I’d better go over, I owe him a trifle.",
                     look=place("townArea"))


# ---------- The merchant: Orrin sold him clay he never had ----------

@on_talk("merchant")
def merchant_talk(visitor):
    if visitor.name != "orrin":
        say("merchant", de="Ich warte auf Orrin. Er schuldet mir etwas.",
                        en="I’m waiting for Orrin. He owes me something.")
        return
    merchant.stop_talking()
    # With the shard already in the bag the clay buys nothing any more
    if shard:
        say("merchant", de="Orrin! Achthundert Lehm, bezahlt vor einem Monat. Ich stehe hier und sehe keinen.",
                        en="Orrin! Eight hundred clay, paid a month ago. I’m standing here and I don’t see any.")
        say("orrin", de="Der ist unterwegs!",
                     en="It’s on its way!")
        return
    show_objective("clay")
    offer("clay", {"clay": 800},
          de="Den versprochenen Lehm an den Kaufmann liefern",
          en="Deliver the promised clay to the merchant")
    say("merchant", de="Orrin! Achthundert Lehm, bezahlt vor einem Monat. Ich stehe hier und sehe keinen.",
                    en="Orrin! Eight hundred clay, paid a month ago. I’m standing here and I don’t see any.")
    say("orrin", de="Der ist unterwegs!",
                 en="It’s on its way!")
    say("merchant", de="Komisch. Mit dem Korn warst du damals auf den Tag pünktlich.",
                    en="Funny. With the grain you were on time to the day.")
    say("nelia", de="Mit was für Korn?",
                 en="What grain?")
    say("orrin", de="Achthundert Lehm, Nelia! Wir liefern, er redet mit den Räubern, und die Zacke wird billiger. Schönes Geschäft, oder?",
                 en="Eight hundred clay, Nelia! We deliver, he talks to the robbers, and the shard gets cheaper. Lovely deal, isn’t it?")


@on_event("tribute", id="clay")
def clay_paid(id):
    global clay_delivered
    clay_delivered = True
    remember("clay")
    withdraw("buyShard")
    offer("buyShardCheap", {"gold": 800}, group="shard",
          de="Zacke freikaufen – mit Rabatt des Kaufmanns",
          en="Buy the shard free – with the merchant’s discount")
    say("merchant", de="Achthundert. Und trocken! Das merk ich mir. Gut, ich rede mit den Räubern.",
                    en="Eight hundred. And dry! I’ll remember that. All right, I’ll talk to the robbers.")
    say("orrin", de="Ehrlichkeit ist mein zweiter Vorname. Gleich nach Gewinn.",
                 en="Honesty is my middle name. Right after profit.")


# ---------- The second shard: bought or stormed ----------

def got_shard():
    """The shard is ours: the open offers for it go."""
    global shard
    shard = True
    for offer_id in ["buyShard", "buyShardCheap", "clay"]:
        withdraw(offer_id)


def colleagues():
    say("orrin", de="Ich bin Händler.",
                 en="I’m a merchant.")
    say("bandit", de="Sag ich doch.",
                  en="That’s what I said.")


@on_event("tribute", id="buyShard")
def bought(id):
    got_shard()
    remember("bought")
    say("bandit", de="Nach Hagenfurt verkaufen? Die hängen erst und zahlen dann. Hier, Kollege, nimm das Blech.",
                  en="Sell it to Hagenfurt? They hang you first and pay you later. Here, colleague, take the tin.")
    colleagues()


@on_event("tribute", id="buyShardCheap")
def bought_cheap(id):
    got_shard()
    remember("bought")
    say("bandit", de="Der Kaufmann legt ein gutes Wort für dich ein? Bei dem hab ich Schulden. Hier, Kollege, nimm das Blech.",
                  en="The merchant put in a word for you? I owe that man money. Here, colleague, take the tin.")
    colleagues()


@on_start
def stormed():
    wait_until(lambda: len(robber_guards) > 0 and alive(robber_guards) == 0)
    # bought first, then beaten up all the same: they will not come to the finale either
    if shard:
        return
    ending("stormed")
    got_shard()
    say("bandit", de="Schon gut, schon gut! Nehmt das Ding! Mir sind daran zwei Finger abgefroren.",
                  en="All right, all right! Take the thing! It froze two of my fingers off.")
    say("nelia", de="Warum habt ihr es nicht Malvor verkauft?",
                 en="Why didn’t you sell it to Malvor?")
    say("bandit", de="Der hängt erst und zahlt dann.",
                  en="He hangs you first and pays you later.")


# Armed with Malvor's money the gang raids the camp as long as it has the shard – first five minutes after the herald
@on_start
def raids():
    wait_until(lambda: offered_at is not None)
    for i in range(3):
        wait_until(lambda: time() >= offered_at + 300 * (i + 1))
        if shard:
            return
        wave = spawn(BANDITS, "sword1", place("robbers"), count=2, soldiers=3)
        attack(wave, base)
        say("bandit", de="Holt euch, was die Prinzessin hortet!",
                      en="Grab what the princess is hoarding!")


# ---------- Small talk when nobody has spoken for a while ----------

@on_start
def small_talk():
    wait_until(lambda: quiet() >= 200)
    say("nelia", de="Der Fischhändler sagt, jede Woche fahren Schlitten nach Norden. Voll mit Holz.",
                 en="The fishmonger says sledges go north every week. Loaded with wood.")
    say("orrin", de="In den Norden? Da steht doch nur Holz.",
                 en="Up north? There’s nothing but wood up there.")
    say("nelia", de="Eben.",
                 en="Exactly.")
    wait_until(lambda: quiet() >= 200)
    say("orrin", de="Der Fischhändler hat gefragt, ob du wirklich die Prinzessin bist.",
                 en="The fishmonger asked if you’re really the princess.")
    say("nelia", de="Und was hast du gesagt?",
                 en="And what did you say?")
    say("orrin", de="Zehn Prozent Rabatt.",
                 en="Ten per cent off.")
    wait_until(lambda: quiet() >= 200)
    say("nelia", de="Warum gibst du eigentlich keinem hier die rechte Hand?",
                 en="Why won’t you shake hands with anyone here?")
    say("orrin", de="Weil da noch ein Ring dran ist.",
                 en="There’s still a ring on mine.")
