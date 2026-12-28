@on_start
def intro():
    camera.fly_to(place("camp"), seconds=3)
    reveal(place("camp"), seconds=20)
    say("kunz", de="Los, Männer! Auf dem Hof gibt’s Vorräte für den ganzen Winter.",
                en="Come on, men! That farm has enough food to last us all winter.")
    camera.fly_to(hq(), seconds=2)
    say("nelia", de="Wir müssen den Hof verteidigen. Bau eine Kaserne und bilde drei Trupps aus.",
                 en="We must defend the farm. Build barracks and train three squads.")
    objective("barracks", lambda: count("barracks") >= 1,
              de="Baue eine Kaserne",
              en="Build a barracks")
    objective("army", lambda: count("troop") >= 3,
              de="Stelle 3 Trupps auf",
              en="Raise 3 troops")
    objective("camp", lambda: len(buildings("banditCamp", BANDITS)) == 0, hidden=True,
              de="Zerstöre das Räuberlager",
              en="Destroy the bandit camp")

waves = 0

@every(150)
def raid():
    global waves
    if waves >= 3:
        return
    waves += 1
    say("kunz", de="Holt euch, was ihr tragen könnt!",
                en="Take everything you can carry!", seconds=4)
    attackers = spawn(BANDITS, "sword1", place("gate"), count=waves + 1, soldiers=3)
    attack(attackers, hq())

@on_objective("army", "done")
def ready(id, status):
    show_objective("camp")
    camera.fly_to(place("camp"), seconds=2)
    say("nelia", de="Die Truppen stehen bereit. Auf zum Lager!",
                 en="The troops are ready. To the camp!")

@on_objective("camp", "done")
def won(id, status):
    say("nelia", de="Kunz ist geflohen. Der Hof ist sicher.",
                 en="Kunz has fled. The farm is safe.")
    victory()

@on_destroyed("headquarters", HUMAN)
def lost(kind, owner):
    defeat("hq")
