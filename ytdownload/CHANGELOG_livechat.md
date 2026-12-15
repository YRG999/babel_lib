# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Versions 4, 6, 7, 10, and 14 were committed to this repository before `livechat.py` existed; their dates are git commit dates. Versions 1–3, 5, 8a, 8b, 9, 11–13 were developed outside the repository; their dates are file modification timestamps.

---

## [3.9.0] - 2026-12-15

### Added

- A free disk space check at start, before any API quota is used. It needs 10 GB free on the disk that holds the home folder when the video is downloaded (where the yt-dlp window saves it), or 1 GB on the disk that holds `_output/` with `--no-video`. If there is less, the script prints how much is free and exits. It uses the repo's shared `ytcommon` package, which needs a one-time `pip install -e .` from the repo root.

## [3.8.0] - 2026-12-14

### Added

- The yt-dlp window prints the saved video's full path as its last line when the download finishes. The command gains two fixed options: `--print after_move:filepath`, and `--no-quiet` so the progress lines still show.
- When the chat capture stops, the script prints the stream's URL under the "Chat log saved to" line and, if a video download was started, a line pointing to the other window for the video's path.

### Changed

- The chat CSV is saved in `ytdownload/_output/`, a gitignored folder next to the script, instead of the folder the command was run from. The folder is created on the first run. The "Chat log saved to" line shows the full path. Where the video is saved has not changed. See README_livechat.md → "Where the files are saved".

## [3.7.0] - 2026-12-13

### Added

- `--hours N` sets the expected stream length, which the script uses to space out the chat checks so the daily quota lasts. Zero, a negative number or text is refused with a usage error.
- When capture starts, one line in the terminal shows the stream length, the checks left today and the resulting wait between checks.

### Changed

- The `Enter expected live stream duration in hours` prompt is removed. The script assumes 8 hours unless `--hours` is given. The old default in the code was 4; a longer default spreads the quota more thinly, so a stream of ordinary length uses less of it.
- The pacing never plans for less than one more hour of stream. Before, it spent the last of the quota at the expected end, and a stream that ran longer was not captured from then on. Now the checks slow down from one hour before the expected end and keep slowing while the stream overruns. A line is printed when the expected length has passed.
- Once YouTube's answer shows that the stream has gone offline (`offlineAt`), the script checks at the fastest allowed rate for 2 minutes, then once a minute, and stops the capture if the chat is still open after 30 minutes. It prints a line at each step. A chat's messages can't be fetched after it closes, so a long wait at the end could have lost the last ones; the limits keep a chat that stays open from using up the quota (at most about 260 units).
- The script now waits before each chat check instead of after it, so the wait comes from the newest answer. Before, the wait lagged one answer behind, and the second check of a session followed the first with no wait at all.

### Fixed

- After a `rateLimitExceeded` error the script retried with the answer it already had and wrote that answer's messages to the CSV a second time. Each answer is now written once.

## [3.6.0] - 2026-12-07

### Added

- A quota summary at the end of every session, in the terminal only (not in the CSV): units used this session, units left today, the time until the reset at midnight Pacific, and a link to Google's Quotas page.
- `--check-quota` prints the same summary for the whole day, plus the last five sessions started today, then exits. It reads `.youtube_quota.json` only: no API key, no 1Password sign-in, no units.

### Changed

- When Google answers `quotaExceeded`, the local quota counter is set to used up, so the summary, `--check-quota` and other running sessions agree with Google until the reset.

## [3.5.0] - 2026-12-07

### Added

- `YOUTUBE_DAILY_QUOTA` in `.env` sets the daily quota limit (default 10,000), for use after Google raises the project's quota. An invalid value falls back to 10,000 with a warning.

### Changed

- The quota counter in `.youtube_quota.json` now starts a new day at midnight Pacific, when Google resets the quota. It used midnight Eastern, so from midnight to 3 a.m. Eastern it reported a full quota that Google had not yet restored. Output timestamps stay in Eastern Time.
- `liveChatMessages.list` now asks for up to 2,000 messages per call instead of 200 (the API allows 200–2,000). A call costs 5 units however many messages it returns, so a busy chat catches up with fewer calls.

## [3.4.0] - 2026-12-01

### Added

- Command-line arguments: `python livechat.py [--cookies] [--no-video] [URL or video ID]`.
  - `--cookies` runs the video download with `yt-dlp --cookies-from-browser firefox`, for streams that fail with `Sign in to confirm you're not a bot`. The browser is fixed, so the flag adds no user input to the command string that the new terminal's shell runs.
  - `--no-video` captures the chat only and opens no terminal for yt-dlp.
  - A URL or video ID given on the command line skips the URL prompt.
- `build_ytdlp_command()` builds the yt-dlp command string, so it can be checked without opening a terminal.

### Changed

