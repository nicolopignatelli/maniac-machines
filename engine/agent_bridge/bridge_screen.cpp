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

bool AgentBridge::writePixel(JsonWriter &w, int sx, int sy, Common::String &err) const {
	if (sx < 0 || sy < 0 || sx >= _vm->_screenWidth || sy >= _vm->_screenHeight) {
		err = Common::String::format("(%d,%d) is off screen (%dx%d)", sx, sy, _vm->_screenWidth, _vm->_screenHeight);
		return false;
	}
	Graphics::Surface *s = g_system->lockScreen();
	if (!s) {
		err = "lockScreen failed";
		return false;
	}
	int index = -1;
	byte rgb[3] = {0, 0, 0};
	if (s->format.bytesPerPixel == 1) {
		index = *(const byte *)s->getBasePtr(sx, sy);
		g_system->getPaletteManager()->grabPalette(rgb, index, 1);
	} else {
		uint32 c = s->format.bytesPerPixel == 2 ? *(const uint16 *)s->getBasePtr(sx, sy) : *(const uint32 *)s->getBasePtr(sx, sy);
		s->format.colorToRGB(c, rgb[0], rgb[1], rgb[2]);
	}
	g_system->unlockScreen();

	w.field("x", sx).field("y", sy).field("index", index);
	w.key("rgb").beginArray().value((int)rgb[0]).value((int)rgb[1]).value((int)rgb[2]).endArray();

	// Who drew it: the topmost layer at this point.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	Common::Array<int> tints;
	const bool inRoom = sy >= vs.topline && sy < vs.topline + vs.h;
	if (textAt(sx, sy)) {
		w.field("layer", "text");
	} else if (!inRoom) {
		w.field("layer", "verbs");
		int verb = 0;
		for (int slot = 1; slot < _vm->_numVerbs; slot++) {
			const VerbSlot &v = _vm->_verbs[slot];
			if (v.verbid && v.curmode && !v.saveid && v.curRect.contains(sx, sy))
				verb = v.verbid;
		}
		if (verb)
			w.field("verb", verb);
	} else if (const Actor *a = actorAt(sx, sy, &tints, 0)) {
		w.field("layer", "actor").field("actor", (int)a->_number);
	} else if (int obj = objectAt(sx, sy)) {
		w.field("layer", "object").field("object", obj);
	} else {
		w.field("layer", "background");
	}
	if (inRoom && !tints.empty()) {
		w.key("tinted_by").beginArray();
		for (uint k = 0; k < tints.size(); k++)
			w.value(tints[k]);
		w.endArray();
	}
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

} // End of namespace Scumm
