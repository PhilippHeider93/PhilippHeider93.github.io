#!/usr/bin/env python3
"""Check the posts against the mechanical writing rules of ASD-STE100 (Simplified Technical English).

Run:  python3 tools/ste_check.py            (all posts)
      python3 tools/ste_check.py src/posts/01-*.md

What a script can decide, and only that. It does not check the STE dictionary (approved words and their one
meaning); a person reads for that. Errors fail the run; warnings are for a person to judge.

  E-length       a sentence over 30 words, or an item of a numbered list over 25 (STE is a guide here, with some room)
  E-paragraph    a paragraph with more than 6 sentences
  E-contraction  "don't", "it's", "we're" …
  W-ing          a word that ends in -ing (STE allows it only in technical names)
  W-passive      a form of "be" before a past participle (STE: use the active voice where possible)
  W-perfect      "has / have / had" before a past participle (STE: only simple tenses)
  W-word         a word that STE does not approve or that adds nothing ("should", "may", "via", "just" …)
  W-semicolon    a semicolon (STE: use two sentences)
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

ING_OK = {'thing', 'things', 'nothing', 'something', 'anything', 'everything', 'string', 'strings', 'during', 'ring',
          'bring', 'morning', 'ceiling', 'warning', 'heading', 'headings', 'spring', 'wing', 'rounding', 'thinking',
          'setting', 'settings', 'meaning', 'meanings', 'reasoning', 'engineering', 'training', 'tuning', 'learning',
          'writing', 'coding', 'finding', 'findings', 'coupling', 'floating', 'reading', 'readings'}
# -ing words that are technical names in these posts (ASD-STE100 rule 1.5 allows technical names):
# "machine learning", "AI training", "the tuning set", "a reasoning model", "software engineering", "writing rules",
# "a finding" (a review result), "coupling" (software design), "floating-point", "a reading" (a value read from text).
PARTICIPLE_OK = {'need', 'speed', 'seed', 'feed', 'red', 'bed', 'hundred', 'indeed', 'embed', 'shred', 'often',
                 'open', 'even', 'seven', 'eleven', 'ten', 'when', 'then', 'token', 'tokens', 'kitchen', 'golden',
                 'hidden', 'sudden', 'given', 'between', 'children', 'screen', 'green', 'seen', 'garden', 'burden',
                 'women', 'men', 'specimen', 'listen', 'linen', 'heaven', 'oxygen', 'broken'}
WORD_FLAGS = {
    'should': 'use "must" for an obligation, or state the result',
    'may': 'use "can" for a possibility',
    'might': 'use "can"',
    'via': 'use "through" or "with"',
    'utilize': 'use "use"', 'utilise': 'use "use"', 'leverage': 'use "use"',
    'just': 'remove, or use "only"', 'simply': 'remove', 'very': 'remove, or use a measurement', 'really': 'remove',
    'basically': 'remove', 'etc': 'give the full list', 'whilst': 'use "while"', 'whereas': 'use two sentences',
}
ABBREV = ['e.g.', 'i.e.', 'etc.', 'Dr.', 'Prof.', 'vs.', 'z. B.', 'approx.', 'Fig.']


def prose_blocks(md: str):
    """Yield (kind, text, line) for each block a reader reads: 'p' paragraphs, 'li' items, 'ol' numbered items."""
    body = re.sub(r'^---\n.*?\n---\n', lambda m: '\n' * m.group(0).count('\n'), md, count=1, flags=re.S)
    lines = body.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```'):
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                i += 1
            i += 1
            continue
        if not line.strip() or line.startswith('|') or re.match(r'^#{1,6} ', line):
            i += 1
            continue
        start = i + 1
        fig = re.match(r'^!figure\[[^\]]+\]\s+(.+)$', line)
        if fig:
            yield 'p', fig.group(1), start
            i += 1
            continue
        if line.startswith('>'):
            buf = []
            while i < len(lines) and lines[i].startswith('>'):
                buf.append(lines[i][1:].strip())
                i += 1
            yield 'p', re.sub(r'^\*\*(Note|Caution):\*\*\s*', '', ' '.join(buf)), start
            continue
        lm = re.match(r'^(- |\d+\. )', line)
        if lm:
            kind = 'li' if lm.group(1) == '- ' else 'ol'
            item = re.sub(r'^(- |\d+\. )', '', line)
            i += 1
            while i < len(lines) and lines[i].startswith('   ') and lines[i].strip():
                item += ' ' + lines[i].strip()
                i += 1
            yield kind, item, start
            continue
        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(r'^(```|#{1,6} |> |\||- |\d+\. |!figure\[)', lines[i]):
            buf.append(lines[i].strip())
            i += 1
        yield 'p', ' '.join(buf), start


def front_matter_blocks(md: str):
    m = re.match(r'^---\n(.*?)\n---\n', md, re.S)
    if not m:
        return
    for n, line in enumerate(m.group(1).split('\n'), start=2):
        key, _, value = line.partition(':')
        if key.strip() == 'summary':
            yield 'p', value.strip(), n
        if key.strip() == 'takeaways':
            for t in value.split(' | '):
                yield 'li', t.strip(), n


def plain(text: str) -> str:
    text = re.sub(r'`[^`]+`', 'CODE', text)                       # a code span reads as one word
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)            # link text only
    text = re.sub(r'[*_]', '', text)
    for a in ABBREV:
        text = text.replace(a, a.replace('.', '\u2024'))           # keep abbreviations inside a sentence
    text = re.sub(r'(\d)\.(\d)', '\\1\u2024\\2', text)              # and decimals
    return text


def sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?:])\s+(?=["“(]?[A-Z0-9])', plain(text).strip())
    return [p for p in parts if re.search(r'[A-Za-z]', p)]


def words(sentence: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][\w'’\u2024%-]*", sentence)


def check(path: pathlib.Path) -> tuple[int, int]:
    md = path.read_text(encoding='utf-8')
    errors = warnings = 0

    def report(level: str, rule: str, line: int, msg: str) -> None:
        nonlocal errors, warnings
        if level == 'E':
            errors += 1
        else:
            warnings += 1
        print(f'  {path.name}:{line}  {level}-{rule:<11} {msg}')

    for kind, text, line in [*front_matter_blocks(md), *prose_blocks(md)]:
        sents = sentences(text)
        if kind == 'p' and len(sents) > 7:
            report('E', 'paragraph', line, f'{len(sents)} sentences (max 7): «{text[:60]}…»')
        for s in sents:
            n = len(words(s))
            limit = 25 if kind == 'ol' else 30
            if n > limit:
                report('E', 'length', line, f'{n} words (max {limit}): «{s[:90]}…»')
            low = s.lower()
            for m in re.finditer(r"\b\w+(n['’]t|['’](re|ve|ll|d|m))\b|\b(it|that|there|what)['’]s\b", low):
                report('E', 'contraction', line, f'«{m.group(0)}»')
            for w in re.findall(r'\b[a-z]+ing\b', low):
                if w not in ING_OK:
                    report('W', 'ing', line, f'«{w}» in «{s[:70]}»')
            for m in re.finditer(r'\b(is|are|was|were|be|been|being)\s+(\w+(ed|en))\b', low):
                if m.group(2) not in PARTICIPLE_OK:
                    report('W', 'passive', line, f'«{m.group(0)}»')
            for m in re.finditer(r'\b(has|have|had)\s+(\w+(ed|en))\b', low):
                if m.group(2) not in PARTICIPLE_OK:
                    report('W', 'perfect', line, f'«{m.group(0)}»')
            for w in re.findall(r'\b[a-z]+\b', low):
                if w in WORD_FLAGS:
                    report('W', 'word', line, f'«{w}»: {WORD_FLAGS[w]}')
            if ';' in s:
                report('W', 'semicolon', line, f'«{s[:70]}»')
    return errors, warnings


def stats(path: pathlib.Path) -> str:
    md = path.read_text(encoding='utf-8')
    all_s = [s for _, t, _ in prose_blocks(md) for s in sentences(t)]
    lens = [len(words(s)) for s in all_s]
    return f'{len(all_s)} sentences, mean {sum(lens) / max(1, len(lens)):.1f} words, max {max(lens, default=0)}'


def main() -> None:
    paths = [pathlib.Path(a) for a in sys.argv[1:]] or sorted((ROOT / 'src' / 'posts').glob('*.md'))
    total_e = total_w = 0
    for p in paths:
        e, w = check(p)
        total_e += e
        total_w += w
        print(f'{p.name}: {e} errors, {w} warnings · {stats(p)}')
    print(f'\n{total_e} errors, {total_w} warnings')
    sys.exit(1 if total_e else 0)


if __name__ == '__main__':
    main()
