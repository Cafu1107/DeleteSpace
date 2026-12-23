# DeleteSpace

[![CI](https://github.com/cankaragoz11/DeleteSpace/actions/workflows/ci.yml/badge.svg)](https://github.com/cankaragoz11/DeleteSpace/actions/workflows/ci.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)
![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)

A small command-line tool that removes spaces from text files: all of them, only the ones at the ends of lines, repeated ones, or the invisible ones that come with text copied from Word or a web page.

```text
Before:  H e l l o   W o r l d
After:   HelloWorld
```

The original file is not changed unless you ask for it with `--in-place`. Line endings and the file's encoding (UTF-8, UTF-8 with BOM, Turkish Windows "ANSI") stay as they were.

## Install

You need Python 3.9 or newer. Nothing else.

**Just the file:** download [`deletespace.py`](deletespace.py) and run it with `python deletespace.py ...`.

**As a command:** with [pipx](https://pipx.pypa.io/) you get a `deletespace` command that works in any folder:

```bash
pipx install git+https://github.com/cankaragoz11/DeleteSpace
deletespace --version
```

The examples below use `deletespace`; with the single file, write `python deletespace.py` instead.

## Usage

```bash
deletespace notes.txt                    # saves notes_nospace.txt next to the original
deletespace notes.txt -o clean.txt       # choose the output file
deletespace notes.txt --trim             # only spaces at the start and end of each line
deletespace notes.txt --collapse         # "a    b" becomes "a b"
deletespace notes.txt --all              # also remove tabs and line breaks
deletespace copied.txt --invisible       # also fix no-break and zero-width spaces
deletespace *.txt --in-place             # clean every .txt file, keep .bak copies
deletespace *.txt --dry-run              # only show how much would be removed
type notes.txt | deletespace - > out.txt # in a pipe (use cat on Linux and macOS)
```

## Options

| Option | What it does |
|---|---|
| *(none)* | Removes normal spaces. Tabs and line breaks stay. |
| `--trim` | Removes spaces and tabs only at the start and end of each line. |
| `--collapse` | Turns every run of spaces and tabs into one space. |
| `--tabs` | Removes only tabs. |
| `--all` | Removes every kind of whitespace, line breaks included. |
| `--invisible` | Also handles characters you can't see: no-break spaces become normal spaces, zero-width characters are dropped. Works with any of the modes above. |
| `-o FILE`, `--output FILE` | Where to save the result. `-o -` prints it. One input file only. |
| `-i`, `--in-place` | Overwrites the input files. A copy is kept as `<file>.bak`; files with nothing to remove are left alone. |
| `--no-backup` | With `--in-place`, don't keep the `.bak` copy. |
| `-n`, `--dry-run` | Changes nothing, only reports how many characters would be removed. |
| `--encoding NAME` | The files' encoding, e.g. `utf-8` or `cp1254`. Normally detected per file. |
| `-q`, `--quiet` | Prints only errors. |
| `-` | As a file name: read standard input and write standard output. |

Wildcards such as `*.txt` work on Windows too. The exit code is `1` if any file could not be processed.

## Questions

**Spaces in text I copied from Word or a web page aren't removed.**
Those are probably no-break spaces (U+00A0) or zero-width spaces (U+200B). Add `--invisible`.

**Turkish letters (ş, ı, ğ) come out wrong.**
The encoding is detected automatically: a byte order mark wins, otherwise the file is read as UTF-8 and, if that fails, as Turkish Windows (cp1254). If the guess is wrong, give it yourself: `--encoding cp1254` or `--encoding utf-8`.

**Is a big file a problem?**
No. Files are read line by line, so memory use stays small. The result is written to a temporary file first and only then put in place, so an error never leaves a half-written file.

## Türkçe

Metin dosyalarındaki boşlukları silen küçük bir komut satırı aracı. Python 3.9 veya üstü yeter.

- `python deletespace.py dosya.txt` → sonuç `dosya_nospace.txt` olarak kaydedilir, orijinale dokunulmaz.
- `--trim` satır başı/sonundaki boşlukları, `--collapse` art arda gelen boşlukları teke indirir, `--all` sekme ve satır sonları dahil hepsini siler.
- Word'den veya bir siteden kopyalanan metinde boşluk silinmiyorsa `--invisible` ekle (görünmez boşluklar).
- Eski Not Defteri ile kaydedilmiş Türkçe (ANSI / cp1254) dosyalar artık sorunsuz açılıyor; harfler bozulursa `--encoding cp1254` yaz.
- `*.txt --in-place` klasördeki tüm .txt dosyalarını temizler ve her birinin `.bak` yedeğini tutar. `--dry-run` hiçbir şeyi değiştirmeden ne kadar silineceğini gösterir.

## Development

```bash
pip install pytest ruff
python -m pytest
ruff check .
```

## License

GPL-3.0. See [LICENSE](LICENSE).
