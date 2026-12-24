#!/usr/bin/env python3
"""Merge several liberty files into one: header from the first file, cells from all.

Usage: merge_lib.py out.lib in1.lib in2.lib ...
"""
import re
import sys


def split_lib(text):
    """Return (header, cells_text) where cells_text holds every top-level cell group."""
    m = re.search(r"^\s*cell\s*\(", text, re.M)
    if not m:
        raise SystemExit("no cell group found")
    header = text[: m.start()]
    body = text[m.start():].rstrip()
    # drop the library's closing brace
    if not body.endswith("}"):
        raise SystemExit("unexpected library ending")
    body = body[:-1]
    return header, body


TEMPLATE_RE = re.compile(
    r"^\s*(lu_table_template|power_lut_template|output_current_template)\s*\(\s*([^)\s]+)\s*\)\s*\{.*?^\s*\}",
    re.M | re.S,
)


def main():
    out, *ins = sys.argv[1:]
    header = None
    seen = set()
    extra_templates = []
    cells = []
    for path in ins:
        with open(path) as f:
            h, c = split_lib(f.read())
        names = [(m.group(1), m.group(2)) for m in TEMPLATE_RE.finditer(h)]
        if header is None:
            header = h
            seen.update(names)
        else:
            # templates defined only in later files must be carried over
            for m in TEMPLATE_RE.finditer(h):
                key = (m.group(1), m.group(2))
                if key not in seen:
                    seen.add(key)
                    extra_templates.append(m.group(0).strip("\n"))
        cells.append(c)
    with open(out, "w") as f:
        f.write(header)
        for t in extra_templates:
            f.write(t + "\n")
        for c in cells:
            f.write(c.rstrip() + "\n")
        f.write("}\n")


if __name__ == "__main__":
    main()