- The `Download video as well? (y/n)` prompt is removed. The video is downloaded by default. Use `--no-video` where you used to answer `n`.

## [3.3.1] - 2026-11-30

### Security

- `open_terminal_with_ytdlp()` now refuses anything that isn't an 11-character YouTube video ID (`[0-9A-Za-z_-]`). The ID is placed in a command string that a shell runs in the new terminal window, and `extract_video_id()` returns non-URL input unchanged, so pasted text such as `x; some-command` would have run the second command. On invalid input the video download is skipped with a message and chat capture continues.

### Changed

- Cleared three Pylance "is not accessed" hints, with no change in behavior: the unused `item` parameter of `_handle_new_sponsor()` and `_handle_message_deleted()` is renamed `_` (Pylance still flags `_item`), and the unused `error_content` variable is removed from `_handle_http_error()`.

## [3.3.0] - 2026-02-09

> Historic version: v16.2

### Added

- `ensure_1password_signin()` function that checks authentication status via `op account get` and automatically invokes `op signin` if needed, with a 5-minute interactive timeout.
- `get_youtube_api_key()` now calls `ensure_1password_signin()` before attempting to resolve any `op://` secret reference, so the script prompts for sign-in on first run rather than failing silently.

## [3.2.0] - 2026-02-03

> Historic version: v16.1

### Added

- `get_youtube_api_key()` function that resolves `YOUTUBE_API_KEY` from either a plain string or a 1Password secret reference (`op://`), enabling secrets to be stored in 1Password instead of plaintext `.env` files.
- Missing chat event handlers: `_handle_member_milestone`, `_handle_gift_membership_received`, `_handle_membership_gifting`, `_handle_message_deleted`. These event types were silently falling through to the generic handler before.

## [3.1.0] - 2026-01-20

> Historic version: v16.0

### Added

- `extract_video_id()` function supporting standard, short, embed, and live URL formats; backward compatible with direct video ID input.
- `get_venv_activation_command()` function that detects the active virtual environment via `VIRTUAL_ENV` or `sys.prefix` vs `sys.base_prefix`, then locates the platform-appropriate activation script.
- `open_terminal_with_ytdlp()` function that automatically opens a new terminal window and starts `yt-dlp --live-from-start` — supports macOS (AppleScript/Terminal.app), Linux (gnome-terminal, konsole, xterm), and Windows (cmd). Prepends venv activation when applicable.
- Optional video download toggle: prompt `Download video as well? (y/n) [y]:` after entering video ID, so chat capture can be restarted independently while a video download is already running.
- Streamlined workflow: both video download and chat capture now start automatically without a separate confirmation prompt.

### Changed

- Input prompt changed from `Enter video ID:` to `Enter YouTube URL or video ID:`.

## [3.0.0] - 2026-01-06

> Historic version: v15

### Added

- `QuotaManager` class for cross-session, file-locked API quota tracking stored in `.youtube_quota.json`. Uses `fcntl` file locking on Unix for multi-process safety; falls back gracefully on Windows.
- `YouTubeLiveChatFetcher` refactored to use `QuotaManager` for all API calls via `_execute_quota_guarded_request()`.
- Dynamic polling interval calculation (`_calculate_polling_interval()`) based on remaining quota and expected stream duration.
- `register_session()` call at stream start to log expected duration against quota budget.

### Changed

- Quota management moved from simple per-session counter to persistent cross-process file-backed store (`.youtube_quota.json`).

## [2.12.0] - 2025-01-21

### Changed

- Script renamed from `youtube_live_chat_fetcher14.py` to `livechat.py`.

## [2.11.1] - 2024-09-15

> Historic version: v14

### Added

- Committed to this repository as `youtube_live_chat_fetcher14.py`.
- Based on v13 with same quota management approach and all prior features intact.

## [2.11.0] - 2024-09-14 _(file timestamp)_

> Historic version: v13

### Added

- Proactive quota management in `__init__`: `MAX_DAILY_QUOTA` (10,000), `LIVE_CHAT_MESSAGES_COST` (5 per call), `videos_list_cost` (1 per call).
- Pre-calculated maximum allowed API calls based on configurable expected stream duration (default 4 hours).
- Dynamic polling interval enforced (minimum 5 seconds) to spread quota evenly across the stream.
- Per-call quota counter incremented after each `liveChatMessages.list` call; loop breaks if maximum reached.

## [2.10.0] - 2024-09-14 _(file timestamp)_

> Historic version: v12

### Added

- Termination reason tracking: `termination_reason` variable captures why collection stopped.
- Final row written to CSV with the termination reason (quota exhausted, live chat ended, user interrupt, unexpected error), providing an audit trail for debugging.

## [2.9.0] - 2024-09-14 _(file timestamp)_

> Historic version: v11

### Added

