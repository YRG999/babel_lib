# YouTube Live Chat Fetcher

A Python tool that captures YouTube live chat messages in real-time and automatically downloads the live stream video simultaneously.

## Features

- **Flexible URL Input**: Accept full YouTube URLs or video IDs
- **Automatic Video Download**: Opens a new terminal window running yt-dlp to download the live stream
- **Live Chat Capture**: Fetches and logs all chat messages, Super Chats, Super Stickers, and new sponsors
- **Quota Management**: Intelligent API quota tracking to avoid exceeding daily limits
- **Dynamic Polling**: Adjusts polling intervals based on API quota and expected stream duration
- **CSV Export**: Saves chat logs with timestamps, authors, messages, and Super Chat amounts
- **Cross-Platform**: Works on macOS, Linux, and Windows

## Requirements

- Python 3.7+
- YouTube Data API v3 key
- yt-dlp installed and available in PATH
- Required Python packages (see setup)

## Setup

1. **Install required packages:**

   ```zsh
   pip install google-api-python-client python-dotenv pytz python-dateutil
   ```

2. **Install yt-dlp:**

   ```zsh
   pip install yt-dlp
   # or
   brew install yt-dlp  # macOS
   ```

3. **Configure API Key:**
   Create a `.env` file in the project root with your YouTube API key:

   ```zsh
   YOUTUBE_API_KEY=your_api_key_here
   ```

   To get an API key:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a project
   - Enable YouTube Data API v3
   - Create credentials (API Key)

## Usage

Run the script:

```zsh
python ytdownload/livechat.py [--cookies] [--no-video] ["URL or video ID"]
python ytdownload/livechat.py --check-quota
```

