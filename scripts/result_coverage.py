"""Discover saved results and expose missing benchmark coverage explicitly."""
import csv
import html
import json

SUFFIXES = ('ceval', 'chard', 'python', 'pyhard', 'bash', 'shhard', 'research',
            'brutal-c', 'brutal-python', 'brutal-bash', 'repair', 'repair-python',
            'repair-bash', 'speed', 'quality')

def discover(results):
    targets = set()
    for folder in (results, results / 'pinned'):
        for path in folder.glob('*.json'):
            for suffix in sorted(SUFFIXES, key=len, reverse=True):
                if path.stem.endswith('-' + suffix):
                    targets.add(path.stem[:-len(suffix)-1]); break
    for path, _ in operations(results):
        targets.add(path.stem)
    for suite in ('framing', 'perf', 'concurrency'):
        for path in (results / suite).glob('*.json'):
            doc = json.loads(path.read_text())
            if doc.get('target'): targets.add(doc['target'])
    return sorted(targets)

def operations(results):
    rows = []
    for path in sorted((results / 'operations').glob('*/*.json')):
        doc = json.loads(path.read_text())
        if doc.get('suite') == 'operations': rows.append((path, doc))
    return rows

def render(results, names, load):
    headers = ['Model', 'Core suites', 'Brutal suites', 'Repair suites', 'Speed',
               'Framing', 'Generated-code speed', 'Concurrency', 'Operations']
    records = []
    for target in discover(results):
        cells = [html.escape(names.get(target, target))]
        for suites in [('ceval','chard','python','pyhard','bash','shhard','research'),
                       ('brutal-c','brutal-python','brutal-bash'),
                       ('repair','repair-python','repair-bash'), ('speed',)]:
            links=[]
            for suite in suites:
                path = results / 'pinned' / f'{target}-{suite}.json'
                if not path.exists(): path = results / f'{target}-{suite}.json'
                if path.exists():
                    status = 'comparable' if load(results, f'{target}-{suite}') else 'legacy/profile differs'
                    links.append(f"<a href='{path.relative_to(results).as_posix()}'>{suite}: {status}</a>")
            cells.append('<br>'.join(links) or 'Not run')
        for suite in ('framing','perf','concurrency'):
            paths=[p for p in sorted((results/suite).glob('*.json'))
                   if json.loads(p.read_text()).get('target') == target]
            cells.append('<br>'.join(f"<a href='{p.relative_to(results).as_posix()}'>{p.stem}</a>" for p in paths) or 'Not run')
        ops=[(p,d) for p,d in operations(results) if p.stem == target]
        cells.append('<br>'.join(f"<a href='models-operations.html#{p.parent.name}-{target}'>{len(d['attempts'])} attempts — {'complete' if d['complete'] else 'incomplete'}</a>" for p,d in ops) or 'Not run')
        records.append(cells)
    return ("<h1>All models and test coverage</h1><p>Every model with saved results is listed, including operations-only models. Not run means no saved result; it is not a zero score. Legacy results remain linked but do not enter comparable coding charts. Operations scores are separate from coding scores.</p>"
            + '<div style="overflow-x:auto"><table><tr>' + ''.join(f'<th>{h}</th>' for h in headers)
            + '</tr>' + ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>' for row in records) + '</table></div>')
