// SPDX-License-Identifier: GPL-3.0-or-later
// One project, kept fresh by the "projects/ID" scope of live updates
// (server/src/maniac/projects/events.py): the rail of its domains
// (domains.js), the domain picked in the workspace, where in it (a tab, a
// thing's own screen), the feed of what changed since the page opened,
// under the rail, and in the status line its problems. Following the
// agent (a choice kept across pages and visits), the view goes wherever the
// feed's newest entry points, as each change comes in.

import { DOMAINS, GROUPS } from "./domains.js";
import { ago, crumbs, element, flash, link, page, status } from "./dom.js";
import { follow } from "./live.js";

export function showProject(view, id, domain, at) {
  const $ = page(view, "project-page");
  const rail = $(".domains");
  const feed = $(".feed .entries");
  const feedEmpty = $(".feed .none");
  const following = $(".feed .follow input");
  const workspace = $(".workspace");
  const base = `#/projects/${encodeURIComponent(id)}`;
  // The address of a domain, and of where in it (parts: a tab, a thing...).
  const href = (domain, ...parts) => [base, domain, ...parts].filter(Boolean)
    .map((p, i) => i ? encodeURIComponent(p) : p).join("/");

  let where = { domain, at };
  let project = { id, title: null };
  let files = null;      // path -> {part, data} or {part, problem}, once loaded
  let assets = {};       // path -> version: the files in the project's assets/
  let puzzles = { chapters: [] };   // the puzzles' map, as the server plays them
  let benches = {};      // name -> {aspect, subject, record, outdated}: the project's benches
  let notice = null;     // why there is nothing to show, if so
  let entries = [];      // the feed, newest first: {subject, section, detail?, href, time, fresh}
  let pointing = null;   // the change to point out once the view has followed the agent to it: {path, part}

  // Follow the agent: go where the feed's newest entry points, then point
  // out what changed there. False if the view is there already, or isn't
  // following.
  const FOLLOW = "maniac.follow-the-agent";
  following.checked = localStorage.getItem(FOLLOW) === "yes";
  function follows(entry, path, part) {
    if (!following.checked || !entry || location.hash === entry.href) return false;
    pointing = path ? { path, part } : null;
    location.hash = entry.href;
    return true;
  }
  following.addEventListener("change", () => {
    localStorage.setItem(FOLLOW, following.checked ? "yes" : "no");
    follows(entries[0]);
  });

  // The address of one of the project's assets, as its version is: a new
  // version is a new address, which the browser loads again. Null if it isn't there.
  const asset = (path) => path in assets
    ? `/api/projects/${encodeURIComponent(id)}/${path.split("/").map(encodeURIComponent).join("/")}`
      + `?v=${encodeURIComponent(assets[path])}`
    : null;
  // The files an asset holds: the file itself, or those of its folder, in order.
  const assetFiles = (path) => path in assets ? [path]
    : Object.keys(assets).filter((p) => p.startsWith(`${path}/`)).sort();
  const domainOf = (part) => DOMAINS.find((d) => d.parts.includes(part));
  // The address of a file a bench's record names; it changes with each run.
  const capture = (name, file) => {
    const taken = benches[name]?.record?.taken ?? "";
    return `/api/projects/${encodeURIComponent(id)}/captures/${name.split("/").map(encodeURIComponent).join("/")}`
      + `/${encodeURIComponent(file)}?v=${encodeURIComponent(taken)}`;
  };
  const problemsIn = (d) => Object.values(files ?? {}).filter((f) => f.problem && d.parts.includes(f.part));

  // The sections of a domain that has them, all of them, nested as deep as
  // it nests them, so that the rail keeps its shape wherever the address
  // goes: in the domain picked (`at`, null in the others), those on the
  // way to the address open, the one at its end on. A part the address
  // doesn't have picks the first section of its level, as the domain does.
  function renderSections(d, sections, parents, at) {
    const ul = element("ul");
    ul.append(...sections.map((section, i) => {
      const path = [...parents, section.id];
      const a = link(href(d.id, ...path), element("span", section.name));
      a.style.setProperty("--depth", path.length);
      if (section.count && files) a.append(element("span", String(section.count(files)), "badge"));
      const li = element("li");
      li.append(a);
      const picked = at !== null && (at[0] === section.id || (at[0] === undefined && i === 0));
      if (picked) a.className = section.sections?.length ? "open" : "on";
      if (section.sections?.length) li.append(renderSections(d, section.sections, path, picked ? at.slice(1) : null));
      return li;
    }));
    return ul;
  }

  // The domains, each group of them under its name (domains.js).
  function renderRail(current) {
    const listed = DOMAINS.filter((d) => !d.hidden);
    rail.replaceChildren(...listed.flatMap((d, i) => {
      const heading = d.group && d.group !== listed[i - 1]?.group ? [element("li", GROUPS[d.group], "group")] : [];
      const a = link(href(d.id === "overview" ? null : d.id), element("span", d.name));
      a.dataset.domain = d.id;
      if (d === current) a.className = d.sections ? "open" : "on";
      const problems = problemsIn(d).length;
      if (problems) a.append(element("span", String(problems), "badge broken"));
      else if (d.count && files) a.append(element("span", String(d.count(files)), "badge"));
      const li = element("li");
      li.append(a);
      if (d.sections) li.append(renderSections(d, d.sections, [], d === current ? where.at ?? [] : null));
      return [...heading, li];
    }));
  }

  function renderStatus() {
    if (!files) return status();
    const problems = Object.values(files).filter((f) => f.problem).length;
    status(element("span", problems ? `● ${problems} ${problems === 1 ? "problem" : "problems"}` : "● no problems",
      problems ? "check broken" : "check ok"));
  }

  function renderFeed() {
    feedEmpty.hidden = entries.length > 0;
    feed.replaceChildren(...entries.map((entry) => {
      const li = element("li");
      const a = link(entry.href, element("strong", entry.subject), element("time", ago(entry.time)));
      a.title = `${entry.section} · ${entry.subject}${entry.detail ? `: ${entry.detail}` : ""}`;   // in full, where it's cut short
      const line = element("span", null, "detail");
      line.append(element("small", entry.section));
      if (entry.detail) line.append(` · ${entry.detail}`);
      a.append(line);
      li.append(a);
      if (entry.fresh) {
        flash(li);
        entry.fresh = false;
      }
      return li;
    }));
  }

  // What the feed says of a file's change, by its domain (domains.js): a file
  // that broke, or was fixed, says just that.
  function told(path, before, file) {
    const d = domainOf(file?.part ?? before?.part);
    if (!d) return [];
    const at = href(d.id === "overview" ? null : d.id);
    if (file?.problem) return [{ subject: path, section: d.name, detail: "has a problem", href: at }];
    if (before?.problem && file) return [{ subject: path, section: d.name, detail: "is fixed", href: at }];
    return d.changes?.({ path, before: before?.data, after: file?.data, files, href })
      ?? [{ subject: path, section: d.name, href: at }];
  }

  function render() {
    const current = DOMAINS.find((d) => d.id === where.domain) ?? DOMAINS[0];
    const name = project.title ?? project.id;
    renderRail(DOMAINS.find((d) => d.id === current.under) ?? current);
    renderStatus();
    if (notice || !files) {
      crumbs(["Studio", "#/"], [name]);
      workspace.replaceChildren(...(notice ? [element("p", notice, "notice")] : []));
      return;
    }
    const shown = current.show({ project, files, puzzles, benches, at: where.at ?? [], href, asset, assetFiles,
      capture });
    const top = [];   // the domain's name (the overview has its own heading), then its problems
    if (current !== DOMAINS[0]) top.push(element("h2", current.name, "domain-header"));
    const problems = problemsIn(current);
    if (problems.length) {
      const list = element("ul", null, "problems");
      list.append(...problems.map((f) => element("li", f.problem)));
      top.push(list);
    }
    workspace.replaceChildren(...top, ...shown.workspace);
    const within = shown.crumbs ?? [];   // where in the domain: [[text, href?], ...]
    const home = DOMAINS.find((d) => d.id === current.under) ?? current;
    crumbs(["Studio", "#/"], [name, href()], ...(within.length
      ? [[home.name, href(home.id)], ...within]
      : [[home.name]]));
  }

  // Points out what shows a changed file: where it is on the page, or its
  // domain in the rail.
  function pointOut(path, part) {
    const shown = view.querySelectorAll(`[data-path="${CSS.escape(path)}"]`);
    if (shown.length) shown.forEach(flash);
    else {
      const d = domainOf(part);
      const a = d && rail.querySelector(`[data-domain="${d.id}"]`);
      if (a) flash(a);
    }
  }

  const ticking = setInterval(renderFeed, 30000);   // how long ago each change was
  const stop = follow(`projects/${encodeURIComponent(id)}`, {
    project: (data) => {
      // The whole project, at first and again after a reconnection: what
      // changed while the page wasn't following goes to the feed too.
      const before = files;
      notice = null;
      project = data.project;
      files = data.files;
      assets = data.assets;
      puzzles = data.puzzles;
      benches = data.benches ?? {};
      if (before) {
        const time = Date.now();
        const missed = [...new Set([...Object.keys(before), ...Object.keys(files)])].sort()
          .filter((path) => JSON.stringify(before[path]) !== JSON.stringify(files[path]))
          .flatMap((path) => told(path, before[path], files[path]));
        entries = [...missed.map((e) => ({ ...e, time, fresh: true })), ...entries].slice(0, 100);
        renderFeed();
        follows(missed[0]);
      }
      render();
    },
    "project.changed": (data) => {
      project = data.project;
      render();
    },
    "file.changed": ({ path, file }) => {
      const before = files[path];
      const part = file?.part ?? before?.part;
      if (file) files[path] = file;
      else delete files[path];
      const time = Date.now();
      const news = told(path, before, file);
      entries = [...news.map((e) => ({ ...e, time, fresh: true })), ...entries].slice(0, 100);
      render();
      renderFeed();
      if (!follows(news[0], path, part)) pointOut(path, part);
    },
    "puzzles.changed": (data) => {
      puzzles = data.puzzles;
      render();
    },
    "benches.changed": (data) => {
      const before = benches;
      benches = data.benches;
      const time = Date.now();
      const news = Object.entries(benches).filter(([name, b]) => b.record?.taken !== before[name]?.record?.taken)
        .flatMap(([name, b]) => {
          const d = DOMAINS.find((x) => x.bench === b.aspect);
          if (!d || !b.record) return [];
          const shown = b.record.captures?.length ?? 0;
          return [{ subject: b.subject ?? d.name, section: d.name, href: href(d.id),
            detail: b.record.problem ? "has a problem" : `captured ${shown}` }];
        });
      entries = [...news.map((e) => ({ ...e, time, fresh: true })), ...entries].slice(0, 100);
      render();
      renderFeed();
    },
    "asset.changed": ({ path, version }) => {
      if (version) assets[path] = version;
      else delete assets[path];
      render();
      view.querySelectorAll(`[data-asset="${CSS.escape(path)}"]`).forEach(flash);
    },
    "project.removed": () => {
      notice = "Project folder missing";
      render();
    },
  }, () => {
    notice = "No such project";
    render();
  });

  render();
  renderFeed();
  return {
    go(domain, at) {
      where = { domain, at };
      render();
      workspace.scrollTop = 0;   // another screen starts at its top; a change to this one keeps the place
      if (pointing) {            // followed the agent here: show what it changed
        view.querySelector(`[data-path="${CSS.escape(pointing.path)}"]`)?.scrollIntoView({ block: "nearest" });
        pointOut(pointing.path, pointing.part);
        pointing = null;
      }
    },
    leave() {
      clearInterval(ticking);
      stop();
      status();
    },
  };
}
