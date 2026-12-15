---
name: lex-r2-storage
description: "Lex Constitutio R2 buckets (lex-audio, statutes), public URLs, gzip trick, and free-tier headroom as of Dec 11 2026"
metadata:
  node_type: memory
  type: reference
  originSessionId: f9cc6386-7185-47b0-ac86-723e5af9cbfe
  modified: 2026-12-11T18:43:11.906Z
---

R2 buckets (rclone in workspace `rclone-v1.76.0-windows-amd64/`; the token reaches both but can't list buckets or create
them, so always pass `--s3-no-check-bucket` to copy/copyto):
- `r2:lex-audio` (public pub-089c6ee41cc346d297cba419495a243c.r2.dev): circuit opinions, conan audio, scotus.
- `r2:statutes` (owner made it Dec 11; public https://pub-5930371dc67b4fc1a53cbb336a43c187.r2.dev): all statute files under
  usc/{text,cites,bycase,data}, uploaded gzip-encoded by `scripts/r2_statutes_sync.py`. The old lex-audio/usc copy was deleted
  Dec 11 after the live site was confirmed on the new bucket.
- `r2:opinions` (owner made it Dec 11; public https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev; CORS allows
  lexconstitutio.com + localhost:8090, GET/HEAD, header range): circuit/op/ and scotus/op/ (gzip-encoded) and the SCOTUS PDF
  mirror scotus/{opinions,orders}/, all via `scripts/r2_opinions_sync.py` (build_circuits/build_opinions_r2/mirror_pdfs
  uploads call it). Old lex-audio copies deleted Dec 11; lex-audio now holds only conan audio.
Gzip trick: upload a gzipped file with header `Content-Encoding: gzip`; r2.dev serves it to browsers transparently (cut
statutes 1.6 GB -> 372 MB). Circuit text 3.56 GB -> 1.26 GB the same way.
Dec 11, 2026 after the moves: lex-audio ~1.1 GB (conan audio) + statutes 0.37 GB + opinions ~1.5 GB, about 3 GB of the 10 GB free tier. Overage is $0.015/GB-month.
Owner prefers keeping new material in separate buckets by type. Related: [[lex-statutes]].
A new bucket starts with no CORS rule: anything fetched by JS (PDF viewer) needs one, including the range header; <script>-tag loads don't.
