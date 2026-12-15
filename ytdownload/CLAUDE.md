# ytdownload Module

Tools for capturing YouTube live streams: live chat (`livechat.py`) and live transcription (`captions.py`). This file holds only what the code and the READMEs don't show.

## Where things are

- **What each file does, setup and commands:** `README.md`. Per-tool detail: `README_livechat.md`, `README_captions.md`.
- **Past problems and their fixes:** `_doc/programming_notes.md` at the repo root. General reference: `_doc/programming_reference.md`.
- **Analysis tools** (`analyze.py`, `infojson2csv.py`) have moved to [`youtube-study/analysis/`](../youtube-study/analysis/).

## Configuration

- **API key:** `YOUTUBE_API_KEY` in `.env` (rules: root `CLAUDE.md` → "Security Practices").
- **Quota tracking:** `.youtube_quota.json`, written by the scripts and file-locked because several processes can run at once.
- **Daily quota limit:** 10,000 units by default; `YOUTUBE_DAILY_QUOTA` in `.env` overrides it after Google raises the quota. Details: `README_livechat.md` → "Quota Management".

## Code Conventions

Match the surrounding code (type hints, logging, CSV output). One rule the code doesn't make obvious: every timestamp written to output is US/Eastern, while the quota day runs on Pacific time, because that is when Google resets it. Keep the two apart.

## Important Context

- `livechat.py` and `captions.py` are independent tools — run them in separate terminals simultaneously to capture both chat and speech
- `captions.py` requires Apple Silicon Mac for mlx-whisper GPU acceleration
- `captions.py` reads audio from one long-running ffmpeg through a pipe. Don't go back to one ffmpeg per chunk: each new one re-reads audio, which repeats caption lines (`README_captions.md` → "Why one ffmpeg, not one per chunk")
- `captions.py` hallucination filters: `no_speech_prob < 0.6`, `compression_ratio < 2.4`, and a regex check for words repeating 4+ times consecutively
- All tools accept either full YouTube URLs or video IDs
- `livechat.py` auto-opens a terminal to download the video via yt-dlp simultaneously. `--no-video` skips that, and `--cookies` adds `--cookies-from-browser firefox` to the yt-dlp command (a fixed literal, built in `build_ytdlp_command()`). The command's other options are fixed literals too; keep it that way, because a shell runs the whole string
- Both tools save their CSV in `_output/` next to the scripts (gitignored), found from the script's location and not the current directory. The video from yt-dlp is not saved there: `README_livechat.md` → "Where the files are saved"
