# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## General Rules

- When asked to explore or fix something, always check existing project code and files first before suggesting external tools or new approaches.
- **"Checked and clean" vs. "never checked":** an empty result from a check (grep, linter, Pylance, a test) only counts if the check actually ran on the intended files. Before reporting "no problems"/"nothing found", confirm it ran: the exit status is meaningful (grep: `0` found, `1` none, `2` error), there's no shell error such as zsh's `no matches found`, and the files were actually covered (VS Code diagnostics include `linesInFile` for files that were checked). Report a check that didn't run as "not checked", never as clean. Also re-run checks **after the last edit**. Diagnostics read between edits can show problems that are only temporary (e.g. a link to a heading the next edit adds), and they miss problems introduced later, so only the final run counts. Examples elsewhere in this file: quoting zsh globs, markdownlint needing open files.
- When asked to explore or fix something, also check `_notes/TODO/todo_*.md` (gitignored) for open items relevant to the area — an upstream bug to watch, a deferred fix, or context that could now be actionable.

## Repository Overview

A collection of experimental Python scripts and utilities. The two most actively developed areas are the YouTube/Kick downloaders. The repo uses a single shared virtualenv at the root.

## Setup

```zsh
python -m venv venv
. venv/bin/activate
pip install -r requirements.txt
```

After initial setup, only `. venv/bin/activate` is needed to reactivate.

In VS Code, select `./venv/bin/python` as the interpreter, or Pylance reports false errors (e.g. on click-decorated functions). See `_doc/programming_notes.md`.

External tools required by various scripts:

- `yt-dlp` — included in `requirements.txt`
- `ffmpeg` — `brew install ffmpeg` (required for video merging and `captions.py`)
- `playwright` — in `requirements.txt`, but also needs a one-time `playwright install firefox` to download the browser (Kick live stream fallback in `youtube-downloader-app`)
- `bgutil-ytdlp-pot-provider` — in `requirements.txt`, but also needs a one-time clone + build of its generation script at `~/bgutil-ytdlp-pot-provider` (Node ≥ 22; plugin and script versions must match; see `youtube-downloader-app/README.md` Installation step 4). Without it, YouTube downloads fail with `HTTP Error 403: Forbidden` (missing PO token).
- `venv-sabr/` (optional, gitignored) — separate virtualenv holding the SABR dev build of yt-dlp + `yt-dlp-getpot-wpc` (requires Google Chrome), used only by `main.py --sabr` (and `--sabr-comments-only`). Fallback for IPs where regular downloads are capped (e.g. VPN exits) — normally not needed since yt-dlp 2026.08.19, which restored full downloads on such IPs (verified 2026-10-27). Setup in `youtube-downloader-app/README.md` → "SABR downloads". Do NOT install bgutil in `venv-sabr`.

## Running Scripts

Most scripts are run directly from their subdirectory:

```zsh
# Modern YouTube/Kick downloader
python youtube-downloader-app/src/main.py "URL"

# Live chat capture (prompts for video URL/ID)
python ytdownload/livechat.py

# Real-time transcription (Apple Silicon only)
python ytdownload/captions.py

# Directory comparison/sync
bash dir_compare/dir_compare.sh <source> <dest> [--dry-run | --compare]
```

**Always quote YouTube URLs in zsh** — `?` in `?v=...` is a glob wildcard.

## Key Submodules

### `youtube-downloader-app/` — Primary downloader (see its own CLAUDE.md)

- Entry point: `src/main.py` (click CLI)
- Downloads YouTube video/metadata/transcripts/live chat and Kick VODs/live streams
- Output folders: `outputN/` for YouTube, `kick_outputN/` for Kick

### `ytdownload/` — Live-stream-focused tools (see its own CLAUDE.md)

- Entry point: `livechat.py` — real-time YouTube live chat via YouTube Data API v3
- `captions.py` — real-time transcription (mlx-whisper, Apple Silicon GPU only); run simultaneously with `livechat.py` in a separate terminal
- API key in `.env` as `YOUTUBE_API_KEY`; quota tracked in `.youtube_quota.json` (10,000 units/day)

