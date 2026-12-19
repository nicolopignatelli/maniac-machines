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

// Screenshots, written as PNG without any library.

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <errno.h>
#include <stdio.h>
#include <string.h>

#include "common/system.h"
#include "graphics/cursorman.h"
#include "graphics/paletteman.h"
#include "graphics/surface.h"

#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/scumm.h"

namespace Scumm {

// ---------------------------------------------------------------------------
// Minimal PNG writer (RGB, stored deflate blocks, no external libraries)

static uint32 crcTable[256];
static bool crcTableReady = false;

static uint32 crc32Update(uint32 crc, const byte *buf, size_t len) {
	if (!crcTableReady) {
		for (uint32 n = 0; n < 256; n++) {
			uint32 c = n;
			for (int k = 0; k < 8; k++)
				c = (c & 1) ? (0xEDB88320U ^ (c >> 1)) : (c >> 1);
			crcTable[n] = c;
		}
		crcTableReady = true;
	}
	crc ^= 0xFFFFFFFFU;
	for (size_t i = 0; i < len; i++)
		crc = crcTable[(crc ^ buf[i]) & 0xFF] ^ (crc >> 8);
	return crc ^ 0xFFFFFFFFU;
}

static void putBE32(Common::Array<byte> &v, uint32 x) {
	v.push_back((x >> 24) & 0xFF);
	v.push_back((x >> 16) & 0xFF);
	v.push_back((x >> 8) & 0xFF);
	v.push_back(x & 0xFF);
}

static void writeChunk(FILE *f, const char *type, const Common::Array<byte> &data) {
	Common::Array<byte> head;
	putBE32(head, data.size());
	fwrite(head.data(), 1, 4, f);
	Common::Array<byte> body;
	for (int i = 0; i < 4; i++)
		body.push_back((byte)type[i]);
	for (uint i = 0; i < data.size(); i++)
		body.push_back(data[i]);
	fwrite(body.data(), 1, body.size(), f);
	Common::Array<byte> crc;
	putBE32(crc, crc32Update(0, body.data(), body.size()));
	fwrite(crc.data(), 1, 4, f);
}

static bool writeRgbPng(const char *path, int w, int h, const Common::Array<byte> &rgb) {
	FILE *f = fopen(path, "wb");
	if (!f)
		return false;
	static const byte sig[8] = { 0x89, 'P', 'N', 'G', '\r', '\n', 0x1A, '\n' };
	fwrite(sig, 1, 8, f);

	Common::Array<byte> ihdr;
	putBE32(ihdr, w);
	putBE32(ihdr, h);
	ihdr.push_back(8);  // bit depth
	ihdr.push_back(2);  // color type: RGB
	ihdr.push_back(0);
	ihdr.push_back(0);
	ihdr.push_back(0);
	writeChunk(f, "IHDR", ihdr);

	// Raw scanlines, each prefixed by filter type 0.
	Common::Array<byte> raw;
	raw.reserve((w * 3 + 1) * h);
	for (int y = 0; y < h; y++) {
		raw.push_back(0);
		for (int x = 0; x < w * 3; x++)
			raw.push_back(rgb[y * w * 3 + x]);
	}

	// zlib stream made of stored (uncompressed) deflate blocks.
	Common::Array<byte> z;
	z.push_back(0x78);
	z.push_back(0x01);
	uint32 a = 1, b = 0;
	size_t pos = 0;
	do {
		size_t n = MIN<size_t>(65535, raw.size() - pos);
		bool last = (pos + n == raw.size());
		z.push_back(last ? 1 : 0);
		z.push_back(n & 0xFF);
		z.push_back((n >> 8) & 0xFF);
		z.push_back(~n & 0xFF);
		z.push_back((~n >> 8) & 0xFF);
		for (size_t i = 0; i < n; i++) {
			byte c = raw[pos + i];
			z.push_back(c);
			a = (a + c) % 65521;
			b = (b + a) % 65521;
		}
		pos += n;
	} while (pos < raw.size());
	putBE32(z, (b << 16) | a);
	writeChunk(f, "IDAT", z);
	writeChunk(f, "IEND", Common::Array<byte>());
	bool ok = !ferror(f);
	fclose(f);
	return ok;
}

bool AgentBridge::screenshot(const Common::String &path, Common::String &err, bool withCursor) {
	Graphics::Surface *s = g_system->lockScreen();
	if (!s) {
		err = "lockScreen failed";
		return false;
	}
	int w = s->w, h = s->h;
	Common::Array<byte> rgb;
	rgb.resize(w * h * 3);
	byte pal[256 * 3];
	if (s->format.bytesPerPixel == 1)
		g_system->getPaletteManager()->grabPalette(pal, 0, 256);
	for (int y = 0; y < h; y++) {
		for (int x = 0; x < w; x++) {
			byte r, g, b;
			if (s->format.bytesPerPixel == 1) {
				byte c = *(const byte *)s->getBasePtr(x, y);
				r = pal[c * 3];
				g = pal[c * 3 + 1];
				b = pal[c * 3 + 2];
			} else {
				uint32 px = s->getPixel(x, y);
				s->format.colorToRGB(px, r, g, b);
			}
			byte *d = &rgb[(y * w + x) * 3];
			d[0] = r;
			d[1] = g;
			d[2] = b;
		}
	}
	// The pointer, as the engine gives it to the cursor manager (updateCursor):
	// its picture at the mouse less its hotspot, 255 transparent, in the
	// game's palette.
	if (withCursor && CursorMan.isVisible() && s->format.bytesPerPixel == 1 && _vm->_game.heversion == 0) {
		const int left = _vm->_mouse.x - _vm->_cursor.hotspotX, top = _vm->_mouse.y - _vm->_cursor.hotspotY;
		for (int cy = 0; cy < _vm->_cursor.height; cy++) {
			for (int cx = 0; cx < _vm->_cursor.width; cx++) {
				const byte c = _vm->_grabbedCursor[cy * _vm->_cursor.width + cx];
				const int x = left + cx, y = top + cy;
				if (c == 255 || x < 0 || y < 0 || x >= w || y >= h)
					continue;
				byte *d = &rgb[(y * w + x) * 3];
				d[0] = pal[c * 3];
				d[1] = pal[c * 3 + 1];
				d[2] = pal[c * 3 + 2];
			}
		}
	}
	g_system->unlockScreen();
	if (!writeRgbPng(path.c_str(), w, h, rgb)) {
		err = Common::String::format("cannot write %s: %s", path.c_str(), strerror(errno));
		return false;
	}
	return true;
}

} // End of namespace Scumm
