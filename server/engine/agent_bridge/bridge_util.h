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

/* Small helpers shared by the bridge's files. */

#ifndef SCUMM_AGENT_BRIDGE_UTIL_H
#define SCUMM_AGENT_BRIDGE_UTIL_H

#include "common/array.h"
#include "common/str.h"

namespace Scumm {

/** Split a command line at blanks; "double quotes" group words. */
Common::Array<Common::String> tokenize(const Common::String &line);
/** A decimal (or 0x hex) integer, the whole string. */
bool parseInt(const Common::String &s, int &out);
/** A SCUMM message (with 0xFF/0xFE escape codes) as plain text: the bytes it draws. */
Common::String scummTextToPlain(const byte *msg);
/** The voice a SCUMM text plays (its offset in the SOU file), or -1. */
int scummTextVoice(const byte *msg);

} // End of namespace Scumm

#endif
