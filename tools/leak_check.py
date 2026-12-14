#!/usr/bin/env python3
"""Refuse a build that names what this site must never publish. Run after the build, before every push:

    python3 tools/build.py && python3 tools/leak_check.py

The terms live OUTSIDE this public repository (a list of forbidden words would itself publish them):
one regular expression per line in the file named by SITE_LEAK_TERMS, by default
../PhilippHeider93-site-private/leak-terms.txt next to this repository. No file means no check: the script
then fails, because a check that cannot run must not print "clean". Exit 1 on any match or a missing list.
"""
from __future__ import annotations

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TERMS = pathlib.Path(os.environ.get('SITE_LEAK_TERMS', ROOT.parent / 'PhilippHeider93-site-private' / 'leak-terms.txt'))
# Upper-case identifiers with underscores look like environment flags; the posts' own toy constants are listed.
FLAG = re.compile(r'\b[A-Z]{3,}_[A-Z_]{3,}\b')
TOY_CONSTANTS = {'NO_BREAK_AFTER', 'NO_SENTENCE_END_AFTER'}


def load_terms() -> re.Pattern[str]:
    if not TERMS.is_file():
        print(f'leak check: NOT RUN, no term list at {TERMS} (set SITE_LEAK_TERMS)')
        sys.exit(1)
    lines = [l.strip() for l in TERMS.read_text(encoding='utf-8').splitlines()]
    terms = [l for l in lines if l and not l.startswith('#')]
    if not terms:
        print(f'leak check: NOT RUN, the term list {TERMS} is empty')
        sys.exit(1)
    return re.compile('|'.join(f'(?:{t})' for t in terms), re.I)


def main() -> None:
    pattern = load_terms()
    found = 0
    for path in sorted((ROOT / 'docs').rglob('*')):
        if path.suffix not in ('.html', '.svg', '.txt', '.json') or path.name == 'robots.txt':
            continue  # robots.txt names AI crawlers on purpose, to refuse them
        text = path.read_text(encoding='utf-8', errors='replace')
        hits = {m.group(0) for m in pattern.finditer(text)}
        hits |= {m.group(0) for m in FLAG.finditer(text)} - TOY_CONSTANTS
        for hit in sorted(hits):
            found += 1
            print(f'{path.relative_to(ROOT)}: «{hit}»')
    print('leak check: clean' if not found else f'leak check: {found} match(es)')
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
