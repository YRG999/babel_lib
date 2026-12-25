# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.4.1] - 2026-12-25

### Fixed

- **The 5–15 s BitChute pause now separates every video of a channel or playlist, in both passes.** It used yt-dlp's `sleep_interval`, which waits just before the file download, after the video's API requests. A video whose requests timed out got no pause, so the next video's requests followed 1 s later, and the metadata pass never paused. The pause is now in the `match_filter`, before each list entry is looked up (`BITCHUTE_PAUSES['between_videos']`), and prints `BitChute: pausing N s before the next video...`. A single video URL no longer waits 5–15 s before its download.
- **`--max-videos` explains yt-dlp's `Downloading item 1 of M`.** M counts every channel entry up to the last one picked, including archived and live ones, so it could be larger than N and looked as if the limit was ignored. The run now prints `--max-videos N: downloading N new video(s). yt-dlp will show "item N of M" because …` before the downloads.
- **A timeout in the metadata pass no longer blames `--no-archive`.** That pass's archive is a read-only set, so it isn't tried again; the hint now says so and suggests `--metadata-only` for a video's missing details.

## [3.4.0] - 2026-12-24

### Changed

- **`--max-videos N` counts only videos the run downloads.** Videos already in the download archive are passed over, like live and scheduled streams, so a rerun of `--max-videos 5` gets the next 5 instead of skipping the 5 it already has. `_pick_videos()` matches entries to archive lines with yt-dlp's `make_archive_id()`. The run prints how many archived videos it passed over, or `No video left to download` when all are archived. The listing pauses between BitChute requests too. Kick channel downloads already worked this way. Not in `--sabr` runs.

## [3.3.0] - 2026-12-24

### Added

- **A download that fails with a connection timeout is tried again,** in 30 s and then 90 s (`TIMEOUT_RETRY_WAITS` in `downloader.py`). A channel or playlist is tried again only when the pass writes the archive file, so saved videos are skipped. `_ErrorRecordingYoutubeDL` keeps yt-dlp's error messages to tell a timeout apart. Prompted by BitChute dropping connections after a 24-video run: `_doc/programming_notes.md` → "BitChute timeouts".
- **BitChute downloads pause:** 1 s before each request and 5–15 s before each video (`BITCHUTE_PAUSES`: yt-dlp's `sleep_interval_requests`, `sleep_interval`, `max_sleep_interval`).

### Changed

- **The hint after a failed download fits the error:** a timeout gets advice to wait and download fewer videos at a time, and the `--cookies` hint appears only for YouTube URLs.

### Fixed

- **A BitChute video URL's default archive is its channel's,** `bitchute_<channel>.txt` (from `channel_id`), not `youtube_other.txt` or `youtube_<profile ID>.txt`.

## [3.2.0] - 2026-12-24

### Added

- **Short BitChute channel URLs work.** `main.py` rewrites `bitchute.com/<name>` to `https://www.bitchute.com/channel/<name>/` (new `_normalize_bitchute_url()`), the only channel form yt-dlp's `BitChuteChannel` extractor matches. Before, the short form fell to yt-dlp's generic extractor and failed. BitChute's own pages (`search`, `video`, …) are left unchanged. The default archive is `bitchute_<name>.txt` (`_archive_channel()`), not `youtube_<uploader>.txt`. README: new "BitChute and other sites".

## [3.1.1] - 2026-12-24

### Changed

- **Comments in `kick_vod_downloader.py` name the scripts that read its files,** so whoever changes a file's layout sees which script to check. `metadata.json` is read by `youtube-study/organize/rename_outputs.py`, which skipped every Kick folder after 2.7.1 changed that file's layout. The `_chat.csv` columns are read by `youtube-study/analysis/kick-csv-analysis.py`. That second note moved here from `CLAUDE.md`, to keep that file small. Docs only, no behaviour change.

## [3.1.0] - 2026-12-15

### Changed

- **YouTube channel and playlist downloads skip live and scheduled streams,** as Kick channel downloads skip the current stream. Before, a scheduled stream at the top of a channel was "downloaded": the video pass failed, and the metadata pass then followed its live chat until the stream ended, so the run seemed to hang. Skipped entries print `Skipping "<title>": live now` or `: a scheduled stream that hasn't started`. A video URL given directly is never skipped. `downloader.py` sets a yt-dlp `match_filter` (new `_match_filter()`) that applies only to entries of a list, which carry a `playlist_index`. `--sabr` runs are unchanged.
- **`--max-videos N` counts only finished videos.** The new `_choose_videos()` lists the channel first (`process=False`, so only the pages needed are read), picks the first N finished videos at each level of the list with `_pick_videos()`, and sets `playlistend` to the furthest position needed. The filter skips any other entry, because `playlistend` applies to every level, so another tab could reach further than needed. If the listing fails, the run warns and uses the first N entries as before.
- README "Live chat download progress": what each part of yt-dlp's live chat progress line means (`frag N` is batches so far; the time is time spent, not time left; `0.00B/s` doesn't apply), why a chat can take many minutes or last until a live stream ends (there is no timeout), how to tell working from stalled, and how to stop early and convert the `.live_chat.json.part` left behind. Docs only, no behaviour change.

