"""Консольный интерфейс конвертера конфигураций."""

import argparse
import sys
from pathlib import Path

from converter import ConfigError, convert


def main():
    """Прочитать входной файл и вывести XML или сообщение об ошибке."""
    parser = argparse.ArgumentParser(
        description="Преобразование учебного языка варианта 18 в XML"
    )
    parser.add_argument("-i", "--input", required=True, help="путь к файлу")
    args = parser.parse_args()
    try:
        text = Path(args.input).read_text(encoding="utf-8")
        result = convert(text)
    except (OSError, UnicodeError, ConfigError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