### `youtube-study/` — Stand-alone analysis tools

Post-download analysis scripts for files produced by `youtube-downloader-app` and `ytdownload`. None of these are imported by the downloaders — all are run manually.

- `analysis/` — chat CSV analysis, `.info.json` → CSV, Kick chat filtering, Kick chat sentiment (VADER), VOD offset backfill, timestamp converter
- `convertcsv/` — convert manually copied YouTube live chat text to CSV (v2.4.0)
- `word_frequency/` — word frequency analyzer for transcripts; filters stopwords to surface names and places

### `dir_compare/dir_compare.sh` — Directory sync utility

- Copies files from source that are missing in destination
- `--dry-run`: preview only; `--compare`: show missing files in both directions, writes timestamped report

### `browser_history/` — Chrome history SQLite tools

- Scripts to extract and export Chrome browsing history from the `History` SQLite DB to CSV

### Standalone scripts

- `encodeDecodeImage/` — LSB steganography (Pillow)
- `games/` — Dice/probability games
- `wordplay/` — Word/sentence generation using `random-word-api.herokuapp.com`
- `other/` — Misc calculators, scrapers, and visualizers
- `radius/radius.py` — Google Maps geocoding + folium radius map

## Configuration

- **`.env`** — `YOUTUBE_API_KEY`, `MAPS_API_KEY` (create at repo root or in `ytdownload/`)
- **`requirements.txt`** — Shared across all submodules

## Security Practices

Established during the 2026-06-10 security review (rationale in `_doc/programming_reference.md` → "Security concepts"):

- **Secrets stay out of code and git.** API keys live in `.env` (gitignored); never hardcode them in scripts, print them in output/logs, or commit them. Cookie export files (`cookies.txt`, `kickcomcookies.txt`) contain live session credentials — treat them like passwords: create with `0600` permissions, keep them gitignored, delete when no longer needed.
- **Never disable TLS verification.** Do not add `nocheckcertificate` (yt-dlp) or `verify=False` (requests) to work around certificate errors — fix the underlying cause instead.
- **yt-dlp remote components:** use `'remote_components': 'ejs:github'`, not `ejs:npm` (yt-dlp's recommended, lower-risk source for the remotely executed JS challenge solver).
- **Subprocess calls:** always pass arguments as a list (never `shell=True`), and put `--` before any user-supplied URL/path so it can't be parsed as an option (e.g. yt-dlp's `--exec`).
- **Redact credentials in debug output.** When printing a command or request for debugging, replace cookie/token values with `<redacted>`.
- **Dependencies:** pin minimum versions (`>=`) in `requirements.txt`; when adding a dependency to a submodule, add it to both the submodule and root requirements files.
- **Chat/comment CSVs contain untrusted user text.** Do not add formula-prefix escaping (data must stay verbatim for analysis), and do not open them directly in Excel — see "Opening chat CSVs safely" in the youtube-downloader-app README.
- **No PII or private items in anything that could be pushed to GitHub.** Redact personally-identifiable information (names, email addresses, account IDs, personal URLs, etc.) and other private details from code, docs, session summaries, and commit messages. This includes specific YouTube/Kick video, channel, or livestream URLs and IDs used as reproduction examples in bug reports or troubleshooting notes (e.g. `python main.py --transcript-only "<url>"`) — they reveal what the user watched or downloaded; genericize them (`<youtube shorts URL>`, `<video ID>`) instead of pasting the real one, even in a throwaway example. The same applies to **usernames and message text from the user's chat/comment data** (e.g. names seen while profiling a chat CSV). Don't use them as examples in README usage lines, code comments, CHANGELOGs, or session summaries. Use made-up names (`examplebot42`, `<username>`) instead, and describe findings without names ("one link-spam account"). Well-known bot services (BotRix, Nightbot) are fine. Before finishing, scan the changed tracked files for any real names that came up during the session. If something private must be recorded for the user, write it to a file in a folder already covered by `.gitignore` (e.g. `_notes/`) — or add the new file/folder to `.gitignore` first and verify with `git check-ignore <path>` before writing.

