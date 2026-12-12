// SPDX-License-Identifier: GPL-3.0-or-later
// The interface every game the engine builds runs on (maniac.scc): what it
// and a game share. A game's own header, game.sch, includes this first,
// then defines the constants the interface reads (each with its default in
// maniac/engine/build/interface.py) and declares the game's own verbs,
// actors, variables and rooms (see docs/engine.md, The interface).

// Actors are numbered 1..LIB_ACTORS; objects come after them.
#define LIB_ACTORS 16

// What a click does: play (sentences), pick a dialogue line, or nothing
// once the game is over.
#define MODE_PLAY     0
#define MODE_DIALOGUE 1
#define MODE_OVER     2

// The verbs the interface owns. The game declares its action verbs as
// 2..LAST_ACTION (WalkTo, number 1, is always an action verb), and the
// hidden verbs whose names are prepositions ("with", "to") from PREP_VERBS.
verb WalkTo @ 1;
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
#define PREP_VERBS    72

// The sentence being built: its verb, its object (or the one under the
// pointer while none is picked), the second object of a two-object
// sentence ("Use key with door"), and the hidden verb naming the
// preposition between them (0 while there is no second object to pick).
int sntcVerb, sntcObjA, sntcObjB, sntcPrep;
int hoverObj;       // what is under the pointer: object, actor or item
int rightShown;     // the verb shown highlighted: what a right click on hoverObj does (0: none)
int invOffset;      // the first inventory item shown, counting from 0
int libMode;        // MODE_*
int libResult;      // what a hook (HOOK_NEEDS_TARGET, ...) answers
int numChoices;     // the dialogue lines offered so far, shown or not
int choiceOffset;   // the first offered line shown, counting from 0 (scrolling)
int chosenLine;     // the id of the line picked, 0 while waiting
int* choiceIds;     // the id of each dialogue line offered
bit theEnd;         // the game is over
int fadeR, fadeG, fadeB;  // the screen's brightness by channel, 255 full (Lib::fade)
// The player is on their way out of the room shown. Leaving for a room that
// comes in with a screen effect needs the old room on screen for one more
// frame: set this, call userPutOff() and breakScript(), then startRoom (the
// interface turns input on again on entering the room; see
// tests/engine/fixtures/transitions).
bit leavingRoom;
int cutStep;        // the action a cutscene is at: where a skip (Esc) takes over (game code)

room Lib {
    script hook(int which, int scr);
    script start();
    script showInterface(int show);
    script defaultInterface();
    script showSentence();
    script resetSentence();
    script refreshInventory(int obj);
    script beginDialogue();
    script offer(int id);
    script showChoices();
    script hideChoices();
    script endDialogue();
    script endGame();
    script cameraOn(int act);
    script panTo(int x, int speed);
    script follow(int act, int speed);
    script cameraAt(int x);
    script besideActor(int act, int target);
    script fade(int r, int g, int b, int frames);
    // The engine's hooks, and helpers: not for games to call.
    script inputHandler(int area, int cmd, int btn);
    script sentenceHandler(int vrb, int objA, int objB);
    script cutsceneStart(int type);
    script cutsceneEnd(int type);
    script watchPointer();
    script clickObject(int obj);
    script rightClick(int obj);
    script showRightVerb(int obj);
    script prepOf(int vrb);
    script rightVerb(int obj);
    script applyFade();
    script enterRoom();
}

// The hooks: scripts of the game's own that the interface calls, each
// given with Lib::hook(HOOK_..., Room::script) before Lib::start(). A hook
// the game doesn't give does its default.
// (): create the game's verbs, and place the interface's own (the sentence
// line, the inventory slots, the dialogue lines) where the game wants them.
// It runs after the interface has made its own, Walk to with no button and
// the lines below the room view (Lib::defaultInterface). Default: nothing
// more.
#define HOOK_SETUP_INTERFACE 0
// (vrb): libResult = the hidden preposition verb of vrb. Default 0: no verb
// takes a second object.
#define HOOK_PREP_OF 1
// (vrb, obj): libResult = 1 when vrb on the item obj waits for a second
// object. Default 1.
#define HOOK_NEEDS_TARGET 2
// (vrb, act): libResult = 1 when the actor act answers vrb. Default 0.
#define HOOK_ACTOR_HANDLES 3
// (vrb, act, objB): the actor's answer. Default nothing.
#define HOOK_ACTOR_VERB 4
// (vrb, objA, objB): what the player says when nothing handles a sentence.
// Default nothing.
#define HOOK_DEFAULT_REPLY 5
// (obj): libResult = the verb a right click on obj uses. Default WalkTo.
#define HOOK_RIGHT_VERB 6
#define NUM_HOOKS 7
int* hooks;         // the script given for each hook, 0 for the default

// The room holding the objects the player can carry: game.sch defines
// ITEMS_ROOM as Items, or as 0 in a game without items.
