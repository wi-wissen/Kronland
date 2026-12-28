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
          de="Kaufe die zweite Zacke unter „Angebote“ oder baue eine Kaserne und stürme das Räuberlager.",
          en="Buy the second shard under Offers or build barracks and storm the bandit camp.")
hint("shard", area="robbers", ui=["build-barracks", "quick-all"],
     ui_until=lambda: count("barracks", placed=True) >= 1 or time() >= offered_at + 90)
objective("clay", lambda: clay_delivered, primary=False, hidden=True,
          de="Optional: Liefere dem Kaufmann den Lehm, den Orrin verkauft hat",
          en="Optional: Deliver the clay Orrin sold to the merchant")


@on_start
def arrival():
    say("nelia", de="Siehst du einen von den Fuhrleuten, die du kennst?",
                 en="Can you see any of those carters you know?")
    say("orrin", de="Noch nicht. Aber wenn wir hier Holz und Lehm anbieten, kommen sie von selbst.",
                 en="Not yet. But put timber and clay up for sale here and they’ll come to us.")


# The storehouse stands: the market is its upgrade – said once, when it is needed
storehouse_said = False


@on_building_done("storehouse")
def storehouse_built(building):
    global storehouse_said
    if storehouse_said or count("storehouse", level=1) >= 1:
        return
    storehouse_said = True
    message(de="Das Lager steht. Wähle es aus und baue es zum Marktplatz aus.",
            en="Your storehouse is ready. Select it and upgrade it to a marketplace.")


# Show trading controls once the player can use them.
@on_objective("market", "done")
def market_built(id, status):
    if not traded:
        message(de="Wähle den Marktplatz und tausche Waren, zum Beispiel Lehm gegen Taler.",
                en="Select the marketplace and trade goods, such as clay for thalers.")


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
    # The carters are our lead even if the player already has the shard.
    say("nelia", de="Orrin, hast du bei den Fuhrleuten etwas über Vater erfahren?",
                 en="Orrin, did the carters know anything about Father?")
    say("orrin", de="Ja. Am Flusswald haben Malvors Soldaten ihn abgeholt. Der Räuberhauptmann ist ihnen gefolgt.",
                 en="Yes. Malvor’s soldiers took him from the river woods. The bandit captain followed them.")
    if not shard:
        say("nelia", de="Wie kriegen wir ihn zum Reden?",
                     en="How do we get him to talk?")
    if not shard:
        say("orrin", de="Er hat eine Zacke zu verkaufen. Wenn wir ihm zwölfhundert Taler bieten, erzählt er uns bestimmt, was er weiß.",
                     en="He’s got a shard for sale. Offer him twelve hundred thalers and I bet he’ll tell us what he knows.")
    # The optional clay delivery can lower the price until the shard changes hands.
    if merchant is not None and not shard:
        reveal(place("townArea"), seconds=40)
        say("orrin", de="Vielleicht geht’s auch günstiger. Der Kaufmann da drüben kennt ihn gut.",
                     en="We might get a better price. That merchant over there knows him well.", look=place("townArea"))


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
    say("merchant", de="Orrin, vor einem Monat hab ich dich bezahlt. Wo bleibt mein Lehm?",
                    en="Orrin, I paid you a month ago. Where’s my clay?")
    if shard:
        return
    say("orrin", de="Wenn ich dir heute die achthundert liefere, handelst du uns dann den Preis für die Zacke runter?",
                 en="If I bring you all eight hundred today, will you talk the captain down on the shard?")
    if shard:
        return
    say("merchant", de="Abgemacht. Und diesmal sei so pünktlich wie damals mit dem Korn für Malvor.",
                    en="Done. And be as prompt as you were with that grain for Malvor.")
    if shard:
        return
    show_objective("clay")
    offer("clay", {"clay": 800}, group="shard",
          de="Den versprochenen Lehm an den Kaufmann liefern",
          en="Deliver the promised clay to the merchant")


@on_event("tribute", id="clay")
def clay_paid(id):
    global clay_delivered
    if shard:  # the guards surrendered in the same tick, before the merchant accepted the delivery
        give(HUMAN, clay=800)
        return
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
    if not clay_delivered and objective_status("clay") == "active":
        fail("clay")
    for offer_id in ["buyShard", "buyShardCheap", "clay"]:
        withdraw(offer_id)


@on_event("tribute", id="buyShard")
def bought(id):
    if shard:  # the last guard fell on the tick of the purchase
        give(HUMAN, gold=1200)
        return
    got_shard()
    remember("bought")
    say("bandit", de="Zwölfhundert, wie vereinbart. Hier ist die Zacke.",
                  en="Twelve hundred, as agreed. Here’s the shard.")


@on_event("tribute", id="buyShardCheap")
def bought_cheap(id):
    if shard:  # the last guard fell on the tick of the purchase
        give(HUMAN, gold=800)
        return
    got_shard()
    remember("bought")
    say("bandit", de="Dem Kaufmann schuld ich noch einen Gefallen. Für achthundert gehört die Zacke euch.",
                  en="I owe the merchant a favour. Eight hundred and the shard’s yours.")


@on_start
def stormed():
    wait_until(lambda: len(robber_guards) > 0 and not [g for g in robber_guards if g.alive and g.owner != HUMAN])
    ending("stormed")
    # Paying for the shard does not buy their loyalty if we then take the camp.
    if shard:
        remember("stormedAfterPurchase")
        return
    got_shard()
    say("bandit", de="Hört auf! Ihr könnt die Zacke haben!",
                  en="Stop! Take the shard!")
    say("nelia", de="Warum habt ihr sie nicht längst Malvor verkauft?",
                 en="Why didn’t you sell it to Malvor?")
    say("bandit", de="Der hängt erst und zahlt dann.",
                  en="He hangs you first and pays you later.")


# The gang raids the camp five minutes after the herald if the shard is still for sale.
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
