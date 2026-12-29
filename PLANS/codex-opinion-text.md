# Opinion text repairs

Compared stored case_lookup text with the printed cases. The first four are short dispositions on pages headed for a different case. Transcribed those from the scans after the slip parser failed. GovInfo links use the page where each PDF starts.

* [Hall, 91 U.S. 566](https://www.govinfo.gov/content/pkg/USREPORTS-91/pdf/USREPORTS-91-566.pdf) — Clifford, before Norton.
* [Schofield, 132 U.S. 337](https://www.govinfo.gov/content/pkg/USREPORTS-132/pdf/USREPORTS-132-337.pdf) — Lamar, before Bachrack.
* [Ruggles, 123 U.S. 297](https://www.govinfo.gov/content/pkg/USREPORTS-123/pdf/USREPORTS-123-297.pdf) — Field, between Sands and Hitz.
* [Washburn & Moen, 143 U.S. 293](https://www.govinfo.gov/content/pkg/USREPORTS-143/pdf/USREPORTS-143-293.pdf) — Brown, Nos. 129–130 together, before Michigan Insurance Bank.
* [Montanile, 577 U.S. 136–152](https://www.govinfo.gov/content/pkg/USREPORTS-577/pdf/USREPORTS-577-136.pdf) — Thomas and Ginsburg dissent. Rebuilt from print with the single-case parser.
* [Chiafalo, 591 U.S. 578–609](https://www.supremecourt.gov/opinions/preliminaryprint/591US2PP_web.pdf#page=137) — Kagan and Thomas concurring in the judgment (Gorsuch joins Part II). Parsed PDF pp. 137–168, excluding Baca.
* [New Jersey Steam Navigation, 47 U.S. 344](https://www.govinfo.gov/content/pkg/USREPORTS-47/pdf/USREPORTS-47-344.pdf) — reporter lists Taney, McLean and Wayne at 377–378. Restored Nelson at 378–392 from the GovInfo print itself. Catron separately concurs at 393. Retained CAP separate opinions and order. Daniel dissents with Grier. Woodbury concurs in the judgment.
* [Wong Kim Ark, 169 U.S. 649–732](https://www.govinfo.gov/content/pkg/USREPORTS-169/pdf/USREPORTS-169-649.pdf) — split CAP immediately after “Order affirmed.” on 705. Fuller, joined by Harlan, dissents. Moved the associated footnote with the dissent.

Ran scripts/text_check.py on all eight. Daniel quotes French at 414–415, which the English dictionary flags. Review (Claude, Dec 29): every word of all eight was compared by script with the text of the printed pages, and each difference looked at. Nelson's opinion in New Jersey Steam Navigation had come from Justia's edited text (modern spelling, changed dates and citations) and was rebuilt from the print. Wong Kim Ark had about 300 old scan errors ("Avhich" for "which"), now corrected. Stray punctuation can remain. Publish through Opinion text repair.
