"""Тесты синтаксиса, вычисления констант и XML."""

import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from converter import ConfigError, convert, parse_config


class ParserTests(unittest.TestCase):
    """Проверка всех конструкций и ошибок языка."""

    def test_numbers_and_strings(self):
        self.assertEqual(parse_config("0"), 0)
        self.assertEqual(parse_config("12345"), 12345)
        self.assertEqual(parse_config('"Привет \\"мир\\""'), 'Привет "мир"')
        self.assertEqual(parse_config('"строка\\nвторая"'), "строка\nвторая")

    def test_comment_and_nested_values(self):
        text = '''
            =begin несколько
            строк комментария =cut
            { A: (list 1 "текст" { _B2: (list 2 3); }); }
        '''
        expected = {"A": [1, "текст", {"_B2": [2, 3]}]}
        self.assertEqual(parse_config(text), expected)

    def test_empty_containers(self):
        self.assertEqual(parse_config("(list)"), [])
        self.assertEqual(parse_config("{}"), {})

    def test_constants_and_references(self):
        text = '''
            global _BASE = 5
            global _DATA = { Number: .[_BASE].; }
            (list .[_BASE]. .[_DATA]. .[_DATA].)
        '''
        self.assertEqual(parse_config(text), [5, {"Number": 5}, {"Number": 5}])

    def test_syntax_errors(self):
        invalid = [
            "", "-1", "1.5", "lower", "{ A: 1 }", "{ a: 1; }",
            "(list 1, 2)", '"нет конца', "=begin нет конца", "1 2",
            "global _A = 1", ".[A]", "{ A: 1; A: ; }",
        ]
        for text in invalid:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ConfigError, "Синтаксическая"):
                    parse_config(text)

    def test_unknown_and_repeated_names(self):
        invalid = [
            (".[_A].", "Неизвестная константа"),
            ("global _A = .[_A]. 0", "Неизвестная константа"),
            ("global _A = 1 global _A = 2 0", "Повторное объявление"),
            ("{ A: 1; A: 2; }", "Повторное поле"),
        ]
        for text, message in invalid:
            with self.subTest(text=text):
                with self.assertRaisesRegex(ConfigError, message):
                    parse_config(text)

    def test_invalid_string(self):
        for text in ['"\\q"', '"\\u0000"']:
            with self.subTest(text=text):
                with self.assertRaises(ConfigError):
                    parse_config(text)

    def test_xml_structure_and_escaping(self):
        xml = convert('{ Name: "A & <B>"; Data: (list 12 {}); }')
        root = ET.fromstring(xml)
        self.assertEqual(root.tag, "config")
        self.assertEqual(root.find("dictionary/entry").get("name"), "Name")
        self.assertEqual(root.find("dictionary/entry/string").text, "A & <B>")
        array = root.findall("dictionary/entry")[1].find("array")
        tags = [child.tag for child in array]
        self.assertEqual(tags, ["number", "dictionary"])
        self.assertEqual(array[0].text, "12")

    def test_xml_preserves_carriage_return(self):
        root = ET.fromstring(convert('"первая\\rвторая"'))
        self.assertEqual(root.find("string").text, "первая\rвторая")

    def test_xml_preserves_empty_string(self):
        root = ET.fromstring(convert('""'))
        self.assertIsNotNone(root.find("string"))
        self.assertEqual(root.find("string").text or "", "")


if __name__ == "__main__":
    unittest.main()
