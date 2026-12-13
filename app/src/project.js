// SPDX-License-Identifier: GPL-3.0-or-later
// One project with what is in it, kept fresh by the "projects/ID" scope of
// live updates (server/src/maniac/projects/events.py): the files of its
// places, each as its schema has it (server/home/schemas/). Their text is
// Markdown, rendered by markdown-it (vendored: see ../README.md), with any
// HTML in it shown as text and only safe links kept.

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

// Markdown as elements; as plain text if markdown-it isn't there.
function rendered(text) {
  const div = document.createElement("div");
  if (markdown) {
    div.innerHTML = markdown.render(text);   // safe: markdown-it escapes HTML, drops unsafe links
  } else {
    div.className = "plain";
    div.textContent = text;
  }
  return div;
}

function element(tag, text, className) {
  const e = document.createElement(tag);
  if (text !== undefined) e.textContent = text;
  if (className) e.className = className;
  return e;
}

// A part of the project: a heading and what is under it.
function part(heading, ...content) {
  const section = element("section");
  section.append(element("h4", heading), ...content);
  return section;
}

// What the project's files hold, part by part, leaving out what isn't there
// yet: its core and narrative, then its characters.
function parts(files) {
  const data = (path) => files[path]?.data ?? {};
  const core = data("core.json");
  const narrative = data("narrative.json");
  const characters = Object.entries(files)
    .filter(([, file]) => file.place === "character" && file.data)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([, file]) => file.data);
  const out = [];
  if (core.premise) out.push(part("Premise", rendered(core.premise)));
  if (narrative.world?.description || narrative.world?.image) {
    const world = [];
    if (narrative.world.description) world.push(rendered(narrative.world.description));
    if (narrative.world.image) world.push(element("p", `Picture: ${narrative.world.image}`, "path"));
    out.push(part("World", ...world));
  }
  if (narrative.goal) out.push(part("Goal", rendered(narrative.goal)));
  if (characters.length) {
    const ul = element("ul", undefined, "cast");
    for (const character of characters) {
      const li = element("li");
      li.append(element("strong", character.name));
      if (character.description) li.append(rendered(character.description));
      ul.append(li);
    }
    out.push(part("Characters", ul));
  }
  return out;
}

export function showProject(view, id) {
  const $ = page(view, "project-page");
  const name = $(".name");
  const codename = $(".title .codename");
  const notice = $(".notice");
  const contents = $(".contents");
  const problems = $(".problems");
  const empty = $(".part .empty");
  let files = {};   // path -> {place, data} or {place, problem}

  function showName(project) {
    name.textContent = project.title ?? project.id;
    codename.textContent = `Codename: ${project.id}`;
    document.title = `${project.title ?? project.id} · Maniac Machines Studio`;
  }

  function showFiles() {
    const shown = parts(files);
    const wrong = Object.values(files).filter((file) => file.problem).map((file) => element("li", file.problem));
    empty.hidden = Object.keys(files).length > 0;
    problems.hidden = wrong.length === 0;
    problems.replaceChildren(...wrong);
    contents.hidden = shown.length === 0;
    contents.replaceChildren(...shown);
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
      files = data.files;
      showFiles();
    },
    "project.changed": ({ project }) => {
      showName(project);
      flash(name);
    },
    "file.changed": ({ path, file }) => {
      if (file) files[path] = file;
      else delete files[path];
      showFiles();
      flash($(".part"));
    },
    "project.removed": () => showNotice("This project's folder is gone from the Studio's home."),
  }, () => {
    name.textContent = id;
    $(".part").hidden = true;
    showNotice("There is no such project.");
  });
}
