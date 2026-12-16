# _doc

Documentation, reference notes, and session summaries.

## Files

| File | Contents |
| --- | --- |
| `programming_notes.md` | Troubleshooting log — dated problem/cause/fix entries. Add new entries here when you encounter and solve a specific problem. |
| `programming_reference.md` | Thematic reference — API links, how-to notes, and reference tables organized by topic. |

## Folders

### `claude_summaries/`

End-of-session summaries of work done with Claude Code. One file per day; new sessions append a numbered section to the existing file for that date.

This table is a scan list: each row names the topics only. The detail is in the summary file, so search the folder to find a specific option, error or fix.

#### Writing a row

- A new summary file gets one row. The row doesn't repeat the summary.
- Use one to three short topic phrases separated by semicolons, about 12 words in total, with an optional version tag (e.g. `Limit and resume channel downloads (2.7.0)`).
- Name the area worked on. Leave out option names, function names, file paths and error text.
- A later section on the same date adds one short phrase to the existing row, not a new row.

#### Summary files

| File | Contents |
| --- | --- |
| `chat-summary_2026-03-04_11-13-42.md` | Downloader CLI rewrite (click); zsh URL quoting; programming notes cleanup |
| `chat-summary_2026-03-26.md` | Kick VOD downloader with chat; Kick live fallback; app `CLAUDE.md` |
| `chat-summary_2026-03-27.md` | VOD offset backfill script; code review and cleanup of the downloader app |
| `chat-summary_2026-03-28.md` | Claude Code skills overview; backfill script moved into the app; notes reorganized into `_doc/` |
| `chat-summary_2026-03-29.md` | Kick chat noise filter |
| `chat-summary_2026-03-30.md` | Kick live cookie and ffmpeg fixes (2.2.1); Claude Code version Q&A |
| `chat-summary_2026-03-31.md` | `ytdownload/` cleanup; stale README references fixed |
| `chat-summary_2026-04-02.md` | Directory compare: two-way compare mode |
| `chat-summary_2026-04-04.md` | Root `CLAUDE.md`; summary and docupdate skills |
| `chat-summary_2026-05-13.md` | Transcript language variants fix (2.2.2); commit skill |
| `chat-summary_2026-06-06.md` | Kick VOD auto-detection; video-only and chat-only options |
| `chat-summary_2026-06-10.md` | Security review and fixes (2.3.0, 2.4.0); comments-only option |
| `chat-summary_2026-06-30.md` | Word frequency tool; new `youtube-study/` analysis hub |
| `chat-summary_2026-07-02.md` | Kick VOD 403 fix (browser impersonation) |
| `chat-summary_2026-08-02.md` | Kick VOD 404 fix for new video IDs (2.4.1) |
| `chat-summary_2026-08-18.md` | YouTube 403 fixes: PO token provider and SABR option (2.4.2, 2.5.0, 2.5.1); docs survey |
| `chat-summary_2026-08-27.md` | Orphaned Chrome cleanup after SABR downloads (2.5.2) |
| `chat-summary_2026-09-13.md` | Why the PO token script lives outside the venv |
| `chat-summary_2026-09-18.md` | convertcsv command-line arguments (2.4.0) |
| `chat-summary_2026-09-20.md` | Live-stream fragment 403s explained |
| `chat-summary_2026-10-03.md` | SABR comments-only download (2.6.0); plain-English rule for doc entries |
| `chat-summary_2026-10-27.md` | SABR demoted to fallback (2.6.1); Kick VOD source fix (2.6.2); Kick chat sentiment tool; new `CLAUDE.md` rules |
| `chat-summary_2026-11-15.md` | Empty YouTube downloads fix for post-live videos (2.6.3) |
| `chat-summary_2026-11-19.md` | Age-restricted video and PO token failures; clearer end messages (2.6.4) |
| `chat-summary_2026-11-28.md` | Limit and resume channel downloads (2.7.0) |
| `chat-summary_2026-11-30.md` | Security practices review; livechat video ID check (3.3.1); shorter summary index and `CLAUDE.md` |
| `chat-summary_2026-12-01.md` | Livechat cookie and chat-only flags (3.4.0); outdated yt-dlp found no formats |
| `chat-summary_2026-12-02.md` | Rename download folders by date, timestamp and video ID (organize 1.0.0); rename and zsh pitfalls; one-home rule for docs |
| `chat-summary_2026-12-03.md` | Clone only the YouTube tools with a sparse checkout; oversized local Git folder; autocompact |
| `chat-summary_2026-12-05.md` | Link root README to Kick live-stream instructions; Kick VOD 405 fix (2.7.1) |
| `chat-summary_2026-12-07.md` | YouTube API quota: Pacific reset, configurable limit, requesting more (livechat 3.5.0); quota summary and check (3.6.0); zsh file lists in checks |
| `chat-summary_2026-12-12.md` | Limit and sort YouTube comments (2.8.0); search for the error text first; Kick channel's newest VODs (2.9.0); drop duplicate transcript copy (2.10.0); split mixed changes into two commits |
| `chat-summary_2026-12-13.md` | Trim the CLAUDE.md files against Anthropic's harness guidance; include new files in scans; live chat stream-length flag (3.7.0) |
| `chat-summary_2026-12-14.md` | Pasted chat converter: pastes without timestamps, gift and rank columns (2.5.0); downloader archive files in an ignored folder (2.11.0); `captions.py` URL argument and flags, `_output/` folder for captions and live chat CSVs, repeated caption lines fixed (captions 1.5.0, livechat 3.8.0); check of what `captions.py` does when a stream ends |
| `chat-summary_2026-12-15.md` | Kick channel run with a full disk; free disk space check in a shared package; download archive on by default (3.0.0); channel downloads skip live and scheduled streams (3.1.0) |
| `chat-summary_2026-12-16.md` | VS Code terminals no longer opening with the venv: switch terminal activation to `command` mode; split transcripts into paste-sized files (split_text 2.0.0) |

### `2024/`

Reference notes and local LLM experiment sessions.

| File | Contents |
| --- | --- |
| `Using_yt-dlp_cookies.md` | yt-dlp cookie usage reference — `--cookies-from-browser` syntax, supported browsers, profile paths, and troubleshooting |
| `mistral20240725.md` | Local Mistral session (`ollama run mistral`) exploring letter counting and longest words without repeating letters |

### `2023/`

Early experiment notes and AI-assisted debugging sessions.

| File | Contents |
| --- | --- |
| `Claude_debugging.md` | Claude debugging session for Python `exec()` interop — passing modules and input shims into namespaced execution |
| `chatGPT_documentation.md` | ChatGPT session building a random sentence generator with grammar validation (`language_tool_python`) |
