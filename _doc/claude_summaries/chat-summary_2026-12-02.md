# Chat summary — 2026-12-02

## Session 1

### `rename_outputs.py`: name download folders by date, timestamp and video ID (organize 1.0.0)

- **Request:** a tool under `youtube-study/` to organize downloaded output, naming items `<upload_date>_<timestamp>_<video_id>` from the `.info.json` or `chat_log_*.csv` files. It was open whether the tool should rename or only list the new names.
- **Decisions (made in plan mode):**
  - The folder is renamed, not the files inside it.
  - Preview is the default. `--apply` renames and writes an undo log, and `--undo LOG` reverses a run.
  - A preview always writes its table to a CSV.
  - Any folder with a usable metadata file qualifies, whatever it is called. Folders without one are skipped and listed with the reason.
  - Kick folders are named from `metadata.json` (the ID part was changed in Session 3).
  - Chat-log-only folders get an epoch timestamp converted from the US Eastern time in the file name, marked approximate.
  - `--standard-only` leaves custom-named folders as suggestions.
- **New folder:** `youtube-study/organize/` with `rename_outputs.py` (standard library only), `README.md` and `CHANGELOG.md`.
- **How it works:** see the [organize README](../../youtube-study/organize/README.md#rename_outputspy). Two design points are recorded only in the script's comments: one planning function serves both preview and `--apply`, so the preview shows what `--apply` does, and renames run deepest folder first.
- **Found while testing and fixed:** two undo-log defects, written up in [programming_notes.md](../programming_notes.md#rename_outputspy-undo-log-crash-and-a-stale-log-message-found-in-testing).
- **Checked** on a synthetic tree of 13 folders in a temporary folder: preview names, sources and skip reasons were as expected and no folder changed; the default preview CSV and `--csv FILE` were written; `--apply` renamed 9 folders including a nested pair; a second run reported all `ok`; `--undo` restored the original folder listing (`diff` exit 0); `--standard-only` left a custom-named folder as `suggestion only`; undo refused rows whose folder was missing or whose original name was in use, with exit status 1; the two epoch conversions (Eastern chat-log time, Kick start time) were confirmed against UTC.
- **Checked** on the real download tree, preview only: counts matched a separate survey of the metadata files, and a folder listing before and after was identical.
- **Not checked:** `--apply` on the real download tree. That run is left to the user.
- **Docs:** root `README.md` and root `CLAUDE.md` (`youtube-study` entries), `_doc/README.md` (summary row).

## Session 2

### Write-ups of what the `rename_outputs.py` testing turned up

Documentation only; no code changed.

- **New entries**, each with a plain-English part:
  - [rename_outputs.py: undo log crash and a stale log message, found in testing](../programming_notes.md#rename_outputspy-undo-log-crash-and-a-stale-log-message-found-in-testing)
  - [`os.rename` replaces an empty folder without an error](../programming_reference.md#osrename-replaces-an-empty-folder-without-an-error)
  - [A command stored in a variable: zsh doesn't split it into words](../programming_reference.md#a-command-stored-in-a-variable-zsh-doesnt-split-it-into-words)
  - [Which checks need the file open in the editor](../programming_reference.md#which-checks-need-the-file-open-in-the-editor), which answers the question of whether a PII scan needs files open in the editor. It does not.
- **Checked** before writing: the `os.rename` and `Path.rename` results on this Mac (Python 3.14), and the zsh and bash results for a command held in a variable.

## Session 3

### Shorter Kick ID in folder names (`rename_outputs.py`, still 1.0.0)

- **Problem:** a Kick folder name carried the full 36-character VOD ID, making it 56 characters long.
- **Change:** the name now uses the last 12 characters of `livestream.vod_id`, or of `uuid` when `vod_id` is missing. The rule and its reasons are in the [organize README](../../youtube-study/organize/README.md#where-the-name-comes-from). This replaces the Session 1 decision to use the full `uuid`. It is folded into 1.0.0, because nothing had been committed and no real folder had been renamed.
- **Why `vod_id` first:** the user chose it on the expectation that Kick is moving to that ID style.
- **Known limit:** one video could get two different names, if one copy's metadata has `vod_id` and another copy's does not. The duplicate check would not link them.
- **Checked:** five made-up metadata files (both IDs, `uuid` only, `vod_id` null, `vod_id` with a bad shape, neither valid) gave the expected ID or skip. A preview on the real download tree changed only the Kick rows among folders present in both previews: ID length 36 to 12, date and timestamp unchanged, and no folder was renamed.
- **Docs:** `youtube-study/organize/README.md` and `CHANGELOG.md`.

## Session 4

### Review of the `rename_outputs.py` commit: less repeated documentation, and a rule for it

Documentation only; no code changed.

- **Review finding:** about 70% of the words in the commit were documentation, and several facts were explained in full in more than one file. The Kick ID rule had already changed once during the day, and that took edits in four files.
- **New rule in the root `CLAUDE.md` → "Documentation":** one home for each fact, with a link everywhere else, and `CLAUDE.md` does not repeat the README. The same section now records why the docs are detailed. Reasons and examples are in [One home for each fact](../programming_reference.md#one-home-for-each-fact).
- **Trimmed to follow it:**
  - Sessions 1 to 3 of this file: explanations of how the tool works were replaced with links. Decisions, checks and limits were kept.
  - `programming_reference.md` → "Which checks need the file open in the editor": the closing paragraph repeated an existing entry and is now a link.
  - Root `CLAUDE.md` → "Key Submodules": the `youtube-study/` line names `organize/` without describing it.
- **Not changed:** every "In plain English" section, and the three reference entries from Session 2.
- **Code findings from the same review** were deferred, with no tracked change.
- **Follow-up question:** should the reference entry get back a table of which file is the home for which kind of fact, as a fuller example?
- **Decided:** no. The table had been drafted there and removed, because it repeated the list in `CLAUDE.md`. The test used to tell the two apart: a copy says the same thing in a different layout, and an example applies the rule to a case where the answer was not obvious.
- **Added instead:** a "When a fact fits two homes" list in [One home for each fact](../programming_reference.md#one-home-for-each-fact): four harder cases, each with how it was settled and an example, plus a plain-English paragraph.
- **Gap found by applying the rule:** the undo-log fix from Session 1 changed something a user can see (a second log gets `-2` in its name), but the tool's README did not say so. `youtube-study/organize/README.md` → "Undo" now has one sentence for it.
- **New rule in the root `CLAUDE.md` → "Session Summaries":** a numbered section covers the work in one commit. It is a draft until that commit and frozen after it.
  - **Why:** the user wants the summary to be a log that is only added to, without it breaking into many small sections. "Session" had no definition, and sections were being written after each change, so every follow-up meant either editing a section or starting another. A commit is a boundary that needs no judgment.
  - **Applied here:** this section was briefly split into Sessions 4 and 5, and was merged back because both parts go into one commit.
  - **One-off exception:** the trim of Sessions 1 to 3 recorded in this section edited sections that were already committed. Under the new rule that is not done again.
- **Root `CLAUDE.md` condensed,** by applying the one-home rule to the file itself: 1,929 words to 1,702 (127 lines to 93), back to the 2026-11-30 target of about 1,700. It had been 1,725 at the previous commit, before this section's new rules were added.
  - "Setup" no longer repeats install steps. It keeps three points that affect work in the repo and points to the READMEs for the rest.
  - "Running Scripts" was removed. Its example commands are in the READMEs, and one example moved into the "Key Submodules" intro.
  - "Documentation": the rule that `CLAUDE.md` does not repeat a README was folded into "One home for each fact", and three bullets lost detail that is held elsewhere (the line-count check, how link targets are built, one example).
  - "Session Summaries": four bullets about the `_doc/README.md` row became two. "General Rules": the diff rule was shortened.
  - **Checked first:** each of the 16 details removed from "Setup" and "Running Scripts" was found in a README or in `programming_notes.md`, so nothing had to be moved.
  - **Left alone:** "Security Practices", the largest section, and every one-line "Why".
