# Knock Knock

The smallest complete Maniac Machines game: a test fixture (`tools/test
knock-knock`) and the reference example for
[docs/making-games.md](../../../docs/making-games.md).

A night street, a lit house, a street lamp casting its light, and a door. Pick a verb under the
room (Walk to, Look at, Use) and click something; the sentence line above the
verbs shows what the click will do. Use the door to knock; the rest is a joke
that goes wrong in the friendliest way.

| File | Contents |
|---|---|
| `knockknock.scc` | The room, the lamp and the door, the verbs and sentence line, and the game's input, sentence and cutscene scripts. |
| `hero.scost` | The hero's costume: standing, walking and talking. |
| `assets.py` | Draws the background, the street lamp's z-plane, the light cone, the open door, the cursor and the hero's frames; adds the lit colours the light needs to the palette; writes the light's costume (one picture, worn by a translucent actor that relights what is under it) and `scene.sch`, the positions and numbers the script needs; writes the walkboxes (which put the hero behind or in front of the lamp) and renders the text charset (Press Start 2P, outlined). |
| `playtest.txt` | The walkthrough, with assertions on dialogue, object state, verbs and the sentence line, and on what is drawn: the walk cycle, the lamp hiding the hero, the light and its colours, text. |

```sh
tools/maniac start tests/fixtures/knock-knock --window --realtime   # play it yourself
tools/test knock-knock                                          # build and replay the walkthrough
```

All art is drawn by `assets.py`; nothing is copied from other games.
