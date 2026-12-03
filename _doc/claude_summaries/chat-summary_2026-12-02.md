# Chat summary — 2026-12-02

## Session 1

### `rename_outputs.py`: name download folders by date, timestamp and video ID (organize 1.0.0)

- **Request:** a tool under `youtube-study/` to organize downloaded output, naming items `<upload_date>_<timestamp>_<video_id>` from the `.info.json` or `chat_log_*.csv` files. It was open whether the tool should rename or only list the new names.
- **Decisions (made in plan mode):**
  - The folder is renamed, not the files inside it.
  - Preview is the default. `--apply` renames and writes an undo log, and `--undo LOG` reverses a run.
  - A preview always writes its table to a CSV: a default name in the searched folder, or the file given with `--csv FILE`.
  - Any folder with a usable metadata file qualifies, whatever it is called. Folders without one are skipped and listed with the reason.
  - Kick folders are named from `metadata.json` (VOD `uuid` and `livestream.start_time`).
  - Chat-log-only folders: the date and time in the file name are read as US Eastern time and converted to epoch seconds. The rows are marked approximate, because the time is when capture started, not the upload time.
  - `--standard-only` renames only `outputN` and `kick_outputN` folders and lists other folders as suggestions.
- **New folder:** `youtube-study/organize/` with `rename_outputs.py` (standard library only), `README.md` and `CHANGELOG.md`.
- **Design points:**
  - One planning function builds the table and changes nothing. Preview and `--apply` both use it, so the preview shows what `--apply` does.
  - Renames run deepest folder first, so renaming a parent does not break the recorded path of a folder inside it.
  - The video ID must match `[A-Za-z0-9_-]+` before it becomes a folder name, so a value read from a file cannot add `/` or `..`.
  - The target is checked for existence before each rename, because `os.rename` replaces an empty folder without an error.
  - Two folders with the same video in one parent: the second gets `_2`.
  - If one source fails (for example an unreadable `.info.json`), the next source is tried.
- **Found while testing and fixed:** two `--apply` runs in the same second crashed on the undo log name, and a run with nothing to rename pointed at the earlier log. Log and preview names now get `-2`, `-3` when taken, and the log is reported only when this run wrote it.
- **Checked** on a synthetic tree of 13 folders in a temporary folder: preview names, sources and skip reasons were as expected and no folder changed; the default preview CSV and `--csv FILE` were written; `--apply` renamed 9 folders including a nested pair; a second run reported all `ok`; `--undo` restored the original folder listing (`diff` exit 0); `--standard-only` left a custom-named folder as `suggestion only`; undo refused rows whose folder was missing or whose original name was in use, with exit status 1; the two epoch conversions (Eastern chat-log time, Kick start time) were confirmed against UTC.
- **Checked** on the real download tree, preview only: counts matched a separate survey of the metadata files, and a folder listing before and after was identical.
- **Not checked:** `--apply` on the real download tree. That run is left to the user. Markdown linting of the new and changed `.md` files was not run (it needs the files open in VS Code).
- **Docs:** root `README.md` and root `CLAUDE.md` (`youtube-study` entries), `_doc/README.md` (summary row).

## Session 2

### Write-ups of what the `rename_outputs.py` testing turned up

Documentation only; no code changed.

- **`programming_notes.md`:** new entry, [rename_outputs.py: undo log crash and a stale log message, found in testing](../programming_notes.md#rename_outputspy-undo-log-crash-and-a-stale-log-message-found-in-testing). Both defects came from assuming a file name stamped to the second is unique. The entry explains why the crash was the safe way to fail (the log is opened in create-only mode, so an earlier undo log is never overwritten) and why the stale message was a wrong question ("does a file with this name exist?" instead of "did this run write it?").
- **`programming_reference.md`**, three new entries, each with a plain-English part:
  - [`os.rename` replaces an empty folder without an error](../programming_reference.md#osrename-replaces-an-empty-folder-without-an-error), with a table of what happens for folders and files, and why the script checks the target first.
  - [A command stored in a variable: zsh doesn't split it into words](../programming_reference.md#a-command-stored-in-a-variable-zsh-doesnt-split-it-into-words): why a test command never ran, and the function to use instead.
  - [Which checks need the file open in the editor](../programming_reference.md#which-checks-need-the-file-open-in-the-editor).
- **Question answered:** a PII scan does not need files open in the editor. It runs `grep` or Python in the terminal, which read the saved file on disk. Only the editor's own checkers (markdownlint, Pylance) need the file open. The limits of a PII scan are different: it sees saved content only, and it finds only the terms it is given.
- **Checked** before writing: the `os.rename` and `Path.rename` results on this Mac (Python 3.14), and the zsh and bash results for a command held in a variable.

## Session 3

### Shorter Kick ID in folder names (`rename_outputs.py`, still 1.0.0)

- **Problem:** a Kick folder name carried the full 36-character VOD ID, making it 56 characters long.
- **Change:** the name now uses the last 12 characters of the ID, the final group after the last hyphen. This replaces the Session 1 decision to use the full `uuid`. It is folded into 1.0.0, because nothing had been committed and no real folder had been renamed.
- **Which ID:** `livestream.vod_id` first, then `uuid` if `vod_id` is missing or is not a full ID. Kick's metadata holds both for the same video. `vod_id` is the newer style (UUID version 7) used in Kick's current web addresses, and `uuid` is the older style (version 4). The user chose `vod_id` on the expectation that Kick is moving to it.
- **Why the last group and not the first:** the last 12 characters are random in both styles. In a version 7 ID the first characters are a clock reading that changes about once every 65 seconds, so videos made close together share them. Cutting at 11 to match a YouTube ID would split a group and gain nothing.
- **Stricter check:** a value is used only if it has the full UUID shape. If neither field does, the folder is skipped as `missing or unsafe video ID`.
- **Known limit:** one video could get two different names, if one copy's metadata has `vod_id` and another copy's does not. The duplicate check would not link them.
- **Nothing is lost:** the full ID stays in `metadata.json` inside the folder.
- **Checked:** five made-up metadata files (both IDs, `uuid` only, `vod_id` null, `vod_id` with a bad shape, neither valid) gave the expected ID or skip. A preview on the real download tree changed only the Kick rows among folders present in both previews: ID length 36 to 12, date and timestamp unchanged, and no folder was renamed.
- **Docs:** `youtube-study/organize/README.md` and `CHANGELOG.md`.
