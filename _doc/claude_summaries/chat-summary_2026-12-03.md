# Chat summary — 2026-12-03

## Session 1

### Cloning only the YouTube tools (sparse checkout)

Documentation only; no code changed.

- **Request:** a way to share the repo with someone who only wants `youtube-downloader-app/`, `youtube-study/` and `ytdownload/`, without the other apps or `_doc/`, and without much disruption to the repo.
- **Analysis:**
  - No Python or shell code in the three folders reaches outside its own folder. Their outside links are to each other, plus two `CLAUDE.md` tables that name `_doc/` files.
  - They rely on the root `requirements.txt`. Only `youtube-downloader-app/` has its own, and it is a subset.
  - The pushed history is about 0.4 MB, so the other folders are clutter for a cloner, not download weight.
- **Decisions (made in plan mode):**
  - Document a Git sparse checkout. The repo's structure does not change.
  - Rejected as too disruptive: moving the three apps to their own repo, and git submodules.
  - No slimmed-down requirements file, because it would be a third list to keep in step.
- **Change:** new root README section, [Clone only the YouTube tools](../../README.md#clone-only-the-youtube-tools), which holds the commands and what a recipient gets.
- **Found and fixed:** both links from the root README to the yt-dlp cookies doc pointed at paths that don't exist. They now point to `_doc/2024/Using_yt-dlp_cookies.md`.
- **Checked:**
  - The three commands, run against the GitHub remote into a temporary folder: the result held the three folders and the five root files, and the partial-clone filter was active.
  - In a sparse clone made from the local repo, `--help` exited 0 for `youtube-downloader-app/src/main.py`, `ytdownload/livechat.py` and `youtube-study/organize/rename_outputs.py`, using the existing venv.
  - `git sparse-checkout disable` restored every folder.
- **Rule added:** the private-details rule in `CLAUDE.md` now allows a link that credits a public tutorial or source. The scan had flagged one such link in the root README, and the user confirmed it is fine.
- **Confirmed by the user:** the GitHub repo is public, so recipients need no special access.
- **Not checked:** the commands on a Git version older than the one installed here (the README states 2.37 as the minimum, from Git's release notes, not from a test).
- **Docs:** root `README.md`, root `CLAUDE.md`, `_doc/README.md` (summary row).

### Follow-up questions and a local Git clean-up

- **Oversized local `.git` folder.** The analysis found the local `.git` folder was 749 MB because of one video that was staged once and never committed. At the user's request the video was saved out first, the one old stash was dropped, and the unreferenced objects were pruned. `.git` is now 744 KB. Written up in [programming_notes.md](../programming_notes.md#local-git-folder-was-749-mb-a-staged-video-that-was-never-committed).
  - **Checked:** the saved video matched the stored object exactly (same object ID from `git hash-object`); afterwards `git fsck --unreachable` listed nothing, the commit count was unchanged at 138, and `git status` showed only this session's edits.
  - **Also cleaned up:** three stray `.DS_Store` files inside `.git`. The one in `.git/refs/` made `git fsck` report an error although the repo's data was sound. After deleting them, `git fsck` printed nothing and exited 0. Explained under [Staged files, unreferenced objects and `git gc`](../programming_reference.md#staged-files-unreferenced-objects-and-git-gc).
  - **Correction made during the session:** the first `git fsck` was reported with exit status 0. That status belonged to `tail`, which the output had been piped through; the real status was an error. Written up as [A pipeline's exit status is the last command's](../programming_reference.md#a-pipelines-exit-status-is-the-last-commands).
- **Autocompact threshold.** The user asked whether to lower it from about 400k tokens.
  - **Checked:** peak context size in the saved sessions for this repo. No session reached the threshold. The figures are in the private notes.
- **Rule added: local setup stays out of tracked files.** An earlier draft of this summary recorded the contents of a local settings file and per-session usage figures. The user asked for those to be moved to an untracked summary. The rule is now in `CLAUDE.md` (private-details list and Session Summaries), with the reasons in [Private details: what counts](../programming_reference.md#private-details-what-counts).
  - **Decision:** leave it at the default. The reasoning and the command used are in [Context size and autocompact](../programming_reference.md#context-size-and-autocompact).
  - **Checked against the Claude Code documentation:** the first reading of the setting was right. The documentation added that the 400k default is new (Claude Code v2.1.334), that compaction runs at about 367k, and that the default is the recommended setting.
- **MCP tools running without a prompt.** The user asked whether any had been allowed, and whether that is safe.
  - **Checked:** the local Claude Code permission settings. What they contain is local setup, so it is recorded in the private notes and not here.
  - **Outcome:** nothing needed changing. The general guidance on which tools are safe to allow, and how to change rules, is in [Permission rules and MCP tools](../programming_reference.md#permission-rules-and-mcp-tools).
  - **Not checked:** the session's permission mode, which also affects prompting and is only visible in the editor.
- **New reference entries** from the other questions: [Staged files, unreferenced objects and `git gc`](../programming_reference.md#staged-files-unreferenced-objects-and-git-gc), [Sparse checkout and partial clone](../programming_reference.md#sparse-checkout-and-partial-clone), [Permission rules and MCP tools](../programming_reference.md#permission-rules-and-mcp-tools), [What the `.git` folder holds](../programming_reference.md#what-the-git-folder-holds), [Auto memory: notes Claude keeps between sessions](../programming_reference.md#auto-memory-notes-claude-keeps-between-sessions), commands for inspecting a stash added to [Git stash](../programming_reference.md#git-stash), "recalled, not tested" added to [A check only counts if it ran](../programming_reference.md#a-check-only-counts-if-it-ran), and the tutorial-link exception added to [Private details: what counts](../programming_reference.md#private-details-what-counts).
