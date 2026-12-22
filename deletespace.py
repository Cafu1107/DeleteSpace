"""Remove spaces from a text file.

Examples:
    python deletespace.py notes.txt                 -> writes notes_nospace.txt
    python deletespace.py notes.txt -o clean.txt    -> writes clean.txt
    python deletespace.py notes.txt --all           -> also removes tabs and line breaks
"""

from __future__ import annotations

import argparse
import codecs
import os
import re
import sys
import tempfile
from pathlib import Path

# Encodings tried when --encoding is not given. Files saved by old Notepad
# versions on a Turkish Windows are cp1254 ("ANSI"), not UTF-8.
FALLBACK_ENCODING = "cp1254"
CHUNK = 1 << 16


def remove_spaces(text: str, all_whitespace: bool = False) -> str:
    if all_whitespace:
        return re.sub(r"\s+", "", text)
    return text.replace(" ", "")


def detect_encoding(path: Path) -> str:
    """Guess a file's encoding without loading it all into memory.

    A byte order mark wins. Otherwise the whole file is checked as UTF-8 in
    chunks; if that fails it is read as Turkish Windows (cp1254).
    """
    with open(path, "rb") as f:
        head = f.read(4)
        if head.startswith(codecs.BOM_UTF8):
            return "utf-8-sig"
        if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return "utf-16"
        f.seek(0)
        decoder = codecs.getincrementaldecoder("utf-8")()
        try:
            for chunk in iter(lambda: f.read(CHUNK), b""):
                decoder.decode(chunk)
            decoder.decode(b"", final=True)
        except UnicodeDecodeError:
            return FALLBACK_ENCODING
    return "utf-8"


def clean_file(source: Path, target: Path, all_whitespace: bool, encoding: str) -> int:
    """Clean source line by line into target. Returns the number of characters removed.

    The result is written to a temporary file next to the target first, so a
    failure never leaves a half-written file behind. The output keeps the
    input's encoding (including a UTF-8 byte order mark) and line endings.
    """
    removed = 0
    fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        # mkstemp creates the file readable by the owner only; use normal permissions.
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)
        # newline="" keeps the file's original line endings untouched.
        # The output is opened first so it owns (and always closes) the descriptor.
        with open(fd, "w", encoding=encoding, newline="") as dst, \
                open(source, encoding=encoding, newline="") as src:
            for line in src:
                cleaned = remove_spaces(line, all_whitespace)
                removed += len(line) - len(cleaned)
                dst.write(cleaned)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Remove spaces from a text file.")
    parser.add_argument("input", type=Path, help="the text file to clean")
    parser.add_argument("-o", "--output", type=Path, help="where to save the result (default: <input>_nospace<ext>)")
    parser.add_argument("--all", action="store_true", help="remove tabs and line breaks too, not only spaces")
    parser.add_argument("--encoding", help="the file's encoding, e.g. utf-8 or cp1254 (default: detected)")
    args = parser.parse_args(argv)

    if not args.input.is_file():
        print(f"File not found: {args.input}", file=sys.stderr)
        return 1

    output = args.output or args.input.with_name(f"{args.input.stem}_nospace{args.input.suffix}")
    if args.encoding:
        try:
            codecs.lookup(args.encoding)
        except LookupError:
            print(f"Unknown encoding: {args.encoding}", file=sys.stderr)
            return 1
    encoding = args.encoding or detect_encoding(args.input)
    try:
        removed = clean_file(args.input, output, args.all, encoding)
    except UnicodeError:
        print(f"{args.input} is not valid {encoding}. Try another --encoding, e.g. --encoding cp1254.", file=sys.stderr)
        return 1

    print(f"Removed {removed} characters. Saved to: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
