# Course outline review (articles and videos per week)

Owner's request: outline articles and videos often didn't match the week's content; review every week, add videos where needed,
understand what articles argue, and consider what real law-school syllabi assign.

## Root cause
`scripts/build_syllabi.py` picked each week's articles by *topic tag* (e.g. `federalism`, `court`, `article3`) ranked by citation
count, and videos by the week's Guide topics. Tags are broad, so a standing week got "Female Judges Matter", every federalism week got
the same Delaware corporate-law piece, and a preemption week got Miranda videos.

## Fix (all 12 outlines, 106 weeks)
- New selection rule: each week has keyword phrases in `scripts/syllabi_kw.txt` (`course|week title|phrase;phrase;-negative`) plus the
  first party of each assigned case. An article needs at least one keyword hit and two hits in all, counted over its title, abstract,
  keywords and the "what it argues" enrichment note (title hits weigh more); ranked by relevance times citations. `-term` penalises
  off-topic hits. A week with nothing relevant gets fewer articles instead of a loose match.
- Videos are chosen from every embedded video already on the site (Guide topics plus Lectures, 358 + guide), matched on title
  against the same phrases/case names, never repeating one within a course. Weeks with no on-topic video now have none (no new sources).
- Case-name matching skips generic or ambiguous first parties (states, "National", "West Virginia"...).

## Reviewed by hand
- **conlaw1 (all 13 weeks)** and **conlaw2 (all 13 weeks)**: output read item by item. Examples: wk "Justiciability: standing" lost *Female
  Judges Matter* / *Social Rights in South Africa*, now *What's Standing After Lujan?*, *Article III Limits on Statutory Standing*;
  commerce weeks lost *Federalism and Corporate Law: Reflections upon Delaware* and *Expressive Theories of Law*, now *The Proper Scope of the
  Commerce Power*, *Collective Action Federalism*, *Commerce Clause after Lopez and Morrison*; dormant commerce/preemption lost the Miranda
  videos; delegation, removal, war-powers, spending, anti-commandeering weeks now all on point.
- **Others (firstam, crimpro, fedcourts, eqprot, admin, election, comparative, history, philosophy, compsys)**: keywords written for
  every week and output spot-checked for comparative and philosophy only; remaining loose spots are noted below.

## Left / known weak spots
- Not read item by item: firstam, crimpro, fedcourts, eqprot, admin, election, history, compsys (selection is by the new rule, so
  far better than before, but a few pieces are tangential, e.g. philosophy wk 2 "Republics and mixed government").
- Weeks with no embedded video available: conlaw1 wk 4, 7, 9; firstam 2-5; fedcourts 2, 4-7; eqprot 6-8; election 4, 6, 7; etc. Adding
  more videos needs a new video source (not allowed overnight).
- Real-syllabus check (what law-school con law syllabi assign) was not done: it needs public syllabus pages, and the article index is
  mostly 1990s-2020s law-review pieces; a future pass could add a hand-picked "canonical readings" field (Thayer, Bickel, Wechsler,
  Ely, Amar, Sunstein...) where those exist in the index.

## Second pass (Dec 4)
- Read item by item: firstam, crimpro, fedcourts, eqprot, admin, election, history, compsys (plus conlaw1/2 earlier, comparative/philosophy
  spot-checked). Added negative keywords where picks were tangential (encryption, "God be dead" forum piece, 1937 "constitutional convention",
  IP remedies, choice-of-law due process, treaty and commerce-clause pieces in the Philadelphia week, spending-clause in the Roberts week,
  Eleventh Amendment in the French-model week, computer redistricting models); rewrote the history wk1 and compsys wk1 keywords.
- Canonical readings: `pin` lines in `scripts/syllabi_kw.txt` list hand-picked classics first in a week (Prakash & Yoo on the origins of
  judicial review; Barnett on the commerce clause; Skowronek on the unitary executive; Sunstein on Chevron; Ely on Roe; Greenhouse & Siegel
  on backlash; Siegel on anticlassification and Ackerman on Carolene Products; Sullivan, Two Concepts of Free Speech). They are
  widely assigned or cited, but I did not verify them against any school's public syllabus (no syllabus pages were read).
- Still open: weak weeks remain where the index has little on the topic (history wk1 has one piece; compsys wk3 none; philosophy wk1-2), and
  weeks without videos (owner put new YouTube additions on hold).

## Videos for empty weeks (Dec 5)
- 25 weeks have no on-topic site video. The daily media job used 95 searches (9,500 units) today, so no quota was left; `scripts/outline_videos.py`
  (one search per week, resumable, stops on quota) is running detached and waits for the reset (~03:10 Eastern, before the 8 AM media job).
  Log: `data/raw/outline_videos.log`; candidates: `data/raw/media/outline_yt/`. Next: `--report`, hand-pick, write
  `scripts/syllabi_videos.txt` (course|week title|id|title|channel|length), rebuild, preview, stamp, commit. Not done yet.

## Videos filled (Dec 7)
- The search ran at 3:11 AM (25 searches). Picks checked by hand against each week's topic and assigned cases, public and embeddable,
  no repeats within a course; 43 videos in `scripts/syllabi_videos.txt`, kept on every rebuild.
- Filled (23 weeks): conlaw1 4, 7, 9; conlaw2 7; firstam 2, 3, 4, 5, 7; crimpro 4; fedcourts 4, 5, 6, 7; eqprot 6, 7; admin 3, 4;
  election 4, 6, 7; history 4; compsys 3. Channels: Federalist Society, Khan Academy, Bill of Rights Institute, CrashCourse, LawShelf,
  Studicata, Quimbee, Josh Blackman's classes, Professor Stevenson's admin law, law schools (Chicago-Kent, Richmond, Georgetown Center for
  the Constitution), Institute for Justice, Minnesota Historical Society, Mr. Beat.
- Still empty: fedcourts 2 (Congressional control of jurisdiction: the search returned nothing) and eqprot 8 (Wealth, alienage: the
  only result was an unrelated Kentucky constitution video). firstam 7, fedcourts 7 and compsys 3 have one video (the other results
  were off-topic or low-quality channels).
