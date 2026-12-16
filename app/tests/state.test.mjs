// SPDX-License-Identifier: GPL-3.0-or-later
// The state of play (domains.js): at the whole game, a timeline of what the
// player has, chapter by chapter; at a chapter, step by step through its
// puzzles, with where each thing comes from and goes to, and what it only
// carries along folded away.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, condition, fixture, hrefOf, hrefs, show, texts, tipOf } from "./support/fixture.mjs";

const href = hrefs("tide-clock");

// The timeline's rows, by their labels' names: what follows each label in
// the grid up to the next label or group (its lanes, and a chapter's arrows).
function rowsOf(root) {
  const rows = new Map();
  for (const label of all(root, ".timeline-label")) {
    const cells = [];
    for (let e = label.nextElementSibling; e && !e.matches(".timeline-label, .timeline-group"); e = e.nextElementSibling)
      cells.push(e);
    rows.set(label.querySelector("a").textContent, { label, cells });
  }
  return rows;
}

const percent = (value) => Math.round(parseFloat(value) * 100) / 100;
const bars = (lane) => all(lane, "a.bar").map((b) => [b.className, percent(b.style.left), percent(b.style.width)]);
const groups = (root) => texts(root, ".timeline-group");

describe("a chapter's state", () => {
  const harbour = () => show(fixture(), "state", "harbour").root;

  test("has a column for its beginning, one for each step of its chart, and one for its end", () => {
    const heads = all(harbour(), ".step-head");
    assert.deepEqual(heads.map((h) => h.querySelector("small").textContent),
      ["Beginning", "First, in any order", "Then", "Then", "End"]);
    assert.deepEqual(heads.map((h) => texts(h, "a")), [[], ["Find a rope", "Talk to Bram"], ["Fix the winch"], ["Ring the bell"], []]);
    assert.equal(heads[3].querySelector("a").className, "goal");
    const workshop = all(show(fixture(), "state", "workshop").root, ".step-head a");
    assert.deepEqual(workshop.map((a) => [a.textContent, a.className]),
      [["Find the key", ""], ["Oil the gears", ""], ["Polish the bell", "optional"], ["Open the case", "goal"]]);
  });

  test("has a row for each thing its puzzles need, bring or take, by kind, in the order they come", () => {
    const root = harbour();
    assert.deepEqual(groups(root), ["Items the player carries", "Places the player can go", "Characters the player can meet",
      "Facts that are true", "Verbs the player can use"]);
    assert.deepEqual([...rowsOf(root).keys()], ["Mainspring", "Oil can", "Rope", "The Harbour", "Bell Tower", "Bram",
      "The ferry is ready", "The winch is fixed", "Whistle at"]);
    assert.equal(hrefOf(rowsOf(root).get("Rope").label.querySelector("a")), href("items", "rope"));
  });

  test("draws a line from where a thing comes to where it goes, and a block at each step that needs it", () => {
    const rows = rowsOf(harbour());
    const lane = (name) => bars(rows.get(name).cells[1]);
    // Five columns: the middle of step k is at (k + 0.5) / 5.
    assert.deepEqual(lane("Mainspring"), [["bar items thin", 0, 100], ["bar items thick", 44, 12]]);
    assert.deepEqual(lane("Rope"), [["bar items thin", 30, 40], ["bar items thick", 44, 12], ["bar items thick", 64, 12]]);
    assert.deepEqual(lane("The winch is fixed"), [["bar facts thin", 50, 50], ["bar facts thick", 64, 12]]);
    assert.deepEqual(lane("Bell Tower"), [["bar places thin", 70, 30]]);
    assert.deepEqual(lane("Bram"), [["bar characters thin", 0, 100], ["bar characters thick", 24, 12]]);
  });

  test("ends at its beginning a thing the chapter takes away as it begins", () => {
    assert.deepEqual(bars(rowsOf(harbour()).get("Oil can").cells[1]), [["bar items thin", 0, 10]]);
  });

  test("says which chapter before brought a thing, and which after needs it", () => {
    const rows = rowsOf(harbour());
    const marks = (name) => [rows.get(name).cells[0], rows.get(name).cells[2]]
      .map((cell) => all(cell, "a").map((a) => [a.textContent, hrefOf(a)])[0] ?? null);
    assert.deepEqual(marks("Mainspring"), [["← chapter 1", href("state", "workshop")], ["→ chapter 3", href("state", "tower")]]);
    assert.deepEqual(marks("Oil can"), [["← chapter 1", href("state", "workshop")], null]);
    assert.deepEqual(marks("The Harbour"), [["← chapter 1", href("state", "workshop")], null]);
    assert.deepEqual(marks("Bell Tower"), [null, ["→ chapter 3", href("state", "tower")]]);
    assert.deepEqual(marks("Bram"), [null, null]);   // the chapter's start brings him
    assert.deepEqual(marks("Rope"), [null, null]);   // found and used up in it
  });

  test("folds away what the chapter only carries along", () => {
    const carried = harbour().querySelector("details.carried");
    assert.equal(carried.querySelector("summary").textContent,
      "Also carried through this chapter, untouched: 1 place, 2 facts, 3 verbs");
    assert.deepEqual(all(carried, "a.tag").map((a) => [a.textContent, hrefOf(a)]), [
      ["Osk trusts Wren", href("fact", "osk-trusts")], ["The bell shines", href("fact", "bell-shines")],
      ["Osk's Workshop", href("places", "workshop")], ["Use", href("verb", "use")], ["Open", href("verb", "open")],
      ["Give", href("verb", "give")]]);
    assert.deepEqual(texts(show(fixture(), "state", "workshop").root, "details.carried a.tag"), ["Give"]);
  });

  test("stripes what only some players have", () => {
    const rows = rowsOf(show(fixture(), "state", "workshop").root);
    assert.deepEqual(bars(rows.get("The bell shines").cells[1]), [["bar facts thin some", 37.5, 62.5]]);
  });

  test("says on hover where a thing comes from and what needs it", () => {
    const rows = rowsOf(harbour());
    const tip = (name) => tipOf(rows.get(name).cells[1].querySelector("a.bar"));
    assert.deepEqual(tip("Mainspring").rows, ["Already carried since chapter 1.", ["Used in", ["Fix the winch"]]]);
    assert.deepEqual(tip("Rope").rows, [["Found in", ["Find a rope"]], ["Used in", ["Fix the winch", "Ring the bell"]],
      ["Gone after", ["Ring the bell"]]]);
    assert.deepEqual(tip("Bram").rows, ["Arrives as the chapter begins.", ["Takes part in", ["Talk to Bram"]]]);
    assert.ok(tip("Oil can").rows.includes("Taken away as the chapter begins."));
  });

  test("isn't known past the beginning of a chapter the map didn't play", () => {
    const root = show(fixture(), "state", "tower").root;
    assert.deepEqual(texts(root, ".notice"), ["Not known yet past its beginning: this chapter, or one before it, has a problem."]);
    const rows = rowsOf(root);
    assert.deepEqual([...rows.keys()], ["Mainspring", "Bell Tower", "The bell shines"]);
    assert.ok(all(root, "a.bar").every((b) => b.classList.contains("unknown")));
  });

  test("says when the map doesn't know the chapter", () => {
    const project = fixture();
    project.puzzles.chapters.pop();
    assert.deepEqual(texts(show(project, "state", "tower").root, ".none"), ["This chapter isn't known to the puzzles yet."]);
  });
});

