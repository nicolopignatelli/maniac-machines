// SPDX-License-Identifier: GPL-3.0-or-later
// The studio: its projects, kept fresh by the "projects" scope of live
// updates (server/src/maniac/projects/events.py).

import { crumbs, element, link, page, status } from "./dom.js";
import { follow } from "./live.js";

function byTitle(a, b) {
  // As the server lists them: by title, or by codename until there is one.
  return (a.title ?? a.id).localeCompare(b.title ?? b.id, undefined, { sensitivity: "base" })
    || a.id.localeCompare(b.id);
}

export function showProjects(view) {
  const $ = page(view, "projects-page");
  const list = $(".projects");
  const empty = $(".empty");
  crumbs(["Studio"]);

  let projects = new Map();   // id -> {id, title}
  const fresh = new Set();    // ids added since the list was loaded, to point them out

  function render() {
    const items = [...projects.values()].sort(byTitle).map((p) => {
      const li = element("li", null, fresh.has(p.id) ? "fresh" : "");
      // Until there is a title, the codename stands in for it, once.
      li.append(link(
        `#/projects/${encodeURIComponent(p.id)}`,
        element("span", p.title ?? p.id, p.title ? "name" : "name untitled"),
        ...(p.title ? [element("span", p.id, "codename")] : []),
      ));
      return li;
    });
    list.replaceChildren(...items);
    empty.hidden = projects.size > 0;
    status(projects.size === 1 ? "1 project" : `${projects.size} projects`);
  }

  const changed = ({ project }) => {
    projects.set(project.id, project);
    render();
  };
  const stop = follow("projects", {
    projects: (data) => {
      projects = new Map(data.projects.map((p) => [p.id, p]));
      fresh.clear();
      render();
    },
    "project.added": (data) => {
      fresh.add(data.project.id);
      changed(data);
    },
    "project.changed": changed,
    "project.removed": ({ id }) => {
      projects.delete(id);
      fresh.delete(id);
      render();
    },
  });
  return {
    leave() {
      stop();
      status();
    },
  };
}
