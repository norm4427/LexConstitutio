"""Build the local state materials reader from reviewed official-source batches."""
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "data/raw/state-materials"
OUTPUT = ROOT / "docs/data/state-materials"
STATES = set("al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy dc".split())
KINDS = {"civil", "criminal", "appellate", "evidence", "ag"}
REPORTER = re.compile(r"\b(\d+)\s+U\.?\s*S\.?\s+(\d+)\b")
USC = re.compile(r"\b\d{1,2}\s+U\.?\s*S\.?\s*C\.?\s*§?\s*\d+[a-zA-Z]*(?:[-–]\d+[a-zA-Z]*)*\b(?:\(\w{1,6}\))*")


def case_map(rows):
    matches = defaultdict(set)
    for key, _, citation, *_ in rows:
        m = REPORTER.fullmatch(citation or "")
        if m:
            matches[m.groups()].add(key)
    return {k: next(iter(v)) for k, v in matches.items() if len(v) == 1}


def required(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {key}")
    return value.strip()


def host(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or "\\" in url or re.search(r"\s", url)):
        raise ValueError("Expected an official HTTPS URL")
    return parsed.hostname


def collect(batches, cases):
    groups = defaultdict(dict)
    for batch in batches:
        state, kind = batch["state"], batch["kind"]
        if state not in STATES or kind not in KINDS:
            raise ValueError("Unknown state or collection")
        if batch.get("reuse") != "approved" or batch.get("official") is not True:
            raise ValueError("Official origin and reuse must be reviewed before import")
        terms = required(batch, "terms")
        host(terms)
        source = host(required(batch, "site"))
        credit = required(batch, "credit")
        checked = date.fromisoformat(required(batch, "reviewed")).isoformat()
        for row in batch["documents"]:
            if kind == "ag" and row.get("constitutional") is not True:
                continue
            key = required(row, "id")
            group = groups[state + "-" + kind]
            if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", key) or key in group:
                raise ValueError(f"Invalid or duplicate document id {key}")
            url = required(row, "url")
            if host(url) != source:
                raise ValueError("Document outside approved source")
            body = required(row, "text")
            cites = {m.group(): "#/case/" + cases[m.groups()] for m in REPORTER.finditer(body)
                     if m.groups() in cases}
            for label, route in row.get("links", {}).items():
                if not label.strip() or label not in body or not re.fullmatch(
                        r"#/(?:code|case|circuit)/[a-zA-Z0-9_-]+(?:/[\w.():-]+)+", route):
                    raise ValueError("Expected an exact citation and internal reader link")
                cites[label] = route
            group[key] = dict(title=required(row, "title"), number=required(row, "number"),
                              date=date.fromisoformat(required(row, "date")).isoformat(),
                              text=body, url=url, credit=credit, terms=terms, reviewed=checked,
                              cites=cites, statutes=sorted(set(USC.findall(body)) - cites.keys()))
    return groups


def write_js(name, target, value):
    payload = json.dumps(value, ensure_ascii=True, separators=(",", ":"))
    (OUTPUT / f"{name}.js").write_text(f"window.{target}={payload};\n", encoding="utf8")


def main():
    files = sorted(INPUT.glob("*.json"))
    if not files:
        raise SystemExit("No reviewed state materials. Existing output unchanged.")
    raw = (ROOT / "docs/data/caseindex.js").read_text(encoding="utf8")
    cases = case_map(json.loads(raw.split("=", 1)[1].strip().rstrip(";"))["n"])
    groups = collect((json.loads(p.read_text(encoding="utf8")) for p in files), cases)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    index = {}
    for name, docs in sorted(groups.items()):
        state, kind = name.split("-")
        index.setdefault(state, {})[kind] = len(docs)
        write_js(name, "STATE_DOCS_" + state + "_" + kind, docs)
    for file, kind in [("ag-links", "opinions"), ("rules-a-links", "rules"), ("rules-z-links", "rules")]:
        links = json.loads((ROOT / "data" / (file + ".json")).read_text(encoding="utf8"))
        for state, url in links.items():
            if state not in STATES or kind in index.get(state, {}):
                raise ValueError(f"Invalid or duplicate state link: {state} {kind}")
            host(url)
            index.setdefault(state, {})[kind] = url
    write_js("index", "STATE_MATERIALS", index)
    print({k: sum(v.get(k, 0) for v in index.values()) for k in sorted(KINDS)})


if __name__ == "__main__":
    main()
