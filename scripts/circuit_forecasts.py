"""Estimate a linked Supreme Court decision in the next 730 days, from the
perspective of the circuit decision date. Rebuild after build_circuits.py --index.

No network or private caches. Only use years with a complete follow-up window
by January 1 of each forecast year. Earlier opinions are selectively indexed.
"""
import datetime as dt
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'docs' / 'data'
START = 2010
DAYS = 730
PRIOR = 100


def read(path):
    text = path.read_text(encoding='utf-8').strip()
    separator = ']=' if text.startswith('window.CIRCUIT_IX=') else '='
    return json.loads(text.split(separator, 1)[1].removesuffix(';'))


def group(entry, dates):
    # Ignore unresolved and future citations. The circuit index stores up to 12.
    n = sum(1 for i in set(entry.get('sc', [])) if dates.get(i) and dates[i] <= entry['d'])
    return (3 if entry.get('cn') else 0) + (n >= 5) + (n >= 10)


def outcome(entry, dates, asof):
    day = dt.date.fromisoformat(entry['d'])
    if day.year < START or (asof - day).days < DAYS:
        return None
    if not entry.get('rv'):
        return 0
    decided = dates.get(entry['rv'][0])
    if not decided or decided <= entry['d']:
        return None
    return int((dt.date.fromisoformat(decided) - day).days <= DAYS)


def fit(rows, year):
    last = year - 3
    counts = [[0, 0] for _ in range(6)]
    for y, g, hit in rows:
        if START <= y <= last:
            counts[g][0] += 1
            counts[g][1] += hit
    total = sum(n for n, _ in counts)
    hits = sum(h for _, h in counts)
    base = hits / total
    groups = [dict(n=n, hits=h, p=(h + PRIOR * base) / (n + PRIOR)) for n, h in counts]
    return dict(last=last, n=total, hits=hits, base=base, groups=groups)


def evaluate(rows, years):
    predictions = []
    for year in years:
        model = fit(rows, year)
        predictions.extend((hit, model['groups'][g]['p'], model['base'])
                           for y, g, hit in rows if y == year)
    n = len(predictions)

    def score(which):
        pairs = [(row[0], row[which]) for row in predictions]
        return dict(expected=sum(p for h, p in pairs),
                    brier=sum((p - h) ** 2 for h, p in pairs) / n,
                    logLoss=-sum(math.log(p if h else 1 - p) for h, p in pairs) / n)

    return dict(first=years[0], last=years[-1], n=n, hits=sum(r[0] for r in predictions),
                model=score(1), baseline=score(2))


def build():
    ci = read(DATA / 'circuits.js')
    asof = dt.date.fromisoformat(ci['updated'])
    year = asof.year
    dates = {c['id']: c.get('dec') for c in read(DATA / 'scotus.js')['cases']}
    rows, recent = [], []
    seen = set()
    for court, info in ci['courts'].items():
        for y, count in info['y'].items():
            if int(y) < START:
                continue
            entries = read(DATA / 'circuit-index' / f'{court}-{y}.js')
            if len(entries) != count:
                raise ValueError(f'Incomplete circuit index: {court}-{y}')
            for e in entries:
                key = court, str(e['i'])
                if key in seen or not e['d'].startswith(y + '-') or e['d'] > ci['updated']:
                    raise ValueError(f'Invalid decision {key}: {e["d"]}')
                seen.add(key)
                g = group(e, dates)
                if int(y) == year and not e.get('rv'):
                    recent.append((g, e['d'], court, e['i']))
                hit = outcome(e, dates, asof)
                if hit is not None:
                    rows.append((int(y), g, hit))
    test = evaluate(rows, range(year - 5, year - 2))
    models = {y: fit(rows, y) for y in (year - 1, year)}
    current = models[year]['groups']
    recent.sort(key=lambda r: (current[r[0]]['p'], r[1], r[2], str(r[3])), reverse=True)
    # The home page already loads these year files. Resolve names from there
    # and omit superseded records instead of duplicating stale case metadata.
    return dict(updated=ci['updated'], days=DAYS, prior=PRIOR, models=models,
                test=test, examples=recent[:12])


if __name__ == '__main__':
    result = build()
    (DATA / 'circuit-forecasts.js').write_text(
        'window.CIRCUIT_FORECASTS=' + json.dumps(result, separators=(',', ':')) + ';', encoding='utf-8')
    print(json.dumps(result['test'], indent=2))
