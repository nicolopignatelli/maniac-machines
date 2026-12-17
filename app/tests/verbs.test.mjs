// SPDX-License-Identifier: GPL-3.0-or-later
// The game's verbs (domains.js): over the whole game, each with its
// sentence, when the player has it and how much each chapter's puzzles use
// it; in a chapter, its puzzles by verb; each verb on its own screen; verbs
// among what the player has, in the state; and the feed of their changes.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, changes, condition, fixture, hrefOf, hrefs, show, texts, tipOf } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const cells = (tr) => all(tr, "td, th").map((c) => c.textContent);

describe("the game's verbs", () => {
  test("are a table: each verb's sentence, what first gives it, and the puzzles each chapter solves with it", () => {
    const table = show(fixture(), "verbs").root.querySelector("table.verbs-table");
    const rows = all(table, "tr");
    assert.deepEqual(cells(rows[0]), ["", "", "Puzzles solved with it, chapter by chapter", ""]);
    assert.deepEqual(cells(rows[1]), ["Verb", "First given", "1", "2", "3", "In all"]);
    assert.deepEqual(all(rows[1], "th a").map(hrefOf), [href("verbs", "workshop"), href("verbs", "harbour"), href("verbs", "tower")]);
    assert.deepEqual(rows.slice(2).map((tr) => cells(tr).slice(1)), [
      ["As 1. The Stopped Clock begins", "1", "", "", "1"], ["As 1. The Stopped Clock begins", "1", "", "", "1"],
      ["As 1. The Stopped Clock begins", "", "", "", "none"], ["Talk to Bram (2. Low Tide)", "", "", "", "none"],
      ["", "2", "4", "1", "7"]]);
    assert.deepEqual(all(table, "td a").map((a) => [a.textContent, hrefOf(a)]), [
      ["Use an item with something", href("verb", "use")], ["Open something", href("verb", "open")],
      ["Give an item to something", href("verb", "give")], ["Whistle at something", href("verb", "whistle")]]);
    assert.equal(rows[2].querySelector("small").textContent, "Do what a thing is for, or put one thing to another.");
    assert.equal(rows[2].querySelector(".count").title, "1 puzzle in chapter 1");
    assert.equal(cells(rows.at(-1))[0], "Not yet said how they're solved");
  });

  test("say once what first gives every verb, where it is the same for all", () => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.puzzles[1].gives.verbs = [];
    project.files["puzzles/workshop.json"].data.start.gives.verbs.push("whistle");
    const { root } = show(project, "verbs");
    assert.deepEqual(texts(root, ".verbs-given"), ["Every verb is first given as 1. The Stopped Clock begins."]);
    assert.deepEqual(cells(all(root, "table.verbs-table tr")[1]), ["Verb", "1", "2", "3", "In all"]);
  });

  test("say when there are none yet", () => {
    const project = fixture();
    delete project.files["verbs.json"];
    assert.ok(texts(show(project, "verbs").root, ".none")[0].startsWith("No verbs yet"));
  });

  test("in a chapter, group its puzzles by the verb they are solved with, then those not yet said how they are solved", () => {
    const { root } = show(fixture(), "verbs", "workshop");
    const panels = all(root, ".panel").map((p) => [p.querySelector("h3").firstChild.textContent, texts(p, "li a"),
      texts(p, "li p")]);
    assert.deepEqual(panels, [
      ["Use an item with something", ["Oil the gears"], ["Use Oil can with Clock, in Workbench"]],
      ["Open something", ["Open the case"], ["Open Clock, in Workbench"]],
      ["Not yet said how they're solved", ["Find the key", "Polish the bell"], []]]);
    assert.deepEqual(all(root, ".panel h3 a").map(hrefOf), [href("verb", "use"), href("verb", "open")]);
    assert.equal(root.querySelector("nav.spine a.on").getAttribute("href"), href("verbs", "workshop"));
    assert.deepEqual(all(root, "p.none a").map((a) => [a.textContent, hrefOf(a)]),
      [["Give", href("verb", "give")], ["Whistle at", href("verb", "whistle")]]);
  });
});

