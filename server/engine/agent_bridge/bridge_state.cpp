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

// Game state as JSON: actors, objects, verbs, inventory, scripts, the whole.

#include "scumm/actor.h"
#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/agent_bridge/bridge_util.h"
#include "scumm/charset.h"
#include "scumm/gfx.h"
#include "scumm/object.h"
#include "scumm/scumm.h"
#include "scumm/script.h"
#include "scumm/verbs.h"

namespace Scumm {

void AgentBridge::writeClasses(JsonWriter &w, int obj) const {
	// Actors and objects share the engine's class table, numbered alike.
	w.beginArray();
	if (obj > 0 && obj < _vm->_numGlobalObjects)
		for (int cls = 1; cls <= 32; cls++)
			if (_vm->_classData[obj] & (1u << (cls - 1)))
				w.value(cls);
	w.endArray();
}

Common::String AgentBridge::objectName(int obj) const {
	return scummTextToPlain(_vm->getObjOrActorName(obj));
}

// The animation the engine last started on an actor (Actor::startAnimActor),
// by the name of its role in the costume, or its number.
static Common::String actorAnim(const Actor *a) {
	const int f = a->_frame;
	if (f == a->_talkStartFrame)
		return "talkStart";
	if (f == a->_talkStopFrame)
		return "talkStop";
	if (f == a->_walkFrame)
		return "walk";
	if (f == a->_standFrame)
		return "stand";
	if (f == a->_initFrame)
		return "init";
	return Common::String::format("%d", f);
}

void AgentBridge::writeActors(JsonWriter &w) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	w.beginArray();
	for (int i = 1; i < _vm->_numActors; i++) {
		Actor *a = _vm->_actors[i];
		if (!a || (!a->_costume && !a->isInCurrentRoom()))
			continue;
		const Common::Point p = a->getRealPos();
		const bool here = a->isInCurrentRoom();
		int cx, cy;
		const bool onScreen = roomThingCenter(i, cx, cy) && inRoomView(cx, cy);
		w.beginObject()
			.field("id", i).field("name", scummTextToPlain(a->getActorName())).field("room", a->getRoom())
			.field("in_room", here).field("x", (int)p.x).field("y", (int)p.y)
			.field("screen_x", p.x - vs.xstart).field("screen_y", p.y + vs.topline)
			.field("facing", a->getFacing()).field("costume", (int)a->_costume).field("moving", (int)a->_moving)
			.field("top", a->_top + vs.topline).field("bottom", a->_bottom + vs.topline)
			.field("walkbox", (int)a->_walkbox).field("zplane", here ? (int)a->getClipZPlane() : 0)
			.field("visible", a->_visible).field("on_screen", onScreen);
		w.key("scale").beginArray().value((int)a->_scalex).value((int)a->_scaley).endArray();
		w.field("elevation", a->getElevation()).field("shadow", (int)a->_shadowMode)
			.field("anim_speed", a->getAnimSpeed()).field("anim", actorAnim(a)).key("classes");
		writeClasses(w, i);
		w.key("drawn");
		writeActorDraw(w, a);
		w.endObject();
	}
	w.endArray();
}

void AgentBridge::writeObjects(JsonWriter &w) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	w.beginArray();
	for (int i = 1; i < _vm->_numLocalObjects; i++) {
		const ObjectData &od = _vm->_objs[i];
		if (!od.obj_nr)
			continue;
		// Where actors walk to for this object. In v6 this comes from the
		// current state's image hotspot, so ask the engine rather than
		// reading walk_x/walk_y.
		int wx, wy, cx, cy;
		_vm->getObjectXYPos(od.obj_nr, wx, wy);
		const bool onScreen = roomThingCenter(od.obj_nr, cx, cy) && inRoomView(cx, cy);
		w.beginObject()
			.field("id", (int)od.obj_nr).field("name", objectName(od.obj_nr)).field("state", (int)_vm->getState(od.obj_nr))
			.field("x", (int)od.x_pos).field("y", (int)od.y_pos).field("w", (int)od.width).field("h", (int)od.height);
		w.key("screen").beginArray().value(od.x_pos - vs.xstart).value(od.y_pos + vs.topline)
			.value((int)od.width).value((int)od.height).endArray();
		w.field("on_screen", onScreen).key("walk").beginArray().value(wx).value(wy).endArray();
		w.field("untouchable", _vm->getClass(od.obj_nr, kObjectClassUntouchable)).key("classes");
		writeClasses(w, od.obj_nr);
		w.field("parent", (int)od.parent).field("drawn", objectDrawn(i)).endObject();
	}
	w.endArray();
}

