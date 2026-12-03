# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## General Rules

Each rule in this file has a short reason. Longer reasons and examples are in `_doc/programming_reference.md` → "CLAUDE.md rules: reasons and examples" and "Security concepts".

- **Look in the repo first.** When asked to explore or fix something, check existing project code and files before suggesting external tools or new approaches. Also check `_notes/TODO/todo_*.md` (gitignored) for open items in that area, such as an upstream bug to watch or a deferred fix.
- **A check only counts if it ran.** Before reporting "no problems", confirm the check (grep, linter, Pylance, a test) covered the intended files: a meaningful exit status (grep: `0` found, `1` none, `2` error), no shell error, and `linesInFile` in VS Code diagnostics. Report a check that didn't run as "not checked", never as clean. Re-run checks after the last edit, because only the final run counts. Why: a scan that never started once passed as an all-clear.
- **Show file changes as diffs.** Use the Edit tool by default, because it shows the user a diff. Use a script (`sed -i`, a `python` one-off) only when it is the better tool, e.g. the same change across many lines or files, where it is less error-prone than hand edits and can assert its own work. Don't avoid a script when it is the safer choice. When using one, say so first, then paste `git diff -- <path>` in the reply (for a gitignored file, copy it first and use `diff -u`). Why: the user reviews changes as diffs, and a description is not a substitute.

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

External tools that need more than `pip install` (steps in `youtube-downloader-app/README.md`):

- `ffmpeg` — `brew install ffmpeg` (video merging and `captions.py`).
- `playwright` — also needs a one-time `playwright install firefox` (Kick live stream fallback).
- `bgutil-ytdlp-pot-provider` — also needs a one-time build of its script at `~/bgutil-ytdlp-pot-provider`, with matching plugin and script versions (README Installation step 4). Without it, YouTube downloads fail with `HTTP Error 403: Forbidden` (missing PO token).
- `venv-sabr/` (optional, gitignored) — separate virtualenv used only by `main.py --sabr` and `--sabr-comments-only`. It is a fallback for IPs where downloads are capped (e.g. VPN exits), normally not needed since yt-dlp 2026.08.19. Setup: README → "SABR downloads". Do NOT install bgutil in it.

## Running Scripts

Most scripts are run directly from their subdirectory:

```zsh
# Modern YouTube/Kick downloader
python youtube-downloader-app/src/main.py "URL"

# Live chat capture (prompts for the URL/ID if omitted; --cookies, --no-video)
python ytdownload/livechat.py "URL"

# Real-time transcription (Apple Silicon only)
python ytdownload/captions.py

# Directory comparison/sync
bash dir_compare/dir_compare.sh <source> <dest> [--dry-run | --compare]
```

Quote URLs on the command line (see "Development Environment").

## Key Submodules

One line each; the root `README.md` has the detail.

- `youtube-downloader-app/` — primary downloader for YouTube (video, metadata, transcripts, live chat) and Kick (VODs, live streams). Entry point `src/main.py`; output in `outputN/` and `kick_outputN/`. Has its own `CLAUDE.md`.
- `ytdownload/` — live-stream tools: `livechat.py` (live chat via the YouTube Data API; key in `.env`, 10,000 quota units/day) and `captions.py` (live transcription, Apple Silicon only). Has its own `CLAUDE.md`.
- `youtube-study/` — stand-alone tools, run manually on the downloaders' output and never imported by them: `analysis/`, `convertcsv/`, `word_frequency/`, and `organize/` (`rename_outputs.py` renames download folders to `<upload_date>_<timestamp>_<video_id>`; preview by default, `--apply` to rename).
- `dir_compare/dir_compare.sh` — copies files missing in a destination; `--dry-run` previews, `--compare` reports both directions.
- `browser_history/` — exports Chrome browsing history from its SQLite DB to CSV.
- Small stand-alone scripts: `encodeDecodeImage/`, `games/`, `wordplay/`, `other/`, `radius/`.

## Configuration

- **`.env`** — `YOUTUBE_API_KEY`, `MAPS_API_KEY` (create at repo root or in `ytdownload/`)
- **`requirements.txt`** — Shared across all submodules

## Security Practices

Established during the 2026-06-10 security review (rationale in `_doc/programming_reference.md` → "Security concepts").

- **Last reviewed:** 2026-11-30, by checking each rule against the tracked code (findings in `_doc/programming_notes.md` → "livechat.py: video ID could run shell commands in the new terminal").
- **Review again:** by 2027-05-31, or sooner when a change adds a subprocess call, a secret or credential file, a dependency, or a network/TLS setting. A review means re-running the checks against the code, not only rereading the rules. Update both dates afterwards.

The rules:

