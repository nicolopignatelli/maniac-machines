// SPDX-License-Identifier: GPL-3.0-or-later
// What the pages share in building what they show.

// A page of the template `id`, in place of what `view` shows.
export function page(view, id) {
  view.replaceChildren(document.getElementById(id).content.cloneNode(true));
  return (selector) => view.querySelector(selector);
}

// Points an element out as just changed.
export function flash(element) {
  element.classList.remove("fresh");
  void element.offsetWidth;   // so the animation starts again
  element.classList.add("fresh");
}
