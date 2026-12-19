// SPDX-License-Identifier: GPL-3.0-or-later
// The interface every game the engine builds runs on (maniac.scc): what it
// and a game share. A game's own header, game.sch, includes this first,
// then the header of its presentation (default.sch, the engine's own, or the
// game's), then defines the constants the interface reads (each with its
// default in maniac/engine/build/interface.py) and declares the game's own
// verbs, actors, variables and rooms (see docs/engine.md, The interface).
//
// The interface is in two parts. The machinery (room Lib, maniac.scc) turns
// clicks into sentences and runs them, keeps track of what is under the
// pointer, of the player's items and of the lines a dialogue offers; it is
// the same in every game. The presentation (room Ui) shows all of that: the
// verbs, the sentence, the items, the lines; the machinery calls it at the
// moments listed below. The engine has one, default.scc; a game can bring its
// own room Ui instead.

// Actors are numbered 1..LIB_ACTORS; objects come after them.
#define LIB_ACTORS 16

// What a click does: play (sentences), pick a dialogue line, or nothing
// once the game is over.
#define MODE_PLAY     0
#define MODE_DIALOGUE 1
#define MODE_OVER     2

// The verbs the machinery owns. The game declares its action verbs as
// 2..LAST_ACTION (WalkTo, number 1, is always an action verb), and the
// hidden verbs whose names are prepositions ("with", "to") from PREP_VERBS.
// The presentation's own verbs (a sentence line, item slots, dialogue lines
// and arrows) are numbered between them, from UI_VERBS.
verb WalkTo @ 1;
#define UI_VERBS      40
#define PREP_VERBS    72
// The most lines a dialogue node may offer at once, shown or not.
#define MAX_OFFERED   32

// The sentence being built: its verb, its object (or the one under the
// pointer while none is picked), the second object of a two-object
// sentence ("Use key with door"), and the hidden verb naming the
// preposition between them (0 while there is no second object to pick).
int sntcVerb, sntcObjA, sntcObjB, sntcPrep;
int hoverObj;       // what is under the pointer: object, actor or item
int proposedVerb;   // the verb a right click on hoverObj would use (0: none, or none shown)
int pointedVerb;    // the verb under the pointer, as a click finds it (0: none)
int libMode;        // MODE_*
int libResult;      // what a hook (HOOK_NEEDS_TARGET, ...) or the presentation answers
int numChoices;     // the dialogue lines offered so far, shown or not
int chosenLine;     // the id of the line picked, 0 while waiting, -1 to offer the lines again
int* choiceIds;     // the id of each dialogue line offered, in the order offered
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
    // For the presentation: the player picked the `index`th line offered
    // (counting from 0), or the lines are to be offered again (scrolled).
    script choose(int index);
    script reoffer();
    // The engine's hooks, and helpers: not for games to call.
    script inputHandler(int area, int cmd, int btn);
    script sentenceHandler(int vrb, int objA, int objB);
    script cutsceneStart(int type);
    script cutsceneEnd(int type);
    script watchPointer();
    script clickObject(int obj);
    script rightClick(int obj);
    script propose(int obj);
    script prepOf(int vrb);
    script rightVerb(int obj);
    script applyFade();
    script enterRoom();
}

// The presentation: what the machinery calls, and when. Each script shows
// what changed; those that answer leave their answer in libResult.
room Ui {
    // At start, before the game's HOOK_SETUP_INTERFACE: make its own verbs.
    script setup();
    // The play interface (verbs, sentence, items) comes (1) or goes (0): a
    // dialogue begins or ends, the game is over.
    script show(int on);
    // The sentence changed (sntcVerb, sntcObjA, sntcPrep, sntcObjB), or what
    // is under the pointer did.
    script sentence();
    // The verb a right click would use changed: proposedVerb, 0 for none.
    script proposed(int vrb);
    // The verb under the pointer changed: pointedVerb, 0 for none.
    script pointed(int vrb);
    // The player's items changed (`obj` the item, when the engine says).
    script inventory(int obj);
    // libResult = the item at the screen point x, y, if the presentation
    // shows one there; 0 otherwise.
    script at(int x, int y);
    // A click on a verb that isn't an action verb (`btn` 1 left, 2 right):
    // libResult = the item it stands for, 0 when it is none (the
    // presentation does what its own controls do: scroll, pick a line).
    script click(int vrb, int btn);
    // The `index`th line offered (counting from 0) is about to be named:
    // make current the verb that shows it (one never shown, if it doesn't).
    script offer(int index);
    // The lines offered are to be shown (1), or put away (0).
    script choices(int on);
    // A cutscene starts (1) or ends (0).
    script scene(int on);
}

// The hooks: scripts of the game's own that the interface calls, each
// given with Lib::hook(HOOK_..., Room::script) before Lib::start(). A hook
// the game doesn't give does its default.
// (): create the game's verbs, and place the presentation's where the game
// wants them. It runs after Ui::setup. Default: nothing more.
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
