# Components in isolation

What the makers of component workshops (Storybook, Chromatic) and
practitioners writing about their own practice say about building interface
components in isolation, one state at a time, reviewing them, and checking
them against approved pictures. In our words, with where each point comes
from; each point holds only as far as its source says. Pages online are
cited by their link; where a page shows no date, none is given. Where the
sources disagree, the last section says so.

## Storybook, documentation (undated)

Pages of the Storybook docs, each cited by its own link. Primary: the
tool's makers (Storybook, with Chromatic).

### "[Why Storybook?](https://storybook.js.org/docs/get-started/why-storybook)"

* Frontends now carry many variations (devices, browsers, accessibility,
  async states), so a mature project ends up with thousands of variations
  across hundreds of components. Mixed-in business logic and app context
  make them hard to debug.
* Storybook is a small workshop used only in development, running next to
  the app. It renders each component in its own iframe and drives it with
  props, mocked data or faked events, without starting the whole app.
* Each variation is saved as a story: a declarative description of props
  and mock data. A component has several stories, one per state, for
  checking both look and behaviour.
* The payoff is largest for edge cases that are tedious to reach by
  clicking through the running app. Addons can mock context, API requests
  and device features.
* Stories index every component and state, which helps people find and
  reuse existing UI. Documentation is generated from them.
* Stories show how the UI actually behaves, not how it was meant to
  behave, so they keep everyone aligned on what is in production.
* Stories give reproducible UI states for spot checks during development.
  The same stories feed interaction, accessibility and visual tests, and
  other runners (Vitest/Jest, Playwright, Cypress, Axe, Chromatic).
* A published Storybook gives stakeholders a shared, interactive place to
  review and sign off. Run in CI, review and approval become part of the
  normal workflow.

### "[How to write stories](https://storybook.js.org/docs/writing-stories)"

* A story captures one rendered state of a component: its annotations say
  how the component looks and behaves for a given set of args (args = the
  component's inputs or props).
* The story file sits next to the component file and is used only in
  development, never in the production bundle.
* By default a story renders the real component with its args. A custom
  render function can wrap or compose the component; args should still be
  spread onto it so controls keep working.
* Examples of state sets: Primary; EmptyForm / FilledForm; for a list,
  Empty / OneItem / ManyItems. A component can have many stories, and
  stories can build on one another.
* Story names default to the export name (UpperCamelCase). A `name` field
  gives a friendlier label in the sidebar.
* Stories reuse args from other stories (spread one story's args and
  change a few values). Composite components can import their children's
  story args, so updating a child's story updates the parent's. The page
  notes this reuse is easier to maintain than copying values by hand,
  though it limits use of args for complex composites.
* Each arg can be edited live in Controls, which helps teams stress-test
  edge cases.
* Hooks inside stories are called an advanced case. Args are preferred.
* Play functions run interactions and assertions after render. Decorators
  wrap stories. Parameters configure addons.

### "[Component Story Format (CSF)](https://storybook.js.org/docs/api/csf)", API reference

* CSF is an open, ES-module-based standard for stories: a meta describing
  the component and shared settings, plus one named export per story.
* Annotations (args, parameters, decorators, play, tags) layer at project,
  component and story level. Story overrides or merges with component,
  which overrides or merges with project.
* Export names become display names in start case. The `name` field sets a
  custom display name while keeping the story's ID stable, which matters
  for third-party tools such as visual test baselines.
* Story files can also export non-story data or helpers.
  `includeStories`/`excludeStories` decide which exports count as stories.

### "[Decorators](https://storybook.js.org/docs/writing-stories/decorators)"

* A decorator wraps a story with extra rendering: layout or markup the
  component needs to look right on its own (for example padding), or
  providers such as a theme.
* Decorators exist at story, component and project level. They run project
  first, then component, then story.
* A decorator can read the story's args, globals and parameters and change
  its behaviour.
* For components that load their own data, decorators can supply mocked
  data without refactoring the component to take that data as an arg.
* Advice: keep the story itself a clean rendering of the component under
  test. Extra markup belongs in decorators, not in the story's render
  output.

### "[Mocking modules](https://storybook.js.org/docs/writing-stories/mocking-data-and-modules/mocking-modules)"

* Purpose: control a component's dependencies (internal utilities,
  external packages) so the component can be isolated and tested without
  the real implementations.
