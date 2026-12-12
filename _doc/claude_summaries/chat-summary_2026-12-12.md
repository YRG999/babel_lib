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
