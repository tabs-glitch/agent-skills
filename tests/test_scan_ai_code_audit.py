from __future__ import annotations

import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


SCANNER_PATH = Path(__file__).parents[1] / "skills" / "ai-code-audit" / "scripts" / "scan_ai_code_audit.py"
SPEC = importlib.util.spec_from_file_location("scan_ai_code_audit", SCANNER_PATH)
assert SPEC and SPEC.loader
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


class ScannerSignalTests(unittest.TestCase):
    def test_tsx_tests_are_classified_as_tests(self) -> None:
        self.assertTrue(SCANNER.is_test_file(Path("src/page.test.tsx")))
        self.assertTrue(SCANNER.is_test_file(Path("src/page.spec.jsx")))

    def test_regex_exec_is_not_shell_execution(self) -> None:
        pattern = SCANNER.DANGEROUS_PATTERNS["exec"]
        self.assertIsNone(pattern.search("while ((match = pattern.exec(html))) {}"))
        self.assertIsNone(pattern.search("/^Bearer\\s+(.+)$/i.exec(header.trim())"))
        self.assertIsNone(pattern.search("timestampPattern.exec(trimmed)"))
        self.assertIsNotNone(pattern.search("exec(command, callback)"))
        self.assertIsNotNone(pattern.search("child_process.exec(command)"))
        self.assertIsNotNone(pattern.search("childProcess.execSync(command)"))

    def test_large_tests_do_not_hide_production_monoliths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "service.ts").write_text("const value = 1;\n" * 701, encoding="utf-8")
            (root / "service.test.ts").write_text("test('x', () => {});\n" * 900, encoding="utf-8")
            output = io.StringIO()
            with patch.object(sys, "argv", ["scan_ai_code_audit.py", str(root)]):
                with redirect_stdout(output):
                    self.assertEqual(SCANNER.main(), 0)

        rendered = output.getvalue()
        monolith_section = rendered.split("## Production Size Signals", 1)[1].split("## Large Test Files", 1)[0]
        test_section = rendered.split("## Large Test Files", 1)[1].split("## Suggested Repair Plan", 1)[0]
        self.assertIn("service.ts", monolith_section)
        self.assertNotIn("service.test.ts", monolith_section)
        self.assertIn("service.test.ts", test_section)

    def test_cleanup_then_reraise_is_not_swallowing(self) -> None:
        result = SCANNER.analyze_python_ast(
            """
try:
    write_data()
except Exception:
    cleanup()
    raise
"""
        )
        self.assertEqual(result["broad_exception_handlers"], [])

    def test_broad_default_return_remains_a_lead(self) -> None:
        result = SCANNER.analyze_python_ast(
            """
def load():
    try:
        return read_data()
    except Exception:
        return {}
"""
        )
        self.assertEqual(len(result["broad_exception_handlers"]), 1)


if __name__ == "__main__":
    unittest.main()
