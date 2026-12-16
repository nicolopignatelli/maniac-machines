# Conversations

What designers of point-and-click adventures, a few critics, and the manuals
of the tools that script dialogue say about conversations with characters:
how a conversation is shaped (a hub of lines the player comes back to,
branches, an exit), which choices disappear once said and which stay, which
appear only when the player knows or has something, how a conversation
changes as the story moves on, conversations with more than two people,
conversations that are puzzles, and how players get back what they were
told. In our words, with where each point comes from. Each source says
whether it was read in full, searched for its passages on conversation, or
read from code; no page here was read through a fetch that summarised it.
The tool manuals are read for what they offer, not as advice. The section
before last says what the sources leave out, the last where they disagree;
a summary of the structure and the use cases follows.

## Ron Gilbert, Thimbleweed Park blog (2015, 2017)

"[Dialog Puzzles](https://blog.thimbleweedpark.com/dialog_puzzles.html)"
(June 2015) and "[Dialogs, Hints and more...](https://blog.thimbleweedpark.com/hints_and_dialogs.html)"
(June 2017). Primary. Both posts read in full; his and the team's replies in
the comments read in full (one bears on conversations).

* He calls them dialog puzzles though they are really dialogue trees. Maniac
  Mansion, Zak and Loom had none; at Lucasfilm they began with Last Crusade
  and came into their own with Monkey Island.
* Their shape in the Lucasfilm games: Talk To starts it, the player's
  character usually speaks first, the other answers, and the player gets
  three to five lines to pick from. Each pick leads to more lines; trees
  are a few levels deep and often lead back to a top node. Lines already
  chosen often go away, but not always.
* They were invented to break up long cut-scenes: a couple of minutes of
  information, broken by the odd choice, becomes a pleasure rather than a
  slog.
* A finished tree should make sense in hindsight: printed out, the lines
  taken should read as a real conversation.
