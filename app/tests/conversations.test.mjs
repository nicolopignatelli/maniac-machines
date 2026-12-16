// SPDX-License-Identifier: GPL-3.0-or-later
// The game's conversations (domains.js): listed, each on a screen of its own
// with who it is with, when it is held, its nodes, their lines and the
// player's choices; puzzles solved by saying a choice; a character's
// conversations; and the feed of their changes.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, changes, fixture, hrefOf, hrefs, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const solvedBySaying = () => {
  const project = fixture();
  project.files["puzzles/harbour.json"].data.puzzles[1].solved_by = { say: "bram/ask-ferry" };
  return project;
};

describe("the conversations", () => {
  test("are listed, each with whom it is with, its choices and the puzzles it solves", () => {
    const { root } = show(solvedBySaying(), "conversations");
    assert.deepEqual(all(root, "li a").map((a) => [a.textContent, hrefOf(a)]), [["Bram at the ferry", href("conversations", "bram")]]);
    assert.deepEqual(texts(root, "li p"), ["With Bram · 4 choices · solves 1 puzzle"]);
  });

  test("each has a screen: whom it is with, when it is held, and its nodes, the opening first", () => {
    const { root, crumbs } = show(fixture(), "conversations", "bram");
    assert.deepEqual(crumbs, [["Bram at the ferry"]]);
    assert.equal(hrefOf(all(root, ".field").find((f) => f.querySelector("h4").textContent === "With").querySelector("a")),
      href("characters", "ferryman"));
    assert.deepEqual(texts(root, ".panel h3"), ["hello · where it opens", "winch"]);
    assert.deepEqual(texts(root, ".panel:nth-of-type(2) > ul.lines li"), ["Bram Ferry's shut.only the first time"]);
  });

  test("tells of each choice: its reply, how it is listed, when it is offered and where it leads", () => {
    const { root } = show(fixture(), "conversations", "bram");
    const choices = all(root, "ul.choices > li");
    assert.deepEqual(choices.map((c) => c.querySelector("strong").textContent),
      ["“Why is it shut?”", "“Take me across.”", "“Bye.”", "“Anyway.”"]);
    assert.deepEqual(texts(choices[0], ".choice-notes"), ["said once · then on to winch"]);
    assert.deepEqual(texts(choices[1], ".choice-notes"), ["after “Why is it shut?” · then the conversation ends",
      "Offered when The winch is fixed"]);
    assert.deepEqual(texts(choices[3], ".choice-notes"), ["then back to where it came from"]);
  });

  test("says which puzzle a choice solves, and the puzzle how it is solved", () => {
    const project = solvedBySaying();
    const choice = all(show(project, "conversations", "bram").root, "ul.choices > li")[1];
    const solves = all(choice, ".choice-notes").find((n) => n.textContent.startsWith("Solves"));
    assert.equal(solves.textContent, "Solves Talk to Bram (2. Low Tide)");
    assert.equal(hrefOf(solves.querySelector("a")), href("puzzles", "harbour", "talk-ferryman"));
    const how = all(show(project, "puzzles", "harbour", "talk-ferryman").root, ".field")
      .find((f) => f.querySelector("h4").textContent === "How the player solves it").querySelector("p");
    assert.equal(how.textContent, "Say “Take me across.”, in Bram at the ferry");
    assert.equal(hrefOf(how.querySelector("a")), href("conversations", "bram"));
  });

  test("are on the screen of each character in them", () => {
    const panel = all(show(fixture(), "characters", "ferryman").root, ".panel").find((p) => p.querySelector("h3")?.textContent === "Conversations");
    assert.deepEqual(all(panel, "a").map(hrefOf), [href("conversations", "bram")]);
  });

  test("are in the feed as they change", () => {
    const before = fixture().files["conversations/bram.json"].data;
    const after = { ...before, held: { places: ["tower"] } };
    assert.deepEqual(changes(fixture(), "conversations", "conversations/bram.json", before, after),
      [{ subject: "Bram at the ferry", section: "Conversation", detail: "changed when it is held", href: href("conversations", "bram") }]);
  });
});
