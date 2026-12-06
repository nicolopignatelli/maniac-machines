# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.assets walkboxes: write_boxes files for ScummC rooms, layout_floor."""

import glob
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from maniac.assets import Box, Prop, box_matrix, layout_floor, write_boxes
from maniac.toolchain import ROOT
from scumm_formats import read_box_file


class WalkboxFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, boxes):
        return read_box_file(write_boxes(self.dir / "t.box", boxes))

    def test_matches_scummc_reference_file(self):
        # road.box ships with ScummC's sources and was saved by ScummC's own
        # box editor: rebuilding it from its boxes must give the same data.
        refs = glob.glob(str(ROOT / "build/src/scummc-*/examples/road/road.box"))
        if not refs:
            self.skipTest("ScummC sources not unpacked (run tools/bootstrap)")
        ref = read_box_file(refs[0])
        boxes = [Box(points, name, mask, flags, scale) for name, points, mask, flags, scale in ref.boxes]
        slots = [struct.unpack_from("<4H", ref.scal, 8 + 8 * i) for i in range(4)]
        ours = read_box_file(write_boxes(self.dir / "road.box", boxes, scale_slots=slots))
        self.assertEqual(ours.boxd, ref.boxd)
        self.assertEqual(len(ours.matrix), len(ref.matrix))
        # Row 0 is the engine's dummy box, which nothing routes through. The
        # editor's run-length encoder compares against row 0 instead of the
        # current row, so it writes one wrong entry there; skip that row.
        self.assertEqual(ours.matrix[1:], ref.matrix[1:])
        self.assertEqual(ours.scal, ref.scal)

    def test_rects_sharing_an_edge_connect(self):
        m = box_matrix([Box.rect(0, 100, 50, 150), Box.rect(50, 120, 100, 140)])
        self.assertEqual(m[1][2], 2)
        self.assertEqual(m[2][1], 1)

    def test_separate_rects_do_not_connect(self):
        m = box_matrix([Box.rect(0, 100, 50, 150), Box.rect(60, 100, 100, 150)])
        self.assertEqual(m[1][2], 255)

    def test_route_goes_through_the_middle_box(self):
        m = box_matrix([Box.rect(0, 0, 10, 10), Box.rect(10, 0, 20, 10), Box.rect(20, 0, 30, 10)])
        self.assertEqual(m[1][3], 2)
        self.assertEqual(m[3][1], 2)

    def test_invisible_boxes_do_not_connect(self):
        m = box_matrix([Box.rect(0, 0, 10, 10), Box.rect(10, 0, 20, 10, flags=0x80)])
        self.assertEqual(m[1][2], 255)

    def test_corners_are_stored_clockwise_from_the_top_left(self):
        expected = [(0, 0), (50, 0), (50, 20), (0, 20)]
        for given in ([(50, 20), (50, 0), (0, 0), (0, 20)],   # counter-clockwise
                      [(50, 20), (0, 20), (0, 0), (50, 0)]):  # clockwise, other start
            with self.subTest(given=given):
                f = self.write([Box(given, name="b")])
                self.assertEqual(f.boxes[0][1], expected)
                self.assertEqual(f.boxes[0][0], "b")

    def test_box_needs_four_points(self):
        with self.assertRaises(ValueError):
            write_boxes(self.dir / "bad.box", [Box([(0, 0), (1, 0), (1, 1)])])



def prop(x1, y1, x2, y2, height=20, size=(64, 48)):
    """A post standing on footprint (x1, y1, x2, y2), drawn `height` px tall."""
    mask = Image.new("P", size, 0)
    ImageDraw.Draw(mask).rectangle([x1, y1 - height, x2, y2], fill=3)
    return Prop((x1, y1, x2, y2), mask)


def boxes_at(boxes, x, y):
    """The boxes containing the point (all of layout_floor's boxes are rectangles)."""
    out = []
    for b in boxes:
        xs, ys = [p[0] for p in b.points], [p[1] for p in b.points]
        if min(xs) <= x <= max(xs) and min(ys) <= y <= max(ys):
            out.append(b)
    return out


def masks_at(floor, x, y):
    return {b.mask for b in boxes_at(floor.boxes, x, y)}


class LayoutFloorTest(unittest.TestCase):
    AREA = (0, 20, 63, 47)

    def test_without_props_the_floor_is_one_box(self):
        floor = layout_floor(self.AREA, [])
        self.assertEqual([b.points for b in floor.boxes], [Box.rect(0, 20, 63, 47).points])
        self.assertEqual(floor.zplanes, [])

    def test_one_prop(self):
        post = prop(30, 30, 33, 34)
        floor = layout_floor(self.AREA, [post])
        self.assertEqual(len(floor.boxes), 4)  # behind, left of, right of, in front of it
        self.assertEqual(masks_at(floor, 31, 25), {1})  # further back: hidden by plane 1
        self.assertEqual(masks_at(floor, 10, 32), {1})  # beside the base
        self.assertEqual(masks_at(floor, 31, 40), {0})  # in front
        self.assertEqual(boxes_at(floor.boxes, 31, 32), [])  # nobody stands on the base
        # Every box is reachable from every other, around the base.
        self.assertNotIn(255, [hop for row in box_matrix(floor.boxes)[1:] for hop in row[1:]])
        self.assertEqual(len(floor.zplanes), 1)
        self.assertEqual(floor.zplanes[0].getpixel((31, 15)), 255)  # the post
        self.assertEqual(floor.zplanes[0].getpixel((10, 15)), 0)

    def test_planes_are_nested_by_depth(self):
        near, far = prop(10, 38, 13, 42), prop(40, 26, 43, 30)
        floor = layout_floor(self.AREA, [far, near])
        self.assertEqual(masks_at(floor, 50, 45), {0})  # in front of both
        self.assertEqual(masks_at(floor, 50, 34), {1})  # behind the near post only
        self.assertEqual(masks_at(floor, 50, 22), {2})  # behind both
        plane1, plane2 = floor.zplanes
        self.assertEqual((plane1.getpixel((11, 30)), plane1.getpixel((41, 20))), (255, 0))
        self.assertEqual((plane2.getpixel((11, 30)), plane2.getpixel((41, 20))), (255, 255))

    def test_props_at_the_same_depth_share_a_plane(self):
        floor = layout_floor(self.AREA, [prop(10, 30, 13, 34), prop(40, 31, 43, 34)])
        self.assertEqual(len(floor.zplanes), 1)
        self.assertEqual(boxes_at(floor.boxes, 41, 33), [])

    def test_footprints_must_lie_on_the_floor(self):
        with self.assertRaisesRegex(ValueError, "not inside the floor"):
            layout_floor(self.AREA, [prop(30, 10, 33, 25)])

    def test_at_most_seven_planes(self):
        posts = [prop(2 + 8 * i, 21 + 3 * i, 4 + 8 * i, 22 + 3 * i) for i in range(8)]
        with self.assertRaisesRegex(ValueError, "supports 7"):
            layout_floor(self.AREA, posts)


if __name__ == "__main__":
    unittest.main()
