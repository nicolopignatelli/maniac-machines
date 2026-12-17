// SPDX-License-Identifier: GPL-3.0-or-later
// Each domain's addresses (domains.js): what its show() gives for each, the
// trail after the domain's name, and a notice for what isn't there.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { DOMAINS } from "../src/domains.js";
import { all, empty, fixture, hrefOf, hrefs, notices, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");

describe("every domain", () => {
  test("shows an empty project at its own address", () => {
    for (const d of DOMAINS.filter((d) => !d.hidden)) {
      const { root } = show(empty(), d.id);
      assert.equal(notices(root).length, 0, d.id);
    }
  });

  test("lists in the rail what it is part of", () => {
    for (const d of DOMAINS.filter((d) => d.hidden)) assert.ok(DOMAINS.some((o) => o.id === d.under && !o.hidden), d.id);
  });
});

describe("overview", () => {
  test("shows the title, the premise and the cast by role", () => {
    const { root } = show(fixture(), "overview");
    assert.equal(root.querySelector("h1").textContent, "Clockwork Tide");
    assert.deepEqual(texts(root, ".cast li"), ["Wren", "Old Osk", "Bram", "A stranger"]);
    assert.equal(hrefOf(root.querySelector(".cast a")), href("characters", "wren"));
    assert.equal(root.querySelector(".hero img").getAttribute("src"), "/api/projects/tide-clock/assets/cover.png?v=1");
  });

  test("stands the codename in for a title", () => {
    const { root } = show(empty(), "overview");
    assert.equal(root.querySelector("h1").className, "title untitled");
    assert.match(root.querySelector("h1").textContent, /^blankno title yet$/);
    assert.ok(texts(root, ".none").includes("No characters yet."));
  });
});

describe("plot", () => {
  test("opens on its outline", () => {
    const shown = show(fixture(), "story");
    assert.deepEqual(shown.crumbs, [["Outline"]]);
    assert.ok(texts(shown.root, ".field h4").includes("Exposition"));
  });

  test("has a screen for each section", () => {
    for (const [section, name] of [["world", "World"], ["goal", "Goal"], ["chapters", "Chapters"]])
      assert.deepEqual(show(fixture(), "story", section).crumbs, [[name]]);
    assert.deepEqual(texts(show(fixture(), "story", "chapters").root, ".chapters strong"),
      ["The Stopped Clock", "Low Tide", "tower"]);
  });

  test("gives each chapter a screen, with those before and after it", () => {
    const { root, crumbs } = show(fixture(), "story", "chapters", "harbour");
    assert.deepEqual(crumbs, [["Chapters", href("story", "chapters")], ["Low Tide"]]);
    assert.equal(root.querySelector(".overline").textContent, "Chapter 2");
    assert.deepEqual(all(root, ".turn a").map((a) => [a.textContent, hrefOf(a)]), [
      ["← 1. The Stopped Clock", href("story", "chapters", "workshop")],
      ["3. tower →", href("story", "chapters", "tower")],
    ]);
  });

  test("says what isn't there", () => {
    assert.deepEqual(notices(show(fixture(), "story", "drafts").root), ["There is no section drafts."]);
    const { root } = show(fixture(), "story", "chapters", "epilogue");
    assert.deepEqual(notices(root), ["There is no chapter epilogue."]);
    assert.equal(all(root, ".chapters > li").length, 3);
  });
});

describe("characters", () => {
  test("lists them by role, those without one last", () => {
    const { root } = show(fixture(), "characters");
    assert.deepEqual(texts(root, ".group h3"), ["Protagonists", "Major characters", "Minor characters", "No role yet"]);
    assert.deepEqual(texts(root, ".card strong"), ["Wren", "Old Osk", "Bram", "A stranger"]);
  });

  test("gives each a screen, with the relationships both ways and the chapters of their arc", () => {
    const wren = show(fixture(), "characters", "wren");
    assert.deepEqual(wren.crumbs, [["Wren"]]);
    const fields = (root) => new Map(all(root, ".field").map((f) => [f.querySelector("h4").textContent, f]));
    assert.deepEqual(texts(fields(wren.root).get("Wren with the others"), "a"), ["Old Osk"]);
    assert.deepEqual(texts(fields(wren.root).get("Chapters that advance it"), "a"), ["1. The Stopped Clock"]);
    const osk = show(fixture(), "characters", "osk");
    assert.deepEqual(texts(fields(osk.root).get("The others with Old Osk"), "a"), ["Wren"]);
    assert.deepEqual(texts(osk.root, "section.panel:last-child a"), ["Osk trusts Wren"]);
  });

  test("says who isn't there", () => {
    assert.deepEqual(notices(show(fixture(), "characters", "pirate").root), ["There is no character pirate."]);
  });
});

describe("places", () => {
  test("lists each place followed by those within it", () => {
    const { root } = show(fixture(), "places");
    assert.deepEqual(texts(root, ".card strong"), ["Harbour Town", "Bell Tower", "Osk's Workshop", "The Harbour", "Seal Rock"]);
    assert.deepEqual(texts(root, ".card p"), ["in Harbour Town", "in Harbour Town", "in Harbour Town"]);
  });

  test("gives each a screen, under the places it is within, with its rooms", () => {
    const { root, crumbs } = show(fixture(), "places", "workshop");
    assert.deepEqual(crumbs, [["Harbour Town", href("places", "town")], ["Osk's Workshop"]]);
    const rooms = all(root, "section.panel").find((s) => s.querySelector("h3")?.textContent.startsWith("Played in"));
    assert.deepEqual(texts(rooms, "li a"), ["Attic", "Back room", "Workbench"]);
    assert.equal(hrefOf(rooms.querySelector("h3 a")), href("rooms", "all"));
  });

  test("says what isn't there", () => {
    assert.deepEqual(notices(show(fixture(), "places", "moon").root), ["There is no place moon."]);
  });
});

describe("items", () => {
  test("lists them by name, saying which are in no puzzle", () => {
    const { root } = show(fixture(), "items");
    assert.deepEqual(texts(root, ".card strong"), ["Brass key", "Compass", "Mainspring", "Oil can", "Rope"]);
    assert.equal(texts(root, ".card p")[1], "in no puzzle yet");
  });

  test("gives each a screen with where it is in the puzzles", () => {
    const { root, crumbs } = show(fixture(), "items", "spring");
    assert.deepEqual(crumbs, [["Mainspring"]]);
    const used = new Map(all(root, ".field").map((f) => [f.querySelector("h4").textContent, texts(f, "a")]));
    assert.deepEqual(used.get("Made so by"), ["Open the case (1. The Stopped Clock)"]);
    assert.deepEqual(used.get("Needed by"), ["Fix the winch (2. Low Tide)", "Wind the clock (3. tower)"]);
  });

  test("says where an item lies, and whether it is held by number", () => {
    const project = fixture();
    const field = (id, name) => all(show(project, "items", id).root, ".field").find((f) => f.querySelector("h4").textContent === name);
    assert.deepEqual(all(field("oil-can", "Lies at"), "li").map((li) => [hrefOf(li.querySelector("a")), li.textContent]),
      [[href("room", "bench"), "Oil can, in WorkbenchFrom the start"]]);
    assert.equal(field("rope", "Lies at"), undefined);
    project.files["items/rope.json"].data.countable = true;
    assert.ok(texts(show(project, "items", "rope").root, "p").includes(
      "Held by number: puzzles give, take and need as many of it as they say."));
  });

  test("shows an item's forms, from the first, each before those that are forms of it", () => {
    const project = fixture();
    project.files["items/wound.json"] = { part: "item", data: { name: "Wound spring", form_of: "spring" } };
    project.files["items/broken.json"] = { part: "item", data: { name: "Broken spring", form_of: "wound" } };
    const forms = (id) => all(show(project, "items", id).root, ".field").find((f) => f.querySelector("h4").textContent === "Its forms");
    assert.equal(forms("wound").textContent, "Its formsMainspring → Wound spring → Broken spring");
    assert.deepEqual(all(forms("wound"), "a").map(hrefOf), [href("items", "spring"), href("items", "broken")]);
    assert.equal(forms("wound").querySelector("strong").textContent, "Wound spring");
    assert.equal(forms("rope"), undefined);
  });

  test("says what isn't there", () => {
    assert.deepEqual(notices(show(fixture(), "items", "sword").root), ["There is no item sword."]);
  });
});

describe("visuals", () => {
  test("has a screen for each section, the direction first", () => {
    assert.deepEqual(show(fixture(), "visuals").crumbs, [["Direction"]]);
    assert.deepEqual(show(fixture(), "visuals", "artwork").crumbs, [["Artwork"]]);
    assert.deepEqual(texts(show(fixture(), "visuals").root, ".swatches code"), ["#B5A642"]);
    assert.deepEqual(notices(show(fixture(), "visuals", "sound").root), ["There is no section sound."]);
  });

  test("shows the in-game direction in tabs, its pictures first", () => {
    const shown = show(fixture(), "visuals", "in-game");
    assert.deepEqual(shown.crumbs, [["In-game", href("visuals", "in-game")], ["Pictures"]]);
    const tabs = all(shown.root, ".tabs a");
    assert.deepEqual(tabs.map((a) => [a.textContent, hrefOf(a), a.className]), [
      ["Pictures", href("visuals", "in-game", "pictures"), "on"],
      ["Animation", href("visuals", "in-game", "animation"), ""],
      ["Interface", href("visuals", "in-game", "interface"), ""]]);
    assert.equal(tabs[0].getAttribute("aria-current"), "page");
    assert.deepEqual(texts(shown.root, ".field h4"),
      ["Rendering", "Detail", "Colours", "Rooms", "Characters", "Items", "Special screens"]);
    assert.deepEqual(texts(shown.root, ".field .none").slice(0, 3), ["No rendering yet.", "No detail yet.", "No colours yet."]);
    assert.ok(texts(shown.root, ".field").includes("RoomsLow horizons, the floor in light."));
    assert.equal(all(shown.root, ".panel")[0].dataset.path, "visuals.json");
  });

  test("shows the in-game animation and interface at their tabs' addresses", () => {
    const animation = show(fixture(), "visuals", "in-game", "animation");
    assert.deepEqual(animation.crumbs, [["In-game", href("visuals", "in-game")], ["Animation"]]);
    assert.equal(all(animation.root, ".tabs a.on")[0].textContent, "Animation");
    assert.deepEqual(texts(animation.root, ".field"), ["StyleFew drawings, long holds."]);
    const ui = show(fixture(), "visuals", "in-game", "interface");
    assert.deepEqual(texts(ui.root, ".field h4"), ["Screen", "Verbs", "Inventory", "Sentence", "Choices", "Look"]);
    assert.ok(texts(ui.root, ".field").includes("VerbsA panel under the room."));
    assert.deepEqual(texts(show(empty(), "visuals", "in-game", "animation").root, ".field .none"), ["No style yet."]);
    assert.deepEqual(notices(show(fixture(), "visuals", "in-game", "sound").root), ["There is no tab sound."]);
  });
});

describe("puzzles", () => {
  test("look at the whole game, at its own address and at all", () => {
    for (const at of [[], ["all"]]) {
      const { crumbs, root } = show(fixture(), "puzzles", ...at);
      assert.deepEqual(crumbs, [["Whole game"]]);
      assert.deepEqual(texts(root, "section.panel > h3").map((t) => t.replace("This chapter →", "")),
        ["1. The Stopped Clock", "2. Low Tide", "3. tower"]);
    }
  });

  test("look at a chapter, and at one of its puzzles", () => {
    assert.deepEqual(show(fixture(), "puzzles", "harbour").crumbs, [["2. Low Tide"]]);
    const { crumbs, root } = show(fixture(), "puzzles", "harbour", "fix-winch");
    assert.deepEqual(crumbs, [["2. Low Tide", href("puzzles", "harbour")], ["Fix the winch"]]);
    assert.equal(root.querySelector(".screen-head h1").textContent, "Fix the winch");
  });

  test("say what isn't there", () => {
    const chapter = show(fixture(), "puzzles", "epilogue");
    assert.deepEqual(notices(chapter.root), ["There is no chapter epilogue."]);
    assert.deepEqual(chapter.crumbs, [["Whole game"]]);
    const puzzle = show(fixture(), "puzzles", "harbour", "dive");
    assert.deepEqual(notices(puzzle.root), ["There is no puzzle dive in this chapter."]);
    assert.ok(puzzle.root.querySelector(".chart"));
  });
});

describe("rooms", () => {
  test("look at the whole game or at a chapter", () => {
    assert.deepEqual(show(fixture(), "rooms").crumbs, [["Whole game"]]);
    assert.deepEqual(show(fixture(), "rooms", "all", "harbour:ends").crumbs, [["Whole game"]]);
    assert.deepEqual(show(fixture(), "rooms", "workshop").crumbs, [["1. The Stopped Clock"]]);
    assert.deepEqual(show(fixture(), "rooms", "workshop", "during").crumbs, [["1. The Stopped Clock"]]);
    assert.deepEqual(notices(show(fixture(), "rooms", "epilogue").root), ["There is no chapter epilogue."]);
  });

  test("give each room a screen, under Rooms", () => {
    const { crumbs, root } = show(fixture(), "room", "quay");
    assert.deepEqual(crumbs, [["Quay"]]);
    const exits = all(root, ".field").find((f) => f.querySelector("h4").textContent === "Exits");
    assert.deepEqual(all(exits, "a").map((a) => [a.textContent, hrefOf(a)]),
      [["Workbench", href("room", "bench")], ["Pier", href("room", "pier")], ["Bell loft", href("room", "loft")]]);
    assert.deepEqual(notices(show(fixture(), "room", "cellar").root), ["There is no room cellar."]);
  });
});

describe("state", () => {
  test("looks at the whole game or at a chapter", () => {
    assert.deepEqual(show(fixture(), "state").crumbs, [["Whole game"]]);
    assert.deepEqual(show(fixture(), "state", "all").crumbs, [["Whole game"]]);
    const chapter = show(fixture(), "state", "harbour");
    assert.deepEqual(chapter.crumbs, [["2. Low Tide"]]);
    assert.equal(chapter.root.querySelector(".screen-head h1").textContent, "Low Tide");
    assert.deepEqual(notices(show(fixture(), "state", "epilogue").root), ["There is no chapter epilogue."]);
  });

  test("gives each fact a screen, under State", () => {
    const { crumbs, root } = show(fixture(), "fact", "osk-trusts");
    assert.deepEqual(crumbs, [["Facts"], ["Osk trusts Wren"]]);
    const about = all(root, ".field").find((f) => f.querySelector("h4").textContent === "About");
    assert.equal(hrefOf(about.querySelector("a")), href("characters", "osk"));
    assert.deepEqual(notices(show(fixture(), "fact", "rumour").root), ["There is no fact rumour."]);
  });
});
