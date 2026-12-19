// SPDX-License-Identifier: GPL-3.0-or-later
// The default presentation (default.scc): the engine's own room Ui. A line
// for the sentence, buttons for the game's verbs, a row or grid of item
// slots with arrows, and dialogue lines with arrows, each a verb the game
// places in its HOOK_SETUP_INTERFACE (or left where Ui::setup puts it: under
// the room view). game.sch includes this after maniac.sch when the game uses
// it, and defines the constants it reads (maniac/engine/build/interface.py).

verb SentenceLine @ 40, InvUp @ 41, InvDown @ 42;
// Scrolling the dialogue lines; ChoiceAway is never shown: an offered line
// outside the lines shown is named on it.
verb ChoiceUp @ 43, ChoiceDown @ 44, ChoiceAway @ 45;
verb InvSlot0 @ 48, InvSlot1 @ 49, InvSlot2 @ 50, InvSlot3 @ 51,
     InvSlot4 @ 52, InvSlot5 @ 53, InvSlot6 @ 54, InvSlot7 @ 55,
     InvSlot8 @ 56, InvSlot9 @ 57, InvSlot10 @ 58, InvSlot11 @ 59,
     InvSlot12 @ 60, InvSlot13 @ 61, InvSlot14 @ 62, InvSlot15 @ 63;
verb Choice0 @ 64, Choice1 @ 65, Choice2 @ 66, Choice3 @ 67,
     Choice4 @ 68, Choice5 @ 69, Choice6 @ 70, Choice7 @ 71;
#define MAX_INV_SLOTS 16
#define MAX_CHOICES   8

int rightShown;     // the verb shown highlighted: proposedVerb, when it has a button (0: none)
int invOffset;      // the first inventory item shown, counting from 0
int choiceOffset;   // the first offered line shown, counting from 0 (scrolling)
