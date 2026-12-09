# Knock Knock

The smallest complete Maniac Machines game: a test fixture (`tools/test
knock-knock`) and the reference example for
[docs/stash/making-games.md](../../../../docs/stash/making-games.md).

A night street, a lit house, a street lamp casting its light, and a door. Pick a verb under the
room (Walk to, Look at, Use) and click something; the sentence line above the
verbs shows what the click will do. Use the door to knock; the rest is a joke
that goes wrong in the friendliest way.

| File | Contents |
|---|---|
| `story.py` | The game: the verbs, the hero and the host, the room, the lamp and the door, and what happens when you use them (`maniac.stash.story`). |
| `hero.scost` | The hero's costume: standing, walking and talking. |
| `assets.py` | Draws the background, the street lamp's z-plane, the light cone, the open door, the cursor and the hero's frames; adds the lit colours the light needs to the palette; describes the street as a scene (its areas, points, walkboxes and light, which the story names) and renders the text charset (Press Start 2P, outlined). |
| `playtest.txt` | The walkthrough, with assertions on dialogue, object state, verbs and the sentence line, and on what is drawn: the walk cycle, the lamp hiding the hero, the light and its colours, text. |

```sh
tools/maniac start tests/stash/fixtures/knock-knock --window --realtime   # play it yourself
tools/test knock-knock                                          # build and replay the walkthrough
```

All art is drawn by `assets.py`; nothing is copied from other games.
