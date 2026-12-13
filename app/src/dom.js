// SPDX-License-Identifier: GPL-3.0-or-later
// What the pages share in building what they show, and the frame around
// them: the bar's crumbs and the status line.

// A page of the template `id`, in place of what `view` shows.
export function page(view, id) {
  view.replaceChildren(document.getElementById(id).content.cloneNode(true));
  return (selector) => view.querySelector(selector);
}

// An element with its text and class, both optional.
export function element(tag, text, className) {
  const e = document.createElement(tag);
  if (text !== undefined && text !== null) e.textContent = text;
  if (className) e.className = className;
  return e;
}

// A link to an address of the app.
export function link(href, ...content) {
  const a = element("a");
  a.href = href;
  a.append(...content);
  return a;
}

// Points an element out as just changed.
export function flash(element) {
  element.classList.remove("fresh");
  void element.offsetWidth;   // so the animation starts again
  element.classList.add("fresh");
}

// Where you are, in the bar: [text, href] pairs, the last one without href.
export function crumbs(...trail) {
  const nav = document.querySelector(".bar .crumbs");
  nav.replaceChildren(...trail.map(([text, href]) => href ? link(href, text) : element("span", text)));
  document.title = [...trail.slice(1).map(([text]) => text).reverse(), "Maniac Machines Studio"].join(" · ");
}

// What the status line shows: elements or text, left to right.
export function status(...content) {
  document.querySelector("footer.status").replaceChildren(
    ...content.filter(Boolean).map((c) => typeof c === "string" ? element("span", c) : c),
  );
}

// "just now", "5 min ago": how long ago `time` (ms) was.
export function ago(time) {
  const minutes = Math.floor((Date.now() - time) / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  return hours < 24 ? `${hours} h ago` : new Date(time).toLocaleString();
}
