# Stotra lessons: every mistake becomes a check

Read this file before step 0 of every stotra run (skill `stotra-post`).
The retro adds rows here. `scripts/lessons_check.py` runs in `check.sh`. It fails when a row's
check is missing or its commit does not exist.

Row format:
- **Check**: `repo:path` or `repo:path#phrase`. The file must exist and contain the phrase.
- **Commit**: `repo@hash`. Write `—` only for repos with no git (`home`, `project`).
- Repos: `akara` (this repo), `print` (T Shirt Printing), `reelify` (watermark app akara),
  `remotion` (~/remotion-video), `home` (~), `project` (the akara-aws-deploy folder).

| # | Lesson | Incident | Check | Commit |
|---|---|---|---|---|
| 1 | Copy Sanskrit from a published source, never from memory or an AI image | Rudrāṣṭakam 2026-12-07: verses typed from memory; the GPT poster made up Sanskrit | akara:scripts/check_sanskrit.py | akara@d4d5acc |
| 2 | A fix to deck art must also reach the web page | Rudrāṣṭakam: frames 14/15 cleaned, page still had the old art | akara:scripts/check_art_sync.py | akara@d4d5acc |
| 3 | Every shipped file must have the right Content-Type | Rudrāṣṭakam page files went live with the wrong type | akara:scripts/ship.sh#BAD-TYPE | akara@6a5bb61 |
| 4 | No deity ages; every claim has a source or a folk label | "Rudra is 3,000" went live on X; the owner found 13 wrong claims | home:.claude/skills/stotra-post/SKILL.md#No age, date or "first appearance" for a deity | — |
| 5 | Posts wait for the plan's order (product live first) | X post went out before the product was live | home:.claude/skills/stotra-post/SKILL.md#Post in the plan's order | — |
| 6 | Text and art stay off the print edge | Poster top line cut by the metal/acrylic trim | print:tools/wallart_us.py#def edge_ink | print@8903645 |
| 7 | The commit check must be fast and need no extra package | Print commit check broke (no numpy) and took 189 s | print:check.sh#--fast | print@52bfb4f |
| 8 | Fix the reel length before the first render | A 4:52 reel was made, then cut again to 1:17 | remotion:REEL_PLAYBOOK.md#Fix the length before the first render | remotion@e2b6411 |
| 9 | Gate every reel master: length, jump cuts, silent tail | Reel pipeline was rebuilt by hand; jump cuts found by eye | reelify:reelify/check_reel.py | reelify@fa9c631 |
| 10 | Set the reel cover frame; never leave frame zero | Instagram reel cover was blank | reelify:lambda/handler.py#thumbOffsetMs | reelify@bbefe90 |
| 11 | Uploads over 10 MB go in chunks joined in the page | Reel upload over 10 MB failed in Chrome | home:.claude/docs/chrome-tools.md#10 MB per call | — |
| 12 | Pinterest product tag: "Use a link" | Pinterest steps were buried in the X note | home:.claude/skills/pinterest-pin/SKILL.md#Use a link | — |
| 13 | "Pune" goes on website pages only, never on a product | "Pune" was put on the poster | project:CLAUDE.md#never on a product | — |
| 14 | The owner must not be the fact checker | Owner found 13 wrong claims; the second check was also from memory | akara:scripts/facts_check.py | akara@a98d1c1 |
| 15 | Look at every art edge before the owner sees a preview | Nose cut by the crop on frame 15; grey bands on frame 14 | akara:scripts/stotra_closeups.py | akara@a98d1c1 |
| 16 | Build carousel and page from one data file, never hand-copy | deck.html and rudrashtakam.html were one-off copies | akara:scripts/stotra_build.py#--check | akara@a98d1c1 |
| 17 | Search every art store before asking for new art | Best Shiva art was in T Shirt Printing originals; the owner had to hint | akara:scripts/stotra_art_search.py#PRINT | akara@a98d1c1 |
| 18 | One retro for the whole run; each lesson lands as a check | 5 overlapping retros; fixes in 4 repos, one unpushed | akara:scripts/lessons_check.py | akara@a98d1c1 |
| 19 | Trace every figure in the art to a dhyāna line before G1 | SAB 2026-12: Midjourney added a mongoose; it stayed in the main art 3 days until the owner saw it | home:.claude/skills/stotra-post/SKILL.md#Iconography trace | — |
| 20 | GPT/Higgsfield need the owner's yes and a reason; Midjourney needs no ask | SAB 2026-12-12: GPT and Higgsfield credits spent without asking | home:.claude/skills/stotra-post/SKILL.md#Midjourney is flat-fee | — |
| 21 | Build every deck from work.json so the close-ups run | SAB: 12 hand-built decks; owner found cut faces, a cropped pot, random numbering | home:.claude/skills/stotra-post/SKILL.md#Build every deck from work.json | — |
| 22 | A face looking left sits on the right; masks curve around faces | SAB: owner moved L3, D2, D6 and others by hand review | home:.claude/skills/stotra-post/SKILL.md#a face looking left sits on the right | — |
| 23 | Post copy and replies are fact rows too | SAB X reply said "Lakṣmī comes to stay"; verse 32 says "gains great Lakṣmī" | home:.claude/skills/stotra-post/SKILL.md#Every claim in post copy and replies | — |
| 24 | Pick the post time from akara-analytics, not a guess | SAB: 9 AM guessed; 631 tweets showed 12 PM best | home:.claude/skills/stotra-post/SKILL.md#akara-analytics | — |
| 25 | One work's draft must not block other ships | A stale SAB deck failed check.sh; the Kāla Bhairava track waited ~12 h | akara:scripts/check.sh#page_public | akara@7345943 |
| 26 | Every session on a sacred text loads the skill, also after a summary | SAB: the sessions that built decks v2–v12 loaded stotra-post 0 times and read LESSONS.md 0 times; 10 and 16 context summaries kept the task, not the steps | project:posts/CLAUDE.md#call the Skill tool with `stotra-post` first | — |
| 27 | Theme sets are the owner's choice at G1; the build stops until it is written | SAB: dark + light sets were asked on day 3; stotra_build could not make them, so every deck after that was hand-built | akara:scripts/stotra_build.py#Ask the owner at G1 | akara@a82a2de |
| 28 | Each art element is an ICON row, checked | SAB: mongoose 3 days; the taste file even listed it as "correct Kubera" | akara:scripts/facts_check.py#art with no ICON rows | akara@a82a2de |
| 29 | Each post section names its fact rows | SAB reply invented "Lakṣmī comes to stay" | akara:scripts/facts_check.py#no "Facts:" line | akara@a82a2de |
| 30 | Post hour comes from a script on our own data | SAB: 9 AM guessed; data said 12–1 PM | akara:scripts/best_post_time.py#akara-analytics | akara@a82a2de |
| 31 | Paid image calls prompt the owner (permission ask rule) | SAB: 128 Higgsfield generate_image calls (GPT Image 2) with no yes | home:.claude/settings.json#generate_image | — |
| 32 | Every gate shows the options side by side, with a pick and its reason | Owner asked "show both side by side", "why medium 1?", "where is the dark version?" | home:.claude/skills/stotra-post/SKILL.md#Each ask shows the options side by side | — |
