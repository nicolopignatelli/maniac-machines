# Greenhouse

A test fixture (`tools/test greenhouse`) for what a story offers beyond
[Knock Knock](../knock-knock): the classic verb grid with an inventory, an
item carried from the start, one lying in a room and ones given by actions,
two-object verbs (Use the key with the cabinet, Give the gloves to the
gardener), a dialogue graph with lines said once and lines offered on a
condition, two rooms joined by exits, a game action written in ScummC, and
voices: both actors speak aloud, their mouths moving with the voice.

The gardener is on a tea break; the roses need water. Ask for the cabinet
key, bring back the gloves and water the roses.

| File | Contents |
|---|---|
| `story.py` | The whole game (`maniac.story`). |
| `assets.py` | Flat-shaded scenes for the shed and the garden (areas, points, walkboxes), the inventory icons, the two actors' costumes (standing and talking), the cursor, the charset, the music, and a recording of the gardener's "Here." (two hummed syllables). |
| `playtest.txt` | The walkthrough, checking the inventory, the sentence line, the dialogue lines on offer, object states, flags, the voices and the gardener's mouth, and the end. |

```sh
tools/maniac describe tests/fixtures/greenhouse                   # the story at a glance
tools/maniac voices tests/fixtures/greenhouse                     # its lines, and how each is voiced
tools/maniac start tests/fixtures/greenhouse --window --realtime  # play it
```
