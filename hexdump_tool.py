#!/usr/bin/env python3
"""Hex dump viewer with binary diff and strings extraction (stdlib only).

Usage:
    python3 hexdump_tool.py firmware.bin
    python3 hexdump_tool.py firmware.bin --strings -n 6
    python3 hexdump_tool.py --diff original.bin patched.bin
"""
import argparse
import os
import re
import sys
from itertools import zip_longest

WIDTH = 16                                   # bytes per row
CHUNK = 64 * 1024                            # read size for string extraction
RED, RESET = "\033[1;31m", "\033[0m"


def rows(path):
    """Yield the file in WIDTH-byte pieces without loading it all into memory."""
    with open(path, "rb") as f:
        while chunk := f.read(WIDTH):
            yield chunk


def format_row(offset, data, marked=(), color=False):
    """Build one 'offset  hex  |ascii|' line, coloring the marked columns."""
    hexes, text = [], ""
    for i in range(WIDTH):
        if i < len(data):
            h = f"{data[i]:02x}"
            c = chr(data[i]) if 32 <= data[i] < 127 else "."
        else:
            h, c = "  ", " "
        if color and i in marked:
            h, c = RED + h + RESET, RED + c + RESET
        hexes.append(h)
        text += c
    left, right = " ".join(hexes[:8]), " ".join(hexes[8:])
    return f"{offset:08x}  {left}  {right}  |{text}|"


def dump(path):
    for n, data in enumerate(rows(path)):
        print(format_row(n * WIDTH, data))


def diff(path_a, path_b):
    """Print only rows that differ; '^^' marks each differing byte."""
    color = sys.stdout.isatty()
    total = 0
    pairs = zip_longest(rows(path_a), rows(path_b), fillvalue=b"")
    for n, (a, b) in enumerate(pairs):
        if a == b:
            continue
        # A byte present in only one file also counts as a difference.
        marked = [i for i in range(max(len(a), len(b))) if a[i:i + 1] != b[i:i + 1]]
        total += len(marked)
        offset = n * WIDTH
        print("A", format_row(offset, a, marked, color))
        print("B", format_row(offset, b, marked, color))
        # Caret line keeps differences visible when output is piped (no color).
        carets = " ".join("^^" if i in marked else "  " for i in range(8))
        carets += "  " + " ".join("^^" if i in marked else "  " for i in range(8, WIDTH))
        print(" " * 12 + carets.rstrip())
    print(f"{total} differing byte(s)")


def strings(path, min_len):
    """Yield (offset, text) for printable ASCII runs of at least min_len."""
    pattern = re.compile(rb"[\x20-\x7e\t]+")
    tail, tail_offset, position = b"", 0, 0
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            buf = tail + chunk
            base = tail_offset if tail else position
            position += len(chunk)
            tail = b""
            for m in pattern.finditer(buf):
                if m.end() == len(buf):      # may continue into the next chunk
                    tail, tail_offset = m.group(), base + m.start()
                elif len(m.group()) >= min_len:
                    yield base + m.start(), m.group().decode("ascii")
    if len(tail) >= min_len:
        yield tail_offset, tail.decode("ascii")


def main():
    p = argparse.ArgumentParser(description="Hex dump viewer / binary diff.")
    p.add_argument("files", nargs="+", help="one file, or two with --diff")
    p.add_argument("--diff", action="store_true", help="compare two files")
    p.add_argument("--strings", action="store_true", help="list ASCII strings at the end")
    p.add_argument("-n", "--min-len", type=int, default=4, help="minimum string length")
    args = p.parse_args()

    if len(args.files) != (2 if args.diff else 1):
        p.error("--diff needs exactly two files; otherwise give exactly one")
    if args.min_len < 1:
        p.error("--min-len must be at least 1")

    try:
        diff(*args.files) if args.diff else dump(args.files[0])
        if args.strings:
            for path in args.files:
                print(f"\n--- strings: {path} ---")
                for offset, text in strings(path, args.min_len):
                    print(f"{offset:08x}  {text}")
    except BrokenPipeError:                  # e.g. output piped into `head`
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    except OSError as e:
        sys.exit(f"error: {e}")


if __name__ == "__main__":
    main()
