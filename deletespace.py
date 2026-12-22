"""Remove spaces from a text file.

Examples:
    python deletespace.py notes.txt                 -> writes notes_nospace.txt
    python deletespace.py notes.txt -o clean.txt    -> writes clean.txt
    python deletespace.py notes.txt --all           -> also removes tabs and line breaks
    python deletespace.py notes.txt --trim          -> only spaces at the start and end of lines
    python deletespace.py notes.txt --collapse      -> runs of spaces become one space
    python deletespace.py notes.txt --invisible     -> also handles non-breaking and zero-width spaces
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


MODES = ("spaces", "all", "trim", "collapse", "tabs")

# Text copied from Word or web pages often hides these. Space-like ones are
# turned into normal spaces, zero-width ones are dropped.
INVISIBLE = str.maketrans({
    "\u00a0": " ",   # no-break space
    "\u2007": " ",   # figure space
    "\u202f": " ",   # narrow no-break space
    "\u200b": None,  # zero-width space
    "\u200c": None,  # zero-width non-joiner
    "\u200d": None,  # zero-width joiner
    "\u2060": None,  # word joiner
    "\ufeff": None,  # zero-width no-break space (a BOM in the middle of text)
})
_LINE_END = re.compile(r"(\r\n|\r|\n)$")
_RUNS = re.compile(r"[ \t]+")


def clean_line(line: str, mode: str = "spaces", invisible: bool = False) -> str:
    """Clean one line. Its line ending is kept, except in "all" mode."""
    if invisible:
        line = line.translate(INVISIBLE)
    if mode == "all":
        return re.sub(r"\s+", "", line)
    match = _LINE_END.search(line)
    ending = match.group(0) if match else ""
    body = line[: len(line) - len(ending)]
    if mode == "spaces":
        body = body.replace(" ", "")
    elif mode == "tabs":
        body = body.replace("\t", "")
    elif mode == "trim":
        body = body.strip(" \t")
    elif mode == "collapse":
        body = _RUNS.sub(" ", body)
    else:
        raise ValueError(f"unknown mode: {mode}")
    return body + ending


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


def clean_file(source: Path, target: Path, encoding: str, mode: str = "spaces", invisible: bool = False) -> int:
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
                cleaned = clean_line(line, mode, invisible)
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
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--all", dest="mode", action="store_const", const="all",
                      help="remove tabs and line breaks too, not only spaces")
    what.add_argument("--trim", dest="mode", action="store_const", const="trim",
                      help="only remove spaces and tabs at the start and end of each line")
    what.add_argument("--collapse", dest="mode", action="store_const", const="collapse",
                      help="turn every run of spaces and tabs into a single space")
    what.add_argument("--tabs", dest="mode", action="store_const", const="tabs", help="only remove tabs")
    parser.set_defaults(mode="spaces")
    parser.add_argument("--invisible", action="store_true",
                        help="also handle non-breaking spaces and zero-width characters (common in text copied from Word or the web)")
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
        removed = clean_file(args.input, output, encoding, args.mode, args.invisible)
    except UnicodeError:
        print(f"{args.input} is not valid {encoding}. Try another --encoding, e.g. --encoding cp1254.", file=sys.stderr)
        return 1

    print(f"Removed {removed} characters. Saved to: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
