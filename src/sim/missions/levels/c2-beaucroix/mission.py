# Flow: farms, a market (a storehouse upgraded) and the first trade. The trade brings Malvor's herald – and with him
# the robbers' shard: buy it through Orrin (cheaper once the merchant has his clay) or storm the camp. Until then the
# gang raids the camp. The herald also carries a letter: he reads out Malvor’s offer to release the woodcutter.
# The epilogue follows the way taken (ending("stormed")); remember() keeps clay and purchase for the finale.

base = (home.x, home.y)  # where the raids march to
traded = False           # first trade at the market
offered_at = None        # time of the herald's offer (seconds)
shard = False            # the second shard is ours
handed_over = False      # the captain has finished speaking, not just the payment tick
captain = None           # appears for the handover
camp_taken = False       # after surrender, a witness stays at the camp in the captain's place
trail_known = False      # only the testimony names Hagenfurt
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
objective("shard", lambda: trail_known, hidden=True,
          de="Kaufe die zweite Zacke unter „Angebote“ oder baue eine Kaserne und stürme das Räuberlager.",
          en="Buy the second shard under Offers or build barracks and storm the bandit camp.")
hint("shard", area="robbers", ui=["build-barracks", "quick-all"],
     ui_until=lambda: count("barracks", placed=True) >= 1 or time() >= offered_at + 90)
objective("clay", lambda: clay_delivered, primary=False, hidden=True,
          de="Optional: Liefere dem Kaufmann den Lehm, den Orrin verkauft hat",
          en="Optional: Deliver the clay Orrin sold to the merchant")


@on_start
def arrival():
    say("nelia", de="Siehst du die Fuhrleute irgendwo?",
                 en="Can you see the carters anywhere?")
    say("orrin", de="Noch nicht. Bieten wir Holz und Lehm an. Dann kommen sie zu uns.",
                 en="Not yet. Let’s offer wood and clay. They’ll come to us.")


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
    global traded, offered_at, merchant, trail_known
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
    square = find_open(home, min_r=4, max_r=8, reachable_from=home) or home
    herald = npc("herald", look="worker", at=square, speaker="herald")
    say("herald", de="Der Statthalter zahlt tausend Taler für jede Kronenzacke! Wer von euch ist Nelia aus Lindgrund?",
                  en="The governor will pay a thousand thalers for each shard of the crown! Which of you is Nelia of Lindgrund?", look=home)
    say("nelia", de="Ich.",
                 en="I am.")
    say("herald", de="Ein Brief für Euch.",
                  en="A letter for you.")
    say("herald", de="Nelia aus Lindgrund. Meine Eintreiber berichten, du gibst dich als Edrians Tochter aus. Dein Vater steht auf meiner Liste der Holzfäller aus Lindgrund. Gib meinem Boten die Zacke, und ich lasse ihn heimkehren.",
                  en="Nelia of Lindgrund. My collectors tell me you’re passing yourself off as Edrian’s daughter. Your father is on my list of woodcutters from Lindgrund. Give my messenger the shard and I’ll let him come home.")
    say("nelia", de="Bringt mir erst meinen Vater. Dann reden wir über die Zacke.",
                 en="Bring me my father first. Then we’ll talk about the shard.")
    remove(herald)
    say("orrin", de="Ich habe mit den Fuhrleuten gesprochen. Sie erinnern sich an die Holzfäller. Am Flusswald haben Soldaten sie übernommen.",
                 en="I spoke to the carters. They remember the woodcutters. Soldiers took charge of them at the river woods.")
    say("nelia", de="Wohin?",
                 en="Where did they go?")
    say("orrin", de="Das weiß der Räuberhauptmann vielleicht. Er ist ihnen gefolgt.",
                 en="The bandit captain might know. He followed them.")
    if not shard:
        say("orrin", de="Und er bietet eine Kronenzacke für zwölfhundert Taler an.",
                     en="And he’s asking twelve hundred thalers for a shard of the crown.")
    if not shard:
        say("nelia", de="Dann müssen wir mit ihm reden. Wenn wir seine Zacke bekommen, könnten wir damit Vater freikaufen und unsere behalten.",
                     en="Then we need to talk to him. If we get his shard, we could use it to ransom Father and keep ours.")
    # The optional clay delivery can lower the price until the shard changes hands.
    if merchant is not None and not shard:
        reveal(place("townArea"), seconds=40)
        say("orrin", de="Der Kaufmann dort kennt den Hauptmann. Vielleicht handelt er uns den Preis herunter.",
                     en="That merchant knows the captain. Maybe he can talk him down.", look=place("townArea"))

    # The camp may have fallen before the first trade, or the player may have paid during the letter.
    # Both the carters' report and the handover must precede the question about the woodcutters.
    wait_until(lambda: handed_over)
    if camp_taken:
        remove(captain)
        npc("witness", look="worker", at=place("robbers"), speaker="robber")
        say("nelia", de="Euer Hauptmann ist den Soldaten am Flusswald gefolgt. Wisst Ihr, wohin sie die Holzfäller gebracht haben?",
                     en="Your captain followed the soldiers at the river woods. Do you know where they took the woodcutters?")
        say("robber", de="Nach Hagenfurt. Dort steht hinter der Schlucht ein altes Werk. Wir haben die Brennholzwagen bis dorthin verfolgt.",
                      en="To Hagenfurt. There’s an old works beyond the gorge. We followed the firewood carts all the way there.", look=place("robbers"))
        say("nelia", de="Dann müssen wir nach Hagenfurt.",
                     en="Then we have to go to Hagenfurt.")
    else:
        say("nelia", de="Ihr seid den Soldaten am Flusswald gefolgt. Wohin haben sie die Holzfäller gebracht?",
                     en="You followed the soldiers at the river woods. Where did they take the woodcutters?")
        say("bandit", de="Nach Hagenfurt. Hinter der Schlucht steht ein altes Werk. Dorthin bringen sie Wagen voller Brennholz.",
                      en="To Hagenfurt. There’s an old works beyond the gorge. They take cartloads of firewood there.")
        say("nelia", de="Dann müssen wir nach Hagenfurt.",
                     en="Then we have to go to Hagenfurt.")
        remove(captain)
    trail_known = True


