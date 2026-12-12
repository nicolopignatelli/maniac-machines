// SPDX-License-Identifier: GPL-3.0-or-later
// The projects, kept fresh by the "projects" scope of live updates
// (server/src/maniac/projects/events.py).

import { page } from "./dom.js";
import { follow } from "./live.js";

function byName(a, b) {
  // As the server lists them: by name, then broken projects by id.
  if (!a.name !== !b.name) return a.name ? -1 : 1;
  return a.name
    ? a.name.localeCompare(b.name, undefined, { sensitivity: "base" }) || a.id.localeCompare(b.id)
    : a.id.localeCompare(b.id);
}

export function showProjects(view) {
  const $ = page(view, "projects-page");
  const list = $(".projects");
  const empty = $(".empty");
  document.title = "Maniac Machines Studio";

  let projects = new Map();   // id -> {id, name} or {id, problem}
  const fresh = new Set();    // ids added since the list was loaded, to point them out

  function render() {
    const items = [...projects.values()].sort(byName).map((p) => {
      const li = document.createElement("li");
      if (fresh.has(p.id)) li.classList.add("fresh");
      const link = document.createElement("a");
      link.href = `#/projects/${encodeURIComponent(p.id)}`;
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = p.name ?? p.id;
      link.append(name);
      if (p.problem) {
        li.classList.add("broken");
        const problem = document.createElement("span");
        problem.className = "problem";
        problem.textContent = p.problem;
        link.append(problem);
      }
      li.append(link);
      return li;
    });
    list.replaceChildren(...items);
    empty.hidden = projects.size > 0;
  }

  const changed = ({ project }) => {
    projects.set(project.id, project);
    render();
  };
  return follow("projects", {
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
}
