# Chat summary — 2026-12-15

## Session 1

### Kick channel run: "14 of 24" explained; disk check; default archive (3.0.0)

- **Request:** a download of a whole Kick channel made 24 folders over several days but ended with `Done: 14 of 24 VOD(s) downloaded`, and every VOD seemed to have chat. Why?
- **What was found:** the count was right. The laptop's disk filled up. Fourteen VODs finished with video and chat, one stopped partway through its video, and nine failed within seconds. Each failed VOD still had a folder, because the folder is made before the download starts, and none had chat, because chat comes after the video. There is no limit on how many VODs get chat. Full cause and fix: [programming_notes.md → Kick channel run: "14 of 24 VOD(s) downloaded" but 24 folders](../programming_notes.md#kick-channel-run-14-of-24-vods-downloaded-but-24-folders). The channel and the folder locations were checked; the details are kept privately.
- **Decisions (the user's):**
  - A free disk space check in the Kick downloader and in `livechat.py` and `captions.py`, kept in a shared package. The user named it `ytcommon` (a name with a hyphen can't be imported). It replaces the `shared/` name in an existing plan to move three pipeline scripts into one package.
  - The check is light: once at start, since a full disk is rare.
  - Every download keeps an archive by default, named after the channel. `--no-archive` turns it off, and `--archive` is renamed `--archive-name`, with the old name removed (not kept as an alias).
  - For a YouTube URL without the channel's @handle, the channel is looked up with yt-dlp, not filed under one shared name.
- **Decisions (Claude's):**
  - A Kick channel run also checks before each VOD, from the VOD's length (3 GB per hour, at least 10 GB). A check only at the start would have passed in this run: the disk had room then. The user had suggested checking once; this exception was explained at plan approval.
  - Each mode gets its own default archive file (`_chat-only`, `_metadata-only`, …), so a chat-only run can't make a later full download skip the video.
  - The closing error of a channel run lists each failed VOD with its folder, and lists separately the VODs not started because of the disk.
  - A single Kick VOD through `main.py` now uses the archive too, and a single YouTube video already in the archive removes its empty folder and says so, instead of warning that the download likely failed.
  - The yt-dlp lookup runs with a logger that discards messages, so a failed lookup prints only the fallback line.
- **Changes:** new `ytcommon/` package and repo-root `pyproject.toml`; `*.egg-info/` ignored; `main.py` and `kick_vod_downloader.py` (youtube-downloader-app 3.0.0); `livechat.py` (3.9.0); `captions.py` (1.6.0); the app README ([Free disk space check](../../youtube-downloader-app/README.md#free-disk-space-check), [Where archive files are kept](../../youtube-downloader-app/README.md#where-archive-files-are-kept)), the two ytdownload READMEs, the three CHANGELOGs, the root README setup and sparse-checkout command, both `CLAUDE.md` files, a reference entry ([A shared package: ytcommon and pip install -e](../programming_reference.md#a-shared-package-ytcommon-and-pip-install--e)) and the notes entry.
- **Follow-up questions:**
  - The user asked about the `:=` operator, which a draft of the disk check used and Pylance flagged as unused. New reference entry: [The walrus operator `:=` (assignment expression)](../programming_reference.md#the-walrus-operator--assignment-expression).
  - Why the channel lookup discards yt-dlp's messages: its `ERROR:` line looked like a failed download before any download had started. At the user's request, the fallback line now gives yt-dlp's reason instead, e.g. `Couldn't find the channel (This video is unavailable); using youtube_other.`
  - Whether Pylance needs files open: yes, as [Which checks need the file open in the editor](../programming_reference.md#which-checks-need-the-file-open-in-the-editor) already says. The user asked that routine check results stay out of session summaries, so the root `CLAUDE.md` → "Session Summaries" now treats Pylance like markdownlint.
  - For the recovery, the archive of the finished VODs was written under its default name; the failed VODs' folders were left in place, as the user asked.
  - Whether `pyproject.toml` publishes `ytcommon`: no, only a deliberate build and upload to PyPI would. At the user's request, `pyproject.toml` now carries the `Private :: Do Not Upload` classifier, which PyPI refuses. Explained in the reference entry on the shared package.
  - At the user's request, the root `CLAUDE.md` → "Session Summaries" now keeps two summaries that together are a full journal: tracked changes here, untracked changes and private details in the private companion.
- **How it was checked:**
  - `pip install -e .` installed the package, and `import ytcommon.disk` worked from a folder outside the repo.
  - `download_channel()` ran in a scratch folder with Kick's API, yt-dlp and chat replaced by stand-ins (results in the notes entry). A single Kick VOD run twice with an archive downloaded once and then skipped.
  - `main.py`: `--archive` gives `No such option`; `--archive-name` with `--no-archive`, and either option with a Kick live stream URL, give a usage error. The default names came out as planned for Kick channel and VOD URLs, a YouTube @handle URL, a watch URL (looked up) and an unavailable video (`youtube_other.txt`).
  - A real `--metadata-only` YouTube download, run twice with a scratch archive: the second run skipped the video and removed its empty folder.
  - With the required space set impossibly high, `livechat.py` (with and without `--no-video`), `captions.py` and `main.py` each stopped at start with the message, and `main.py` made no folder.
- **Left open:**
  - The user chose not to retrieve the VODs that failed in the run.
  - Not tested against the live Kick API or a real full video download; the stand-in tests cover the new logic.
  - Moving `livechat_to_csv.py`, `vtt_to_text.py` and `extract_comments.py` into `ytcommon/` is still a separate, planned step.

## Session 2

### Live chat step that looked stuck; channel downloads skip live and scheduled streams (3.1.0)

- **Request:** a YouTube download seemed stuck on the live chat step, showing `[download]    1.73MiB at      0.00B/s (00:11:48) (frag 49)`. Was this caused by the 3.0.0 changes? Then, put the explanation in the docs.
- **What was found:** nothing was wrong. The `frag` number counts batches of chat, and the time is time spent, not time left. The user confirmed the count kept rising (49, then 56). The 3.0.0 changes weren't involved: the archive snapshot and the disk check run before any download starts, and the chat downloads in the second pass, after the video. That order dates from v2.4.2. Explained in [README → Live chat download progress](../../youtube-downloader-app/README.md#live-chat-download-progress).
- **Checked in yt-dlp's source (the version installed in the venv):**
  - The chat downloader starts with no total (`'total_frags': None`), so no percentage or time left can be shown.
  - It writes to `<file>.live_chat.json.part` until it finishes, so a Ctrl+C leaves a `.part` file.
  - Its own "runs until the livestream ends" warning is skipped when `skip_download` is set, as in this program's chat pass, so the warning never appears here.
- **Correction made while writing the docs:** in the chat, Claude had given `livechat_to_csv.py` a file path argument. The script actually asks for the path when it runs, and the README says so.
- **The real cause (found by the user):** the run was a channel download with `--max-videos 2`, and the newest entry was a scheduled stream. Its video pass failed, and the metadata pass then followed its live chat, which only ends with the stream.
- **Decision (the user's):** a YouTube channel download should work like a Kick channel download and ignore live and scheduled streams.
- **Decisions (Claude's):**
  - `--max-videos N` counts only finished videos, so a scheduled stream doesn't take one of the N places, as on Kick. This needs a listing step before the download. Without it, `playlistend` would give one video instead of two.
  - Only entries of a channel or playlist are skipped. A live stream's own URL still downloads, so saving one on purpose still works.
  - A stream that ended but is still being processed (`post_live`) is not skipped, because the format fallback added earlier is there to download those.
  - The channel's own `.info.json` and the existing messages are kept, because the passes still run on the channel URL, with a filter and not a list of video URLs.
  - `--sabr` runs are unchanged, because that mode is a fallback that is no longer needed.
  - How it works: [README → Downloading a channel](../../youtube-downloader-app/README.md#downloading-a-channel).
- **How it was checked:**
  - An offline test with made-up channel data (13 checks) covered a flat tab, a bare channel with three tabs, the filter on direct URLs, the channel entry and list entries, and stopping as soon as N videos are found. The first run failed that last check: one extra entry was read, which on a real channel can cost a page request. Fixed, then all 13 passed.
  - A public channel's Live tab, read without downloading, had two streams live at the top. The picker skipped them, chose entries 3 and 4, and yt-dlp in simulate mode printed both `live now` skips and processed items 3 and 4 only. No channel with a scheduled stream was at hand; the offline test covers that case, and yt-dlp's source marks such entries `is_upcoming`.
- **Changes:** `downloader.py` (youtube-downloader-app 3.1.0); the app README ([Live chat download progress](../../youtube-downloader-app/README.md#live-chat-download-progress), new, with a plain-English part, and [Downloading a channel](../../youtube-downloader-app/README.md#downloading-a-channel)), CHANGELOG and `CLAUDE.md`.
- **Follow-up question: does the stuck chat download time out?** No. This was read in yt-dlp's chat loop (`downloader/youtube_live_chat.py`), and at the user's request it was added to [README → Live chat download progress](../../youtube-downloader-app/README.md#live-chat-download-progress). For a scheduled stream, Ctrl+C is the only practical way to stop it. Python had loaded the old code when the run started, so the fix didn't apply to it. Recovery advice for that run:
  - The video pass had already finished: the scheduled stream failed, and the other video should be saved.
  - The metadata pass was stuck on the first entry, so the other video's subtitles, description, `.info.json` and chat were missing, and nothing had been converted yet.
  - After Ctrl+C, delete the `.live_chat.json.part` left behind (it holds the waiting-room chat), then run `--metadata-only` with that video's own URL. Rerunning the channel command wouldn't help, because the video is now in the archive and both passes skip it. `--metadata-only` keeps its own archive file, so it isn't skipped.
- **Left open:**
  - Not run as a full real download of a channel whose newest entry is scheduled. That needs such a channel at the time of the test.