| Argument | Effect |
| --- | --- |
| `URL or video ID` | Optional. If you leave it out, the script prompts for it. Quote URLs, because zsh expands an unquoted `?`. |
| `--cookies` | Download the video with your Firefox login cookies (`yt-dlp --cookies-from-browser firefox`). See [Downloading with cookies](#downloading-with-cookies---cookies). |
| `--no-video` | Capture the chat only. No terminal is opened for yt-dlp. |
| `--check-quota` | Show today's quota use and the time to the next reset, then exit. Uses no API key and no units. See [Checking your quota](#checking-your-quota). |

The video is downloaded by default.

You'll be prompted for:

1. **Expected stream duration** (in hours) - helps with quota management
2. **YouTube URL or video ID**, unless you gave it on the command line - accepts any of these formats:
   - Full URL: `https://www.youtube.com/watch?v=VIDEO_ID`
   - Short URL: `https://youtu.be/VIDEO_ID`
   - Live URL: `https://www.youtube.com/live/VIDEO_ID`
   - Just the ID: `VIDEO_ID`

### Example

```txt
$ python ytdownload/livechat.py --cookies "https://www.youtube.com/watch?v=VIDEO_ID"
Enter expected live stream duration in hours (e.g., 4): 3

Extracted video ID: VIDEO_ID
Opening new terminal window to download live stream...

Starting live chat capture...
```

The script will:

1. Extract the video ID from your input
2. Open a new terminal window that runs `yt-dlp --live-from-start -- VIDEO_ID` (with `--cookies-from-browser firefox` added when you pass `--cookies`; skipped with `--no-video`)
3. Start capturing live chat in the current terminal
4. Save all messages to a CSV file: `chat_log_VIDEO_ID_TIMESTAMP.csv`

### Downloading with cookies (`--cookies`)

Use `--cookies` when the yt-dlp terminal shows `Sign in to confirm you're not a bot`, or when the stream needs a logged-in account.

- Firefox must be logged in to YouTube. The browser is fixed to Firefox.
- Quit Firefox completely (Cmd-Q) before you start. A running Firefox keeps its newest cookies in a separate file that yt-dlp does not read, so yt-dlp can pick up stale ones.
- Cookies are only used for the video download. Chat capture uses the YouTube Data API key, so `--cookies` has no effect together with `--no-video`.

## Output Format

The script creates a CSV file with the following columns:

- **Timestamp (ET)**: Eastern Time timestamp of the message
- **Author**: Display name of the message author
- **Message**: The chat message content
- **Message Type**: Type of event (textMessageEvent, superChatEvent, etc.)
- **SuperChat Amount**: Amount if it's a Super Chat or Super Sticker

The last row includes the termination reason (chat ended, quota exceeded, user interrupt, etc.)

## Quota Management

The script includes intelligent quota management:

- Tracks API usage across multiple sessions
- Calculates optimal polling intervals
- Prevents quota exhaustion mid-stream
- Stores quota data in `.youtube_quota.json`

Daily quota limit: 10,000 units, the default Google gives every Google Cloud project.

- `videos.list` call: 1 unit
- `liveChatMessages.list` call: 5 units, whatever the number of messages returned (the script asks for up to 2,000 per call, the API maximum)

The quota belongs to the Google Cloud project your `YOUTUBE_API_KEY` was created in, and Google resets it at midnight Pacific Time. The script's counter starts its new day at the same moment. Timestamps in the output stay in Eastern Time.

If Google raises your quota, set the new limit in `.env`:

```zsh
YOUTUBE_DAILY_QUOTA=50000
```

Leave it unset otherwise. A higher number here does not raise Google's limit: the script would keep polling and Google would answer `quotaExceeded`.

### Checking your quota

**After every session**, the script prints a summary below the "Chat log saved to" line, however the session ended (chat ended, quota used up, or Ctrl-C):

```text
Quota: used 1,245 units this session; 6,310 of 10,000 left today.
Resets at midnight Pacific (3 a.m. Eastern), in 4 h 12 min.
This is this script's own count. Google's count for the whole project: https://console.cloud.google.com/iam-admin/quotas
```

The summary goes to the terminal only, not into the CSV, so the CSV's last row is still the termination reason.

**At any time**, without starting a session:

```zsh
python ytdownload/livechat.py --check-quota
```

This prints the same summary for the whole day, plus the last five sessions started today with their start time (Eastern) and video ID. It only reads `.youtube_quota.json`, so it needs no API key or 1Password sign-in and uses no units.

**Google's own number** is on the [Quotas page](https://console.cloud.google.com/iam-admin/quotas) of the Google Cloud Console: pick the project your API key belongs to, then filter for "YouTube Data API v3". That number is the one that counts. The script's count can be lower, because it doesn't see:

- other scripts or tools that use the same Google Cloud project
- requests that failed: Google charges at least one unit for every request, even an invalid one, but the script only records a request that succeeded

When Google answers `quotaExceeded`, the script sets its own count to used up, so `--check-quota` and any other running session agree with Google until the reset.

#### In plain English

Think of the script as keeping a notebook of what it has spent on Google's prepaid card. At the end of each session it reads you the notebook: what this session spent, what's left today, and how long until the card refills. `--check-quota` reads you the notebook without spending anything. The notebook can only list what the script itself bought, so Google's statement on the Quotas page is the real balance. When Google says "card empty", the script writes that in the notebook too.

### Requesting more quota

Google does not sell extra YouTube API quota. You ask for it, free of charge:

1. Check your usage on the [Quotas page](https://console.cloud.google.com/iam-admin/quotas) of the Google Cloud Console: pick the project your key belongs to and filter for "YouTube Data API v3".
2. Submit the [YouTube API Services – Audit and Quota Extension Form](https://support.google.com/youtube/contact/yt_api_form). Google first audits your project against the [YouTube API Services Developer Policies](https://developers.google.com/youtube/terms/developer-policies), then a member of the YouTube API team contacts you. No timeline is given.
3. Describe your real use. Extra quota may only be used for the use case that was approved (policy III.D.3). Expect questions about stored data: the policies limit storing API data to 30 days unless it is refreshed (III.E.4). Google's [compliance guide](https://developers.google.com/youtube/terms/developer-policies-guide) explains what reviewers look for.
4. If the request is refused, there is an [appeals form](https://support.google.com/youtube/contact/yt_api_appeals).

Don't create a second Google Cloud project to get a second key: the policies require "exactly one (1) API Project" per app (III.D.1.c). Background: [Quota and compliance audits](https://developers.google.com/youtube/v3/guides/quota_and_compliance_audits).

#### In plain English

Google gives each project a daily allowance of 10,000 "units", like a prepaid card that refills at midnight in California. Reading the chat once costs 5 units, so a long stream can use up the card. You can't buy more, but you can ask Google for a bigger allowance. They first check that your project follows their rules, much like a landlord checking references before a bigger lease. Opening a second account to get a second card breaks those rules and can get both cancelled.

## Chat Message Types

The script captures and logs:

- **Text Messages**: Regular chat messages
- **Super Chats**: Paid messages with amount
- **Super Stickers**: Paid stickers with amount
- **New Sponsors**: Channel membership events
- **Other Events**: Any other chat events

## Platform-Specific Terminal Support

- **macOS**: Uses AppleScript to open Terminal.app
- **Linux**: Tries gnome-terminal, konsole, then xterm
- **Windows**: Opens Command Prompt (cmd)

## Error Handling

The script handles:

- API quota limits and rate limiting
- Live chat ending naturally
- Network errors and HTTP errors
- Keyboard interrupts (Ctrl+C)
- Invalid video IDs or non-live streams

All errors are logged, and the CSV file includes the termination reason.

## Tips

- Start the script shortly after the stream begins for complete coverage
- Set expected duration accurately for better quota management
- The yt-dlp download will capture from the start of the live stream
- Chat logs are flushed to disk every 5 minutes to prevent data loss
- You can safely interrupt with Ctrl+C - progress is saved

## Troubleshooting

### "Video not found or not a live stream"

- Verify the video ID is correct
- Ensure the stream is currently live
- Check that live chat is enabled for the stream

### "API quota exceeded"

- Wait until the next day (resets at midnight Pacific Time)
- Reduce polling frequency by increasing expected duration
- Don't run several `livechat.py` sessions at once: they share one daily quota
- Get the chat without the API: `youtube-downloader-app` saves live chat with yt-dlp, which needs no API key (see its [README](../youtube-downloader-app/README.md))
- Ask Google for more quota: see [Requesting more quota](#requesting-more-quota). Don't use extra API keys from other projects; YouTube's policies allow one project per app

### Terminal doesn't open automatically

- Verify yt-dlp is installed: `which yt-dlp`
- Check terminal emulator is available on your system
- Manually run the displayed yt-dlp command if needed

## License

Part of the babel_lib repository.

## Related Documentation

- [CHANGELOG_livechat.md](CHANGELOG_livechat.md) - Version history
- [README.md](README.md) - ytdownload toolkit overview
