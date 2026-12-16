# Choosing verbs

What designers of point-and-click adventures, and one scholar of the genre,
say about a game's verbs: how many there are and why the sets shrank, what
each kind of interface gains and loses, verbs that overlap or that nobody
needs, verbs kept for jokes, two-object sentences, the replies to actions
that do nothing, verbs that belong to one character or arrive during play,
and how verbs shape puzzles. In our words, with where each point comes from.
Each source says whether it was read in full or through a fetch that
summarised the page; a summarised page may have lost detail, so its points
are kept narrow. Where the sources disagree, the last section says so; the
section before it says what they leave out.

## Ron Gilbert and the Thimbleweed Park team, Thimbleweed Park blog (2015–2017)

Gilbert, "[UI in Action](https://blog.thimbleweedpark.com/ui_in_action.html)"
(February 2015), "[Switching And Inventory](https://blog.thimbleweedpark.com/switching_and_inventory.html)"
(March 2015), "[Thimbleweed Park Podcast #3](https://blog.thimbleweedpark.com/podcast3.html)"
(April 2015), "[State Of The Game](https://blog.thimbleweedpark.com/stateofthegame1.html)"
(May 2015), "[Thimbleweed Park Podcast #24](https://blog.thimbleweedpark.com/podcast24.html)"
(October 2015), "[Thimbleweed Park Gameplay](https://blog.thimbleweedpark.com/thimblenickel.html)"
(October 2015), "[I'm Just Going to Write](https://blog.thimbleweedpark.com/freewriting.html)"
(December 2015), "[State Of The Game #3](https://blog.thimbleweedpark.com/stateofthegame3.html)"
(May 2016), "[The Wrench Puzzle](https://blog.thimbleweedpark.com/wrench_puzzle.html)"
(June 2016, with David Fox's reply), "[UI Changes](https://blog.thimbleweedpark.com/ui_changes.html)"
(August 2016), "[London](https://blog.thimbleweedpark.com/london_event.html)"
(February 2017), "[Options](https://blog.thimbleweedpark.com/options_options.html)"
(March 2017), "[Patch Notes](https://blog.thimbleweedpark.com/patch_notes.html)"
(April 2017), "[Whiteboards](https://blog.thimbleweedpark.com/whiteboards.html)"
(April 2017); most points come from the authors' replies in the comments.
Primary. The posts read in full; the team's replies found by searching every
post's comments for verbs and read in full.

* Thimbleweed Park uses Monkey Island's nine verbs and interface, already a
  simplification of Maniac Mansion's. Maniac Mansion's was a clumsy first
  pass: the player had to pick a verb just to learn what a thing was, and
  double-click to carry out a sentence. Monkey Island (or perhaps Indiana
  Jones and the Last Crusade) brought naming whatever the cursor passes over
  and a sentence line that fills itself in.
* LucasArts changed the interface with every game, because Maniac Mansion
  was painful to play. Gilbert's test for any change to Thimbleweed Park's:
  would they have made it to SCUMM after Monkey Island 2.
* On cutting verbs: there is always a case for removing any one of them, and
  that slope ends at a single Use verb, which is where adventures went in
  the mid-1990s. He kept them because the game was meant as a classic and
  because he likes verbs, and believes adventures lost something with them,
  without being sure what; finding out was part of the experiment.
* Maniac Mansion was not a text adventure with verbs bolted on: it had its
  own kind of play to go with its interface. The games that dropped verbs
  for one Use verb kept the old play, which felt wrong and made them less
  intuitive. A modern game without verbs would need different play and
  interaction altogether.
* In defence of showing every verb: with the verbs and the inventory always
  on screen, the player's options stay in view. Playtesters found it
  confusing for about ten minutes and then natural; for people who rarely
  play games a verb coin is just as confusing. The verbs' handicap is how
  they look, like a modern film shot in black and white.
* After release he was unsure he would use the nine verbs again, and had
  ideas for joining the best of them with the good parts of a verb coin.
* Right-click carries out an object's default verb, as in Monkey Island; a
  door opens or closes that way unless it is part of a puzzle. Fox: the
  right verb is highlighted for obvious cases such as a door, but not where
  it would give a puzzle away, to spare tedium while still making the player
  think.
* Walk To is shown, with the object's name, only when the cursor is over an
  object, because clicking walks to that object and that can have
  consequences (a door). The sentence was moved onto the cursor to keep the
  eye there; playtesters didn't notice the change.
* Talk To normally walks the character up to the other first; a trigger in
  the room can force a conversation where the story needs one.
* As a rule only Talk To works on non-player characters, on purpose and as
  far back as Monkey Island. If every verb worked on them, players would
  spend a long time trying to use, open or push people, and each reaction
  would have to be written as the person responding, which is a great deal
  of new dialogue.
  Limiting choice focuses players, for the same reason a designer shouldn't
  make clickable an object with no puzzle or story value. He thinks Look At
  should have been allowed on them.
* A character who will never accept anything doesn't show as a target for
  Give at all. A default line there made players keep trying; any reply in
  the game, a message or dialogue, makes people think there is a puzzle to
  solve, while nothing happening at all makes them stop.
* Late polish included making every verb that makes sense on an object
  answer with something better than the generic failure line.
* Giving can be stopped at three places: the giver, the receiver or the
  object. Something nobody would ever hand over is refused in the object's
  code; characters who refuse to give anything are refused in theirs. When
  nothing intercepts it, the object passes without comment.
* Each object has its own script for each verb it answers (looking at a
  stack of flyers, picking one up); the rest get the generic failure line.
* Keys for verbs: a grid laid out like the screen, or each verb's first
  letter. First letters clash (Push, Pull, Pick up) and break in
  translation; Lucasfilm's old manuals show both were used.
* A verb interface suits joysticks and touch screens well; the early
  Lucasfilm games were played with joystick or keyboard.

## Ron Gilbert, Thimbleweed Park forums (2017–2020)

His posts in "[Ideas to help TWP improve its visibility](https://forums.thimbleweedpark.com/t/ideas-to-help-twp-improve-its-visibility/541)"
(May 2017), "[Can verbs be removed?](https://forums.thimbleweedpark.com/t/can-verbs-be-removed/556)"
(May and June 2017), "[Question about the UI and the engine](https://forums.thimbleweedpark.com/t/question-about-the-ui-and-the-engine/659)"
(May 2017), "[The Death of Adventure Games](https://forums.thimbleweedpark.com/t/the-death-of-adventure-games/275)"
(June 2017), "[Should adventure games have inbuilt hint systems?](https://forums.thimbleweedpark.com/t/should-adventure-games-have-inbuilt-hint-systems/828)"
(July 2017), "[Favorite adventure game interface style](https://forums.thimbleweedpark.com/t/favorite-adventure-game-interface-style/317)"
(July 2017), "[A kid's review of Thimbleweed Park](https://forums.thimbleweedpark.com/t/a-kids-review-of-thimbleweed-park/1216)"
(July 2017), "[TWP: is there something wrong with the German verb interface?](https://forums.thimbleweedpark.com/t/twp-is-there-something-wrong-with-the-german-verb-interface/1424)"
(August 2017), "[A slight user interface inconsistency](https://forums.thimbleweedpark.com/t/a-slight-user-interface-inconsistency/2263)"
(January 2018), "[How many verbs are perfect?](https://forums.thimbleweedpark.com/t/how-many-verbs-are-perfect/2383)"
(February 2018), "[The new interface in Delores](https://forums.thimbleweedpark.com/t/the-new-interface-in-delores/4265)"
(May 2020), "[VERB_OK (flip) or how to do context sensitive verb translation](https://forums.thimbleweedpark.com/t/verb-ok-flip-or-how-to-do-context-sensitive-verb-translation/4460)"
(September 2020). Primary. His posts read in full; the rest of each thread
only where needed to know what he was answering.

* The nine verbs are Monkey Island's, which he holds was the best refinement
  of the verb interface; he chose them for nostalgia, since a Use-only
  interface wouldn't have caught the era's charm, and most of what a
  designer settles is what feels right. He would not do it again.
* Reducing the verbs to Use, with Look and Pick Up, works, but it needs a
  different game from one with nine verbs or a parser: its puzzles are about
  which object to act on, not how to act on it. The failure is letting Use
  stand in for all nine verbs, as the first verbless games did; designers
  have since got better at it.
* Every point-and-click since about 1995 has turned every verb into Use.
  Interface tweaks won't fix that; the answer is to rethink from the ground
  up, puzzles included. Opening a dialogue to choose whom to give something
  to gives the puzzle away, and players complained where Thimbleweed Park
  did it. His next adventure would have no verbs.
* Where two verbs overlap on one object: asked why an object was pushed when
  Pull was chosen, he said push or pull there depends on the side clicked,
  not the best-designed interaction; David on the team struggled with it for
  weeks before they stopped changing it. A door Franklin has zapped opens
  with Open or Push alike, both running the same code.
* The verbs aren't built into the engine: any nine can be set, each with its
  position, key and the function it calls. Franklin, the ghost, has his own
  Zap verb instead of Open.
* Scripts can step in at three points: when the sentence is clicked, when
  the character arrives at the object, and in the object's own verb; each
  character can have its own versions. They mostly stop players from giving
  objects away.
* A verb coin works only if the game is built for it from the start;
  Thimbleweed Park's rooms have no floor, scale or clipping where the verbs
  sit. He calls the verbs the soul of the game.
* In Monkey Island most verbs on characters had no default replies at all,
  with a few exceptions for jokes (a mime); an inventory item could be used
  on things in the world only if it was marked as usable with something.
  Thimbleweed Park has many more default replies and custom lines.
* Two-object sentences: the verb line's English is itself a hack (nobody
  says "give chainsaw to Ray"). Letting the player pick verb, person and
  object in any order makes sentences complex; it is easier when every
  sentence follows one pattern. Had verb interfaces stayed popular, they
  might have grown sentence builders that reorder words naturally.