void AgentBridge::writeVerbs(JsonWriter &w) const {
	// The verb under the pointer, as the engine finds it for a click.
	const int pointed = _vm->findVerbAtPos(_vm->_mouse.x, _vm->_mouse.y);
	w.beginArray();
	for (int slot = 1; slot < _vm->_numVerbs; slot++) {
		const VerbSlot &v = _vm->_verbs[slot];
		if (!v.verbid)
			continue;
		// The text as drawn: the engine expands %v{} %n{} %s{} %i{} codes
		// (sentence lines, dialogue choices) when it draws the verb.
		Common::String name;
		bool clipped = false;
		if (v.type == kTextVerbType) {
			const byte *p = _vm->getResourceAddress(rtVerb, slot);
			if (p) {
				byte buf[512];
				_vm->convertMessageToString(p, buf, sizeof(buf));
				name = scummTextToPlain(buf);
				// The engine cuts a verb's text at the screen's right edge (it
				// doesn't wrap): cut when the text, whole, is wider than what
				// reaches that edge.
				if (v.curRect.right >= _vm->_screenWidth && _vm->_charset) {
					const int was = _vm->_charset->getCurID();
					_vm->_charset->setCurID(v.charset_nr);
					clipped = _vm->_charset->getStringWidth(0, buf) > v.curRect.width();
					_vm->_charset->setCurID(was);
				}
			}
		}
		// Verbs put away with saveVerbs keep their mode but are not drawn.
		const char *mode = v.saveid ? "hidden" : v.curmode == 1 ? "visible" : (v.curmode == 2 ? "dimmed" : "hidden");
		w.beginObject()
			.field("id", (int)v.verbid).field("slot", slot).field("name", name).field("mode", mode)
			.field("key", (int)v.key);
		w.key("rect").beginArray().value((int)v.curRect.left).value((int)v.curRect.top)
			.value((int)v.curRect.width()).value((int)v.curRect.height()).endArray();
		// An image verb set with setVerbObject shows that object (an inventory
		// item, usually): the engine keeps its number in imgindex.
		w.field("image", v.type == kImageVerbType)
			.field("object", v.type == kImageVerbType ? (int)v.imgindex : 0)
			.field("pointed", pointed == slot).field("clipped", clipped)
			// Drawn in its hicolor: a text verb with one, under the pointer.
			// (The engine keeps a picture verb as _verbMouseOver after the
			// pointer leaves it, as it never draws one highlighted.)
			.field("highlighted", _vm->_verbMouseOver == slot && v.type == kTextVerbType && v.hicolor != 0)
			.field("color", (int)v.color).field("hicolor", (int)v.hicolor).field("dimcolor", (int)v.dimcolor)
			.field("bkcolor", (int)v.bkcolor).field("charset", (int)v.charset_nr).field("center", v.center)
			.endObject();
	}
	w.endArray();
}

