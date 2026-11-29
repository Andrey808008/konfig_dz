"""Разбор учебного языка и преобразование результата в XML."""

import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

from lark import Lark, UnexpectedInput


GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr")
INVALID_XML = re.compile(
    r"[^\u0009\u000a\u000d\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]"
)


class ConfigError(ValueError):
    """Ошибка входного конфигурационного файла."""


def read_string(token):
    """Прочитать строку с экранированием как в JSON."""
    try:
        value = json.loads(str(token))
    except ValueError as error:
        raise ConfigError(f"Некорректная строка: {error}") from error
    if INVALID_XML.search(value):
        raise ConfigError("Строка содержит недопустимый для XML символ")
    return value


class Evaluator:
    """Вычислить значения и ссылки на ранее объявленные константы."""

    def __init__(self):
        self.constants = {}

    def evaluate(self, node):
        """Обработать один узел дерева разбора."""
        handlers = {
            "number": self.number,
            "string": self.string,
            "array": self.array,
            "dictionary": self.dictionary,
            "reference": self.reference,
        }
        return handlers[node.data](node)

    def number(self, node):
        """Преобразовать целое неотрицательное число."""
        return int(node.children[0])

    def string(self, node):
        """Преобразовать строку."""
        return read_string(node.children[0])

    def array(self, node):
        """Вычислить элементы массива."""
        return [self.evaluate(child) for child in node.children]

    def dictionary(self, node):
        """Вычислить словарь и проверить имена его полей."""
        result = {}
        for entry in node.children:
            name, value = entry.children
            name = str(name)
            if name in result:
                raise ConfigError(f"Повторное поле словаря: {name}")
            result[name] = self.evaluate(value)
        return result

    def reference(self, node):
        """Получить значение ранее объявленной константы."""
        name = str(node.children[0])
        if name not in self.constants:
            raise ConfigError(f"Неизвестная константа: {name}")
        return self.constants[name]

    def declare(self, node):
        """Объявить константу, не разрешая повторное объявление."""
        name, value = node.children
        name = str(name)
        if name in self.constants:
            raise ConfigError(f"Повторное объявление константы: {name}")
        self.constants[name] = self.evaluate(value)


def parse_config(text):
    """Разобрать текст, выполнить объявления и вернуть итоговое значение."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as error:
        raise ConfigError(
            f"Синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}"
        ) from error
    evaluator = Evaluator()
    for declaration in tree.children[:-1]:
        evaluator.declare(declaration)
    return evaluator.evaluate(tree.children[-1])


def value_to_xml(value):
    """Создать XML-элемент для значения любого поддерживаемого типа."""
    if isinstance(value, int):
        element = ET.Element("number")
        element.text = str(value)
    elif isinstance(value, str):
        element = ET.Element("string")
        element.text = value
    elif isinstance(value, list):
        element = ET.Element("array")
        for item in value:
            element.append(value_to_xml(item))
    else:
        element = ET.Element("dictionary")
        for name, item in value.items():
            entry = ET.SubElement(element, "entry", name=name)
            entry.append(value_to_xml(item))
    return element


def convert(text):
    """Преобразовать конфигурацию в форматированный XML-документ."""
    root = ET.Element("config")
    root.append(value_to_xml(parse_config(text)))
    ET.indent(root, space="  ")
    xml = ET.tostring(root, encoding="unicode", xml_declaration=True)
    return xml.replace("\r", "&#13;")
