# III.M „Lindgrund steht wieder“ (Meisterstück der Reihe III): ein ganzes Dorf per Programm.
# Aufbau-Mission: Ausführen startet nichts neu (scenario.json "reset": false), die Unterziele gelten nebeneinander.

npc("elder", look="serf", at=place("elderSeat"))


@on_start
def intro():
    camera.jump_to(place("square"))
    say("elder", de="Die ersten Familien sind zurück. Wir brauchen zwei Häuser, zwei Höfe und ein Dorfzentrum.",
                 en="The first families are back. We need two houses, two farms and a village centre.")
    objective("center", lambda: (count("villageCenter"), 1),
              de="Baue das Dorfzentrum auf den alten Grundmauern wieder auf",
              en="Rebuild the village centre on the old foundations")
    objective("homes", lambda: (count("residence"), 2),
              de="Baue 2 Wohnhäuser",
              en="Build 2 residences")
    objective("farms", lambda: (count("farm"), 2),
              de="Baue 2 Bauernhöfe",
              en="Build 2 farms")
    say("elder", de="Wenn das Holz und der Lehm knapp werden, schick die Leibeigenen zu den Haufen neben der Burg.",
                 en="If you run low on wood and clay, send the serfs to the piles near the castle.")
    wait_until(lambda: count("villageCenter") >= 1 and count("residence") >= 2 and count("farm") >= 2)
    say("elder", de="Lindgrund steht wieder. Das hätte ich nicht mehr zu sehen geglaubt.",
                 en="Lindgrund stands again. I never thought I would see that.")
    say("orrin", de="Morgen ist Markt in Beaucroix. Soll ich dich mitnehmen?",
                 en="It’s market day in Beaucroix tomorrow. Shall I take you along?")
    say("nelia", de="Ja, bitte. Vielleicht weiß dort jemand, wo mein Vater ist.",
                 en="Yes, please. Someone there might know where my father is.")
    victory()
