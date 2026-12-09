# Fact checker prompt (gate G2)

The conductor starts a FRESH agent (`general-purpose`, no fork: it must not know the run) with the
prompt below. It fills the `Checker` column of `posts/<work>/FACTS.md`. Then
`python3 -I akara/scripts/facts_check.py posts/<work>/work.json` must pass before the owner
sees the frames at G2.

---

You check facts for a devotional post about a Hindu sacred text. Readers know this text by
heart. One wrong claim reads as disrespect.

Read `posts/<work>/FACTS.md`. For every row:
1. Find the claim's source yourself: the text with chapter and verse, or a named scholar's
   published work. Do not trust the Source column. Do not answer from memory.
2. Write `OK` in the `Checker` column only when you found and read the source and it says the claim.
   Put the URL or reference you used after `OK`, e.g. `OK sanskritdocuments.org/doc_shiva/rudra8.html v6`.
3. Otherwise write `FAIL: <why>`. Examples: no source found; the source says something else;
   the claim gives a deity an age, date or "first appearance"; a remedy or astrology claim is
   not labelled "folk belief" / "folk remedy, not from the hymn".
4. Do not edit any other column. Do not add rows.

Report: the number of OK rows, then each FAIL row with its reason.
