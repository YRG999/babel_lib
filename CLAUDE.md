# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## General Rules

Each rule in this file has a short reason. Longer reasons and examples are in `_doc/programming_reference.md` → "CLAUDE.md rules: reasons and examples" and "Security concepts".

- **Check the open TODOs for the area.** Before exploring or fixing something, look in `_notes/TODO/todo_*.md` (gitignored) for open items there, such as an upstream bug to watch or a deferred fix. Why: these notes are not in git, so a search of the tracked code misses them.
- **A check only counts if it ran.** Before reporting "no problems", confirm the check (grep, linter, Pylance, a test) covered the intended files: a meaningful exit status (grep: `0` found, `1` none, `2` error), no shell error, and `linesInFile` in VS Code diagnostics. Report a check that didn't run as "not checked", never as clean. Re-run checks after the last edit, because only the final run counts. Why: a scan that never started once passed as an all-clear. Exception: markdownlint (see "Documentation").
- **Show file changes as diffs.** Use the Edit tool by default, because it shows the user a diff. Use a script (`sed -i`, a `python` one-off) when it is the safer tool, e.g. the same change across many lines or files. Then say so first and paste `git diff -- <path>` in the reply (for a gitignored file, copy it first and use `diff -u`). Why: the user reviews changes as diffs, and a description is not a substitute.

## Repository Overview

A collection of experimental Python scripts and utilities. The two most actively developed areas are the YouTube/Kick downloaders. The repo uses a single shared virtualenv at the root.

## Setup

Steps for the shared `venv/` are in the root `README.md`. External tools (`ffmpeg`, `playwright`, `bgutil-ytdlp-pot-provider`, the optional `venv-sabr/`) are set up in `youtube-downloader-app/README.md`; the rules for them are in `youtube-downloader-app/CLAUDE.md`.

- **Pylance needs `./venv/bin/python` as the VS Code interpreter,** or it reports false errors (`_doc/programming_notes.md`).

## Key Submodules

One line each. Scripts are run directly (`python youtube-downloader-app/src/main.py "URL"`); each README has the commands and the detail.

- `youtube-downloader-app/` — primary downloader for YouTube and Kick. Entry point `src/main.py`. Has its own `CLAUDE.md`.
- `ytdownload/` — live-stream tools: `livechat.py` (live chat via the YouTube Data API) and `captions.py` (live transcription). Has its own `CLAUDE.md`.
- `ytcommon/` — package shared by the two downloaders (free disk space check), installed with `pip install -e .`; import it, never copy its code into a script.
- `youtube-study/` — stand-alone tools, run manually on the downloaders' output and never imported by them: `analysis/`, `convertcsv/`, `word_frequency/`, `organize/`, `split_text/`.
- `dir_compare/dir_compare.sh` — copies files missing in a destination.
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
  - the user's local setup: what a local settings file contains (e.g. Claude Code permission rules), which accounts, connectors or extensions are linked, figures and times read from session logs, and paths or file names outside the repo

  Write tracked docs for a public reader: record the general lesson ("how permission rules work"), not this machine's state ("which rule is set here, since when").

  Allowed: a link that credits a public tutorial or source the code was adapted from, such as the scraper tutorial in the root README's `news_scraper.py` entry. Leave these in place and don't report them in a scan.

  Use placeholders (`<video ID>`, `<username>`, `examplebot42`) and describe findings without names ("one link-spam account"). Well-known bot services (BotRix, Nightbot) are fine. Before finishing, scan the changed tracked files for real names that came up in the session. Anything private that must be recorded goes in a gitignored folder (e.g. `_notes/`), or in a path added to `.gitignore` first and verified with `git check-ignore <path>`.

## Documentation