* Talk To is the default verb on non-player characters but not on the
  playable ones, since talking to them is rarely needed and players kept
  starting conversations by accident. After release a single click was made
  to talk to non-player characters, because playtesters were missing
  conversations.
* Delores's new interface came with thinking about puzzles differently,
  which he did not explore deeply in that game. Its translators found one
  verb word reused across objects (flip a switch, flip toilet paper) could
  not be translated once for all; doing it right, he said, would give each
  object its own wording of each verb.
* What drives new players away is puzzles that seem not to follow logic and
  having to try everything with everything, probably more than the verb
  interface or the look; he doesn't see a fix short of a significant
  redesign.

## Ron Gilbert, Grumpy Gamer (1989–2020)

"[Why Adventure Games Suck](https://grumpygamer.com/why_adventure_games_suck/)"
(written 1989, posted May 2004), "[If I Made Another Monkey Island](https://grumpygamer.com/if_i_made_another_monkeyisland/)"
(April 2013, with a later note), "[Verbs and Adventure Games](https://grumpygamer.com/verbs_verbs_verbs)"
(January 2020). Primary. Read in full.

* 1989: puzzles solved by typing "light this with match" over and over until
  something happens are not hard play; a puzzle reachable only by trial and
  error or luck is a bad one. Solutions need not be obvious but must make
  sense. (In 2004 he wrote that he no longer agreed with all of the
  article.)