## [3.0.0] - 2026-12-15

### Changed

- **Every download keeps a download archive by default,** so a video or VOD downloaded before is skipped. The file is `src/archive/<site>_<channel>.txt` (for example `youtube_ChannelName.txt` or `kick_username.txt`), with the mode added for the other modes (`_metadata-only`, `_transcript-only`, `_comments-only`, `_video-only`, `_chat-only`). For a YouTube URL without the channel's @handle, the channel is looked up with yt-dlp first; if that fails, the file is `youtube_other.txt`, and the run prints yt-dlp's reason. Kick live streams keep no archive.
- **`--archive` is renamed `--archive-name`.** The old name is removed: a command with `--archive` stops with `No such option`. A file you named before keeps working under `--archive-name`.
- A single Kick VOD through `main.py` now uses the archive too (before, `--archive` was rejected for it). `kick_vod_downloader.py` run directly keeps no archive. Its download code moved from `main()` into `download_from_url()`.
- A Kick channel run's closing error lists each failed VOD on its own line, with start time, title and `kick_outputN/` folder, marked as safe to delete. VODs not started because of the disk check are listed separately.
- A single YouTube video already in the archive prints `Nothing new to download` and its empty `outputN/` folder is removed, instead of `Warning: outputN is empty — the download likely failed`.

### Added

- `--no-archive`: keep no archive for this run, so everything is downloaded and nothing recorded. It can't be combined with `--archive-name`.
- **Free disk space check** before a folder is made: 10 GB for a YouTube video or Kick live stream, 1 GB for the YouTube `--*-only` modes (once, at the start), and, for each Kick VOD, 3 GB per hour of the VOD with at least 10 GB, or 1 GB with `--chat-only`. In a Kick channel run, a failed check stops the run instead of starting VODs that can't fit. The check is in the new shared package `ytcommon/` at the repo root, installed once with `pip install -e .`.

## [2.11.0] - 2026-12-14

### Changed

- `--archive` with a file name alone (`--archive channel_archive.txt`) now keeps the file in `src/archive/`, whatever folder the command is run from. The folder is created when needed and is gitignored. Before, the file was created in the folder the command was run from, where Git did not ignore it.
- A path that names a folder (`--archive ./channel_archive.txt`, `--archive ~/lists/channel_archive.txt`) is used as given, as before.
- Every `--archive` run prints the full path of the archive file it uses.

### Added

- A warning when a file with the given name exists in the current folder but not in `src/archive/`: an archive made by an earlier version is no longer read until it is moved.

## [2.10.0] - 2026-12-12

### Removed

- The `<title>_deduped.txt` transcript copy and `remove_dupe_lines.py`. `vtt_to_text.py` already skips a line equal to the one before it, so the second pass never removed anything: in a check of 64 saved transcripts, every `_deduped.txt` was byte-for-byte identical to its `.txt`. Transcript runs now write only the `.txt`.

## [2.9.0] - 2026-12-12

### Added

- Kick channel downloads: `main.py` accepts a channel's video page, `kick.com/<username>/videos`, and downloads its newest finished VODs, each into its own `kick_outputN/` folder exactly as a single VOD URL does. `--max-videos N` takes the N newest; without it, every VOD Kick still lists (about 30 days, one response, no pages). A stream that is live now is left out before counting. `--archive FILE` skips VODs already recorded as `kick <id>` lines and records each one after it downloads without error. One failed VOD is reported and the run goes on, ending with an error that lists the failures. `--video-only`, `--chat-only` and `--chat-delay` apply to every VOD; the YouTube-only options are rejected. See README → "Kick channel: newest VODs".
- `kick_vod_downloader.py`: new `fetch_vod_list()` (shared by `find_vod()`), `list_vods()` (finished VODs, newest first), `parse_channel_url()` and `download_channel()`. The body of `main()` after the lookup moved into `download_vod()`; the standalone command behaves as before.
- The chat download prints its minimum time (windows × delay) before it starts.

### Changed

- `--max-videos` and `--archive` are still rejected for a single Kick VOD or live stream URL, with a message pointing to the channel `/videos` page.

## [2.8.0] - 2026-12-12

### Added

