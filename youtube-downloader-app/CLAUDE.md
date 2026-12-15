# youtube-downloader-app

CLI tools for downloading YouTube and Kick.com videos, metadata, transcripts and live chat. This file holds only what the code and the README don't show.

## Where things are

- **What each file does:** README → "Project Structure". The entry point is `src/main.py`; `src/kick_vod_downloader.py` and `src/kick_live_downloader.py` also run on their own.
- **Commands and options:** README → "Usage", "Downloading a channel" and "Kick.com".
- **Past problems and their fixes:** `_doc/programming_notes.md` at the repo root. General reference: `_doc/programming_reference.md`.
- **Analysis tools** are in [`youtube-study/analysis/`](../youtube-study/analysis/). `kick-csv-analysis.py` there reads the `_chat.csv` written by `kick_vod_downloader.py` and requires the columns `vod_offset`, `timestamp`, `username`, `message`, `type`, so changing the chat CSV columns can break it.

## External tools

- **`bgutil-ytdlp-pot-provider`** (YouTube PO token): the pip plugin and the script cloned at `~/bgutil-ytdlp-pot-provider` must be the same version. A YouTube `HTTP Error 403: Forbidden` on media downloads usually means the script is missing or the versions differ (README → "Installation", step 4).
- **`venv-sabr/`** (repo root, optional, gitignored): a separate virtualenv used only by `main.py --sabr`, a fallback that is not needed since yt-dlp 2026.08.19. Never install bgutil into it, because bgutil outranks the `yt-dlp-getpot-wpc` provider there and breaks video downloads. Status, history and setup: README → "SABR downloads".

## Important Context

- **English subtitles:** YouTube returns subtitles with locale codes like `en-US`, `en-GB`, `en-AU`. The downloader tries all variants (`en`, `en-US`, `en-GB`, `en-AU`) to maximize compatibility.
- **Output folders:** YouTube → `outputN/`; Kick VOD → `kick_outputN/`. A new folder is created per run.
- **Kick VOD chat API:** `GET web.kick.com/api/v1/chat/{channel_id}/history?start_time=ISO8601`. Time-windowed polling in 5-second windows from `start_time` to `start_time + duration`. 300 ms delay between requests is safe; increase with `--chat-delay` if 429s appear.
- **Kick VOD details (v2.7.1):** `GET kick.com/api/v1/video/{uuid}` is retired (`405`, `Allow: DELETE`), and the old list `kick.com/api/v2/channels/{slug}/videos` has an empty `source`. Details come from `GET web.kick.com/api/v1/channels/{channel_id}/videos` (`data[]`, keyed by the UUIDv7 `id` that browser URLs use; top-level `title`, `start_time`, `duration` in seconds, `channel.id`/`slug`, `is_live`; about 30 days of VODs), with `channel_id` from `kick.com/api/v2/channels/{slug}`. A legacy UUIDv4 is matched through the old list's `video.uuid` → `start_time` (±5 s). Never hand yt-dlp a legacy-UUID URL: its `kick:vod` extractor (≥ 2026.10.26) accepts only UUIDv7 ([yt-dlp #17284](https://github.com/yt-dlp/yt-dlp/issues/17284)), so the script rebuilds the page URL from the list's `id`. Details: `_doc/programming_notes.md` → "Kick VOD 405 Method Not Allowed".
- **Kick channel downloads (v2.9.0):** `kick.com/<user>/videos` routes to `download_channel()` (yt-dlp has no Kick channel-list extractor). The list from `fetch_vod_list()` includes the current stream (`is_live: true`, `duration: 0`); `list_vods()` drops it before `--max-videos` is applied. The archive uses `kick <id>` lines, written only after `download_vod()` returns. User guide: README → "Kick channel: newest VODs".
- **Kick `duration` field:** May be seconds or milliseconds. Values > 259200 (3 days in seconds) are treated as milliseconds and divided by 1000.
- **`vod_offset` column:** First column of `<title>_chat.csv`. Formatted `H:MM:SS`. Gives the playback position in the video for each chat message: `message_timestamp − vod_start_time`. Use it to seek directly in VLC/mpv/video editors.
- **Comments and channels:** `--comments` only processes the most recently created `.info.json`. Do not use `--comments` when downloading a channel (multiple videos).
- **`--max-videos` / `--archive` (v2.7.0):** `--max-videos` is yt-dlp `playlistend` (never `max_downloads` — its `MaxDownloadsReached` would abort before the metadata pass); it applies per nesting level, so a bare channel URL also limits tabs. `--archive` is `download_archive`, but in the two-pass full download only the video pass gets the file; the metadata pass gets a pre-run snapshot **set** (`_read_archive_ids()` — yt-dlp treats a non-path as a read-only archive), or it would skip what the video pass just recorded. `skip_download` passes don't write the archive unless `force_write_download_archive` is set, so the single-pass modes set it. A bare file name resolves to the gitignored `src/archive/` (v2.11.0): README → "Where archive files are kept".
- **Comment limit options (v2.8.0):** the five `--max-*` comment options map one-to-one to yt-dlp's `max_comments` fields (total, parents, replies, replies per thread, depth); keep the names, order and meanings in step with yt-dlp. In the `--sabr` command, all YouTube extractor arguments go in **one** `--extractor-args youtube:a=…;b=…` (a second one replaces the first, dropping `formats=duplicate`). User guide: README → "Limiting comments".
- **Kick live stream fallback:** `main.py` detects `kick.com/<username>` URLs (not VOD/clip paths), tries yt-dlp, then calls `download_kick_live()` from `kick_live_downloader.py`. If both fail, run `kick_live_downloader.py --headful` directly to bypass Cloudflare.
- **Quoting URLs and CSV safety:** the rules are in the root `CLAUDE.md` ("Development Environment" and "Security Practices") and apply here.
