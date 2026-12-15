// SPDX-License-Identifier: GPL-3.0-or-later
// The app's pages, by the address's fragment:
//
//   #/                           the projects (projects.js)
//   #/projects/ID                one project, its overview (project.js)
//   #/projects/ID/DOMAIN         one of its domains
//   #/projects/ID/DOMAIN/...     where in the domain: a thing, on its own
//                                screen; a tab; a tab, then a thing
//
// The fragment keeps the pages the app's own business: the server serves
// the same index.html whatever the page. Moving within a project keeps
// following it, rather than starting over.

import { showProject } from "./project.js";
import { showProjects } from "./projects.js";
import "./zoom.js";
import "./tip.js";

const view = document.getElementById("view");
let current = { id: null, page: { leave() {} } };

function address() {
  const [first, id, domain, ...at] = location.hash.replace(/^#\/?/, "").split("/").map((part) => {
    try {
      return decodeURIComponent(part);
    } catch {
      return null;   // a malformed address: treated as not there
    }
  });
  return first === "projects" && id ? { id, domain, at: at.filter(Boolean) } : { id: null };
}

function route() {
  const { id, domain, at } = address();
  if (id && id === current.id) {
    current.page.go(domain, at);
    return;
  }
  current.page.leave();
  current = { id, page: id ? showProject(view, id, domain, at) : showProjects(view) };
}

window.addEventListener("hashchange", route);
route();