- Six options to fetch only part of a video's comments, for use with `--comments` or `--comments-only`: `--max-comments`, `--max-comment-parents`, `--max-comment-replies`, `--max-replies-per-thread`, `--max-comment-depth` and `--comment-sort [top|new]`. The five limits are the fields of yt-dlp's `max_comments` YouTube extractor argument, in the same order, and a field left out is sent as `all`. A run that sets any of them prints the value it gives yt-dlp (`yt-dlp comment settings: …`). `main.py` builds the arguments once (new `_comment_extractor_args()`, `_format_extractor_args()`); `downloader.py` passes them as `extractor_args` wherever a pass fetches comments (new `YouTubeDownloader._comment_opts()`), and the `--sabr` command gets them in the same single `--extractor-args youtube:…` argument as `formats=duplicate`, because yt-dlp keeps only the last one given per extractor. The options are rejected without a comments mode and for Kick URLs. See README → "Limiting comments".

## [2.7.1] - 2026-12-05

### Fixed

- Kick VOD downloads failed with `Request failed after 5 attempts: 405 Client Error: Method Not Allowed`: Kick stopped serving `GET kick.com/api/v1/video/{uuid}`, and the old channel list's `source` playlist field is now empty. `kick_vod_downloader.py` now reads the VOD's details from the channel's video list on `web.kick.com` (new `fetch_channel_id()`, `find_vod()`), which uses the same IDs as browser URLs, and downloads the video with yt-dlp from the VOD page URL. Old-style IDs are matched to the new list by start time (new `legacy_start_time()`, replacing `resolve_legacy_uuid()`). A VOD that is still live now stops with a pointer to `main.py`. `metadata.json` now holds the VOD's entry from that list. See `_doc/programming_notes.md` → "Kick VOD 405 Method Not Allowed".
- `fetch_with_retry()` raises at once on `405`, as on `404`, instead of retrying a permanent error four times.

## [2.7.0] - 2026-11-28

### Added

- `--max-videos N` (YouTube channel/playlist URLs): only the first N entries — for a channel tab, the N newest. Maps to yt-dlp's `playlistend`, not `max_downloads`: the latter raises `MaxDownloadsReached`, which would end the first pass in `download_video_info_comments`'s `except` and silently skip the metadata pass. `playlistend` applies at each level of a nested list, so on a bare channel URL (a list of tabs) it also limits the tabs; README recommends a `/videos`, `/shorts` or `/streams` URL.
- `--archive FILE` (YouTube): yt-dlp download archive, so a channel download skips videos already done and can be resumed. The path is made absolute before `main.py` changes into the new `outputN/`. In a full (two-pass) download, the video pass reads and writes the file, recording each video once saved (a failed one is retried next run); the metadata pass gets a **set** of the IDs archived before the run (new `_read_archive_ids()`), which yt-dlp accepts as a read-only archive — otherwise it would skip every video the video pass had just recorded. `--metadata-only`, `--transcript-only` and `--comments-only` set `force_write_download_archive`, because yt-dlp doesn't record `skip_download` runs otherwise (same for `--sabr --comments-only` via `--force-write-archive`). Both options are passed to the `--sabr` command too, and rejected for Kick URLs.
- With `--archive`, a full download that saved no video now prints `No new video saved in outputN. Videos already in the archive are skipped…` instead of the "only metadata/chat" warning, since that's the normal result of a rerun with no new uploads.

## [2.6.4] - 2026-11-19

### Fixed

- Misleading end-of-run messages in `main.py`:
  - **Ctrl-C** printed `Warning: outputN is empty — the download likely failed`, because the `finally:` block can't tell a cancellation from a failure. It now catches `KeyboardInterrupt`, prints `Interrupted — nothing was saved in outputN.` (or `Interrupted — partial output in: outputN`), and re-raises.
  - **A full download that saved no video** printed `All output files saved in: outputN`. This happens with an age-restricted video without `--cookies`: the video pass fails, but the metadata pass still writes the chat, description and `.info.json`. The run now prints `Warning: no video file was saved in outputN — only metadata/chat.` when the default mode leaves no `.mp4`, `.mkv` or `.webm` (new `VIDEO_EXTENSIONS` constant).
- `--cookies` downloads failed in a loop of `Error fetching PO Token from "bgutil:script-deno"/"bgutil:script-node" ... returncode 1`, and the script printed `Failed to generate an integrity token`. With account cookies, yt-dlp uses the `web_creator` client and passes its innertube context to bgutil. bgutil 1.3.1 then took its BotGuard challenge from `/att/get`, which fails for that context. Upgraded `bgutil-ytdlp-pot-provider` to **2.0.2** (`>=2.0.2` in both requirements files). Since 1.3.2 it mints tokens from the homepage challenge, and 2.0.0 also fixes a remote code execution advisory (GHSA-qpv9-8xfj-xx9m). The cloned script must be rebuilt at the same version. See README Installation step 4, which now needs Node.js ≥ 22.
- `downloader.py`: when yt-dlp reports errors and `--cookies` wasn't used, a hint follows the warning: re-run with `--cookies` while logged in to YouTube in Firefox if the error says "Sign in to confirm your age" or the video is members-only or private.

### Changed

