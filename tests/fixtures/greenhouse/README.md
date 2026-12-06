# Greenhouse

A test fixture (`tools/test greenhouse`) for what a story offers beyond
[Knock Knock](../knock-knock): the classic verb grid with an inventory, an
item carried from the start, one lying in a room and ones given by actions,
two-object verbs (Use the key with the cabinet, Give the gloves to the
gardener), a dialogue graph with lines said once and lines offered on a
condition, two rooms joined by exits, and a game action written in ScummC.

The gardener is on a tea break; the roses need water. Ask for the cabinet
key, bring back the gloves and water the roses.

| File | Contents |
|---|---|
| `story.py` | The whole game (`maniac.story`). |
| `assets.py` | Flat-shaded scenes for the shed and the garden (areas, points, walkboxes), the inventory icons, the two actors' costumes, the cursor and the charset. |
| `playtest.txt` | The walkthrough, checking the inventory, the sentence line, the dialogue lines on offer, object states, flags and the end. |

```sh
tools/maniac describe tests/fixtures/greenhouse                   # the story at a glance
tools/maniac start tests/fixtures/greenhouse --window --realtime  # play it
```
