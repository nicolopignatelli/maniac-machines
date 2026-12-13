// SPDX-License-Identifier: GPL-3.0-or-later
// One project, kept fresh by the "projects/ID" scope of live updates
// (server/src/maniac/projects/events.py): the rail of its domains
// (domains.js), the domain picked in the workspace, where in it (a thing
// picked, in the inspector; a tab), and in the status line its problems and
// its last change.

import { DOMAINS } from "./domains.js";
import { ago, crumbs, element, flash, link, page, status } from "./dom.js";
import { follow } from "./live.js";

export function showProject(view, id, domain, at) {
  const $ = page(view, "project-page");
  const rail = $(".domains");
  const workspace = $(".workspace");
  const inspector = $(".inspector");
  const base = `#/projects/${encodeURIComponent(id)}`;
  // The address of a domain, and of where in it (parts: a tab, a thing...).
  const href = (domain, ...parts) => [base, domain, ...parts].filter(Boolean)
    .map((p, i) => i ? encodeURIComponent(p) : p).join("/");

  let where = { domain, at };
  let project = { id, title: null };
  let files = null;      // path -> {place, data} or {place, problem}, once loaded
  let notice = null;     // why there is nothing to show, if so
  let lastChange = null; // {what, removed, time}, since the page opened

  const domainOf = (place) => DOMAINS.find((d) => d.places.includes(place));
  const problemsIn = (d) => Object.values(files ?? {}).filter((f) => f.problem && d.places.includes(f.place));

  function renderRail(current) {
    rail.replaceChildren(...DOMAINS.map((d) => {
      const a = link(href(d.id === "overview" ? null : d.id), element("span", d.name));
      a.dataset.domain = d.id;
      if (d === current) a.className = "on";
      const problems = problemsIn(d).length;
      if (problems) a.append(element("span", String(problems), "badge broken"));
      else if (d.count && files) a.append(element("span", String(d.count(files)), "badge"));
      const li = element("li");
      li.append(a);
      return li;
    }));
  }

  function renderStatus() {
    if (!files) return status();
    const problems = Object.values(files).filter((f) => f.problem).length;
    const check = element("span", problems ? `● ${problems} ${problems === 1 ? "problem" : "problems"}` : "● no problems",
      problems ? "check broken" : "check ok");
    const change = lastChange && element("span",
      `last change: ${lastChange.what}${lastChange.removed ? " removed" : ""}, ${ago(lastChange.time)}`);
    status(check, change);
  }

  function render() {
    const current = DOMAINS.find((d) => d.id === where.domain) ?? DOMAINS[0];
    const name = project.title ?? project.id;
    renderRail(current);
    renderStatus();
    if (notice || !files) {
      crumbs(["Studio", "#/"], [name]);
      workspace.replaceChildren(...(notice ? [element("p", notice, "notice")] : []));
      inspector.hidden = true;
      return;
    }
    const shown = current.show({ project, files, at: where.at ?? [], href });
    const top = [];   // the domain's name (the overview has its own heading), then its problems
    if (current !== DOMAINS[0]) top.push(element("h2", current.name, "domain-header"));
    const problems = problemsIn(current);
    if (problems.length) {
      const list = element("ul", null, "problems");
      list.append(...problems.map((f) => element("li", f.problem)));
      top.push(list);
    }
    workspace.replaceChildren(...top, ...shown.workspace);
    inspector.replaceChildren(...(shown.inspector ? [shown.inspector] : []));
    inspector.hidden = !shown.inspector;
    const within = shown.crumbs ?? [];   // where in the domain: [[text, href?], ...]
    crumbs(["Studio", "#/"], [name, href()], ...(within.length
      ? [[current.name, href(current.id)], ...within]
      : [[current.name]]));
  }

  // Points out what shows a changed file: where it is on the page, or its
  // domain in the rail.
  function pointOut(path, place) {
    const shown = view.querySelectorAll(`[data-path="${CSS.escape(path)}"]`);
    if (shown.length) shown.forEach(flash);
    else {
      const d = domainOf(place);
      const a = d && rail.querySelector(`[data-domain="${d.id}"]`);
      if (a) flash(a);
    }
  }

  const ticking = setInterval(renderStatus, 30000);
  const stop = follow(`projects/${encodeURIComponent(id)}`, {
    project: (data) => {
      notice = null;
      project = data.project;
      files = data.files;
      render();
    },
    "project.changed": (data) => {
      project = data.project;
      render();
    },
    "file.changed": ({ path, file }) => {
      const before = files[path];
      const place = file?.place ?? before?.place;
      if (file) files[path] = file;
      else delete files[path];
      // What changed, as the page shows it: its domain, and its name if it has one.
      const name = (file ?? before)?.data?.name;
      const what = [domainOf(place)?.name, name].filter(Boolean).join(": ");
      lastChange = { what, removed: !file, time: Date.now() };
      render();
      pointOut(path, place);
    },
    "project.removed": () => {
      notice = "This project's folder is gone from the Studio's home.";
      render();
    },
  }, () => {
    notice = "There is no such project.";
    render();
  });

  render();
  return {
    go(domain, at) {
      where = { domain, at };
      render();
    },
    leave() {
      clearInterval(ticking);
      stop();
      status();
    },
  };
}
