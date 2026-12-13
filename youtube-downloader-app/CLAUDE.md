# youtube-downloader-app

CLI tools for downloading YouTube and Kick.com videos, metadata, transcripts, and live chat.

## Purpose

- **YouTube downloads** — video, subtitles, live chat, comments, metadata via yt-dlp
- **Kick VOD downloads** — video + full chat history via Kick API time-windowed polling
- **Kick live streams** — yt-dlp with automatic Playwright + ffmpeg fallback
- **Post-processing** — VTT → text, live chat NDJSON → CSV, comment extraction

## Key Files

| File | Purpose |
| --- | --- |
| `src/main.py` | CLI entry point (click) — YouTube, Kick live stream, VOD and channel `/videos` URLs |
| `src/downloader.py` | yt-dlp download logic (video, metadata-only, transcript-only modes) |
| `src/kick_vod_downloader.py` | Kick VOD + full chat history downloader (standalone CLI) |
| `src/kick_live_downloader.py` | Kick live stream downloader — Playwright + ffmpeg, m3u8 auto-detection |
| `src/livechat_to_csv.py` | Convert yt-dlp live chat NDJSON to CSV |
| `src/vtt_to_text.py` | Convert VTT subtitle files to plain text |
| `src/remove_dupe_lines.py` | Deduplicate converted transcript lines |
| `src/extract_comments.py` | Extract comments from yt-dlp `.info.json` to CSV |
| `src/firefox_cookie_export.py` | Export Firefox cookies for yt-dlp authenticated downloads |

> **Analysis tools** (`filter_chat.py`, `add_vod_offset.py`, `timestamp_converter.py`) have moved to [`youtube-study/analysis/`](../youtube-study/analysis/). That folder also holds `kick-csv-analysis.py` (VADER sentiment and bot check for the `_chat.csv` written by `kick_vod_downloader.py`). Changing the chat CSV columns can break it, because it requires `vod_offset`, `timestamp`, `username`, `message`, `type`.

## Dependencies

**External tools:**

- `yt-dlp` — video downloading
- `ffmpeg` — stream merging (required for MP4 output)
- `playwright` — Kick live stream fallback (headless browser)
- `bgutil-ytdlp-pot-provider` — YouTube PO token plugin (pip) + its generation script cloned/built once at `~/bgutil-ytdlp-pot-provider` (Node ≥ 22; plugin and script versions must match); without it YouTube media downloads 403 (see README Installation step 4)
- `venv-sabr/` (repo root, optional, gitignored) — SABR dev build of yt-dlp ([PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515), still unmerged as of 2026-10-25) + `yt-dlp-getpot-wpc` (needs Google Chrome), used only by `main.py --sabr` (full download, or comments-only via `--sabr --comments-only` / `--sabr-comments-only`). **Fallback only:** it was the sole working full-video path on VPN/distrusted IPs from 2026-08-02 to 2026-08-19, when YouTube capped the `android_vr` client's media URLs at a few hundred KB; yt-dlp ≥ 2026.08.19 (`visionos`, later `tv_samsung` clients) downloads whole files on those IPs again (verified 2026-10-27 on a VPN with 2026.10.26). Never install bgutil into `venv-sabr` (outranks wpc, breaks video). Setup + known nodriver 0.50.3 UTF-8 fix: README → "SABR downloads"

**Python packages:**

- `click` — CLI framework
- `requests` — Kick API calls
- `pytz` — timezone handling
- `browser-cookie3` — Firefox cookie support
- `playwright` — headless Firefox for Kick live fallback (`playwright install firefox` after pip install)

## Running

```zsh
# YouTube video (always quote the URL — ? is a zsh glob wildcard)
python src/main.py "https://www.youtube.com/watch?v=VIDEO_ID"
python src/main.py --metadata-only --comments "https://www.youtube.com/watch?v=VIDEO_ID"
python src/main.py --transcript-only "https://www.youtube.com/watch?v=VIDEO_ID"
python src/main.py --comments-only "https://www.youtube.com/watch?v=VIDEO_ID"
python src/main.py --sabr-comments-only "https://www.youtube.com/watch?v=VIDEO_ID"  # = --sabr --comments-only
python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort top "https://www.youtube.com/watch?v=VIDEO_ID"  # top 100, no replies

# YouTube channel: 10 newest videos, resumable (skips IDs already in the archive)
python src/main.py --max-videos 10 --archive channel_archive.txt "https://www.youtube.com/@ChannelName/videos"

# Kick channel: 5 newest finished VODs (live stream skipped), resumable
python src/main.py --max-videos 5 --archive kick_archive.txt "https://kick.com/username/videos"

# Kick live stream (yt-dlp first, Playwright fallback auto)
python src/main.py "https://kick.com/username"

# Kick VOD + full chat
python src/kick_vod_downloader.py "https://kick.com/username/videos/UUID"
python src/kick_vod_downloader.py --chat-only "https://kick.com/username/videos/UUID"
```

