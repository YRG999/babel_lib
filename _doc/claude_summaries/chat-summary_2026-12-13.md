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
