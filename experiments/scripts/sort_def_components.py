#!/usr/bin/env python3
"""Sort DEF COMPONENTS numerically (g0, g1, g2, ...) in place.

OpenROAD writes components in name order (g0, g1, g10, ...). phyLS's DEF
reader takes the index of the *last* component as the gate count, so the
list must end with the largest index.
"""
import re
import sys

path = sys.argv[1]
lines = open(path).read().split("\n")
start = next(i for i, l in enumerate(lines) if l.startswith("COMPONENTS"))
end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("END COMPONENTS"))
comps = lines[start + 1:end]
assert all(re.match(r"\s*- g\d+ ", l) and l.rstrip().endswith(";") for l in comps), "multi-line component"
comps.sort(key=lambda l: int(re.match(r"\s*- g(\d+) ", l).group(1)))
lines[start + 1:end] = comps
open(path, "w").write("\n".join(lines))
