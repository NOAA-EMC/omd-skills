"""Unit tests for the doxygen-zensical attribute and directive filter."""

from __future__ import annotations

import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

    def test_bracket_attributes_sharing_a_declaration_are_byte_identical(self) -> None:
        src = "/** Compute. */\n[[nodiscard]] int compute() [[gnu::noinline]]\n{\n"
        self.assertEqual(module.filter_text("api.hpp", src), src)

    def test_bracket_attribute_sharing_a_declaration_closes_the_window(self) -> None:
        src = (
            "/** Compute. */\n"
            "[[nodiscard]] int compute() [[gnu::noinline]]\n"
            "__declspec(dllexport)\n"
        )
        lines = self.filter("api.hpp", src)
        self.assertEqual(lines[1], "[[nodiscard]] int compute() [[gnu::noinline]]")
        self.assertEqual(lines[2], "__declspec(dllexport)")

    def test_bracket_attribute_with_bracket_in_string_is_blanked(self) -> None:
        src = '/** Legacy. */\n[[deprecated("use X[0]")]]\nint f(void);\n'
        lines = self.filter("api.hpp", src)
        self.assertEqual(lines[1], " " * len('[[deprecated("use X[0]")]]'))
        self.assertEqual(lines[2], "int f(void);")

    def test_bracket_attribute_with_brackets_in_string_is_blanked(self) -> None:
        src = '/** Legacy. */\n[[deprecated("a]]b")]]\nint f(void);\n'
        lines = self.filter("api.hpp", src)
        self.assertEqual(lines[1], " " * len('[[deprecated("a]]b")]]'))
        self.assertEqual(lines[2], "int f(void);")

    def test_shared_line_macro_is_untouched(self) -> None:
        src = "/** Build. */\nMYLIB_API int build(void);\n"
        self.assertEqual(self.filter("api.hpp", src)[1], "MYLIB_API int build(void);")

    def test_parenthesised_shared_line_macro_is_byte_identical(self) -> None:
        src = "/** C. */\nMYLIB_API(int) compute(void);\n"
        self.assertEqual(module.filter_text("api.h", src), src)

    def test_parenthesised_shared_line_macro_closes_window(self) -> None:
        src = "/** C. */\nMYLIB_API(int) compute(void);\n__declspec(dllexport)\n"
        lines = self.filter("api.h", src)
        self.assertEqual(lines[1], "MYLIB_API(int) compute(void);")
        self.assertEqual(lines[2], "__declspec(dllexport)")

    def test_parenthesised_attribute_shared_line_declspec_is_byte_identical(self) -> None:
        src = "/** Compute. */\n__declspec(dllexport) int compute(void)\n{\n"
        self.assertEqual(module.filter_text("api.h", src), src)

    def test_parenthesised_attribute_shared_line_attribute_is_byte_identical(self) -> None:
        src = "/** Die. */\n__attribute__((noreturn)) void die(void)\n{\n"
        self.assertEqual(module.filter_text("api.h", src), src)

    def test_multiline_doc_block_then_attribute_is_blanked(self) -> None:
        src = "/**\n * Build.\n */\n__declspec(dllexport)\nint build(void);\n"
        lines = self.filter("api.h", src)
        self.assertEqual(lines[3], " " * len("__declspec(dllexport)"))
        self.assertEqual(lines[4], "int build(void);")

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


class TestMain(unittest.TestCase):
    def run_main(self, src: bytes, name: str) -> bytes:
        fake_stdout = mock.Mock()
        fake_stdout.buffer = io.BytesIO()
        with tempfile.TemporaryDirectory(dir=REPO / "tests") as tmp:
            path = Path(tmp) / name
            path.write_bytes(src)
            with mock.patch.object(sys, "stdout", fake_stdout):
                self.assertEqual(module.main(["doxygen_preprocess.py", str(path)]), 0)
        return fake_stdout.buffer.getvalue()

    def test_crlf_bytes_are_preserved(self) -> None:
        src = b"/** Compute. */\r\n__declspec(dllexport)\r\nint compute(void);\r\n"
        out = self.run_main(src, "api.h")
        blanked = b" " * len(b"__declspec(dllexport)") + b"\r\n"
        self.assertEqual(out, b"/** Compute. */\r\n" + blanked + b"int compute(void);\r\n")
        self.assertNotEqual(out, src)


class TestFortran(FilterTestCase):
    def test_acc_directive_is_blanked(self) -> None:
        src = "!> Advance.\n!$acc kernels\nsubroutine advance(s)\nend subroutine advance\n"
        lines = self.filter("advance.F90", src)
        self.assertEqual(lines[1].strip(), "")
        self.assertEqual(lines[2], "subroutine advance(s)")

    def test_dir_directive_is_blanked(self) -> None:
        src = "!> Brief.\n!DIR$ ATTRIBUTES FORCEINLINE :: s\nsubroutine s\nend subroutine s\n"
        self.assertEqual(self.filter("s.F90", src)[1].strip(), "")

    def test_directive_without_doc_comment_is_untouched(self) -> None:
        src = "subroutine s\n!$acc kernels\nend subroutine s\n"
        self.assertEqual(module.filter_text("s.f90", src), src)

    def test_fortran_second_pass_is_identical(self) -> None:
        src = "!> Brief.\n!$acc kernels\nsubroutine s\nend subroutine s\n"
        once = module.filter_text("s.F90", src)
        self.assertEqual(module.filter_text("s.F90", once), once)


@unittest.skipUnless(shutil.which("doxygen"), "doxygen not installed")
class TestDoxygenEndToEnd(unittest.TestCase):
    def test_comment_reaches_declaration_not_attribute(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "api.hpp").write_text(
                "/** Compute. */\n__declspec(dllexport)\nint compute(void);\n"
            )
            (root / "Doxyfile").write_text(
                "PROJECT_NAME = t\n"
                "INPUT = api.hpp\n"
                "GENERATE_HTML = NO\n"
                "GENERATE_LATEX = NO\n"
                "GENERATE_XML = YES\n"
                f'INPUT_FILTER = "python3 {FILTER}"\n'
                "QUIET = YES\n"
            )
            subprocess.run(
                ["doxygen", "Doxyfile"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            xml = (root / "xml" / "api_8hpp.xml").read_text()
            self.assertIn("<name>compute</name>", xml)
            self.assertNotIn("<name>__declspec</name>", xml)
            body = xml.split("<name>compute</name>", 1)[1]
            self.assertIn("Compute.", body)


if __name__ == "__main__":
    unittest.main()