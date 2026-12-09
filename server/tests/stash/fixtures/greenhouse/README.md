# Greenhouse

A test fixture (`tools/test greenhouse`) for a story's puzzle working across
rooms and saves: the classic verb grid with an inventory, an item carried
from the start, one lying in a room and ones given by actions, two-object
verbs (Use the key with the cabinet, Give the gloves to the gardener), a
dialogue graph with lines said once and lines offered on a condition, two
rooms joined by exits, conditions, and a game action written in ScummC.
Saves made along the way bring the puzzle back as it was, in this session
and in a new one (`check.py`).

What one feature does on its own is tested in its own fixture (`scrolling`,
`voices`, `scaling`, `cycles`, `transitions`, `music`); see
[tests/README.md](../../../README.md).

The gardener is on a tea break; the roses need water. Ask for the cabinet
key, bring back the gloves and water the roses.

| File | Contents |
|---|---|
| `story.py` | The whole game (`maniac.stash.story`). |
| `assets.py` | Flat-shaded scenes for the shed and the garden (areas, points, walkboxes), the inventory icons, the two actors' costumes, the cursor and the charset. |
| `playtest.txt` | The walkthrough, checking the inventory, the sentence line, the dialogue lines on offer, object states, flags, counters, the end, and two saves. |
| `check.py` | Loads the playtest's first save in a new session. |

```sh
tools/maniac describe tests/stash/fixtures/greenhouse                   # the story at a glance
tools/maniac start tests/stash/fixtures/greenhouse --window --realtime  # play it
```
