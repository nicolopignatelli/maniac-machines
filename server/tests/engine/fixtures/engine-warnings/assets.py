# SPDX-License-Identifier: GPL-3.0-or-later
"""The engine-warnings fixture needs an empty room and a charset."""

import sys
from pathlib import Path

from PIL import Image

from maniac.engine.build.interface import write_header
from maniac.engine.resources.assets import Palette, make_charset, save_bmp

OUT = Path(sys.argv[1])
save_bmp(Image.new("P", (320, 200), 0), OUT / "empty.bmp", Palette())
make_charset(OUT / "text.char", "press-start-2p", 8)
write_header(OUT)  # the interface with its defaults: no buttons, the whole screen for the room
