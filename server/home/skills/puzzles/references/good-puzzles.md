# Good puzzles

What adventure-game designers, critics and puzzle makers say makes a
single puzzle good or bad, in our words, with where each point comes from.
Books are cited by edition; pages online by their link. Where the sources
disagree, the last section says so.

## Ron Gilbert, "Why Adventure Games Suck And What We Can Do About It" (1989)

[Grumpy Gamer](https://grumpygamer.com/why_adventure_games_suck/),
reposted in 2004 with a preface. Primary: an essay written while he was
designing *The Secret of Monkey Island*; the preface says he no longer
agrees with all of it.

* His rules exist to keep the player inside the story: every reload and
  every fit of frustration breaks it. He admits *Maniac Mansion* broke all
  but one of them.
* What makes most games hard is not difficulty but arbitrariness: puzzles
  with no reasoning behind them and no link to anything, solved by luck or
  by trying every object on everything.
* The player knows the goal from the start (it may change later) and at
  least the first step towards it, best told by a character in the story.
  Designers easily forget what the player doesn't yet know.
* A careful, observant player can finish without dying or reloading;
  danger is fine if cleverness survives it. His test: tell one complete
  path through the game as a plain story. If the hero acts on something
  they could not have known, such as what a previous death taught, the
  design has a hole. The player should know only what the character knows.
* The problem comes before its solution. Seeing the obstacle first gives
  the player a task to carry while exploring, so that finding the means
  makes it click. Of all the flaws, this one bothers him most.
* Never require an item the player can no longer go back for. Either give
  it a use where it lies, so it gets taken anyway, or have the world hint
  that it will be needed; once hinted, missing it is the player's fault.
  Saying that players know to take everything is a cop-out.
* Each puzzle moves the story on, and how it serves the immediate goal is
  fairly clear. A puzzle that only delays wastes everyone's time.
* Timed puzzles follow dramatic timing, not a clock that ignores the
  player: if the player is about to succeed, wait for them. He sizes them
  so that about one player in ten finishes with time to spare, one in ten
  fails and the rest make it just in time.
* The player must feel progress, through new places, characters and turns
  of plot.
* A solution must make sense but needn't be obvious. The reaction to aim
  for is wondering why one didn't see it sooner; the worst, on being told,
  is feeling one never could have got there.
* Work out what the player is trying to do and let it happen; the
  character's nearness to an object is evidence of what is meant, and the
  benefit of the doubt is right more often than wrong.
* Gating parts of the world is fine, almost necessary, but whatever opens
  a gate must plausibly be connected to it.
* Many puzzles should be open at once, so that being stuck on one leaves
  others to work on, rather than a string of small closed sets. When gates
  are needed, the areas behind them should be large and interesting.
* Padding a game with puzzles to justify its price gives the worst-made
  ones. A game should challenge without costing the player's patience.
  Saved games encourage sloppy design.

## Ron Gilbert, later writing

"[Puzzle Dependency Charts](https://grumpygamer.com/puzzle_dependency_charts)" (2014);
on the Thimbleweed Park blog, "[Design Dilemma](https://blog.thimbleweedpark.com/design_dilemma1.html)" (2015)
and "[Dialogs, Hints and more...](https://blog.thimbleweedpark.com/hints_and_dialogs.html)" (2017);
interviewed with Dave Grossman by Alan Lopez, "[Unfinished Business](https://www.nintendolife.com/features/unfinished-business-why-gilbert-and-grossman-returned-to-monkey-island)"
(Nintendo Life, 2022). Primary.

* Design backwards from a goal: what the player needs, then what stands
  in the way.
* A healthy chart widens, one solution opening two or three new puzzles,
  then narrows again. Linear design is the worst kind, though too much
  choice is a problem too. Bottlenecks belong at the ends of acts, where
  they give a sense of completion and let the player clear out the
  inventory. He says *Maniac Mansion*, charted by no one, shows it: dead
  ends, uneven flow, too many bottlenecks.
* A puzzle's object shouldn't be too useful elsewhere: a tool good for
  many things invites trying it on everything.
* Blocking a reasonable attempt with a bare refusal feels cheap, and
  players notice.
* Humour can free a stuck design, but the solution must still be
  interesting.
* In the comments he agrees with a reader that the monkey-wrench puzzle in
  *Monkey Island 2* was a youthful experiment that failed; another reader
  points out a puzzle in that game that rests on English wordplay and
  breaks in translation.
* Hints should belong to the world. He chose an in-world hint phone after
  rejecting a hint item (players didn't know where to use it), cooldowns
  (they felt artificial) and a currency. The hints are optional, take some
  effort to reach and can be switched off; he expected hardcore players to
  object.
* Conversations between the playable characters were added to explain
  why they act as they do.
* Adventure games work best when the player and the hero know the same
  things. He traces this to a game that punished the player for not
  knowing a procedure the character would have known; so his hero states
  his goal in his first line, and the player learns alongside him.

## Graham Nelson, *The Craft of Adventure*, second edition (1995)

[IF Archive](https://ifarchive.org/if-archive/info/Craft.Of.Adventure.txt),
where the author distributes it freely. Primary: five articles on text
adventures, some of them about parsers.

* An adventure game is half puzzle, half story, and the two are at odds.
  The designer should think first as a player, not as an author or a
  programmer. These games annoy the player on purpose most of the time,
  and the line between a challenge and a nuisance is thin.
* His Bill of Player's Rights, the first ten offered as self-evident and
  the rest as opinion. The player has the right:
  * not to be killed without warning;
  * not to get hints so unclear they need explaining afterwards; a good
    hint may be brief or hidden;
  * to win without knowing past lives, never doing anything illogical; he
    grants that real cases are often borderline, and that a one-shot trial
    can be fair when common sense points to the answer;
  * to win without knowing future events;
  * not to have the game closed off without warning: an irreversible act
    is fair only if the player was told it was irreversible, and a place
    that can be visited once, where two things must be done, needs a hint;
  * not to need unlikely acts, such as asking someone about what they
    couldn't know, or waiting in a dull place for something to happen; to
    make the player linger, put something intriguing there;
  * not to do boring things for their own sake: a means placed absurdly
    far from its problem, oversized repetitive puzzles, juggling carrying
    limits, running out of light;
  * not to need exactly the right verb; to have reasonable synonyms and a
    decent parser;
  * to have reasonable freedom of action, not a chain of prisons in which
    the player is tied down and the plot shouted at them;
  * not to depend much on luck: small variation is fine, long odds that
    ruin a game are not, and randomness is harder to test;
  * to understand a problem once it is solved, since many are solved by
    accident: the game should show why the solution worked;
  * not to be given too many red herrings. A few are good; too many
    frustrate, because players attack the last hard puzzles by surveying
    what they still don't understand. Red herrings should be clued or have
    a reason to be there; an unused object that plausibly belongs where it
    is isn't one;
  * to a good reason when something is impossible: contrived refusals
    irritate unless they are funny, while a refusal that fits the
    character's morals is fair;
  * not to need one culture's knowledge or idiom;
  * to know how the game is going.
* A memorable puzzle takes several ideas, not one well-chosen action, and
  trivial actions should count for little. Still, mix easy and hard
  puzzles, especially early. Authors usually misjudge which of their own
  puzzles are easy and which hard.
* Weak forms: the puzzle that needs exactly one object, discarded after
  (a few do no harm); the one that is really a guess at the wording; the
  in-joke only the author's circle gets.
* Variety matters, but logic comes first. Start from the situation: is the
  means nearby? Are there side effects or partial solutions? If the player
  is slow, can the game become unwinnable, and will that be obvious?
* Kinds he surveys: machinery (levers, switches, tools), easy to make
  sensible and able to link places; vehicles; keys and doors, the usual
  way to gate the map (think about how people inside react to knocking or
  forcing, and don't make different keys look alike); fire, water, air and
  earth, which add illusion but are costly to simulate, and must not kill
  a player who walks in unwarned; plants and animals, where feeding one to
  make it obey is the predictable version and better games find something
  else; people, where the trap is fetching an object to hand over, and who
  should react to events, talk, take instructions, move about and have
  attitudes.
* Mazes: the point is not to make one hard and boring. Prefer an elegant,
  quick solution with its own hint, or no maze; never one that merely
  looks impossibly hard, because players give up.
* Light sources are a cliché, though variations are welcome; puzzles built
  on the exact carrying limit, and rules for hunger, sleep and fatigue, are
  hard to make fair and mostly make chores.
* A solved puzzle rewards both the game's state and the player at the
  keyboard, with something new to see and play with. Killing the player
  for wrong guesses breeds paranoia: prefer mistakes that can be
  recovered, or exile to an awkward place one can come back from.
* Draw the lattice of puzzles to check the game can be solved, and to see
  whether much hangs on one hard puzzle, how many steps a typical problem
  takes and how wide the game is at each point. Avoid bottlenecks unless
  they can reasonably be guessed or are meant to divide one part from the
  next. Some puzzles should have more than one solution, and some objects
  more than one use. Never let the player find out at the end that
  something obscure should have been done long before.
* Puzzles with no reason behind them leave the player a mere collector of
  things, with no character.
* In a world with magic, most puzzles should still be solvable by hand; an
  indirect use of a spell satisfies more than a spell that opens anything,
  and each spell should serve more than once.
* Very wide games, with many independent puzzles, feel unrewarding; narrow
  ones, with one puzzle at a time, can be easy. A middle course is best.

## Graham Nelson, *The Inform Designer's Manual*, fourth edition (2001), §50

"[The design of puzzles](https://inform-fiction.org/manual/html/s50.html)".
Primary: it restates and extends *The Craft of Adventure*, quoting many
other designers of interactive fiction.

* Logic and fairness come before variety. Puzzles follow the world's own
  rules, and magic is consistent.
* A perceptive player can win at the first attempt, without saved games or
  knowledge of the future.
* Clues that rest on in-jokes, outside cultural knowledge or the
  designer's own experience are unfair.
* The player always knows what they are trying to do; obstacles are
  visible as obstacles.
* Write a sample transcript of play before building: it catches
  inconsistencies and anticipates silly attempts.
* Chaining backwards from a goal builds layered problems, but puzzles
  strung in a line force a rigid order.
* Solutions found by accident or by trial and error don't satisfy. A
  puzzle can be built so that a shrewd strategy always works.
* Several solutions add realism and ease hard puzzles, as long as each is
  equally valid and none skips a critical event of the plot.
* A few red herrings help break the habit of one object for one puzzle.
* After a hard puzzle, offer easier ones.
* A puzzle that needs one act at one exact moment drives players to save
  and reload; events tied to long stages or times of day work better than
  events tied to exact turns.
* A doorkeeper who sets riddles needs a reason to be in the story. Most
  monster puzzles are doors in costume; unpredictable behaviour makes them
  more interesting.
* It quotes Lebling asking whether the solution appears from nowhere or
  the player sees it coming, and Plotkin advising, on difficulty, to lean
  towards easy.

## Scott Kim, "What is a Puzzle?" (late 1990s)

[A copy of his page in the Wayback Machine](https://web.archive.org/web/2010id_/http://www.scottkim.com/thinkinggames/whatisapuzzle/),
written for The Games Cafe. Primary, on puzzles in general rather than
adventure games.

* A puzzle is fun and has a right answer, a definition he credits to a
  conversation with Stan Isaacs. The fun makes it play; the right answer
  sets it apart from games and toys.
* The fun comes from novelty, a break from everyday practicality; from
  being neither too easy (which disappoints) nor too hard (which
  discourages), and a puzzle that looks bounded keeps people trying; and
  from tricks that make the solver see what is in front of them in a new
  way.
* Fun is subjective, so the designer's first job is to suit the audience,
  for instance with sub-questions ranging from very easy to very hard.
* Once shown, most people should agree the answer is the best one.
  Ambiguity creeps in, and the designer closes it by fixing the terms. The
  answer needn't be unique.
* Taking Chris Crawford's split between games, puzzles, toys and stories:
  to make a good puzzle, first make a good toy, something the player
  enjoys handling before solving it.
* Solving takes ingenuity and patience, in different measure; mazes lean
  on patience.
* The challenge should be the puzzle, not awkward controls. If the player
  must make a long trip, the trip has to be enjoyable.
* Trivia (which needs outside knowledge), dexterity, chance and polls sit
  on the border of having a right answer.

## Clara Fernández-Vara

*The Tribulations of Adventure Games: Integrating Story into Simulation
Through Performance*, PhD dissertation, Georgia Institute of Technology
(2009), [in the university's repository](https://repository.gatech.edu/entities/publication/88622c9d-6ecc-4ecb-a359-e4487938d1cc):
chapter 6 and parts of chapters 8 and 9. Primary: an academic study, with
analysis of designers' work. Her talk at GDC Online 2010, as reported by
Leigh Alexander, "[GDC Online: Making Puzzles And Writing Work Together](https://www.gamedeveloper.com/design/gdc-online-making-puzzles-and-writing-work-together)"
(Gamasutra, 2010): secondary.

* A puzzle is a challenge with no active opponent: a problem solved by
  logic and insight, not physical skill, usually with one solution, though
  several ways may lead to it. The designer is not the player's opponent:
  a player stumped for lack of information is the designer's failure. Even
  when given the answer, the player must see its logic, or will feel
  cheated.
* Adventure puzzles are made of the world's own objects and characters.
  Solving one changes the fictional world and is an event in the story; it
  also teaches how the world works, which prepares later puzzles. In
  puzzle games with a story frame, by contrast, the puzzle has nothing to
  do with the fiction and the story is only a reward.
* Insight comes from noticing patterns in what the player already knows;
  it doesn't arrive by chance. After Danesi and Sternberg, three routes
  lead to it: seeing that something that looked irrelevant matters (a clue
  disguised as something else); linking two things not obviously related,
  by analogy or metaphor; and combining pieces into something new
  (building, cooking, a key in a lock), probably the most common in
  adventure games. They often overlap. If no route of insight leads to the
  solution, the puzzle is badly made or not a puzzle at all.
* Most puzzles rest on everyday knowledge: locks, switches, buying things.
  A genre can call on specialised knowledge, as detective stories do.
  Knowledge that exists only in the fiction must be supplied by the game.
  The player must have everything needed, from life or from what the game
  has taught. When the link exists only in the designer's head, the result
  is what Bob Bates's book calls the designer's puzzle: solvable only by
  trial and error, what players call reading the designer's mind.
* On the disguise puzzle of *Gabriel Knight 3*: the fault is not its
  length, since a longer chain in *Monkey Island 2* works. It follows
  neither everyday logic nor any logic the game set up, and its wildness
  breaks the tone of a serious supernatural detective series, though it
  might suit an outright comedy. With nothing set up, play falls into
  combining everything with everything, and even success satisfies
  nothing, because the player can't see how the steps answered the
  problem.
* Four kinds of puzzle logic: an object's real-world use; lateral
  thinking, surprising but logical, which she thinks probably the most
  effective; the designer's puzzle, a failure; and trial and error, a fair
  way to explore a simulation but, as the required route, one that removes
  the moment of insight and makes repeated failure the content. Early
  advice to players to try everything (she cites Roberta Williams) shows
  it was once accepted.
* Kinds by the action asked of the player:
  * navigation: working out the map;
  * the state of affairs, the most common: the right verb on the right
    object; one object used on another or on a character, including lock
    and key, where the key can be a gift to someone; arranging the
    surroundings; timed puzzles, which tend to force trial and error;
  * language: finding the right word, usually an accident of the parser
    rather than design, and riddles;
  * exploration: finding information by looking and talking; triggers,
    where exploring makes something happen; hunting for pixels. She calls
    these not really puzzles, since they need no insight; pixel hunting
    asks only for patience and teaches nothing about the world;
  * mini-games: puzzles or games inside the game, with their own rules and
    goals, apart from the story's objects. Keeping them replayable can add
    to the world's consistency.
* The story limits which kinds fit: maths puzzles, jigsaws and anagrams
  tend to stand apart as mini-games.
* She reports that Bates's book lists nineteen kinds of puzzle, all tied
  to the fictional world, which she finds prescriptive, a laundry list; and
  that he takes the distance between a clue and its puzzle as a measure of
  difficulty.
* A group of puzzles sharing one rule of the world lets the player learn
  the rule and apply it.
* As in a detective story, all the information must be laid out fairly
  before the reveal, and afterwards it must be plain that it was all
  there. Because a puzzle has one solution, it brings the world to a known
  state where story and game can meet. Mystery plots fit most easily,
  because they pose a clear goal.
* Puzzles can show character: through the hero's verbs, through their
  automatic gestures and responses, and best, and in her view rarely, by
  making the player think like the character to solve them, so that a
  cheating hero's puzzles are solved by cheating rather than by winning
  fairly.
* Several playable characters need distinct views, knowledge and
  abilities, so that puzzles need the right one at the right time.
  Switching between them confuses unless it is handled consistently.
* A character the player doesn't control is part of a puzzle when the
  player must get them to do something, not when they only give
  information. They give or receive objects (receiving is lock and key
  with a person), and can inform indirectly, through behaviour the player
  must follow. Active adversaries pull play away from puzzles, so they are
  rare.
* In the talk: the aim is to let players feel clever, not for the
  designer to show off; handed the solution, a player should feel they
  ought to have seen it. Tease the player, don't taunt them.
* Her questions for judging a puzzle: is the information in the world, or
  does it need outside skills such as advanced maths? Do cues bound to a
  culture or a language, such as puns and idioms, shut players out? Is the
  clue specific enough? How far is it from the puzzle, and will players
  remember it? Can they consult it again later? Does the solution feel
  like an event?
* Failures she names: information hidden too well; a code given once, in
  a cutscene or a line never repeated; pixel hunting, where the feeling at
  the end is relief that it's over rather than pride; puzzles unrelated to
  the story; repetitive puzzles.

## Jimmy Maher, The Digital Antiquarian

"[The 14 Deadly Sins of Graphic-Adventure Design](https://www.filfre.net/2015/07/31/)" (2015)
and "[Ten Great Adventure-Game Puzzles](https://www.filfre.net/?p=3696)" (2018).
Secondary: a historian and critic, not a designer of these games.

* The player relies on the designer's good faith in playing fair. It is
  no contest, since the designer holds every card. Hard and unfair are
  different things, and a good puzzle leaves the player feeling smart.
* His sins:
  * puzzles solvable only by brute force, not logic;
  * a world cluttered with takeable junk, so the player can't tell what
    matters, made worse by inventory limits;
  * killing the player often and without foreshadowing; if death is part
    of the comedy, rewind rather than force a reload;
  * locking the player out of winning without their knowing, worst when
    deliberate;
  * hunting pixels, including needing to stand on one exact spot;
  * putting realism ahead of experience, as with timers that add only
    frustration;
  * misleading the player: scenery that implies a puzzle that isn't there,
    or a solution that contradicts what the text suggests;
  * essential events the player may never see, such as random
    appearances;
  * games of chance that gate progress or kill;
  * guessing the verb;
  * fiddly typed input with no hint of the expected format;
  * insulting the player after an unfair death;
  * ignoring what other designers have learnt;
  * and the deadliest, not getting feedback from players.
* A game that can't be finished without outside help, or only by stubborn
  persistence, is a bad game, whatever its charms.
* Fairness, meaning a careful player can solve it without brute force or
  a walkthrough, can be put into rules; brilliance can't.
* From ten puzzles he admires:
  * a puzzle needn't be complex if it is carried out with wit;
  * comedy doesn't excuse unfairness: a puzzle can be funny and fair;
  * answer the many wrong things players try, so the world feels alive;
  * do-or-die chokepoints work in moderation, and only when they belong to
    the story;
  * a world that responds, rather than set-piece roadblocks, allows
    solutions that emerge from it;
  * optional puzzles may push fairness further, since they reward
    dedicated players without blocking anyone;
  * one strong mechanic can carry a game, and puzzles can reinforce or
    undercut its theme;
  * in a comedy the jokes belong in the puzzles, not only in the dialogue;
  * let players actually solve the story's mystery, rather than fiddle
    with unrelated mechanisms while the plot moves on.

## Erik Wolpaw, "Death of Adventure Games" (2000)

Old Man Murray, [page 1](http://www.oldmanmurray.com/features/77.html),
[page 2](http://www.oldmanmurray.com/features/78.html) and
[page 3](http://www.oldmanmurray.com/features/79.html). Primary: a
satirical critique by a writer and critic. With Jane Jensen's answer in
Kirk Hamilton's piece for [Kotaku](https://kotaku.com/how-we-survived-adventure-gamings-most-hair-tearingly-r-5903932)
(2012): primary, from the game's designer of record, who did not make the
puzzle.

* He rejects the press's account that the genre died because *Myst*
  brought in casual players and action games drew the fans away.
* He walks through the first big puzzle chain of *Gabriel Knight 3*, the
  making of a disguise, mocking the dream logic of each step: the steps
  don't follow from the goal, a material behaves as it never would, a
  piece of the disguise is something the man being impersonated doesn't
  have, and the sensible solution with what the player already carries
  isn't allowed.
* His verdict: the genre killed itself, through its own puzzle logic.
  Gilbert, in 2004, agreed entirely.
* Jensen says a producer added the puzzle after her own solution was
  judged too expensive. She thinks its length and the lack of hints made
  it hard, and would not make anything like it today, but finds the
  criticism overblown.

## Ernest Adams, *The Designer's Notebook*

Columns first published in Gamasutra and [archived on his site](https://designersnotebook.com/Columns/columns.htm):
"Bad Game Designer, No Twinkie!" I (1998), II (2000) and III (2002), and
"It's Time to Bring Back Adventure Games" (1999). Primary: a designer and
teacher.

* Making a puzzle hard by making its solution obscure or irrational is
  lazy design.
* The opposite fault: only one way works where reality offers many, so
  the player must read the designer's mind. He counts the many real ways
  past a locked door.
* Lateral thinking stays within what is reasonable in the world's own
  terms: a human hero in a realistic setting can't do superhuman things.
* Requiring obscure knowledge from outside the game is a cheap trick,
  except in trivia games, which players choose for it.
* A switch in one room opening a door far away irritates for no reason
  and lengthens play artificially.
* One right order or combination among many, with no clue to it, forces
  brute force.
* A hidden trick under a time limit, with no clues, becomes trial and
  error. Give enough time to reason from the clues.
* Mazes should be attractive, clever and above all fun to solve; patterns
  the player can work out are good.
* A puzzle out of keeping with the fiction, such as an abstract logic game
  set by a fantasy creature, breaks it and shows a designer out of ideas.
* Tiny hotspots waste time on trial and error. Testers must think like
  players outside the core audience to catch them.
* When progress becomes impossible, either give a way out or detect it and
  end the game honestly; never leave the player there forever.
* The 1999 column frames the adventure's challenge as mental: lateral
  thinking, brains over guns.

## Bob Bates, interview (2001)

Philip Jong, [Adventure Classic Gaming](https://www.adventureclassicgaming.com/index.php/site/interviews/168)
(2001, updated 2007). Primary.

* A puzzle must be fair and natural to its surroundings, and what is
  needed to solve it must be in the game.
* The reaction to aim for is the player striking their forehead at the
  obvious answer, not wanting to shoot the designer.
* He believes his studio drove away part of its market when its puzzles
  were unfair and made no sense, and that impossible puzzles poisoned the
  market.
* In a comedy he set out always to reward the player for being creative:
  the odder the attempt, the more it deserved a response.

## Emily Short, "Emily Short on Best Individual Puzzle" (2014)

[XYZZY Awards blog](https://xyzzyawards.org/?m=201409). Primary: qualities
to weigh, not a checklist or a score, which she notes sometimes conflict.

* Extent: many moves without intellectual payoff are frowned on, since the
  effort goes into carrying out a known procedure; a one-move puzzle feels
  slight unless the move takes real thought.
* Ingenuity: a good puzzle leaves a sense of mastery; hard puzzles work
  best when they teach gradually.
* Explorability: it should be a good toy as well as a good puzzle,
  responding to failed attempts so the player learns from them.
* Surprise: a change of perspective, a real mental leap, or combining
  information from different sources.
* Originality: overused kinds of puzzle become chores for experienced
  players.
* Fairness: consistent on its own terms, needing neither mind-reading nor
  rare outside knowledge, and sensible in hindsight. Partial successes and
  several solutions help.
* Fit with the structure: a puzzle may introduce a mechanic that promises
  more play later, or be a capstone drawing on earlier puzzles.
* Fit with the story: puzzles work better when they suit the theme and
  setting and require understanding the story. Stakes matter: even a
  simple puzzle is strong when it marks a turning point.
* Explorability and surprise are hard to have together.

## Dave Grossman

Joe Martin, "[How to write... an Adventure game](https://www.bit-tech.net/guides/gaming/pc/how_to_write_an_adventure_game/4/)"
(bit-tech, 2007), page 4, an interview within a feature; Chris Remo,
"[Monkey Island's Grossman: Adventure Game Puzzles Can Be 'Hard [But] Not Cruel'](https://www.gamedeveloper.com/game-platforms/-i-monkey-island-i-s-grossman-adventure-game-puzzles-can-be-hard-but-not-cruel-)"
(Gamasutra, 2009), a news item quoting an interview; and the 2022
interview with Gilbert above. Primary in his own words.

* Puzzles are there to entertain, to let players feel clever and to move
  the story along, not to slow players down.
* They should be just hard enough that solving them pleases, and stop
  short of frustration.
* Puzzles can be hard but must not be cruel; if the genre is to reach a
  wide audience, it can't be mean. He remembers being stuck alone as a
  child, cursing the designers' logic, as the thing to avoid.
* Puzzles let the designer shape the player's route by making the player
  need to go somewhere, rather than forcing them.

## Tim Schafer

Interviewed by Celia Pearce, "[Game Noir](https://gamestudies.org/0301/pearce)"
(*Game Studies*, 2003), and by [Mike Diver](https://www.vice.com/en/article/tim-schafer-discusses-grim-fandango-and-monkey-island-990)
(VICE, 2015). Primary.

* Puzzles are one reason players go on, but mostly they go on because they
  care about the characters and the story.
* When the character wants something the player doesn't yet care about,
  small rewards in play can close the gap.
* A clue should help without spoiling the puzzle, so writing it takes
  giving exactly enough.
* Lines must make sense whether or not the player has already done a given
  thing.
* One technique: put an obvious solution in plain view and make it fail,
  which sends the player round by a longer route.
* Not everyone likes being stuck, so being stuck has to be entertaining,
  mainly through humour. Fans of the genre accept being stumped for the
  pleasure of finally working it out.

## Josh Mandel, "AMA About Sierra!" (2025)

[Adventure Game Hotspot forum](https://community.adventuregamehotspot.com/showthread.php?pid=403).
Primary: his answers to questions.

* Chain-reaction puzzles, a habit from the days of text adventures, work
  only when particularly clever and very generously clued.
* Mazes are played out; keep one only if it is extremely clever, strictly
  logical and well clued.
* Boredom is the biggest sin, worse than frustration. A game should have
  no dead spots; every minute deserves scrutiny.
* He has few hard rules, and is tempted to break any he is given.

## Al Lowe, interview (2026)

Roar Granevang, [Spillhistorie](https://spillhistorie.no/2026/02/06/interview-with-sierra-veteran-al-lowe/)
(2026). Primary; it says little about puzzle craft.

* Many deaths in Sierra games came from designers not knowing what players
  would try.
* From around the third *Larry* game he offered an immediate way back to
  life, which he found much friendlier.
* The games were about thinking things out, not shooting.

## Where they disagree

* **How hard, and whether being stuck is part of the pleasure.** Schafer:
  being stuck is part of it, if it is entertaining. Gilbert (1989):
  challenge must not cost the player's patience; Gilbert (2014) and
  Grossman take cruelty and linearity as the enemy, not difficulty.
  Mandel: frustration beats boredom. Plotkin, quoted by Nelson: lean
  towards easy. Short and Maher: hard is not unfair, and hard puzzles can
  be excellent when they teach gradually or are optional.
* **Hints.** Gilbert: optional, in the world, with some friction, knowing
  hardcore players will object. Jensen: the lack of hints is part of why
  the *Gabriel Knight 3* puzzle was so hard. Schafer: clue just enough.
  Nelson: hints that don't need explaining afterwards. Kim: a puzzle that
  looks bounded keeps people trying on their own.
* **Lateral thinking.** Adams condemns the extreme kind, and equally
  puzzles that allow none. Fernández-Vara thinks lateral puzzles probably
  the most effective, as long as they follow a logical path. Gilbert: make
  sense, not obvious. They place the limit differently: Adams at what is
  plausible in the world's own terms, Fernández-Vara at whether some route
  of insight leads there, Gilbert at whether the solution seems obvious in
  hindsight.
* **Trial and error.** Gilbert, Nelson's manual and Adams reject it as the
  required route. Fernández-Vara defends it as a way to explore a
  simulation and objects only when it is the only way through. Nelson's
  *Craft* grants that a one-shot trial guided by common sense can be fair.
* **More than one solution.** Nelson and Adams want some puzzles to have
  several. Fernández-Vara notes that adventure puzzles usually have one,
  and sees that as what lets them fit a story, by bringing the world to a
  known state. Short: several and partial solutions help fairness.
* **Red herrings.** Nelson accepts a few, clued or plausible, and his
  manual uses them to break the one-object-one-puzzle habit. Maher counts
  junk clutter and misleading scenery among the sins. Read together, an
  unused object that belongs where it is passes; scenery that misleads
  does not.
* **Comedy as licence.** Fernández-Vara: a wild puzzle may suit a comedy
  but not a serious game, so tone is part of fairness. Maher: comedy never
  excuses unfairness. Bates: in a comedy, odd attempts deserve more
  reward.
* **The *Gabriel Knight 3* puzzle.** Wolpaw, and Gilbert in 2004: that
  kind of puzzle killed the genre. Jensen: the criticism is overblown.
  Fernández-Vara: the fault was that nothing in the world set it up and it
  broke the tone, not its length.
* **Time.** Gilbert: bend timed puzzles to dramatic timing. Nelson's
  manual: long stages or times of day rather than exact turns.
  Fernández-Vara and Adams: time limits push towards trial and error
  unless there is time to reason from the clues.
* **Linear, wide or narrow.** Gilbert: linear is the worst kind. Nelson:
  very wide games feel unrewarding and narrow ones can be easy, so a middle
  course. Maher: do-or-die chokepoints work in moderation when they belong
  to the story.
