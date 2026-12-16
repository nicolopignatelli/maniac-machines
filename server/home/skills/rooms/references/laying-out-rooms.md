# Laying out rooms

What background artists, designers and engine programmers of point-and-click
adventures say about laying out a single room for play: its frame and its
width, the floor characters walk on and how big they appear on it, the
scenery drawn in front of them, the things the player clicks and where the
character stands to use them, close-ups, and rooms that change. In our
words, with where each point comes from. Each source says whether it was
read in full or through a fetch that summarised the page; a summarised page
may have lost detail, so its points are kept narrow. Where the sources
disagree, the last section says so; the section before it says what they
leave out.

## Ron Gilbert and the Thimbleweed Park team, Thimbleweed Park blog (2015)

Gilbert, "[Scrolling Rooms](https://blog.thimbleweedpark.com/scrolling_rooms.html)"
(February), "[We're Walking And We're Walking](https://blog.thimbleweedpark.com/were_walking_were_walking.html)"
(January, with his replies of February), "[Maps and Puzzles](https://blog.thimbleweedpark.com/maps_and_puzzles.html)"
(February), "[Wimpy](https://blog.thimbleweedpark.com/wimpy.html)" (March),
"[Parallax](https://blog.thimbleweedpark.com/parallaxing.html)" (April),
"[Walk Boxes!](https://blog.thimbleweedpark.com/walkbox_video.html)" (April),
"[Slicy](https://blog.thimbleweedpark.com/slicy.html)" (September, with David
Fox's replies); each with the authors' replies in its comments. Primary.
Read through a summarising fetch.

* A room is a script (its setup, and hooks run on entering and leaving) and
  a data file holding its images, hotspots, walk areas and props.
* A room scrolls, so it is often more than one screen wide; several rooms
  scroll vertically, such as a climb up a radio tower. The camera follows
  the player's character, and getting a camera to feel right takes tuning
  all project long.
* Depth order: each object has a sort value, in effect its y coordinate,
  fixed for things that don't move. A prop drawn as one object (a rope
  between two posts) lets the character pass in front of it and behind it.
  A prop meant to be clicked is split into parts, so that clicking the
  empty space between them does nothing.
* An interactive object holds a hotspot rectangle, a use position where
  the character stands to use it, a use direction the character faces
  there, a sort value and its animations. Props are only pictures drawn in
  order in front of or behind other things, with nothing to click.
* Hotspots are not sized from an object's picture, because many objects are
  drawn into the background and have no picture of their own, and the
  hotspot is made before any picture is given to it.
* A hotspot that lies inside another (a shirt in a wardrobe) is planned to
  depend on the other's state: clickable only while the wardrobe is open.
* A door can be left after about a quarter of the walk to it: walking
  time saved, and not jarring because the screen cuts anyway.
* For the walkable floor he weighed SCUMM-style walk boxes against painting
  the walkable area as a bitmap; modern walk boxes would be polygons of any
  number of sides rather than rectangles. At first they had to be convex,
  since inside a convex shape a character walks in a straight line between
  any two points and needs no path finding.
* Turning walk boxes on and off from the script is a basic need. A jail
  door: the box in its doorway is hidden while the door is shut and shown
  while it is open, set again from the door's state each time the room is
  entered. Closing the door sends the character to the door's use position
  outside, so they can't shut themselves in; trying to open it while
  standing in the cell's box gets its own reply.
* A character standing in a box when it is switched off stays there, and
  once they walk to a valid box they are kept out of it again; he calls
  this a graceful failure rather than a fix. Characters are pushed into
  valid boxes whenever a room is entered.
* In SCUMM a character moves twice as far horizontally as vertically, which
  gives a sense of depth.
* Scaling came to SCUMM with Monkey Island: each walk box had a scale at
  its front and at its back, which also set how long it took to walk
  across. In Maniac Mansion, Loom, Zak McKracken and Indiana Jones and the
  Last Crusade that was hard-coded.
