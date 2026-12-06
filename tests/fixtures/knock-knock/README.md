# Knock Knock

The smallest complete Maniac Machines game: a test fixture (`tools/test
knock-knock`) and the reference example for
[docs/making-games.md](../../../docs/making-games.md).

A night street, a lit house and a door. Click the door to knock; the rest is a
joke that goes wrong in the friendliest way. Clicking anywhere else walks.

| File | Contents |
|---|---|
| `knockknock.scc` | The room, the door, and the game's input, sentence and cutscene scripts. |
| `hero.scost` | The hero's costume: standing, walking and talking. |
| `assets.py` | Draws the background, the street lamp's z-plane, the open door, the cursor and the hero's frames, writes the walkboxes (which put the hero behind or in front of the lamp) and renders the text charset (Press Start 2P, outlined). |
| `playtest.txt` | The walkthrough, with assertions on dialogue, object state and the ending. |

```sh
tools/maniac start tests/fixtures/knock-knock --window --realtime   # play it yourself
tools/test knock-knock                                          # build and replay the walkthrough
```

All art is drawn by `assets.py`; nothing is copied from other games.
