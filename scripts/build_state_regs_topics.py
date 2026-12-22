"""Build docs/data/state-regs-topics.json, the topics behind "Compare states" (#/code/regs/compare).

Reads scripts/state_regs_topics.txt (topics picked by hand) and looks up every rule in the published
lists of each state (regs/<st>/toc.json and find.json on R2), so headings are always the state's own.
Stops with a list if a rule no longer matches anything, which means a state renumbered.

    python3 scripts/build_state_regs_topics.py            build
    python3 scripts/build_state_regs_topics.py --show     also print what each line found
"""
import datetime, fnmatch, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
R2 = "https://opinions.lexconstitutio.com/regs/"
SRC = ROOT / "scripts/state_regs_topics.txt"
OUT = ROOT / "docs/data/state-regs-topics.json"
CACHE = ROOT / "data/raw/state_regs_lists"


def get(st, name):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{st}.{name.replace('/', '.')}"
    if not f.exists() or datetime.datetime.now().timestamp() - f.stat().st_mtime > 6 * 3600:
        subprocess.run(["curl", "-sSf", "--compressed", "-A", "legal-research-index/1.0", "-o", str(f), R2 + st + "/" + name], check=True)
    return json.loads(f.read_text(encoding="utf-8"))


class State:
    def __init__(self, st):
        self.st = st
        self.chapters = {}
        for group, rows in get(st, "toc.json"):
            for r in rows:
                if r[2]:
                    self.chapters[r[0]] = (r[1], r[2])
        self.sections = {}
        for num, head, ch in get(st, "find.json"):
            self.sections.setdefault(ch, []).append((num, head))

    def part(self, chap, got):
        """the state's own heading over a run of sections, when the run starts right under a telling one"""
        for s in get(self.st, "ch/" + re.sub(":", "-", chap).replace(" ", "%20") + ".json")["s"]:
            if s[0] == got[0][0]:
                head = s[4].split(" · ")[0]
                if not head or re.match(r"general prov|part ", head, re.I):
                    return ""
                small = {"of", "for", "and", "the", "in", "to", "or"}
                return " ".join(w if w in small and i else w[:1].upper() + w[1:] for i, w in enumerate(head.lower().split())) if head.isupper() else head
        return ""

    def find(self, rule):
        """[[chapter, heading, count, first section, last section]], the last two only for chosen sections"""
        chap, _, want = rule.partition("@")
        if want:
            if chap not in self.chapters:
                return []
            got = [s for s in self.sections.get(chap, []) if re.search(want, s[0] + " " + s[1])]
            if len(got) > 6:
                return [[chap, self.part(chap, got) or self.chapters[chap][0], len(got), got[0][0], got[-1][0]]]
            return [[chap, h or self.chapters[chap][0], 1, n, n] for n, h in got]
        names = [c for c in self.chapters if fnmatch.fnmatchcase(c, chap)] if re.search(r"[*[]", chap) else [c for c in [chap] if c in self.chapters]
        return [[c, self.chapters[c][0], self.chapters[c][1]] for c in names]


def parse(text):
    topics = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        m = re.match(r"\[(\w+)\] (.+?) \| (.+)", line)
        if m:
            topics.append({"id": m[1], "name": m[2], "group": m[3], "rules": {}})
        else:
            st, rules = line.split(": ", 1)
            topics[-1]["rules"][st] = [r.lstrip() for r in rules.split(";")]
    return topics


def main():
    show = "--show" in sys.argv
    topics, states, missing = parse(SRC.read_text(encoding="utf-8")), {}, []
    for t in topics:
        t["st"] = {}
        for st, rules in t.pop("rules").items():
            states.setdefault(st, None)
            if states[st] is None:
                states[st] = State(st)
            rows = []
            for r in rules:
                got = states[st].find(r)
                if not got:
                    missing.append(f"{t['id']} {st}: {r}")
                rows += [g for g in got if g not in rows]
            if rows:
                t["st"][st] = rows
            if show:
                print(f"{t['id']:12} {st} {len(rows):3} " + "; ".join(f"{r[0]}{' ' + r[3] + '..' + r[4] if len(r) > 3 else ''} {r[1][:44]}({r[2]})" for r in rows[:9]))
    if missing:
        sys.exit("No match for:\n  " + "\n  ".join(missing))
    OUT.write_text(json.dumps({"updated": datetime.date.today().isoformat(), "topics": topics}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(len(topics), "topics,", sum(len(t["st"]) for t in topics), "state entries,", OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
