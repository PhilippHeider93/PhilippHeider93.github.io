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


def effort_range() -> Fig:
    f = Fig('er', 720, 234, 'Illustrative output tokens per verdict for four effort settings: no setting mean 70, range 35 to 150; automatic 60, 35 to 115; '
            'automatic with low effort 45, 40 to 50; automatic with medium effort 70, 40 to 130. Every call of each setting was correct.')
    x0, scale = 230, 470 / 160
    f.text(0, 14, 'Output tokens per verdict \u00b7 illustrative values \u00b7 all correct', 't-small')
    for t in (0, 40, 80, 120, 160):
        x = x0 + t * scale
        f.raw(f'<line x1="{x:.1f}" y1="30" x2="{x:.1f}" y2="206" class="rule"/>')
        f.text(round(x, 1), 226, str(t), 't-small', 'middle')
    rows = [('No setting', 70, 35, 150), ('Automatic', 60, 35, 115), ('Automatic, low', 45, 40, 50), ('Automatic, medium', 70, 40, 130)]
    for i, (label, mean, lo, hi) in enumerate(rows):
        y = 52 + i * 46
        best = label == 'Automatic, low'
        f.text(0, y, label, 't-label')
        f.text(0, y + 18, f'mean {mean} \u00b7 {lo} to {hi}', 't-small t-accent' if best else 't-small')
        f.raw(f'<line x1="{x0 + lo * scale:.1f}" y1="{y - 5}" x2="{x0 + hi * scale:.1f}" y2="{y - 5}" '
              f'class="{"ln-accent" if best else "ln"}" stroke-linecap="round"/>')
        f.raw(f'<circle cx="{x0 + mean * scale:.1f}" cy="{y - 5}" r="5.5" class="{"dot-accent" if best else "dot-muted"}"/>')
    return f


def cache_layout() -> Fig:
    f = Fig('cl', 720, 200, 'Two ways to order one request. Stable parts first: the cache reads everything up to the changing state. '
            'Changing part first: the cache stops at the first message, and nothing is read.')
    parts = [('System prompt', 130), ('Tools', 70), ('History 1', 84), ('History 2', 84), ('History 3', 84), ('State, budget', 118), ('New message', 106)]
    def row(y: int, order: list, cached: int, title: str, note: str, note_cls: str) -> None:
        f.text(0, y - (34 if cached else 16), title, 't-small')
        x = 0
        for n, (name, w) in enumerate(order):
            cls = 'box-accent' if n < cached else ('box-dashed' if n == 0 else 'box-soft')
            f.raw(f'<rect x="{x}" y="{y}" width="{w}" height="46" rx="6" class="{cls}"/>')
            f.text(x + w / 2, y + 28, name, 't-small', 'middle')
            x += w + 4
        if cached:
            end = sum(w + 4 for _, w in order[:cached]) - 4
            f.raw(f'<path d="M0 {y - 8} V{y - 14} H{end} V{y - 8}" class="ln-accent"/>')
        f.text(0 if not cached else 0, y + 68, note, note_cls)
    row(44, parts, 5, 'Stable parts first', '', '')
    f.text(0, 18 + 14, '', '')
    f.text(250, 24, 'read from the cache', 't-small t-accent', 'middle')
    f.text(612, 24, 'sent new', 't-small', 'middle')
    changing_first = [parts[5], parts[0], parts[1], parts[2], parts[3], parts[4], parts[6]]
    row(140, changing_first, 0, 'The part that changes first', 'the first message changed, so the cache reads nothing', 't-small')
    return f


def retry_layers() -> Fig:
    f = Fig('rl', 720, 236, 'Before: my retry layer wrapped the library retries, so the attempts multiply: three tries in each layer send nine requests. '
            'After: one shared limit for each tenant, and only the library retries, as the server asks.')
    for row, y in (('Before', 26), ('After', 146)):
        f.text(0, y - 10, row, 't-small')
        f.arrow(f'M150 {y + 34} H178')
        f.arrow(f'M352 {y + 34} H380')
        f.arrow(f'M544 {y + 34} H572', 'signal' if row == 'Before' else 'accent')
    f.box(0, 26, 150, 68, 'box-soft', 'One call', ('from a job', 't-small'))
    f.box(182, 26, 170, 68, 'box', 'My retry layer', ('tries again', 't-small'))
    f.box(384, 26, 160, 68, 'box', 'Library retry', ('tries again', 't-small'))
    f.box(576, 26, 144, 68, 'box-signal', 'Provider', ('3 \u00d7 3 = 9 requests', 't-small t-signal'))
    f.box(0, 146, 150, 68, 'box-soft', 'Tenant A', ('all its calls', 't-small'))
    f.box(182, 146, 170, 68, 'box-accent', 'Shared limit', ('a few in flight', 't-accent'))
    f.box(384, 146, 160, 68, 'box', 'Library retry', ('waits as asked', 't-small'))
    f.box(576, 146, 144, 68, 'box-accent', 'Provider', ('less load', 't-accent'))
    return f


