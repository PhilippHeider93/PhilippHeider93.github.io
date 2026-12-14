#!/usr/bin/env python3
"""Draw the post figures into src/figures/*.svg (standard library only). Run after a change here:

    python3 tools/figures.py && python3 tools/build.py

The SVGs use classes from site.css (.box, .box-accent, .t-label …), so they follow the light and dark theme.
Teal marks the correct path; orange marks only "not checked", always with a word.
"""
from __future__ import annotations

import html
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / 'src' / 'figures'


class Fig:
    def __init__(self, fid: str, w: int, h: int, title: str):
        self.fid, self.w, self.h, self.title = fid, w, h, title
        self.parts: list[str] = []

    def text(self, x: float, y: float, s: str, cls: str = '', anchor: str = '') -> None:
        a = f' text-anchor="{anchor}"' if anchor else ''
        c = f' class="{cls}"' if cls else ''
        self.parts.append(f'<text x="{x}" y="{y}"{c}{a}>{html.escape(s)}</text>')

    def box(self, x: float, y: float, w: float, h: float, cls: str, label: str, *lines: tuple[str, str]) -> None:
        """A box with a label and up to three lines; each line is (text, class)."""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="{cls}"/>')
        self.text(x + 16, y + 26, label, 't-label')
        for n, (s, c) in enumerate(lines):
            self.text(x + 16, y + 48 + n * 19, s, c)

    def arrow(self, d: str, kind: str = '') -> None:
        cls = {'': 'ln', 'accent': 'ln-accent', 'signal': 'ln-signal', 'dashed': 'ln-dashed'}[kind]
        marker = {'': 'a', 'accent': 'aa', 'signal': 'as', 'dashed': 'a'}[kind]
        self.parts.append(f'<path d="{d}" class="{cls}" marker-end="url(#{self.fid}-{marker})"/>')

    def raw(self, s: str) -> None:
        self.parts.append(s)

    def svg(self) -> str:
        def marker(name: str, cls: str) -> str:
            return (f'<marker id="{self.fid}-{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
                    f'markerUnits="userSpaceOnUse" orient="auto"><path d="M0 1 9 5 0 9z" class="{cls}"/></marker>')
        defs = marker('a', 'arrow') + marker('aa', 'arrow-accent') + marker('as', 'arrow-signal')
        return (f'<svg viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="{self.fid}-t">'
                f'<title id="{self.fid}-t">{html.escape(self.title)}</title><defs>{defs}</defs>'
                + ''.join(self.parts) + '</svg>\n')


def fails_loud() -> Fig:
    f = Fig('fl', 720, 236, 'Before: an empty model reply shows as passed. After: the same reply shows as not checked, with its cause.')
    for row, y in (('Before', 26), ('After', 150)):
        f.text(0, y - 10, row, 't-small')
        f.box(0, y, 196, 80, 'box-soft', 'Model reply', ('text: (empty)', ''), ('finish: length', ''))
        f.arrow(f'M196 {y + 40} H244')
        f.arrow(f'M444 {y + 40} H492', 'accent' if row == 'After' else 'signal')
    f.box(248, 26, 196, 80, 'box', 'Parser', ('looks for a problem', ''), ('finds none', ''))
    f.box(496, 26, 224, 80, 'box-signal', 'Screen', ('✓ Passed', 't-signal'), ('nobody checked the claim', 't-small'))
    f.box(248, 150, 196, 80, 'box', 'Parser', ('checks the cause first', ''), ('abstained: truncated', 't-accent'))
    f.box(496, 150, 224, 80, 'box-accent', 'Screen', ('Not checked', 't-accent'), ('the reply was cut (length)', 't-small'))
    return f