* A choice is a line the character says, and saying it moves the
  conversation on; it is not an instruction to the game ("ask about getting
  gas") around which the game builds a conversation. He dislikes the second
  kind: it is dull and throws away the best thing about these trees, telling
  four jokes at once, since the player reads every option and laughs at the
  ones not chosen too. It also builds character.
* Cost: trees multiply a game's dialogue by about ten, before counting
  several playable characters. With five, the lines would end up mostly
  shared, with a few special ones per character, or the trees would be thin.
* In SCUMM every dialogue tree was coded by hand, which was painful; his
  DeathSpank format was too wordy and too much like programming. Inspired
  by Jon Ingold's talk on 80 Days, he wanted plain text he can copy, paste
  and reflow, not a tool where nodes are added by clicking.
* His first sample of the new format: named sections, one of them the main
  list of choices; lines that set or bump state (a flag that the sheriff was
  talked to, a counter of food questions, a hostility count); speaker lines;
  numbered choices, each pointing to a section and some marked once or show
  once; a few choices share one number (the post doesn't explain the
  numbers). One answer comes in four versions, picked by how many times the
  player has asked. Sections end by going back to the main list, on to the
  next section, or out of the conversation, and a second agent breaks into
  the exchange, so three characters talk. There are pauses and animation
  cues.
* In a reply: Kentucky Route Zero's choices felt to him like pressing OK; he
  never felt he was navigating and exploring a conversation.
* 2017: after release, the playable characters can talk to each other. He
  had dropped this during production because his attempts kept turning into
  an overly complex hint system, and calls dropping it a mistake: the talks
  explain why the characters work together, which players hadn't grasped.
  Passing characters also greet each other in one line, revealing no plot.
* The hint system added then is a phone line: the player calls and goes
  down a tree of hints. Because the game knows where the player is, the line
  offers hints that fit and keeps spoilers out; doing it needed new
  variables tracking game state.

## Ron Gilbert, Grumpy Gamer (2013, 2023)

"[If I Made Another Monkey Island](https://grumpygamer.com/if_i_made_another_monkeyisland/)"
(April 2013, with a later note) and "[Loom](https://grumpygamer.com/loom/)"
(April 2023), whose body is a screenshot of a whole dialogue script from
Return to Monkey Island. Primary. Read in full; the script read from the
image.

* 2013: a new Monkey Island would have dialogue puzzles; telling four jokes
  at once and wandering off into the humour of a conversation is a staple
  of the series. (A note added once Return to Monkey Island was announced
  says many of the post's views changed and it is not to be quoted as canon.)
* 2023: every conversation in Return to Monkey Island was written in yack, a
  format made for Thimbleweed Park and very loosely based on Ink; in the
  first two Monkey Islands they were hand-coded in SCUMM. The aim is to free
  the writer from programming to work on the writing and logic of the scene.
* The writer writes plain speaker lines; near the end of production a script
  gives each line a unique number, which ties it to its translation, its
  recorded voice and the actor's scripts. Braced words in a line start an
  animation; bracketed words are acting notes the engine ignores.
* The script shown (talking to Cobb) has named sections: an initial one,
  a start, the main list, sections reached from choices, and a closing one.
  The start calls into the game (the character stops his idle business, the
  camera is set) and jumps straight to a different, short section once the
  game is past its first act: the same character, a different conversation
  later in the story.
* The first meeting and later ones differ through a block that runs only
  once, with an alternative for every other time.
* Choices are numbered and marked once or show once. A choice either plays
  a few lines and returns to the main list or leads to its own section.
  A run of choices all numbered 4 and each once-only repeats the same
  request ever more insistently; the last leads into the payoff (the post
  doesn't explain the numbers).
* An exit choice, numbered 9, gets a reply and goes to the closing section,
  which waits for the character, gives him back his idle business and the
  camera, and leaves.
* Lines can be conditional on game state (whether Guybrush has the mop) and
  the script calls the game for achievements, banners and animations; a
  stretch can be marked as skippable, and there are pauses.

## Ron Gilbert and Tim Schafer on insult sword fighting, via Retro Gamer (2022)

Josh West, "[Monkey Island creators recount the origins of its infamous Insult Sword Fighting](https://www.gamesradar.com/making-of-monkey-island-insult-sword-fighting/)",
GamesRadar (April), reprinting Retro Gamer 212. Secondary, with their own
words. Read in full.

* Gilbert disliked Sierra putting reflex sections into adventures, which he
  holds are about logic. A pirate game needed sword fighting; making it a
  trade of insults turned the fighting into puzzle solving.
* The idea came from watching old pirate films: the fighters spent more time
  insulting each other than fencing.
* Schafer feared players would feel cheated, expecting high, middle and low
  attacks and blocks; he calls going ahead a brave choice.
* The writer's account of play: Guybrush spars with many pirates and learns
  their insults, then faces the Swordmaster, who has a new set of insults,
  and must apply what he learned.

## Jeffrey Matulef, "Analysis: Smooth Talk – The Evolution of Dialog Trees" (2010)

[Gamasutra, now Game Developer](https://www.gamedeveloper.com/game-platforms/analysis-smooth-talk---the-evolution-of-dialog-trees)
(August). Secondary: a critic's view. Read in full.

* In Telltale's Tales of Monkey Island, as in most games of that decade,
  each option branches into a few more, and exhausted branches drop back to
  the menu before, until everything has been said. Nothing is missed and
  nothing needs reloading, but conversations take too long and choosing
  loses its point when every line will be said anyway: it feels like
  clicking through a novel.
* In The Secret of Monkey Island the player often gets one chance at a
  greeting before the other character steers the talk somewhere practical,
  often a hint. Less is covered, but each exchange counts, the player has
  to think before choosing, and the pirates in the first bar take minutes
  rather than half an hour.
* Guybrush's options are limited to things he would say (meeting Elaine he
  can only stammer). What he says changes only what he hears back, never
  the story or the puzzles, so being a jerk costs nothing and is often the
  funniest choice.
* He holds that conversations could flow like that again if designers
  weren't worried about players missing content.

## Jimmy Maher, The Digital Antiquarian (2019, 2024)

"[Day of the Tentacle](https://www.filfre.net/?p=3960)" (2019) and
"[Grim Fandango](https://www.filfre.net/2024/11/grim-fandango)" (November
2024). Secondary. Searched in full for their passages on dialogue and
conversation.

* Day of the Tentacle: since the player can't die or get stuck, any line in
  a conversation can be picked for fun, knowing it can be done over; he
  quotes Charles Ardai that the player is never punished for doing
  something funny.
* Grim Fandango, his view: many puzzles needed only one or two more lines of
  dialogue; the hints that exist are too obscure and given once in passing,
  in conversations that can never be repeated, some in Part One for a puzzle
  in Part Four.

## Steve Purcell on Sam & Max Hit the Road, interviewed (2020)

Ashley Day, "[The making of Sam & Max Hit the Road](https://www.pcgamer.com/the-making-of-sam-max-hit-the-road/)",
PC Gamer (March). Secondary, with Purcell's own words. Searched in full for
its passages on conversation.

* The game dropped the verb list and the dialogue trees. Purcell thinks Mike
  Stemmle first proposed the icon interface, and likes it for a game of
  verbal gags: reading a joke before hearing it kills it.

## David L. Craddock, "Hunting Shadows: The Making of Gabriel Knight, Chapter 2" (2015)

[Episodic Content Magazine](https://episodiccontentmag.com/2015/10/13/gabrielknight_ch2/)
(October). Secondary, with Jane Jensen's own words. Searched in full for its
passages on conversation.

* Jensen split King's Quest's one Talk into Talk, banter that colours the
  characters, and Ask, a list of topics for deeper questioning. A chime
  sounds when a character gives away something new, and that adds topics to
  later questioning. A tape recorder replays past conversations for players
  who are stuck.
* A puzzle at the police station runs through conversation: the player asks
  Detective Mosely to call in the officer guarding a drawing for a photo,
  then slips out to copy the drawing and put it back.
* Stealing the drawing instead angers the officer, who then refuses to talk
  to Gabriel and costs a perfect score. Late on, Gabriel must have both a
  mask and a password he has learned to get into a ceremony, or die; Jensen
  prefers letting players choose wrongly and bear the consequence.

## Telltale's The Walking Dead: Sean Vanaman (2012) and a critic (2015)

"[Afterwords: The Walking Dead](https://www.gameinformer.com/b/features/archive/2012/07/04/afterwords-walking-dead.aspx)",
Game Informer (July 2012), primary: Vanaman's answers; Elise Favis,
"[Why Your Choices Don't Matter In Telltale Games](https://www.gameinformer.com/b/features/archive/2015/02/03/why-your-choices-dont-matter-in-telltale-games.aspx)",
Game Informer (February 2015), secondary: opinion. Both read in full.

* Vanaman: some choices change the story without players realising it.
  Energy bars, first meant as a puzzle element, became something to give
  people: Clementine can say she is hungry, the game remembers what the
  player did, and kindness yields new bits of story. Writing dialogue comes
  easily to him; designing puzzles is the hard part.
* Favis: choices change a line or two and how characters treat the player,
  but not the main plot, and characters don't always remember them later.
  She enjoyed catching a suspect's lies against evidence found in his flat
  and wished it were used more; missing clues didn't change the outcome.

## Dave Gilbert, interviewed by Articy (2019)

"[Interview: Dave Gilbert](https://www.articy.com/en/interview-dave-gilbert/)"
(November). Primary: his answers. Read in full.

* Unavowed lets the player choose companions for each mission, so players
  see different scenes depending on whom they brought; he wanted a game that
  gives something new each time it is played.
* He wrote the companions talking to each other to find out who they are,
  and built backstory from those exchanges.

## Emily Short, "Analysis: Conversation Design in Games" (2009)

[Gamasutra, now Game Developer](https://www.gamedeveloper.com/game-platforms/analysis-conversation-design-in-games)
(May). Primary: a designer's writing on method, drawn from interactive
fiction more than from point-and-click games. Read in full.

* Most discussion mixes up the interface (how options are shown, in full or
  shortened) with the model underneath (which options are available when,
  when a character speaks unprompted); the model matters as much.
* She takes from Brent Ellison two common kinds: branching, and hub and
  spokes, where after each answer the player goes back to a main hub, asks
  again or about something else, or goes into a deeper hub. The hub gives
  freedom to explore but repeats itself and makes the other character seem
  implausibly patient.
* She calls a player line together with its reply a quip. In a tree, quips
  can be conditional (no question about the bride before seeing the
  invitations), and sometimes the player must stay on a thread until making
  a decision. Trees are easy to build, understand and debug, but rigid, and
  seldom flow like real talk.
* Her alternative: quips as separate pieces, each with prerequisites (on the
  conversation so far, the character's mood, the world) and subjects; the
  game offers the available quips related to what was just discussed. A
  tree can still be forced where needed, with a prerequisite that a quip
  must immediately follow another.
* Where to start, or what to show once a subject is used up: every
  available quip, a few marked as openers, or a subject chosen first; it
  depends on how many quips there are.
* What to do with a quip once used: remove it (fine for decisions, bad for
  information the player may need again unless a journal keeps it), keep
  it (stiff), write a version for repeats (double the writing and voice),
  or replace it with a "remind me" quip that sums up the topic (hard to
  voice). Easy recall matters most where characters mainly hand out
  information.
* Characters can take the initiative: change subject when a thread runs
  out, deflect a question, keep a queue of topics to raise; a pushy, flighty
  or reticent character can be built that way.
* A separate conversation mode, with the game stopped, makes characters seem
  to live elsewhere; conversation mixed with other actions lets them react
  to everything the player does, though that is not always possible.

## Emily Short, "Conversation as Gameplay (Talk)" (2019)

[Emily Short's blog](https://emshort.blog/2019/01/20/conversation-as-gameplay-talk/)
(January). Primary. Read in full; most of it concerns procedural systems
beyond this reference.

* Some games, mysteries especially, make conversation a puzzle by letting
  the player handle inventories of facts or evidence and put them to
  characters; this checks that the player understood the story and can
  answer wrong guesses, but building each question is slow and pulls the
  player out of the exchange.
* In her Galatea the player asks or tells about keyword topics, and may know
  things the character doesn't.
* Players objected to being able to change the subject abruptly; in places
  a character asks a question that has to be answered first.
* Pushing a character as far as one dares, with visible signs of how close
  they are to breaking, works well in conversations.

## ScummC's OpenQuest example (2007)

Alban Bedel and Gerrit Karius, [`examples/openquest/dialog.scc`](https://raw.githubusercontent.com/AlbanBedel/scummc/master/examples/openquest/dialog.scc)
and [`examples/openquest/actors.scc`](https://raw.githubusercontent.com/AlbanBedel/scummc/master/examples/openquest/actors.scc),
in the ScummC repository. Primary: code. The dialogue room read in full; the
two conversation scripts in the actors room read in full.

* Dialogue choices are verbs: each line on offer is put into one of a few
  verb slots at the bottom of the screen, with arrows when there are more
  lines than slots. While it runs, the normal verbs and inventory are hidden
  and the input handler is swapped; ending puts them back.
* A conversation is a script that loops: each pass builds the list again,
  adding a line only when its conditions hold (the player has pressed the
  plate and not yet talked about it). The player's character says the line
  picked; the reply runs in a cutscene that can be skipped. One answer sets
  a game flag, which removes that line and makes the commander follow the
  player. The loop ends when the player picks the exit line.
* Talking to the same commander in another room runs a different script with
  different lines.
* The conditions and effects are the rooms' own game variables: nothing
  separates the conversation's state from the puzzles'.

## Adventure Game Studio manual

"[Dialog Editor](https://adventuregamestudio.github.io/ags-manual/v3/EditorDialog.html)",
"[Dialog Script](https://adventuregamestudio.github.io/ags-manual/v3/DialogScript.html)"
and "[Dialog functions and properties](https://adventuregamestudio.github.io/ags-manual/v3/Dialog.html)"
(manual for AGS 3.6). Primary: the tool's documentation. Read in full.

* A dialog, also called a dialog topic, is a numbered list of options plus a
  script; the manual likens the options to a table of contents. Each option
  has its text, whether it shows when the dialog starts, and whether the
  player's character says it aloud when chosen.
* The script has an entry part, run before any options appear (a greeting),
  and one part per option. Lines are a character's name and what they say,
  or a narrator; "player" stands for whoever is the player's character.
* An option's part ends by going back to the list, stopping the
  conversation, switching to another dialog, or going back to the dialog
  this one was entered from.
* Options are turned on, off, or off for good (never to return); the game's
  script can do the same, so options appear once the player has done
  something. Options already chosen are marked (usually shown in another
  colour), and the mark can be reset. Option text can be changed at run time.
* Indented lines are ordinary game script (give an item, add points), which
  can also end the dialog on a condition; a dialog can call into the game.
* The engine knows when a dialog is running and which option is playing, so
  the room can go on around it (someone walks in during the talk). A game can
  show the standard option list without running scripts, to build its own
  system, or start a dialog at a given option; options can come with a text
  parser.

## inkle, "Writing with ink"

[ink documentation](https://github.com/inkle/ink/blob/master/Documentation/WritingWithInk.md)
(the current guide in inkle's repository). Primary. Read in full the parts on
choices, knots, diverts, stitches, varying choices, weave, variables, logic,
tunnels, threads and lists.

* ink is text marked up with flow, meant for dialogue with many options that
  recombine, readable enough to check by eye and quick to redraft.
* Units: lines of content; choices; knots (named sections) split into
  stitches. A divert moves the flow at once and doesn't return; the story
  must end explicitly.
* A choice's text is printed as said, unless brackets keep part of it for
  the menu only, so the menu line and the spoken line can differ.
* Choices are once-only by default; sticky choices stay. A choice with no
  text is a fallback, taken by itself when nothing else is left (a way to
  end a loop that has run out of options); fallbacks can be sticky too.
* Choices take conditions. Every knot, stitch and labelled choice or gather
  counts how often it was seen, and the counts work as conditions; a
  condition doesn't stop a once-only choice being used up.
* Weave: a gather brings branches back together, choices nest, and the flow
  always falls from top to bottom, so it can't get lost. Labels let a weave
  test what was chosen earlier or loop. Its standard pattern for questioning
  a character: once-only questions in a loop, a way out that appears only
  after at least one question, and the character tiring of it after a few
  rounds.
* Variables are global and readable and settable by the game; the game also
  hooks in through external functions and by watching variables. Lists keep
  sets of facts the player knows.
* Tunnels run a shared stretch and return to where they were called from.
  Threads gather choices from several places into one menu, such as the
  questions for whichever characters are in the room, or one choice offered
  in many places.

## Yarn Spinner documentation

"[Nodes and Lines](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/lines-nodes-and-options)",
"[Options](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/options)",
"[Jump Command](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/jumps)",
"[Detour Command](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/detour)",
"[Variables](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/logic-and-variables)",
"[Flow Control](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/flow-control)",
"[Once](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/once)",
"[Commands](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/commands)",
"[Functions](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/functions)",
"[Line Groups](https://docs.yarnspinner.dev/write-yarn-scripts/scripting-fundamentals/line-groups)",
"[Node Groups](https://docs.yarnspinner.dev/write-yarn-scripts/advanced-scripting/node-groups)"
and "[Storylets and Saliency Primer](https://docs.yarnspinner.dev/write-yarn-scripts/advanced-scripting/storylets-and-saliency-a-primer)"
(Yarn Spinner 3.2). Primary: the tool's documentation. Read in full.

* A script is nodes; a node has a title, other headers (such as where the
  conversation takes place) and a body of lines, commands and options. A
  line can name its speaker; the game decides how lines are shown.
* Options are offered together as a group; lines indented under an option
  run only if it is chosen, options nest, and after the group the node goes
  on.
* A jump moves to another node; a detour runs a node and comes back, and a
  return leaves a detoured node early (with nothing to return to it ends
  the dialogue); a jump inside a detour forgets the way back.
* Variables (numbers, text, true or false) are declared and set in the
  script; lines and blocks can depend on them, and functions tell whether a
  node was visited and how often.
* An option with a condition that fails is still sent to the game, marked
  unavailable, and the game decides whether to show it greyed out or hide
  it. If every option in a group is unavailable, the game can skip the group
  and the node carries on after it.
* "Once" makes a line, a block or an option run only one time, optionally
  with a condition and with an alternative for later times (a guard who
  introduces herself only once, then says "welcome back"); its memory is
  kept with the other variables but can't be read from scripts.
* Commands go to the game (stage directions, waits); stop ends the dialogue
  anywhere.
* Line groups let the system pick one of several lines, each with optional
  conditions and once; node groups are several nodes under one name, each
  with conditions on when it may run (once, always, a variable), and the
  most specific one that fits is chosen. The primer calls these pieces
  storylets and the choosing saliency.

## articy:draft X help

"[Dialogue](https://www.articy.com/help/adx/Flow_Dialog.html)",
"[Dialogue fragments](https://www.articy.com/help/adx/Flow_Objects_DialogFragment.html)",
"[Hubs](https://www.articy.com/help/adx/Flow_Objects_Hub.html)",
"[Jumps](https://www.articy.com/help/adx/Flow_Objects_Jump.html)",
"[Conditions & Instructions](https://www.articy.com/help/adx/Flow_Conditions_Instructions.html)"
and "[Scripting in articy](https://www.articy.com/help/adx/Scripting_in_articy.html)".
Primary: the tool's documentation. Read in full.

* A dialogue is a container for one conversation, holding dialogue
  fragments, hubs and jumps; templates make kinds of dialogue (its examples:
  trade, interrogation), and the tool lists every character who speaks in
  it.
* A dialogue fragment is one line: who says it, a shorter menu text for the
  choice list, stage directions, and the full line for voice and subtitles.
  Fragments can carry templates (its examples: item exchange, relevant to
  the quest log) and a technical name for export.
* Its hub-based conversations come from multiple-choice dialogues where the
  player clicks through every option and always returns to the first set of
  lines: a hub is an anchor where the talk branches, and a jump sends the
  flow back to it. Jumps can target any element anywhere in the project; the
  manual calls them the primary means of controlling conversation flow.
* Conditions sit on a node's input (the flow passes only if it holds), in
  condition nodes with a true and a false way out, or in template fields;
  instructions sit on a node's output and run when the flow leaves it, or in
  instruction nodes. Its examples: a topic offered only after the two others
  were chosen; a character whose first conversation sets a variable so the
  next goes differently.
* Every node keeps a count of how often it was seen, so options can be
  offered once or a few times; a fallback test holds only when no other
  branch from that point is valid, so a default line can wait until the
  other choices are used up. Conditions can call the game's own functions.

## Twine reference

"[Basic Concepts](https://twinery.org/reference/en/getting-started/basic-concepts.html)"
and the [printable reference](https://twinery.org/reference/en/print.html)
(Twine 2). Primary: the tool's documentation. Read the parts on stories,
passages, links and story formats.

* A story is passages joined by links, with one start passage; the map
  shows links as arrows. Variables and conditional logic come from the story
  format chosen (Harlowe, SugarCube, Chapbook, Snowman), not from Twine.
* It says itself that it suits poorly works with a world model or with
  interaction other than clicking links.

## What the sources leave out

* No source walks through the conversations of Monkey Island 2, Day of the
  Tentacle or Full Throttle in detail; their structure is known here only
  through Gilbert's general description, Maher's remark on Day of the
  Tentacle and Purcell's on Sam & Max. How Sam & Max's icons map to topics
  was not found in what was read.
* Gilbert mentions a list of rules for structuring dialogue trees that he
  meant to post; it is not in what was read. Yack is shown only in two
  samples; what the choice numbers and "show once" mean is not explained.
* Insult sword fighting is described only in outline (learn insults from
  pirates, use them on the Swordmaster); its rules (how many exchanges win,
  how learned insults and comebacks become choices) were not found in a
  source read here.
* Showing or giving an item in the middle of a conversation is not
  described by any adventure source read; only Short's evidence inventories
  in mystery games come close.
* Several characters in one conversation appear only in examples (Gilbert's
  sheriff scene, Unavowed's companions, ink's threads, articy's list of
  speakers); none says how to model who is present.
* Keeping a record of conversations: only Gabriel Knight's tape recorder,
  Short's journal and "remind me" ideas and AGS's mark on chosen options; no
  tool documented here keeps a history of what was said.
* No source argues whether conversation state should be kept apart from
  puzzle state; the tools offer hooks both ways, and the ScummC example
  shares one set of variables.
* Nothing on how Wadjet Eye or other AGS games structure conversations was
  found beyond Dave Gilbert on companions; the Telltale sources discuss
  consequences, not structure.

## Where they disagree

* **Exhausting every option.** Matulef wants one chance at a line, as he
  remembers The Secret of Monkey Island, and finds hub menus that let the
  player say everything slow and pointless; Gilbert describes Lucasfilm
  trees returning to a top node, with said lines often but not always
  removed; Maher praises Day of the Tentacle for letting a funny line be
  redone and faults Grim Fandango for clues in conversations that can't be
  repeated; Short lays out the trade-offs without a single answer.
* **Full lines or topics.** Gilbert wants the menu to be the lines
  themselves, so four jokes are read at once, and dislikes choices like "ask
  about getting gas"; Purcell chose icons so a joke isn't read before it is
  heard; Gabriel Knight's Ask is a list of topics; ink and articy let the
  menu text differ from what is said, and AGS can leave the option unspoken;
  Short treats this as interface, separate from the model.
* **Trees or separate pieces.** Gilbert keeps trees shallow and returning to
  a top node; ink says its weave makes branching safe; Short finds trees
  rigid and prefers quips chosen by subject and prerequisites; Yarn
  Spinner's storylets also pick content by conditions rather than links.
* **Text or graphs.** Gilbert wants plain text and no clicking to add nodes;
  ink is text built to be read by eye; articy, Twine and Yarn Spinner draw
  conversations as node graphs.
* **Do choices need consequences.** Matulef is content that choices only
  change what the player hears; Jensen lets wrong choices cost something (an
  officer who won't talk again, death); Favis wants Telltale's choices to
  change more than a line or two.
* **Unavailable options.** AGS, ink and ScummC leave them out of the menu;
  Yarn Spinner passes them to the game marked unavailable, to show or
  hide.
* **A separate mode.** Short argues conversation shouldn't stop the rest of
  the game; the ScummC example hides the verbs and takes over input, though
  AGS lets the room go on during a dialog.
* **Talks between the player's own characters.** Gilbert first saw them as
  nothing but a hint system and dropped them, then found they explained the
  plot; Dave Gilbert wrote companions' talk to discover the world.

## Summary

### Recurring structural elements

Counted over the six tools and engines (yack, ScummC, AGS, ink, Yarn
Spinner, articy) and the design sources; Twine has only passages and links.

* **A conversation as a unit**, started by talking to a character or by the
  game: yack file, ScummC script, AGS dialog, ink knot, Yarn node, articy
  dialogue. All six.
* **Lines with a speaker**, often with acting or animation cues and an id
  for voice and translation (yack, articy). Five of six; ink's guide leaves
  speakers to the text.
* **A choice is a line the player's character says plus what follows.** All
  six; ink, articy and AGS can show a menu text different from the spoken
  line, and Gabriel Knight and Sam & Max offer topics or icons instead.
* **A hub the player returns to**, with branches that end by going back to
  it. Gilbert, Ellison through Short, yack, ScummC, AGS, ink's loop pattern,
  articy's hubs and jumps: nearly all; Yarn Spinner does it with jumps.
* **Once-only and repeatable choices.** yack (once, show once), AGS (off,
  off for good), ink (once-only by default, sticky), Yarn (once), articy
  (seen counters), ScummC (by a flag). All six, with different defaults.
* **Choices and lines gated by game state**: what the player has done,
  knows, has, or has already asked, and how often. All six.
* **Effects on game state** from a choice or line: flags, counters, items,
  achievements, a character who starts following. All six.
* **Ways out**: an exit choice, a stop from anywhere, the character ending
  it (ink's bored guard). Five of six; the articy pages read don't cover
  ending a dialogue.
* **Openings that vary**: first meeting against later ones (yack, Yarn,
  articy's example) and by story stage (yack's act test, ScummC's second
  script, Yarn's node groups). Four of six.
* **Moving between parts**: switch to another topic, go back to the previous
  one, run a shared part and return (AGS, Yarn detour, ink tunnel, articy
  jump, yack sections). Five of six.
* **A fallback when nothing is left to choose** (ink, Yarn, articy). Three.
* **Calls to the game** during a conversation: animations, camera, waits,
  cutscene and skipping, giving items. All six.
* **More than two speakers** in one conversation (Gilbert's sample, articy's
  speaker list, ink's threads, Unavowed). Found in four sources, modelled
  explicitly by none.

### Use cases a conversation structure must support

From the brief, all found in the sources: a hub of topics; once-only and
repeatable choices; choices offered only on a condition; a choice that
solves a puzzle; several characters in one conversation; exit lines and
conversations that end themselves; different conversations with the same
character as the story moves on. Beyond those:

* A first-meeting version and a later version of an opening or a line.
* Learning something in a conversation that opens new topics there or
  elsewhere (Gabriel Knight's chime, Short's invitations).
* A conversation as one step of a larger puzzle (asking Mosely to call the
  officer away), and a character who refuses to talk after something the
  player did.
* Lines learned in one conversation becoming choices in another (insult
  sword fighting, as described).
* Repeating a request in escalating versions until the character gives in
  (Cobb's "say it"), and answers that vary with how often something was
  asked (the sheriff's food).
* Reply lines inside an exchange that depend on state (the mop).
* A choice the player must answer before going back to the hub.
* A default when the choices run out, and a character who closes the
  conversation after enough rounds.
* Options shown but unavailable, as opposed to hidden.
* Conversations between the player's own characters or companions, and
  passing one-line greetings; which companions are present changing the
  scene.
* A conversation used to give hints, aware of how far the player has got.
* Getting back what was said: a replay, a journal or a "remind me" line.
* Menu text that differs from the spoken line, or a topic standing for it.
* Stage business during a conversation: skippable stretches, pauses,
  animations, the camera, the character's idle routine, and line ids for
  voice and translation.
