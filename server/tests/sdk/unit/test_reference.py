# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.sdk.reference: what `maniac sdk` prints, and that it is complete: a
game's code relies on it, never on the source."""

import inspect
import re
import unittest

from maniac.sdk import reference


def _params(obj) -> list[str]:
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return []
    return [n for n, p in sig.parameters.items() if n not in ("self", "cls") and not n.startswith("_")
            and p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]


class CompleteTest(unittest.TestCase):
    def test_every_block_and_method_says_what_it_takes(self):
        wrong = []
        for short in reference.MODULES:
            module = reference._module(short)
            self.assertTrue(inspect.getdoc(module), f"{short} has no docstring")
            for name, obj in reference.blocks(module).items():
                members = [(name, obj)]
                if inspect.isclass(obj):
                    members += [(f"{name}.{m}", v.__func__ if isinstance(v, (classmethod, staticmethod)) else v)
                                for m, v in vars(obj).items() if not m.startswith("_")
                                and (inspect.isfunction(v) or isinstance(v, (classmethod, staticmethod)))]
                for label, member in members:
                    doc = inspect.getdoc(member) or ""
                    if not doc:
                        wrong.append(f"{short}.{label}: no docstring")
                        continue
                    missing = [p for p in _params(member) if not re.search(rf"\b{p}\b", doc)]
                    if missing:
                        wrong.append(f"{short}.{label}: its docstring doesn't name {', '.join(missing)}")
        self.assertEqual(wrong, [], "\n" + "\n".join(wrong))


class PrintTest(unittest.TestCase):
    def test_the_index_lists_every_module_and_header(self):
        text = reference.index()
        for short, full in reference.MODULES.items():
            self.assertIn(f"{short}  ({full})", text)
        for header in reference.HEADERS:
            self.assertIn(f"- {header}: ", text)

    def test_a_module_a_block_and_a_header_in_full(self):
        self.assertIn("make_charset_from_sheet(path", reference.describe("charset"))
        self.assertTrue(reference.describe("default.VerbGrid").startswith("VerbGrid(verbs"))
        self.assertTrue(reference.describe("make_charset_from_sheet").startswith("make_charset_from_sheet("))
        self.assertIn("room Ui {", reference.describe("maniac.sch"))
        self.assertIn(".layout(self, has_items", reference.describe("VerbGrid"))
        self.assertIn("Windows-1252", reference.describe("text"))

    def test_an_unknown_name_suggests_the_closest(self):
        with self.assertRaisesRegex(reference.NotInReference, "did you mean VerbGrid"):
            reference.describe("vrbgrid")
        with self.assertRaisesRegex(reference.NotInReference, "^nothing called 'zzz'"):
            reference.describe("zzz")


if __name__ == "__main__":
    unittest.main()
