# Circuit splits tied to clauses and doctrines (brainstorm idea 2)

Built by Duet, Dec 20, 2026, branch `duet/split-clauses`, stacked on `duet/clause-xwalk` (PR #75).

## What changed

- `docs/data/split-links.js` (43 KB, `scripts/build_split_links.py`): for 195 of the 881 splits, the clauses (96 splits)
  and doctrines (182) the split is about, plus the question, the circuit count and whether the Court resolved it, so
  doctrine and clause pages can list splits without loading the 800 KB splits.js.
- Split page (`#/split/<id>`): a row under the status line, "Constitution: Fourth Amendment · Doctrine: Search & seizure",
  each linking to the clause panel and the doctrine page, marked as matched from the question's wording.
- Splits list (`#/splits`): `?d=<doctrine>` (takes in its narrower doctrines) and `?cl=<clause or key>` filters, shown
  as removable tags.
- Doctrine pages (Material tab): a "Circuit splits" box under "Pending at the Supreme Court" with up to six splits on the
  doctrine or a narrower one, unresolved first, and a link to the filtered list.

## How splits are matched

The `k` keys in splits.js are every provision the decisions mention anywhere, so a Title IX split carries the Fourth
Amendment. They are not used. A split gets a clause or doctrine only when its question or a side names it:
- clause names ("Fourth Amendment", "Confrontation Clause"); "First/Fifth/Sixth/Fourteenth Amendment" narrowed by the
  words around them, else the whole amendment (shown as Amendment I and so on);
- a bare "due process" only when federal or state context settles Fifth or Fourteenth;
- each clause's main doctrine, plus phrase rules for narrower doctrines (qualified immunity, Bivens, § 1983, AEDPA and
  § 2254/2255, Batson, Brady, Strickland, Article III standing, mootness, preemption, Chevron, RFRA/RLUIPA, Terry
  stops, geofence and cell-site searches, vagueness, campaign finance and others);
- the curated `data/pending_doctrines.json` "splits" list;
- a parent doctrine is dropped when a narrower one matched.

## Sample check

I read every one of the 195 matches (`python scripts/build_split_links.py --sample`) against its question and sides and
fixed the rules that misfired:
- "standing" to challenge a search (Fourth Amendment) and under an extradition treaty were tagged Article III standing;
  now excluded.
- bare "habeas" was tagged "Habeas: default, retroactivity and AEDPA"; now the parent "Federal jurisdiction & habeas
  corpus" unless AEDPA, § 2244/2254/2255, procedural default, successive petitions or Teague are named.
- "reasonable suspicion" alone was tagged stop-and-frisk (a Payton home-entry split); now it needs a stop.
- punitive damages in bankruptcy dischargeability were tagged the due process doctrine; now it needs due process or
  excessiveness.
- two federal sentencing due-process splits were tagged Fourteenth Amendment; federal context now wins.
After the fixes I found no wrong tag in the 195; some splits are left untagged where a reader would tag them (for
example free-speech splits that say only "First Amendment" show Amendment I). `tests/split-links.cjs` keeps the
fixed cases from coming back.

## Checks

- `node tests/split-links.cjs`, `node tests/clause-xwalk.cjs`.
- No browser in the cloud session: on the PC preview check `#/split/sp10036119` (tags row), `#/splits?d=fourth-amendment`
  (filter tag, list), and `#/doctrines/fourth-amendment` (Circuit splits box) at desktop and phone width.
- Stamp changes reverted as in the other Duet streams; re-run `sh scripts/stamp.sh` when merging.
- Rebuild: `build_split_links.py` after `build_splits.py`; add it to the circuit refresh with the other split steps.