- README "SABR downloads": the status now opens with "You no longer need `--sabr`", followed by a table of the August 2026 problems, what fixed each one (bgutil PO token provider, still required; `--sabr`, superseded by yt-dlp 2026.08.19's `visionos`/`tv_samsung` clients; two-pass download, still in place) and when to fall back to `--sabr`. The `--sabr` option row links to that section. Docs only, no behaviour change.
- README: replaced "above"/"below" references with named, linked sections (e.g. `see [SABR downloads](#sabr-downloads---sabr)`, `see [VOD replays](#vod-replays)`, "this section's status table") so they make sense to screen-reader users and anyone not reading the page top to bottom.

## [2.6.3] - 2026-11-15

### Fixed

- YouTube downloads produced an empty output folder. Two separate failures with yt-dlp 2026.10.26:
  1. The video pass failed with `ERROR: generator raised StopIteration` right after `[info] Testing format <id>`. The video was post-live (a stream that recently ended), and its best video format (399) was listed with **zero fragments** because yt-dlp's one HEAD request for that format's segments failed. `check_formats: 'selected'` (added in 2.4.2) test-downloads the chosen format, and yt-dlp's DASH test path calls `next(iter(fragments))` on the empty list. The `StopIteration` escapes yt-dlp's error handling and becomes a `RuntimeError` (PEP 479), which aborts format selection. Without `check_formats`, the download failed differently: `ERROR: The downloaded file is empty` for the video, leaving only the `.m4a` audio. Fixes: `check_formats` is removed (it never could detect the per-URL data cap it was added for, and that cap no longer applies since yt-dlp 2026.08.19). The video pass's `format` is now a selector from the new `_skip_empty_formats('bv*+ba/best')`. If a chosen format (or a part of a video+audio merge) has an empty fragment list, it is dropped with a `Skipping format(s) …` message and selection reruns, so the next-best working video is downloaded. Only chosen formats are checked, so normal videos cost no extra requests.
  2. The metadata pass, `--transcript-only`, `--metadata-only` and `--comments-only` failed with `Requested format is not available`. They requested `format: 'best'` (a combined audio+video file), which YouTube's current clients no longer offer, and yt-dlp selects a format even when `skip_download` is set. These passes now share a `meta_base` dict with no `format` and with `ignore_no_formats_error: True`, so yt-dlp warns and still writes subtitles, live chat, description, `.info.json` and comments.
- `kick_vod_downloader.py`: cleared two Pylance type errors (`reportOptionalOperand` in `resolve_legacy_uuid()`, `reportArgumentType` on the yt-dlp `subprocess.run` call). In both, a value that can't actually be `None` at that point was typed `X | None`. The `best_diff` check now rules out `None` explicitly, and an `assert video_url is not None` restates the existing guarantee before the download. Runtime behaviour is unchanged.

### Changed

- README: removed the out-of-date `src/add_vod_offset.py`, `src/filter_chat.py` and `src/timestamp_converter.py` entries from Project Structure, and replaced the "Backfill: vod_offset" and "Filtering chat noise" sections. Those scripts moved to `youtube-study/analysis/` on 2026-06-30, so the documented `python src/...` commands no longer worked. A short "Analysing Kick chat" section now lists the analysis scripts and links to `youtube-study/analysis/README.md`. The `filter_chat.py` options table and the `add_vod_offset.py` re-run note moved there.

## [2.6.2] - 2026-10-27

### Fixed

- `kick_vod_downloader.py` (and `main.py`, which routes Kick VOD URLs to it): video downloads failed with `ERROR: [kick:vod] <id>: NOT_FOUND: Requested resource not found`. yt-dlp 2026.10.26 rewrote its Kick VOD extractor to call `POST web.kick.com/api/v1/stream/{id}/playback`, which only accepts new-style UUIDv7 IDs, but the downloader always passed yt-dlp a `kick.com/<slug>/videos/<legacy UUIDv4>` URL. The downloader now passes yt-dlp the direct HLS `master.m3u8` from the VOD metadata's `source` field (yt-dlp's generic HLS downloader, no Kick API involved), which works for both ID styles. If `source` is missing, a UUIDv7 input URL falls back to yt-dlp's Kick extractor (login/subscription checks included); a legacy-ID URL with no `source` now fails early with a clear message instead of an opaque yt-dlp error (`--chat-only` is unaffected). The chosen source is echoed, with any query string stripped. Chat download and metadata still use the legacy UUID via `api/v1/video/{uuid}`.

## [2.6.1] - 2026-10-27

### Changed

