---
name: assets
description: Use when saving, replacing, moving or removing one of a Maniac Machines project's assets, the files its data holds by their path (its images), or when something that holds one is renamed or removed: how the project's assets/ folder is kept in order, how its folders and files are named, and how each is tied to the part of the project it belongs to.
---

# Assets

A project's assets are the files its data holds by their path, as its
images are. A field that holds one says so in its schema (its schema is the
schema's definition of an asset): it holds the path of a file, or of a
folder of files that together make one asset. This skill is about keeping
them in order, never about what is in them.

## What order is for

Anyone opening `assets/`, the director, another agent, you months later,
should find an asset where they would look for it, tell from its path what
it belongs to, and find nothing there that the project doesn't use. The
order comes from the project itself: its data already says what there is
and what belongs to what, and `assets/` follows it rather than inventing a
structure of its own.

## How to keep it

* **Everything in `assets/`.** No asset in the project's top folder, which
  is its data's, nor in a folder beside it.
* **Laid out as the data is.** The folders follow the parts of the project
  and the things in them, as its data has them: an asset sits under what
  it belongs to, as its field sits in the data, so that knowing the data is
  enough to find it. Go only as deep as keeps that clear: a level that
  holds a single thing, and says nothing its parent doesn't, can go.
* **Named with the project's own names.** Folders and files take their
  names from the data (the ids of what they belong to, the names of the
  fields that hold them) and keep its spelling. A name says what the asset
  is to what it belongs to; a name of your own, a date or a version number
  says nothing the data doesn't know, and drifts from it.
* **One asset, one place.** The files that make one asset (a sequence, its
  parts) are one folder, the one its field holds; inside it, names that
  keep them in their order. An asset two things use is kept once, with the
  one it belongs to most, and the other's field holds the same path.
* **Only what the project uses.** Every file in `assets/` is held by a
  field, itself or through the folder it is in. What comes before an asset
  is accepted (candidates, drafts, earlier versions, references, prompts)
  is not the project's, and stays out of it.
* **The same way throughout.** Once the project has laid out a kind of
  asset, the next one of that kind follows it: look at how its neighbours
  are kept before saving one.

## Working with them

* **Saving one:** once the director has accepted it, save it where it
  belongs, then set its field to its path from the project's folder.
* **Replacing one:** save the new one in the place of the old, and remove
  whatever of the old one the new one doesn't replace.
* **When what an asset belongs to changes** (its id, its place in the
  data), move the asset with it and set its field to the new path.
* **Removing one:** remove its field and its files together, and any folder
  that is left empty. When something that holds assets is removed, its
  assets go with it.

## In the Studio

* After changing assets, check the project (see the Studio's guide): it
  reports an asset its field holds that isn't there, and a file in
  `assets/` that no field holds.
