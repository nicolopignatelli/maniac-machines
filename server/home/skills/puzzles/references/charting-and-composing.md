# Charting and composing puzzles

What adventure-game designers say about planning a whole game's puzzles:
the dependency chart, the documents that carry a design, and how puzzles
are arranged across a game, its story and its characters. In our words,
with where each point comes from. Pages online are given by their link;
design documents whose copies online may not be authorised are cited by
title and date only. Where the sources disagree, the last section says so.

## Ron Gilbert, "Puzzle Dependency Charts" (2014)

[Grumpy Gamer](https://grumpygamer.com/puzzle_dependency_charts/).
Primary: the designer on his own method.

* A chart is a graph of every puzzle in a game and every step each one
  takes. A node is a puzzle or a step of one; a line joins it to the nodes
  it needs.
* It records what depends on what, not the order of play. Steps that don't
  need each other have no line between them; two steps that a later one
  needs both sit side by side and both feed into it.
* Story beats stay off the chart unless a puzzle needs them to be solved.
* He builds backwards from the end of a puzzle chain, not from the end of
  the game: start from a goal the player has, ask what it needs, add those
  needs and any steps parallel to them, and keep going back.
* The shape he wants is a run of small diamonds: a solved puzzle opens two
  or three new ones, which close again to a point that opens the next set.
* He designs in acts, each closing on a bottleneck. It gives players a
  sense of completion, lets them put aside what they learned, and lets the
  inventory be trimmed.
* The chart shows where a design turns linear, which he counts the worst
  fault of all, and where it offers too many choices at once, which is
  also a fault.
* A flowchart helps someone solve a game; a dependency chart helps someone
  design one.
* Maniac Mansion had no chart, and he says it shows: dead-end puzzles,
  uneven flow, too many bottlenecks. The charts came just before or during
  Indiana Jones and the Last Crusade, with much from David Fox and Noah
  Falstein, and on Monkey Island he used them for all the puzzle design.
* Lucasfilm drew them in project-scheduling software. He recommends
  OmniGraffle, which lays the graph out by itself as nodes are joined, and
  used Graphviz, which draws from text, on a later game.

## Ron Gilbert, "Why Adventure Games Suck And What We Can Do About It" (1989)

Written while he designed Monkey Island and published in *The Journal of
Computer Game Design* in December 1989 (per Jimmy Maher);
[reposted](https://grumpygamer.com/why_adventure_games_suck/) in 2004 with
a preface saying he no longer agrees with all of it. Primary: a designer's
manifesto.

* Frustration breaks the player's immersion: lost progress, dead ends,
  arbitrary trial and error. A rule may be broken for an artistic reason,
  never out of laziness.
* The player should learn the final goal early (it may change on the way),
  and the first sub-goal too, often from a character. That first step is
  what hooks them.
* A careful, observant player should be able to finish without dying or
  saving. Danger is survived by cleverness; death may serve drama, but not
  be how the player learns what to avoid.
* The player should meet a problem before its solution.
* Never require an item the player can no longer go back for: give it a
  use straight away or hint at its later one.
* Each solved puzzle should bring the player closer to the story or to the
  goal at hand; puzzles that don't waste their time.
* To find plot holes, retell each path through the game as a story. A
  character acting on what they couldn't know is a hole.
* Steady rewards keep the player feeling they are getting somewhere: new
  places, new characters, twists.
* Timed events should be forgiving and watch for what the player means to
  do, so that most players (he guesses about 80%) make it just in time.
* A solution should make sense afterwards, and what unlocks something
  should be logically tied to it.
* Read what the player is trying to do and help them do it.
* Don't shut the player in with one small closed set of puzzles after
  another; prefer large connected areas with several puzzles open at once.
  What happens can depend on the order in which things are met.
* Saving should be only for stopping and resuming. He argued for shorter,
  tighter games, of four to five hours, without padding puzzles, and hoped
  in the long run for less puzzle-solving and more storytelling.

## Ron Gilbert, Thimbleweed Park development blog (2015, 2017)

With Gary Winnick and David Fox: "[Maniac Mansion, The Cave and Thimbleweed Park](https://blog.thimbleweedpark.com/maniac_the_cave_thimbleweed.html)",
"[Story Layout](https://blog.thimbleweedpark.com/story_layout.html)",
"[Taming the Design](https://blog.thimbleweedpark.com/taming_the_design.html)",
"[Not A Postmortem](https://blog.thimbleweedpark.com/not_a_postmortem.html)",
"[Maps and Puzzles](https://blog.thimbleweedpark.com/maps_and_puzzles.html)",
"[More Maps and Puzzles](https://blog.thimbleweedpark.com/maps_and_puzzles2.html)",
"[Pass One Of Act 2 Puzzles](https://blog.thimbleweedpark.com/act_2_puzzles.html)",
"[Modernizing](https://blog.thimbleweedpark.com/modernizing.html)",
"[Act 1, 2 and 3 Combined Puzzles](https://blog.thimbleweedpark.com/act_123_puzzles.html)",
"[Almost Final Puzzle Dependency Charts](https://blog.thimbleweedpark.com/final_puzzles.html)" (2015)
and "[Whiteboards](https://blog.thimbleweedpark.com/whiteboards.html)" (2017).
Primary: a design journal kept while making the game, which he warns
shows thinking that may change.

* The order of work, after a day-long brainstorm from a bare premise: what
  each playable character wants and why they are there; one place where
  the climax happens, which each has a different reason to reach (as in
  Maniac Mansion, where all the kids are after the same rescue);
  characters made distinct in goals and methods; a linear story in the
  form of a walkthrough, about seven pages, with each puzzle left as a slot
  that states only the outcome it must bring about; then many dependency
  charts. Filling the slots took months.
* That rebuild fixed puzzles that were fun on their own but didn't support
  the story.
* Motives may differ but must join one larger story. The characters'
  stories converge, then part again for the epilogue, each carrying its
  own moral under one theme. The two detectives work together but distrust
  each other, which deepens the mystery.
* The opening is a short stretch of three or four rooms as the detectives,
  which teaches the interface through exploration, with no tutorial. The
  other characters come in as people mention them, each with a short
  playable flashback, after which the player can switch to them.
* All five characters are always in play and none is optional; the player
  decides how to share time among them. The main story has three acts, the
  third leading to the ending. Each character has three acts too: the
  first told in their flashback, the second required and tangled with the
  main story's second, the third optional. No character's story can be
  finished alone.
* Play goes on after the main ending; once every character's story is
  done, a short playable epilogue ties them together. He expects dedicated
  players to go on and casual ones to stop at the main ending.
* Several endings without replays: he weighed giving every ending in one
  run (which he felt cheapens what an ending means), framing endings as
  flashbacks or possibilities, and letting players skip what they had
  already played (unsatisfying). In Maniac Mansion and The Cave, seeing
  every story meant playing again.
* No deaths and no dead ends. Maniac Mansion's came from ignorance, not a
  decision.
* He charted each act on its own while designing it, as easier to edit,
  and joined the charts into one chart of the whole game once every act
  was charted.
* Some puzzles begin in one act and are only finished in a later one, so
  that something met long before pays off in a moment of realisation.
* Players don't want easy games; they want clear goals, and a game can be
  hard and clear at once. Difficulty made by withholding information is
  poor design. State goals, repeat them, and reward their completion
  inside the fiction; casual-game reward systems patronise.
* Hints come through the game, not a hint system: characters notice time
  passing, and conversations give more once things have moved on.
* A puzzle only one character can solve is fine if there is a reason why
  that one can and another can't (in a comment).
* They mapped every room and joined them; the whole map showed rooms
  bunching up and choke points. The world should open gradually as puzzles
  are solved, so early players aren't swamped. They worked to a target
  room count and trimmed rooms that were redundant, dull or tied to cut
  puzzles.
* Rooms or puzzles first: either. A place can spark a puzzle; a puzzle can
  need a new room. Mapping long without puzzles risks a pointless world.
* Every room needs a purpose: an object, a puzzle, a story character, or
  world and mood. Rooms only passed through, or with one small purpose,
  are candidates to cut, and can come back if they find a use. A late
  brainstorm looked for puzzles to give purposeless rooms a use, with half
  success; the rest would be cut.
* Each act had its own chart, for easy editing, merged later. When the
  chart of all acts grew too cluttered he restarted with act 1 alone, and
  liked its diamond shape: small at the start, branching into parallel
  puzzles, converging at the end. The main story was charted first, then
  the characters' side stories, coloured per character.
* Boxes in red mark puzzles not yet designed, whose outcome is known but
  not their method; each is expected to grow into several boxes, some of
  them parallel. Unconnected nodes are puzzles begun in an earlier act, or
  parts still waiting for bridging puzzles. A box can be a trivial step.
* Dependencies cross acts: a puzzle begun in one act can finish in a later
  one, so a step done early pays off two acts on. An object used in two
  places gets two lines, and both are right.
* Left off the chart: alternate solutions (possible but not worth it,
  since they make the chart useless; they are added during development,
  too many make a game feel unfocused, and easy ones overshadow the main
  path), and optional chains per character in a first pass. A flashback
  is a single node with its own separate chart.
* He reads a chart as a picture, judging the structure without reading the
  boxes, and wants one that looks right as a picture.
* Chart size is only a rough guide to play length; the chart can't
  predict play time, and playtesting decides.
* The side stories are mostly optional, and how much of each is required
  differs per character. About 90% of them can be done before the finale;
  their last steps need the main story finished, so each one's end works
  as an epilogue.
* He over-designs and then cuts, since cutting is easier than adding in a
  hurry. Tasks are ranked: essential, needed but open to simplifying, nice
  to have and likely cut. The ranks change over time.
* Charts are for understanding a design's complexity; he doesn't keep them
  current unless a publisher's milestone asks. A design document kept
  current shows the finished game, not how it began. Early design is
  partly wrong: try things, then adjust.
* One stage, gathering evidence, felt like an arbitrary jumble that would
  leave players lost. A device that asks for specific items gave it focus,
  for players and for the design sessions. Over-scoped pieces were cut;
  each whiteboard was photographed before it was erased.

## Ron Gilbert on Monkey Island

"[Stuff and Things and Monkey Island](https://grumpygamer.com/stuff_and_things_and_monkey_island/)" (2009, updated 2022);
"[Monkey Island Design Notebook #1](https://grumpygamer.com/monkey_island_design_notebook1/)",
"[More Tales From The Monkey Island Design Notebook](https://grumpygamer.com/monkey_island_design_notebook2/)",
"[Even More Monkey Island Design Scribbles](https://grumpygamer.com/even_more_monkey_island_design_scribbles/)"
and "[Monkey Island Design Scribblings](https://grumpygamer.com/monkey_island_design_scribblings)" (2014),
of whose notebook scans only the captions could be read;
"[Return to Monkey Island Dev Diary](https://grumpygamer.com/dev_diary/)" (2020). Primary.

* Monkey Island had no formal design document: only one large, complete
  dependency chart on his wall, now lost, and notebooks of notes, ideas
  and room sketches.
* The game is mostly open, with two big choke points where the puzzles
  become self-contained, put there on purpose to give the player a break
  and one area to focus on.
* He calls one puzzle weak and linear: rushed in, and left because the
  game already felt long.
* For him a design starts with a map.
* Puzzles feel connected when characters are introduced before they are
  needed.
* From the notebook captions: getting the main flow right is critical, and
  creation is messy, full of turns and dead ends. He regrets keeping a
  later game's design in an editable online document, because the record
  of the process was lost, and means to go back to paper.
* On Return to Monkey Island the first real design meeting set the core
  puzzles of act 1, and the act 1 chart was begun the next day.

## Ron Gilbert, a postmortem and an interview

His GDC 2011 postmortem of Maniac Mansion, reported by Christian Nutt,
"[Ron Gilbert's odd collection of Maniac Mansion memories](https://www.gamedeveloper.com/console/gdc-2011-ron-gilbert-s-odd-collection-of-i-maniac-mansion-i-memories)" (2011), secondary;
interviewed by Mike Minotti for [GamesBeat](https://gamesbeat.com/ron-gilbert-on-thimbleweed-park-what-made-adventure-games-great-and-vr-skepticism/) (2016), primary.

* Maniac Mansion had seven kids, any three chosen, each with their own
  abilities and so their own puzzles and endings. He called the result a
  mess and a mistake; they thought of cutting to three or to one, and in
  hindsight he thinks keeping seven was right.
* It had no design document: a paper map under an acetate overlay and a
  list of characters and their abilities.
* Any object could be used with any other, unique items could be lost or
  never picked up, and unwinnable states were easy to reach: naive, not
  cruel.
* Players now want puzzles that make sense: hard, but not obscure. They
  want to know they are on the right path without being led around.
* Puzzles move the story forward. Adventure games slowly open up large
  worlds; he finds episodic games too linear.
* Thimbleweed Park has two modes: a standard one for exploring and seeing
  the story, and a hard one for the full game.

## Ron Gilbert and Gary Winnick, Maniac Mansion proposal (Lucasfilm Games, 7 February 1986)

With Gilbert's comments on [posting it](https://grumpygamer.com/maniac_mansion_design_doc/) (2014).
Primary: a pitch document.

* A pitch passed round the group to gather feedback and enthusiasm,
  written before there was a real design, screens or code. Ideas change a
  lot between concept and finished game, and creative work should be
  messy (his 2014 comments).
* Its sections: introduction, the object of the game, look and feel, the
  screen, several characters, the interface, candidate verbs, puzzle
  solving, no time limit and no death, audience.
* The object of the game takes one or two sentences.
* No character can be hurt or die; bad events become setbacks.
* The game is framed as one large puzzle made of hundreds of small ones,
  most to be solved in a set order, with always several ways to do
  something and clues given visually.
* Then a numbered list of about twenty puzzle ideas, each a sentence or
  two: an obstacle or situation, then the solution or what follows,
  sometimes what a character's traits allow. No fields and no dependencies
  yet.
* No time limit, so the player can think: a decision made in a hurry rests
  on gut reaction rather than logic.

## Lucasfilm Games, Monkey Island game flow (1990)

A production document under the game's working title, its author not
stated, released by Aric Wilmunder from his own copies. Primary.

* A step-by-step breakdown: one ordered list of player goals, each a
  one-line heading in the form of an order (do this, find that, reach
  there), then a short paragraph on the situation and obstacle, where
  things are, what the player sees or learns, the solution, and sometimes
  what is still undecided.
* Linear, unlike a chart, and it carries tuning notes: what share of the
  game a stretch should take, how many times a loop repeats, where dying
  should be hard.
* The game it describes is far from the one that shipped: a first flow
  changes a great deal.

## Tim Schafer and others, Grim Fandango Puzzle Document (LucasArts, first draft 30 April 1996)

By Schafer, Peter Tsacle, Eric Ingerson, Bret Mogilefsky and Peter Chan;
held by the [Video Game History Foundation](https://gamehistory.org/gallery/grim-fandango-puzzle-design-document/).
With Schafer on its release, "[Schafer releases Grim Fandango puzzle document](https://gamedeveloper.com/game-platforms/schafer-releases-i-grim-fandango-i-puzzle-document)" (2008),
and [Andrew Plotkin's note](https://blog.zarfhome.com/2008/11/grim-fandango-puzzle-design-document) (2008). Primary.

* About 72 pages, arranged by the game's large chapters, its years. Each
  chapter opens with its cast, one line per character; a chart of its
  puzzle structure in boxes and connections; and a map of its locations.
* Then puzzle entries numbered across the whole game, about 80, with the
  cut-scenes placed between them. Each has a number and a name, the setup
  as the player meets it, and the solution. There are no separate fields
  for items, hints or rewards; designer notes sit inline.
* Captions beside the chart teach how to read it: every puzzle must be
  solved, but boxes side by side can be worked on at the same time. Groups
  are marked as linear chains or as non-linear groups of chains, and the
  non-linearity grows as the game goes on.
* Two puzzles that could be done in either order were drawn in sequence,
  knowingly, to keep the chart tidy.
* A note on an early puzzle says its payoff comes some sixty puzzles
  later: the entries track setup and payoff across the game.
* The last puzzle wasn't designed yet when the document was written
  (Plotkin).
* Schafer in 2008: content was cut to finish on schedule, and rereading
  it, he found some puzzles obscure and even mean.

## Tim Schafer, interviews and a talk

Interviewed by Celia Pearce, "[Game Noir](https://www.gamestudies.org/0301/pearce/)" (2003);
by Tim Turi for [Game Informer](https://gameinformer.com/games/broken_age/b/pc/archive/2013/04/27/double-fine-talks-adventure-game-mechanics-and-kickstarter) (2013)
and Ben Hanson for [Game Informer](https://www.gameinformer.com/b/features/archive/2015/06/25/afterwords-broken-age.aspx) (2015);
by [Mike Diver](https://vice.com/en/article/tim-schafer-discusses-grim-fandango-and-monkey-island-990) (2015). Primary.
His GDC Next 2013 talk, reported by Kris Graft,
"[Adapting the adventure game genre for the modern day with Broken Age](https://gamedeveloper.com/design/adapting-the-adventure-game-genre-for-the-modern-day-with-i-broken-age-i-)" (2013). Secondary.

* Story is mostly motivation: players push through hard puzzles because
  they want to see the characters through.
* When what the character wants and what the player cares about differ,
  small bribes bring them together, such as a character who gives the hero
  something useful early so the player wants to rescue her. The gap
  between the two can be interesting in itself.
* Story shouldn't feel apart from play: short cut-scenes, and level design
  that tells small stories.
* Write from each character's point of view so none turns into a plot
  device. On Full Throttle he charted what one side character was doing in
  each state of the game.
* Projects often start from a world or an image, not a mechanic.
* A hint must help without ruining the puzzle, so hint lines are worded
  with care. Dialogue has to make sense whatever the player has done.
* A good puzzle (GDC Next): a clear obstacle; a clear motive, something on
  the other side the player badly wants; failed tries that give feedback
  and hints; reward for getting close; an insight rather than confusion,
  with a reasonable solution; and it stays in the memory. Complaints about
  puzzles are complaints about bad ones. Broken Age's were refined in
  playtests several times a week: not every puzzle can be perfect, but the
  worst can be taken out.
* On Broken Age (2013) he doubted the game should have puzzles at all,
  since they can block the story's flow, and kept them because backers
  wanted them. Well-made puzzles make being stuck fun by encouraging the
  player. Backtracking is acceptable when travel is quick. He wants players
  to want to slow down, without forcing a pace on them.
* Its split into two acts came from the story, which turns naturally in
  the middle; the ending was planned before act 1 shipped. Act 2's puzzles
  were made harder at backers' request, and he wanted some to need notes
  on paper (2015).
* Being stuck must be made entertaining, and not everyone likes it: that
  is the genre's challenge. In Monkey Island humour carried players through
  puzzles built to defeat the obvious answer. The remaster kept the order
  of the puzzles (2015).

## Noah Falstein

GDC 2013 talk "The Arcane Art of Puzzle Dependency Diagrams", known from
its [session listing](https://gdcvault.com/play/1017978/The-Arcane-Art-of-Puzzle)
and two reports: Frank Cifaldi, "[The technique LucasArts used to design its classic adventure games](https://www.gamedeveloper.com/design/the-technique-lucasarts-used-to-design-its-classic-adventure-games)",
and Ian Adams, "[GDC 2013: Monday](https://gamedeveloper.com/design/gdc-2013-monday)" (2013). Secondary.
Interviewed by Gunnar Lott for [Stay Forever](https://www.stayforever.de/indiana-jones-and-the-fate-of-atlantis-a-conversation-with-noah-falstein/) (recorded 2019, published 2021),
and his rule "[Provide Clear Short-Term Goals](https://cs.kent.ac.uk/people/staff/saf/patterns/gallery/short-term-goals.html)",
from his 400 Project column in *Game Developer* (March 2002). Primary.
With Hal Barwood, as reported in Jill Duffy, "[GDC: Rules Worth Breaking](https://gamedeveloper.com/design/gdc-rules-worth-breaking)" (2006). Secondary.

* The chart reduces a game's story to objectives and solutions, locks and
  keys. Keep story out of it, and show the lock and the key without saying
  how the key is found (GDC 2013).
* Cut story hard, then cut more (Barwood, as quoted there); the chart
  helps trim the story to what players need to care about the challenge.
* Work backwards from the climax: build the ending first, then work out
  what the player must know or have to reach it.
* Make the chart branch, so a stuck player has other things to do: branch
  out, then narrow to clear gates that need everything before them. A
  purely linear design is easy to build, but one weak link blocks
  everything and the player has no say. Overall: linear, with branching
  stretches.
* A section that is too easy can be lengthened by splitting its key into
  pieces found apart, or by adding prerequisites; one that is too hard can
  be eased with alternative solutions or extra things to do. Both work and
  both cost.
* When stuck on the story, switch to the play, and the other way round.
* Any challenge counts as a puzzle, a boss or a level requirement
  included.
* He calls the charts a way to structure game and story together. On Fate
  of Atlantis he and Barwood spent months sketching on paper, with charts
  (2021).
* Fate of Atlantis splits into three paths by style of play (action,
  puzzles, dialogue), so players can avoid what they dislike, after
  complaints that the previous game forced fights on players who wanted
  puzzles. A location is reused across paths by meeting it at different
  moments of the story, which costs about twice a single path, not three
  times.
* He thought five to ten hours the ideal length. Mazes are cheap to build
  and stretch play time, and many players find them tedious.
* Always make the player's short-term objective clear. This rule beats
  exploration and discovery, since the player discovers the means, not the
  goal, and beats an enticing long-term goal. In Fate of Atlantis
  supporting characters hand over each next goal (2002).
* Not every problem has a solution: one that can't be fixed can be cut
  (Barwood, 2006).

## Designers in conference (1990)

Jimmy Maher, "[Adventure-Game Rock Stars Live in Conference](https://www.filfre.net/2018/02/adventure-game-rock-stars-live-in-conference/)" (2018),
a CompuServe transcript he edited and rearranged. Primary, edited.

* Roberta Williams sets the difficulty at the start, from the audience.
  Gilbert's games come out longer and harder than he meant.
* Meretzky and Berlyn put easy puzzles first, middling ones in the
  middle and the hardest at the end.
* Meretzky and Falstein both give 50 to 100 rooms as about right.
* Falstein puts several solutions on puzzles that would otherwise stop
  players and keeps the rest easy. Lebling thinks alternate solutions
  mislead, since players always find the easy one first.
* Bob Bates and the Coles want puzzles tough but fair, with their hints
  somewhere in the game. The Coles reject puzzles that are a matter of
  guessing what the designer thought, and want puzzles that move the story
  on.

## Joshua Weinberg, "Puzzle Dependency Graph Primer" (2016)

[Game Developer](https://gamedeveloper.com/design/puzzle-dependency-graph-primer),
from his GDC 2016 talk. Secondary: a practitioner analysing LucasArts
games.

* A puzzle is anything that produces or consumes a dependency: an item,
  access to a room, a character's behaviour. Nodes are puzzles; edges are
  dependencies, often labelled with what they pass on.
* The graph must have direction and no cycles: a cycle is a need that can
  never be met.
* He lays it out top-down in layers, each node in the earliest layer its
  needs allow; the layers show where play can branch.
* A puzzle that needs many things closes branches, perhaps where a thread
  of the plot resolves; one that opens many makes branching.
* Any topological order of the graph is a valid order of play; a layer of
  n parallel puzzles can be played in n! orders.
* Everything upstream of a puzzle is what the player is sure to have done
  by then, and the writing for that puzzle may assume only that.
* Branching avoids stalls but makes the story harder to write.
* Layered views of the games he analysed show a linear opening, a dense
  non-linear middle and a linear close. He also tried simulating play
  time.
* He prefers "graph" to "chart" and recommends yEd, listing Tulip and
  Graphviz too; Visio and OmniGraffle, he says, lack layout algorithms. He
  proposes no rules and doesn't discuss bottlenecks or dead ends by name.

## Marcus Bäumer, "Designing puzzles for adventure games" (2015)

[Game Developer](https://www.gamedeveloper.com/design/designing-puzzles-for-adventure-games-analyzing-monkey-island-2-puzzle-dependencies-and-balancing).
Secondary: a practitioner applying Gilbert's method to Monkey Island 2.

* He colours nodes by kind: collecting, combining items, using items on
  characters, acting on the place or a character.
* For a chapter he counts rooms (all, already known, locked at first),
  characters, and items per parallel line.
* Part 2 opens with a short, easy, closed stretch, then fans out into four
  nearly independent lines of about nine or ten items each, with a few
  deliberate links between them. Most lines pass through one shared
  location; within a line, separate actions converge on a later puzzle.
* The game nudges the player toward the intended hub, and a player who
  goes elsewhere first loses time.
* His advice: start easy and closed; keep parallel lines mostly
  independent and comparable in difficulty and in their counts of items,
  rooms and characters; link lines only on purpose; spread the kinds of
  puzzle evenly; remember that walking and talking add to the load; take
  the counts as rough guides.

## Clara Fernández-Vara, GDC Online 2010

Reported by Leigh Alexander, "[Making puzzles and writing work together](https://www.gamedeveloper.com/design/gdc-online-making-puzzles-and-writing-work-together)" (2010).
Secondary: a report of her talk.

* A puzzle aims at the player's insight, the pleasure of feeling clever,
  not at the designer's showing off.
* Because a puzzle has one solution, it brings the player to a set state
  of affairs. That is why puzzles and writing work together, and why
  writers and designers should plan puzzles together.
* Puzzles unrelated to the story are interruptions; the best open a wider
  way into the story or the world.
* The puzzle must be fair, so that even a solution given away still gives
  insight.
* Three patterns: key information in plain sight but disguised; an
  analogy linking two pieces of information; pieces combined into
  something new.
* Checks: is what's needed in the world, not in outside expertise? Does it
  rest on wordplay bound to one language? Does solving it make something
  meaningful happen? How specific are the clues, how far apart, and can
  the player go back to them? Is anything hidden so well the player gets
  stuck? No pixel-hunting.

## Dave Grossman

Interviewed by Frank Cifaldi for [Game Developer](https://www.gamedeveloper.com/game-platforms/feature-i-sam-max-i-s-dave-grossman-on-design) (2006, an extract)
and Jon Håvard Gundersen for [Spillhistorie](https://spillhistorie.no/2025/05/23/a-conversation-with-dave-grossman/) (2025);
on Return to Monkey Island with Gilbert, for [Lucasfilm.com](https://www.lucasfilm.com/news/the-creators-team-behind-return-to-monkey-island-talk-storytelling-game-design/)
and [Game Developer](https://gamedeveloper.com/design/return-to-monkey-island-ron-gilbert-dave-grossman-writing-design) (2022). Primary.
A PAX 2007 panel with Gilbert and Fox, reported by Brandon Sheffield and Brandon Boyer, "[Grossman, Gilbert, Fox talk modern-day storytelling](https://www.gamedeveloper.com/game-platforms/pax-grossman-gilbert-fox-talk-modern-day-storytelling)" (2007);
a GDC Online 2011 talk, reported by Kris Graft, "[Using the hand of fate in game design](https://gamedeveloper.com/design/gdc-online-using-the-hand-of-fate-in-game-design)" (2011);
and Jimmy Maher, "[Day of the Tentacle](https://www.filfre.net/?p=3960)" (2019), quoting him from interviews. Secondary.

* On Monkey Island little had to be decided in advance, which left room to
  grow ideas in production. A sequence worked on for a week or two that
  wasn't working was replaced by a half-joking idea, which Gilbert had
  mocked up quickly (2006).
* Designing puzzles means making many ideas and throwing most away. They
  cut the number of characters early because of all the combinations
  (2025).
* He sees joining logic to story as engineering. The player is the one
  character the designer doesn't control, and the one to entertain, not
  oneself (2025).
* An adventure game doesn't feel like a tunnel because the things to do
  aren't ordered by cause and effect: the player picks the order, so the
  walls stay out of sight (PAX 2007; Gilbert called it an illusion of
  creativity). A major branching choice makes two games for the price of
  one. What matters most to him is not interrupting the story, and he
  avoids making players reload.
* A sandbox easily turns into a desert; too much authorial control turns
  play into watching. Which elements the author shapes matters more than
  how much: space can direct the player (a single bridge) or lure them (a
  distant tower). Monkey Island is a heavy authorial hand that works
  (2011).
* Play is proactive: the player sets the pace, and the challenge is
  working out what to do. Most of the storytelling is built around
  puzzles; Gilbert adds that adventure games are about puzzles grown from
  the story, not abstract ones (2022).
* On Day of the Tentacle (Maher): the team aimed hard at non-linearity
  without foreseeing it could go too far, into paralysis. The right point
  lies between too much to do, where the player is lost, and too little,
  where they feel railroaded, with enough to think about, some
  accomplishments and new challenges.
* Of every puzzle they asked how the player was meant to work it out, and
  watched playtesters for where they got stuck. They wrote responses for
  failed actions.
* Maher's own account: the fixed trio was chosen over Maniac Mansion's
  selectable party for cost and complexity. Switching among three
  characters in three settings lets a stuck player work elsewhere while a
  problem settles in their mind. Puzzles cross the time periods, an act
  in one era setting up a solution in another, and items pass between
  characters. There are no sudden deaths and no dead ends.

## Jimmy Maher on Monkey Island and Grim Fandango

"[Monkey Island (or, How Ron Gilbert Made an Adventure Game That Didn't Suck)](https://www.filfre.net/2017/03/monkey-island-or-how-ron-gilbert-made-an-adventure-game-that-didnt-suck)" (2017)
and "[Grim Fandango](https://www.filfre.net/2024/11/grim-fandango)" (2024), *The Digital Antiquarian*.
Secondary: a historian's account and critique.

* He reads the heart of Gilbert's manifesto as designing as if saved games
  didn't exist, aimed at two targets: items that can be missed and death
  as a teacher. Lucasfilm went further than the text: dying became
  impossible, and so did being locked out of winning, since needed items
  stay reachable.
* Monkey Island has four chapters, each open inside itself: the player
  solves its puzzles at their own pace and in their own order. The three
  trials of the first island run in parallel, and the pirates notice
  progress and drop hints when the player returns.
* Grim Fandango has four acts for the four years of the journey, each
  nearly a game of its own. His critique: the puzzles drain the story's
  momentum; they are often convoluted, the goals rarely stated, the hints
  too obscure and given only once. He blames crunch and too little outside
  playtesting, and contrasts the explicit task lists of The Curse of
  Monkey Island. Schafer's remaster commentary, as he reports it, admits
  not knowing how players were meant to solve one puzzle.

## Jane Jensen

Interviewed by Alistair Wallis, "[Playing Catch Up](https://www.gamedeveloper.com/game-platforms/playing-catch-up-i-gabriel-knight-i-s-jane-jensen)" (2007),
and Jack Allin for [Adventure Game Hotspot](https://adventuregamehotspot.com/2023/04/14/an-interview-with-jane-jensen/) (2023). Primary.
David Craddock, "[Hunting Shadows](https://gamedeveloper.com/design/hunting-shadows-the-making-of-gabriel-knight)" (2015). Secondary.

* She writes the plot first, and the puzzles fall naturally into its
  structure. She knows where puzzles will go while writing, but the story
  is the focus.
* Then she breaks it down into a game design, adding structure for
  locations, puzzles, inventory items and dialogue topics.
* She calls herself a far more detailed story designer than Roberta
  Williams.
* She chooses stories that will give good puzzles: purely inner stories
  don't make games, and investigations work well. She pictures locations,
  and sometimes puzzles, while the story develops (2023).
* In Craddock's account, Gabriel Knight has ten chapters, each a new day,
  and a day ends only when its conversations, items and puzzles are done,
  so the player can't move on unready and get stuck later.

## Bob Bates

Interviewed by Gunnar Lott and Christian Schmidt for [Stay Forever](https://www.stayforever.de/sherlock-riddle-of-the-crown-jewels-a-conversation-with-bob-bates/) (recorded 2020, published 2022)
and Philip Jong for [Adventure Classic Gaming](https://www.adventureclassicgaming.com/index.php/site/interviews/168) (2001). Primary.

* He designs by accretion: places, objects, historical details and puzzle
  ideas are linked up on a whiteboard, and he knew he was near the end
  when the links began to close.
* He names the state of a player who can no longer win without knowing
  it, and rules it out: in principle a player should get through the game
  without ever restoring. Rooms that shut the player in without a needed
  item break the rule; he apologised for such traps in his own game.
* His biggest lesson: don't put one of the hardest puzzles at the very
  start. He moved to taking care of the player.
* He prefers clues in layers, so the more a player explores the more help
  they gather. A riddle can leave a player with no way forward.
* Like a mystery story, the game must give the player all the information
  they need. No deliberate red herrings: players make their own.
* Puzzles must be fair and natural to their setting. Unfair ones, some of
  his own company's among them, drove players away and harmed the genre's
  market (2001).

## Al Lowe

His [design documents](https://allowe.com/games/game-designs.html) for
Sierra (1991 to 1998), of which *Torin's Passage* (1995) was read; and his
interview with Roar Granevang for [Spillhistorie](https://spillhistorie.no/2026/02/06/interview-with-sierra-veteran-al-lowe/) (2026). Primary.

* He posts the documents as a rough lesson for new designers. At some
  point in development he stopped updating the document and changed the
  code directly. The documents hold no dialogue, which he wrote later.
* *Torin's Passage* runs: design goals (tone, audience, genre conventions
  to follow); setting; story (setup, backstory, plot, theme, and an
  overall structure summing up each chapter and the cut-scenes between
  them); interface; characters by chapter, each with their role in
  puzzles; inventory by chapter; then each chapter in turn, opening with a
  map of its numbered rooms and a paragraph on its goal and how it ends,
  followed by a full walkthrough in steps, with what each room holds and
  what each action does; and help for players: prompts when idle, hints
  that cost points, an option to skip a puzzle.
* Sierra's deaths came mostly from not knowing what players would try and
  having no code to handle it; he also enjoyed mocking the player in death
  messages. Later games, from Larry 3 as he recalls, let a dead player
  choose to come back instead of restoring (2026).

## Josh Mandel

"[A Sierra Retrospective: Part 1](https://adventuregamers.com/article/a_sierra_restrospective_part_1_the_pioneers_of_adventure?cp=2)",
Adventure Gamers (updated 2017), quoting him and others. Secondary.
His posts in an [Adventure Game Hotspot forum Q&A](https://community.adventuregamehotspot.com/showthread.php?pid=336) (2025). Primary.

* At Sierra nobody went through a design pointing out its flaws and dead
  ends.
* After a game whose map turned out to have unconnected rooms, Sierra
  required every game to be storyboarded and fully mapped (producer
  Guruka Singh Khalsa).
* The worst sin is being boring: slow or dead stretches are inexcusable,
  given how many times a team goes over a game.
* Long chains of contraptions and mazes should go, unless unusually
  clever, beautifully logical and very generously clued.

## Lori and Corey Cole

Joel Couture, "[How Quest for Glory I's creators give players room to be themselves in Hero-U](https://gamedeveloper.com/design/how-i-quest-for-glory-i-s-creators-give-players-room-to-be-themselves-in-i-hero-u-i-)" (2018),
and an [interview with Corey Cole](https://advgamer.blogspot.com/2018/07/interview-with-corey-cole.html) (2018). Primary.

* Problems rather than puzzles, with as many reasonable approaches working
  as possible (Corey).
* The player should make the story through the way they play (Lori).
* A blocked obstacle can be left for another day in the game, or a
  character asked for help: nothing should stop the player enjoying the
  game, and as long as they play they can't lose (Lori).
* The limited hours and days are deliberate pressure (Corey).
* Write first, then graph some possible paths through the story; merge
  branches, or give the illusion of wide branching.
* Test puzzles on paper or cardboard, and prototype in an
  interactive-fiction tool before adding graphics.
* Be true to what the characters and story need, without letting ego get
  in the way.
* Lori leads on characters, story and dialogue; Corey on interactions
  with the world and on puzzles.

## Dave Gilbert (Wadjet Eye Games)

Hayden Dingman for [PCWorld](https://www.pcworld.com/article/406095/how-wadjet-eyes-unavowed-weaves-modern-design-into-a-gritty-point-and-click-adventure.html) (2017);
Joel Couture, "[Road to the IGF: Unavowed](https://www.gamedeveloper.com/game-platforms/road-to-the-igf-wadjet-eye-games-i-unavowed-i-)" (2019);
his "[Postmortem: The Blackwell Convergence](https://gamedeveloper.com/game-platforms/postmortem-wadjet-eye-s-i-the-blackwell-convergence-i-)" (2009);
his [interview with articy](https://www.articy.com/en/interview-dave-gilbert/) (2019)
and one with Pocket Gamers (2017). Primary.

* He builds from characters and asks of each scene how to make it more
  interesting. Puzzles come second to a story that responds, and he puts
  one in only when it arises naturally.
* A player gets stuck only if they want to; the fun is in the game
  responding and in being immersed, not in being stuck.
* In Unavowed, who the player brings along changes how every obstacle is
  passed, so each mission is designed five times. The structure runs
  linear for a while, then opens to several places in any order, then
  turns linear again.
* He weighs immersion and interactivity above puzzles, and leaves control
  with the player whenever he can.
* Choices should pay off in small ways and never cut players off from
  content. Several endings risk telling players they played wrongly.
* Puzzles built on the Blackwell heroine's shyness frustrated players, so
  the third game built obstacles on her strengths instead.
* He cut an unintuitive mechanic for combining clues: a more fun game
  mattered more than a harder one. Some critics and players felt it made
  the game too simple.

## Where they disagree

* **Where the charts began.** Gilbert (2014): Maniac Mansion had none;
  they came around the Last Crusade, shaped by Fox and Falstein. The GDC
  2013 listing, its reports and Falstein in 2019 credit Gilbert with
  making them for Maniac Mansion. Gilbert's post is the designer's own
  account.
* **Backwards from what.** Gilbert: from the end of each puzzle chain, not
  of the game. Falstein: from the climax. Thimbleweed Park started higher,
  from what the characters want, a shared place for the climax and a
  walkthrough with open slots, and charted last.
* **Story in the chart.** Gilbert keeps story off unless a puzzle needs
  it; Falstein in 2013 keeps it out entirely, yet in 2019 calls the charts
  a way to structure game and story together; Weinberg derives from the
  graph what the writing may assume. These are different uses of one tool
  more than contradictions.
* **Story or puzzles first.** Jensen writes the plot first and lets the
  puzzles fall in. Gilbert wrote Thimbleweed Park's story first, then
  rebuilt it because the puzzles didn't serve it. Bates builds by
  accretion of places, objects and puzzles. Schafer starts from a world or
  an image. The Coles write first and graph paths after. Dave Gilbert puts
  characters and a responsive story above puzzles.
* **Map or puzzles first.** Gilbert in 2009: a design starts with a map.
  In 2015: either way, with a warning against a world without puzzles.
  Thimbleweed Park grew both side by side.
* **Whether puzzles carry the story or stall it.** Gilbert (1989, 2016)
  and Grossman (2022) treat puzzles as what carries the story, though
  Gilbert in 1989 also hoped for less puzzle-solving in time. Schafer
  (2013) worried they block its flow; Maher finds Grim Fandango's drained
  its momentum.
* **How open.** Gilbert wants diamonds of two or three puzzles, calls both
  linearity and too much choice faults, opposes shutting the player in,
  yet ends acts on bottlenecks and put self-contained choke points in
  Monkey Island on purpose. Falstein: linear overall, branching in
  stretches. Bäumer finds an easy, closed opening good. Grossman: a middle
  point, past which choice paralyses. Dave Gilbert: linear, open, linear.
  Weinberg's analyses find a linear opening, an open middle and a linear
  close.
* **Alternate solutions.** Gilbert leaves them off the chart and adds
  them sparingly, since they unfocus a game. Falstein uses them to ease
  hard spots, on showstoppers in 1990 and as a strong but costly fix in
  2013. Lebling finds them misleading, since players find the easy one
  first. The Coles want as many reasonable approaches to work as
  possible. In Unavowed, companions give different ways past each
  obstacle.
* **Several protagonists.** Maniac Mansion's selectable party with puzzles
  per character: a mess, Gilbert says, but rightly kept. Day of the
  Tentacle's fixed trio: chosen for cost and complexity. Thimbleweed Park:
  everyone always playable, required puzzles that interlock across
  characters, optional side stories. Unavowed: companions change how a
  puzzle is solved, not whether. On endings, Gilbert fears that endings
  all collected in one run lose their meaning; Dave Gilbert that several
  endings tell players they played wrongly; Grossman that a major branch
  makes two games.
* **Death and dead ends.** Gilbert in 1989 allows death as drama, never as
  a teacher; the Maniac Mansion proposal and Lucasfilm's games rule death
  out. Bates and Grossman never want play that needs restoring; the Coles
  say a player who plays can't lose. Lowe says Sierra's deaths came from
  not foreseeing what players would try, and enjoyed the death messages;
  Gilbert calls Maniac Mansion's dead ends ignorance; Mandel says nobody
  at Sierra checked for them. No source defends a dead end as a design
  choice.
* **Difficulty.** Meretzky and Berlyn ramp from easy to hard; Bates never
  opens with one of the hardest; Bäumer starts easy. Williams sets
  difficulty from the audience at the start; Gilbert's games end up harder
  than he meant. Broken Age's second act was made harder on request.
  Gilbert wants puzzles hard but clear, with a harder mode for those who
  want it; Dave Gilbert trades challenge for fun; Mandel says the sin is
  boredom, not difficulty.
* **Length.** Gilbert in 1989: four to five hours. Falstein: five to ten.
  Meretzky and Falstein: 50 to 100 rooms.
* **Keeping documents current.** Gilbert lets charts lapse once they have
  served, and notes that a document kept current hides how the design
  began, though publishers want it kept. Lowe stopped updating his
  mid-project. Sierra came to require every game fully mapped and
  storyboarded.
* **What a puzzle entry holds.** No source prescribes fields, and the
  documents differ: one-line ideas in the Maniac Mansion proposal; goal
  headings with prose, in one order, in the Monkey Island flow; numbered
  entries with setup and solution, a chart and a map per chapter, in Grim
  Fandango's; a chapter goal, a room map and a walkthrough in Torin's
  Passage. What recurs is the obstacle or situation, the solution, where
  it happens, what the player gets or learns, and notes on what is
  undecided. The fullest lists of what a puzzle needs come from talks
  (Schafer, Fernández-Vara), not from documents.
* **Tools and notation.** Gilbert praises OmniGraffle for laying a chart
  out by itself; Weinberg says it lacks layout algorithms and prefers yEd;
  both name Graphviz. Chart, graph or diagram; left to right (Gilbert) or
  top-down in layers (Weinberg); coloured by character (Thimbleweed Park)
  or by kind of puzzle (Bäumer).
