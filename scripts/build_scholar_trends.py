"""Rebuild citation trends from published art shards. No network or raw text needed."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import re

DATA = Path(__file__).resolve().parents[1] / "docs/data"


def read(name):
    return json.loads((DATA / name).read_text(encoding="utf8").split("=", 1)[1].strip().rstrip(";"))


def shards():
    records = {}
    for era in read("ft-index.js")["art"]:
        data = (DATA / "ft" / f"art-{era}.js").read_text(encoding="utf8")
        part = json.loads(data.split("Object.assign(window.FT_ART,", 1)[1].strip().removesuffix(");"))
        if records.keys() & part.keys():
            raise ValueError("Article in multiple full-text shards")
        records.update(part)
    return records


def build(articles, records, info, end):
    eligible = {a["id"]: a for a in articles if a.get("y") and not (a.get("rv") or a.get("cx"))}
    forward = {(s, t) for s, r in records.items() for t, _ in r.get("a", [])}
    reverse = {(s, t) for t, r in records.items() for s in r.get("b", [])}
    if forward != reverse:
        raise ValueError(f"Inconsistent citation shards: {len(forward ^ reverse)} unmatched links")
    sources = {s for s, r in records.items() if s in eligible and "n" in r}
    coverage = Counter(eligible[s]["y"] for s in sources)
    edges = [(s, t) for s, t in sorted(forward) if s in sources and t in eligible and s != t
             and eligible[t]["y"] <= eligible[s]["y"]]
    # Explicit IDs prevent silently reassigning edges when the article catalog changes order.
    ids = sorted({i for pair in edges for i in pair})
    indexes = {v: i for i, v in enumerate(ids)}
    links = defaultdict(list)
    totals = Counter()
    people = {}
    for i in ids:
        for name in eligible[i].get("a", []):
            key = " ".join(re.sub(r"[.,]", "", name.lower()).split())
            oid = info.get(key, {}).get("o")
            if oid and re.fullmatch(r"A\d+", oid):
                people[key] = oid
    for s, t in edges:
        links[indexes[t]].append(indexes[s])
        totals[eligible[s]["y"]] += 1
    periods = [sum(coverage[y] for y in range(last - 2, last + 1)) for last in [end-3, end]]
    rising = []
    if all(periods):
        for target, citing in links.items():
            if eligible[ids[target]]["y"] >= end - 5:
                continue
            years = [eligible[ids[i]]["y"] for i in citing]
            old, new = (sum(last - 2 <= y <= last for y in years) for last in (end-3, end))
            gain = new * periods[0] - old * periods[1]
            if new >= 5 and gain > 0:
                rising.append([target, old, new])
        rising.sort(key=lambda row: (row[1] * periods[1] - row[2] * periods[0], -row[2], row[0]))
    return dict(ids=ids, links=links, annual=[[y, coverage[y], totals[y]] for y in sorted(coverage)],
                people=people, end=end, periods=periods, rising=rising)


if __name__ == "__main__":
    result = build(read("../../site-data/articles/articles.js")["articles"], shards(), read("author-info.js"), date.today().year - 1)
    (DATA / "scholar-trends.js").write_text(
        "window.SCHOLAR_TRENDS=" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf8")
    print(sum(r[2] for r in result["annual"]), "links,", len(result["links"]), "targets,",
          len(result["rising"]), "rising,", result["periods"], "window totals")