See [README.md § Additional documentation](README.md#additional-documentation) for the doc file index (`_doc/programming_notes.md`, `_doc/programming_reference.md`, `_doc/README.md`).

- **Why the docs are detailed:** the user is not a coder by trade and uses the docs to learn. Keep full explanations and every "In plain English" section. Cut copies, never explanation.
- **One home for each fact.** Explain it fully in one place; elsewhere give one line and a link. The test: "if this changes, how many files must I edit?" Homes: how a tool works → its README; something true in general → `programming_reference.md`; a problem and its fix → `programming_notes.md`; what was done, decided and checked on a date → the session summary; one line per change → the CHANGELOG. `CLAUDE.md` holds rules and one-line pointers and never repeats a README (a new tool is added to a list by name only), because it is loaded into every session. Why: one rule changed on the day it was written and needed edits in four files.
- **Entries in `programming_notes.md` and `programming_reference.md`:** give a technical explanation, then an `### In plain English` subsection that explains the same thing without jargon, with an everyday analogy where it helps.
- **Markdown linting is the markdownlint VS Code extension** (configured by the repo-root `.markdownlint.json`), not a terminal command or Python package. Its problems arrive automatically after each Edit or Write to a `.md` file, open in the editor or not. Fix them then.
  - Don't run a separate lint pass, and don't ask the user to open files for one.
  - No report after an edit is taken to mean no problems. This is the one agreed exception to "A check only counts if it ran". Why: the separate passes cost tokens and the user's time and almost never found anything.
  - Change Markdown with Edit or Write, since a change made by a script gets no report. After a script change, ask the diagnostics tool about that file once.
  - Leave markdownlint out of the closing report and the session summary unless a problem was found and fixed.
- **Cross-linking within a markdown file:** link to a real heading with `[text](#slug)`. Never add an `<a id="...">` anchor (it trips markdownlint MD033); make the target a heading instead, placed where it won't take over unrelated content.
- **No directional references ("above", "below", "earlier", "later in this file")** in any doc, including session summaries: they fail for screen-reader users and anyone arriving from a search result or a heading link. Name the target, and link it when it's a heading elsewhere. Quoting the words themselves, as in this rule, is fine.

## After Every Change

After any code change, update all related documentation as applicable: `README.md`, `CLAUDE.md`, and the session summary file. There is no root-level `CHANGELOG.md` — skip that step for root-level changes. Submodules that have their own `CHANGELOG.md` (e.g. `youtube-study/` subfolders, `youtube-downloader-app/`) should still be updated.

## Development Environment

- **Shell:** macOS with bash 3.2. Avoid bash 4+ features — no associative arrays, no empty array expansion with `set -u`, etc.
- **Interactive shell is zsh: quote URLs and glob patterns passed to commands** (`"https://…?v=…"`, `--include='*.md'`, `find -name '*.csv'`). zsh expands an unquoted `*`/`?` itself and aborts the whole command with `no matches found` if nothing matches, so the command never runs.
- **zsh doesn't split a variable into words: pass a file list as `$(...)`** (`grep -n -E "<pattern>" $(git diff --name-only)`), never as `$F` or through `| xargs grep`, which on macOS hides a failed scan. Why: a private-details scan once searched no files this way (`_doc/programming_reference.md` → "A command stored in a variable: zsh doesn't split it into words").
- **A scan of changed files must include new files:** add `$(git ls-files --others --exclude-standard)` to the list, because `git diff --name-only` lists tracked files only. Don't change the Git index (`git add`, `git add -N`) to make a check work. Why: a new session summary was once left out of a scan, then added to the index unasked (`_doc/programming_notes.md` → "A scan of changed files skipped a new file").

## Session Summaries

At the end of each session, add a summary of what was done to `_doc/claude_summaries/chat-summary_YYYY-MM-DD.md` (today's date). If the file exists, append a new numbered section; otherwise create it. Include only what is unique to the session: the request, decisions, what was checked and what was left open. Mention Pylance only when it found a problem that was fixed, or when a changed file was still unchecked at commit time. A file unchecked at first and then checked clean isn't recorded; still tell the user in the chat about every unchecked file. Why: the user reads these as a record of the work, and routine check results cost tokens without adding to it (the same reason as the markdownlint exception under "Documentation"). Link to the README or reference entry for how something works; don't explain it again. Leave out changes to gitignored directories (e.g. `_notes/`), because summaries are committed and should reflect tracked changes only.

Changes to untracked files (`_notes/`, gitignored data the session wrote) and private details worth keeping (see "No PII or private items" under Security Practices) go in a private companion summary instead. Before writing it, read `_notes/CLAUDE.md` → "Two summaries, one journal" and "Private companion summary" (gitignored, so read it on this machine). The public summary then says only that the area was checked and that the details are kept privately. Don't name the private file or its folder in a tracked file. Why: a draft summary once recorded a local permission setting and was about to be committed to the public repo.

A numbered section covers the work in one commit. Until that commit, treat the section as a draft: fold follow-up work into it. After the commit it is frozen. Later work, including a correction, goes in a new section.

A new summary file gets a one-line row in the `claude_summaries/` table in `_doc/README.md`; a later section on the same date adds a phrase to that row. How to write the row: `_doc/README.md` → "Writing a row".
