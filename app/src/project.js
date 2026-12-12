// SPDX-License-Identifier: GPL-3.0-or-later
// One project with what is in it, kept fresh by the "projects/ID" scope of
// live updates (server/src/maniac/projects/events.py). The concept is
// Markdown, shown rendered by markdown-it (vendored: see ../README.md), with
// any HTML in it shown as text and only safe links kept.

import { flash, page } from "./dom.js";
import { follow } from "./live.js";

const markdown = await import("./vendor/markdown-it.mjs").then(
  ({ default: markdownit }) => {
    const md = markdownit({ linkify: true });
    // Links out of the Studio open beside it, never in its place.
    const linkOpen = md.renderer.rules.link_open
      ?? ((tokens, i, options, env, self) => self.renderToken(tokens, i, options));
    md.renderer.rules.link_open = (tokens, i, options, env, self) => {
      if (/^https?:/i.test(tokens[i].attrGet("href") ?? "")) {
        tokens[i].attrSet("target", "_blank");
        tokens[i].attrSet("rel", "noopener noreferrer");
      }
      return linkOpen(tokens, i, options, env, self);
    };
    return md;
  },
  (error) => {
    console.error("markdown-it isn't there: run app/tools/bootstrap", error);
    return null;
  },
);

export function showProject(view, id) {
  const $ = page(view, "project-page");
  const name = $(".name");
  const problem = $(".title .problem");
  const notice = $(".notice");
  const concept = $(".concept");
  const conceptProblem = $(".concept-problem");
  const conceptEmpty = $(".concept-empty");

  function showName(project) {
    name.textContent = project.name ?? project.id;
    problem.textContent = project.problem ?? "";
    problem.hidden = !project.problem;
    document.title = `${project.name ?? project.id} · Maniac Machines Studio`;
  }

  function showConcept(c) {
    conceptEmpty.hidden = c !== null;
    conceptProblem.hidden = !c?.problem;
    conceptProblem.textContent = c?.problem ?? "";
    concept.hidden = c?.text === undefined;
    if (c?.text === undefined) {
      concept.replaceChildren();
    } else if (markdown) {
      concept.innerHTML = markdown.render(c.text);   // safe: markdown-it escapes HTML, drops unsafe links
      concept.classList.remove("plain");
    } else {
      concept.textContent = c.text;
      concept.classList.add("plain");
    }
  }

  function showNotice(text) {
    notice.textContent = text ?? "";
    notice.hidden = !text;
  }

  return follow(`projects/${encodeURIComponent(id)}`, {
    project: (data) => {
      showNotice(null);
      $(".part").hidden = false;
      showName(data.project);
      showConcept(data.concept);
    },
    "project.changed": ({ project }) => {
      showName(project);
      flash(name);
    },
    "concept.changed": ({ concept: c }) => {
      showConcept(c);
      flash($(".part"));
    },
    "project.removed": () => showNotice("This project's folder is gone from the Studio's home."),
  }, () => {
    name.textContent = id;
    $(".part").hidden = true;
    showNotice("There is no such project.");
  });
}
