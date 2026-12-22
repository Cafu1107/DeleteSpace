"""Remove spaces from a text file.

Examples:
    python deletespace.py notes.txt                 -> writes notes_nospace.txt
    python deletespace.py notes.txt -o clean.txt    -> writes clean.txt
    python deletespace.py notes.txt --all           -> also removes tabs and line breaks
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def remove_spaces(text: str, all_whitespace: bool = False) -> str:
    if all_whitespace:
        return re.sub(r"\s+", "", text)
    return text.replace(" ", "")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remove spaces from a text file.")
    parser.add_argument("input", type=Path, help="the text file to clean")
    parser.add_argument("-o", "--output", type=Path, help="where to save the result (default: <input>_nospace<ext>)")
    parser.add_argument("--all", action="store_true", help="remove tabs and line breaks too, not only spaces")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"File not found: {args.input}", file=sys.stderr)
        return 1

    output = args.output or args.input.with_name(f"{args.input.stem}_nospace{args.input.suffix}")
    # newline="" keeps the file's original line endings untouched
    with open(args.input, encoding="utf-8", newline="") as f:
        text = f.read()
    cleaned = remove_spaces(text, args.all)
    with open(output, "w", encoding="utf-8", newline="") as f:
        f.write(cleaned)

    print(f"Removed {len(text) - len(cleaned)} characters. Saved to: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
