# <Work> — run log

Copy to `posts/<work>/RUN.md` at step 0. Every stage gets a proof line when its check passes.
A stage without a proof line is not done.

- Work: <name> · slug `<slug>` · source `akara/content/sanskrit/<slug>.sa.txt`
- Song: <Suno track / reelify plan file, or "none">
- Started: <date IST> · Conductor session: <id> · Side sessions: poster <id>, reel <id>, page <id>
- Lessons read: content/stotra/LESSONS.md rows 1–<n>

## Order (posts wait for this)
1. Product live (G3) → 2. X → 3. IG carousel + trial reel → 4. Pinterest → 5. IG product tags

## Stages

| # | Stage | Status | Proof (command output, link, or owner's words with time) |
|---|---|---|---|
| 0 | Read LESSONS.md, write RUN.md | | |
| 1 | Source text | | `check_sanskrit.py` → `0 not in source` |
| 2 | FACTS.md + fresh checker | | `facts_check.py` → `facts ok` |
| 3 | Art pick sheet + fault notes + ICON rows | | `stotra_art_search.py` list; **G1** owner pick: · sets (mixed, or dark + light): |
| 4 | Frames + seal | | `stotra_build.py --check`, `stotra_render.sh`, art sync `0 out of sync`, `stotra_closeups.py`; **G2** owner yes: |
| 5a | Poster (side session) | | `wallart_us.py verify` |
| 5b | Reel (side session) | | `check_reel.py` |
| 5c | Web page (side session) | | `ship.sh --verify` |
| 6 | Product live | | **G3** owner yes: · URL 200: |
| 7 | Posts | | `facts_check.py` (Facts: lines) · `best_post_time.py` hour: · **G4** owner yes per post · live URLs: |
| 8 | IG product tags | | Meta catalog item: |
| 9 | Retro | | `lessons_check.py` → `lessons ok`; new rows: |

## Money and keys asked (standing gates)
| When | What | Reason | Owner's answer |
|---|---|---|---|

## Notes