- Docs only, no code changes. `--sabr` / `--sabr-comments-only` are now documented as a fallback rather than the required path on VPN/distrusted IPs. The per-URL data cap fixed by 2.5.0 applied to the `android_vr` client's media URLs; YouTube killed that client on 2026-08-17 ([yt-dlp #17456](https://github.com/yt-dlp/yt-dlp/issues/17456)) and yt-dlp 2026.08.19 removed it from the defaults, adding the `visionos` client ([#17184](https://github.com/yt-dlp/yt-dlp/pull/17184), [#17461](https://github.com/yt-dlp/yt-dlp/pull/17461)); 2026.10.21 added `tv_samsung` as a default. Verified with stable yt-dlp 2026.10.26 on a commercial VPN exit: the default `main.py` path downloaded a full 4K video + audio + subtitles, and the comments API paged normally, with no 403 and no `--sabr`. README ("SABR downloads", option table), both `CLAUDE.md` files, and `_doc/programming_notes.md` updated; the retire-`venv-sabr` TODO is pushed to 2027-01 because [PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515) is still unmerged (last activity 2026-10-25).

## [2.6.0] - 2026-10-03

### Added

- `main.py`: `--sabr` can now be combined with `--comments-only` to fetch only comments via the SABR dev build in `venv-sabr`, plus a new `--sabr-comments-only` shorthand for the same thing. In this mode `_download_youtube_sabr()` runs a lighter yt-dlp command (`--skip-download --ignore-no-formats-error --write-info-json --write-comments`, no format selection, subtitles, or description), and only `extract_comments()` runs afterwards. The output matches `--comments-only`: `<title>_comments.csv` plus the kept `.info.json`. `--sabr` is still rejected with `--metadata-only` and `--transcript-only`, and for Kick URLs.

## [2.5.2] - 2026-08-27

### Fixed

- `--sabr`: the `yt-dlp-getpot-wpc` PO token provider (in `venv-sabr`) can fail to attach to the throwaway Chrome instance it just launched (`PoTokenProviderError('failed to start browser: ... Failed to connect to browser')`) and retries with a new one; because the exception fires before the plugin stores a reference to the failed browser, that Chrome process was never closed. `_download_youtube_sabr()` now runs the `venv-sabr/bin/yt-dlp` subprocess in its own process group (`start_new_session=True`) and kills any survivors in that group (`os.killpg(..., signal.SIGKILL)`) once it exits, cleaning up any such orphan. Silent in the common case (no leftovers); prints a warning to stderr only when it actually kills one.

## [2.5.1] - 2026-08-18

### Fixed

- `--transcript-only`, `--metadata-only`, and `--comments-only` could fail completely (e.g. a transient PO token error) and still print `"All output files saved in: outputN"`, because `downloader.py` set `ignoreerrors: True` and `no_warnings: True` on the yt-dlp options and swallowed the result, `convert_transcripts()` silently no-op'd when no `.vtt` files existed, and `main.py`'s `finally` block always printed the success message. Now: yt-dlp warnings are no longer suppressed, a non-zero return from `ydl.download()` prints an explicit warning, `convert_transcripts()` reports when no subtitle files were found, and the final message warns instead of claiming success when the output folder ends up empty.
- `downloader.py`: `'remote_components': 'ejs:github'` was a bare string, which yt-dlp iterated character-by-character (`WARNING: Ignoring unsupported remote component(s): j, g, t, u, e, b, h, :, i, s`) and rejected in full — it should be `['ejs:github']`. This had been silently defeating the security-recommended remote-components setting (see CLAUDE.md "Security Practices") since it was added; the warning was previously hidden by `no_warnings: True`.

## [2.5.0] - 2026-08-18

### Added