- `QuotaExceeded` exception raised when `quotaExceeded` error reason is returned by the API.
- `UnrecoverableAPIError` exception raised for any other API error that cannot be retried.
- Unified catch block for all three custom exceptions (`LiveChatEnded`, `QuotaExceeded`, `UnrecoverableAPIError`).

## [2.8.0] - 2024-09-14

> Historic version: v10

### Added

- `LiveChatEnded` exception raised when the API returns a `liveChatEnded` error reason, enabling graceful loop exit when a stream ends naturally.
- Enhanced `_handle_http_error()` to extract `reason` and `message` fields from error details.

## [2.7.1] - 2024-09-14 _(file timestamp)_

> Historic version: v9

### Changed

- Logging format simplified to `%(message)s` only, removing redundant timestamp and level prefix from terminal output.
- Chat messages printed via `print()` rather than `logging.info()` for cleaner console display.
- `file_handle.flush()` used in place of `writer.flush()` for more reliable periodic disk writes.

## [2.7.0] - 2024-09-14 _(file timestamp)_

> Historic version: v8b — ChatGPT o1-preview optimization of v8a.

### Added

- `logging` module replacing print statements for info/error output.
- `maxResults=200` added to all `liveChatMessages.list` API calls for better throughput.

### Changed

- Architecture changed from buffering all messages in memory to streaming directly to an open CSV file handle with periodic `flush()`.
- Polling interval fallback changed from hardcoded value to `pollingIntervalMillis` with a 2,000ms default.
- Error handling improved: checks HTTP status codes (403, 429) and decodes bytes responses before parsing.

### Removed

- `is_running` state flag and `_cleanup()` method introduced in v8a (found to be unnecessary and buggy).

## [2.6.0] - 2024-09-08 _(file timestamp)_

> Historic version: v8a — Marked as "does not work properly" — abandoned approach.

### Added

- `is_running` state flag and `_cleanup()` method for graceful shutdown on interrupt.

## [2.5.0] - 2024-09-08

> Historic version: v7

### Changed

- **Major refactor:** all logic moved into `YouTubeLiveChatFetcher` class.
- Message type dispatch replaced with a dict mapping event type strings to private handler methods: `_handle_text_message()`, `_handle_super_chat()`, `_handle_super_sticker()`, `_handle_new_sponsor()`, `_handle_other_event()`.
- Main loop broken into: `_get_live_chat_id()`, `_get_initial_chat_response()`, `_get_next_chat_response()`, `_process_chat_response()`, `_handle_http_error()`, `_print_chat_message()`.
- Full type hints added throughout (`Dict[str, Any]`, `tuple[str, str]`, etc.).

### Added

- Console instructions for running `yt-dlp` in parallel to download the stream.

## [2.4.0] - 2024-09-06

> Historic version: v6

### Added

- `SuperChat Amount` column in CSV output.
- `get_chat_message()` now returns `superchat_amount` separately from message text.
- `superChatEvent`: extracts `userComment` and `amountDisplayString`.
- `superStickerEvent`: extracts sticker `altText` and amount.
- Dedicated print format for superchat events showing amount alongside message.

## [2.3.0] - 2024-09-06 _(file timestamp)_

> Historic version: v5

### Added

- `pytz` and `dateutil` timezone handling; `convert_to_eastern()` converts API UTC timestamps to US/Eastern.
- `get_chat_message()` function dispatching on event type: `textMessageEvent`, `superChatEvent`, `superStickerEvent`, `newSponsorEvent`, and a generic fallback.
- `Message Type` column added to CSV.
- Try/except around per-message processing to handle `KeyError` gracefully without stopping the session.

## [2.2.0] - 2024-08-11

> Historic version: v4

### Added

- CSV export via `save_chat_to_file()`: writes Timestamp, Author, Message rows.
- Periodic flush every 5 minutes (configurable `save_interval`).
- User input prompt for `video_id` instead of hardcoded value.
- Finally block saves any remaining buffered messages on exit.
- CSV filename includes timestamp.

---

## Pre-repository versions

### [2.1.0] - 2024-08-11 _(file timestamp)_

> Historic version: v3

### Added

- `pollingIntervalMillis` from API response read and respected as sleep duration.
- Rate limit detection: checks for `rateLimitExceeded` reason in HTTP errors and sleeps before retrying.

### [2.0.0] - 2024-08-11 _(file timestamp)_

> Historic version: v2

### Changed

- Authentication switched from OAuth 2.0 (`google_auth_oauthlib`) to API key via `.env` file and `python-dotenv`.

### [1.0.0] - 2024-08-11 _(file timestamp)_

> Historic version: v1

### Added

- Initial script.
- OAuth 2.0 authentication.
- Basic `liveChatMessages.list` polling with `nextPageToken` pagination.
- Console output of chat messages.
- Basic `HttpError` handling.