def unseen_data() -> Fig:
    f = Fig('ud', 720, 250, 'Many runs on the tuning set. One run on each held-out set. A held-out set that causes a change is spent.')
    f.arrow('M60 70 C60 22, 150 22, 150 66')
    f.text(105, 18, 'many runs', 't-small', 'middle')
    f.box(0, 72, 200, 92, 'box-soft', 'Tuning set', ('run, read errors,', ''), ('change the prompt', ''))
    f.arrow('M200 118 H256')
    f.box(260, 72, 200, 92, 'box-accent', 'Held-out set A', ('run one time', ''), ('report this score', 't-accent'))
    f.arrow('M460 118 H516', 'dashed')
    f.box(520, 72, 200, 92, 'box-accent', 'Held-out set B', ('unread until', ''), ('the next change', ''))
    f.arrow('M360 166 C360 226, 100 226, 100 170', 'dashed')
    f.text(230, 244, 'after a change: spent, now tuning data', 't-small', 'middle')
    return f


def unknown_states() -> Fig:
    f = Fig('us', 720, 200, 'Three results with three shapes and three phrases, and a dashboard tile that shows not loaded instead of 0.')
    f.text(0, 14, 'Three results, three shapes', 't-small')
    f.raw('<circle cx="14" cy="48" r="8" class="dot-accent"/>')
    f.text(36, 46, 'Checked · no problems', 't-label')
    f.text(36, 66, 'the check ran and found nothing', 't-small')
    f.raw('<rect x="3" y="98" width="23" height="20" rx="4" class="box"/>')
    f.text(14.5, 113, '3', '', 'middle')
    f.text(36, 106, 'Checked · 3 problems', 't-label')
    f.text(36, 126, 'the check ran and found problems', 't-small')
    f.raw('<circle cx="14" cy="168" r="8" class="box-dashed"/>')
    f.text(36, 166, 'Not checked', 't-label t-signal')
    f.text(36, 186, 'the check did not run: never green, never 0', 't-small')
    f.raw('<line x1="396" y1="8" x2="396" y2="192" class="rule"/>')
    f.text(420, 14, 'A tile that did not load', 't-small')
    f.raw('<rect x="420" y="34" width="140" height="92" rx="10" class="box-soft"/>')
    f.text(436, 58, 'Users this week', 't-small')
    f.text(436, 104, '0', 't-big')
    f.text(420, 150, 'invents a fact', 't-small')
    f.raw('<rect x="580" y="34" width="140" height="92" rx="10" class="box-soft"/>')
    f.text(596, 58, 'Users this week', 't-small')
    f.text(596, 98, 'not loaded', 't-signal')
    f.text(580, 150, 'says what happened', 't-small t-accent')
    return f


def number_readings() -> Fig:
    f = Fig('nr', 720, 200, 'The written form 1,250 has two readings, 1250 and 1.25. The honest result is ambiguous until context decides.')
    f.raw('<rect x="0" y="62" width="150" height="76" rx="8" class="box"/>')
    f.text(16, 86, 'written', 't-small')
    f.text(16, 122, '1,250', 't-big')
    f.arrow('M150 92 L214 54')
    f.arrow('M150 108 L214 146')
    f.box(218, 18, 230, 68, 'box-soft', '1250', ('comma groups thousands', 't-small'))
    f.box(218, 114, 230, 68, 'box-soft', '1.25', ('comma is a decimal mark', 't-small'))
    f.arrow('M448 54 L500 90', 'accent')
    f.arrow('M448 146 L500 110', 'accent')
    f.box(504, 54, 216, 92, 'box-accent', 'Ambiguous', ('confirms nothing,', 't-small'), ('contradicts nothing', 't-small'))
    return f


def coupling() -> Fig:
    f = Fig('cp', 720, 228, 'Before: three callers keep three different copies of one list. After: the callers share one list and each is checked again.')
    callers = ['Sentence split', 'Fact IDs', 'Number check']
    lists = ['e.g. · i.e. · Dr.', 'e.g. · Dr. · Fig.', 'Dr. · z. B.']
    f.text(0, 14, 'Before', 't-small')
    f.text(400, 14, 'After', 't-small')
    for n, (c, l) in enumerate(zip(callers, lists)):
        y = 28 + n * 66
        f.raw(f'<rect x="0" y="{y}" width="150" height="52" rx="8" class="box"/>')
        f.text(16, y + 31, c, 't-label')
        f.raw(f'<line x1="150" y1="{y + 26}" x2="170" y2="{y + 26}" class="ln"/>')
        f.raw(f'<rect x="170" y="{y + 6}" width="176" height="40" rx="6" class="box-soft"/>')
        f.text(184, y + 31, l, 't-small')
        f.raw(f'<rect x="400" y="{y}" width="160" height="52" rx="8" class="box"/>')
        f.text(416, y + 23, c, 't-label')
        f.text(416, y + 42, '✓ checked again', 't-small t-accent')
        f.arrow(f'M560 {y + 26} L604 {94 + n * 12}', 'accent')
    f.raw('<line x1="372" y1="8" x2="372" y2="220" class="rule"/>')
    f.box(608, 74, 112, 72, 'box-accent', 'One list', ('shared', 't-small'))
    return f


