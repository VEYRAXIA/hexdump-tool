# Hexdump Tool

A hex dump viewer with binary diff and ASCII string extraction, stdlib-only.

## Features
- Classic offset / hex / ASCII hexdump layout
- `--diff` mode: compares two files, highlights differing byte offsets
- `--strings` mode: extracts printable ASCII runs, like the `strings` command
- Streams files in chunks, so it works on large binaries without loading them fully into memory

## Usage
python hexdump_tool.py firmware.bin
python hexdump_tool.py firmware.bin --strings -n 6
python hexdump_tool.py --diff original.bin patched.bin

Options:
- `--diff` — compare two files instead of dumping one
- `--strings` — also list ASCII strings found in the file(s)
- `-n, --min-len` — minimum string length to report (default 4)

## Notes
Useful for quick firmware/binary inspection, patch verification, and spotting embedded strings in unknown files.