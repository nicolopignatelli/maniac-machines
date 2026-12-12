/* Maniac Machines - Script Creation Utility for Maniac Machines
 * Copyright (C) 2026 the Maniac Machines contributors
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include "common/hashmap.h"
#include "common/system.h"
#include "graphics/paletteman.h"
#include "graphics/surface.h"

#include "scumm/actor.h"
#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/gfx.h"
#include "scumm/object.h"
#include "scumm/scumm.h"
#include "scumm/verbs.h"

namespace Scumm {

// What is on screen, as data.
//
// The picture is composed by the engine: the room background with the objects
// drawn into it, the actors drawn over that in the order the engine draws
// them (each clipped by its mask plane), and, for SCUMM v6 and older, the text
// surface composited on top of everything. The bridge reads each layer from
// what the engine recorded while drawing (ScummEngine::_traceDraws): actors
// from their last costume draw (Actor::_drawTrace), text from the text
// surface and the characters drawn into the room, objects from the pixels
// their draws changed in the back buffer (the room without actors).

bool AgentBridge::actorDrawn(const Actor *a) const {
	return a && a->isInCurrentRoom() && a->_visible && a->_costume && a->_drawTrace.sequence;
}

const Common::Array<int16> &AgentBridge::textMask() const {
	// The colour of the text at each screen pixel, -1 where there is none.
	// The screen only changes between frames, so build it once per frame.
	if (_textMaskFrame == _frame && _textMask.size() == (uint)(_vm->_screenWidth * _vm->_screenHeight))
		return _textMask;
	const int w = _vm->_screenWidth, h = _vm->_screenHeight;
	_textMask.resize(w * h);
	for (int i = 0; i < w * h; i++)
		_textMask[i] = -1;

	// Talk and other text on the text surface, composited over the picture
	// (SCUMM v6 and older).
	const Graphics::Surface &t = _vm->_textSurface;
	const int m = _vm->_textSurfaceMultiplier;
	if (t.getPixels() && _vm->_game.version < 7)
		for (int sy = 0; sy < h; sy++)
			for (int sx = 0; sx < w; sx++) {
				const int ty = sy - _vm->_screenTop;
				if (ty < 0 || sx * m >= t.w || ty * m >= t.h)
					continue;
				const byte c = *(const byte *)t.getBasePtr(sx * m, ty * m);
				if (c != CHARSET_MASK_TRANSPARENCY)
					_textMask[sy * w + sx] = c;
			}

	// Text drawn into the room picture: there while the pixels a character
	// wrote still hold the colour it wrote.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	for (uint i = 0; i < _vm->_textGlyphTrace.size(); i++) {
		const PixelTrace &g = _vm->_textGlyphTrace[i];
		for (int y = 0; y < g.h; y++)
			for (int x = 0; x < g.w; x++) {
				const int16 c = g.pixels[y * g.w + x];
				const int sx = g.x + x - vs.xstart, ry = g.y + y, sy = ry + vs.topline;
				if (c < 0 || sx < 0 || sx >= w || ry < 0 || ry >= vs.h || sy >= h)
					continue;
				if (*vs.getPixels(sx, ry) == c && _textMask[sy * w + sx] < 0)
					_textMask[sy * w + sx] = c;
			}
	}
	_textMaskFrame = _frame;
	return _textMask;
}

bool AgentBridge::textAt(int sx, int sy) const {
	if (sx < 0 || sy < 0 || sx >= _vm->_screenWidth || sy >= _vm->_screenHeight)
		return false;
	return textMask()[sy * _vm->_screenWidth + sx] >= 0;
}

bool AgentBridge::actorCovers(const Actor *a, int sx, int sy) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const CostumeDrawTrace &t = a->_drawTrace;
	return t.covers(sx + vs.xstart - t.originX, sy - vs.topline);
}

const Actor *AgentBridge::actorAt(int sx, int sy, Common::Array<int> *tints, uint32 above) const {
	const Actor *top = nullptr;
	for (int i = 1; i < _vm->_numActors; i++) {
		const Actor *a = _vm->_actors[i];
		if (!actorDrawn(a) || a->_drawTrace.sequence <= above || !actorCovers(a, sx, sy))
			continue;
		if (a->_drawTrace.shadowMode) {
			// Translucent: it recolours whatever was drawn before it.
			if (tints)
				tints->push_back(a->_number);
		} else if (!top || a->_drawTrace.sequence > top->_drawTrace.sequence) {
			top = a;
		}
	}
	if (tints && top) {
		// Only tints drawn after the opaque owner recolour it.
		Common::Array<int> after;
		for (uint k = 0; k < tints->size(); k++)
			if (_vm->_actors[(*tints)[k]]->_drawTrace.sequence > top->_drawTrace.sequence)
				after.push_back((*tints)[k]);
		*tints = after;
	}
	return top;
}

// The room as drawn without actors (the background and the objects), at a
// screen column and a row of the room view.
static int backPixel(const VirtScreen &vs, int sx, int ry) {
	if (sx < 0 || sx >= vs.w || ry < 0 || ry >= vs.h)
		return -1;
	return vs.hasTwoBuffers ? *vs.getBackPixels(sx, ry) : *vs.getPixels(sx, ry);
}

// An object's latest draw is still on screen if most of the pixels it changed
// hold what it wrote: removing the object (the background is redrawn) or
// drawing another state over it changes them back. A few may match by chance.
bool AgentBridge::objectDrawn(int i) const {
	const int obj = _vm->_objs[i].obj_nr;
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	for (uint k = _vm->_objectDrawTrace.size(); k-- > 0;) {
		const PixelTrace &t = _vm->_objectDrawTrace[k];
		if (t.owner != obj)
			continue;
		uint changed = 0, kept = 0;
		for (int y = 0; y < t.h; y++)
			for (int x = 0; x < t.w; x++) {
				const int16 c = t.pixels[y * t.w + x];
				if (c < 0)
					continue;
				changed++;
				if (backPixel(vs, t.x + x - vs.xstart, t.y + y) == c)
					kept++;
			}
		return kept * 2 > changed;
	}
	return false;
}

int AgentBridge::objectAt(int sx, int sy) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const int rx = sx + vs.xstart, ry = sy - vs.topline;
	const int now = backPixel(vs, sx, ry);
	if (now < 0)
		return 0;
	// The latest draw that wrote what is there now, by an object still drawn.
	for (uint k = _vm->_objectDrawTrace.size(); k-- > 0;) {
		const PixelTrace &t = _vm->_objectDrawTrace[k];
		if (t.at(rx, ry) != now)
			continue;
		const int index = _vm->getObjectIndex(t.owner);
		if (index > 0 && objectDrawn(index))
			return t.owner;
	}
	return 0;
}

void AgentBridge::writeActorDraw(JsonWriter &w, const Actor *a) const {
	if (!actorDrawn(a)) {
		w.null();
		return;
	}
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const CostumeDrawTrace &t = a->_drawTrace;
	// Written pixels that nothing drawn later covers: later opaque actors, text.
	uint32 visible = 0;
	for (int y = t.bounds.top; y < t.bounds.bottom; y++)
		for (int x = t.bounds.left; x < t.bounds.right; x++) {
			if (!t.covers(x, y))
				continue;
			const int sx = x + t.originX - vs.xstart, sy = y + vs.topline;
			if (sx < 0 || sx >= _vm->_screenWidth || textAt(sx, sy))
				continue;
			if (!t.shadowMode && actorAt(sx, sy, nullptr, t.sequence))
				continue;
			visible++;
		}
	w.beginObject().field("order", t.sequence);
	w.key("rect").beginArray().value(t.bounds.left + t.originX - vs.xstart).value(t.bounds.top + vs.topline)
		.value((int)t.bounds.width()).value((int)t.bounds.height()).endArray();
	w.field("written", t.written).field("visible", visible).field("hidden", t.hidden).field("outside", t.outside);
	w.key("limbs").beginArray();
	for (int l = 0; l < 16; l++)
		if (t.limbImage[l] >= 0)
			w.beginArray().value(l).value((int)t.limbImage[l]).endArray();
	w.endArray().field("translucent", t.shadowMode != 0).endObject();
}

void AgentBridge::writeText(JsonWriter &w) const {
	// Text in the room view: talk, and printed text. Verb text has its own
	// state in `verbs`.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const Common::Array<int16> &mask = textMask();
	Common::Rect r;
	uint32 n = 0;
	bool colors[256] = {};
	for (int sy = vs.topline; sy < vs.topline + vs.h && sy < _vm->_screenHeight; sy++)
		for (int sx = 0; sx < _vm->_screenWidth; sx++) {
			const int16 c = mask[sy * _vm->_screenWidth + sx];
			if (c < 0)
				continue;
			n++;
			colors[c] = true;
			if (r.isEmpty())
				r = Common::Rect(sx, sy, sx + 1, sy + 1);
			else
				r.extend(Common::Rect(sx, sy, sx + 1, sy + 1));
		}
	w.beginObject().field("pixels", n);
	w.key("rect").beginArray().value((int)r.left).value((int)r.top).value((int)r.width()).value((int)r.height()).endArray();
	w.key("colors").beginArray();
	for (int c = 0; c < 256; c++)
		if (colors[c])
			w.value(c);
	w.endArray().endObject();
}

AgentBridge::Layer AgentBridge::layerAt(int sx, int sy, int &who, Common::Array<int> *tints) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	who = 0;
	if (textAt(sx, sy))
		return kLayerText;
	if (sy < vs.topline || sy >= vs.topline + vs.h) {
		for (int slot = 1; slot < _vm->_numVerbs; slot++) {
			const VerbSlot &v = _vm->_verbs[slot];
			if (v.verbid && v.curmode && !v.saveid && v.curRect.contains(sx, sy))
				who = v.verbid;
		}
		return kLayerVerbs;
	}
	if (const Actor *a = actorAt(sx, sy, tints, 0)) {
		who = a->_number;
		return kLayerActor;
	}
	if ((who = objectAt(sx, sy)))
		return kLayerObject;
	return kLayerBackground;
}

static const char *const kLayerNames[] = {"background", "object", "actor", "text", "verbs"};

// The screen as shown: a palette index (-1 on a true-colour screen) and the
// colour of every pixel of a rectangle, read in one lock.
static bool readScreen(int x, int y, int width, int height, Common::Array<int> &index, Common::Array<byte> &rgb,
		Common::String &err) {
	Graphics::Surface *s = g_system->lockScreen();
	if (!s) {
		err = "lockScreen failed";
		return false;
	}
	byte palette[256 * 3];
	if (s->format.bytesPerPixel == 1)
		g_system->getPaletteManager()->grabPalette(palette, 0, 256);
	index.resize(width * height);
	rgb.resize(width * height * 3);
	for (int j = 0; j < height; j++)
		for (int i = 0; i < width; i++) {
			const int k = j * width + i;
			byte *c = &rgb[3 * k];
			if (s->format.bytesPerPixel == 1) {
				index[k] = *(const byte *)s->getBasePtr(x + i, y + j);
				memcpy(c, palette + 3 * index[k], 3);
			} else {
				const void *p = s->getBasePtr(x + i, y + j);
				const uint32 v = s->format.bytesPerPixel == 2 ? *(const uint16 *)p : *(const uint32 *)p;
				index[k] = -1;
				s->format.colorToRGB(v, c[0], c[1], c[2]);
			}
		}
	g_system->unlockScreen();
	return true;
}

bool AgentBridge::grabShownScreen(ShownScreen &out) const {
	Graphics::Surface *s = g_system->lockScreen();
	if (!s)
		return false;
	const bool clut = s->format.bytesPerPixel == 1;
	if (clut) {
		out.w = s->w;
		out.h = s->h;
		out.pixels.resize(s->w * s->h);
		for (int j = 0; j < s->h; j++)
			memcpy(&out.pixels[j * s->w], s->getBasePtr(0, j), s->w);
		g_system->getPaletteManager()->grabPalette(out.palette, 0, 256);
	}
	g_system->unlockScreen();
	return clut;
}

// The same from a screen kept at a screen effect's step.
static void readShown(const AgentBridge::ShownScreen &shown, int x, int y, int width, int height,
		Common::Array<int> &index, Common::Array<byte> &rgb) {
	index.resize(width * height);
	rgb.resize(width * height * 3);
	for (int j = 0; j < height; j++)
		for (int i = 0; i < width; i++) {
			const int k = j * width + i;
			index[k] = shown.pixels[(y + j) * shown.w + x + i];
			memcpy(&rgb[3 * k], shown.palette + 3 * index[k], 3);
		}
}

bool AgentBridge::writePixel(JsonWriter &w, int sx, int sy, Common::String &err, const ShownScreen *shown) const {
	if (sx < 0 || sy < 0 || sx >= _vm->_screenWidth || sy >= _vm->_screenHeight) {
		err = Common::String::format("(%d,%d) is off screen (%dx%d)", sx, sy, _vm->_screenWidth, _vm->_screenHeight);
		return false;
	}
	Common::Array<int> index;
	Common::Array<byte> rgb;
	if (shown)
		readShown(*shown, sx, sy, 1, 1, index, rgb);
	else if (!readScreen(sx, sy, 1, 1, index, rgb, err))
		return false;
	w.field("x", sx).field("y", sy).field("index", index[0]);
	w.key("rgb").beginArray().value((int)rgb[0]).value((int)rgb[1]).value((int)rgb[2]).endArray();
	if (shown)
		return true;

	// Who drew it: the topmost layer at this point.
	Common::Array<int> tints;
	int who;
	const Layer layer = layerAt(sx, sy, who, &tints);
	w.field("layer", kLayerNames[layer]);
	if (layer == kLayerActor)
		w.field("actor", who);
	else if (layer == kLayerObject)
		w.field("object", who);
	else if (layer == kLayerVerbs && who)
		w.field("verb", who);
	if (!tints.empty()) {
		w.key("tinted_by").beginArray();
		for (uint k = 0; k < tints.size(); k++)
			w.value(tints[k]);
		w.endArray();
	}
	return true;
}

// Many pixels at once, for what changes many of them: fades (brightness),
// colour cycling (the same indices showing other colours: the digest),
// scrolling, actors and objects moving.
bool AgentBridge::writeRegion(JsonWriter &w, int x, int y, int width, int height, Common::String &err,
		const ShownScreen *shown) const {
	if (width <= 0 || height <= 0 || x < 0 || y < 0 || x + width > _vm->_screenWidth || y + height > _vm->_screenHeight) {
		err = Common::String::format("%dx%d at (%d,%d) is not on screen (%dx%d)", width, height, x, y,
			_vm->_screenWidth, _vm->_screenHeight);
		return false;
	}
	Common::Array<int> index;
	Common::Array<byte> rgb;
	if (shown)
		readShown(*shown, x, y, width, height, index, rgb);
	else if (!readScreen(x, y, width, height, index, rgb, err))
		return false;

	uint32 layers[kLayerCount] = {}, tinted = 0;
	Common::Array<int> tints;
	Common::HashMap<int, uint32> actors, objects;
	uint32 indices[256] = {};
	uint32 sum = 0;
	int lo = 255, hi = 0;
	uint64 digest = 14695981039346656037ULL; // FNV-1a over the colours shown, row by row
	for (int j = 0; j < height; j++)
		for (int i = 0; i < width; i++) {
			const int k = j * width + i;
			if (!shown) {
				int who;
				tints.clear();
				const Layer layer = layerAt(x + i, y + j, who, &tints);
				layers[layer]++;
				if (!tints.empty())
					tinted++;
				if (layer == kLayerActor)
					actors[who]++;
				else if (layer == kLayerObject)
					objects[who]++;
			}
			if (index[k] >= 0)
				indices[index[k]]++;
			const byte *c = &rgb[3 * k];
			const int luma = (299 * c[0] + 587 * c[1] + 114 * c[2] + 500) / 1000;
			sum += luma;
			lo = MIN(lo, luma);
			hi = MAX(hi, luma);
			for (int b = 0; b < 3; b++) {
				digest ^= c[b];
				digest *= 1099511628211ULL;
			}
		}

	const uint32 n = width * height;
	w.field("x", x).field("y", y).field("w", width).field("h", height).field("pixels", n);
	if (!shown) {
		w.key("layers").beginObject();
		for (int l = 0; l < kLayerCount; l++)
			w.field(kLayerNames[l], layers[l]);
		w.endObject().field("tinted", tinted);
		// Keyed by number, in ascending order.
		const Common::HashMap<int, uint32> *maps[] = {&actors, &objects};
		const char *const mapNames[] = {"actors", "objects"};
		for (int m = 0; m < 2; m++) {
			w.key(mapNames[m]).beginObject();
			for (int id = 0; id < _vm->_numGlobalObjects; id++)
				if (maps[m]->contains(id))
					w.field(Common::String::format("%d", id).c_str(), maps[m]->getVal(id));
			w.endObject();
		}
	}
	w.key("indices").beginObject();
	for (int c = 0; c < 256; c++)
		if (indices[c])
			w.field(Common::String::format("%d", c).c_str(), indices[c]);
	w.endObject();
	w.key("brightness").beginObject().field("mean", (int)((sum + n / 2) / n)).field("min", lo).field("max", hi).endObject();
	w.field("digest", Common::String::format("%08x%08x", (uint32)(digest >> 32), (uint32)digest));
	return true;
}

void AgentBridge::writePalette(JsonWriter &w) const {
	// The palette the game is using now, and the shadow table that translucent
	// actors (shadow mode) map the colours under them through.
	w.key("palette").beginArray();
	for (int i = 0; i < 256; i++) {
		const byte *c = _vm->_currentPalette + 3 * i;
		w.beginArray().value((int)c[0]).value((int)c[1]).value((int)c[2]).endArray();
	}
	w.endArray().key("shadow").beginArray();
	for (int i = 0; i < 256; i++)
		w.value(_vm->_shadowPalette ? (int)_vm->_shadowPalette[i] : i);
	w.endArray();
}

// The colour cycles the room declares (its CYCL block): each moves the
// colours of a palette range one place every `delay` ticks of 1/60 s
// (0: stopped), towards the end of the range or, `backward`, the start.
void AgentBridge::writeCycles(JsonWriter &w) const {
	w.beginArray();
	for (int i = 0; i < 16; i++) {
		const ColorCycle &c = _vm->_colorCycle[i];
		if (!c.start && !c.end)
			continue;  // not declared
		w.beginObject().field("number", i + 1)
			.key("colors").beginArray().value((int)c.start).value((int)c.end).endArray()
			.field("delay", (int)c.delay).field("running", c.delay != 0)
			.field("backward", (bool)(c.flags & 2)).field("steps", (int)_cycleSteps[i]).endObject();
	}
	w.endArray();
}


// Screen effects (fadeOut and fadeIn): what a script asks for with
// screenEffect (a room change), fadeOut or fadeIn (kernel functions 5, 6).
// The names the bridge reports for them (`transitions`, transition events).
static const char *const kPhaseNames[] = {"leave", "enter"};

static const char *screenEffectName(int effect) {
	switch (effect) {
	case 0: return "none";             // the room stays on screen until the next is drawn over it
	case 1: return "iris";
	case 2: return "box_from_top_left";
	case 3: return "box_from_bottom_right";
	case 4: return "box_to_top_left";
	// 5 and 6 were made for other games' room heights: they leave parts of
	// a 144-row room view untouched.
	case 5: return "inverse_iris";     // made for the rooms of SCUMM v1-v2
	case 6: return "horizontal_wipe";  // made for Maniac Mansion on the NES
	case 128: return "dissolve_blocks";
	case 129: return "cut";
	// 130-133 only enter: the new room pushes what was shown out.
	case 130: return "scroll_right";
	case 131: return "scroll_left";
	case 132: return "scroll_down";
	case 133: return "scroll_up";
	case 134: return "dissolve";       // pixel by pixel
	case 135: return "dissolve_columns";
	default: return "unknown";
	}
}

void AgentBridge::writeTransition(JsonWriter &w, int phase) const {
	const ScreenEffectRecord &r = _screenEffects[phase];
	w.field("phase", kPhaseNames[phase]).field("effect", r.effect).field("name", screenEffectName(r.effect))
		.field("frame", r.frame).field("steps", (int)r.steps.size());
}

void AgentBridge::writeTransitions(JsonWriter &w) const {
	w.beginObject();
	for (int p = 0; p < 2; p++) {
		w.key(kPhaseNames[p]);
		if (_screenEffects[p].effect < 0) {
			w.null();
		} else {
			w.beginObject();
			writeTransition(w, p);
			w.endObject();
		}
	}
	w.endObject();
}

const AgentBridge::ShownScreen *AgentBridge::effectStep(const Common::String &phase, int step, Common::String &err) const {
	const int p = phase == "enter" ? 1 : 0;
	const ScreenEffectRecord &r = _screenEffects[p];
	if (r.effect < 0) {
		err = Common::String::format("no screen effect has %s a room yet", p ? "shown" : "taken away");
		return nullptr;
	}
	if (step < 1 || step > (int)r.steps.size()) {
		err = Common::String::format("the last %s effect (%s, frame %u) has steps 1-%d, not %d", kPhaseNames[p],
			screenEffectName(r.effect), r.frame, (int)r.steps.size(), step);
		return nullptr;
	}
	const ShownScreen &s = r.steps[step - 1];
	if (s.pixels.empty()) {
		err = "the screen is not kept on a true-colour screen";
		return nullptr;
	}
	return &s;
}

} // End of namespace Scumm