def stop_flow() -> Fig:
    f = Fig('sf', 720, 262, 'Before: the stop request reaches a web process that does not run the job. After: it goes through a shared store, and the worker that owns the job reads it.')
    for row, y in (('Before', 24), ('After', 152)):
        f.text(0, y - 8, row, 't-small')
        f.box(0, y, 124, 68, 'box-soft', 'Browser', ('clicks Stop', 't-small'))
        f.arrow(f'M124 {y + 34} H160')
    f.box(164, 24, 180, 68, 'box', 'Web process', ('map of jobs: empty', 't-small'))
    f.text(164, 112, 'answers: stopped', 't-signal')
    f.raw('<line x1="344" y1="58" x2="546" y2="58" class="ln-dashed"/>')
    f.text(445, 63, '×', 't-label t-signal', 'middle')
    f.box(546, 24, 174, 68, 'box-signal', 'Worker process', ('job continues', 't-signal'))
    f.box(164, 152, 180, 68, 'box', 'Web process', ('writes stop:job-42', 't-small'))
    f.arrow('M344 186 H376')
    f.box(380, 152, 130, 68, 'box-soft', 'Shared store', ('stop:job-42', 't-small'))
    f.arrow('M510 186 H542', 'accent')
    f.box(546, 152, 174, 68, 'box-accent', 'Worker process', ('reads it, stops', 't-accent'))
    f.text(164, 242, 'answers: stop requested', 't-accent')
    return f


def tenant_flow() -> Fig:
    f = Fig('tf', 720, 214, 'A request takes its tenant from the session, one query layer adds the tenant filter, jobs carry their tenant, and each tenant has its own key.')
    f.box(0, 20, 150, 72, 'box-soft', 'Request', ('session: tenant A', 't-small'))
    f.arrow('M150 56 H182')
    f.box(186, 20, 170, 72, 'box', 'Tenant rule', ('from the session', 't-small'))
    f.arrow('M356 56 H388')
    f.box(392, 20, 160, 72, 'box-accent', 'Query layer', ('adds tenant = A', 't-small'))
    f.arrow('M552 56 H584', 'accent')
    f.raw('<rect x="588" y="12" width="132" height="190" rx="10" class="box"/>')
    f.text(604, 34, 'Database', 't-small')
    f.raw('<rect x="600" y="44" width="108" height="66" rx="6" class="box-accent"/>')
    f.text(612, 70, 'Tenant A', 't-label')
    f.text(612, 92, 'key A', 't-small t-accent')
    f.raw('<rect x="600" y="122" width="108" height="66" rx="6" class="box-dashed"/>')
    f.text(612, 148, 'Tenant B', 't-small')
    f.text(612, 170, 'key B', 't-small')
    f.arrow('M75 92 V160 H182')
    f.box(186, 126, 170, 72, 'box-soft', 'Job queue', ('carries tenant A', 't-small'))
    f.arrow('M356 162 H388')
    f.box(392, 126, 160, 72, 'box', 'Worker', ('uses that ID only', 't-small'))
    f.arrow('M472 126 V96')
    return f


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {'fails-loud': fails_loud, 'unseen-data': unseen_data, 'unknown-states': unknown_states,
               'number-readings': number_readings, 'coupling': coupling, 'stop-flow': stop_flow, 'tenant-flow': tenant_flow}
    for name, make in figures.items():
        (OUT / f'{name}.svg').write_text(make().svg(), encoding='utf-8')
    print(f'drew {len(figures)} figures into {OUT}')


if __name__ == '__main__':
    main()
