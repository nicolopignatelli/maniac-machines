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

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <stdlib.h>

#include "scumm/agent_bridge/bridge_util.h"

namespace Scumm {

Common::Array<Common::String> tokenize(const Common::String &line) {
	Common::Array<Common::String> toks;
	Common::String cur;
	bool quoted = false;
	for (uint i = 0; i < line.size(); i++) {
		char c = line[i];
		if (c == '"') {
			quoted = !quoted;
		} else if (!quoted && (c == ' ' || c == '\t')) {
			if (!cur.empty()) {
				toks.push_back(cur);
				cur.clear();
			}
		} else {
			cur += c;
		}
	}
	if (!cur.empty())
		toks.push_back(cur);
	return toks;
}

bool parseInt(const Common::String &s, int &out) {
	if (s.empty())
		return false;
	char *end = nullptr;
	long v = strtol(s.c_str(), &end, 0);
	if (!end || *end)
		return false;
	out = (int)v;
	return true;
}

int scummTextVoice(const byte *msg) {
	if (!msg)
		return -1;
	while (*msg) {
		const byte c = *msg++;
		if (c != 0xFF && c != 0xFE)
			continue;
		const byte code = *msg++;
		switch (code) {
		case 0:
			return -1;
		case 10: // as ScummEngine::handleNextCharsetCode reads it
			return msg[0] | (msg[1] << 8) | (msg[4] << 16) | (msg[5] << 24);
		case 4: case 5: case 6: case 7: case 9: case 12: case 13: case 14:
			msg += 2;
			break;
		default:
			break;
		}
	}
	return -1;
}

Common::String scummTextToPlain(const byte *msg) {
	Common::String out;
	if (!msg)
		return out;
	while (*msg) {
		byte c = *msg++;
		if (c == 0xFF || c == 0xFE) {
			byte code = *msg;
			if (!code)
				break;
			msg++;
			switch (code) {
			case 1: // newline
				out += ' ';
				break;
			case 4: case 5: case 6: case 7: // %i %v %n %s: unexpanded, 16-bit argument
			case 9: case 12: case 13: case 14: // 16-bit argument
				for (int i = 0; i < 2 && *msg; i++) msg++;
				break;
			case 10: // a voice: 14 bytes of arguments, zeros among them
				msg += 14;
				break;
			default:
				break;
			}
			continue;
		}
		// Every character the engine draws (the game's code page), not '@':
		// a v6 game never draws it (ScummEngine::convertMessageToString).
		if (c >= 0x20 && c != 0x7F && c != '@')
			out += (char)c;
	}
	return out;
}

} // End of namespace Scumm
