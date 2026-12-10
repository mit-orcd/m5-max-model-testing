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
    for suite in ('framing', 'framing-brutal', 'perf', 'concurrency'):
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

def top_coding_coverage(results):
    """Use the published ranking and its validated headline fields."""
    csv_path = results / 'csv' / 'models.csv'
    if not csv_path.exists():
        return ''
    with csv_path.open() as handle:
        leaders = list(csv.DictReader(handle))[:13]
    rows = []
    for rank, model in enumerate(leaders, start=1):
        t = model['target']
        folder = results / 'framing-brutal'
        runs = [p for p in folder.glob('*.json') if json.loads(p.read_text())['target'] == t]
        levels = set()
        for path in (results / 'concurrency').glob(t + '-*.json'):
            run = json.loads(path.read_text())
            if run.get('target') == t:
                levels.update(row['level'] for row in run['levels'])
        quality_path = results / 'pinned' / f'{t}-quality.json'
        if not quality_path.is_file():
            quality_path = results / quality_path.name
        probes = 'Missing'
        if model['quality_total'] == '18':
            probes = f"{model['quality_passed']}/18"
            if quality_path.is_file():
                href = html.escape(quality_path.relative_to(results).as_posix(), quote=True)
                probes = f"<a href='{href}'>{probes}</a>"
        framing = ("<a href='framing.html#transfer'>Results</a>" if runs else 'Missing')
        ppl = model.get('ppl_wikitext') or 'Missing'
        cells = (rank, html.escape(model['name']), f"{model['coding_passed']}/{model['coding_total']}",
                 probes, framing, ppl, ', '.join(map(str, sorted(levels))) or 'Missing')
        rows.append('<tr>' + ''.join(f'<td>{cell}</td>' for cell in cells) + '</tr>')
    return ("<h2 id='top13'>Top 13 by coding score</h2><p>Models are ordered by their pass rate "
            "across the seven core coding and research suites. The additional tests below do "
            "not change that ranking.</p><table><tr><th>Rank</th><th>Model</th><th>Core score</th>"
            "<th>Basic quality (6 probes × 3 trials)</th><th>Brutal prompt framing</th><th>WikiText-2 perplexity</th>"
            "<th>Concurrent requests tested</th></tr>" + ''.join(rows) + '</table>')


def render(results, names, load):
    headers = ['Model', 'Core suites', 'Brutal suites', 'Repair suites', 'Speed',
               'Framing', 'Brutal framing', 'Generated-code speed', 'Concurrency', 'Operations',
               'Basic quality', 'Perplexity']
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
        for suite in ('framing','framing-brutal','perf','concurrency'):
            paths=[p for p in sorted((results/suite).glob('*.json'))
                   if json.loads(p.read_text()).get('target') == target]
            cells.append('<br>'.join(f"<a href='{p.relative_to(results).as_posix()}'>{p.stem}</a>" for p in paths) or 'Not run')
        ops=[(p,d) for p,d in operations(results) if p.stem == target]
        if not ops and target == 'laguna':
            # Laguna XS 2.1 has a distinct operations alias. Match the recorded GGUF.
            core = load(results, 'laguna-ceval') or []
            model_path = (core[0]['harness']['server']['model_path'] if core else '')
            ops = [(p, d) for p, d in operations(results) if p.stem == 'laguna21' and model_path
                   and d.get('fingerprint', {}).get('server', {}).get('model_path', '').split('/')[-1]
                   == model_path.split('/')[-1]]
        cells.append('<br>'.join(f"<a href='models-operations.html#{p.parent.name}-{p.stem}'>{len(d['attempts'])} attempts — {'complete' if d['complete'] else 'incomplete'}</a>" for p,d in ops) or 'Not run')
        quality = results / 'pinned' / f'{target}-quality.json'
        if not quality.is_file():
            quality = results / quality.name
        cells.append(f"<a href='{quality.relative_to(results)}'>Probe results</a>" if quality.is_file() else 'Not run')
        files = [results / f'{target}-{suffix}.txt' for suffix in ('wikitext-perplexity', 'perplexity')]
        cells.append('<br>'.join(f"<a href='{p.name}'>Run log</a>" for p in files if p.is_file()) or 'Not run')
        records.append(cells)
    return ("<h1>All models and test coverage</h1><p>Every model with saved results is listed, including operations-only models. Not run means no saved result; it is not a zero score. Legacy results remain linked but do not enter comparable coding charts. Operations scores are separate from coding scores.</p>"
            + top_coding_coverage(results) + '<h2>All models</h2>'
            + '<div style="overflow-x:auto"><table><tr>' + ''.join(f'<th>{h}</th>' for h in headers)
            + '</tr>' + ''.join('<tr>'+''.join(f'<td>{c}</td>' for c in row)+'</tr>' for row in records) + '</table></div>')


def framing_transfer_table(results, names):
    rows = []
    for path in sorted((results / 'framing-brutal').glob('*.json')):
        doc = json.loads(path.read_text())
        t = doc['target']
        cells = []
        for key in ('bare', 'user_expert', 'model_persona', 'think'):
            condition = doc['conditions'][key]
            cells.append(f"<td>{condition['passed']}/{condition['total']}</td>")
        link = html.escape(path.relative_to(results).as_posix(), quote=True)
        rows.append(f"<tr><th>{html.escape(names.get(t, t))}</th>{''.join(cells)}"
                    f"<td><a href='{link}'>Every task and trial</a></td></tr>")
    if not rows:
        return ''
    return ("<h2 id='transfer'>Prompt framing on brutal coding tasks</h2>"
            "<p>Each column changes the wording of the same six C, Python and Bash tasks. "
            "Scores count correct answers across four trials per task at temperature 0.7. "
            "<a href='charts.html#framing-brutal'>Chart</a> · "
            "<a href='csv/framing-brutal.csv'>Trial CSV</a></p>"
            "<table><tr><th>Model</th><th>Original prompt</th><th>User claims expertise</th>"
            "<th>Model given an expert role</th><th>Think carefully</th><th>Evidence</th></tr>"
            + ''.join(rows) + '</table>')
