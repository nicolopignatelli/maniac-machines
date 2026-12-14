// SPDX-License-Identifier: GPL-3.0-or-later
// A picture of the project, zoomed: clicking one shows it alone over the
// window, as large as the window holds it. Esc or a click puts it away. A
// picture among others (a gallery, a folder of pictures) steps to the one
// before or after with the arrow keys.

import { element } from "./dom.js";

let shown = null;   // {viewer, img, all, i} while a picture is shown

function step(i) {
  shown.i = (i + shown.all.length) % shown.all.length;
  shown.img.src = shown.all[shown.i].src;
}

function open(img) {
  const all = [...(img.closest(".gallery")?.querySelectorAll(".picture img") ?? [img])];
  const viewer = element("div", null, "viewer");
  shown = { viewer, img: element("img"), all, i: all.indexOf(img) };
  shown.img.alt = "";
  viewer.append(shown.img);
  step(shown.i);
  document.body.append(viewer);
}

function close() {
  shown.viewer.remove();
  shown = null;
}

document.addEventListener("click", (event) => {
  if (shown) {
    if (shown.viewer.contains(event.target)) close();
    return;
  }
  const img = event.target.closest?.(".picture img");
  if (img) open(img);
});

document.addEventListener("keydown", (event) => {
  if (!shown) return;
  if (event.key === "ArrowRight") step(shown.i + 1);
  else if (event.key === "ArrowLeft") step(shown.i - 1);
  else if (event.key === "Escape") close();
  else return;
  event.preventDefault();
});
