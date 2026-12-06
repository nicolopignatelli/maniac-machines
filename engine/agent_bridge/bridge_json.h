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

/* JSON for the bridge's replies and events. */

#ifndef SCUMM_AGENT_BRIDGE_JSON_H
#define SCUMM_AGENT_BRIDGE_JSON_H

#include "common/array.h"
#include "common/str.h"

namespace Scumm {

/**
 * Builds JSON text: strings and keys are escaped and commas placed for you.
 *
 *     JsonWriter w;
 *     w.beginObject().field("x", 3).key("rgb").beginArray().value(1).endArray().endObject();
 */
class JsonWriter {
public:
	JsonWriter &beginObject() { open('{'); return *this; }
	JsonWriter &endObject() { return close('}'); }
	JsonWriter &beginArray() { open('['); return *this; }
	JsonWriter &endArray() { return close(']'); }

	JsonWriter &key(const char *k) {
		beforeValue();
		_out += '"';
		_out += escape(k);
		_out += "\":";
		_afterKey = true;
		return *this;
	}
	JsonWriter &value(int v) { beforeValue(); _out += Common::String::format("%d", v); return *this; }
	JsonWriter &value(uint v) { beforeValue(); _out += Common::String::format("%u", v); return *this; }
	JsonWriter &value(bool v) { beforeValue(); _out += v ? "true" : "false"; return *this; }
	JsonWriter &value(const char *v) { return value(Common::String(v)); }
	JsonWriter &value(const Common::String &v) {
		beforeValue();
		_out += '"';
		_out += escape(v);
		_out += '"';
		return *this;
	}
	JsonWriter &null() { beforeValue(); _out += "null"; return *this; }
	/** JSON built elsewhere (another writer's text), inserted as one value. */
	JsonWriter &raw(const Common::String &json) { beforeValue(); _out += json; return *this; }

	template<typename T>
	JsonWriter &field(const char *k, const T &v) { key(k); return value(v); }
	JsonWriter &field(const char *k, const char *v) { key(k); return value(v); }

	const Common::String &str() const { return _out; }

	static Common::String escape(const Common::String &s) {
		Common::String out;
		for (uint i = 0; i < s.size(); i++) {
			const byte c = (byte)s[i];
			switch (c) {
			case '"':  out += "\\\""; break;
			case '\\': out += "\\\\"; break;
			case '\n': out += "\\n"; break;
			case '\r': out += "\\r"; break;
			case '\t': out += "\\t"; break;
			default:
				if (c < 0x20 || c >= 0x7F)
					out += Common::String::format("\\u%04x", c);
				else
					out += (char)c;
			}
		}
		return out;
	}

private:
	void beforeValue() {
		if (_afterKey) {
			_afterKey = false;
			return;
		}
		if (!_first.empty()) {
			if (!_first.back())
				_out += ',';
			_first.back() = false;
		}
	}
	void open(char c) {
		beforeValue();
		_out += c;
		_first.push_back(true);
	}
	JsonWriter &close(char c) {
		_out += c;
		_first.pop_back();
		return *this;
	}

	Common::String _out;
	Common::Array<bool> _first; ///< per open object/array: nothing written in it yet
	bool _afterKey = false;
};

} // End of namespace Scumm

#endif