- `main.py`: new `--sabr` flag (YouTube full-download mode only) — downloads the video via YouTube's SABR streaming protocol using the dev build of yt-dlp ([PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515)) installed in a separate, gitignored `venv-sabr` virtualenv, leaving the pinned stable yt-dlp untouched. SABR is not subject to the per-URL data cap YouTube applies to regular https media URLs on distrusted IPs (see 2.4.2 below), making this the only working full-video path on VPN exits. Subprocess call follows the repo security practices (list args, `--` before the URL). Mutually exclusive with the `*-only` modes and Kick URLs. See README "SABR downloads" for one-time setup.
- PO tokens for the SABR path come from [yt-dlp-getpot-wpc](https://github.com/coletdjnz/yt-dlp-getpot-wpc) (browser-attested, via a logged-out throwaway Chrome instance) instead of bgutil: SABR video streams re-validate the token mid-stream and reject bgutil's synthetic tokens at ~5 MB ("This stream requires a GVS PO Token to continue and the one provided is invalid"). bgutil must not be installed in `venv-sabr` (it outranks wpc). Known issue documented in the README: `nodriver` 0.50.3 needs a one-time UTF-8 re-encode of `cdp/network.py`.

## [2.4.2] - 2026-08-18

### Fixed

- YouTube downloads failing with `ERROR: unable to download video data: HTTP Error 403: Forbidden` (with or without `--cookies`), while format listing still worked. Two independent causes, both required for the fix:
  1. **Missing PO token provider.** YouTube now requires a GVS PO token to serve media URLs, and no provider was installed (`yt-dlp -v` showed `PO Token Providers: none`). Fix: added the [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) plugin (`>=1.3.1`, recommended by the [yt-dlp PO-Token-Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide)) to `requirements.txt`, used in script mode: its generation script must be cloned and built once at `~/bgutil-ytdlp-pot-provider` (Node.js ≥ 20) — see README Installation step 4. The plugin auto-registers with yt-dlp for both the library path (`downloader.py`) and the subprocess path (`main.py` Kick fallback).
  2. **Per-URL data cap on media URLs (IP-reputation enforcement).** Even with a valid PO token, YouTube served only the first few hundred KB of any media URL to this connection (a VPN exit IP), then 403'd: 10 KB test fetches always succeeded, full downloads always failed, and 64 KB-chunked downloads died after ~400 KB. This is server-side throttling of a distrusted IP, not something client code can bypass (HLS fallback was explored but YouTube stopped offering HLS manifests to the session, and the `ios` client's HLS needs a PO token variant the bgutil provider doesn't generate). Mitigations in `downloader.py`: the default mode is now split into two yt-dlp passes — the video alone first (its URLs are used immediately after extraction), then metadata + subtitles + live chat (`skip_download`) second — and the video pass sets `check_formats: 'selected'` to skip outright-dead format URLs (the small test fetch cannot detect the data cap itself). Single-pass behavior for `--metadata-only`, `--transcript-only`, and `--comments-only` is unchanged (they never download video). Full resolution requires a reputable IP (e.g. a different VPN exit or a direct connection).

## [2.4.1] - 2026-08-02

### Fixed

- `kick_vod_downloader.py`: support Kick's new-style UUIDv7 video URLs. Kick's frontend now puts UUIDv7 IDs in `/videos/` URLs, but the `api/v1/video/{uuid}` metadata endpoint (also used internally by yt-dlp) only accepts the legacy UUIDv4 IDs, so downloads failed with `404 Client Error`. On a 404, the downloader now decodes the timestamp embedded in the UUIDv7 and matches it against `start_time` in `api/v2/channels/{slug}/videos` to recover the legacy UUID, then uses that for both the metadata fetch and the yt-dlp video download. Limitation: the channel listing only returns the latest 30 VODs (no pagination), so older VODs with new-style URLs fail with an explanatory error. Legacy-UUID URLs work unchanged.
- `kick_vod_downloader.py`: a 404 from the Kick API is no longer retried 5 times with backoff — it fails (or triggers UUID resolution) immediately. Other 4xx errors (e.g. transient Cloudflare 403s on the chat API) still go through the retry loop.

## [2.4.0] - 2026-06-10

### Added

- `main.py` / `downloader.py`: new `--comments-only` flag — downloads only a video's comments (no video, subtitles, or live chat) and extracts them to `<title>_comments.csv`. The raw `.info.json` is kept alongside the CSV for debugging or re-extracting later. Mutually exclusive with `--metadata-only` and `--transcript-only`. Replaces the comments-only capability of the legacy `comments.py` (removed in 2.3.0, broken; the standalone original remains at `ytdownload/comments.py`).

## [2.3.0] - 2026-06-10

### Added

- `main.py`: auto-detect Kick VOD URLs (`kick.com/username/videos/UUID`) and route them transparently to `kick_vod_downloader.py`. VOD options (`--video-only`, `--chat-only`, `--chat-delay`) are now available in `main.py` for Kick VODs alongside existing YouTube and Kick live stream support.

### Security

- `downloader.py`: removed `nocheckcertificate: True` — TLS certificate verification is now enabled for all yt-dlp traffic. No documented reason existed for disabling it.
- `downloader.py`: switched `remote_components` from `ejs:npm` to `ejs:github`, the source yt-dlp itself recommends, reducing supply-chain exposure of the remotely fetched JS challenge solver.
- `kick_live_downloader.py`: the printed ffmpeg command no longer includes the `-headers` value, which contained live Kick session cookies; it is shown as `<redacted>`.
- `firefox_cookie_export.py`: `cookies.txt` is now created with `0600` permissions since it contains plaintext session cookies.
- `main.py`, `kick_vod_downloader.py`: yt-dlp subprocess calls now pass `--` before the URL so a URL-shaped argument starting with `-` cannot be parsed as a yt-dlp option (e.g. `--exec`).
- `requirements.txt` (app and repo root): added minimum-version pins and the missing `playwright` dependency (with a note that `playwright install firefox` is also required).

### Fixed

- `kick_live_downloader.py`: the ffmpeg `-headers` value used literal `\r\n` text (escaped backslashes) instead of real CRLF characters, so the User-Agent/Referer/Cookie headers were sent mangled.
- `add_vod_offset.py`: no longer crashes with `NameError` on a header-only (empty) CSV.
- `filter_chat.py`: no longer crashes on rows with a blank `vod_offset` (which `kick_vod_downloader.py` writes when a timestamp is unparseable). Such rows keep the emote-only and internal-repetition filters but skip the time-window filters.
- `kick_vod_downloader.py`: `fetch_with_retry` now raises an error after exhausting retries on repeated 429 responses instead of silently returning an empty result.
- `livechat_to_csv.py`: timestamps are now rendered in UTC (matching the Kick chat CSV) instead of local time.

### Removed

- `comments.py`: legacy module, unused by `main.py` and broken (called `.strftime()` on a string, returned `None` where a filename was expected).

## [2.2.2] - 2026-05-13

### Fixed

- `downloader.py`: support English subtitle variants (`en-US`, `en-GB`, `en-AU`) in addition to `en`. YouTube returns locale-specific subtitle codes, so the downloader now tries multiple variants to improve transcript compatibility across videos.

## [2.2.1] - 2026-03-30

### Fixed

- `kick_live_downloader.py`: `--use-profile` now extracts Firefox cookies via `browser_cookie3` instead of `launch_persistent_context`, which fails on macOS due to GPU Helper / XPC entitlement restrictions. Cookies are injected into a regular headless context via `add_cookies`.
- `kick_live_downloader.py`: Firefox cookie `expires` values returned by `browser_cookie3` in milliseconds (values `> 32503680000`) are now divided by 1000 before passing to Playwright, which expects seconds.
- `kick_live_downloader.py`: added `-movflags +frag_keyframe+empty_moov` to the ffmpeg command so the output MP4 is playable even if the download is interrupted mid-stream (previously the moov atom was never written on Ctrl+C).
- `kick_live_downloader.py`: switched ffmpeg audio from `-c copy` to `-c:a aac` (re-encode) to fix audio/video sync. HLS segment timestamp discontinuities cause drift when audio is stream-copied; re-encoding forces ffmpeg to resync presentation timestamps. Video is still copied (`-c:v copy`). `-bsf:a aac_adtstoasc` removed (only needed for stream copy). `-avoid_negative_ts make_zero` retained.
- `kick_live_downloader.py`: output is now saved to a new `kick_outputN/` folder (matching `kick_vod_downloader.py` behaviour). If `--out` includes a directory path the folder creation is skipped.

## [2.2.0] - 2026-03-30

### Added

- `filter_chat.py`: standalone CLI to filter noise from Kick VOD chat CSVs. Applies four passes in order: (1) emote-only removal — messages whose entire content is `[emote:ID:name]` tokens; (2) internal repetition removal — messages where the same 5-word sequence appears 3+ times (copy-paste spam); (3) per-user dedup — suppresses identical messages from the same user within a rolling time window (default: 120 s); (4) reaction flood suppression — short messages (default: ≤ 15 chars) seen more than N times (default: 5) within a sliding window (default: 30 s) are dropped. All thresholds are configurable via flags. Prints a per-filter breakdown on completion. Output written to `<input>_filtered.csv`; original is not modified.

## [2.1.2] - 2026-03-27

### Fixed

- `vtt_to_text.py`: function never returned the output path — `main.py` always fell back to recomputing it. Now returns the path correctly.
- `comments.py`: CSV progress logging used `percentage % 10 == 0`, which never triggers for non-round comment counts. Replaced with a threshold tracker.

### Changed

- `livechat_to_csv.py`: extracted `_format_ts`, `_extract_runs_text`, and `_extract_role` helpers to eliminate duplicated logic across renderer types. Added missing `role` key to membership, system, and sticker row dicts for consistency.
- `livechat_to_csv.py`: removed dead "Moderation messages (deleted)" block — it checked `liveChatTextMessageRenderer` after that renderer was already matched and returned earlier.
- `main.py`: collapsed redundant three-branch `if transcript_only / elif metadata_only / else` into `convert_transcripts()` followed by `if not transcript_only`.
- `comments.py`: removed stale filepath comment and commented-out dead function.
- `extract_comments.py`: removed stale editor tip comment.

### Removed

- `utils.py`: unused — `convert_to_eastern` superseded by `extract_comments.py`, `get_user_input` superseded by the click CLI.
- `extract_functions.py`: unused — `extract_text_and_emoji` and `extract_timestamp` superseded by helpers in `livechat_to_csv.py`.

## [2.1.1] - 2026-03-26

### Added

- `kick_vod_downloader.py`: chat CSV now includes a `vod_offset` column (first column, formatted `H:MM:SS`) giving the playback position in the downloaded video for each message, computed as `message_timestamp − vod_start_time`.
- `add_vod_offset.py`: standalone backfill script to retroactively add the `vod_offset` column to existing Kick VOD chat CSVs downloaded before this feature was added. Reads `start_time` from `metadata.json`, computes `H:MM:SS` offset per row, writes to `<name>_with_offset.csv` (original untouched). Handles missing metadata, already-present `vod_offset`, unparseable timestamps, and logs progress every 50,000 rows.

## [2.1.0] - 2026-03-26

### Added

- `kick_vod_downloader.py`: downloads Kick.com VOD replays and full chat history (CSV + NDJSON).
  - VOD metadata (`channel_id`, `start_time`, `duration`) fetched automatically from `kick.com/api/v1/video/{uuid}`.
  - Chat fetched via time-windowed polling of `web.kick.com/api/v1/chat/{channel_id}/history` in 5-second windows.
  - Message deduplication by ID and chronological sort before output.
  - Chat exported to CSV (`timestamp`, `username`, `user_id`, `message`, `type`, `badges`, `color`, `amount`, `message_id`, `metadata`) and raw NDJSON.
  - `metadata.json` saved alongside outputs.
  - `--video-only`, `--chat-only`, and `--chat-delay` flags.
  - Auto-detection of Kick's `duration` field unit (seconds vs. milliseconds).
  - Retry logic with exponential backoff (up to 5 attempts) and `429` rate-limit handling.
  - Output written to a new `kick_outputN/` folder.
- `main.py`: Kick live stream support — detects `kick.com/username` URLs, tries yt-dlp first, and automatically falls back to `kick_live_downloader` (Playwright + ffmpeg) on failure.
- `kick_live_downloader.py`: m3u8 auto-detection via Playwright network interception — `--m3u8` is now optional; the URL is captured from the player's network traffic when omitted.
- `kick_live_downloader.download_kick_live()`: callable function so `main.py` can invoke the fallback directly without a subprocess.

### Changed

- `kick_downloader.py` renamed to `kick_live_downloader.py` to distinguish it from the new VOD downloader.

## [2.0.0] - 2026-03-04

### Added

- `--metadata-only` flag: skip video download and fetch subtitles, live chat, description, and info JSON, then convert transcripts and live chat automatically.
- `--transcript-only` flag: download subtitles only and convert to deduplicated text.
- `--comments` flag: opt-in comment downloading and CSV extraction (previously an interactive prompt).
- `--cookies` flag: opt-in Firefox cookie support (previously an interactive prompt).
- `click` added as a dependency.

### Changed

- `main.py` rewritten as a `click` CLI; URL is now a positional argument instead of an interactive prompt.
- Comments are not downloaded by default (previously prompted each run).
- `downloader.py` `comments_only` parameter replaced by `metadata_only` and `transcript_only`.
- `metadata_only` mode fetches subtitles and live chat in addition to info JSON; `transcript_only` mode fetches English subtitles only (no live chat).

### Removed

- Interactive prompt-based interface in `main.py`.
- `comments_only` parameter from `YouTubeDownloader`.

## [1.3.0] - 2026-02-09

### Added

- `timestamp_converter.py`: EST/epoch timestamp converter utility.
- FFmpeg availability check in `downloader.py` — warns the user if FFmpeg is not installed when downloading video.

## [1.2.3] - 2025-12-19

### Added

- `livechat_to_csv.py`: support for vertical livestream gift rows in live chat export.

## [1.2.2] - 2025-11-29

### Changed

- `downloader.py`: added `remote_components: ejs:npm` option to improve compatibility with yt-dlp.

## [1.2.1] - 2025-11-26

### Changed

- `downloader.py`: relaxed video format preference to `bv*+ba/best` for broader compatibility.

## [1.2.0] - 2025-11-15

### Added

- `firefox_cookie_export.py`: utility to export Firefox cookies for use with yt-dlp.
- `kick_downloader.py`: downloader support for Kick.com streams.
- `livechat_to_csv.py`: expanded live chat event type handling.

## [1.1.1] - 2025-07-30

### Changed

- `remove_dupe_lines.py`: simplified deduplication logic.
- `main.py`: minor tweak to deduplication call.

## [1.1.0] - 2025-07-01

### Added

- `remove_dupe_lines.py`: deduplicate converted transcript lines.
- `livechat_to_csv.py`: expanded CSV output with additional live chat event types.
- `extract_comments.py`: handle edge cases in comment extraction.

### Changed

- `main.py`: orchestrate VTT conversion, live chat CSV export, and comment extraction after download.

## [1.0.0] - 2025-06-20

### Added

- Initial release generated with GitHub Copilot.
- `downloader.py`: yt-dlp-based video downloader with cookie and comment support.
- `main.py`: interactive prompt interface for URL, cookies, and comment options.
- `extract_comments.py`: extract comments from `.info.json` to CSV.
- `livechat_to_csv.py`: convert live chat NDJSON files to CSV.
- `vtt_to_text.py`: convert VTT subtitle files to plain text.
- `comments.py`, `utils.py`, `extract_functions.py`: supporting utilities (latter two removed in 2.1.2).
- `requirements.txt` with initial dependencies.

## Generated by AI

*Text generated by AI.*