* Examples of what to mock: application state (a session reader),
  randomness (pin a UUID generator to a fixed value), dates (fix the
  current date with mockdate).
* For determinism: set known return values for every mocked dependency
  before each story, fix the date before each story and reset it
  afterwards, keep mock files free of side effects so they don't leak into
  other stories.
* Spies keep real behaviour while allowing assertions. Full mocks or mock
  files are for code that must not run at all (server-only code, side
  effects).
* Mock functions are reset before each story renders.

### "[Building pages with Storybook](https://storybook.js.org/docs/writing-stories/build-pages-with-storybook)"

* Page-level components are harder to isolate because they carry more
  complexity. Three approaches:
  1. Keep components presentational up to the screen. Connected logic
     lives in a wrapper outside Storybook. Stories need no setup and all
     data lives in args. Costs: existing apps may not be built this way,
     data has to be passed down far, and incremental loading is harder.
  2. Mock the connected component's dependencies at each layer: imports,
     network requests, providers.
  3. Split container and presentational code and inject containers
     through context. Stories supply mock containers and the app supplies
     real ones. Costs: needs a strict split that is hard to retrofit.
     Gains: avoids tedious mocking.

### "[Interaction tests](https://storybook.js.org/docs/writing-tests/interaction-testing)" (play functions)

* A play function runs after render and simulates user actions (clicks,
  typing, submit) to put the component into the state under test, then
  asserts on the result.
* Determinism: mocked values such as a fixed Date can be set before mount.
  State is reset before each story or by a cleanup so stories stay
  independent.
* Reproducibility: since stories run in a browser, anyone with the story's
  URL can reproduce a failure without extra setup. Publishing Storybook in
  PRs gives a shared reference.
* The Interactions panel steps through each interaction (pause, rewind,
  step) and highlights the failing step. Related steps can be grouped and
  named.

### "[Visual tests](https://storybook.js.org/docs/writing-tests/visual-testing)"

Storybook with Chromatic.

* Visual testing snapshots every story and compares it with a baseline,
  the last known good snapshot. Once enabled, every story becomes a test
  with no extra test code.
* Visual tests compare rendered pixels, which is what users see. DOM
  snapshot tests compare markup, and since code changes don't always
  change the look, they yield more false positives.
* The first build creates the baselines.
* Changed stories are flagged. Intentional changes are accepted as the new
  baseline. Otherwise the story is fixed and the tests are rerun.
* Accepted baselines travel with the branch, so changes accepted locally
  are not reviewed twice in CI. A required CI check can block UI
  regressions from merging.

### "[Snapshot tests](https://storybook.js.org/docs/writing-tests/snapshot-testing)"

* DOM/HTML snapshots are cheap to create but noisy to maintain when they
  hold too much: a one-token change buried in a long class string is hard
  to spot in the diff.
* Snapshots cover markup and CSS, not what users see. Visual tests are
  preferred for appearance and interaction tests for behaviour. Snapshots
  remain useful for non-visual output (for example, checking that an error
  is thrown).

## Storybook, "Intro to Storybook: Build a simple component" (tutorial, React, undated)

