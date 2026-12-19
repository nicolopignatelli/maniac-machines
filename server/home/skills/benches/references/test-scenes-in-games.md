# Test scenes in games

What game developers, engine makers and level designers say about the
isolated places they build to try a game's pieces: gyms, playgrounds and
test levels, test windows and viewers, test scenes for pictures and sound,
and the reference images and approvals that check them. In our words, with
where each point comes from; each point holds only as far as its source
says. "Primary" means the people who did the work are speaking, or an
engine's maker about its own tools. Pages online are cited by their link.
Where the sources disagree, the last section says so.

## Methods and Tools for Level Design, "Gym scene" (2023)

[methods-and-tools-for-level-design.netlify.app](https://methods-and-tools-for-level-design.netlify.app/gym-scene).
Secondary: a teaching reference, no author named, last updated 12 October
2023; draws on TychoBolt's 2020 "In Pursuit of Better Levels".

* A gym is a practice space for checking metrics, the character
  controller and mechanics before the real level is built; it counts as a
  kind of prototype.
* In it: rough blockouts of obstacles and interactables, variations of
  each mechanic (for example platforms for different jump techniques,
  moving platforms); interactables need not be finished assets.
* Left out: finished art and polish; resemblance to the planned level. It
  is explicitly not a level.
* Its job is to push the mechanics to their limits and find bugs early,
  and to turn up new ideas.
* Limits: it supports functional checks only; story and pacing can't be
  judged in it; it should not be used to build the actual level from a
  map.
* It says nothing about keeping the gym in sync with the game.

## Andrew Yoder, "Playgrounds" (2019)

[Game Developer](https://gamedeveloper.com/design/playgrounds-level-design),
4 April 2019. Primary: a designer, adapted from his GDC 2019 Level Design
Workshop talk.

* He contrasts a metrics test map with a "metrics playground": the test
  map measures distances; the playground puts those numbers in a context
  of play (for example evading and shooting enemies).
* The playground is kept current with the mechanics as the game changes.
* A metrics test map can confirm the code does what the numbers say, but
  it cannot tell you whether those numbers feel good.
* Final levels probably won't look like the playground, and that is fine.

## rcxa, "Building a Test Level" (2023)

[Vaults & Vampires devlog](https://rcxa.itch.io/vaults-and-vampires/devlog/654885/building-a-test-level),
around December 2023. Primary: an indie developer.

* The first quick test scene was discarded because it didn't reflect the
  movement the real game would ask of the player.
* The new test level has one section per mechanic, each introduced on its
  own (pillars of graded heights for jump reach; boxed-in gaps for moving
  and rotating platforms, with a cheap way back after a fall).
* Planned: a version of each section without the safety boxes (the skill
  in open space), checkpoints, and a hub where each new platform type gets
  its own branch.
* Aim: every planned mechanic represented in the test level, so
  functionality is easy to check and early playtests have something to
  play; built before committing to real levels. It grows as mechanics are
  added (no formal upkeep process described).

## Robert Yang, "How to graybox / blockout a 3D video game" (2017)

[Radiator blog](https://www.blog.radiator.debacle.us/2017/09/how-to-graybox-blockout-3d-video-game.html),
15 September 2017. Primary: a designer and teacher; a 2021 note points to
his newer book chapter.

* Graybox = a rough level from primitive boxes, built in the actual engine
  so it can be walked in-game.
* Decide the game design (difficulty, combat or not, mood) first;
  otherwise the graybox is wasted work.
* Put a human-scale reference in every area; place player controller,
  NPCs and pickups once a section is substantial enough to test. Test
  early rather than finishing everything first.
* Leave out how it looks; texturing waits for the art pass.
* Write down intent: which dimensions are fixed, which walls are cosmetic,
  what each gray block stands for: "no one can read your mind".
  Paint-overs or moodboards communicate the intended look.
* Pitfalls: building too much before testing; exporting to a modelling
  tool too early (later changes then happen outside the engine); expecting
  the layout to survive the art pass unchanged. Discarding work is normal.

## Jason Weesner, "Classic problems with level design" (2011)

[Game Developer](https://gamedeveloper.com/design/opinion-classic-problems-with-level-design),
3 August 2011. Primary: a designer at Sanzaru Games; a reprint from
#altdevblogaday.

* Block mesh is the best statement of the collision the gameplay needs,
  so it cannot always change much once art starts; artists can find it
  abstract.
* Art wants layouts near-final because changes cost more as art
  progresses; hand off the parts that are playable instead of waiting for
  all of it.
* Levels started before the mechanics exist lead to rework or mechanics
  forced into spaces that don't suit them.
* Most levels go through at least two major revisions; artists may lose
  work.

## Unity, "The placeholder asset problem" (2026)

[Unity blog](https://unity.com/blog/placeholder-asset-problem), 11 May
2026. Primary for Unity's own advice, secondary for the research it cites;
promotional.

* It claims playtesters can't fully separate visual quality from game
  quality, so feedback on feel can be feedback on visuals.
* It recommends a "visual minimum": recognisable silhouettes, colour
  separation of actors from background, basic material difference.
* Greyboxing still fits isolated maths (for example jump arcs), ideas
  likely to be cut, and pure layout checks.
* Its evidence is thin: one GDC demo (Juice It or Lose It), one paper, one
  hypothetical.

## Ron Gilbert, Thimbleweed Park development blog (2015–2016)

[blog.thimbleweedpark.com](https://blog.thimbleweedpark.com/). Primary.

### "[Scripting Test](https://blog.thimbleweedpark.com/scripting_test.html)" (20 January 2015)

* A standalone test window (no room, background or interface) running
  real engine scripting: 20 threads each moving a sprite between random
  points, to prove SCUMM-style concurrent scripts work in Squirrel.
* Shown publicly as a technical test, not a look.

### "[We're Walking And We're Walking](https://blog.thimbleweedpark.com/were_walking_were_walking.html)" (25 January 2015)

* He tested the new actor system's walking with one character, temporary
  key bindings to change direction, start and stop, then walk-to on click.
* Judged by feel over time: the first impression was good; after about
  ten minutes of clicking it "doesn't feel right".
* He used a reference build side by side: ran Maniac Mansion in ScummVM,
  timed a character crossing the screen, and matched the walk speed to it.
* Outcome: movement along the dominant axis, horizontal about twice the
  vertical speed (fake perspective), sub-pixel movement kept but noted as
  less "authentic".
* The animator (Gary Winnick) flagged the animations as exaggerated test
  art; the style decision was still open.
* The post also covers the export pipeline (Aseprite command-line export,
  TexturePacker sheets).

### "[TesterTron3000](https://blog.thimbleweedpark.com/tester3000.html)" (2 May 2015)

* It descends from SCUMM autoplay scripts (first written to keep
  trade-show demos moving): pick an object, pick a verb, do it.
* The Thimbleweed Park version walks the room's touchable objects, tries a
  few verbs at random, waits while the actor walks or talks (logging a
  time-out after 30 seconds), and logs every action with a timestamp. It
  runs overnight and is checked each morning for crashes and stuck spots
  (for example gaps between walk boxes).
* It finds "one frame" bugs (two actions a frame apart before state
  updates) that human testers rarely hit.
* It is deliberately unguided, to do what the team didn't anticipate.
* No seeding or replay is described; the action log is the trail. It did
  not yet use inventory-on-inventory or dialogue choices.

### "[Walking and Talking](https://blog.thimbleweedpark.com/walktalk.html)" (31 August 2015)

* The animation system was rewritten so layers (head, body, mouth) play at
  once, to avoid a talking variant of every animation.
* The footage is presented as a test, not final animation.
* Method: try it, live with it for a while, tweak. A head bob (1 pixel, up
  20% of the time) drew mostly negative reader reactions; Gilbert later
  said in a comment they would cut it.
* No test room is mentioned.

### "[Zero Bugs](https://blog.thimbleweedpark.com/zero_bugs.html)" (16 November 2016)

* Testing was human: daily triage, A/B/C severity, code lockdown because
  every fix risks a regression.
* In a comment: game play is fluid and hard to test automatically; the
  engine side would be more sensible to automate.

## Mike Bevan, "The SCUMM Diary: Stories behind one of the greatest game engines ever made" (2013)

[Game Developer](https://gamedeveloper.com/design/the-scumm-diary-stories-behind-one-of-the-greatest-game-engines-ever-made),
12 July 2013. Primary: an interview with Aric Wilmunder by email; Gilbert
is described second-hand.

* SCUMM's tooling had separate viewers and editors per element: FLEM (room
  objects, their states, walk boxes, a preview of clipping planes), BYLE
  then CYST (costume animation: frame cycling, facing direction), SPIT
  (fonts); SPUTM was the development interpreter.
* Rooms were wired up within weeks from scanned sketches, with placeholder
  actors borrowed from other games, so layouts could be tried before final
  art; art, animation and walk boxes proceeded in parallel.
* Scripters recompiled only the changed script to try it.
* For training, Gilbert cut a recent game down to one room full of objects
  that demonstrated the engine's capabilities.
* Wilmunder notes that knowing the solutions spoiled his own playtesting.

## Epic Games, Unreal Engine 5.9 documentation

Pages of the Unreal Engine docs, each cited by its own link. Primary:
vendor docs on its own framework.

### "[Functional Testing](https://dev.epicgames.com/documentation/unreal-engine/functional-testing-in-unreal-engine)"

* A functional test is an actor placed in a level; the level is the
  test's stage. Logic can be in the level script (simple, one level) or a
  subclass (complex or reused across levels).
* Lifecycle: prepare (may span frames), wait until ready, run, finish,
  clean up. Cleanup is stressed as essential so later tests start from a
  usable state; actors can be registered for automatic destruction.
* An observation point puts the player at a fixed position and rotation at
  start.
* Ground-truth data: a stored known-good result; if none exists the
  current result becomes the expectation; it can be reset.

### "[Screenshot Comparison Tool](https://dev.epicgames.com/documentation/en-us/unreal-engine/screenshot-comparison-tool-in-unreal-engine)"

* Screenshot tests are actors placed in a level (or a capture inside
  another functional test), with per-test resolution, a delay before
  capture, and optional capture of a single buffer.
* An option switches off noisy rendering (anti-aliasing, motion blur,
  SSR, auto-exposure, contact shadows) to make captures repeatable.
* Tolerance presets (zero to high, default low because TAA varies per
  pixel), custom per-channel and local/global error limits, AA-shift and
  luminance-only modes.
* The first run has no reference: the capture is flagged and a person
  approves it as ground truth (this needs source control). Later runs pass
  or fail against it.
* The review UI shows ground truth, difference and incoming images with a
  blend slider; a capture can replace the reference or be added as an
  accepted alternative (for example for different hardware), keyed by
  platform, RHI and shader model.
* Old reports are not cleared automatically.

## Unity, Graphics Test Framework manual (package 8.9)

[Unity documentation](https://docs.unity3d.com/Packages/com.unity.testframework.graphics@8.9/manual/index.html).
Primary: vendor docs.

* Each scene in the build list becomes a test case; the test waits a
  frame after load, renders, and compares to a reference image.
* References are stored per colour space, platform and graphics API, with
  a shared base folder as fallback.
* Bootstrapping references: run with none (tests fail but output images),
  extract them, a person reviews them, rename them to references, rerun to
  confirm.
* Two thresholds: per-pixel difference, and the share of the image allowed
  to differ.
* Filters exclude scenes from configurations they don't apply to.

## Aras Pranckevičius, "Testing Graphics Code, 4 years later" (2011)

[aras-p.info](https://aras-p.info/blog/2011/06/17/testing-graphics-code-4-years-later/),
17 June 2011. Primary: a graphics programmer at Unity.

* Graphics programmers write small test scenes for their own features
  (fog modes, deferred-lighting corner cases).
* Each scene runs a set number of frames at a fixed timestep, with a
  screenshot each frame, compared to a per-platform known-good image; some
  platforms allow a few wrong pixels because GPUs aren't fully
  deterministic.
* Failures keep the expected, the actual and a contrast-boosted diff
  image.
* Feature tests double as regression tests; each regression found by QA
  or users gets a new test.
* Testing should not get in the way of actual programming; it is not
  exhaustive.

## Jon Valdés, "Testing Rendering Code at Frostbite" (2024)

[REAC 2024 slides](https://enginearchitecture.org/downloads/Testing_Rendering_Code_at_Frostbite-REAC.pdf).
Primary: an engineer at EA's Frostbite; slides, which the author says
differ from the talk.

* Code, test data and reference screenshots always live in the same
  workspace.
* Screenshot tests: several cameras per test level; for each, switch
  camera, run setup commands, capture, send to the harness, run teardown,
  repeat. The test levels shown are flat colour-coded geometry, not game
  art.
* Per-platform and per-vendor reference images; about 34,000 references,
  flagged as past the pain threshold.
* Against code-level render tests (no level, no scripting, exact
  comparison): screenshot tests are cheap now and costly later; render
  tests the reverse.
* "Correct" is a moving target for approximate techniques, and some
  complex cases can't be set up in code: the reasons screenshot tests
  persist.
* Quality recipe: no data shared between tests, a fully deterministic
  mode, exact comparisons, each test covering only one or two systems.
* Avoid fixed delays before capture; wait on events (delays pass locally
  and fail on slower farm machines).
* Pains: comparison both too lenient and too strict, false positives and
  negatives; inspecting, updating and generating references takes
  forever. They built a review tool for speed: fast inspection, bulk
  update, comparison views, keyboard driven.
* Worth it: many regressions caught early; tests help debugging.
* Some teams only want to know an object is roughly there, not per pixel.

## Bart Wronski, "How (not) to test graphics algorithms" (2019)

[bartwronski.com](https://bartwronski.com/2019/08/14/how-not-to-test-graphics-algorithms/),
14 August 2019. Primary: a graphics engineer; the studio is not named.

* Exact golden-image tests per feature: any pixel change failed and
  blocked the team until someone re-blessed images (about 1,000 a week
  under pressure); global changes (for example inverse-Z) forced
  re-blessing everything, which can hide real regressions.
* They missed real bugs and were hard to diagnose; the tests lived apart
  from the code; adding one needed level editing, camera scripting and a
  separate data repository.
* Authored ad-hoc scenes (for example a head mesh) only show whether it
  "looks right".
* He prefers small synthetic inputs checked numerically, next to the code,
  and keeping a few (10 to 15 at most) golden scenes as end-to-end smoke
  tests, investigated thoroughly when they change.

## Tomas (Wube), Factorio Friday Facts #60, "Tests all around" (2014)

[factorio.com](https://factorio.com/blog/post/fff-60), 14 November 2014.
Primary.

* Unit tests with mocks (no graphics or game data) against integration
  tests running the whole game with data.
* Integration pattern: make a small map, place a few entities, run a
  number of updates, check expected conditions (for example a tricky belt
  arrangement).
* A CRC of the game state is compared against saved values after (and
  sometimes during) each test; saved values are regenerated when logic
  changes on purpose; this catches breaks in determinism.

## Klonan (Wube), Factorio Friday Facts #315, "New test servers" (2019)

[factorio.com](https://cf-www.factorio.com/blog/post/fff-315), 4 October
2019. Primary.

* A "heavy" mode saves and reloads every tick and compares a map checksum
  before and after: very slow, critical for determinism bugs; it now runs
  automatically after each commit so developers needn't run it locally.

## Rick Hoskinson, "Determinism in League of Legends: Introduction" (2017)

[Riot Games](https://www.riotgames.com/en/news/determinism-league-legends-introduction),
20 June 2017. Primary.

* Determinism work began to get fast, repeatable tests driven by recorded
  inputs.
* Each game records its server inputs, match settings and configuration;
  the server can replay them to any moment, faster than real time.
* Later versions added an automated test system to keep determinism from
  regressing.

## Michael Zenke, on Bungie's "Halo 3: An Audio Postmortem" (2008)

[Engadget](https://www.engadget.com/2008/02/27/halo-3-outtakes-full-metal-jacket-and-ranting-lesbian-space-marin/),
27 February 2008. Secondary: a report of a GDC 2008 talk by Bungie's audio
team.

* Bungie's audio team had a large in-engine room ("the stripey room")
  whose bands are made of every material in the game, to compare sound
  against each surface.
* They dropped a vehicle in to show how its sound degrades with distance
  (the fading system).

## Halopedia, "Audio Testing Environment"

[Halopedia](https://halopedia.org/Audio_Testing_Environment). Secondary: a
fan wiki citing a Bungie audio profile for Halo: Reach.

* The same room is described as a long corridor of colour-coded material
  stripes; any vehicle or character can be loaded; it is used to test
  effects and to hear how music sits in an environment.

## Timothy Ryan, "A Team-Oriented Approval Process" (2018)

[Game Developer](https://gamedeveloper.com/audio/a-team-oriented-approval-process),
10 December 2018. Primary: a producer's blog; the studio is not named.

* Sign-off per feature, level or milestone by leads of each discipline; a
  single approver is a single point of failure; approvers from another
  discipline may hold a sign-off for a problem in their area.
* Make approval status visible (a whiteboard, later a wall monitor);
  record decisions and feedback in a shared checklist.
* Testers alone can't approve: they may not know what animators or sound
  designers look for.
* Pitfalls: approvers joining late and sending work back to concept;
  approvers vanishing without a proxy; design by committee.

## Where they differ

* **Numbers or feel.** The gym page and the test-map side of Yoder treat
  isolation as the way to fix metrics; Yoder and Gilbert both say the
  numbers passing doesn't mean it feels right. Yoder wants play context
  around the metrics; Gilbert judged by living with it and by side-by-side
  comparison with a reference game.
* **How much look a test scene needs.** The gym page, Yang and the
  Frostbite test levels leave the look out. Unity's placeholder post says
  too little art distorts feedback on feel, so keep a visual minimum.
  Weesner says blocky layouts are hard for artists to read.
* **Golden images.** Unreal, Unity and Aras make image against approved
  reference the core mechanism, with tolerance and per-platform
  references. Wronski says exact goldens per feature are a trap; keep few,
  as smoke tests. Valdés is in between: keep them, make them
  deterministic, narrow (one or two systems) and exact where possible,
  and invest in fast human review, because review cost is what hurts.
* **Who makes the first reference.** All the image systems take the first
  capture and have a person approve it; none makes a reference any other
  way.
* **Breadth.** Vaults & Vampires wants one test level holding every
  mechanic; Frostbite and Wronski want each test isolated with no shared
  data.
* **Automation in adventure games.** Gilbert used random autoplay to find
  crashes and stuck states, but said in 2016 that play itself is hard to
  test automatically, and relied on human testers.
* **Gaps.**
  * Animation viewers or test rooms that show every animation in every
    direction: nothing primary beyond SCUMM's costume tool (BYLE/CYST,
    via Wilmunder) and Gilbert's walk test; no practice for systematic
    coverage.
  * Sound test menus and jukeboxes as developer tools: no developer
    speaking. Audio test rooms rest on one secondary report of a Bungie
    GDC talk and a fan wiki.
  * Palette or colour test rooms and lighting test scenes for art
    direction: none.
  * Keeping test levels in sync with the game, and test scenes rotting:
    only Yoder's one line and Valdés's "code and data in one workspace";
    no account of decay.
  * Art directors reviewing elements in isolation and signing off, and
    the gap between the isolated look and the in-game look: only Ryan's
    general approval process; no primary account of in-engine art review.
  * Seeded randomness and input replay in a small (adventure) game:
    Factorio and Riot cover determinism at scale; TesterTron logs but
    doesn't seed.
