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
    say("nelia", de="Orrin, wo sind denn deine Fuhrleute?",
                 en="Orrin, where are those carters of yours?")
    say("orrin", de="Die kommen zum Abladen. Sobald wir ein Lager haben, können wir hier selbst Markt halten.",
                 en="They’ll come to unload. Once we have a storehouse we can open a market of our own.")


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
    say("herald", de="Statthalter Malvor bietet tausend Taler für jede Zacke der Königskrone! Wer von euch ist Nelia aus Lindgrund?",
                  en="Governor Malvor offers a thousand thalers for each shard of the royal crown! Which of you is Nelia of Lindgrund?")
    say("nelia", de="Das bin ich.",
                 en="I am.")
    say("herald", de="Dann ist dieser Brief für Euch.",
                  en="Then this letter is for you.")
    say("malvor", de="Nelia, dein Vater fällt für mich die Bäume im Norden. Gib meinem Boten die Zacke und ich lasse ihn frei.",
                  en="Nelia, your father is cutting timber for me in the north. Give my messenger the shard and I’ll set him free.")
    say("nelia", de="Sagt Malvor, er soll meinen Vater mitbringen. Dann können wir darüber reden.",
                 en="Tell Malvor to bring my father. Then we can talk.")
    if not shard:
        say("orrin", de="Die Fuhrleute sagen, der Räuberhauptmann im Flusswald hat die zweite Zacke. Er will sie verkaufen.",
                     en="The carters say the bandit captain in the river woods has the second shard. He wants to sell it.")
        say("nelia", de="Wir müssen Malvor zuvorkommen. Was verlangt der Hauptmann?",
                     en="We have to get there before Malvor. How much does the captain want?")
        say("orrin", de="Zwölfhundert Taler. Ich kann sie ihnen abkaufen. Für einen Angriff brauchen wir eine Kaserne.",
                     en="Twelve hundred thalers. I can buy it from them. If we attack, we’ll need barracks.")
    # The optional clay delivery can lower the price until the shard changes hands.
    if merchant is not None and not shard:
        reveal(place("townArea"), seconds=40)
        say("orrin", de="Da drüben steht der Kaufmann, dem ich noch Lehm schulde. Der kennt den Räuberhauptmann.",
                     en="Over there’s the merchant I owe a shipment of clay. He knows the bandit captain.", look=place("townArea"))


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
    say("merchant", de="Orrin, vor einem Monat hab ich dich bezahlt. Wo bleibt mein Lehm?",
                    en="Orrin, I paid you a month ago. Where’s my clay?")
    say("orrin", de="Wenn ich dir heute die achthundert liefere, handelst du uns dann den Preis für die Zacke runter?",
                 en="If I bring you all eight hundred today, will you talk the captain down on the shard?")
    say("merchant", de="Abgemacht. Und diesmal sei so pünktlich wie damals mit dem Korn für Malvor.",
                    en="Done. And be as prompt as you were with that grain for Malvor.")


@on_event("tribute", id="clay")
def clay_paid(id):
    global clay_delivered
    clay_delivered = True
    remember("clay")
    withdraw("buyShard")
    offer("buyShardCheap", {"gold": 800}, group="shard",
          de="Zacke freikaufen – mit Rabatt des Kaufmanns",
          en="Buy the shard free – with the merchant’s discount")
    say("merchant", de="Da ist ja mein Lehm! Der Hauptmann gibt euch die Zacke für achthundert Taler.",
                    en="There’s my clay! The captain will let you have the shard for eight hundred thalers.")


# ---------- The second shard: bought or stormed ----------

def got_shard():
    """The shard is ours: the open offers for it go."""
    global shard
    shard = True
    for offer_id in ["buyShard", "buyShardCheap", "clay"]:
        withdraw(offer_id)


@on_event("tribute", id="buyShard")
def bought(id):
    got_shard()
    remember("bought")
    say("bandit", de="Zwölfhundert, wie vereinbart. Hier ist die Zacke.",
                  en="Twelve hundred, as agreed. Here’s the shard.")


@on_event("tribute", id="buyShardCheap")
def bought_cheap(id):
    got_shard()
    remember("bought")
    say("bandit", de="Dem Kaufmann schuld ich noch einen Gefallen. Für achthundert gehört die Zacke euch.",
                  en="I owe the merchant a favour. Eight hundred and the shard’s yours.")


@on_start
def stormed():
    wait_until(lambda: len(robber_guards) > 0 and alive(robber_guards) == 0)
    # bought first, then beaten up all the same: they will not come to the finale either
    if shard:
        return
    ending("stormed")
    got_shard()
    say("bandit", de="Hört auf! Ihr könnt die Zacke haben!",
                  en="Stop! Take the shard!")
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
    if shard:
        return
    say("nelia", de="Der Fischhändler sagt, jede Woche fahren Schlitten nach Norden. Voll mit Holz.",
                 en="The fishmonger says sledges go north every week. Loaded with wood.")
    say("orrin", de="In den Norden? Da steht doch nur Holz.",
                 en="Up north? There’s nothing but wood up there.")
    say("nelia", de="Eben.",
                 en="Exactly.")
