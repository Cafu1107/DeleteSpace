"""Remove spaces from a text file.

Examples:
    python deletespace.py notes.txt                 -> writes notes_nospace.txt
    python deletespace.py notes.txt -o clean.txt    -> writes clean.txt
    python deletespace.py notes.txt --all           -> also removes tabs and line breaks
    python deletespace.py notes.txt --trim          -> only spaces at the start and end of lines
    python deletespace.py notes.txt --collapse      -> runs of spaces become one space
    python deletespace.py notes.txt --invisible     -> also handles non-breaking and zero-width spaces
    python deletespace.py *.txt --in-place          -> cleans every .txt file, keeps .bak copies
    python deletespace.py notes.txt --dry-run       -> only shows how much would be removed
    type notes.txt | python deletespace.py -        -> reads standard input, writes standard output
"""

from __future__ import annotations

import argparse
import codecs
import glob
import io
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

__version__ = "1.0.0"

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


def clean_lines(lines, mode: str, invisible: bool, write=None) -> int:
    """Clean an iterable of lines, passing each result to write (if given).

    Returns the number of characters removed.
    """
    removed = 0
    for line in lines:
        cleaned = clean_line(line, mode, invisible)
        removed += len(line) - len(cleaned)
        if write is not None:
            write(cleaned)
    return removed


def count_file(source: Path, encoding: str, mode: str = "spaces", invisible: bool = False) -> int:
    """Count what would be removed without writing anything."""
    with open(source, encoding=encoding, newline="") as src:
        return clean_lines(src, mode, invisible)


def clean_file(source: Path, target: Path, encoding: str, mode: str = "spaces", invisible: bool = False,
               backup: Path | None = None, skip_unchanged: bool = False) -> int:
    """Clean source line by line into target. Returns the number of characters removed.

    The result is written to a temporary file next to the target first, so a
    failure never leaves a half-written file behind. The output keeps the
    input's encoding (including a UTF-8 byte order mark) and line endings.
    With backup, the original target is copied there before it is replaced.
    With skip_unchanged, the target is left alone when nothing was removed.
    """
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
            removed = clean_lines(src, mode, invisible, dst.write)
        if skip_unchanged and removed == 0:
            Path(tmp).unlink()
            return 0
        if backup is not None and target.exists():
            shutil.copy2(target, backup)
        os.replace(tmp, target)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return removed


def expand_inputs(inputs: list[str]) -> list[str]:
    """Expand wildcards such as *.txt ourselves: the Windows command prompt does not."""
    result: list[str] = []
    for item in inputs:
        if item != "-" and not Path(item).exists() and re.search(r"[*?[]", item):
            result.extend(sorted(glob.glob(item)) or [item])
        else:
            result.append(item)
    return result


def chars(n: int) -> str:
    return f"{n} character" if n == 1 else f"{n} characters"


def default_output(source: Path) -> Path:
    return source.with_name(f"{source.stem}_nospace{source.suffix}")


def _stdio(stream, encoding: str):
    return io.TextIOWrapper(stream.buffer, encoding=encoding, newline="", write_through=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Remove spaces from text files. The original is not changed unless you use --in-place.")
    parser.add_argument("inputs", nargs="+", metavar="FILE",
                        help="text files to clean; wildcards like *.txt work, - reads from standard input")
    out = parser.add_mutually_exclusive_group()
    out.add_argument("-o", "--output",
                     help="where to save the result, - for standard output (default: <input>_nospace<ext>; one input only)")
    out.add_argument("-i", "--in-place", action="store_true",
                     help="overwrite the input files; a copy is kept as <file>.bak")
    out.add_argument("-n", "--dry-run", action="store_true", help="only count what would be removed, change nothing")
    parser.add_argument("--no-backup", action="store_true", help="with --in-place, do not keep a .bak copy")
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
                        help="also handle non-breaking spaces and zero-width characters "
                             "(common in text copied from Word or the web)")
    parser.add_argument("--encoding", help="the files' encoding, e.g. utf-8 or cp1254 (default: detected per file)")
    parser.add_argument("-q", "--quiet", action="store_true", help="only print errors")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    inputs = expand_inputs(args.inputs)
    if args.output and len(inputs) > 1:
        parser.error("-o/--output works with a single input file; use --in-place for several")
    if args.no_backup and not args.in_place:
        parser.error("--no-backup only makes sense with --in-place")
    if args.encoding:
        try:
            codecs.lookup(args.encoding)
        except LookupError:
            print(f"Unknown encoding: {args.encoding}", file=sys.stderr)
            return 1

    def report(message: str, to_stderr: bool = False) -> None:
        if not args.quiet:
            print(message, file=sys.stderr if to_stderr else sys.stdout)

    failed = False
    for item in inputs:
        if item == "-":
            if args.in_place:
                print("--in-place cannot be used with standard input (-)", file=sys.stderr)
                failed = True
                continue
            src = _stdio(sys.stdin, args.encoding or "utf-8-sig")
            if args.dry_run:
                report(f"stdin: would remove {chars(clean_lines(src, args.mode, args.invisible))}")
            elif args.output and args.output != "-":
                with open(args.output, "w", encoding=args.encoding or "utf-8", newline="") as dst:
                    removed = clean_lines(src, args.mode, args.invisible, dst.write)
                report(f"Removed {chars(removed)}. Saved to: {args.output}")
            else:
                dst = _stdio(sys.stdout, args.encoding or "utf-8")
                clean_lines(src, args.mode, args.invisible, dst.write)
                dst.flush()
                dst.detach()
            src.detach()
            continue

        source = Path(item)
        if not source.is_file():
            print(f"File not found: {source}", file=sys.stderr)
            failed = True
            continue
        encoding = args.encoding or detect_encoding(source)
        try:
            if args.dry_run:
                report(f"{source}: would remove {chars(count_file(source, encoding, args.mode, args.invisible))}")
            elif args.in_place:
                backup = None if args.no_backup else source.with_name(source.name + ".bak")
                removed = clean_file(source, source, encoding, args.mode, args.invisible, backup, skip_unchanged=True)
                if removed == 0:
                    report(f"{source}: nothing to remove, left unchanged")
                else:
                    report(f"{source}: removed {chars(removed)}" + (f" (backup: {backup.name})" if backup else ""))
            elif args.output == "-":
                with open(source, encoding=encoding, newline="") as src:
                    dst = _stdio(sys.stdout, encoding)
                    clean_lines(src, args.mode, args.invisible, dst.write)
                    dst.flush()
                    dst.detach()
            else:
                output = Path(args.output) if args.output else default_output(source)
                removed = clean_file(source, output, encoding, args.mode, args.invisible)
                report(f"Removed {chars(removed)}. Saved to: {output}")
        except UnicodeError:
            print(f"{source} is not valid {encoding}. Try another --encoding, e.g. --encoding cp1254.", file=sys.stderr)
            failed = True
        except OSError as e:
            print(f"{source}: {e.strerror or e}", file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
