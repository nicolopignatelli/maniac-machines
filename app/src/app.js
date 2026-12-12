// SPDX-License-Identifier: GPL-3.0-or-later
// The app's pages, by the address's fragment:
//
//   #/               the projects (projects.js)
//   #/projects/ID    one project (project.js)
//
// The fragment keeps the pages the app's own business: the server serves
// the same index.html whatever the page.

import { showProject } from "./project.js";
import { showProjects } from "./projects.js";

const view = document.getElementById("view");
let leave = () => {};

function route() {
  leave();
  const match = location.hash.match(/^#\/projects\/([^/]+)$/);
  let id = null;
  try {
    id = match && decodeURIComponent(match[1]);
  } catch {
    // A malformed address: the projects, rather than nothing.
  }
  leave = id ? showProject(view, id) : showProjects(view);
}

window.addEventListener("hashchange", route);
route();