# ---------- The merchant: Orrin owes him a delivery of clay ----------

@on_talk("merchant")
def merchant_talk(visitor):
    if visitor.name != "orrin":
        say("merchant", de="Ich warte auf Orrin. Er schuldet mir etwas.",
                        en="I’m waiting for Orrin. He owes me something.")
        return
    merchant.stop_talking()
    # With the shard already in the bag the clay buys nothing any more
    if shard:
        say("merchant", de="Orrin! Achthundert Lehm. Vor einem Monat bezahlt!",
                        en="Orrin! Eight hundred clay. Paid for a month ago!")
        say("orrin", de="Ich habe dich nicht vergessen. Wirklich nicht.",
                     en="I haven’t forgotten you. I really haven’t.")
        return
    say("merchant", de="Orrin! Wo bleibt mein Lehm?",
                    en="Orrin! Where’s my clay?")
    if shard:
        return
    say("orrin", de="Wenn ich dir heute die achthundert liefere, handelst du uns einen besseren Preis für die Zacke aus?",
                 en="If I bring you all eight hundred today, will you get us a better price for the shard?")
    if shard:
        return
    say("merchant", de="Abgemacht. Aber diesmal lieferst du wirklich.",
                    en="Agreed. But this time you’d better deliver.")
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
    say("merchant", de="Endlich! Der Hauptmann gibt euch die Zacke für achthundert Taler.",
                    en="At last! The captain will let you have the shard for eight hundred thalers.")


# ---------- The second shard: bought or stormed ----------

def got_shard():
    """The shard is ours: the open offers for it go. After a sale the captain comes to Nelia, after a fight he is at his camp."""
    global shard, captain
    lead = hero_of(HUMAN, "nelia") or home
    spot = place("robbers") if camp_taken else find_open(lead, min_r=2, max_r=5) or home
    captain = npc("captain", look="soldier.sword.leader", at=spot, speaker="bandit")
    shard = True
    if not clay_delivered and objective_status("clay") == "active":
        fail("clay")
    for offer_id in ["buyShard", "buyShardCheap", "clay"]:
        withdraw(offer_id)


@on_event("tribute", id="buyShard")
def bought(id):
    global handed_over
    if shard:  # the last guard fell on the tick of the purchase
        give(HUMAN, gold=1200)
        return
    got_shard()
    remember("bought")
    say("bandit", de="Zwölfhundert. Hier ist die Zacke.",
                  en="Twelve hundred. Here’s the shard.")
    handed_over = True


@on_event("tribute", id="buyShardCheap")
def bought_cheap(id):
    global handed_over
    if shard:  # the last guard fell on the tick of the purchase
        give(HUMAN, gold=800)
        return
    got_shard()
    remember("bought")
    say("bandit", de="Dem Kaufmann schulde ich einen Gefallen. Achthundert, dann gehört sie euch.",
                  en="I owe the merchant a favour. Eight hundred and it’s yours.")
    handed_over = True


@on_start
def stormed():
    global handed_over, camp_taken
    wait_until(lambda: len(robber_guards) > 0 and not [g for g in robber_guards if g.alive and g.owner != HUMAN])
    camp_taken = True
    ending("stormed")
    # Paying for the shard does not buy their loyalty if we then take the camp.
    if shard:
        remember("stormedAfterPurchase")
        return
    got_shard()
    say("bandit", de="Genug! Nehmt die Zacke!",
                  en="Enough! Take the shard!")
    say("nelia", de="Warum habt Ihr sie nicht Malvor verkauft?",
                 en="Why haven’t you sold it to Malvor?")
    say("bandit", de="Der hängt erst und zahlt dann.",
                  en="He hangs you first and pays you later.")
    handed_over = True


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
                      en="Take what the princess is hoarding!")