describe("the whole game's state", () => {
  const whole = (project = fixture()) => show(project, "state").root;

  test("has a column for each chapter and a row for everything the player can have, by kind and name", () => {
    const root = whole();
    assert.equal(String(root.querySelector(".timeline").style.getPropertyValue("--chapters")), "3");
    assert.deepEqual(groups(root), ["Items the player carries", "Places the player can go", "Characters the player can meet",
      "Facts that are true", "Verbs the player can use"]);
    assert.deepEqual([...rowsOf(root).keys()], ["Brass key", "Mainspring", "Oil can", "Rope", "Bell Tower", "Osk's Workshop",
      "The Harbour", "Bram", "Osk trusts Wren", "The bell shines", "The ferry is ready", "The winch is fixed", "Give", "Open",
      "Use", "Whistle at"]);
    assert.ok([...rowsOf(root).values()].every(({ cells }) => cells.length === 3));
  });

  test("has a row for each item lying around, under the items the player carries", () => {
    const project = fixture();
    project.puzzles.chapters[0].conditions.push(condition("lying", "bench/oil", { at_start: "always", at_end: "some" }));
    const root = show(project, "state").root;
    assert.deepEqual(groups(root).slice(0, 2), ["Items the player carries", "Items lying around"]);
    assert.ok(rowsOf(root).has("Oil can at Oil can, Workbench"));
  });

  test("has a row for where each character stands, linking to the room", () => {
    const project = fixture();
    project.puzzles.chapters[1].conditions.push(condition("positions", "ferryman@pier/end", { at_start: "always", at_end: "always" }));
    const root = show(project, "state").root;
    assert.ok(groups(root).includes("Where characters stand"));
    assert.equal(hrefOf(rowsOf(root).get("Bram at end, Pier").label.querySelector("a")), href("room", "pier"));
  });

  test("says what a fact is about", () => {
    const rows = rowsOf(whole());
    assert.deepEqual(["Osk trusts Wren", "The bell shines", "The ferry is ready", "The winch is fixed"]
      .map((name) => rows.get(name).label.querySelector("small").textContent),
    ["Old Osk's mind", "Bell Tower's state", "knowledge", "event"]);
  });

  test("draws a bar where the player has a thing, from halfway where it comes or goes during a chapter", () => {
    const rows = rowsOf(whole());
    const lanes = (name) => rows.get(name).cells.map(bars);
    assert.deepEqual(lanes("Brass key"), [[["bar items thick", 25, 50]], [], []]);
    assert.deepEqual(lanes("Mainspring"), [[["bar items thin", 50, 50]], [["bar items thick", 0, 100]],
      [["bar items thick", 0, 100]]]);
    assert.deepEqual(lanes("Oil can"), [[["bar items thick", 0, 100]], [], []]);
    assert.deepEqual(lanes("Bell Tower"), [[], [["bar places thin", 50, 50]], [["bar places thick", 0, 100]]]);
  });

  test("stripes what only some players have, and rings it where it is needed", () => {
    const rows = rowsOf(whole());
    assert.deepEqual(rows.get("The bell shines").cells.map(bars), [[["bar facts thin some", 50, 50]],
      [["bar facts thin some", 0, 100]], [["bar facts thick some missing", 0, 100]]]);
    const tip = tipOf(rows.get("The bell shines").cells[2].querySelector("a.bar"));
    assert.equal(tip.warning, "Needed, but only some players have it.");
    assert.equal(tipOf(rows.get("The bell shines").cells[1].querySelector("a.bar")).note, "Only some players have it.");
  });

  test("links each bar to its thing's screen, and says on hover how it comes and goes", () => {
    const rows = rowsOf(whole());
    const bar = (name, chapter) => rows.get(name).cells[chapter].querySelector("a.bar");
    assert.equal(hrefOf(bar("Bram", 1)), href("characters", "ferryman"));
    assert.equal(hrefOf(bar("The winch is fixed", 1)), href("fact", "winch-fixed"));
    assert.deepEqual(tipOf(bar("Brass key", 0)).rows, [["Found in", ["Find the key"]], ["Used in", ["Open the case"]],
      ["Gone after", ["Open the case"]]]);
    assert.deepEqual(tipOf(bar("The Harbour", 0)).rows, [["Opens with", ["Open the case"]], "Nothing in this chapter needs it."]);
  });

  test("has a legend, saying what isn't known only when something isn't", () => {
    assert.equal(texts(whole(), ".timeline-legend > span").length, 4);
    const project = fixture();
    for (const c of project.puzzles.chapters[2].conditions) c.at_start = null;
    assert.ok(texts(whole(project), ".timeline-legend > span").includes("Not known yet: a chapter before it has a problem"));
  });

  test("outlines what the player carries into a chapter that isn't known", () => {
    const project = fixture();
    for (const c of project.puzzles.chapters[2].conditions) c.at_start = null;
    assert.deepEqual(rowsOf(whole(project)).get("Mainspring").cells[2].querySelectorAll("a.bar.unknown").length, 1);
  });

  test("says when there are no chapters", () => {
    const project = fixture();
    project.puzzles = { chapters: [] };
    assert.deepEqual(texts(whole(project), ".none"), ["No chapters yet."]);
  });
});