## Notes

| File | Purpose |
| --- | --- |
| `_doc/programming_notes.md` | Troubleshooting log — dated problem/cause/fix entries |
| `_doc/programming_reference.md` | Thematic reference — API links, how-to notes, reference tables |

## Important Context

- **Always quote YouTube URLs** in zsh — `?` in `?v=...` is a glob wildcard and causes `no matches found` before Python runs.
- **English subtitles:** YouTube returns subtitles with locale codes like `en-US`, `en-GB`, `en-AU`. The downloader tries all variants (`en`, `en-US`, `en-GB`, `en-AU`) to maximize compatibility.
- **Output folders:** YouTube → `outputN/`; Kick VOD → `kick_outputN/`. A new folder is created per run.
- **Kick VOD chat API:** `GET web.kick.com/api/v1/chat/{channel_id}/history?start_time=ISO8601`. Time-windowed polling in 5-second windows from `start_time` to `start_time + duration`. 300 ms delay between requests is safe; increase with `--chat-delay` if 429s appear.
- **Kick VOD details (v2.7.1):** `GET kick.com/api/v1/video/{uuid}` is retired (`405`, `Allow: DELETE`), and the old list `kick.com/api/v2/channels/{slug}/videos` has an empty `source`. Details come from `GET web.kick.com/api/v1/channels/{channel_id}/videos` (`data[]`, keyed by the UUIDv7 `id` that browser URLs use; top-level `title`, `start_time`, `duration` in seconds, `channel.id`/`slug`, `is_live`; about 30 days of VODs), with `channel_id` from `kick.com/api/v2/channels/{slug}`. A legacy UUIDv4 is matched through the old list's `video.uuid` → `start_time` (±5 s). Never hand yt-dlp a legacy-UUID URL: its `kick:vod` extractor (≥ 2026.10.26) accepts only UUIDv7 ([yt-dlp #17284](https://github.com/yt-dlp/yt-dlp/issues/17284)), so the script rebuilds the page URL from the list's `id`. Details: `_doc/programming_notes.md` → "Kick VOD 405 Method Not Allowed".
- **Kick channel downloads (v2.9.0):** `kick.com/<user>/videos` routes to `download_channel()` (yt-dlp has no Kick channel-list extractor). The list from `fetch_vod_list()` includes the current stream (`is_live: true`, `duration: 0`); `list_vods()` drops it before `--max-videos` is applied. The archive uses `kick <id>` lines, written only after `download_vod()` returns. User guide: README → "Kick channel: newest VODs".
- **Kick `duration` field:** May be seconds or milliseconds. Values > 259200 (3 days in seconds) are treated as milliseconds and divided by 1000.
- **`vod_offset` column:** First column of `<title>_chat.csv`. Formatted `H:MM:SS`. Gives the playback position in the video for each chat message: `message_timestamp − vod_start_time`. Use it to seek directly in VLC/mpv/video editors.
- **Comments and channels:** `--comments` only processes the most recently created `.info.json`. Do not use `--comments` when downloading a channel (multiple videos).
- **`--max-videos` / `--archive` (v2.7.0):** `--max-videos` is yt-dlp `playlistend` (never `max_downloads` — its `MaxDownloadsReached` would abort before the metadata pass); it applies per nesting level, so a bare channel URL also limits tabs. `--archive` is `download_archive`, but in the two-pass full download only the video pass gets the file; the metadata pass gets a pre-run snapshot **set** (`_read_archive_ids()` — yt-dlp treats a non-path as a read-only archive), or it would skip what the video pass just recorded. `skip_download` passes don't write the archive unless `force_write_download_archive` is set, so the single-pass modes set it.
- **Comment limit options (v2.8.0):** the five `--max-*` comment options map one-to-one to yt-dlp's `max_comments` fields (total, parents, replies, replies per thread, depth); keep the names, order and meanings in step with yt-dlp. In the `--sabr` command, all YouTube extractor arguments go in **one** `--extractor-args youtube:a=…;b=…` (a second one replaces the first, dropping `formats=duplicate`). User guide: README → "Limiting comments".
- **Kick live stream fallback:** `main.py` detects `kick.com/<username>` URLs (not VOD/clip paths), tries yt-dlp, then calls `download_kick_live()` from `kick_live_downloader.py`. If both fail, run `kick_live_downloader.py --headful` directly to bypass Cloudflare.
- **CSV safety:** chat messages/usernames are written to CSVs verbatim (no formula-prefix escaping, by design — data is used for analysis). Don't open chat CSVs directly in Excel; see the README "Opening chat CSVs safely" section.