[Storybook tutorials](https://storybook.js.org/tutorials/intro-to-storybook/react/en/simple-component/).
Primary; no author named.

* The Task component's states come from its designs: inbox (default),
  pinned, archived. The stories are written before the UI is built.
* Stories are named for the state (Default, Pinned, Archived). Mock data
  and stubbed callbacks sit in shared exports that are excluded from the
  story list.
* Pinned and Archived reuse Default's data and change only the state
  field: one change per story.
* Advice: a story for each distinct visual or behavioural permutation, as
  many as needed. Cover every state so the UI can be tested in isolation
  and bugs caught early.

## Storybook and Chromatic, *Visual Testing Handbook* (undated)

[Storybook tutorials](https://storybook.js.org/tutorials/visual-testing-handbook/react/en/introduction/),
maintained by Chromatic. Primary; no author named on the page (the
introduction is written in the first person and says it was co-written
with a colleague named Tom).

### Introduction

* Whether a UI looks right is subjective (browser, device, taste), so a
  person must look. Checking everything by hand on every commit is too
  slow.
* Visual testing combines human judgment with machine efficiency. People
  are not removed: tools point their attention to the changes that need
  it. The authors say the approach comes from research into teams like
  Microsoft, BBC and Shopify.
* Unit tests struggle to show which HTML/CSS details change the look. DOM
  snapshots are hard to judge from markup and break on internal changes
  that don't alter the look.
* Workflow: isolate components and save each supported case as a story;
  developers check stories by eye while building; a tool captures an image
  of every story in a consistent browser; each commit's images are
  compared with accepted baselines, and the developer either approves an
  intended change or fixes a bug.
* Visual testing takes effort, but the handbook argues it is less work
  than chasing false positives and rewriting tests for small UI changes.

### Component explorers

* A component explorer separates UI concerns from business logic and app
  context. It is a small sandbox next to the app that shows a component's
  variations, saves them as stories and documents them.
* Reasons for isolation: fewer bugs (each state can be checked on its
  own); faster development (no "state pollution" from other parts of the
  app); easier collaboration (code-only PRs show UI work incompletely, so
  designers, PMs and QA can judge whether it looks right).
* Mocking lets complicated edge cases be reproduced. No rule is given for
  how many states.

### Workflow

* TDD defines expected behaviour for concrete inputs ("states") up front,
  but it struggles with UIs: tests are hard to define in advance, modules
  are hard to isolate, and output is subjective.
* A story is a visual test case: one per state you care about. Execute =
  Storybook renders the story. Verify = a person looks. The same case can
  switch to automated verification (images against baselines) with only
  the verify step changing.
* Human verification is robust to code changes that don't affect
  appearance.
* When a design specifies components' inputs and outputs, pairing it with
  visual tests comes close to TDD.

### Visual TDD

* Write the stories (visual test cases) first, check them, implement,
  compare with the design, iterate. Building one case at a time is
  optional.
* States are taken from the designer's spec for different data and app
  conditions. Example: Paginated, HasData, Loading, Empty (Empty is
  Loading's args with the flag off).
* Start with a bare placeholder to prove the setup, then build one
  variation until it matches the spec, then the next.
* Re-check every story after each change so the work covers all states,
  not only the one in progress.

### Automate

* Machines detect changes in appearance and a human reviews them.
* The first run's image of each story becomes the baseline. Each commit is
  compared pixel by pixel, and the developer decides whether each
  difference is a bug or intended.
* Intended: accept, which updates the baseline. Unintended: fix the code.
  The example is a designer rejecting a red border, so the change is
  reverted.
* Accepted baselines move with branches on merge, so each one is accepted
  only once.
* Visual tests should run on every PR with UI changes, large or small.

## Tom Coleman, "Component-Driven Development" (2017, updated 2025)

[Chromatic blog](https://www.chromatic.com/blog/component-driven-development/),
10 February 2017. Primary.

* CDD builds UIs from the component up, ending with screens.
* Benefits listed: focused development (states such as loading or error
  are hard to reach in the full app); more UI coverage (listing every
  relevant state shows the component works in all expected cases);
  targeted feedback (reviewers look at one component at a time, which
  makes design discussions precise); reusable libraries; parallel work;
  visual testing as "Visual TDD".
* A component explorer is a separate app that shows components in their
  test states.
* A state is essentially a visual test case, a typical input to the
  component. In React, states come from props and context, and the
  important ones are listed in code.
* After a change, the developer goes through the component's stories to
  confirm it still works in every state.
* One developer can get most of the benefit without the team adopting it.

## Chromatic and community, "Component Driven User Interfaces" (undated)

[componentdriven.org](https://www.componentdriven.org/). Primary; the term
is credited to Tom Coleman, 2017.

* Components have a defined API and a fixed set of states, and keep their
  state apart from business logic, so they can be recombined.
* Each component is tied to a fixed series of mocked states. Mock data
  also simulates pages in hard-to-reach states and edge cases.
* Workflow: build one component at a time in isolation, defining its
  states; combine into composites; assemble pages with mock data for edge
  cases; only then connect pages to real data and backend.
* Testing at the component level is described as more precise than
  testing whole screens and makes bugs easier to pinpoint.

## Chromatic, documentation (undated)

Pages of the Chromatic docs, each cited by its own link. Primary: vendor
docs.

### "[Visual tests](https://www.chromatic.com/docs/visual/)"

* Each test is rendered in a cloud browser and captured. All run at once.
* Each snapshot is compared pixel by pixel with its baseline, the approved
  "before" image.
* On a difference, the person confirms it is intended or fixes the error.
* The page gives no criteria for how reviewers decide.

### "[Branches and baselines](https://www.chromatic.com/docs/branching-and-baselines/)"

* A baseline is the last known good snapshot of a story in a given mode.
* A baseline changes only when someone accepts a change. Until then, the
  previous one stands. Changes that are denied or not yet reviewed are
  skipped when picking the next baseline.
* Baselines follow git: a new branch inherits them from the commit it came
  from, and merging carries accepted baselines across. Branches that
  haven't synced with main keep stale baselines, which show
  already-approved changes as new diffs (false positives).
* Accepting a snapshot accepts it for every browser.
* Rewritten history (rebase, revert) can leave orphaned builds in baseline
  history and produce wrong comparisons. A flag discards them, after which
  earlier acceptances need review again.
* UI Review, unlike UI Tests, does not use baselines: it compares the
  branch's latest snapshots with the merge-base build.

### "[UI Review](https://www.chromatic.com/docs/review/)"

* UI Review is a separate workflow in which stakeholders approve or
  comment on intended visual changes before they ship. It is tied to a PR.
* Developers, designers, PMs and others are invited as collaborators.
  Reviewers can be assigned by hand, as defaults on every review, or
  automatically by which components changed.
* The changeset shows head against base side by side, with a toggleable
  highlighted diff.
* Comments are threaded on the specific snapshot. Threads must be resolved
  before the review passes.
* A review passes once the changeset is approved, every discussion is
  resolved and every assigned reviewer has approved. Until then it is
  pending. Its status can be a required PR check.

### "[Unstable tests](https://www.chromatic.com/docs/troubleshooting-snapshots/)" (troubleshooting snapshots)

* An unstable test renders differently across repeated runs with no code
  change.
* Randomness: hard-code inputs or use a seeded generator. Intentionally
  random stories can be left out of tests, or stabilised only under test.
* Mocked data that doesn't arrive in time shows a loading state. Assert on
  the final state before capture.
* Time: fix the clock (for example with mockdate). A delay for
  slow-settling UI hides the symptom rather than fixing the cause.
* Animations: entrance effects need the capture after they end. Text
  changed by transitions: start the story in its final state or turn the
  transition off.
* Fonts: serve them locally and preload them, since late fonts shift text
  and measured dimensions.
* Images: upstream compression or CDNs make identical images differ.
  Serve identical static files.
* Network: slow hosts can miss the capture window. Serve resources
  statically.
* Environment: case-sensitive paths that work locally can fail on the
  Linux capture machine. Emoji sets differ by OS and have no workaround.
* Layout: viewport-relative heights, scroll areas, fixed/sticky elements
  and fractional pixel sizes produce unstable or cut-off captures. Fix
  sizes with a wrapper of explicit dimensions.
* Ignored regions only work if baseline and new snapshot have the same
  size and position.
* The page recommends starting from a trace of the capture (network,
  console, DOM).

### "[Animations](https://www.chromatic.com/docs/animations/)"

* CSS transitions and animations, SVG animations and videos are paused so
  timing differences between runs don't cause false positives. By default
  CSS animations are paused at their last frame, and this can be switched
  to the first frame.
* JavaScript animation libraries are not controlled. Disable them under
  test, or wait in a play function for a completion marker before
  capture, or swap in a static image.
* GIFs and videos are paused at the first frame (or the poster).
* Animations that can't be disabled: add a delay or ignore the element.
* Recommended order: disable, then assert completion, and only then delay
  or ignore.

### "[Delay](https://www.chromatic.com/docs/delay/)"

* A story gets up to a fixed time window to render before capture, plus
  more for interaction tests.
* A delay sets a minimum wait before capture, for async work or
  animations of known length.
* Assertions are more precise: capture waits until they pass. Ignore
  regions suit continuous animations or third-party elements.

### "[Modes](https://www.chromatic.com/docs/modes/)"

* A mode is a named set of global settings (viewport, theme, locale,
  background). One story captured in N modes yields N snapshots.
* Each mode has its own baselines and approvals, keyed by the mode's name
  rather than its values: change the values under the same name and the
  old baseline is compared; rename it and a new baseline starts.
* Each added mode multiplies snapshots and reviews for the stories it
  applies to. (The page gives no number.)

### "[Overview](https://www.chromatic.com/docs/)"

* Tests still unstable after stabilisation are flagged as unstable and
  don't block the build.
* Interaction tests are captured only after their play function finishes.
* Only tests affected by changed files (from git history and the
  dependency graph) need to be captured.

## Varun Vachhar, "SteadySnap" (2025)

[Chromatic blog](https://www.chromatic.com/blog/steadysnap/), 3 September
2025. Primary; a vendor feature post.

* Flake comes from capturing at arbitrary moments (mid-load,
  mid-animation), async work (assets, API responses, re-renders), dynamic
  content (animations, transitions, autoplay video), side effects that
  repaint, and generated content that varies slightly.
* The remedy: wait until network, assets and rendering are stable; freeze
  animations and video; take several renders and keep the most stable
  one.

## Varun Vachhar, "Structuring your Storybook" (2022)

[Storybook blog](https://storybook.js.org/blog/structuring-your-storybook/),
1 February 2022. Primary.

* Hierarchy comes from title prefixes. The right grouping depends on how
  the team works (atomic levels, function, status); there is no single
  answer.
* Per component, stories by kind: an overview (what it does, when to use
  it); a playground with every input on controls; feature stories for
  states and variants, compared to unit test cases; recipe stories showing
  the component with others in realistic scenarios.
* Keep story order consistent across components of the same type so
  navigation is predictable.
* The number of stories depends on the component's use: an atomic
  component may warrant an API breakdown that a connected component or
  page doesn't need.

## Brad Frost, *Atomic Design*, chapter 3, "Tools of the trade" (2016)

[atomicdesign.bradfrost.com](https://atomicdesign.bradfrost.com/chapter-3/).
Primary.

* Patterns nest (atoms into molecules into organisms into templates into
  pages), so a team can work on one pattern while seeing its effect on the
  whole layout.
* Pattern Lab shows variations such as active or disabled tabs, which
  static design tools rarely capture.
* Pseudo-patterns: a variant file inherits the base pattern's data and
  overrides some values. One flag can change a whole UI (for example an
  admin view).
* Default data is overridden by page-level data, swapping placeholders for
  representative content to test whether the design holds up with real
  content.
* Notes and annotations attach to the live patterns.
* Lineage shows which patterns a component uses and where it is used,
  telling the team what to retest after a change.

## GOV.UK Design System (GDS), "Contribution criteria" (undated)

[design-system.service.gov.uk](https://design-system.service.gov.uk/community/contribution-criteria/).
Primary.

* A proposal must show it is useful (evidence such as screenshots or links
  to its use in several services) and unique (it doesn't duplicate an
  existing one, or it is shown to be better).
* Before publication it must be usable (user research, including disabled
  users, with the tested contexts stated), consistent (reuses existing
  styles and components, guidance and examples follow the style guide,
  code ready to merge) and versatile (works across services; tested across
  browsers, assistive tech and devices).
* The Design System team reviews the proposal first, then the
  implementation, against these criteria.

## Charlie Groll, "Storybook visual regression testing" (updated 2026)

[Netlify blog](https://www.netlify.com/blog/storybook-visual-regression-testing),
updated 18 December 2026. Primary: a practitioner at Netlify.

* Stories are built on the fixture data the team already curates for
  other tests. The ease of writing stories is what keeps those fixtures
  current.
* About 2,200 stories, CI run 50+ times a day.
* Snapshots are off by default and opted into per story. Each component's
  variants are gathered into one "Snapshot" story to cut capture count,
  time and cost. Page snapshots show a subset of component permutations,
  not all of them.
* Risk named: stories without snapshots could break unnoticed, so a test
  runner visits every story in CI to check it renders.
* Designers link to stories from Figma. Every PR gets a preview of the app
  and of each story file, with diffs against main.
* Capturing on the vendor's hosting instead of across the open internet
  made tests less flaky.

## Kent C. Dodds, "Testing Implementation Details" (2020)

[kentcdodds.com](https://kentcdodds.com/blog/testing-implementation-details),
17 August 2020. Primary for the testing principle; secondary for component
workshops.

* Implementation details are things users of the code don't use, see or
  know about (internal state names, internal methods).
* Tests of internals give false negatives (a refactor breaks them while
  behaviour is unchanged) and false positives (they pass while the feature
  is broken, because nothing checks the real wiring).
* A component has two users: the end user, who sees and operates the
  output, and the developer, who passes inputs. A test that reaches into
  internals adds a needless third user.
* Test the way the software is used: through the rendered output and the
  inputs.

## Where they differ

* **Who verifies.** "Why Storybook?" and the handbook put a human at the
  verify step, with machines only detecting differences. Chromatic's and
  Storybook's visual-test pages describe a mostly automated pass/fail (a
  required CI check). Even there, a person accepts each change, and
  Chromatic separates a developer-level "UI Tests" (baselines) from a
  stakeholder-level "UI Review" (head against merge base, threaded
  comments, every assigned reviewer approves).
* **Baseline model.** UI Tests: the baseline changes only on acceptance
  and follows git branches. UI Review: no baselines, only a comparison
  with the merge base. The handbook simplifies to "first run is the
  baseline, accept to update".
* **DOM snapshots.** The Storybook docs and the handbook call them noisy
  and brittle, and Kent C. Dodds' argument against testing internals
  points the same way. Storybook still keeps them for non-visual output.
* **How many stories.** The tutorial says one per distinct permutation, as
  many as needed. "Structuring your Storybook" says it depends on the
  component's use. Netlify, at scale, groups variants into one snapshot
  story and opts in per story to control cost and noise. Chromatic's Modes
  page notes that every mode multiplies snapshots and reviews.
* **Where states come from.** The tutorial and Visual TDD take them from
  the designer's spec. Tom Coleman and componentdriven.org take them from
  the component's inputs (props and context), with emphasis on
  hard-to-reach states (loading, error). Brad Frost and Netlify stress
  realistic or real fixture content.
* **Isolation strategy.** Storybook's "Building pages" weighs a pure
  presentational split (all data in args) against mocking every
  dependency layer against context-injected containers.
  componentdriven.org assumes isolation all the way up to pages before
  real data is connected.
* **Fixing flake.** Chromatic's troubleshooting page treats delays as
  hiding the symptom and prefers removing the cause (fixed clock, seeded
  randomness, local fonts and assets, animations off, assert the final
  state). The SteadySnap post describes tool-side remedies (wait for
  stability, freeze content, burst capture). Netlify credits hosting.
* **Gaps.**
  * No source gives a systematic checklist of which states to pick
    (empty, long content, extremes, error); there are examples only:
    Empty/OneItem/ManyItems, Loading/Empty/HasData/Paginated,
    inbox/pinned/archived.
  * On naming stories for a reader who isn't a developer, only "name for
    the state" by example, a `name` field and consistent ordering.
  * Stories drifting from real usage is only implied ("Why Storybook?"
    says stories show actual behaviour; Netlify ties fixtures to real test
    data; Brad Frost tests with representative content). No primary source
    names drift outright.
  * How a designer or PM reviews in practice (what they look for, by what
    criteria): only Chromatic's mechanics and the handbook's "does this
    look right?". GOV.UK gives contribution criteria, not a per-change
    review method.
