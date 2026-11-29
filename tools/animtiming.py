#!/usr/bin/env python3
"""Check that every view of an animation has the same timing (total cycle and beat times).

  python tools/animtiming.py art/sprites/player/animations.json art/sprites/collega/animations.json
Views are the suffixes _right, _left, _front, _back (no suffix = right). Exit 1 on a mismatch.
"""
import collections
import json
import re
import sys

bad = 0
for path in sys.argv[1:] or ["art/sprites/player/animations.json"]:
    groups = collections.defaultdict(dict)
    for name, e in json.load(open(path, encoding="utf-8"))["animations"].items():
        base = re.sub(r"_(right|left|front|back)$", "", name)
        groups[base][name] = e["duration_ms"]
    for base, views in sorted(groups.items()):
        totals = {n: sum(d) for n, d in views.items()}
        ok = len(set(totals.values())) == 1
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {base}: " + ", ".join(f"{n} {t} ms" for n, t in totals.items()))
sys.exit(1 if bad else 0)
