# Interfaces

What designers of point-and-click adventures, a few critics and two academic
studies say about how an adventure's interface is shown and how it shares
the screen with the room: verb panels and what replaced them, inventories,
sentence lines, dialogue choices, the cursor and the feedback over hotspots,
how much of the screen the room gets, and the interface's look (lettering,
colour, weight, whether it belongs to the world). In our words, with where
each point comes from. Primary means designers in their own words (their
posts, their replies, interviews in question-and-answer form) or academic
work; secondary means a journalist's or historian's account, even when it
quotes a designer. A source marked summarised was read through a summary of
the page, so its points are kept narrow. Where the sources disagree, the
last section says so.

## Ron Gilbert and Gary Winnick, *Maniac Mansion* proposal (Lucasfilm Games, 1986)

Dated 7 February 1986; the scan released by Aric Wilmunder on
[archive.org](https://archive.org/details/ComputerGameDesignDOcuments), file
"1986 02 07 Maniac Mansion - Proposal", sections "The Screen" and "User
Interface". Primary.

* The screen: the room takes the top two thirds. Under it sits one text line
  for any written message (a note found, words spoken by the family). Under
  that, a list of command words the proposal calls "Buttons"; under those,
  the inventory.
* A command is built by pointing at a word, then at an object in the room or
  the inventory; a give names a kid and an object. Picking a kid's name
  switches control, and the view and inventory switch with it.
* Every command word the game will ever use is on screen from the start, and
  none appear or vanish during play, so the player knows every option from
  the beginning.
* The inventory was planned as one icon per carried object, selectable like
  objects in the room.
* Three interchangeable ways to choose a word or icon: move the cursor and
  press the button; cursor keys that jump a separate highlight from word to
  word, with the space bar to choose; or a key for each word.
* Rooms larger than the screen scroll horizontally and vertically when the
  character nears an edge; changing room cuts to a new "camera", which
  otherwise follows the character, to give the feeling of looking in on the
  game.
* The proposal's word list is long, about thirty words; the shipped game had
  fewer. The proposal doesn't say how many would fit.

## Ron Gilbert, "Maniac Mansion Design Notes" (2014)

[Grumpy Gamer](https://grumpygamer.com/maniac_mansion_design_1/), 15 July
2014. Primary.

* An early mock-up of Maniac Mansion's screen was made from Winnick's art
  before the game ran, which is why it shows a nearly finished room with no
  verbs.

## Ron Gilbert and team, Thimbleweed Park development blog (2015–2017)

[blog.thimbleweedpark.com](https://blog.thimbleweedpark.com/). Primary: the
posts, and the team's replies in the comments where they touch the interface
(commenters' own opinions are not used).

### "[UI in Action](https://blog.thimbleweedpark.com/ui_in_action.html)" (17 February 2015)

* The C64 font in use was a TrueType font; TrueType wants to render smooth
  and antialiased, which looked odd at some sizes. He expected to switch to
  a bitmap font once sizes settled.
* Reply: the cursor is drawn at the same resolution as the backgrounds.
* Reply: how long text stays up was a first guess (a base time plus a little
  per character); counting words works better than counting characters; the
  player will be able to change text speed.
* The test script gives each character a text colour and an outline colour
  for their spoken lines.

### "[Switching And Inventory](https://blog.thimbleweedpark.com/switching_and_inventory.html)" (9 March 2015)

* Maniac Mansion switched kids with a New Kid verb that listed them.
  Thimbleweed Park had no room for another verb; the idea was an icon in a
  corner showing the current character that drops down the others. He didn't
  want to clutter the screen with icons and menus that don't fit the era,
  and promised no floating arrow over the selected character and no
  collectable coins or stars. Number keys switch meanwhile.
* Reply: Day of the Tentacle's portraits for switching take too much of the
  interface's space; he'd rather show more inventory, and five characters
  would mean four portraits.
* Reply: an inventory item used to switch characters means either hunting
  for it or pinning it in place, which makes scrolling the rest of the
  inventory awkward.

### "[Dialog Puzzles](https://blog.thimbleweedpark.com/dialog_puzzles.html)" (30 June 2015)

* Dialogue choices first appeared at Lucasfilm in Indiana Jones and the Last
  Crusade; Maniac Mansion, Zak McKracken and Loom had none. They were
  invented to break up long cut-scenes with occasional choices.
* The usual shape: Talk To starts it, the player character speaks, the other
  answers, then three to five lines are offered; trees are a few levels
  deep, often return to a top menu, and used choices often (not always)
  disappear.
* His rule: a choice is a line the character will actually say, and saying
  it moves the conversation on; he dislikes choices that name a goal ("ask
  about X") and let the game build the talk around it.
* His reason: showing full lines lets the player read four jokes at once
  without picking any, which builds character and carries more jokes.
* A finished tree should read, printed out, like a real conversation.
* Cost: choices multiply the dialogue roughly tenfold, more with several
  playable characters.

### "[Modernizing](https://blog.thimbleweedpark.com/modernizing.html)" (30 March 2015)

* Clear goals, restating goals and rewarding progress can all be done inside
  the fiction, without pop-ups that take the player out of the game; he
  finds casual games' reward pop-ups patronising.

### "[Thimbleweed Park Podcast #24](https://blog.thimbleweedpark.com/podcast24.html)" replies (October 2015)

* David Fox: scrolling arrows appear when the inventory holds more than
  eight items.
* Gilbert: the look of the verbs and interface would change only slightly
  (perhaps a drop shadow); he never liked the pop-up radial menus tried in
  the mid-1990s.

### "[Thimbleweed Park Gameplay](https://blog.thimbleweedpark.com/thimblenickel.html)" (12 October 2015)

* Reply: a black box behind spoken text would be a player option; early
  feedback was split between those who liked it for readability and those
  who didn't. Text size would be adjustable.

### "[Translation Baby Steps](https://blog.thimbleweedpark.com/translations.html)" (26 October 2015)

* Replies: the C64 font had only Latin characters; other scripts would need
  a font file shipped with the translation.
* Object names for the sentence line are kept in a separate list, so their
  capitals can follow each language's rules.
* Spoken text used a smaller size than the command line; the dialogue's size
  was planned to be adjustable, likely in three sizes, because it is a fixed
  bitmap font.

### "[Our First Playtest](https://blog.thimbleweedpark.com/playtest.html)" (24 November 2015)

* Replies: Monkey Island had no shaded boxes behind its verbs; he tried
  left-aligning Thimbleweed Park's verbs and didn't like the look.
* The interface's colours change with the selected character.

### "[Controllers](https://blog.thimbleweedpark.com/controllers.html)" (2 February 2016)

* Control schemes went through many redesigns at Lucasfilm (Maniac Mansion,
  then Last Crusade, then Monkey Island). You can't tell whether a scheme
  works by discussing it, only by playing it; a scheme that sounds complete
  can fail at once in the hands.
* Two controller modes: one drives the cursor, the other drives the
  character; everything else is shared.
* Replies: cycling through every hotspot took too long, so less is more;
  rooms scroll, so not every object is on screen to cycle to; and walking is
  fun and keeps characters from feeling inanimate.
* Reply: the cursor stays on screen so the game still feels like a classic
  point-and-click; objects sit too close together for a selection frame
  without one, because the game was designed for a mouse. Removing too much
  makes it a different game, needing a different interface.

### "[PAX East 2016 Report](https://blog.thimbleweedpark.com/paxeast_2016_report1.html)" (23 April 2016)

* All rooms made full-screen, with the interface floated over the picture,
  plus a new pixel font (the C64 font stays available).
* The black bar under the interface was left over from SCUMM, which had
  neither the memory for full-screen rooms nor the means to lay the
  interface over them; he realised late that neither limit still applied.
* Cut-scenes no longer have a black area at the bottom.

### "[State Of The Game #3](https://blog.thimbleweedpark.com/stateofthegame3.html)" (4 May 2016)

* The C64 font, more than the verb interface, was making people file the
  game as merely retro; it limited how the game was seen.
* Many fonts were tried (smooth TrueType, pixelated TrueType, odd bitmap
  fonts, plain ones) and none felt right. The one chosen, with an outside
  designer's help, is a hand-drawn pixel font, sharp, with visible pixels,
  one they could have used at Lucasfilm.
* By accident the verbs were drawn straight over the background, with no
  black behind them; it changed the feel so much that within seconds of
  walking around he decided the whole game should be that way.
* Every room was then extended downward under the interface. Nothing
  playable happens there, so the extension didn't need to be interesting,
  and is better uninteresting.
* Options: the C64 font, and the black background behind the verbs with
  adjustable opacity, for a more retro look.
* Reply: the recommended way to play is with the default settings.
* Reply: there will be a way to hide the interface for screenshots.

### "[Eyes](https://blog.thimbleweedpark.com/eyes.html)" (12 July 2016)

* Reply: characters' eyes following the cursor was tried; fun, but
  distracting after a while.

### "[UI Changes](https://blog.thimbleweedpark.com/ui_changes.html)" (24 August 2016)

* The sentence line was removed from the bottom of the screen; the sentence
  now sits at the cursor. He resisted, then found within ten minutes of play
  it was right; playtesters didn't notice until told. The lead tester
  suggested it.
* Replies: the first version used the full-size font at the cursor; he
  reduced it.
* Showing the sentence next to the hovered object instead was tried: large
  objects made it confusing, and it drew the eye off the cursor, the very
  problem being solved.
* Text is at a higher resolution than the rest of the screen, for
  readability; at the screen's resolution it would be huge or very chunky.
  Except in a retro pixel mode, text, interface and backgrounds don't share
  a resolution, which he calls a deliberate artistic choice in favour of
  usability. The antialiasing on the cursor's text was to be removed by
  hand, so it looks crisper.
* The classic sentence line can be turned back on with the new verb font;
  the classic verbs can't be combined with the sentence at the cursor.
* Near the top edge the sentence first dropped below the cursor, which
  irritated him; he considered sliding it sideways instead.
* Lucasfilm changed the interface on every game because Maniac Mansion was
  painful to play.

### "[Title Cards](https://blog.thimbleweedpark.com/title_cards.html)" (14 September 2016)

* Reply: the platforms' achievement pop-ups are held back until after an
  emotional moment; he prefers platforms that let the game show achievements
  in its own themed interface.

### "[Tutorials](https://blog.thimbleweedpark.com/tutorials.html)" (28 November 2016)

* He hates tutorials; they condition players not to explore. But a
  point-and-click adventure is complex in its interface as well as its
  logic, and players who never played one don't know what to click or how.
* The interface's difficulty and the game's difficulty are separate things.
* The opening area's puzzles were already built to teach the basics (open a
  door, talk, pick up and use); the tutorial only adds how to do them, and
  runs only in easy mode.

### "[State Of The Game #4](https://blog.thimbleweedpark.com/stateofthegame4.html)" (12 January 2017)

* Reply: an option swaps the verbs' normal and highlighted colours; he was
  playing with it on and leaning towards making it the default.

### "[London](https://blog.thimbleweedpark.com/london_event.html)" (12 February 2017)

* Replies: the biggest worry is the game being written off as a retro fan
  game. The verbs and the inventory are always shown so the player's options
  are always in view ("out of sight, out of mind"); new players are confused
  for about ten minutes either way. He likens the reaction to the verbs to a
  prejudice against a modern black-and-white film.

### "[Tracking Talkies](https://blog.thimbleweedpark.com/tracking_talkies.html)" (11 March 2017)

* Replies: the main verbs are images, not text in a font. Verbs rendered
  from a font were tried and looked bad; the translations needed many small
  art tweaks to make the words fit, which a font couldn't have done.

### "[Options](https://blog.thimbleweedpark.com/options_options.html)" (31 March 2017)

* Hidden preferences, each naming a decision about the interface's look and
  feedback: a wiggle when the pointer is over a verb, and another over a
  dialogue line; how many times the inventory "pops" when an object is
  added; how transparent the backing behind verbs and dialogue is (one third
  by default); a key that shows hotspots (not fully accurate); the system
  cursor instead of the game's; a pixel-perfect mode for the scene only, not
  the interface.
* Replies: the front end's fonts are bitmap fonts antialiased in advance;
  the speech font is a bitmap font with no antialiasing; the final upscale
  is nearest-neighbour.
* Right-click picks the default verb, so it can't also skip dialogue, except
  when input is off (cut-scenes).
* Replies: the mouse wheel would scroll the inventory in a later update.

### "[Patch Notes](https://blog.thimbleweedpark.com/patch_notes.html)" (4 April 2017)

* Reply: some walk areas have to extend down into the interface's region,
  with side effects (dust appearing there).
* Reply: he wasn't sure he'd use the nine-verb interface again; he had ideas
  joining its best parts with the good parts of the verb coin.

### "[Dialogs, Hints and more...](https://blog.thimbleweedpark.com/hints_and_dialogs.html)" (20 June 2017)

* What matters most in a hint system inside the game is that it feels part
  of the world; he didn't want one built from interface. A hint object used
  on things failed in testing (stuck players don't know what to click), so
  hints became a phone line, using the phones the game already had.
* Keys 1–6 now choose dialogue lines.

## Ron Gilbert, "Stuff and Things and Monkey Island" (2009)

[Grumpy Gamer](https://grumpygamer.com/stuff_and_things_and_monkey_island/),
31 May 2009. Primary.

* The original EGA Monkey Island had 16 colours and an inventory of text
  only.
* Very small hotspots were accepted then, even thought of as good play; he
  thinks a game forcing players to hunt small objects would be hard to make
  today.
* He chose the period key to skip a line because a period ends a sentence.
* He now reaches for a mouse wheel to scroll the inventory.
* The dialogue choices shown upside down after Guybrush is fired from the
  cannon made SCUMM support several fonts for the first time.
* Having to open and close doors separately from walking through them was an
  obnoxious bit of interface, accepted then like pixel hunting.
* In the Humongous games he made the cursor turn into a big arrow over an
  exit at the screen's edge; he missed it when replaying Monkey Island.
* Monkey Island used scrolling for drama: the circus room scrolls at a timed
  moment to reveal the tent.

## Ron Gilbert, "Right-click to Skip Dialog" (2020)

[Grumpy Gamer](https://grumpygamer.com/right_click_to_skip_dialog/), 12 May
2020. Primary.

* In Thimbleweed Park's playtests, players right-clicked text away so fast
  they never saw it and were confused later. Right-click is a reflex; the
  period key (or middle-click) is enough of a step to stop that. Skipping
  with right-click is an option, and works only when input is off.

## Ron Gilbert, "Return to Monkey Island Dev Diary" (2022)

[Grumpy Gamer](https://grumpygamer.com/dev_diary/), posted 25 May 2022.
Primary.

* One diary line (17 July 2020): thinking about the interface, he dislikes
  the current status quo. It gives no detail.

## Andy Kelly, "Tim Schafer on the making of Full Throttle" (2017)

[PC Gamer](https://www.pcgamer.com/tim-schafer-on-the-making-of-full-throttle/).
Secondary, quoting Schafer.

* The wall of verbs went for two reasons: more of the screen for the
  picture, since the artists wanted to fill it with art; and looking down at
  the verbs and back up breaks immersion. So the verbs appear at the cursor,
  where the eye already is.
* The Curse of Monkey Island's version used a coin; Schafer jokes that Full
  Throttle's was a skull.

## Retro Gamer #272, on Grim Fandango (2025)

Republished by
[GamesRadar+](https://www.gamesradar.com/games/adventure/the-physical-world-gave-us-possibilities-we-didnt-have-before-how-grim-fandangos-3d-environments-revolutionized-pc-gaming-in-1998),
26 December 2025. Secondary, quoting Tim Schafer.

* The writer: Grim Fandango dropped the cursor and the verb menu; the player
  steers Manny directly, and Manny turns his head towards things that can be
  picked up, used or examined.
* Schafer: from Monkey Island 2 on, he, Grossman and Gilbert felt some
  puzzles were cluttering the inventory; verbs went from fifteen in Maniac
  Mansion to nine, to three in Full Throttle, and Grim simplified further.
* Schafer: the cinematic camera cuts were part of the aim (inspired by
  BioForge); the controls let you move through camera angles by pushing
  forward.

## Jonathan Ackley, Larry Ahern and team, on The Curse of Monkey Island (1997–2022)

Interviews on The International House of Mojo. Primary: question-and-answer
in their own words.

### PC Zone #51 interview (around the game's 1997 release)

Reprinted in
"[The Curse of Monkey Island Retro Interview Bonanza](https://mixnmojo.com/features/interviews/The-Curse-of-Monkey-Island-Retro-Interview-Bonanza/2)",
page 2.

* Ahern: SCUMM now ran at 640×480 with hand-drawn, fully antialiased
  characters, in cut-scenes and in play.
* Ahern: the pop-up interface comes from Full Throttle, extended: it works
  on inventory items too, and inventory items can be combined with each
  other, which Full Throttle didn't allow, opening up possibilities for
  puzzles.

### Talk City chat transcript (undated)

Same series,
[page 3](https://mixnmojo.com/features/interviews/The-Curse-of-Monkey-Island-Retro-Interview-Bonanza/3);
answers credited to "LucasArts".

* Some of the old nine verbs weren't very different from each other; Curse
  reduced them to three in a slightly context-sensitive interface. A
  special-case interface can still be put in where a puzzle needs, say, a
  distinct push or pull, so puzzles aren't limited; it's easier to use and
  doesn't take up valuable graphic space.

### Chris Purvis, "A Chat With Chris Purvis"

Same series,
[page 6](https://mixnmojo.com/features/interviews/The-Curse-of-Monkey-Island-Retro-Interview-Bonanza/6);
Purvis was a programmer and co-writer on Curse.

* He worked on the interface and insisted on a sentence line. The trend was
  to drop or limit it now that characters spoke, but he thought it made the
  game more accessible and gave another outlet for comedy.

### "Jonathan Ackley and Larry Ahern talk 25 years of CMI" (2022)

[Page 2](https://mixnmojo.com/features/interviews/Jonathan-Ackley-and-Larry-Ahern-talk-25-years-of-CMI/2),
for the game's 25th anniversary.

* The interviewer's framing: Curse restored the sentence line and the
  combining of inventory items that Full Throttle's streamlining had
  removed.
* Ackley: players expecting Monkey Island expect its kind of puzzles; Full
  Throttle's puzzles matched its hero. A game is best when interface, story
  and puzzles fit together.
* Ahern: without combining inventory objects it wouldn't feel like Monkey
  Island; the sentence line added clarity and more chances for humour.
* Ahern (page 1): the new palette and resolution let them aim for
  hand-painted backgrounds, like a storybook or an animated film; earlier
  technical limits had reduced the original illustrations.

## Mike Stemmle and Sean Clark, "LucasArts' Secret History #9": Sam & Max Hit the Road

[The International House of Mojo, page 4](https://mixnmojo.com/features/sitefeatures/LucasArts-Secret-History-Sam-and-Max-Hit-the-Road/4).
Primary: question-and-answer.

* Stemmle, on why an interface of icons: before this game adventures weren't
  voiced, so reading the dialogue choices, picking one, then reading it
  again wasn't annoying. Knowing the game would become a talkie, they broke
  away from telegraphing punchlines. More powerful computers let them fill
  the screen with icons that take much memory.
* Clark, on puzzle rules: working out how to use the interface doesn't count
  as a puzzle; once found, a solution should feel almost obvious.

## Mojo staff, "LucasArts' Secret History #9": overview of Sam & Max Hit the Road

[The International House of Mojo, page 1](https://mixnmojo.com/features/sitefeatures/LucasArts-Secret-History-Sam-and-Max-Hit-the-Road).
Secondary.

* Earlier SCUMM games gave the bottom quarter of the screen to verbs and
  inventory; Hit the Road dropped that for icons.
* Conversations use icons too: Sam gets icons for a question, an
  exclamation, a non sequitur and the topics at hand, so the player doesn't
  know exactly what Sam will say. The writer sees the benefit (jokes kept
  intact) and the cost (knowing little of what you'll say).

## Dave Grossman and Ron Gilbert, interviewed by Holly Green on Return to Monkey Island (2022)

[Game Developer](https://www.gamedeveloper.com/design/return-to-monkey-island-ron-gilbert-dave-grossman-writing-design),
20 September 2022. Primary: their answers.

* Grossman: dialogue choices stay as they always were, funny lines floating
  in Guybrush's head to choose from; the player's job is to be his
  decision-making part, exposed to his thoughts. That was kept on purpose.
* Grossman: instead of an icon for looking, hovering over a thing shows, as
  text, what Guybrush thinks of it; that became another outlet for character
  and humour.
* The interviewer, not the designers, called the early games' text box
  "unsightly".

## Ron Gilbert, interviewed by Alan Lopez (2022)

[Nintendo Life](https://www.nintendolife.com/features/unfinished-business-why-gilbert-and-grossman-returned-to-monkey-island).
Primary: his answer.

* He likes point-and-click as a way of telling stories; moving the pointer
  (or a controller) over things feels like really looking at the world.

## Chris Kerr, "How the Broken Sword remaster smooths out the point-and-click difficulty curve" (2024)

[Game Developer](https://gamedeveloper.com/design/how-the-broken-sword-remaster-smooths-out-the-point-and-click-difficulty-curve),
3 May 2024, reporting Charles Cecil at GDC 2024. Secondary; summarised.

* Internal testers nearly all finished the game, outside testers about half;
  the team had assumed everyone knew how point-and-click works, and had no
  good tutorial.
* In the remaster, hotspots that aren't needed are removed once the player
  has used them, which he says keeps exploring rewarding while helping
  players find solutions.
* The interface was rebuilt to show clearly which object is selected and
  every interaction available.
* An optional auto-hint, a subtle sparkle pointing at a missed area, was
  inspired by Candy Crush; it is only in the story mode.

## Erik Fagerholt and Magnus Lorentzon, *Beyond the HUD: User Interfaces for Increased Player Immersion in FPS Games* (Chalmers University of Technology, 2009)

[MSc thesis](https://publications.lib.chalmers.se/records/fulltext/111921.pdf),
chapters 7, 8 and 10.1. Primary (academic). About first-person shooters,
developed with EA DICE; nothing about adventure games.

* They first borrow diegesis from film theory: diegetic elements belong to
  the game's world and its characters could see them; non-diegetic ones
  (like film subtitles or score) sit outside it, though they may refer to
  it.
* Because "diegetic" proved ambiguous (blood spatter on the view, a
  heroine's enhanced vision), they ask two separate questions: is the
  element part of the fiction, and is it placed in the game's 3D space? That
  gives four kinds:
  * non-diegetic: neither in the fiction nor in the space, an overlay; free
    in shape because it needn't fit the fiction, so suited to detailed
    information;
  * meta-representation: in the fiction but shown outside the space (a phone
    the character owns, shown as an overlay); can explain why the player has
    some information;
  * geometric (spatial): in the space but not in the fiction (outlines,
    guiding marks); suited to spatial information, free in shape;
  * diegetic: in both, seen by player and character alike; no risk of
    breaking the fiction, but limited by the setting (holographic screens
    would feel wrong in a medieval game).
* Besides those: meta-perception (effects across the screen standing for the
  character's bodily state) and signifiers, diegetic cues the player must
  interpret (smoke meaning a barrel will burst).
* They assign roles: the fiction is the art director's responsibility, the
  rules the game designer's, and the interface designer works in the space
  of the rules (without designing them).
* A fully diegetic interface isn't automatically more immersive; elements
  outside the fiction have their own advantages.
* Hypotheses from interviews, a focus group and user tests:
  * the more competitive the game, the more it needs unambiguous
    information, which an overlay provides;
  * the more plausible the fiction, the more an interface outside it hurts,
    and the more it must follow the world's own logic; a game that doesn't
    hide being artificial may not need diegesis at all;
  * the more the player can interact with the space, the more the interface
    should stress the actions really available and play down those the
    scenery suggests but the rules don't allow;
  * the more open the rules, the more they should be taught in the world's
    terms, with instructions from outside the fiction kept to a separate
    tutorial (focus group members disliked overlaid prompts in story-led
    games).
* Focus group members objected to an otherwise in-world interface that
  referred to buttons on the physical controller: mixing rules and fiction
  bothered them.
* In a navigation test players preferred no guidance at all for the
  experience, even though guidance made navigating easier; they wanted hints
  rather than being told. Testers also read red scenery as interactive when
  red was the game's highlight colour: a highlight colour reused in the
  scenery misleads.
* Sound and touch carry interface too, and fit the same categories.

## Clara Fernández-Vara, *The Tribulations of Adventure Games: Integrating Story into Simulation through Performance* (Georgia Institute of Technology, 2009)

[PhD dissertation](https://repository.gatech.edu/entities/publication/88622c9d-6ecc-4ecb-a359-e4487938d1cc),
the passages on interfaces and dialogue. Primary (academic).

* Four kinds of conversation interface:
  * choose your line: a list of what the player character will say, read
    before choosing; branching, usually revisited until exhausted, with new
    lines appearing after events;
  * topic-driven: the options are topics, as words or phrases (Gabriel
    Knight) or icons (Broken Sword); the player doesn't know exactly what
    the character will say, which curbs agency; they branch less, and often
    just list topics;
  * canned: Talk To plays a fixed exchange; the player only starts it;
  * parser keywords, in text games.
* Monkey Island's insult sword fighting uses a menu of choices that grows as
  Guybrush learns lines: a model of learning more than of conversation.
  Gabriel Knight's Ask menu grows to about fifteen topics and becomes
  unwieldy.
* "Hunt the pixel" is a pseudo-puzzle created by the point-and-click
  interface: sweeping the screen with the cursor for a tiny hotspot (the
  tape behind a bookcase in Last Crusade); patience, not insight.
* In Loom, hovering over an object shows a close-up of it in a corner of the
  screen; clicking gives its description.
* Mini-games usually signal their different rules with a different
  interface.
* Her related paper, "From 'open mailbox' to context mechanics" (FDG 2011),
  says in its [abstract](https://dspace.mit.edu/handle/1721.1/100262) that
  adventure interfaces simplified over time for two reasons: ease of use,
  and helping players find and identify the elements of puzzles.

## Jimmy Maher, "A New Force in Games, Part 3: SCUMM" (2015)

[The Digital Antiquarian](https://www.filfre.net/2015/07/a-new-force-in-games-part-3-scumm/).
Secondary, with Gilbert's words.

* Lucasfilm's Labyrinth built commands with arrow keys cycling a list of
  verbs and a list of nouns at the bottom of the screen, the nouns filtered
  by the verb.
* Maniac Mansion: a clickable list of verbs at the bottom, combined with
  hotspots in the picture and the inventory below it.
* Winnick drew big heads so personalities read at the C64's low resolution.

## Jimmy Maher, "Day of the Tentacle" (2019)

[The Digital Antiquarian](https://www.filfre.net/?p=3960). Secondary: the
writer's view.

* In his view the interface works without a manual; the exception is saving,
  reached only by F5, which he notes keeps a disk icon from cluttering the
  look.

## Jeffrey Matulef, "Analysis: Smooth Talk – The Evolution of Dialog Trees" (2010)

[Game Developer](https://www.gamedeveloper.com/game-platforms/analysis-smooth-talk---the-evolution-of-dialog-trees),
5 August 2010. Secondary: the author's analysis, no designers quoted;
summarised.

* He argues that The Secret of Monkey Island's short exchanges made each
  line count, while Tales of Monkey Island's exhaustive trees, worked
  through until used up, turn talk into clicking through a novel and weaken
  the feeling of choice.

## Where they differ

* **Verbs on screen or out of the way.** Gilbert keeps verbs and inventory
  always visible so the options stay in sight ("London", 2017), as the
  Maniac Mansion proposal reasoned in 1986. Schafer removed the verb wall
  for screen space and to stop the eye travelling down and back (Full
  Throttle); Curse's team said the coin saves graphic space. Gilbert
  disliked the radial menus (2015), yet later wanted to merge the verbs with
  the coin's good parts (2017).
* **The sentence line.** Purvis and Ahern held that it gives clarity and
  comedy, and kept it against the trend. Gilbert kept the sentence but moved
  it to the cursor to keep the eye there, leaving the bottom line as an
  option. Full Throttle had none (per the Mojo interviewer, not Schafer).
* **Dialogue as lines or as icons and topics.** Gilbert and Grossman want
  full lines, so the player reads all the jokes and sits in the hero's head.
  Stemmle chose icons so voiced punchlines aren't read first. Fernández-Vara
  notes that topics cost agency, since the player can't know what will be
  said; the Mojo writer weighs both sides.
* **Text resolution.** Gilbert set text above the screen's resolution for
  readability and accepted the mismatch as a deliberate look, but kept the
  cursor at the backgrounds' resolution, chose a pixel font with visible
  pixels, and offered a pixel mode. No source here argues for chunky text on
  principle.
* **Help with hotspots and the rules.** Gilbert keeps a key that reveals
  hotspots hidden in the preferences, and judged tiny hotspots obsolete.
  Cecil prunes used hotspots and adds an auto-hint. Fagerholt and Lorentzon
  advise stressing what is really possible, yet their testers preferred not
  being guided. On tutorials, Gilbert added one reluctantly (easy mode
  only); Cecil calls its absence a mistake; the thesis would keep prompts
  about the rules in a separate tutorial.
* **Inside the fiction or not.** Gilbert wants feedback, hints and
  achievements inside the fiction and the interface free of clutter from
  outside the era, yet floats a non-diegetic verb panel over every room. The
  thesis says diegesis matters less when a game doesn't hide that it is
  artificial, and that a fully diegetic interface isn't automatically more
  immersive.
* **Gaps.** No designer's own reasoning was found for Sierra's icon bar,
  Broken Sword's original two-click interface, or Day of the Tentacle's and
  Monkey Island 2's interface choices (beyond Gilbert's asides). Little is
  said about lettering at low resolution beyond Thimbleweed Park, or about
  how dialogue choices look (colour, marking a used choice, scrolling).