* Scaling lets the artist build rooms with depth and dimension. In the SCUMM
  days it was hard, slow and looked poor; now it costs nothing, but he
  expects most characters to stay at full size, with scaling kept for
  special cases such as walking off into the distance.
* The engine has a fixed set of two layers in front and two behind the
  room, each scrolling at its own rate against the camera for parallax,
  horizontally only.
* The artist supplies a room as layers; Fox regroups and exports them and
  adds mask layers so the character can walk behind things such as a
  door. A layer that scrolls faster than the background must be wider than
  it: by his figures, about a quarter of the speed for a sky and 1.15 to
  1.3 times for foreground layers, worked out in a spreadsheet. The rest of
  a sky painted wider than needed is kept in case the crop changes.
* Before any final room, a completely walkable version of the world tests
  how its size and links feel.
* Monkey Island had about 70 explorable rooms and some 15 close-ups, title
  screens and the like; Maniac Mansion 36, plus five or six of those.

## Gary Winnick, Thimbleweed Park blog (2015)

"[Town Building Concepts](https://blog.thimbleweedpark.com/town_begins.html)"
(February, with Ron Gilbert's replies), "[Wireframing the Game](https://blog.thimbleweedpark.com/wireframing.html)"
(March), "[Thoughts On Props](https://blog.thimbleweedpark.com/props.html)"
(April), "[Quick Sketching](https://blog.thimbleweedpark.com/quicksketching.html)"
(May), "[A Pixel Here a Pixel There...](https://blog.thimbleweedpark.com/pixel_here_and_there.html)"
(September); with the authors' replies in their comments. Primary. Read
through a summarising fetch.

* Wireframe rooms: every room and its puzzles in rough art, linked, so the
  team can walk the game and judge travel times and the mental map. Each
  is drawn in flat colour with only its most prominent necessary features,
  in basic shapes. Plants, objects that don't matter, patterns and
  dithering come later, in more finished passes; Gilbert adds that rooms
  are finished in slow layers over months, so cutting one late loses
  little.
* Rooms will vary in size, scale and possible camera angle; larger areas,
  such as a factory or a hotel lobby, may be seen from different angles.
  Camera positions, scales and layouts are judged as the game grows.
* A quick sketch of about fifteen minutes settles layout, perspective and
  shading; rough out many approaches to a scene before any detail, and
  don't get attached to early work. A sketch needs no exact vanishing
  points; accurate perspective matters in the finished scene. He paints the
  final screen directly, with the paper sketch beside him.
* Sizes in pixels at the game's low resolution: a screen that doesn't scroll
  is typically 128 high by 320 wide, or 172 by 428; one of the larger rooms
  is about 256 by 640. At this size a single pixel can change how a thing
  reads. He checks the art on a common laptop screen, to see it at about
  the size players will.
* Set dressing tells the story and gives players clues about where to go
  and what to do; props are added as a room develops, for humour, interest
  or direction.
* Items are drawn to read at once, like icons, mostly seen straight on,
  since angled views show jagged edges at low resolution. A prop goes from
  line drawing to finished in stages, scale, angle, light and shadow
  coming in layers.
* Gilbert: avoid text in the art where possible; text left in the art
  untranslated isn't needed for a puzzle, or a character reads it out.
* Town buildings start from stereotyped reference, their styles kept
  consistent with one another while each stays iconic. Gilbert: rooms are
  made for 16:9 and adjusted for 4:3; because most rooms scroll, a little
  more can be shown beyond the frame; the aim is to fill the screen with
  something worth looking at.

## Thimbleweed Park podcasts #2, #10 and #16 (2015)

[#2](https://forums.thimbleweedpark.com/t/transcript-podcast-2/1947) (April),
[#10](https://forums.thimbleweedpark.com/t/transcript-podcast-10/2118) (June),
[#16](https://forums.thimbleweedpark.com/t/transcript-podcast-16/2377) (July),
as transcribed by forum users. Primary, through a fan transcript. Read
through a summarising fetch.

* Gilbert fixed the rooms' height in pixels, which had varied, to suit the
  wide screen format (#2).
* Text drawn over the screen by the engine is meant for close-ups with
  text, such as leafing through the town's newspapers (Gilbert, #2).
* Wireframes of every room, with the puzzles barely wired, come before any
  final art; on Monkey Island final art was made while the game was still
  being designed. A room quick to draw is less painful to tear apart (Fox).
  Pre-production checks whether room sizes and the distances between
  places feel right (Gilbert, #10).
* The team spent an hour and a half to two hours a day walking through the
  rooms to find what was missing and what didn't work (Fox, #10).
* A very pale character walked into a dark night scene looked out of place
  (Fox, #10).
* Mark Ferrari wireframed the main streets before final art; a wireframe
  took him one or two days. He starts a room with no fixed picture,
  sketches several directions and throws away what doesn't work (#16).
* Fox built flashback versions of rooms: the same room as it was then and
  as it is now, kept as separate rooms (#16).

## Aric Wilmunder, interviewed by Mike Bevan, "The SCUMM Diary" (2013)

[Game Developer](https://www.gamedeveloper.com/design/the-scumm-diary-stories-behind-one-of-the-greatest-game-engines-ever-made).
Primary: Wilmunder's own answers. Read through a summarising fetch.

* SCUMM's room tool let designers mark a room's objects and their states
  (a door open or shut), build the walk boxes that set where characters
  could go, and preview the clipping planes that let characters pass
  behind scenery. Maniac Mansion had one such plane; later games up to
  three.
* A designer sketched rooms, the lead background artist drew them; within
  weeks there could be dozens of rooms, often rough pencil, scanned in and
  linked, with scripters making first walk boxes early so stand-in
  characters from other games could walk the sketches. Background artists
  later turned the sketches into final art.
* Rooms that didn't connect well had to be flipped or redrawn.
* A large part of a game could be prototyped this way, cheaply, while final
  art and animation were still being made.

## Bill Tiller, "How to Draw Monkeys the LucasArts Way" (talk, undated)

[The SCUMM Bar](https://scummbar.com/resources/articles/BillTillerInterview/tillerconferance.html),
the text of a conference talk by the lead background artist of The Curse of
Monkey Island. Primary. Read through a summarising fetch.

* Television can use plain backgrounds; in a game the background is part of
  the play. A sparse room makes the solution obvious, since with few things
  in it the useful one stands out; a detailed room invites looking around
  and gives the writers things to joke about. Players may spend hours in
  the same few rooms, so the rooms must hold interest.
* His composition rules, in no order:
  * avoid one-point perspective where possible; where the design wants two
    doors on opposite walls, imply one with a doorframe's shadow on the
    floor, or turn the wall toward the camera;
  * frame the picture with foreground objects that lead the eye to the
    focal point; keep them darker or softer than the middle ground, in a
    supporting role;
  * put the strongest lights and darks where the action is, such as at a
    shop counter, not in far corners; a confusing background can make a
    puzzle nobody meant;
  * vary and contrast shapes and angles instead of repeating alike ones;
  * separate shapes by overlap and value, and avoid edges that line up or
    just touch;
  * avoid even balance: turn an object so one side shows more.
* Process: small thumbnails first, five or six radically different roughs
  on one sheet, at a tenth of the time of detailed drawings; the art lead
  picks parts of several, then one larger combined sketch, approved, then
  a clean final drawing. Requirements such as where the doors are come from
  the design document.
* He drew every layout himself, so the game didn't drift in style between
  hands, and says that wouldn't scale to a bigger game without stricter
  style rules set before production.

## Bill Tiller, interviewed by The SCUMM Bar (2001)

"[The Mondo Vintage Bill Tiller Interview](https://mixnmojo.com/features/interviews/The-Mondo-Vintage-Bill-Tiller-Interview)",
four pages, republished by The International House of Mojo, with his
captions to his own concept art. Primary. Read in full.

* The project leaders gave him a written description of a room or a small
  rough sketch; he made five or six rough sketches for their feedback,
  then changed the chosen one in the computer. That scanned rough went to
  the programmers as stand-in art. Later he sat with the art lead and made
  the changes on screen together, which was faster than redrawing on paper.
* From the approved rough: a light layout drawing over an enlargement kept
  to the rough's proportions, then the clean final line drawing; rough
  colours painted under the lines for the painters; the final painting; then
  the states of every interactive object (a door drawn open, and again
  shut). The programmer replaced the stand-in art, and the project leaders
  and programmers tried the room by walking the hero around it and using
  its objects; problems went back to him for touching up.
* Rejected roughs, in his captions: a beach in one-point perspective, too
  symmetrical, too boring; a town view too busy and too far off centre;
  for a lighthouse, a vertical pan and a separate screen of its entrance
  weren't needed, and the final design, with warped perspective, works
  better. Two foreground chickens were cut because players might want to
  use them instead of the character the scene was about.
* A path drawn as a room of its own was folded into the long pan of a
  town, needing no painting of its own; a town meant as one image became a
  panning one. On the town's street he made the way crooked and sloping to
  show it led up to a field.
* A town sketch was meant to show the damage of a battle (a boat blown onto
  the docks), which he forgot while painting the town as it normally looks.
* Many of the final designs for the rooms were drawn by the art lead,
  Larry Ahern.

## Bill Tiller and Bill Eaken, "LucasArts' Secret History #12: The Curse of Monkey Island" (undated)

[The International House of Mojo](https://mixnmojo.com/features/sitefeatures/LucasArts-Secret-History-The-Curse-of-Monkey-Island/5).
Primary: their answers. Read in full.

* Tiller drew about six variations of each room and ran them by the
  project leaders and scripters, to see which looked best and which worked
  best for the puzzle; then a clean drawing, scanned and painted, about a
  week or more a room depending on its size.
* He and the art lead went over each background design before it was drawn,
  to be sure it was designed right for the game.
* Designing backgrounds was a large part of designing the game: some
  puzzles were redesigned when the background they wanted wouldn't work
  with them, and the other way round. He worked with the animators too, so
  the art suited what they had to do.
* Eaken: the few backgrounds he painted for the game were mostly for
  cinematic scenes rather than rooms the characters walk around in.

## Mark Ferrari, "LucasArts' Secret History #5: The Secret of Monkey Island" (undated)

[The International House of Mojo](https://mixnmojo.com/features/sitefeatures/LucasArts-Secret-History-The-Secret-of-Monkey-Island/7).
Primary: his answers. Read in full.

* With the dithering of Loom mastered, on Monkey Island the background
  artists could think more about interesting camera angles and the map's
  layout.
* Once the design and its locations were settled, the artists tried to make
  each as interesting and atmospheric as possible; they also invented much
  of what went into the game. A room looking straight down a cliff
  staircase at a village was cut for space.

## Konstantinos Dimopoulos, "Exploring the Pirate Town of Mêlée Island" (2020)

[Film Stories](https://filmstories.co.uk/features/exploring-the-pirate-town-of-melee-island/).
Secondary, with Mark Ferrari's own words. Read through a summarising fetch.

* As the writer reports Ferrari's account: Gilbert wanted dramatic camera
  angles without correcting the perspective as the screen scrolled, so the
  buildings were drawn to look right when seen at the centre of the screen,
  which gave them their look of narrowing toward the base.
* Ferrari: doors that open suggest the player should be able to look
  inside, which means more backgrounds to draw and store; rooms not needed
  for play couldn't be added. So each door drops the player out of another
  door at random, which made the town feel real and was never used for a
  puzzle.
* Ferrari: with that palette and resolution nothing could look realistic;
  the world is believable because its rules for light and space are
  consistent.

## Tim Schafer, interviewed by Andy Kelly, "Tim Schafer on the making of Full Throttle" (2017)

[PC Gamer](https://www.pcgamer.com/tim-schafer-on-the-making-of-full-throttle/).
Secondary, with Schafer's own words. Read in full.

* Peter Chan drew on Mike Mignola's comics, whose backgrounds Schafer
  describes as minimal, with silhouettes and dark spaces that lead the eye
  to the characters and the scene's focal point; one of the biggest
  influences on the game's look.
* The verbs moved from a bar under the screen to the cursor partly because
  the artists wanted the whole screen for the art.

## Yujin Kiem, "Full Throttle Remastered: Curating a Classic" (2017)

[Game Developer](https://www.gamedeveloper.com/art/full-throttle-remastered-curating-a-classic).
Secondary, with Peter Chan's own words. Read through a summarising fetch.

* Chan: hard lighting, with spotlights and black shadows, kept his designs
  simple, needing only three values.

## Ben Chandler, "A Look at Graphics" series (undated)

"[Framing an Interactive Painting](https://adventuregamers.com/article/a_look_at_graphics_framing_an_interactive_picture)",
"[Lighting the Way](https://adventuregamers.com/?p=200610)",
"[Using Lighting to Convey Mood](https://adventuregamers.com/article/an_artists_analysis_using_lighting_to_cionvey_mood)",
"[Establishing the Scene](https://adventuregamers.com/article/a-look-at-graphics-establishing-the-scene)",
"[Details in the Distance](https://adventuregamers.com/article/a-look-at-graphics-details-in-the-distance)",
"[Shaping Perceptions](https://adventuregamers.com/article/a-look-at-graphics-shaping-perceptions)",
in Adventure Gamers, by Wadjet Eye's background artist, analysing his own
scenes and others'. Primary. Read through a summarising fetch.

* A background's first job is play: it is where the locked doors and the
  items are, and where characters walk. Playable scenes must be clear and
  neatly laid out, which keeps their angles, framing and distance within a
  fairly narrow range; dramatic angles belong to establishing shots, which
  can pan or tilt down into the playable view.
* Framing: put what the player uses toward the middle and what they don't
  around the outside, where the eye goes less, filling the screen rather
  than leaving a border, in effect painting each scene its own frame.
  Detail in the frame should add texture without catching the eye. Framing
  works by contrast of any kind (darkness, detail, colour, focus); it need
  not be dark foreground.
* In one game he kept the framing in oranges and the walkable areas in
  greys, blues and greens, so the two separate at a glance; without the
  difference in hue the scene is cluttered.
* Where architecture allowed nothing in the foreground, he added a nearer
  layer of wall and darkened the edges. Rounded framing can close a scene
  off and make a small play area fill the screen.
* Light leads the eye: the brighter thing wins. He keeps a scene's middle
  bright and its edges dim, so an important exit far to one side gets
  lit; light through a doorway at the top of stairs says the player can go
  there; light can mark where the player came in, or reveal an exit that
  can't be seen directly. Unclear exits, most of all in odd places, are a
  major cause of frustration.
* He checks the focal point by looking at the scene zoomed out, as a
  thumbnail. People in a scene draw the eye by themselves.
* Playability comes first: a scene too dark to tell where the player can
  go, what they can use or what things are fails, and so does a very dark
  room hiding a very small item.
* Distant, unplayable parts of a scene carry setting, mood and backstory;
  the eye judges distance by comparing the sizes of details. Bold, simple
  shapes read at a distance. A familiar shape tells where a way leads: a
  church door framed by matching stonework can stand for the whole church.

## Stuart Lilford, "The Background Art of Time Stone" (2017)

[Game Developer](https://www.gamedeveloper.com/art/the-background-art-of-time-stone-or-how-i-cheated-to-get-perspective-right).
Primary: a developer's account of his own game. Read through a summarising
fetch.

* On his earlier game, rooms drawn from hand-set vanishing points often
  looked wrong once the character was in them: walked around the room, the
  character's scale looked off, and he had to start over with new vanishing
  points and horizon.
* So he built each room roughly in 3D with stock models, with a scale
  figure of the character in it, and painted over the camera's view;
  lighting was worked out again while painting, not copied.
* Things that move or change (a door, a bookcase) were painted on their own
  layers in front of the background. The strip under the picture was kept
  free for the interface. He wished he had added foreground features.

## Fabrice Breton, "Creation of a Point & Click Screen, Part 1" (2015)

[Game Developer](https://www.gamedeveloper.com/art/creation-of-a-point-click-screen-part-1-the-graphics).
Primary: a developer's account of his own game. Read through a summarising
fetch.

* Keep the key items away from the screen's edges and spaced so they don't
  crowd one another; add, remove and move things for the sake of play.
* Anything animated or taken is drawn on its own layer, since it becomes a
  separate picture in the game.

## Adventure Game Studio manual (current)

"[Getting Started, Part 2](https://adventuregamestudio.github.io/ags-manual/v3/acintro2.html)",
"[Part 3](https://adventuregamestudio.github.io/ags-manual/v3/acintro3.html)",
"[Advanced Room Features](https://adventuregamestudio.github.io/ags-manual/v3/AdvancedRoomFeatures.html)".
Primary: documentation of another engine; only its points of craft are kept.
Read in full.

* The engine tests the bottom middle of a character against the walkable
  area, so draw the area a little smaller than the floor, letting the feet
  spill over its edge.
* Draw a walk-behind only where the character can actually be behind the
  scenery, judged from the walkable area and the character's height. Its
  baseline, normally at the scenery's lowest point, decides when the
  character is drawn behind it: only when standing behind it, as with a
  table in the middle of a room. Each piece of scenery gets its own.
* A room's edges, measured at the character's feet, are how far they must
  walk to leave; a character who won't move probably didn't start on the
  floor.
* Hotspots are for parts of the background that won't change; objects for
  things that move or are switched on and off. A walk-to point is where the
  character walks before using a hotspot, as in the LucasArts games.
* Scaling is set on the walkable areas: a fixed size for an area, or a size
  at its top and at its bottom with the character growing smoothly between
  them. Light levels on areas of the floor darken or brighten characters
  passing through, such as under a street lamp.

## AGS Critics' Lounge, background critiques (2009, 2011)

"[Paintings by Ben304](https://www.adventuregamestudio.co.uk/forums/index.php?msg=492474)"
(2009, page 4) and "[BG - Backs](https://www.adventuregamestudio.co.uk/forums/index.php?msg=579285)"
(2011), threads in which amateur and professional artists critique each
other's backgrounds. Secondary: community opinion. Read through a
summarising fetch.

* A low vanishing point shows less floor and so limits the walkable area;
  limiting depth spares the character from scaling; a horizon at the
  character's eye level makes the player feel present rather than watching
  from a camera on the wall (loominous). Work at the character's actual
  size (LeafThief); foreground objects drawn too big looked enormous in the
  game (Ben Chandler).
* Ask first what the background is for and which parts can be used, and
  map the place from above (Mad). The thread's author moved a building so
  the corners where the character comes in and goes out weren't hidden
  behind a foreground tree, and split the room into two screens, turning
  down scrolling for reasons of play.

## The International House of Mojo, Return to Monkey Island concept art (2022)

[legendofmi.com](https://legendofmi.com/conceptart/rmi/), captions to the team's
published sketches. Secondary. Read through a summarising fetch.

* A shop's first sketch tested its layout while fitting in the things the
  puzzles needed; it was too cramped and was widened when blocked out in
  flat colours.
* A ship was blocked out in 3D to see its shape from several angles, since
  fitting its rooms together was a puzzle for the whole team. For its deck
  an earlier angle was too limiting; the final one allowed many more
  scenes and room for events at the back.
* The team storyboarded every cutscene, close-up and complex scripted
  sequence.

## Charles Cecil, interviewed by Lewis Denby (2010)

[Game Developer](https://www.gamedeveloper.com/game-platforms/interview-revolution-s-cecil-on-a-career-of-storytelling).
Primary: his answers. Read through a summarising fetch.

* Broken Sword had more close-up screens and more mini-games, which he held
  were relevant to play and improved the game's feel, in answer to what
  players had come to expect.

## ScummVM, the SCUMM walk-box code (current)

[engines/scumm/boxes.cpp](https://github.com/scummvm/scummvm/blob/master/engines/scumm/boxes.cpp)
and [actor.cpp](https://github.com/scummvm/scummvm/blob/master/engines/scumm/actor.cpp).
Secondary: a reimplementation of the engine, read for how walk boxes
behave in SCUMM v6 games such as Day of the Tentacle. Read in full (the
parts on boxes).

* A box is four corners, not necessarily a rectangle, with flags, the
  number of the plane that hides a character standing in it, and a scale.
* A box's scale is either fixed, or taken from a scale slot that grows the
  size between two values from one height of the screen to another (or
  across it).
* Two boxes join only where their sides lie on the same horizontal or
  vertical line and overlap; the routes between boxes are worked out from
  those joins.
* A box can be made invisible: it joins nothing and is not a place to walk
  to. A locked box stops a character walking into it. Either can be marked
  to apply to the player alone, letting other characters through.
* A click outside every box sends the character to the nearest point in one.

## What the sources leave out

* Few speak to close-ups as a craft: Gilbert counts them apart from rooms,
  plans text over them, Cecil values them, and one team storyboarded them.
  None says how one should be composed.
* None gives a rule for where a character appears on arriving, beyond
  Chandler's light marking the way in and a critique keeping the way in
  clear of the foreground.
* No source gives a number of interactive things for one room; Tiller only
  warns that sparse rooms give puzzles away.

## Where they disagree

* **How much in a room.** Tiller wants rich detail, since sparse rooms
  give the solution away and detail rewards looking; yet he cut foreground
  gags players might mistake for the point of the scene. Chandler keeps
  detail that isn't played at the edges, made not to catch the eye, and
  wants playable scenes neatly laid out. Breton spaces key items apart and
  away from the edges.
* **Dramatic angles.** Chandler keeps playable scenes within a narrow range
  of angles and leaves drama to establishing shots. Tiller rejects one-point
  perspective and symmetry as dull and praises a warped perspective;
  Ferrari recalls Gilbert wanting dramatic angles, drawn to read at the
  screen's centre; Winnick expects different camera angles for big spaces.
* **Scaling and depth.** Gilbert expects most characters to stay full size,
  with scaling for special cases; critics on the AGS forum limit depth to
  avoid scaling at all; Monkey Island and AGS scale continuously across the
  floor. Lilford's characters looked wrong in depth until he checked them
  against a scale figure.
* **What lies in front.** Tiller frames with foreground objects, kept dark
  and soft; Chandler says framing needs contrast, not necessarily
  foreground, and adds a nearer layer of wall where nothing else fits;
  Lilford wished he had used foreground; a critique moved a foreground tree
  that hid the way in.
* **Finished art or rough first.** Not so much a disagreement as a change
  of practice: Gilbert made Monkey Island's final art while still
  designing, and Thimbleweed Park from wireframes of every room first; at
  LucasArts, sketched rooms were wired with stand-in characters before
  final art (Wilmunder, Tiller).
* **The floor's shape.** SCUMM's boxes are four-cornered and join only
  along straight horizontal or vertical sides (as ScummVM has it);
  Thimbleweed Park's are convex polygons of any number of sides; AGS paints
  the floor as a mask.