- **Secrets stay out of code, git and logs.** API keys live in `.env` (gitignored), preferably as 1Password references (`op://vault/item/field`) resolved at run time (`op read`, as `ytdownload/livechat.py` does, or `op run`). Never hardcode, commit, print or log a key or a resolved value. Keep `.env.example` in step with the variable names the scripts read, with placeholder values only. Cookie exports (`cookies.txt`, `kickcomcookies.txt`) are live session credentials: create them as `0600`, keep them gitignored, and delete them when no longer needed.
- **Never disable TLS verification.** Do not add `nocheckcertificate` (yt-dlp) or `verify=False` (requests) to work around certificate errors — fix the underlying cause instead.
- **yt-dlp remote components:** use `'remote_components': 'ejs:github'`, not `ejs:npm` (yt-dlp's recommended, lower-risk source for the remotely executed JS challenge solver).
- **Subprocess calls:** pass arguments as a list (never `shell=True`), and put `--` before any user-supplied URL/path so it can't be read as an option (e.g. yt-dlp's `--exec`). Neither protects a list item that is itself a shell command line (`bash -c "<command>"`, AppleScript `do script`, `cmd /k`), because the shell interprets all of it. Validate user input against a strict pattern before it goes into such a string, as `livechat.py` does for the video ID.
- **Redact credentials in debug output.** When printing a command or request for debugging, replace cookie/token values with `<redacted>`.
- **Dependencies:** pin minimum versions (`>=`) in `requirements.txt`; when adding a dependency to a submodule, add it to both the submodule and root requirements files.
- **Chat/comment CSVs contain untrusted user text.** Do not add formula-prefix escaping (data must stay verbatim for analysis), and do not open them directly in Excel — see "Opening chat CSVs safely" in the youtube-downloader-app README.
- **No PII or private items in anything that could be pushed to GitHub** (code, docs, session summaries, commit messages), because git history is public and permanent. This covers:
  - names, email addresses, account IDs and personal URLs
  - real YouTube/Kick video, channel or livestream URLs and IDs, even in a throwaway example, since they show what the user watched
  - usernames and message text from the user's chat/comment data

  Use placeholders (`<video ID>`, `<username>`, `examplebot42`) and describe findings without names ("one link-spam account"). Well-known bot services (BotRix, Nightbot) are fine. Before finishing, scan the changed tracked files for real names that came up in the session. Anything private that must be recorded goes in a gitignored folder (e.g. `_notes/`), or in a path added to `.gitignore` first and verified with `git check-ignore <path>`.

## Documentation

See [README.md § Additional documentation](README.md#additional-documentation) for the doc file index (`_doc/programming_notes.md`, `_doc/programming_reference.md`, `_doc/README.md`).

- **Entries in `programming_notes.md` and `programming_reference.md`:** give a technical explanation, then an `### In plain English` subsection that explains the same thing without jargon, with an everyday analogy where it helps.
- **Markdown linting is the markdownlint VS Code extension** (configured by the repo-root `.markdownlint.json`), not a terminal command or Python package. Read its results with the VS Code diagnostics tool. It only checks files that are open in the editor, so ask the user to open the changed `.md` files first, and trust an empty result only if it includes `linesInFile`.
- **Cross-linking within a markdown file:** link to a real heading with `[text](#slug)`; GFM builds the slug by lowercasing the heading, stripping punctuation and turning spaces into hyphens. Never add an `<a id="...">` anchor (it trips markdownlint MD033); make the target a heading instead. A heading owns everything up to the next heading of the same or a higher level, so place a new one where it won't take over unrelated content.
- **No directional references ("above", "below", "earlier", "later in this file"):** they fail for screen-reader users and anyone arriving from a search result or a heading link. Name the target, and link it when it's a heading elsewhere: `see [SABR downloads](#sabr-downloads---sabr)`, not `see "SABR downloads" below`. This applies to all docs, including session summaries. Quoting the words themselves, as in this rule, is fine.

## After Every Change

After any code change, update all related documentation as applicable: `README.md`, `CLAUDE.md`, and the session summary file. There is no root-level `CHANGELOG.md` — skip that step for root-level changes. Submodules that have their own `CHANGELOG.md` (e.g. `youtube-study/` subfolders, `youtube-downloader-app/`) should still be updated.

## Development Environment

- **Shell:** macOS with bash 3.2. Avoid bash 4+ features — no associative arrays, no empty array expansion with `set -u`, etc.
- **Interactive shell is zsh: quote URLs and glob patterns passed to commands** (`"https://…?v=…"`, `--include='*.md'`, `find -name '*.csv'`). zsh expands an unquoted `*`/`?` itself and aborts the whole command with `no matches found` if nothing matches, so the command never runs.

## Session Summaries

At the end of each session, add a summary of what was done to `_doc/claude_summaries/chat-summary_YYYY-MM-DD.md` (today's date). If the file exists, append a new numbered section; otherwise create it. Include only what is unique to the session. Leave out changes to gitignored directories (e.g. `_notes/`), because summaries are committed and should reflect tracked changes only.

A new summary file gets a one-line row in the `claude_summaries/` table in `_doc/README.md`. Keep the row to topic phrases, so the table stays a scan list and doesn't repeat the summary:

- One to three short phrases separated by semicolons, about 12 words in total (e.g. `Limit and resume channel downloads (2.7.0)`).
- Name the area worked on. Leave out option names, function names, file paths, error-message text and explanations; those are found by searching the summary files.
- A released version may be added as a short tag in parentheses.
- When a later session on the same date adds a new topic, add one short phrase to the existing row instead of a new row.
