"""Unit tests for the doxygen-zensical attribute and directive filter."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FILTER = (
    REPO
    / "skills"
    / "documentation-skills"
    / "doxygen-zensical"
    / "templates"
    / "doxygen_preprocess.py"
)

_spec = importlib.util.spec_from_file_location("doxygen_preprocess", FILTER)
assert _spec and _spec.loader
module = importlib.util.module_from_spec(_spec)
sys.modules["doxygen_preprocess"] = module
_spec.loader.exec_module(module)


class FilterTestCase(unittest.TestCase):
    def filter(self, name: str, text: str) -> list[str]:
        out = module.filter_text(name, text)
        self.assertEqual(len(text.splitlines()), len(out.splitlines()))
        return out.splitlines()


class TestCFamily(FilterTestCase):
    def test_declspec_line_is_blanked(self) -> None:
        src = "/** Compute. */\n__declspec(dllexport)\nint compute(void);\n"
        lines = self.filter("api.h", src)
        self.assertEqual(lines[1], " " * len("__declspec(dllexport)"))
        self.assertEqual(lines[2], "int compute(void);")

    def test_export_symbol_line_is_blanked(self) -> None:
        src = "/** Export. */\nEXPORT_SYMBOL(compute);\nint compute(void);\n"
        lines = self.filter("api.hpp", src)
        self.assertEqual(lines[1].strip(), "")
        self.assertEqual(lines[2], "int compute(void);")

    def test_bracket_attribute_line_is_blanked(self) -> None:
        src = "/** Build. */\n[[nodiscard]]\nint build(void);\n"
        lines = self.filter("api.hpp", src)
        self.assertEqual(lines[1].strip(), "")

    def test_shared_line_macro_is_untouched(self) -> None:
        src = "/** Build. */\nMYLIB_API int build(void);\n"
        self.assertEqual(self.filter("api.hpp", src)[1], "MYLIB_API int build(void);")

    def test_unrecognised_line_is_untouched(self) -> None:
        src = "/** Brief. */\nmystery_token\nint f(void);\n"
        self.assertEqual(self.filter("api.h", src)[1], "mystery_token")

    def test_directive_inside_code_is_untouched(self) -> None:
        src = "int a;\n__declspec(dllexport)\nint b;\n"
        self.assertEqual(self.filter("api.h", src)[1], "__declspec(dllexport)")

    def test_unknown_extension_passes_through(self) -> None:
        src = "/** Brief. */\n__declspec(dllexport)\nint f(void);\n"
        self.assertEqual(module.filter_text("notes.txt", src), src)

    def test_second_pass_is_identical(self) -> None:
        src = "/** Brief. */\n__declspec(dllexport)\nint f(void);\n"
        once = module.filter_text("api.hpp", src)
        self.assertEqual(module.filter_text("api.hpp", once), once)


if __name__ == "__main__":
    unittest.main()