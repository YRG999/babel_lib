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
