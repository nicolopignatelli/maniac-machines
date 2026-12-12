// SPDX-License-Identifier: GPL-3.0-or-later
// The project list, kept fresh by the server's "projects" scope of live
// updates (server/src/maniac/projects/events.py): the whole list when the
// stream opens (again after a reconnection), then each change.

const list = document.getElementById("projects");
const empty = document.getElementById("empty");
const connection = document.getElementById("status");

let projects = new Map();   // id -> {id, name} or {id, problem}
const fresh = new Set();    // ids added since the list was loaded, to point them out

function byName(a, b) {
  // As the server lists them: by name, then broken projects by id.
  if (!a.name !== !b.name) return a.name ? -1 : 1;
  return a.name
    ? a.name.localeCompare(b.name, undefined, { sensitivity: "base" }) || a.id.localeCompare(b.id)
    : a.id.localeCompare(b.id);
}

function render() {
  const items = [...projects.values()].sort(byName).map((p) => {
    const li = document.createElement("li");
    li.dataset.id = p.id;
    if (fresh.has(p.id)) li.classList.add("fresh");
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = p.name ?? p.id;
    li.append(name);
    if (p.problem) {
      li.classList.add("broken");
      const problem = document.createElement("span");
      problem.className = "problem";
      problem.textContent = p.problem;
      li.append(problem);
    }
    return li;
  });
  list.replaceChildren(...items);
  empty.hidden = projects.size > 0;
}

function setStatus(state, text) {
  connection.dataset.state = state;
  connection.textContent = text;
}

const events = new EventSource("/api/events/projects");
events.addEventListener("open", () => setStatus("live", "Live"));
events.addEventListener("error", () => setStatus("connecting", "Reconnecting…"));
events.addEventListener("projects", (e) => {
  projects = new Map(JSON.parse(e.data).projects.map((p) => [p.id, p]));
  fresh.clear();
  render();
});
for (const kind of ["added", "changed"]) {
  events.addEventListener(`project.${kind}`, (e) => {
    const { project } = JSON.parse(e.data);
    projects.set(project.id, project);
    if (kind === "added") fresh.add(project.id);
    render();
  });
}
events.addEventListener("project.removed", (e) => {
  const { id } = JSON.parse(e.data);
  projects.delete(id);
  fresh.delete(id);
  render();
});