void AgentBridge::writeInventory(JsonWriter &w) const {
	const int egoId = _vm->VAR_EGO != 0xFF ? _vm->_scummVars[_vm->VAR_EGO] : -1;
	w.beginArray();
	for (int i = 0; i < _vm->_numInventory; i++) {
		const int obj = _vm->_inventory[i];
		if (!obj)
			continue;
		const int owner = _vm->getOwner(obj);
		w.beginObject().field("id", obj).field("name", objectName(obj)).field("owner", owner)
			.field("ego", owner == egoId).key("classes");
		writeClasses(w, obj);
		w.endObject();
	}
	w.endArray();
}

void AgentBridge::writeScripts(JsonWriter &w) const {
	w.beginArray();
	for (int i = 0; i < NUM_SCRIPT_SLOT; i++) {
		const ScriptSlot &s = _vm->vm.slot[i];
		if (s.status == ssDead)
			continue;
		w.beginObject().field("slot", i).field("number", (int)s.number).field("status", (int)s.status)
			.field("where", (int)s.where).field("freeze", (int)s.freezeCount)
			.field("cutscene_override", (int)s.cutsceneOverride).endObject();
	}
	w.endArray();
}

// The camera: where its centre is (x, room coordinates) and where it is
// going, between min_x and max_x (half a screen in from the room's edges).
// It follows an actor, pans to dest_x on a script's say, or stays put.
void AgentBridge::writeCamera(JsonWriter &w) const {
	const CameraData &c = _vm->camera;
	const char *mode = c._mode == kFollowActorCameraMode ? "follow"
	                 : c._mode == kPanningCameraMode ? "pan" : "normal";
	w.beginObject().field("x", (int)c._cur.x).field("y", (int)c._cur.y).field("dest_x", (int)c._dest.x)
		.field("mode", mode).field("follows", c._mode == kFollowActorCameraMode ? (int)c._follows : 0)
		.field("min_x", _vm->VAR_CAMERA_MIN_X != 0xFF ? _vm->_scummVars[_vm->VAR_CAMERA_MIN_X] : 0)
		.field("max_x", _vm->VAR_CAMERA_MAX_X != 0xFF ? _vm->_scummVars[_vm->VAR_CAMERA_MAX_X] : 0)
		.field("moving", cameraMoving()).endObject();
}

void AgentBridge::writeState(JsonWriter &w) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	w.field("mode", _stepped ? "stepped" : "realtime").field("room", (int)_vm->_currentRoom).key("ego");
	if (const Actor *a = ego())
		w.beginObject().field("id", (int)a->_number).field("x", (int)a->getRealPos().x)
			.field("y", (int)a->getRealPos().y).field("moving", (int)a->_moving).endObject();
	else
		w.null();
	w.key("screen").beginObject().field("w", _vm->_screenWidth).field("h", _vm->_screenHeight)
		.field("main_top", vs.topline).field("main_h", vs.h).field("scroll_x", vs.xstart)
		.field("room_w", (int)_vm->_roomWidth).field("room_h", (int)_vm->_roomHeight).endObject();
	w.key("camera");
	writeCamera(w);
	w.key("mouse").beginObject().field("x", (int)_vm->_mouse.x).field("y", (int)_vm->_mouse.y).endObject();
	w.key("flags").beginObject().field("idle", isIdle())
		.field("userput", (int)_vm->_userPut)
		.field("cursor", (int)_vm->_cursor.state).field("cutscene", (int)_vm->vm.cutSceneStackPointer)
		.field("talking", (bool)_vm->_haveMsg).field("talk_actor", _vm->getTalkingActor())
		.field("sentence", (int)_vm->_sentenceNum).endObject();
	w.key("actors");
	writeActors(w);
	w.key("objects");
	writeObjects(w);
	w.key("verbs");
	writeVerbs(w);
	w.key("inventory");
	writeInventory(w);
	w.key("text");
	writeText(w);
	w.key("sounds");
	writeSounds(w);
	w.key("voice");
	writeVoice(w);
	w.field("music_driver", musicDriver());
	w.key("cycles");
	writeCycles(w);
	w.key("transitions");
	writeTransitions(w);
}

} // End of namespace Scumm
