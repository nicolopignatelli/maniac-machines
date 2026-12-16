// SPDX-License-Identifier: GPL-3.0-or-later
// Gameplay's views (Puzzles, Rooms, State) and the story spine across their
// top: the whole game, then each chapter. A spine's links keep the view;
// the links between the views, and a chapter's to its parts, keep the
// chapter.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, fixture, hrefOf, hrefs, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const VIEWS = ["puzzles", "rooms", "state"];

const spineOf = (root) => root.querySelector("nav.spine");

describe("the spine", () => {
  test("stops at the whole game, then at each chapter in the story's order", () => {
    const spine = spineOf(show(fixture(), "puzzles").root);
    assert.deepEqual(all(spine, "a").map((a) => [a.querySelector("small").textContent, a.querySelector("span").textContent]), [
      ["All chapters", "Whole game"], ["Chapter 1", "The Stopped Clock"], ["Chapter 2", "Low Tide"], ["Chapter 3", "tower"]]);
  });

  test("keeps the view it is in", () => {
    for (const view of VIEWS) {
      assert.deepEqual(all(spineOf(show(fixture(), view, "harbour").root), "a").map(hrefOf),
        [href(view, "all"), href(view, "workshop"), href(view, "harbour"), href(view, "tower")], view);
    }
  });

  test("is on where the view looks: the whole game, by default and for a chapter that isn't there", () => {
    for (const view of VIEWS) {
      for (const [at, on] of [[[], "Whole game"], [["all"], "Whole game"], [["epilogue"], "Whole game"], [["harbour"], "Low Tide"]]) {
        assert.deepEqual(texts(spineOf(show(fixture(), view, ...at).root), "a.on span"), [on], `${view} ${at}`);
      }
    }
  });

  test("is there, alone, before there are chapters", () => {
    const project = fixture();
    delete project.files["chapters.json"];
    for (const view of VIEWS) assert.deepEqual(texts(spineOf(show(project, view).root), "a span"), ["Whole game"], view);
    assert.deepEqual(texts(show(project, "puzzles").root, ".none"), ["No chapters yet: puzzles come chapter by chapter."]);
  });
});

describe("chapter links keep the chapter", () => {
  test("the whole game's puzzles link each chapter's band to that chapter", () => {
    const { root } = show(fixture(), "puzzles");
    assert.deepEqual(all(root, "section.panel > h3 > a").map(hrefOf),
      [href("puzzles", "workshop"), href("puzzles", "harbour"), href("puzzles", "tower")]);
  });

  test("the whole game's state links each chapter's column to its state", () => {
    const { root } = show(fixture(), "state");
    assert.deepEqual(all(root, ".timeline .chapter-head a").map((a) => [a.textContent, hrefOf(a)]), [
      ["1. The Stopped Clock", href("state", "workshop")], ["2. Low Tide", href("state", "harbour")],
      ["3. tower", href("state", "tower")]]);
  });

  test("a chapter's chart links to its chapter, a chapter to its puzzles", () => {
    const chart = show(fixture(), "puzzles", "harbour").root;
    const heading = all(chart, "section.panel > h3").find((h) => h.textContent.startsWith("Chart"));
    assert.equal(hrefOf(heading.querySelector("a")), href("story", "chapters", "harbour"));
    const chapter = show(fixture(), "story", "chapters", "harbour").root;
    assert.ok(all(chapter, "a").some((a) => a.textContent === "Its puzzles →" && hrefOf(a) === href("puzzles", "harbour")));
  });

  test("a chapter's puzzles and state link to its puzzles' screens", () => {
    const shown = new Set([...all(show(fixture(), "puzzles", "harbour").root, ".chart a.node"),
      ...all(show(fixture(), "state", "harbour").root, ".step-head a")].map(hrefOf));
    assert.deepEqual([...shown].sort(), ["find-rope", "fix-winch", "ring-bell", "talk-ferryman"]
      .map((p) => href("puzzles", "harbour", p)));
  });

  test("a chapter's rooms keep the chapter at each moment", () => {
    const { root } = show(fixture(), "rooms", "harbour");
    assert.deepEqual(all(root, "nav.moments a").map((a) => [a.textContent, hrefOf(a)]), [
      ["Beginning", href("rooms", "harbour", "begins")], ["During", href("rooms", "harbour", "during")],
      ["End", href("rooms", "harbour", "ends")]]);
  });
});
