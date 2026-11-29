"""Проверка командной строки и готовых примеров."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "src" / "main.py"


def run_cli(*args):
    """Запустить программу в отдельном процессе."""
    return subprocess.run(
        [sys.executable, str(MAIN), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=ROOT,
        check=False,
    )


class CliTests(unittest.TestCase):
    """Проверка файлового ввода, вывода и ошибок."""

    def test_examples(self):
        for name in ("server.conf", "library.conf", "course.conf"):
            with self.subTest(name=name):
                result = run_cli("--input", ROOT / "examples" / name)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(ET.fromstring(result.stdout).tag, "config")

    def test_short_option_and_xml_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.conf"
            path.write_text('global _N = 7 { A: .[_N].; }', encoding="utf-8")
            result = run_cli("-i", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        root = ET.fromstring(result.stdout)
        self.assertEqual(root.find("dictionary/entry/number").text, "7")

    def test_error_has_no_xml_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.conf"
            path.write_text("{ A: 1 }", encoding="utf-8")
            result = run_cli("-i", path)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Синтаксическая ошибка", result.stderr)
        self.assertIn("строка", result.stderr)

    def test_missing_file_and_argument(self):
        missing = run_cli("-i", ROOT / "нет-такого-файла.conf")
        self.assertNotEqual(missing.returncode, 0)
        self.assertEqual(missing.stdout, "")
        self.assertIn("Ошибка", missing.stderr)
        no_argument = run_cli()
        self.assertNotEqual(no_argument.returncode, 0)
        self.assertEqual(no_argument.stdout, "")

    def test_semantic_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.conf"
            path.write_text(".[_UNKNOWN].", encoding="utf-8")
            result = run_cli("-i", path)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Неизвестная константа", result.stderr)


if __name__ == "__main__":
    unittest.main()
