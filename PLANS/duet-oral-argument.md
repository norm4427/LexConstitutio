# Oral argument transcripts: can the site reuse them? (Duet, Dec 18 2026)

Owner's question (decision 3 of the Dec 18 storyboard plan): the research roadmap (item 14) calls the Court's argument
transcripts public domain, but the Dec 4 licence check (DECISIONS.md) found them contractor-prepared and not clearly
free. The owner asked for more research, then "do whatever seems right".

## Finding

**Transcript text: probably free to reuse, but not settled. Confidence: medium (roughly 70-80% that republishing the
full text would be lawful), and there is no written statement from the Court or the reporting firm.** Under the site's
rule (when a licence is uncertain, exclude), the full text stays off the site.

**Facts taken from the transcripts (who spoke, how often, how many words and questions, on which page): safe.
Confidence: high.** Counts and positions are facts, not expression, and the site already publishes them indirectly
(the vote models' argument features, `build_arguments.py`).

**Argument audio: the Court's own recordings, free to stream and link. Confidence: high** that they are federal
records; medium-high that they are works of the United States Government (the Court's pages don't name who operates
the recorder, but nothing suggests a contractor, and the National Archives is the official repository). The site
already plays them from supremecourt.gov.

## What the sources say

1. **The Court's own pages.** The [availability page](https://www.supremecourt.gov/oral_arguments/availabilityoforalargumenttranscripts.aspx)
   says "Heritage Reporting Corporation has provided transcripts for the Court beginning in October Term 2017"
   (Alderson Reporting before that), that "the Court has made the transcripts of oral arguments available free to the
   public", and that bound copies are sold by Heritage. It says nothing about copyright or reuse. The
   [audio page](https://www.supremecourt.gov/oral_arguments/argument_audio) says "The Court began audio recording oral
   arguments in 1955", that recordings are posted the same day and "The public may either download the audio files or
   listen to the recordings on the Court's website", and that the National Archives "will continue to serve as the
   official repository for the Court's audio recordings". The
   [Sept. 28, 2010 press release](https://www.supremecourt.gov/publicinfo/press/pressreleases/pr_09-28-10) announced
   free audio for every argument. The Dec 4 check found no reuse statement in the site's Website Policies and Notices.
2. **The transcripts themselves.** A current transcript ([No. 24-171, Dec. 1, 2025](https://www.supremecourt.gov/oral_arguments/argument_transcripts/2025/24-171_k5fm.pdf))
   names "HERITAGE REPORTING CORPORATION, Official Reporters" on the cover and every page footer, but carries **no
   copyright notice and no conditions of use**.
3. **The reporting contract.** Not found. The Court's own pages don't publish it, and the SAM.gov records that turned up
   for "court reporting services" could not be read from here (the pages need a script) and were not shown to be the
   Court's. Nothing public says who owns the transcript text.
4. **17 U.S.C. 105.** "Copyright protection under this title is not available for any work of the United States
   Government" ([Cornell LII](https://www.law.cornell.edu/uscode/17/105.html)). A government work is one prepared by a
   federal officer or employee as part of official duties (17 U.S.C. 101). The House Report (H.R. Rep. 94-1476)
   "deliberately avoids making any sort of outright, unqualified prohibition against copyright" in works made under
   government contract, leaving it to contracts and regulations. So section 105 alone does not make a contractor's
   transcript public domain. That was the Dec 4 concern and it stands.
5. **But a verbatim transcript probably has no author to own it.** Copyright needs original authorship (Feist v. Rural,
   499 U.S. 340 (1991)). Patry on Copyright, quoted in *United Transportation Union Local 1745 v. City of Albuquerque*,
   No. 08-2103 (10th Cir. Aug. 21, 2009) ([opinion](https://www.ca10.uscourts.gov/sites/ca10/files/opinions/01018259454.pdf)),
   says court reporters "are not 'authors' of what they transcribe and therefore cannot be copyright owners of the
   transcript of court proceedings". The court rejected a reporter's fee claim that would "effectively give court
   reporters a 'copyright' in a mere transcription of others' statements". Limits: that order is **unpublished** (not
   binding precedent) and concerned a city's public-records copy, not a Supreme Court transcript.
6. **The words being transcribed.** The justices' questions are spoken by federal officers in their official duties, so
   they are government works under section 105; *Georgia v. Public.Resource.Org*, 590 U.S. ___ (2020)
   ([opinion](https://www.supremecourt.gov/opinions/19pdf/18-1150_7m58.pdf)) also says judges cannot be the "author" of
   works prepared "in the discharge of their judicial duties". The same opinion says the doctrine "does not apply ... to
   works created by government officials (or private parties) who lack the authority to make or interpret the law",
   naming court reporters, so a reporter's *own original* additions (as in Callaghan v. Myers) can be protected. The
   advocates' spoken argument is not fixed "by or under the authority of the author" (17 U.S.C. 101), so it is unlikely
   to be copyrighted either. This is reasoning from the statute, not a holding on point.
7. **Oyez.** Oyez text is CC BY-NC 4.0 (the site already credits it this way; see README and `build_flashcards_terms.py`).
   Oyez pages render by script and their licence page could not be re-read from here today. Oyez's transcripts follow
   the Court's audio and the reporters' text, so they settle nothing about the official text. The Cornell ConvoKit
   "Supreme Court Oral Arguments Corpus" ([docs](https://convokit.cornell.edu/documentation/supreme.html)) is scraped
   from Oyez and states no licence of its own, so it is no cleaner a source.
8. **Other free copies.** None found with a clear licence. Westlaw and Lexis carry the transcripts by subscription; the
   National Archives holds the audio (1955 on) and sells copies.

**Why not "clearly free":** no statute, regulation, contract term or court holding addresses Supreme Court transcripts,
the one on-point decision is unpublished and about a different setting, and Heritage sells bound copies. The legal
reasoning points toward free reuse, but the site's rule asks for a clear licence, not a good argument.

**What would settle it:** a written answer from the Court's Public Information Office (and, if they defer, Heritage
Reporting) to one question: "May a non-commercial website republish the full text of the argument transcripts posted
on supremecourt.gov, with credit?" That is the owner's message to send if he wants full-text search; a draft is at the
end of this file. Nothing was sent.

## What was built (branch `duet/oral-argument`)

Only facts derived from the transcripts, never their text, plus links to the official PDF pages and audio.

- `scripts/build_argument_analysis.py` reads the transcripts already cached on the owner's PC by
  `transcripts_fetch.py` (`data/raw/transcripts/<term>/*.txt`, October Term 2004 on, when transcripts began naming the
  justice speaking) and writes:
  - `docs/data/argstats/<term>.js` (`window.ARGSTATS[caseId]`): for each argument session, the date, start and end
    times, page count, each advocate's segment (name, side, opening or rebuttal, pages, words), each justice's words,
    turns, questions and interruptions toward each side, and the turn-by-turn list (speaker, segment, page, word count).
  - `docs/data/argstats-index.js` (terms built) and `docs/data/argstats-terms.js` (per Term: each justice's average
    words, turns and questions per argument, and share of the bench's words; the advocates with the most arguments).
- `docs/app-argument.js`: a new **Oral argument** tab on case pages (cases with a parsed transcript) and a Term
  overview page at `#/arguments`. Every turn links to its page in the official PDF (`#page=N`); the tab links the
  official audio and transcript. No transcript words are shown, stored or searchable.
- `docs/app.js`: the tab, its panel and the route (small, isolated changes).
- `tests/test_argument_analysis.py`: parser tests on a made-up transcript in the official layout (this cloud session
  cannot reach supremecourt.gov, so no real transcript could be fetched here).

**To finish on the owner's PC (Claude Code):** `python scripts/build_argument_analysis.py` (needs the transcript cache;
run `python scripts/transcripts_fetch.py` first if it is stale), check a few case pages against their PDFs, then
commit `docs/data/argstats*`. The data files are small (a few hundred KB a Term) and can stay on GitHub Pages.

Also corrected: the roadmap (item 14) and `PLANS/prediction-text-features.md` called the transcripts public domain;
they now point here.

## If the owner wants full text later

Option (b) from Dec 4: ask in writing. Draft for the owner to send himself (to the Public Information Office through
the contact route on supremecourt.gov):

> Hello,
>
> I run Lex Constitutio, a free, non-commercial constitutional law research site. May the site republish and index
> the full text of the oral argument transcripts posted on supremecourt.gov, with credit to the Court and the
> reporting firm? If the Court can't answer for Heritage Reporting Corporation, could you tell me whom to ask?
>
> Thank you,
> [your name]

If the answer is yes, the build above already splits turns by speaker and page, so adding the text and a search box
is a small change to `build_argument_analysis.py` and `app-argument.js`.
