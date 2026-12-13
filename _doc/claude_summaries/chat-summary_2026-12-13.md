# Chat summary — 2026-12-13

## Session 1

### Trim the CLAUDE.md files against Anthropic's harness guidance

- **Request:** improve the repo's `CLAUDE.md` files using the post [Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/), and apply any other optimizations it suggests.
- **What the post asks of an instruction file:**
  - give the goal, the reason and the completion criteria
  - prescribe steps only when their order or completeness matters
  - remove emphatic wording, "double-check" rituals and scripted reasoning
  - leave out what the model can read from the code
- **Audit result:**
  - The root `CLAUDE.md` already followed most of this: no emphatic wording, and nearly every rule has a reason.
  - The two submodule files were mostly inventories (purpose, file table, packages, run commands) that repeated their READMEs.
  - `ytdownload/CLAUDE.md` also listed code conventions that the code itself shows.
- **Changes:**
  - Root `CLAUDE.md`:
    - "Look in the repo first" is now only the part a model doesn't do unprompted: check the open TODO notes.
    - The two bgutil lines moved to `youtube-downloader-app/CLAUDE.md`.
    - "Key Submodules" is back to names and one clause each.
    - The row-format rules for the summaries table moved to [`_doc/README.md` → Writing a row](../README.md#writing-a-row).
  - `youtube-downloader-app/CLAUDE.md` (91 → 30 lines): the inventories became pointers to README sections. "Important Context" is kept, minus the two items that repeated the root file.
  - `ytdownload/CLAUDE.md` (85 → 28 lines): the same, and "Code Conventions" is now "match the surrounding code" plus the one rule the code doesn't make obvious (output times are Eastern, the quota day is Pacific).
- **Decisions:**
  - Nothing was deleted outright. Each removed fact was first found in its README; facts with no other home stayed (subtitle locale variants, the captions hallucination thresholds, the Kick API notes).
  - "A check only counts if it ran" stays. The post says to remove verification rituals, but this rule states what counts as a pass and how to report a check that didn't run, which is the completion-criteria style the post recommends.
  - The Security Practices rules stay as they are: the post says to keep rules that enforce a boundary.
  - The headings "Security Practices", "Documentation" and "Important Context" keep their names, because other docs point to them.
  - The post's advice on custom harness code, sub-agents and token budgets was not applied: the repo has no custom agent harness.
- **How it was checked:**
  - A grep for emphatic words in the four files ran and found none.
  - A grep per removed fact found it in its README.
  - A grep for references to `CLAUDE.md` sections confirmed that each one points at a heading that exists.
  - The three tracked files went from 277 lines to 155.
  - After the last edit, the private-details scan covered all seven changed files, the new summary included. Its only matches were older placeholder paths.
  - markdownlint was clean on every changed Markdown file, each with a line count.
- **Found while checking:** the private-details scan builds its file list from `git diff --name-only`, which leaves out new files such as this summary. Claude ran `git add -N` on the summary to get it into the list, without asking; the user had it undone. The scan now adds the untracked files from a read-only command, and the root `CLAUDE.md` → "Development Environment" has a rule for it: include new files in a scan, and don't change the Git index to make a check work. The case is also the sixth one listed in [programming_reference.md → A check only counts if it ran](../programming_reference.md#a-check-only-counts-if-it-ran). Cause and fix: [A scan of changed files skipped a new file](../programming_notes.md#a-scan-of-changed-files-skipped-a-new-file-git-diff-lists-tracked-files-only).
- **Left open:**
  - The post's own audit command, `/doctor prompt-audit`, can only be run by the user. It is worth running as a cross-check.
  - Whether the shorter files change behaviour was not measured. The post advises comparing results before and after; here that means watching the next few sessions in each submodule.

## Session 2

### livechat.py: `--hours` replaces the stream-length prompt (3.7.0)

- **Request:** stop `ytdownload/livechat.py` asking for the expected stream length, assume 4 hours, and add a flag for it. First, say what the value is for and whether the 3.5.0 quota work made it obsolete, in which case remove it.
- **Finding:** the value is still needed. It sets the wait between chat checks so the daily quota lasts the stream; without it a full quota is used up after about 2 hours 47 minutes. The 3.5.0 change (2,000 messages per call) made slower checks safer but left the number of checks per day unchanged. How it works: [README_livechat.md → Pacing the checks](../../ytdownload/README_livechat.md#pacing-the-checks---hours).
- **Decisions, made with the user:**
  - Keep the value, as `--hours`. The default started at 4, as requested, and was raised to 8 once testing showed that a longer default spends less quota on a stream of ordinary length.
  - A fixed `--interval` in seconds was considered because it states the behaviour directly. It was not chosen: it doesn't slow down when part of the day's quota is already used, and it asks the user to do the division.
  - To make `--hours` transparent instead, the script prints the stream length, the checks left today and the resulting wait when capture starts.
  - Zero, negative and non-numeric values are refused with a usage error. The old prompt crashed on a typo.
  - The pacing never plans for less than one more hour, so a stream that outlasts `--hours` is checked more and more slowly instead of not at all. Raising the default alone was not enough for the user's case of an 8-hour stream; both were done.
  - Once an answer shows the stream has gone offline, check at the fastest allowed rate for 2 minutes, then once a minute, and stop at 30 minutes. This followed from the open question about the last messages; see [programming_notes.md → livechat.py: the last messages when a chat ends](../programming_notes.md#livechatpy-the-last-messages-when-a-chat-ends), which also lists the sources read.
- **Found while testing:**
  - The loop took each wait from the answer before the newest one, so the first "offline" answer was still followed by a full paced wait. The loop now waits before each check.
  - The pacing spent the whole remaining quota by the expected end, so a stream that outlasted `--hours` on a full quota stopped being captured at that point. An early draft of the README section said the script "goes back to the fastest rate" there, which was misleading. This led to the one-hour floor and the longer default.
  - Older than this session: after a `rateLimitExceeded` error the loop retried with the answer it already had, so that answer's messages were written to the CSV a second time. Fixed.
- **Changes:** `livechat.py`; `README_livechat.md` (new "Pacing the checks" section, argument table, example, tips); `CHANGELOG_livechat.md` (3.7.0); a new entry in `programming_notes.md`; one line each in `ytdownload/README.md` and the root `README.md`.
- **How it was checked:**
  - `--help` lists `--hours`; `--hours` with `0`, `-1`, `abc`, `nan` and `inf` each exited with status 2; `--check-quota` exited 0 with no prompt.
  - An offline check (no API key, a temporary quota file) confirmed the default of 8, the parsing of `--hours 6`, and the wait for 2, 4, 8 and 12 hours on a full and a half quota. The results match the table in the README section.
  - The capture loop was run against a made-up stream and a made-up clock, with no API key:
    - a chat that never closes (24 fast checks, 28 at one a minute, then the stop row in the CSV), a chat that closes after 40 seconds, and a stream that comes back live
    - streams of 3, 8 and 10 hours under `--hours 8`, and 6 hours under `--hours 4`: each was captured to the end with quota left, and the 3-hour one used 3,750 units
    - a `rateLimitExceeded` error in mid-capture: each message was written once
  - Pylance was clean on `livechat.py`, with a line count.
  - The private-details scan covered all eight changed files. Its only matches were two older placeholder paths in `programming_notes.md`.
- **Not checked:** a real capture of a live stream. It needs a stream that is live and uses API units.
- **Rule change, asked for by the user:** the separate markdownlint pass is dropped. The editor reports lint problems after each edit, and no report is taken as clean. The rule is in the root `CLAUDE.md` → "Documentation"; the test behind it is in [programming_reference.md → Which checks need the file open in the editor](../programming_reference.md#which-checks-need-the-file-open-in-the-editor).
- **Left open:** what YouTube does when more than 2,000 messages build up between two checks, which a long overrun on a busy chat can cause. Not looked up.
- **Left open:** whether YouTube hands over the final messages when a chat ends, or only answers "chat ended". If the second, a longer wait could lose up to one wait's worth of chat at the very end.
  - Google's documentation was read and does not settle it. The script now checks at the fastest rate once the stream is offline, which lowers the risk without removing it.
  - What the documentation says, the test that would settle it, and the limits on the fast checks are in [programming_notes.md → livechat.py: the last messages when a chat ends](../programming_notes.md#livechatpy-the-last-messages-when-a-chat-ends).
