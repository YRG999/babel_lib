# Chat summary — 2026-12-12

## Session 1

### Limit and sort YouTube comments (youtube-downloader-app 2.8.0)

- **Request:** an old comments-only failure still needed a rerun to confirm it was fixed, but the video has about 45,500 comments, which is 45–60 minutes of fetching. Could the program download only a few, such as the top 100 or the newest 100, by asking or with flags?
- **Answer:** yes, and yt-dlp already does the work. Its YouTube extractor takes a `max_comments` argument (five fields) and a `comment_sort` argument. The app now exposes them as six options. How to use them: [README → Limiting comments](../../youtube-downloader-app/README.md#limiting-comments). What changed in the code: the 2.8.0 entry in the [CHANGELOG](../../youtube-downloader-app/CHANGELOG.md).
- **Decisions:**
  - Flags, not questions at run time, so a command can be repeated and scripted.
  - The first plan had one limit that counted top-level comments, plus a made-up flag to include replies. The user asked whether all five yt-dlp fields should be exposed instead, for control and transparency. Chosen: five named options that map one-to-one to yt-dlp's fields, with yt-dlp's meanings. The cost is that "top 100, no replies" needs two options (`--max-comments 100 --max-comment-replies 0`), because yt-dlp's total counts replies. The README has a recipes table for this.
  - Each run prints the value it gives yt-dlp, so the same settings can be used in a plain yt-dlp command.
  - The options are refused without `--comments` or `--comments-only`, and for Kick URLs, instead of being silently ignored.
- **Found while building:**
  - yt-dlp keeps only the last `--extractor-args` given for an extractor. The `--sabr` command already passed one for YouTube, so the comment settings are joined into the same argument.
  - The depth field counts levels: 1 is top-level comments only. Read from the installed yt-dlp (2026.11.23) and confirmed with a run.
  - "Top" is YouTube's ranking, not strictly by likes, and comment times are estimates. Both are noted in the README section.
- **How it was checked:**
  - `--help` lists the six options. Four wrong uses each stopped with a usage error (exit status 2): a limit without a comments mode, a Kick URL, an unknown sort value, and depth 0.
  - Four real comments-only runs on one video, each exit status 0. Rows were counted from both the `.info.json` and the CSV:

    | Options | Comments | Top-level | Replies |
    | --- | --- | --- | --- |
    | total 100, replies 0, top | 100 | 100 | 0 |
    | total 100, replies 0, new | 100 | 100 | 0 |
    | parents 20, 2 replies per thread, top | 58 | 20 | 38 (never more than 2 in a thread) |
    | parents 20, depth 1, top | 20 | 20 | 0 |

  - The `--sabr` command was checked by building it with a stand-in for the real program and reading the argument list (four cases). It was **not** run through `venv-sabr`.
  - Combining the options with `--comments` in a full or `--metadata-only` download was not run. It uses the same `_comment_opts()` code as the comments-only pass.
- **The old failure is confirmed fixed.** The original report ended in `Requested format is not available` after all comments were fetched. The limited runs reach that same step and complete it, which confirms the 2.6.3 fix. A full 45,500-comment run was not made.
- **Lesson recorded:** search the CHANGELOG and the notes for an error's exact text before reproducing it. Added to the "Next time" advice in [programming_notes.md → YouTube "No video formats found" with cookies](../programming_notes.md#youtube-no-video-formats-found-with-cookies-outdated-yt-dlp-in-the-venv).
- **Left open:** a run through `--sabr`, and a run with `--comments` in a full download.

### Files changed

- `youtube-downloader-app/src/main.py`, `youtube-downloader-app/src/downloader.py`
- `youtube-downloader-app/README.md`, `youtube-downloader-app/CHANGELOG.md`, `youtube-downloader-app/CLAUDE.md`
- `_doc/programming_notes.md`, `_doc/README.md`

### In plain English

The downloader could only fetch every comment on a video, which takes close to an hour on a busy one. It can now be told to fetch a set number, most popular or most recent first, with or without replies. The new switches are the same dials the underlying tool (yt-dlp) already has, given readable names. A one-minute download with the new switches also showed that an old error is gone, which would otherwise have needed the hour-long run.

## Session 2

### Download a Kick channel's newest VODs (youtube-downloader-app 2.9.0)

- **Request:** can `main.py` take a Kick channel page, `kick.com/<username>/videos`, and download the latest N videos, as `--max-videos` does for a YouTube channel?
- **Answer:** not before this change. That URL matched neither the Kick live check nor the Kick VOD check, so it went down the YouTube path to yt-dlp, which has no Kick channel-list extractor; `--max-videos` was also refused for every Kick URL. The pieces were already in `kick_vod_downloader.py`: the channel's video list that the 2.7.1 fix reads. How to use the new feature: [README → Kick channel: newest VODs](../../youtube-downloader-app/README.md#kick-channel-newest-vods). Code changes: the 2.9.0 entry in the [CHANGELOG](../../youtube-downloader-app/CHANGELOG.md).
- **Decisions:**
  - N is any number from 1 up; leaving `--max-videos` out downloads the whole list. (A "3" in the first plan was only an example, which the user questioned.)
  - A stream that is live now is always skipped, at the user's request, and isn't counted towards N.
  - Each VOD goes through the same code as a single VOD URL (moved into `download_vod()`), so output and options are identical.
  - `--archive` uses `kick <id>` lines and records a VOD only after it finishes, so an interrupted or failed one is retried. A failed VOD doesn't stop the run.
  - The list is sorted newest first in the code rather than trusting the order Kick sends.
- **Found while building (read-only call to one test channel's list):** the response has no pages (only `data` and `message`), and about 25 entries going back about 30 days. While the channel was live, the current stream was the first entry, with `is_live: true` and `duration: 0`. Several VODs were close to 24 hours long, so chat for one VOD can take well over an hour; the chat download now prints its minimum time first. Some titles contain line breaks, so titles are printed on one line.
- **How it was checked:**
  - `--help` shows the new text. Eight wrong uses each stopped with a usage error: a channel URL with `--comments`, `--sabr`, `--cookies`, `--metadata-only`, a comment limit, or both `--video-only` and `--chat-only`; and `--max-videos` / `--archive` with a single VOD or live URL.
  - `download_channel()` with a made-up list and a stand-in for the download: the live entry dropped, newest first, an archived VOD skipped, a `youtube` line with the same ID not counted, a failed VOD reported, not archived and named in the final error.
  - The test channel's real list with the download replaced by a stand-in: 25 entries, the live one left out, 24 listed newest first, and "only 24 VODs available" for `--max-videos 100`.
  - A single VOD URL, through `kick_vod_downloader.py` and through `main.py`, still finds the VOD and passes the options on (download replaced by a stand-in).
  - Pylance: no problems in either `.py` file.
- **Left open:** no real video or chat was downloaded through the new channel path. The download itself is the unchanged single-VOD code, but an end-to-end run (for example `--max-videos 1 --video-only` on a short VOD) is still to do.

### Files changed

- `youtube-downloader-app/src/main.py`, `youtube-downloader-app/src/kick_vod_downloader.py`
- `youtube-downloader-app/README.md`, `youtube-downloader-app/CHANGELOG.md`, `youtube-downloader-app/CLAUDE.md`
- `CLAUDE.md`, `_doc/README.md`

### In plain English

Before, the downloader could fetch one Kick broadcast at a time, from its own link. Now it can be given a channel's page of past broadcasts and a number, and it fetches that many of the most recent ones, each into its own folder, leaving out a broadcast that is still going on. An optional checklist file remembers what has been done, so running the same command later only fetches broadcasts that are new since then.

## Session 3

### Remove the duplicate transcript copy (youtube-downloader-app 2.10.0)

- **Request:** is the `_deduped.txt` transcript still needed? Transcripts no longer seem to contain duplicate lines. Compare recent downloads and recommend how to simplify the code.
- **Finding:** the second pass could never remove anything. `vtt_to_text()` already skips a line equal to the one before it, and it compares after removing tags and spaces, so the stricter check runs first. `remove_duplicate_lines()` then ran the same check again on text that had no back-to-back repeats left. This has been true since the downloader's first version, so every transcript run wrote two copies of the same file.
- **Checked against saved downloads (read-only):**
  - 83 `_deduped.txt` files in total. All 64 that still have a `.txt` beside them are byte-for-byte identical to it (`cmp`).
  - The other 19 are in one folder where the plain `.txt` files had been deleted. None of them has a repeated line next to another.
  - No transcript has a line repeated back to back. The only repeats are "A, B, A" patterns (about 3 per file, everyday speech), which neither pass removes.
  - No other tool reads `_deduped.txt` (grep over `youtube-study/` and `ytdownload/`: no matches).
- **Decision:** remove the second pass and `remove_dupe_lines.py` rather than keep the script as a stand-alone tool, because it only repeats what `vtt_to_text.py` does. The user's existing `_deduped.txt` files weren't touched. A cleanup guide for renaming or deleting them is kept with the downloads, outside the repo.
- **How it was checked:** `main.py` and `vtt_to_text.py` import cleanly. Five saved `.vtt` files, copied to a temporary folder and converted again, gave a `.txt` identical to the one saved before. A grep of `youtube-downloader-app/src` for the removed names finds nothing (exit 1).
- **Version:** kept as its own release, 2.10.0, separate from 2.9.0, at the user's request.
- **To-do items moved out of the reference:** the "TODO" section of `programming_reference.md` held two plans: a shared package for the downloader's post-processing scripts (which listed `remove_dupe_lines.py`) and an end-to-end test of the `youtube-study/` scripts. At the user's request both moved to the untracked to-do list (see the root `CLAUDE.md` → "Look in the repo first"), and the section now says where they went. The "Additional resources" link to a `TODO.md` that doesn't exist now points to that section. Both entries were dated from git history with `git log -S` (they were added on 2026-06-30). At the user's request the method became a new reference entry: [Find when a piece of text was added or removed](../programming_reference.md#find-when-a-piece-of-text-was-added-or-removed-git-log--s).
- **Cleanup of the old copies:** the steps used to tidy the saved `_deduped.txt` files (rename by pattern with a dry run first, never overwrite, delete a copy only when `cmp` proves it identical) became a general reference entry: [Rename or delete many files safely in zsh](../programming_reference.md#rename-or-delete-many-files-safely-in-zsh). Each claim in it was tested on throwaway files: `zmv` renamed nothing when one target existed, `mv -n` skipped only that file, and the `cmp` guard deleted only the identical copy. The user then ran both steps: the 64 identical copies were deleted and the 19 unpaired ones renamed. At the user's request each step in the entry is one block to copy (`cd` into the folder, the dry run and the real line one after the other, then `cd -`), and `cd -` is explained. The one-line delete and leftovers commands were tested as printed.
- **markdownlint:** every changed `.md` file was opened and checked; no problems, each with a line count.
- **Left open:** no live `--transcript-only` download was run after the change.

### Files changed

- `youtube-downloader-app/src/main.py`, `youtube-downloader-app/src/vtt_to_text.py`; `youtube-downloader-app/src/remove_dupe_lines.py` deleted
- `youtube-downloader-app/README.md`, `youtube-downloader-app/CHANGELOG.md`, `youtube-downloader-app/CLAUDE.md`
- `_doc/programming_reference.md`, `_doc/README.md`

### In plain English

Each transcript was saved twice: once as cleaned-up text, then again as a "de-duplicated" version. The cleaning step already threw out repeated lines, so the second file was always an exact copy. The second step is gone, and each video now gets one transcript file. The spare copies already saved were then tidied with a careful routine (preview first, never overwrite, delete only proven duplicates), now written up in the reference for any similar job. Two old to-do notes moved from the public reference to the private to-do list, and the trick used to find when they were first written, searching the project's history for a phrase, is in the reference too.

## Session 4

### Splitting mixed changes into two commits (reference entry)

- **Request:** after 2.9.0 and 2.10.0 were committed separately (`f5fa3fd`, `fc2ad8d`), write up how the split was done in the reference, because it's instructional.
- **Added:** [Split mixed changes in one file into separate commits](../programming_reference.md#split-mixed-changes-in-one-file-into-separate-commits) in the "Git" section. It compares `git add -p`, VS Code's **Stage Selected Ranges** and staging a hand-built version of the file (`git hash-object -w` + `git update-index --cacheinfo`). It then gives the steps, the checks to run on the staged copy before committing, and an "In plain English" section.
- **How it was checked:** the steps were run in a throwaway repo with one file holding changes for two jobs. The file showed `MM`, the staged copy held only the first job's change, `git diff` showed the second job's change left over, and two commits followed with the file on disk unchanged throughout.
- **markdownlint:** no problems in the reference, this summary or `_doc/README.md`, each with a line count.

### Files changed (Session 4)

- `_doc/programming_reference.md`, `_doc/README.md`

### In plain English (Session 4)

Two jobs had been worked on in the same files, and each needed its own entry in the project's history. The reference now explains how that was done: line up a version of each file showing only the first job, save that as the first entry, then save the real files as the second. The files themselves are never touched, so nothing can go missing.
