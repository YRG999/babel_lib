# Chat summary — 2026-11-28

## Session 1

### Limiting and resuming channel downloads (youtube-downloader-app v2.7.0)

- **Question:** does passing a channel URL to `main.py` download every video? Yes. Nothing in `main.py` or `downloader.py` sets `noplaylist`, `playlistend` or `max_downloads`, so yt-dlp expands the channel and runs both passes (video, then metadata) over every entry. A rerun starts again from the first video.
- **Added:**
  - `--max-videos N`, which maps to yt-dlp `playlistend`. `max_downloads` was rejected because its `MaxDownloadsReached` exception would end the first pass inside `download_video_info_comments`'s `except` and skip the metadata pass.
  - `--archive FILE`, which maps to `download_archive`.
- **Findings from reading yt-dlp 2026.10.26's `YoutubeDL.py`:**
  1. `skip_download` passes record nothing in the archive unless `force_write_download_archive` is set. So the single-pass modes (`--metadata-only`, `--transcript-only`, `--comments-only`, and `--sabr --comments-only` via `--force-write-archive`) set it.
  2. `download_archive` accepts a non-path set as a read-only archive. A full download uses this: the video pass gets the file, and the metadata pass gets a set of the IDs archived before the run (`_read_archive_ids()`). Otherwise the metadata pass would skip every video the video pass had just recorded.
- **Also:**
  - The archive path is made absolute before the `chdir` into `outputN/`.
  - Both options are added to the `--sabr` command, and are rejected for Kick URLs.
  - With `--archive`, a full run that saved no video prints `No new video saved in outputN…` instead of the "only metadata/chat" warning.
- **Verification:** tested on the official YouTube channel's Shorts tab, chosen because the files are small.
  - `--max-videos 2 --archive` downloaded 2 videos with their metadata and recorded 2 IDs.
  - Rerunning the same command skipped both IDs in both passes and printed the new message.
  - `--max-videos 3` downloaded only the 3rd video, plus its metadata.
  - `--transcript-only` and `--metadata-only` each recorded IDs in their own archive.
  - A bare channel URL showed that `playlistend` also limits the tab list (`Downloading 1 items of 3`), so the README recommends tab URLs.
  - `--help`, `--max-videos 0` and the Kick rejection were checked offline.
  - Pylance is clean on `main.py`. `downloader.py` compiles but wasn't type-checked by Pylance (file not open).
- **Files changed:**
  - `youtube-downloader-app/src/main.py`: options, Kick check, absolute archive path, SABR args, archive-aware end message
  - `youtube-downloader-app/src/downloader.py`: `max_videos` / `archive` args, `_read_archive_ids()`, per-pass archive setup
  - `youtube-downloader-app/README.md`: two option rows; channel tabs note; new "Limiting and resuming a channel download" section
  - `youtube-downloader-app/CHANGELOG.md`: `[2.7.0]`
  - `youtube-downloader-app/CLAUDE.md`: Running example and an Important Context note
  - `_doc/README.md`: row for this summary

### In plain English

Giving the downloader a channel link used to fetch every video, every time. Now you can say "only the newest 10" and point it at a checklist file. It ticks off each video it saves and skips anything already ticked, so a stopped or repeated run carries on instead of starting over. The tricky part was that the downloader goes over the list twice, once for the videos and once for the extras. The second pass is shown a copy of the checklist as it was before the run, so it doesn't skip the videos the first pass just ticked.
