# Learning and research doctrine pages linked both ways (Duet stream, branch duet/doctrine-learn-links)

Idea 5 of the data-integration brainstorm (Dec 20 2026; Jack asked to work through it). Each research doctrine page
(#/doctrines/<id>) already links the Beginner's Guide topics and Advanced doctrine sections it draws on, but the Learning
pages never linked back.

## What it does

- `scripts/build_doctrine_learn.py` turns the `guide` and `adv` lists in `docs/data/doctrines.js` around into
  `docs/data/doctrine-learn.js` (3 KB): 49 Advanced doctrine sections and 20 Guide topics, each with the research pages
  that use it. No new matching.
- Advanced doctrine (#/doctrine/<part>/<section>): a line under each section heading, "Research page: Commerce Clause
  (N cases · M articles)", with every page that uses the section (e.g. "C. Other fundamental-rights domains" names
  Substantive due process, Second Amendment and Voting).
- Beginner's Guide topics (#/guide/<id>): a "Research pages" panel in the sidebar, above "All beginner topics".
- Both load after the page draws (doctrine-learn.js plus the 22 KB doctrines-index.js, already used by the home map), so
  nothing waits on them; nothing shows if either file is missing.
- Only the 34 major doctrines carry Guide and section lists; the narrower pages are reached from their parent.

## Checks

- `node tests/doctrine-learn.cjs`: every key is a real section or Guide topic, every doctrine is in the index, every
  doctrine page's own Guide and section links have the matching link back, and the link helper renders.
- Not checked in a real browser from the cloud.

## Rebuild

`python scripts/build_doctrine_learn.py` after `build_doctrines.py`. No PC step.