describe("a verb's screen", () => {
  test("says what it is for, the player's sentence, in which order its two things go, and what first gives it", () => {
    const fields = (id) => new Map(all(show(fixture(), "verb", id).root, ".field")
      .map((f) => [f.querySelector("h4").textContent, f.querySelector("p")?.textContent]));
    assert.equal(show(fixture(), "verb", "whistle").root.querySelector("h1").textContent, "Whistle at");
    assert.equal(fields("whistle").get("The player's sentence"), "Whistle at something");
    assert.equal(fields("whistle").get("First given"), "Talk to Bram (2. Low Tide)");
    assert.equal(fields("whistle").get("Using one thing with another"), undefined);
    assert.equal(fields("use").get("Using one thing with another"), "Either order: the item, or the thing, first");
  });

  test("says where it is in the puzzles: what gives it, and the puzzles solved with it", () => {
    const fields = (id) => new Map(all(show(fixture(), "verb", id).root, ".field")
      .map((f) => [f.querySelector("h4").textContent, texts(f, "a")]));
    assert.deepEqual(fields("whistle").get("Made so by"), ["Talk to Bram (2. Low Tide)"]);
    assert.deepEqual(fields("use").get("Needed by"), ["Oil the gears (1. The Stopped Clock)"]);
  });

  test("says when there is no such verb", () => {
    assert.deepEqual(texts(show(fixture(), "verb", "fly").root, ".notice"), ["There is no verb fly."]);
  });
});

describe("verbs in the state", () => {
  test("are among what the player has, from the start or once something gives them", () => {
    const row = (root, name) => all(root, ".timeline-label").find((l) => l.querySelector("a").textContent === name);
    const harbour = show(fixture(), "state", "harbour").root;
    const whistle = row(harbour, "Whistle at").nextElementSibling.nextElementSibling;
    assert.deepEqual(tipOf(whistle.querySelector("a.bar")).rows,
      [["The player gets it with", ["Talk to Bram"]], "Nothing in this chapter needs it."]);
    const use = row(show(fixture(), "state").root, "Use").nextElementSibling;
    assert.equal(tipOf(use.querySelector("a.bar")).rows[0], "Already the player's from the start of the game.");
  });

  test("aren't received by a chapter from the ones before when the player has had them from the start", () => {
    const start = show(fixture(), "puzzles", "harbour").root.querySelector(".node.start");
    assert.ok(!texts(start, ".received .tag").some((t) => ["Use", "Open", "Give"].includes(t)));
  });
});

describe("the feed of the verbs", () => {
  test("says which verbs were added, changed or removed", () => {
    const before = fixture().files["verbs.json"].data;
    const after = structuredClone(before).filter((v) => v.id !== "give");
    after[0].order = "as said";
    after.push({ id: "push", name: "Push" });
    assert.deepEqual(changes(fixture(), "verbs", "verbs.json", before, after), [
      { subject: "Use", section: "Verb", detail: "changed in which order", href: href("verb", "use") },
      { subject: "Push", section: "Verb", detail: "added", href: href("verb", "push") },
      { subject: "Give", section: "Verb", detail: "removed", href: href("verbs") }]);
  });
});

describe("several protagonists", () => {
  const several = () => {
    const project = fixture();
    project.files["characters/osk.json"].data.role = "protagonist";
    project.files["puzzles/harbour.json"].data.puzzles[1].gives.verbs = [{ id: "whistle", to: "osk" }];
    project.files["puzzles/workshop.json"].data.start.player = "wren";
    project.files["puzzles/workshop.json"].data.start.gives.items = ["oil-can", { id: "rope", to: "osk" }];
    project.files["puzzles/workshop.json"].data.puzzles[1].solved_by.by = "osk";
    project.puzzles.chapters[0].conditions.push(condition("holds", "osk:rope", { at_start: "always", at_end: "always" }));
    return project;
  };

  test("a verb given to some of them says to whom", () => {
    const table = show(several(), "verbs").root.querySelector("table.verbs-table");
    assert.equal(all(table, "tr")[5].querySelectorAll("td")[1].textContent, "Talk to Bram (2. Low Tide) (to Old Osk)");
  });

  test("a chapter's start says whom the player plays, and to whom it gives what", () => {
    const start = show(several(), "puzzles", "workshop").root.querySelector(".node.start");
    assert.equal(start.querySelector("small").textContent, "The chapter starts · playing Wren");
    assert.ok(texts(start, ".tag").includes("Rope (to Old Osk)"));
  });

  test("a puzzle says who solves it, and the state who carries what", () => {
    const how = all(show(several(), "puzzles", "workshop", "oil-gears").root, ".field")
      .find((f) => f.querySelector("h4").textContent === "How the player solves it");
    assert.equal(how.querySelector("p").textContent, "Use Oil can with Clock, in Workbench (by Old Osk)");
    const labels = texts(show(several(), "state").root, ".timeline-label a");
    assert.ok(labels.includes("Rope (Old Osk)"));
    const together = several();
    together.puzzles.chapters[0].conditions.push(condition("holds", "osk+wren:spring", { at_end: "always" }));
    assert.ok(texts(show(together, "state").root, ".timeline-label a").includes("Mainspring (Old Osk or Wren)"));
  });
});
