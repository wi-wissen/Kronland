---
title: A village made of formulas, scenes instead of sentences, maps to build yourself
date: 2026-12-24T18:00:00+01:00
teaser: Buildings, trees and rocks are now written as code from a description, all 46 figures have new bodies under their old faces, dialogues are recorded as whole conversations, and everyone can build their own maps. How to model with distance functions, where to cut a conversation and how an editor knows whether a map can be played.
---

## What this is about {#what}

This is the biggest rebuild since [“Our own art instead of KayKit”](blog/own-art/). Almost everything you see and hear in the
game is new:

- **All buildings** are rebuilt, each with its own roof, its own colour and one landmark.
- **Trees, bushes, rocks and resource piles** come from code; water and meadow are painted anew.
- **All 46 figures** are renewed, from the farmer to governor Malvor. Every trade now has a tool of its own.
- **The campaign** is rewritten and recorded in German and English as whole conversations.
- **A map editor** is in the start menu, and you can play free games on your own maps.

![Mission 4 “Eisenhain” before: as it was after the article “Our own art instead of KayKit”.](blog/built-in-code/c4-before.webp)

![The same place now.](blog/built-in-code/c4-now.webp)

## Buildings from a text {#buildings}

Until now an image model painted a building and a second model turned the picture into 3D. Now there is no picture any more. It
starts with a description in words, and an AI agent turns it into a program that builds the house: posts, beams, courses of
stone, roof tiles, every part with its measurements.

Above all, the description says how to recognise the building. In a settlement game you see houses steeply from above and
small, on a phone hardly a centimetre wide. So every building has its own **signature** that no other one may use: the
smithy has a black slate roof and an open fire, the university a green copper dome, the farm golden thatch and a windmill,
the bank a white stone cube with a golden dome. The upgrade levels follow a rule too: each one is bigger and richer than the
one before, and the first stays visible in the next.

![The showcase from above: every building has its own roof and its own outline.](blog/built-in-code/showcase.webp)

A program as a model has practical advantages. If a post is too thin, you change a number. Flags, windmill sails and bells
are separate parts from the start, so the game can move them. And every building comes with a small file of **work places**:
position, direction, movement. That is why the smith now really stands at the anvil instead of vanishing into the house.