## Documentation

See [README.md § Additional documentation](README.md#additional-documentation) for the doc file index (`_doc/programming_notes.md`, `_doc/programming_reference.md`, `_doc/README.md`).

- **Entries in `programming_notes.md` and `programming_reference.md`:** include both a technical explanation and a simple English explanation. The convention is a `### In plain English` subsection under the entry's heading that explains the same thing without jargon, using an everyday analogy where it helps.
- **Markdown linting is the markdownlint VS Code extension** (`davidanson.vscode-markdownlint`, configured by the repo-root `.markdownlint.json`). It is not a terminal command or a Python package, so don't look for `markdownlint` on PATH or in the venv. To lint, read the results with the VS Code diagnostics tool. The extension only checks files that are **open in the editor**, so first ask the user to open the changed `.md` files. Only trust an empty result if it includes `linesInFile`; a bare empty list usually means the file wasn't checked at all.
- **Cross-linking within a markdown file:** link to a real heading with `[text](#auto-generated-slug)` — GFM lowercases the heading text, strips punctuation, and turns spaces into hyphens to build the slug. Never add an `<a id="...">` HTML anchor to link to non-heading text (bold labels, plain prose); it trips markdownlint's MD033 (no-inline-html). If something needs to be a link target but isn't a heading yet, promote it to one instead. Mind heading nesting when placing a new one: a heading owns everything below it until the next heading of equal-or-higher level, so an added heading can accidentally swallow unrelated content that follows it — place it right before the next same-or-higher-level heading, or ensure nothing unrelated falls between it and one.
- **No directional references ("above", "below", "earlier", "later in this file"):** they assume the reader sees the page laid out, which fails for screen-reader users and anyone arriving from a search result or a heading link. Name the target instead, and link it when it's a heading elsewhere: `see [SABR downloads](#sabr-downloads---sabr)`, not `see "SABR downloads" below`. Within the same section, a plain name is enough ("this section's status table"). This applies to all docs, including session summaries ("Files changed: … — fix described in this session", not "— fixes above"). Quoting the words themselves, as in this rule, is fine.

## After Every Change

After any code change, update all related documentation as applicable: `README.md`, `CLAUDE.md`, and the session summary file. There is no root-level `CHANGELOG.md` — skip that step for root-level changes. Submodules that have their own `CHANGELOG.md` (e.g. `youtube-study/` subfolders, `youtube-downloader-app/`) should still be updated.

## Development Environment

- **Shell:** macOS with bash 3.2. Avoid bash 4+ features — no associative arrays, no empty array expansion with `set -u`, etc.
- **Interactive shell is zsh: quote glob patterns passed to commands.** zsh expands an unquoted `*`/`?` itself, and aborts the whole command with `no matches found` if nothing matches. For example, `grep -r --include=*.md …` fails before grep even runs. Write `--include='*.md'`, and quote `find -name '*.csv'` patterns the same way. When a command is a verification step (e.g. a scan for PII), check that it actually ran (exit status, no shell error) before trusting a "nothing found" result.

## Session Summaries

At the end of each session, add a summary of what was done to `_doc/claude_summaries/chat-summary_YYYY-MM-DD.md` using today's date. If a file for today already exists, append a new numbered section to it. If not, create it. Only include what is unique to the session — do not duplicate content already covered in a summary for the same date. Do not mention changes made to gitignored directories (e.g. `_notes/`) — session summaries are committed to the repo and should only reflect tracked changes.

After writing a new `chat-summary_YYYY-MM-DD.md` file (not when only appending a section to one that already has a table row), add a one-line row for it to the `claude_summaries/` table in `_doc/README.md`.