* 1989, reward intent: the player shouldn't have to second-guess the game's
  words for a thing; parsers need many synonyms, and a graphic adventure can
  use where the character stands, since a player next to something probably
  means it.
* 2013: in a new Monkey Island he would lose the verbs; he loves them but
  calls them cruft. A note added after Return to Monkey Island was
  announced says many of these views changed and the post is not canon.
* 2020: Thimbleweed Park used the verbs mostly out of nostalgia; it is a
  very functional interface, but it looks dated and a screenshot alone puts
  people off, so he would not use it for a new game.
* 2020: most new games use a Use verb, perhaps with Look and Pick Up; Push
  and Pull become Use, which he would rather call Poke. Puzzles then fall on
  the inventory, and play becomes dragging everything onto everything to
  see what happens; he grants the verb interface didn't prevent that either.

## Jimmy Maher, "A New Force in Games, Part 3: SCUMM" (2015)

[The Digital Antiquarian](https://www.filfre.net/2015/07/a-new-force-in-games-part-3-scumm/).
Secondary, with Ron Gilbert's own words. Read in full.

* Lucasfilm's earlier Labyrinth built commands from two scrolling lists, a
  verb and a noun; once a verb was chosen the noun list kept only nouns that
  made sense with it, so a nonsense sentence couldn't be built.
* Gilbert: parsers only ever understood a small number of verbs, so if
  objects could be clicked, verbs could be clicked too.
* Maniac Mansion: a clickable verb list combined with things in the picture
  or the inventory, and a single line of the screen for messages. The kids
  each had their own personality and abilities, much of the play lay in
  combining them, and the game was meant to be finishable with any
  combination of kids.

## Tim Schafer and Greg Rice, interviewed by Tim Turi (2013)

"[Double Fine Talks Adventure Game Mechanics And Kickstarter](https://www.gameinformer.com/games/broken_age/b/pc/archive/2013/04/27/double-fine-talks-adventure-game-mechanics-and-kickstarter.aspx)",
Game Informer, during Broken Age's development. Primary: their answers. Read
in full.

* Schafer's recollection of the counts: Maniac Mansion had more verbs than
  The Secret of Monkey Island, which dropped a row of them (no Fix, no Turn
  On or Off; in pirate times there is little to switch on); Day of the
  Tentacle about nine; Full Throttle four; Grim Fandango two or three;
  Psychonauts one.
* As early as 1989 the team said that all the other verbs were really Use:
  picking up or pulling a telephone means using it. The extra verbs were
  there to make things seem interesting.
* What odd verbs buy is the joke reply (pick up the couch, and the
  character jokes about its weight); what they cost is writing a line for
  every odd verb on everything (fix the couch: it isn't broken).
* The interface was always being streamlined: words under the picture, then
  icons, then Full Throttle's verbs chosen on screen, then Grim Fandango's
  picking up and examining, then a single interact command; that one command
  takes in the choice Maniac Mansion gave (fix, open or push the phone).
* Streamlining makes the player's intention clearer: with enough cues, the
  game can work out what the player means. He denies it costs moments of
  insight.
* In some ways the inventory becomes the verbs: each item acts as a verb
  ("use knife on").
* Rice: playing Full Throttle with his mother, verbs were what she couldn't
  grasp; he likens guessing the verb to text adventures, where the game was
  guessing the word.

## Tim Schafer, interviewed by Andy Kelly, "Tim Schafer on the making of Full Throttle" (2017)

[PC Gamer](https://www.pcgamer.com/tim-schafer-on-the-making-of-full-throttle/).
Secondary, with Schafer's own words. Read in full.

* Full Throttle replaced the wall of verbs under the picture because the
  artists wanted the whole screen, and because looking down to the verbs and
  back breaks immersion; so the verbs appear at the cursor, where the eye
  already is. The Curse of Monkey Island later did the same with a coin.

## Ron Gilbert and Dave Grossman on Return to Monkey Island (2022)

Interviewed by Holly Green, "[Navigating the seas of change with Return to Monkey Island's Ron Gilbert and Dave Grossman](https://gamedeveloper.com/design/return-to-monkey-island-ron-gilbert-dave-grossman-writing-design)",
Game Developer (September); by Joseph Yaden, "['Return to Monkey Island' devs on the innovations that help shape the sequel](https://inverse.com/gaming/return-to-monkey-island-interview-pax-west-2022)",
Inverse (September). Primary: their answers. Read in full.

* Grossman: for basic exploration they took the verbs away, aiming for
  something neater than The Curse of Monkey Island's coin, partly by making
  clearer what will actually happen. Using inventory items on each other and
  on the world stays the heart of puzzle solving.
* Grossman: instead of an icon for looking, scanning over a thing shows
  Guybrush's thought about it, which became another place for character and
  humour.
* Grossman: building sentences from verbs had many points of failure, most
  attempts not working. (The writer adds that the game now offers to use an
  item where it applies.)
* Gilbert: with a controller, the stick drives Guybrush rather than a
  cursor, which changes the game and makes the player feel in the world.

## Jimmy Maher, "Day of the Tentacle" (2019)

[The Digital Antiquarian](https://www.filfre.net/?p=3960). Secondary, with
words from Dave Grossman and Bob Bates. Read in full.

* Grossman and Schafer watched outsiders play, asked what they had tried
  that didn't work, and wrote responses to those actions; for every puzzle
  they asked how the player was supposed to work it out.
* Bates, as Maher reports him: most of what a player tries in an adventure
  is wrong, so how the game answers those attempts can make it lively or
  leave it a blank wall that says things don't work without saying why;
  Maher adds those answers are a good place for subtle hints.

## Brian Moriarty's Loom, as reported (2015, 2017)

Wes Fenlon, "[Loom postmortem](https://www.pcgamer.com/loom-postmortem-the-history-of-an-underappreciated-gem-25-years-later/)",
PC Gamer (March 2015), on Moriarty's GDC talk; Jimmy Maher, "[Loom, or How Brian Moriarty Proved That Less Is Sometimes More](https://www.filfre.net/2017/02/loom-or-how-brian-moriarty-proved-that-less-is-sometimes-more/)",
The Digital Antiquarian (February 2017). Secondary: the talk itself was not
read. Read in full.

* Fenlon, reporting the talk: Loom has three actions (walking, touching and
  weaving spells), and SCUMM was flexible enough to allow it; puzzles are
  solved with music instead of items; the game was meant to be finishable.
* Maher: Moriarty found the verb menu a carry-over from text adventures and
  wanted an interface without words. Pointing at a thing shows it,
  double-clicking it makes Bobbin deal with it (handle it or talk), and
  drafts, short tunes, are learned during play (one by listening to an
  egg), then played on other things. There is no inventory, so the magic
  system is the only way to solve puzzles.
* Maher's view: some kinds of complex puzzle were lost, and a closer link
  between player, character and world was gained.

## Al Lowe, interviewed (2008, 2015)

"[The NTS Interview: Al Lowe](https://web.archive.org/web/2010/http://noisetosignal.org/2008/10/the-nts-interview-al-lowe.html)",
Noise to Signal (October 2008, archived copy); "[Al Lowe](https://nodontdie.com/al-lowe)",
Don't Die (January 2015). Primary: his answers. Read in full (the second,
the parts on interfaces).

* For The Black Cauldron (1984), asked to make it simple enough not to need
  typing, he put actions on the function keys; in 2008 he names Look, Take,
  Put and Do, four actions that anticipated Sierra's later icons, which also
  had four basic actions plus inventory and controls. In 2015 he says he cut
  the set to the bare minimum, and that the words were the common language
  of adventures.
* When Sierra moved to icons, the first games came out far shorter than
  expected: much of the old challenge had been finding the word the game
  wanted. They needed a longer story, more puzzles and more clues; he says
  Larry 5 can be played through in a couple of hours.
* His aim was easy games, without "guess what to do now": clues and a
  logic, such as hiding sunscreen in a drugstore rather than a treetop.
* Later, in the Larry games, he added a zipper to the verbs, a deliberately
  vague joke.

## David L. Craddock, "Hunting Shadows: The Making of Gabriel Knight, Chapter 2" (2015)

[Episodic Content Magazine](https://episodiccontentmag.com/2015/10/13/gabrielknight_ch2/).
Secondary, with Jane Jensen's own words. Read in full (the parts on the
interface).

* Jensen chose a larger set of actions for Gabriel Knight because of the
  backlash against King's Quest V being so point-and-click; the writer says
  players felt the few actions oversimplified the puzzles.
* She split King's Quest's single Talk into Talk, for banter that colours
  the characters, and Ask, which lists topics for deeper questioning; a
  chime marks new information, which adds topics. A tape recorder replays
  past conversations for stuck players.
* The writer lists Gabriel Knight's actions as walk, look, pick up,
  open/close, ask, talk, operate and move, against King's Quest VI's walk,
  touch, look and talk.

## Clara Fernández-Vara, "The Tribulations of Adventure Games" (2009)

[Doctoral dissertation, Georgia Institute of Technology](https://repository.gatech.edu/entities/publication/88622c9d-6ecc-4ecb-a359-e4487938d1cc).
Primary scholarship on the genre, not a designer's practice. Read through a
search of the full text for its passages on verbs.

* A command is usually a transitive verb and an object; it can take two
  objects ("use wire with outlet") or an object and a character ("give hot
  dog to boy"). Verbs without an object (wait, jump, pray) were dropped by
  graphic adventures.
* A game's verbs are its mechanics; listing them identifies the kind of
  game. Zork recognised 71 actions; King's Quest V a handful of icons.
* The more actions an object accepts, the harder it is to find the right
  one and the more the player errs; the fewer, the poorer, less interesting
  and more obviously artificial the world.
* When the game picks the action from what is clicked (a character means
  talk, a shut door means open), there is no more hunting for the verb, but
  also less exploring and experimenting with the world.
* When insight fails, a puzzle turns into combinatorics: every verb on
  every object, every object with every other. Roberta Williams's early
  advice to try everything accepted that; she argues it removes the
  pleasure of the insight and makes failure part of play. Puzzles that
  need a certain state of things are the most prone to it.
* Choosing the right verb for the right object is a puzzle type of its own,
  common where verbs are many; it disappears when the game chooses the verb.
* A mini-game can briefly add a verb: in Sam & Max Hit the Road's road
  game, jumping becomes the only one.
* Verbs define the player character: Full Throttle gives Ben punch and kick
  but no open, so he kicks doors open; Gabriel Knight's Ask suits a writer
  turned investigator, and his Pick Up on a woman is answered as flirting.
  Several player characters can each have their own verbs, so the game is
  solved by combining them, at some risk of confusing the player.
* Usually only a few verbs work on non-player characters (talk, not open).
  Social actions such as kiss, hug or slap were among the first dropped
  because they can't be reused for puzzles, which leaves graphic adventures
  without ways to build relationships with characters.
* As verbs shrank, so did descriptions, though clicking a thing still gets
  a text reply except in games like Myst.

## Jonathan Blow and Stephen Granade (2011)

Granade, "[What These Adventure Games Need is a Jonathan Blow](https://granades.com/?p=4476)"
(February), quoting Blow's interview with PC Gamer, with Blow's replies in
the comments. Primary for Blow's replies; his interview only as quoted.
Read in full. Much of it concerns text adventures.

* Blow, as quoted: adventure games were never refined as other genres were;
  what really goes through a player's head is not knowing whether to click
  something, whether it is a puzzle, or whether an item is missing; in text
  games, why the parser doesn't understand.
* Blow, in the comments: the fumbling is with the whole way of talking to
  the game (why can't the character fill that can with water); designers can
  patch it only partly and with great effort, which ends up being most of
  the design work.
* Granade: interactive fiction had already been addressing this, by
  highlighting words that can be used and answering a very wide range of
  commands; his own flailing is with puzzles, not the interface, and that is
  a matter of design and playtesting.

## What the sources leave out

* None gives a method for deriving a verb set from a game's premise or its
  characters; there are only examples (Full Throttle's kick, Gabriel
  Knight's Ask, Franklin's Zap, Loom's drafts).
* Verbs learned during play are covered only for Loom, and only through
  reports; Moriarty's own talk was not read. No designer source found says
  how Thimbleweed Park's ghost verbs beyond Zap were chosen.
* Little on what a default reply should say: Gilbert on withholding one,
  Bates through Maher on hints, Schafer on the cost of writing them.
* Two-object sentences get only Gilbert on word order and on stopping a
  give, and Fernández-Vara's examples; none discusses which preposition to
  show (with, on, to) or whether the order of picking matters to players.
* No designer gives figures on how players use verbs.
* Nothing on verbs was found from Dave Gilbert, Kevin Bruner, Noah Falstein
  or Charles Cecil; the Sierra side comes only from interviews with Lowe and
  a history quoting Jensen.

## Where they disagree

* **Whether verbs are worth keeping.** Gilbert in 2015–2017 warns that
  cutting one leads to a single Use, believes something was lost, and calls
  the verbs the soul of Thimbleweed Park; in 2013 and 2017–2020 he calls
  them cruft, dated, chosen for nostalgia and not to be used again.
  Schafer says the other verbs were always really Use and streamlining
  clarifies intent without losing insight; Fernández-Vara says letting the
  game choose the action costs exploration; Grossman dropped them in Return
  to Monkey Island to make outcomes clearer.
* **What a single Use verb does to puzzles.** Gilbert (2020) says it turns
  play into dragging every item onto everything, though verbs didn't stop
  that either; Gilbert (2018) says it works if puzzles are about which
  object rather than how; Schafer sees the inventory becoming the verbs.
* **The verb coin.** Schafer made it to free the screen and keep the eye at
  the cursor; Gilbert calls coin menus stupid and no easier for newcomers,
  then later wants to join their good parts with the verbs.
* **Fewer verbs, easier game?** Lowe found icons made Sierra's games far
  shorter and wanted them easy anyway; Jensen added actions because players
  found King's Quest V too simple; Schafer denies streamlining costs
  insight.
* **Replies to what doesn't work.** Gilbert withholds any reply where a
  default line made players hunt for a puzzle, yet polished real replies
  for every verb that makes sense; Monkey Island had few default replies;
  Bates, through Maher, holds such answers make or break a game and can
  carry hints; Schafer counts writing a line for every odd verb as a pain.
* **Verbs on characters.** Gilbert limits them to Talk To (and wishes for
  Look At) to keep players focused; Fernández-Vara regrets the social verbs
  lost from graphic adventures.
* **Showing the right verb.** Thimbleweed Park highlights the default verb
  only where it doesn't spoil a puzzle, and Gilbert holds a give dialogue
  spoils one; Schafer and Grossman favour the game inferring or showing what
  will happen.
* **Small matters of fact.** Lowe names The Black Cauldron's keys as Look,
  Take, Put and Do in 2008 but recalls the set as use, look, take and
  inventory in 2015.