![The smith at his place. The game puts fire, smoke and sparks at the spots named in the building's file.](blog/built-in-code/smithy.webp)

## Shapes made of distances {#sdf}

For soft, grown shapes such as the deer and hares at the edge of the forest or the body of the new smith, boxes and cylinders
are too angular. Another way to describe solids helps here: the
[signed distance function](https://en.wikipedia.org/wiki/Signed_distance_function). It answers just one question for every
point in space: how far is it to the surface? Outside the number is positive, inside negative, on the surface zero.

For a ball this is a single line: distance to the centre minus the radius. The real gain comes when you combine shapes. The
**minimum** of two distances is the union of both solids, with a sharp crease between them. If you round the minimum off
where both distances are nearly equal, the solids grow softly into each other:

```python scripts/asset-gen/sculpt/sdf.py
def ball(p, c, r): return np.sqrt(((p - np.asarray(c, F)) ** 2).sum(-1)) - r

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)          # sharp crease
    h = np.maximum(k - np.abs(a - b), 0) / k    # 1 in the middle of the blend, 0 far from it
    return np.minimum(a, b) - h * h * k * F(0.25)
```

`k` says how wide the blend is. A deer is a handful of ellipsoids and cones that melt together with a suitable `k`. The
program then samples space on a fine grid, puts triangles where the distance is zero
([marching cubes](https://en.wikipedia.org/wiki/Marching_cubes)), reduces their number and paints the surface.

![Left the minimum, right the smoothed minimum of two circles. The lines connect points at the same distance.](blog/built-in-code/smin-en.svg)

## New bodies, old faces {#figures}

The faces of the existing figures were to stay, their bodies were not: joints sat beside the limbs, tools had grown into the
hand, sleeves tore open. So figures are **moulded**, the way you take a plaster cast. A new, closed surface is laid over
today's shape, and the colour is transferred point by point. Underneath goes a skeleton that has been measured again.

Weapons and tools are rigid parts of their own, attached to the hand. The game can show them one by one: the farmer digs with
the hoe and then carries a sheaf, the mason strikes with mallet and chisel and carries a block, the scholar writes with a
quill, the trader weighs his goods, and the priest brings candles to the chapel. The carpenter's hammer and the bundle of wood now belong to the
serfs alone. The fighters' spears, bows, swords and shields are parts of their own as well.

![The village at work in front, behind it soldiers, Taran, Malvor and a bandit: 15 of the 46 figures.](blog/built-in-code/figures.webp)

A script is the first to check whether a movement is right: how far does a joint bend, does a foot slide that should stand,
does the edge point forward during the stroke? Only then does somebody look at the pictures.

## Doors and paths {#doors}

Workers used to enter a building from any side. Now each has its door, in the simulation as well: whoever works, eats or
sleeps goes in through it. Together with the [footpaths](blog/footpaths/) this produces something nobody has to paint: a path
appears by itself in front of busy doors, and the back of the house stays green.

## A conversation in one piece {#dialogue}

Until now every sentence of the dialogues was voiced on its own (see
[“Voices, music and introduction mission”](blog/voices-music/)). Each sounded fine by itself, but nobody answered anybody. Now
dialogues are made **scene by scene**: the speech model Eleven v4 gets the whole conversation with all speakers at once and
speaks it in one go. A dry answer audibly reacts to the question before it.

Every line comes with a short direction:

```js scripts/asset-gen/dialogue/c5.mjs
['orrin', 'Kann der auch lachen?', 'low, curious'],   // Can he laugh, that one?
['taran', 'Ja.', 'flat'],                             // Yes.
['orrin', 'Und wann?', 'curious'],                    // And when?
['taran', 'Dienstags.', 'deadpan'],                   // Tuesdays.
```

### Where to cut

The game still needs one file per line, because dialogues can be clicked through. So the recording has to be divided exactly
between two speakers. The model reports times for that, but they lie up to a second beside the real change. Simply cutting
there would hit words.

The script therefore first looks for all places where it is really quiet. Then it has to assign one of these pauses to every
change of speaker, in the right order and none of them twice. “Always take the nearest pause” is not enough: with a short
“Yes.” two changes lie close together, and both would choose the same pause. What we want is the **best assignment overall**.
It gets penalty points for every change:

- the further the pause is from the reported time,
- the shorter it is, because there is usually more air between two speakers than within a sentence,
- the more the deviation differs from that of the change before. The reported times drift off evenly, a sudden jump is
  suspicious.

![Four lines, four pauses: the reported times (dashed) miss the silence. The assignment with the fewest penalty points cuts correctly and leaves the pause within a sentence alone.](blog/built-in-code/cuts-en.svg)

Trying every possibility takes far too long for long scenes. But it is enough to remember the best way to each pause and to
compute the next step from that. This is [dynamic programming](https://en.wikipedia.org/wiki/Dynamic_programming) again, the
same idea as comparing word sequences in the earlier article. Finally a speech recogniser writes down what it hears, and the
result is compared with the text.

## Maps of your own {#editor}

The map editor in the start menu uses the same rules as the game. If you try to put a house on a slope, you get the same
answer as in the game. There are brushes for rivers, ridges and ramps, areas can be copied, and one half of the map can be
mirrored onto the other to keep it fair.

![The map editor: tools on the left, overview map and properties on the right. “Check” reports what could make a game fail.](blog/built-in-code/editor.webp)

You cannot tell from looking at a map whether it can be *played*. The **Check** button examines it:

- Does every start have enough building land and trees?
- Can you get from every start to every other one, and to every deposit?
- Are the resources spread roughly evenly?
- Is something standing in front of a door?

The question of the way is answered by a [breadth-first search](https://en.wikipedia.org/wiki/Breadth-first_search): from the
start, all neighbouring tiles are visited, then their neighbours and so on, until nothing new turns up. Whatever has not been
visited by then cannot be reached. If the only way leads over a bridge site, the check mentions it. The computer opponent can
handle that: it builds the bridge first.

## Try it yourself {#tips}

- First describe how to recognise something from a distance, and only then the details.
- A model as a program pays off as soon as you change it more than once: adjusting a number is faster than generating anew.
- A smoothed minimum turns simple solids into soft shapes, and three lines are enough for it.
- Record conversations as a whole and cut only where it is really quiet.
- If many small decisions depend on each other, look for the best overall solution instead of the next best step each time.
- Let an editor use the same rules as the game, then the two always agree.
