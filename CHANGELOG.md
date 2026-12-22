# Changelog

## [Unreleased] - planned as 1.0.0

### Added
- `--trim`, `--collapse` and `--tabs` modes, and `--invisible` for no-break and zero-width spaces.
- Several files at once and `*.txt` style wildcards, also on Windows.
- `-` for standard input/output, so the tool works in pipes.
- `--in-place` with `.bak` copies (`--no-backup` to skip them), `--dry-run`, `--quiet` and `--version`.
- `pyproject.toml`: install with pipx to get a `deletespace` command.
- Tests on Windows, Linux and macOS, ruff lint.

### Fixed
- Files saved as Turkish Windows "ANSI" (cp1254) no longer crash; the encoding is detected and kept. A UTF-8 byte order mark is kept too.
- The tool started with a TypeError on Python 3.9 although the README listed 3.9 as supported.

### Changed
- Files are processed line by line and written through a temporary file, so big files use little memory and an error never leaves a half-written file.
