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

// Input injected the way a player's arrives: queued, one action per frame
// (see AgentBridge::letFrameRun).

#include "common/events.h"
#include "common/keyboard.h"

#include "scumm/actor.h"
#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_util.h"
#include "scumm/gfx.h"
#include "scumm/object.h"
#include "scumm/scumm.h"
#include "scumm/verbs.h"

namespace Scumm {

void AgentBridge::injectMouse(int x, int y) {
	Common::Event ev;
	ev.type = Common::EVENT_MOUSEMOVE;
	ev.mouse = Common::Point(x, y);
	Common::Array<Common::Event> action;
	action.push_back(ev);
	queueAction(action);
}

void AgentBridge::injectClick(int x, int y, bool right) {
	// Like a real player: the pointer arrives first and the press happens on a
	// later frame. Game scripts commonly track the hovered object from the
	// mouse position (e.g. a "mouse watch" thread) and read it on click.
	injectMouse(x, y);
	Common::Array<Common::Event> action;
	Common::Event ev;
	ev.mouse = Common::Point(x, y);
	ev.type = right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN;
	action.push_back(ev);
	ev.type = right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP;
	action.push_back(ev);
	queueAction(action);
}

bool AgentBridge::injectKey(const Common::String &nameIn, Common::String &err) {
	Common::String name = nameIn;
	Common::KeyState ks;
	if (name.size() == 1) {
		char c = name[0];
		char lower = (c >= 'A' && c <= 'Z') ? c - 'A' + 'a' : c;
		ks = Common::KeyState((Common::KeyCode)lower, c, (c >= 'A' && c <= 'Z') ? Common::KBD_SHIFT : 0);
	} else {
		name.toLowercase();
		if (name == "esc" || name == "escape")
			ks = Common::KeyState(Common::KEYCODE_ESCAPE, Common::ASCII_ESCAPE);
		else if (name == "enter" || name == "return")
			ks = Common::KeyState(Common::KEYCODE_RETURN, Common::ASCII_RETURN);
		else if (name == "space")
			ks = Common::KeyState(Common::KEYCODE_SPACE, ' ');
		else if (name == "tab")
			ks = Common::KeyState(Common::KEYCODE_TAB, Common::ASCII_TAB);
		else if (name == "backspace")
			ks = Common::KeyState(Common::KEYCODE_BACKSPACE, Common::ASCII_BACKSPACE);
		else if (name.size() >= 2 && name[0] == 'f') {
			int n;
			if (!parseInt(Common::String(name.c_str() + 1), n) || n < 1 || n > 12) {
				err = "unknown key " + nameIn;
				return false;
			}
			ks = Common::KeyState((Common::KeyCode)(Common::KEYCODE_F1 + n - 1), Common::ASCII_F1 + n - 1);
		} else {
			err = "unknown key " + nameIn + " (use a single character, esc, enter, space, tab, backspace or f1-f12)";
			return false;
		}
	}
	Common::Array<Common::Event> action;
	Common::Event ev;
	ev.type = Common::EVENT_KEYDOWN;
	ev.kbd = ks;
	action.push_back(ev);
	ev.type = Common::EVENT_KEYUP;
	action.push_back(ev);
	queueAction(action);
	return true;
}

bool AgentBridge::roomThingCenter(int obj, int &x, int &y) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	if (obj > 0 && obj < _vm->_numActors) {
		const Actor *a = _vm->_actors[obj];
		if (!a->isInCurrentRoom())
			return false;
		x = a->getRealPos().x - vs.xstart;
		y = (a->_top + a->_bottom) / 2 + vs.topline;
		if (a->_bottom <= a->_top)
			y = a->getRealPos().y - 20 + vs.topline;
		return true;
	}
	for (int i = 1; i < _vm->_numLocalObjects; i++) {
		const ObjectData &od = _vm->_objs[i];
		if (od.obj_nr == obj) {
			x = od.x_pos + od.width / 2 - vs.xstart;
			y = od.y_pos + od.height / 2 + vs.topline;
			return true;
		}
	}
	return false;
}

bool AgentBridge::inRoomView(int sx, int sy) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	return sx >= 0 && sx < _vm->_screenWidth && sy >= vs.topline && sy < vs.topline + vs.h;
}

bool AgentBridge::objectScreenCenter(int obj, int &x, int &y, Common::String &err) const {
	if (!roomThingCenter(obj, x, y)) {
		if (obj > 0 && obj < _vm->_numActors) {
			err = Common::String::format("actor %d is not in the current room", obj);
			return false;
		}
		// Not in the room: an inventory item, clicked where a verb shows its
		// picture (setVerbObject records the object in imgindex).
		for (int slot = 1; slot < _vm->_numVerbs; slot++) {
			const VerbSlot &v = _vm->_verbs[slot];
			if (v.type == kImageVerbType && v.imgindex == obj && v.curmode == 1 && !v.saveid) {
				x = (v.curRect.left + v.curRect.right) / 2;
				y = (v.curRect.top + v.curRect.bottom) / 2;
				return true;
			}
		}
		err = Common::String::format("object %d is not in the current room nor shown by a verb", obj);
		return false;
	}
	if (!inRoomView(x, y)) {
		err = Common::String::format("object %d is off screen at (%d,%d), scroll_x=%d; walk toward it first",
		                             obj, x, y, (int)_vm->_virtscr[kMainVirtScreen].xstart);
		return false;
	}
	return true;
}

} // End of namespace Scumm
