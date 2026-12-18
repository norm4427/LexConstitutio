# Citation exports

The My list toolbar exports the selected folder, including All and Unfiled, in every format. Previously only CSV and RIS respected this choice. An article's Cite panel also offers CSL-JSON. A casebook exports cases in reading order without loading the case index. Keep CSV for chapter labels and personal notes. Citation-manager files contain only bibliographic metadata.

For manual review, use two saved articles in separate folders, an empty folder and a casebook with chapters. Verify that the record count matches the displayed count.

Run `node tests/exports.cjs` to check folder selection, article metadata, case ordering, missing dates and exclusion of personal notes. Author names are kept verbatim in CSL-JSON because the catalog has no structured family and given names.
