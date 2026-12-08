# ytdownload Module

YouTube live content capture and analysis tools focused on real-time streaming.

## Purpose

This module provides tools for:

- **Live chat capture** - Real-time YouTube live chat collection via YouTube Data API v3
- **Live transcription** - Speech-to-text of live streams using mlx-whisper (run separately from live chat)
- **Video downloading** - Download videos, comments, and metadata via yt-dlp

## Key Files

| File | Purpose |
| --- | --- |
| `livechat.py` | Main live chat fetcher with API quota management |
| `captions.py` | Real-time transcription using mlx-whisper (Apple Silicon optimized) — independent of `livechat.py` |
| `download.py` | Video/transcript/chat downloader |
| `comments.py` | Download video comments to CSV |
| `extract_functions.py` | Shared helpers for emoji/text extraction |
| `merge_parts.py` | Generate ffmpeg filelist.txt to merge .mp4.part files |
| `report_formats.py` | List available video formats for a URL |

> **Analysis tools** (`analyze.py`, `infojson2csv.py`) have moved to [`youtube-study/analysis/`](../youtube-study/analysis/).

## Dependencies

**External tools:**

- `yt-dlp` - YouTube downloading
- `ffmpeg` - Audio/video processing (also used by `captions.py` for chunked audio capture)

**Python packages:**

- `google-api-python-client` - YouTube Data API v3
- `python-dotenv` - Environment variables (.env)
- `pytz` - Timezone handling
- `mlx-whisper` - Apple Silicon GPU transcription (required by `captions.py` only)
- `emoji` - Emoji detection
- `pandas` - Data analysis

## Configuration

- **API Key:** Stored in `.env` file as `YOUTUBE_API_KEY`
- **Quota tracking:** `.youtube_quota.json` (auto-managed, file-locked for multi-process safety)
- **Daily quota limit:** 10,000 units by default; `YOUTUBE_DAILY_QUOTA` in `.env` overrides it after Google raises the quota. The quota day runs on Pacific time; output stays Eastern. Details: `README_livechat.md` → "Quota Management"

## Code Conventions

- **Type hints** throughout (`List[str]`, `Dict[str, Any]`, `Optional[...]`)
- **Eastern Time (US/Eastern)** for all timestamp outputs
- **CSV exports** as primary output format
- **Custom exceptions** for API errors: `LiveChatEnded`, `QuotaExceeded`, `UnrecoverableAPIError`
- **Logging** to both console and files
- **Context managers** for file locking
- **Threading** for audio capture pipelines

## Notes

| File | Purpose |
| --- | --- |
| `_doc/programming_notes.md` | Troubleshooting log — dated problem/cause/fix entries |
| `_doc/programming_reference.md` | Thematic reference — API links, how-to notes, reference tables |

## Important Context

- `livechat.py` and `captions.py` are independent tools — run them in separate terminals simultaneously to capture both chat and speech
- `captions.py` requires Apple Silicon Mac for mlx-whisper GPU acceleration
- `captions.py` hallucination filters: `no_speech_prob < 0.6`, `compression_ratio < 2.4`, and a regex check for words repeating 4+ times consecutively
- All tools accept either full YouTube URLs or video IDs
- `livechat.py` auto-opens a terminal to download the video via yt-dlp simultaneously. `--no-video` skips that, and `--cookies` adds `--cookies-from-browser firefox` to the yt-dlp command (a fixed literal, built in `build_ytdlp_command()`)
- Output filenames include video ID and termination reason

## Running

All main scripts have interactive `main()` functions that prompt for input. `livechat.py` also takes arguments:

```bash
python livechat.py   # Prompts for duration and video URL/ID
python livechat.py --cookies "URL"   # Video download uses Firefox cookies
python livechat.py --no-video "URL"  # Chat only
python livechat.py --check-quota     # Today's quota from .youtube_quota.json; no API key, no units
python captions.py   # Prompts for video URL/ID (Apple Silicon only)
```
