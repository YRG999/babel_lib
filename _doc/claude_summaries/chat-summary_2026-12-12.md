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
