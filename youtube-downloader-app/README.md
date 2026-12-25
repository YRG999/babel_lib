# YouTube Downloader Application

A CLI tool for downloading YouTube videos, metadata, and transcripts using yt-dlp. Automatically converts subtitles to plain text and live chat to CSV.

## Features

- Download video with best-quality audio+video (merged to MP4).
- Download subtitles (English) and live chat, automatically converted to text and CSV.
- Remove repeated caption lines while converting subtitles to text. YouTube auto-captions repeat each line in the next caption block, so the raw `.vtt` has many back-to-back copies; the `.txt` keeps one of each.
- Extract comments to CSV (opt-in).
- `--metadata-only`: skip the video download and fetch subtitles, live chat, description, info JSON, and optionally comments.
- `--transcript-only`: download and convert subtitles only.
- `--comments-only`: download comments only, extracted straight to CSV.
- Limit comments to a number, and fetch the top or the newest first (`--max-comments`, `--comment-sort`).
- Kick: live streams, single VODs with full chat, and a channel's N newest VODs (`--max-videos`).
- Other sites yt-dlp supports, such as BitChute videos and channels (see [BitChute and other sites](#bitchute-and-other-sites)).
- Optional Firefox cookie support for authenticated downloads.
- FFmpeg availability warning when merging streams.
- All output saved to a timestamped `outputN/` folder.

## Project Structure

```text
youtube-downloader-app
├── src
│   ├── main.py                 # CLI entry point (click)
│   ├── downloader.py           # yt-dlp download logic
│   ├── extract_comments.py     # Extract comments from info.json to CSV
│   ├── livechat_to_csv.py      # Convert live chat NDJSON to CSV
│   ├── vtt_to_text.py          # Convert VTT subtitle files to plain text (drops repeated lines)
│   ├── firefox_cookie_export.py # Export Firefox cookies for yt-dlp
│   ├── kick_live_downloader.py # Kick.com live stream downloader (Playwright + ffmpeg)
│   └── kick_vod_downloader.py  # Kick.com VOD + chat downloader
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

Tools for analysing the downloaded files (chat filtering, sentiment, `vod_offset` backfill, timestamp conversion) are in [`youtube-study/analysis/`](../youtube-study/analysis/README.md). See [Analysing Kick chat](#analysing-kick-chat).

## Installation

1. Clone the repository:

   ```zsh
   git clone <repository-url>
   cd youtube-downloader-app
   ```

2. Install the required dependencies:

   ```zsh
   pip install -r requirements.txt
   ```

   Then install the repo's shared `ytcommon` package once, from the repo root (`pip install -e .`), or `main.py` stops with `No module named 'ytcommon'`. Details are in the root README's setup.

3. Install [FFmpeg](https://ffmpeg.org/download.html) for merging audio and video streams into a single MP4 file.

4. Build the YouTube PO token generation script (one-time). YouTube now requires a
   "PO token" to serve video data; without one, downloads fail with
   `ERROR: unable to download video data: HTTP Error 403: Forbidden` even though the
   format listing works. The [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider)
   plugin (installed via `requirements.txt`) generates tokens automatically, but it
   also needs its generation script cloned and built at the default location in your
   home directory (requires Node.js ≥ 22):

   ```zsh
   git clone --depth 1 --branch 2.0.2 https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git ~/bgutil-ytdlp-pot-provider
   cd ~/bgutil-ytdlp-pot-provider/server
   npm ci && npx tsc
   ```

   The pip plugin and the cloned script must be the same version. To upgrade an
   existing clone (e.g. from 1.3.1, which can't make tokens for the logged-in
   `web_creator` client that `--cookies` uses):

   ```zsh
   cd ~/bgutil-ytdlp-pot-provider
   git fetch --depth 1 origin tag 2.0.2 && git checkout 2.0.2
   cd server && npm ci && npx tsc
   pip install -U "bgutil-ytdlp-pot-provider==2.0.2"
   ```

   yt-dlp finds the script there automatically — no configuration or code changes
   needed. A per-run warning about `http://127.0.0.1:4416` being unreachable is
   harmless: it is the plugin probing for its optional server mode before falling
   back to the script.

## Usage

```zsh
python src/main.py [OPTIONS] "URL"
```

> **Note:** Always quote the URL in zsh or bash. The `?` in a YouTube URL (e.g. `?v=...`) is a glob wildcard in the shell — without quotes, the shell tries to expand it against local files and prints `no matches found` before Python runs.

### Options

| Option | Description |
| --- | --- |
| `--cookies` | Use cookies from Firefox for authenticated downloads |
| `--comments` | Download and extract comments to CSV |
| `--metadata-only` | Skip video; fetch subtitles, live chat, description, info JSON, and convert |
| `--transcript-only` | Download subtitles only and convert to plain text |
| `--comments-only` | Download comments only (no video/subtitles/live chat); extract to CSV (info JSON kept) |
| `--video-only` | (Kick VOD or channel) Download video only, skip chat |
| `--chat-only` | (Kick VOD or channel) Download chat only, skip video |
| `--chat-delay N` | (Kick VOD or channel) Milliseconds between chat API requests (default: 300, min: 100) |
| `--sabr` | (YouTube full-download or `--comments-only` mode) **Not needed since yt-dlp 2026.08.19, kept as a fallback.** Download via the SABR dev build of yt-dlp in `venv-sabr` — only if a regular download 403s or dies after a few hundred KB again. Slower (YouTube paces delivery) and briefly opens a minimized Chrome window. Status and setup: see [SABR downloads](#sabr-downloads---sabr) |
| `--sabr-comments-only` | Shorthand for `--sabr --comments-only`: fetch comments only via `venv-sabr` (same fallback status as `--sabr`) |
| `--max-videos N` | (YouTube or BitChute channel/playlist URLs, Kick channel `/videos` page) Download N videos — for a channel, the N newest not yet in the download archive. See [Limiting and resuming a channel download](#limiting-and-resuming-a-channel-download) and [Kick channel: newest VODs](#kick-channel-newest-vods) |
| `--archive-name FILE` | (YouTube, Kick VOD or channel) Use `FILE` as the download archive instead of the default one. See [Where archive files are kept](#where-archive-files-are-kept) |
| `--no-archive` | Keep no download archive for this run: download videos even if an archive lists them, and record nothing. See [Limiting and resuming a channel download](#limiting-and-resuming-a-channel-download) |
| `--max-comments N` | (With `--comments` / `--comments-only`) Fetch at most N comments in total, replies included. See [Limiting comments](#limiting-comments) |
| `--max-comment-parents N` | (With `--comments` / `--comments-only`) At most N top-level comments |
| `--max-comment-replies N` | (With `--comments` / `--comments-only`) At most N replies in total; `0` fetches no replies |
| `--max-replies-per-thread N` | (With `--comments` / `--comments-only`) At most N replies under any one comment |
| `--max-comment-depth N` | (With `--comments` / `--comments-only`) How many levels to fetch: `1` = top-level comments only, `2` = also their replies |
| `--comment-sort [top\|new]` | (With `--comments` / `--comments-only`) Fetch top comments first, or newest first (the default) |
| `--help` | Show help message and exit |

### Examples

Download a video (default — no comments):

```zsh
python src/main.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download with comments:

```zsh
python src/main.py --comments "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download everything except the video (metadata, subtitles, live chat, comments):

```zsh
python src/main.py --metadata-only --comments "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download and convert transcript only:

```zsh
python src/main.py --transcript-only "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download comments only (output folder will contain `<title>_comments.csv` plus the raw `.info.json`, kept for debugging or re-extracting the CSV later):

```zsh
python src/main.py --comments-only "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download only the top 100 comments, without replies (more recipes in [Limiting comments](#limiting-comments)):

```zsh
python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort top "https://www.youtube.com/watch?v=VIDEO_ID"
```

`--metadata-only`, `--transcript-only`, and `--comments-only` are mutually exclusive. Of the three, only `--comments-only` can be combined with `--sabr` (see [SABR downloads](#sabr-downloads---sabr)).

> **Live chat vs. comments:** there is no conflict between the two — live chat is saved to its own `.live_chat.json` file while comments live inside `.info.json`, so downloading a video with `--comments` fetches both (for videos that have both, e.g. finished live streams). In practice most videos only *have* one or the other: live chat exists only for live streams/premieres, and comments are unavailable while a stream is still live.

Use Firefox cookies for a members-only or age-restricted video:

```zsh
python src/main.py --cookies "https://www.youtube.com/watch?v=VIDEO_ID"
```

Without `--cookies`, an age-restricted video fails with `Sign in to confirm your age`. Only the chat, description and `.info.json` are saved, and the run ends with `Warning: no video file was saved`. `--cookies` only works while Firefox is logged in to YouTube. Stale cookies show `The provided YouTube account cookies are no longer valid` in `yt-dlp -v --simulate --cookies-from-browser firefox -- "<video URL>"`, and PO token generation can then fail with `Failed to generate an integrity token`. If that still happens right after logging in, quit Firefox (Cmd-Q) before downloading. yt-dlp reads only `cookies.sqlite`, not the `cookies.sqlite-wal` file where a running Firefox keeps its newest cookies. With cookies, yt-dlp switches to the logged-in `web_creator` client and must generate a PO token first. If you see `Error fetching PO Token from "bgutil:script-node" provider ... returncode 1` followed by `[pot:bgutil:script-deno] Generating ...`, don't press Ctrl-C: yt-dlp is retrying with Deno, which can take 10–30 seconds.

Download a Kick live stream (tries yt-dlp, falls back to Playwright + ffmpeg automatically):

```zsh
python src/main.py "https://kick.com/username"
```

Download a Kick VOD with full chat history:

```zsh
python src/main.py "https://kick.com/username/videos/UUID"
```

Download a Kick VOD video only (skip chat):

```zsh
python src/main.py --video-only "https://kick.com/username/videos/UUID"
```

Download a Kick channel's 5 newest finished VODs (a live stream is skipped; see [Kick channel: newest VODs](#kick-channel-newest-vods)):

```zsh
python src/main.py --max-videos 5 "https://kick.com/username/videos"
```

## Limiting comments

A video can have tens of thousands of comments, and yt-dlp fetches about 1,000 a minute. Six options fetch only part of them. They work with `--comments` and `--comments-only`, and with `--sabr`. They are YouTube-only.

| You want | Options |
| --- | --- |
| Top 100 comments, no replies | `--max-comments 100 --max-comment-replies 0 --comment-sort top` |
| Newest 100 comments, no replies | `--max-comments 100 --max-comment-replies 0 --comment-sort new` |
| 100 comments, each with up to 5 replies | `--max-comment-parents 100 --max-replies-per-thread 5` |
| 20 top comments, no replies (same result with depth) | `--max-comment-parents 20 --max-comment-depth 1 --comment-sort top` |
| Any 100 rows, comments and replies mixed | `--max-comments 100` |

How the options work:

- **The five `--max-*` options are yt-dlp's own `max_comments` fields, in the same order:** total, top-level comments ("parents"), replies, replies per thread, depth. An option you leave out means "no limit" for that field.
- **`--max-comments` counts replies too.** With `--comment-sort top` and nothing else, the replies to the first few popular comments can use up the whole number. Add `--max-comment-replies 0` for top-level comments only.
- **Each run prints the settings it gives yt-dlp,** for example:

  ```text
  yt-dlp comment settings: max_comments=100,all,0,all,all;comment_sort=top
  ```

  The same text works in a plain yt-dlp command: `yt-dlp --extractor-args "youtube:max_comments=100,all,0,all,all;comment_sort=top" …`.
- **"Top" is YouTube's own ranking,** the order of the "Top comments" view on the video page. It is not sorted strictly by likes.
- **Comment times are estimates.** YouTube gives yt-dlp text such as "2 days ago", and yt-dlp works out a time from it. So the `timestamp` column of a newest-first download is close to newest-first, but not exactly in order.
- **A limited download is a sample.** Counts and averages from it describe those comments, not the whole comment section.

### In plain English (Limiting comments)

Downloading every comment on a busy video is like photocopying a whole phone book to look up a few names. These options let you ask for just the first page, either the most popular entries or the most recent ones, and say whether you also want the replies written under each one.

## SABR downloads (`--sabr`)

**You no longer need `--sabr`.** Use the normal `python src/main.py "<url>"` command, even
on a VPN. Since yt-dlp 2026.08.19 it downloads full videos, subtitles and comments again.
It was verified on 2026-10-27 with stable yt-dlp 2026.10.26 on a commercial VPN exit: a full
4K video, subtitles and the comments API all worked with no 403 and no `--sabr`.

Why `--sabr` existed, and what replaced it:

| Problem (Aug 2026) | Mitigation | Status |
| --- | --- | --- |
| YouTube required a PO token for media URLs, and downloads 403'd without one | `bgutil-ytdlp-pot-provider` plugin (v2.4.2, Installation step 4) | **Still required** |
| On distrusted IPs (VPN exits, datacenters), the only remaining direct URLs (`android_vr` client) stopped after a few hundred KB, then 403'd | `--sabr` (v2.5.0) streamed through YouTube's SABR protocol, which has no such cap | **Superseded:** YouTube killed `android_vr` on 2026-08-17. yt-dlp 2026.08.19 switched to the `visionos` client, and 2026.10.21 added `tv_samsung`. Both serve whole files on VPN IPs |
| Media URLs rejected if used too long after extraction | Two-pass download: video first, then metadata and live chat (v2.4.2) | Still in place (harmless) |

Before reaching for this section, update the main venv's yt-dlp (`pip install -U yt-dlp`).
Use `--sabr` only if a regular download starts 403-ing or stopping after a few hundred KB
again, which would mean the cap is back.

`--sabr` stays available in case that happens. yt-dlp's SABR support is still an unmerged dev build
([PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515), open as of 2026-10-25), so it
lives in a **separate virtualenv** (`venv-sabr`, gitignored) and is only used when you pass
`--sabr`; the pinned stable yt-dlp is untouched.

One-time setup (repo root; Google Chrome must be installed):

```zsh
python -m venv venv-sabr
venv-sabr/bin/pip install "yt-dlp[default,curl-cffi] @ git+https://github.com/yt-dlp/yt-dlp.git@refs/pull/13515/head" yt-dlp-getpot-wpc
```

The PR head is rebased on master periodically, so re-run the `pip install` line to refresh
an old `venv-sabr` (a build from before 2026-08-19 predates the client changes in this section's status table). The
maintainer also publishes a prebuilt
[`sabr` pre-release](https://github.com/bashonly/yt-dlp/releases/tag/sabr) of the same branch.

Then:

```zsh
python src/main.py --sabr "https://www.youtube.com/watch?v=VIDEO_ID"
```

To fetch only comments through `venv-sabr` (e.g. when `--comments-only` fails on a VPN IP),
use `--sabr --comments-only` or the `--sabr-comments-only` shorthand. It skips the media
entirely (no format selection is required) and writes `<title>.info.json` plus
`<title>_comments.csv`, the same output as `--comments-only`:

```zsh
python src/main.py --sabr-comments-only "https://www.youtube.com/watch?v=VIDEO_ID"
```

Notes:

- **Token provider:** SABR video streams re-validate the PO token mid-stream and reject
  the synthetic tokens from `bgutil-ytdlp-pot-provider` (downloads die at ~5 MB with
  "This stream requires a GVS PO Token to continue"). `venv-sabr` therefore uses
  [yt-dlp-getpot-wpc](https://github.com/coletdjnz/yt-dlp-getpot-wpc) instead, which
  mints browser-attested tokens by driving a **logged-out, throwaway Chrome instance**
  (fresh temporary profile, cookies cleared, loads only youtube.com). Do not install
  the bgutil plugin in `venv-sabr` — it outranks wpc and breaks video downloads.

- A minimized Chrome window appears during downloads — that's wpc; don't close it.
- Downloads are slower than normal: YouTube paces SABR delivery (a 720p feature-length
  video can take an hour).

- **Known issue:** `nodriver` 0.50.3 (a wpc dependency) ships a non-UTF-8 byte in
  `cdp/network.py` that breaks the plugin with `SyntaxError: Non-UTF-8 code`
  (upstream bug: [nodriver#35](https://github.com/ultrafunkamsterdam/nodriver/issues/35),
  open since 2026-03). Fix by re-encoding the file once:
  `python -c "import pathlib; p = pathlib.Path('venv-sabr/lib/python3.14/site-packages/nodriver/cdp/network.py'); p.write_bytes(p.read_bytes().decode('latin-1').encode('utf-8'))"`

- **TODO (check back after 2027-01):** PR #13515 was still open on 2026-10-25 (the
  maintainer called it a large, lower-priority review on 2026-08-21). When it merges into
  stable yt-dlp, fold SABR into the normal flow and retire `venv-sabr`. Since regular
  downloads work again (see this section's status table), the flag could also simply be removed if the
  cap hasn't returned by then.

## Downloading a channel

To download all videos in a channel, pass a channel URL instead of a single video URL:

```txt
https://www.youtube.com/@ChannelName
https://www.youtube.com/channel/UCxxxxxxxxx
```

yt-dlp handles channel URLs natively and will iterate over every video in the channel. A bare channel URL covers all its tabs (Videos, Shorts, Live); to get just one, add the tab to the URL: `/videos`, `/shorts` or `/streams`.

All videos go into one `outputN/` folder, and a failed video (members-only, age-restricted, HTTP 403) is skipped without stopping the run — the "yt-dlp reported errors" warning then appears once, at the end.

**Live and scheduled streams are skipped** (since version 3.1.0), as in a [Kick channel download](#kick-channel-newest-vods). A stream that is live now, or scheduled but not started, has no finished video yet, and its live chat would keep the run waiting until the stream ends ([Live chat download progress](#live-chat-download-progress)). The run prints a line such as `Skipping "<title>": a scheduled stream that hasn't started` (or `: live now`) and moves on. A finished stream (`was_live`) downloads as normal, and so does a stream that ended so recently that YouTube is still processing it. A video URL given directly is never skipped, so you can still save a live stream on purpose. Not in `--sabr` runs.

### Limiting and resuming a channel download

**Every download keeps a download archive** (since version 3.0.0): a text file with one `youtube <video ID>` line per video. Videos already in the file are skipped and newly downloaded ones are added, so a rerun of a channel only fetches new uploads, and an interrupted run picks up where it stopped. A video that failed to download isn't recorded, so the next run retries it. The file is named after the channel: see [Where archive files are kept](#where-archive-files-are-kept).

Two options change what a run downloads:

- **`--max-videos N`** downloads N videos — for a channel tab, the N newest you don't have yet. **Videos already in the archive don't count** (since version 3.4.0): with the 10 newest archived, `--max-videos 5` gets the 11th to 15th newest, and the run prints `Passed over 10 video(s) already in the archive.` Live and scheduled streams don't count either. **yt-dlp's `Downloading item 1 of 15` can show a number larger than N.** It counts every channel entry up to the last one picked, including the passed-over ones, which are then skipped. The run says so before the downloads start (since version 3.4.1): `--max-videos 5: downloading 5 new video(s). yt-dlp will show "item N of 15" because it looks through the newest 15 entries to find them; 10 already in the archive are skipped.` The program first lists the channel (`Listing the newest N video(s) to download…`, a few seconds, longer when it has to pass over many archived videos) and picks the N newest finished videos not in the archive. If every listed video is archived, it says `No video left to download`. If the listing fails, it warns and takes the first N entries, skipping any live, scheduled or archived ones among them, so fewer than N may download. With `--no-archive` nothing is passed over. Not in `--sabr` runs, which take the first N entries.
- **`--no-archive`** ignores the archive for this run: everything is downloaded, even videos downloaded before, and nothing is recorded. Use it to download a video a second time.

```zsh
# The 10 newest videos; running it again gets the next 10 you don't have
python src/main.py --max-videos 10 "https://www.youtube.com/@ChannelName/videos"

# The same video again, although the archive lists it
python src/main.py --no-archive "https://www.youtube.com/watch?v=VIDEO_ID"
```

Notes:

- **Use a tab URL with `--max-videos`.** The limit applies at every level of the list, and a bare channel URL is a list of tabs: `--max-videos 1` gets only the first tab's newest video, while `--max-videos 3` gets up to 3 videos from each of up to 3 tabs.
- **Each mode has its own archive file.** `--metadata-only`, `--transcript-only` and `--comments-only` also record the videos they process, so sharing an archive with a full download would make that full download skip those videos. The default names keep them apart; with `--archive-name`, give each mode its own file.
- **A rerun with nothing new** prints `No new video saved in outputN` for a channel (the folder holds only the channel's own `.info.json` and `.description`). For a single video it prints `Nothing new to download` and removes the empty `outputN/` folder. Both are expected when every video is already in the archive.
- The archive also works with `--sabr` and `--sabr-comments-only`, and for Kick VODs and channels. A Kick live stream keeps no archive, and `--archive-name` or `--no-archive` with one is rejected. `--max-videos` works only for YouTube and BitChute lists and a Kick channel's `/videos` page.

#### Where archive files are kept

This applies to YouTube and Kick archives alike.

**The default file** is `src/archive/<site>_<channel>.txt`, with the mode added for every mode except a full download:

| URL and mode | Default archive file |
| --- | --- |
| `youtube.com/@ChannelName/...`, full download | `youtube_ChannelName.txt` |
| Any YouTube URL, `--metadata-only` | `youtube_ChannelName_metadata-only.txt` (also `_transcript-only`, `_comments-only`) |
| `kick.com/username/videos` or a VOD of that channel, video + chat | `kick_username.txt` |
| A Kick VOD or channel, `--chat-only` | `kick_username_chat-only.txt` (also `_video-only`) |
| `bitchute.com/<name>`, `bitchute.com/channel/<name>/` or a video of that channel | `bitchute_<name>.txt` (with the mode added, as for YouTube) |

- **A YouTube URL without the channel's @handle** (`watch?v=`, `youtu.be/`, a playlist, `/channel/UC…`): before downloading, the program asks yt-dlp whose video or list it is (`Looking up the channel name for the download archive...`, a few seconds). If that fails, for example for a private video, it uses `youtube_other.txt` and says why: `Couldn't find the channel (This video is unavailable); using youtube_other.`
- **A playlist** is filed under the channel that made the playlist, even when its videos come from other channels.

**`--archive-name FILE`** uses another file instead:

| What you pass | File used |
| --- | --- |
| A file name alone: `--archive-name channel_archive.txt` | `src/archive/channel_archive.txt`, whatever folder you run the command from |
| A path with a folder: `--archive-name ./channel_archive.txt` or `--archive-name ~/lists/channel_archive.txt` | That path, as given (a relative one starts at the folder you run the command from) |

- `src/archive/` is created the first time it is needed. Git ignores it, because an archive lists the IDs of the videos you downloaded.
- Each run prints `Download archive: <full path>`, so you can see which file is in use.
- **`--archive` was renamed `--archive-name` in version 3.0.0.** An old command that uses `--archive` now stops with `No such option: --archive`.
- **An archive you named before version 3.0.0** keeps working with `--archive-name` and the same name. To have the default name pick it up instead, rename it to the default name (for example `kick_username.txt`).
- **An archive made before version 2.11.0** is in the folder you ran the command from. Move it into `src/archive/` to keep its history. Until then, a run that names it prints a warning and starts a new, empty archive, so it would download everything again.

#### In plain English (download archive)

The archive is a checklist kept per channel. Each time a video finishes downloading, it is ticked off on that channel's list. The next time you ask for the channel, or for a video on it, the program reads the list first and skips what is already ticked, so nothing is downloaded twice. `--no-archive` means "ignore the checklist this time". Each kind of download (full, chat only, metadata only, …) has its own list, because a video whose chat you saved isn't a video you have saved.

### Channel download support by feature

| Feature | Channel support |
| --- | --- |
| Video download | Works for all videos |
| Subtitles/VTT | Works for all videos |
| Live chat | Works for all videos |
| Comments CSV | **Last video only** |

### Comments limitation

When downloading a channel, comment extraction only processes a single `.info.json` file (the most recently created one). All other per-video `.info.json` files are ignored, so comments are only extracted for the last video downloaded.

> **Recommendation:** Do not enable `--comments` when downloading a channel or multiple videos. Download comments for individual videos instead.

## BitChute and other sites

A URL that isn't YouTube or Kick goes to yt-dlp unchanged, through the same path as a YouTube URL, so any site yt-dlp supports works. BitChute has been tested (since version 3.2.0):

```zsh
# The 5 newest videos of a BitChute channel
python src/main.py --max-videos 5 "https://www.bitchute.com/<name>"

# One video
python src/main.py "https://www.bitchute.com/video/<video ID>/"
```

- **The short channel URL `bitchute.com/<name>` is rewritten** to `https://www.bitchute.com/channel/<name>/`, and the run prints `Using BitChute channel URL: …`. yt-dlp recognizes only the `/channel/` form. Given the short form, it falls back to its generic page reader, which fails (`ERROR: [generic] <name>: Unable to download webpage`). Site pages such as `bitchute.com/search` are left alone.
- **The download archive** is `src/archive/bitchute_<name>.txt`: see [Where archive files are kept](#where-archive-files-are-kept). A video URL gets the archive of its channel (since version 3.3.0); before, it used `youtube_other.txt`. `--max-videos` and `--no-archive` work as for a YouTube channel.
- **BitChute downloads pause** (since version 3.3.0): 1 s before each request to the site, and 5–15 s between the videos of a channel or playlist. The run says so at the start, and prints `BitChute: pausing N s before the next video...` at each pause. Since version 3.4.1 the pause comes before the program asks BitChute about the next video, not just before the file download. Before, a video whose questions went unanswered got no pause at all, so the next one followed straight away. The second pass, which saves only the details, now pauses too. A single video URL has no "next video", so it pauses only the 1 s between requests. Without pauses, a channel run of a couple of dozen videos was enough for BitChute to start limiting requests ([BitChute is limiting requests](#bitchute-is-limiting-requests)).
- **YouTube-only options don't apply:** `--sabr`, `--cookies` (Firefox cookies are for YouTube sign-in) and the comment options. BitChute videos usually have no subtitles, so `No .vtt subtitle files found to convert.` is normal.

### In plain English (other sites)

yt-dlp keeps a separate "reader" for each website, and picks one by looking at the shape of the web address. BitChute's channel reader only knows addresses with `/channel/` in them, so a shorter address looked like an unknown website. The program now adds `/channel/` for you before handing the address on.

### BitChute is limiting requests

**Signs:** a run fails with `Connection to api.bitchute.com timed out. (connect timeout=20.0)`, often on the video pass only, so the folder has the description and `.info.json` but no video (`Warning: no video file was saved`). It keeps happening on new tries minutes later, usually after a large download.

**Cause:** BitChute ignores some connections from an address that has sent many requests, instead of answering with an error. The website itself may still load fine in your browser. Details: [`_doc/programming_notes.md` → "BitChute timeouts"](../_doc/programming_notes.md#bitchute-connection-to-apibitchutecom-timed-out-the-site-limits-requests).

**What the program does** (since version 3.3.0, for any site): after a timeout it tries the URL again in 30 s, then in 90 s, printing `A connection timed out. Trying <URL> again in 30 s...`. A channel or playlist is tried again only when the download archive is on, so the videos already saved are skipped; with `--no-archive` it says it didn't try again. If every try fails, it prints a hint to wait.

**What to do:** stop for an hour or more, then run the same command. Running it again and again while the limit lasts doesn't help, and may make it last longer. Afterwards, download in smaller batches (`--max-videos 5`); the archive skips the videos you have.

## Free disk space check

Before it creates an output folder, the program checks the free space on the disk it is about to write to. If there isn't enough, it stops with a message such as `Only 4.2 GB free on the disk that holds …; this 24.0-hour VOD needs about 72 GB`, and no folder is made.

| Download | Needs at least | Checked |
| --- | --- | --- |
| YouTube video or channel, Kick live stream | 10 GB | Once, at the start |
| YouTube `--metadata-only`, `--transcript-only`, `--comments-only` | 1 GB | Once, at the start |
| Kick VOD with video | 3 GB per hour of the VOD, at least 10 GB | Before each VOD |
| Kick VOD `--chat-only` | 1 GB | Before each VOD |

- **Why a Kick channel checks before each VOD:** a whole channel can be 20+ VODs of 5–80 GB each, downloaded over days. The disk can have plenty of room at the start and still fill up halfway. Then the run stops, lists the VODs it didn't start, and says to run the same command again once there is room. The archive skips the VODs that finished.
- **3 GB per hour** comes from Kick's 1080p60 VODs, which take about 2.5 GB per hour. A VOD in lower quality needs less, so the check can stop a VOD that would have fitted. Free up space, or use `--chat-only` to get only the chat.
- The check runs from `ytcommon/disk.py` at the repo root, which `ytdownload/livechat.py` and `captions.py` use too. It must be installed once with `pip install -e .`: see the root README's setup.

### In plain English (free disk space)

Before pouring, the program checks that the bucket has room. For a single download it looks once. For a Kick channel it looks again before each video, because the bucket fills as it goes: a 24-hour stream can take 60 GB or more. If the bucket is nearly full, it stops cleanly instead of starting downloads that are bound to fail halfway.

## Live chat download progress

A YouTube live chat can take many minutes to download, and its progress line can look stuck:

```text
[download]    1.73MiB at      0.00B/s (00:11:48) (frag 49)
```

| Part | Meaning |
| --- | --- |
| `frag 49` | yt-dlp fetches chat in batches ("fragments"); 49 batches have arrived so far |
| `(00:11:48)` | Time spent on the chat so far, **not** time left. yt-dlp can't know how many batches a chat has, so it shows no total, percentage or time left |
| `0.00B/s` | yt-dlp's speed figure doesn't work for chat downloads; ignore it |
| `1.73MiB` | Size of the chat file so far |

- **Why it takes a while:** the replay of a stream several hours long can need hundreds of batches. For a stream that is **still live**, yt-dlp follows the chat in real time and doesn't finish until the stream ends. This happens only for a live stream's own URL: a channel download skips live and scheduled streams ([Downloading a channel](#downloading-a-channel)). yt-dlp's own warning about this ("Live chat download runs until the livestream ends") appears only when video and chat download in the same pass, so this program never shows it.
- **The video is already saved:** a full download fetches the video first and the chat second (the two-pass row in [SABR downloads](#sabr-downloads---sabr)), so a long chat step can't put the video at risk.
- **Working or stuck?** If the `frag` number keeps going up, it is working. If it stays the same for several minutes, it is a real stall (a network problem, or YouTube slowing down requests). Press Ctrl+C and run the same URL again with `--metadata-only` to fetch only the chat and metadata.
- **There is no timeout.** The chat download ends only when YouTube stops sending chat (after the stream has ended), or when a request still fails after yt-dlp's retries (10 by default, for network or server errors only). For a stream that is live or hasn't started, it can wait for hours or days.
- **Stopping early** (e.g. for a stream still live): press Ctrl+C. The chat so far stays in `outputN/` as `<title> [<video ID>].live_chat.json.part` (yt-dlp adds `.part` to a file still being written), but it isn't converted to CSV. To convert it, remove the `.part` ending, then run `python src/livechat_to_csv.py` and enter the file's path when asked.

### In plain English (live chat progress)

Downloading a chat is like copying a long scroll whose length you can't see: you copy it a section at a time and count the sections. The counter can tell you how far you've got, but not how far is left, so there's no progress bar. If the counter keeps climbing, the copying is going fine, however slow it seems. If it stops climbing for several minutes, something is wrong.

## Kick.com

### Live streams — `main.py`

Pass a Kick channel URL to `main.py`. yt-dlp is tried first; if it fails, the download falls back automatically to `kick_live_downloader.py` (Playwright + ffmpeg with m3u8 auto-detection):

```zsh
python src/main.py "https://kick.com/username"
```

If the automated fallback also fails (e.g. Cloudflare blocks the headless browser), run `kick_live_downloader.py` directly. The recommended approach is to supply the m3u8 URL manually — this is the most reliable method as it bypasses Cloudflare entirely:

```zsh
python src/kick_live_downloader.py --page "https://kick.com/username" --m3u8 "https://..."
```

**Getting the m3u8 URL** (quickest way):

1. Open the Kick channel in your browser with the stream playing
2. Open DevTools → **Network** tab → filter by `m3u8`
3. Reload the page — a `master.m3u8` request will appear
4. Right-click it → **Copy** → **Copy URL**

If you don't want to grab it manually, `--headful` opens a visible browser to let you complete any Cloudflare verification, then auto-detects the m3u8:

```zsh
python src/kick_live_downloader.py --page "https://kick.com/username" --headful
```

### VOD replays

Downloads a VOD and its full chat history. Requires only the VOD URL — metadata, `channel_id`, and stream timestamps are resolved automatically.

You can use either `main.py` (unified entry point) or `kick_vod_downloader.py` directly:

```zsh
# Via main.py (recommended)
python src/main.py [OPTIONS] "URL"

# Or directly
python src/kick_vod_downloader.py [OPTIONS] "URL"
```

`URL` is the VOD's address as your browser shows it:

```text
https://kick.com/username/videos/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

How it works:

- **Details:** the script finds the VOD in the channel's list of videos on Kick, which gives the title, start time, length and channel ID that the chat download needs. That list covers the VODs Kick still keeps (about 30 days), so an expired or deleted VOD stops with a message saying so.
- **ID styles:** browser URLs use new-style IDs (UUIDv7, which start with a timestamp, e.g. `019f...`). Old-style IDs (UUIDv4) from saved links still work: the script matches them to the new ID by start time.
- **Video:** downloaded by yt-dlp's Kick support from the VOD page URL. The script prints `Video source: ...` with the URL it used.
- **Still live:** if the stream hasn't ended, there is no VOD yet; the script says so. Record it with [Live streams](#live-streams--mainpy) instead.

If the script fails but the VOD plays in your browser, you can still get the video with `yt-dlp "<master.m3u8 URL>"`, using the DevTools steps in [Live streams](#live-streams--mainpy).

| Option | Description |
| --- | --- |
| `--video-only` | Download video only, skip chat |
| `--chat-only` | Download chat only, skip video |
| `--chat-delay N` | Milliseconds between chat API requests (default: 300, min: 100) |

#### Examples via main.py (recommended)

```zsh
# Video + full chat (default)
python src/main.py "https://kick.com/username/videos/UUID"

# Chat only
python src/main.py --chat-only "https://kick.com/username/videos/UUID"

# Video only
python src/main.py --video-only "https://kick.com/username/videos/UUID"
```

#### Examples via kick_vod_downloader.py (direct)

```zsh
# Same options and behaviour, but no download archive
python src/kick_vod_downloader.py "https://kick.com/username/videos/UUID"
```

Through `main.py`, a VOD is recorded in the channel's download archive (`kick_username.txt`, or `kick_username_chat-only.txt` with `--chat-only`), and a VOD already in it is skipped with `This VOD is already in the download archive`. Add `--no-archive` to download it again. Run directly, `kick_vod_downloader.py` keeps no archive. See [Where archive files are kept](#where-archive-files-are-kept).

Output is written to a new `kick_outputN/` folder:

| File | Contents |
| --- | --- |
| `metadata.json` | The VOD's entry from Kick's channel video list |
| `<title>_chat.csv` | Chat messages (vod_offset, timestamp, username, user_id, message, type, badges, color, amount, message_id, metadata) |
| `<title>_chat.ndjson` | Raw chat messages, one JSON object per line |
| `<title>.mp4` | Downloaded video (unless `--chat-only`) |

The `vod_offset` column is formatted as `H:MM:SS` and gives the playback position in the downloaded video where each message appears — computed as `message_timestamp − vod_start_time`. Chat messages include emotes as `[emote:ID:name]` tokens. The `duration` field unit (seconds vs. milliseconds) is auto-detected. Increase `--chat-delay` if you encounter `429` rate-limit responses.

### Kick channel: newest VODs

Pass a channel's video page, `kick.com/<username>/videos`, to download its newest VODs. Each VOD is downloaded exactly as in [VOD replays](#vod-replays), into its own `kick_outputN/` folder, with the same `--video-only`, `--chat-only` and `--chat-delay` options.

```zsh
# The 5 newest finished VODs, video + chat
python src/main.py --max-videos 5 "https://kick.com/username/videos"

# Chat only for the 3 newest; a later run only fetches new VODs
python src/main.py --max-videos 3 --chat-only "https://kick.com/username/videos"
```

- **`--max-videos N`** takes any number: the N newest VODs not yet in the archive, which are passed over without being counted. Without it, every VOD Kick still lists is downloaded. If N is larger than the list, the run says how many there are and downloads them all.
- **A stream that is live now is skipped.** It has no finished VOD yet, so it isn't counted: `--max-videos 5` means 5 finished VODs. To record the live stream, see [Live streams](#live-streams--mainpy).
- **About 30 days only.** Kick's channel list holds roughly the last 30 days of VODs, in one response, so older VODs can't be reached this way.
- **Chat takes time.** Chat is fetched in 5-second windows with a pause between requests, so a 12-hour VOD takes 35+ minutes and a 24-hour one well over an hour. Each VOD prints its minimum time before chat starts. Use `--video-only` to skip chat.
- **The download archive** (`kick_username.txt` by default) records each VOD once it has downloaded without error, as a `kick <VOD ID>` line. VODs already in the file are skipped. A VOD that failed, or was interrupted with Ctrl-C, isn't recorded, so the next run tries it again. Full, `--video-only` and `--chat-only` runs each have their own file. See [Where archive files are kept](#where-archive-files-are-kept).
- **One failed VOD doesn't stop the run.** The error is printed and the next VOD starts. At the end, `Done: X of Y VOD(s) downloaded` counts only the VODs that finished, and an error lists each failed VOD with its start time, title and folder.
- **A failed VOD still has a folder.** The `kick_outputN/` folder is made before the download starts, so a failed VOD leaves one holding `metadata.json` and perhaps an unfinished `.mp4.part`, but no chat (chat is fetched after the video). There can therefore be more folders than downloaded VODs. The closing error marks those folders as safe to delete.
- **A nearly full disk stops the run** before the next VOD, with no folder made: see [Free disk space check](#free-disk-space-check).
- The YouTube-only options (`--cookies`, `--comments`, `--comments-only`, `--metadata-only`, `--transcript-only`, `--sabr` and the comment limits) are rejected for a Kick channel.

#### In plain English (Kick channel)

Kick keeps a list of each channel's past broadcasts for about a month. Giving the program a channel's video page tells it to read that list, take the most recent N finished broadcasts and download each one, video and chat, as if you had pasted each link yourself. A broadcast that is still going on is left out, the way a TV recorder can't hand you tonight's show before it has finished. The archive file works like a checklist: each finished download is ticked off, and the next run only does what isn't ticked yet. Each broadcast gets its folder as soon as it starts, like a labelled box set out before filling it. A download that fails partway leaves a box that is empty or half full, so count the ticks on the checklist (or the "Done" line), not the boxes.

### Analysing Kick chat

The `<title>_chat.csv` written by a VOD download (see [VOD replays](#vod-replays)) is the input for the analysis scripts in [`youtube-study/analysis/`](../youtube-study/analysis/README.md). They moved out of `src/` on 2026-06-30, so run them from there:

| Script | Use it to |
| --- | --- |
| `kick-csv-analysis.py` | Score chat sentiment over the VOD timeline, rank users, and check for bots. See the [walkthrough](../youtube-study/analysis/README.md#walkthrough-analysing-a-kick-chat). |
| `filter_chat.py` | Remove emote-only, copy-paste, and reaction-flood noise |
| `add_vod_offset.py` | Add the `vod_offset` column to a `_chat.csv` downloaded before that column existed |
| `timestamp_converter.py` | Convert between EST times and Unix timestamps |

## Opening chat CSVs safely

Chat messages and usernames are written to the CSVs verbatim. A message that starts with `=`, `+`, `-`, or `@` can be interpreted as a live formula if the file is opened directly in Excel or another spreadsheet app (CSV/formula injection). Open these files in a text editor or load them with pandas/Python instead — or, in a spreadsheet, import the columns as **text** rather than opening the file directly.

## Dependencies

- `yt-dlp`: Download videos from YouTube and other sites.
- `click`: CLI framework.
- `pytz`: Timezone calculations.
- `browser-cookie3`: Read cookies from the browser for authenticated downloads.
- `playwright`: Headless Firefox for the Kick live stream fallback (`playwright install firefox` required after pip install).
- `requests`: Kick API calls.

## Contributing

Contributions are welcome! Please open an issue or submit a pull request for any enhancements or bug fixes.

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Generated by AI

*Text generated by AI.*