def factory() -> Fig:
    f = Fig('sw', 720, 236, 'I decide and approve. A coordinator plans and assigns work to several lanes. Each change gets a blind review, '
            'changes ship together in a release train, and nothing reaches production without my go.')
    f.box(0, 16, 150, 68, 'box-accent', 'Me', ('decide, approve', 't-small'))
    f.box(0, 140, 150, 76, 'box', 'Coordinator', ('plans, assigns,', 't-small'), ('collects', 't-small'))
    f.arrow('M60 136 V88')
    f.arrow('M90 88 V136', 'accent')
    f.text(54, 116, 'questions', 't-small', 'end')
    f.text(96, 116, 'decisions', 't-small t-accent')
    for n, label in enumerate(('Lane 1', 'Lane 2', 'Lane n')):
        y = 128 + n * 34
        f.raw(f'<rect x="180" y="{y}" width="160" height="28" rx="6" class="box-soft"/>')
        f.text(192, y + 19, f"{label} + handover", 't-small')
    f.arrow('M150 178 H176')
    f.arrow('M340 178 H366')
    f.box(370, 140, 160, 76, 'box', 'Blind review', ('reads only', 't-small'), ('the change', 't-small'))
    f.arrow('M530 178 H566')
    f.box(570, 140, 150, 76, 'box', 'Release train', ('full suite,', 't-small'), ('one time', 't-small'))
    f.box(570, 16, 150, 68, 'box-accent', 'Production', ('only with my go', 't-small t-accent'))
    f.arrow('M645 136 V88', 'accent')
    f.raw('<path d="M150 50 H566" class="ln-dashed"/>')
    f.text(358, 44, 'go for each release', 't-small t-accent', 'middle')
    return f


def delivery() -> Fig:
    f = Fig('dl', 720, 244, 'Check: a local runner tests each pull request merged with its target; the result is success, failure, error or no status, '
            'and no status means not checked. Deploy: only the verified head of main, and done only when production reports it.')
    f.text(0, 12, 'Check', 't-small')
    f.box(0, 22, 124, 68, 'box-soft', 'Pull request', ('from a lane', 't-small'))
    f.arrow('M124 56 H150')
    f.box(154, 22, 164, 68, 'box', 'Local runner', ('merged with target', 't-small'))
    f.arrow('M318 56 H340')
    chips = [('success', 'box-accent', 't-small t-accent'), ('failure: the change', 'box', 't-small'),
             ('error: the runner', 'box', 't-small'), ('no status: not checked', 'box-dashed', 't-small t-signal')]
    for n, (label, cls, tcls) in enumerate(chips):
        x, y = 344 + (n % 2) * 190, 22 + (n // 2) * 38
        f.raw(f'<rect x="{x}" y="{y}" width="184" height="30" rx="6" class="{cls}"/>')
        f.text(x + 10, y + 20, label, tcls)
    f.text(0, 136, 'Deploy', 't-small')
    f.box(0, 146, 124, 76, 'box-soft', 'Main branch', ('merge \u2260', 't-small'), ('deploy', 't-small'))
    f.arrow('M124 184 H150')
    f.box(154, 146, 164, 76, 'box', 'Deploy script', ('only the verified', 't-small'), ('head of main', 't-small'))
    f.arrow('M318 184 H340', 'accent')
    f.box(344, 146, 184, 76, 'box-accent', 'Production', ('reports the new ID,', 't-small t-accent'), ('uptime climbs', 't-small t-accent'))
    f.arrow('M528 184 H550')
    f.box(554, 146, 166, 76, 'box', 'Record', ('deploy recorded', 't-small'), ('on the code host', 't-small'))
    return f


def follow_vs_right() -> Fig:
    f = Fig('fr', 720, 262, 'Illustrative values for one model and its successor. Claims with a source mark: older model 96 of 100, '
            'newer model 76 of 100. Sentences that their source fully supports: older model 70 of 100, newer model 90 of 100.')
    x0, scale = 150, 520 / 100
    f.text(0, 14, 'Share of sentences, illustrative values \u00b7 teal marks the better value of each measure', 't-small')
    for t in (0, 25, 50, 75, 100):
        x = x0 + t * scale
        f.raw(f'<line x1="{x:.1f}" y1="34" x2="{x:.1f}" y2="236" class="rule"/>')
        f.text(round(x, 1), 254, f'{t} %', 't-small', 'middle')
    groups = [('Claims with a source mark', [('Older model', 96), ('Newer model', 76)]),
              ('Sentences fully supported', [('Older model', 70), ('Newer model', 90)])]
    y = 52
    for title, rows in groups:
        f.text(x0, y, title, 't-label')
        best = max(v for _, v in rows)
        for label, v in rows:
            y += 26
            f.text(0, y + 5, label, 't-small')
            cls = 'dot-accent' if v == best else 'dot-muted'
            f.raw(f'<rect x="{x0}" y="{y - 9}" width="{v * scale:.1f}" height="16" rx="3" class="{cls}"/>')
            f.text(round(x0 + v * scale + 8, 1), y + 5, f'{v}', 't-small t-accent' if v == best else 't-small')
        y += 46
    return f


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    figures = {'fails-loud': fails_loud, 'unseen-data': unseen_data, 'unknown-states': unknown_states,
               'number-readings': number_readings, 'coupling': coupling, 'stop-flow': stop_flow, 'tenant-flow': tenant_flow,
               'effort-range': effort_range, 'cache-layout': cache_layout, 'retry-layers': retry_layers,
               'factory': factory, 'delivery': delivery, 'follow-vs-right': follow_vs_right}
    for name, make in figures.items():
        (OUT / f'{name}.svg').write_text(make().svg(), encoding='utf-8')
    print(f'drew {len(figures)} figures into {OUT}')


if __name__ == '__main__':
    main()
