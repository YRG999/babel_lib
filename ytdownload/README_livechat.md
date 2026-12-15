# YouTube Live Chat Fetcher

A Python tool that captures YouTube live chat messages in real-time and automatically downloads the live stream video simultaneously.

## Features

- **Flexible URL Input**: Accept full YouTube URLs or video IDs
- **Automatic Video Download**: Opens a new terminal window running yt-dlp to download the live stream
- **Live Chat Capture**: Fetches and logs all chat messages, Super Chats, Super Stickers, and new sponsors
- **Quota Management**: Intelligent API quota tracking to avoid exceeding daily limits
- **Dynamic Polling**: Spaces out the chat checks so the daily quota lasts the expected stream length (`--hours`, default 8)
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

4. **Install the repo's shared `ytcommon` package** (once, from the repo root): `pip install -e .`. The free disk space check comes from it. See the root README's "Setup".

## Usage

Run the script:

```zsh
python ytdownload/livechat.py [--cookies] [--no-video] [--hours N] ["URL or video ID"]
python ytdownload/livechat.py --check-quota
```

| Argument | Effect |
| --- | --- |
| `URL or video ID` | Optional. If you leave it out, the script prompts for it. Quote URLs, because zsh expands an unquoted `?`. |
| `--cookies` | Download the video with your Firefox login cookies (`yt-dlp --cookies-from-browser firefox`). See [Downloading with cookies](#downloading-with-cookies---cookies). |
| `--no-video` | Capture the chat only. No terminal is opened for yt-dlp. |
| `--hours N` | Expected stream length in hours. Default 8. Sets how often the chat is checked so the daily quota lasts. See [Pacing the checks](#pacing-the-checks---hours). |
| `--check-quota` | Show today's quota use and the time to the next reset, then exit. Uses no API key and no units. See [Checking your quota](#checking-your-quota). |

The video is downloaded by default.

The only prompt is for the **YouTube URL or video ID**, and only if you didn't give it on the command line. It accepts any of these formats:

- Full URL: `https://www.youtube.com/watch?v=VIDEO_ID`
- Short URL: `https://youtu.be/VIDEO_ID`
- Live URL: `https://www.youtube.com/live/VIDEO_ID`
- Just the ID: `VIDEO_ID`

### Example

```txt
$ python ytdownload/livechat.py --cookies "https://www.youtube.com/watch?v=VIDEO_ID"

Extracted video ID: VIDEO_ID
Opening new terminal window to download live stream...

Starting live chat capture...
Stream length: 8 h (change with --hours). 1,999 checks left today, so checking about every 14.4 s.
```

The script will:

1. Extract the video ID from your input
2. Open a new terminal window that runs `yt-dlp --live-from-start --no-quiet --print after_move:filepath -- VIDEO_ID` (with `--cookies-from-browser firefox` added when you pass `--cookies`; skipped with `--no-video`)
3. Start capturing live chat in the current terminal
4. Save all messages to a CSV file: `ytdownload/_output/chat_log_VIDEO_ID_TIMESTAMP.csv`

### Where the files are saved

- **Chat CSV:** `ytdownload/_output/`. The folder sits next to the script, is created on the first run, and is the same one `captions.py` uses. It doesn't matter which folder you run the command from. Git ignores the folder, so a capture can't end up in a commit.
- **Video:** not in `_output/`. yt-dlp saves it in the folder the new terminal window starts in, usually your home folder, under a name it builds from the video's title.
  - When the download finishes, the last line in that window is the saved file's full path. That is what `--print after_move:filepath` does; `--no-quiet` keeps yt-dlp's progress lines, which `--print` would otherwise hide.
  - The same happens when you stop a live download with one Ctrl+C: yt-dlp joins what it has into one file and then prints the path. Give it time to finish. Closing the window, or pressing Ctrl+C again while it is joining, can leave unfinished files and no path.

When the chat capture stops, for any reason, the chat terminal prints where the CSV is and which stream it came from. The "Video:" line appears only when a download was started:

```txt
Chat log saved to /path/to/ytdownload/_output/chat_log_VIDEO_ID_20260120_143052.csv
Stream: https://www.youtube.com/watch?v=VIDEO_ID
Video: the other terminal window prints the saved file's path when the download finishes.
```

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
- Spaces out the chat checks to fit the expected stream length (see [Pacing the checks](#pacing-the-checks---hours))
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

### Pacing the checks (`--hours`)

The script spreads the chat checks it can still afford today over the expected length of the stream. `--hours` is that length; the default is 8.

- **Why pace at all:** a check costs 5 units, so a full day's 10,000 units pay for 2,000 checks. The fastest the script checks is once every 5 seconds, and at that rate 2,000 checks are used up after about 2 hours 47 minutes. A longer stream would lose the rest of its chat.
- **How the wait is set:** before each check, wait = time left in the expected stream length ÷ checks left today. The wait is never shorter than 5 seconds, or than the wait YouTube asks for in its answer (`pollingIntervalMillis`).
- **It follows the quota actually left:** the checks left come from `.youtube_quota.json`, which all sessions share. If an earlier session used half of today's quota, the same `--hours 8` waits twice as long. Two sessions running together both slow down.
- **Slower checks lose no messages, up to a point:** each check collects everything posted since the previous one, up to 2,000 messages. Messages only appear on screen in larger batches. At the default's 14.4 seconds, a chat would need about 139 messages a second to pass 2,000. What YouTube does with the extra messages when a check comes too late is not known.
- **Why the default is 8, longer than most streams:** the quota is spread evenly over the expected length, so a long guess spends less. A 3-hour stream uses 37.5% of a full quota under `--hours 8` and 75% under `--hours 4`. The price is that messages appear in a batch every 14 seconds instead of every 7. If you want them sooner and know the stream is short, pass a smaller number.
- **If the stream runs past the expected length,** the checks slow down instead of stopping. The script never plans for less than one more hour, so from one hour before the expected end the wait starts to grow, and it keeps growing for as long as the stream overruns. The script prints a line when the expected length has passed. With `--hours 8` on a full quota, the wait is 14.4 seconds until hour 7, reaches about 39 seconds at hour 8, about 1.7 minutes at hour 9 and about 4.6 minutes at hour 10. Waits that long can pass the 2,000-message limit on a busy chat (about 7 messages a second at 4.6 minutes), so for a stream you expect to be very long, pass a larger `--hours` from the start.
- **When the stream goes offline,** pacing stops. YouTube's answers then carry an `offlineAt` time, the chat closes some time after, and its messages can't be fetched once it has closed. The script prints a line at each step:
  - For the first 2 minutes it checks at the fastest rate, to collect the last messages.
  - If the chat is still open, it checks once a minute.
  - If the chat is still open 30 minutes after the stream went offline, the capture stops, and the CSV's last row says so. This keeps a chat that never closes from using up the quota: the three steps cost at most about 260 units.

  If the stream comes back, normal pacing resumes. Why, and what is still unknown: [programming_notes.md → livechat.py: the last messages when a chat ends](../_doc/programming_notes.md#livechatpy-the-last-messages-when-a-chat-ends).

| `--hours` | Wait on a full quota (2,000 checks) | Wait with half the quota left (1,000 checks) |
| --- | --- | --- |
| 2 | 5 s (the minimum) | 7.2 s |
| 4 | 7.2 s | 14.4 s |
| 8 (default) | 14.4 s | 28.8 s |
| 12 | 21.6 s | 43.2 s |

When capture starts, the script prints what it worked out:

```text
Stream length: 8 h (change with --hours). 1,999 checks left today, so checking about every 14.4 s.
```

The line shows the first wait. The wait is worked out again before every check, so it changes if another session uses quota in the meantime.

#### In plain English

Think of a road trip on one tank of fuel with no petrol station on the way. If you know the trip takes 8 hours, you drive a little slower so the tank lasts. `--hours` is how long you expect the trip to be, and the script picks the speed. If the tank is already half empty when you set off, it drives slower still. Driving slower loses nothing here: each stop picks up every message that was waiting.

The script assumes a long trip (8 hours) unless you say otherwise, because arriving with fuel to spare costs nothing and running dry loses the end of the chat. And if the trip turns out longer than planned, it doesn't drive on at the same speed until the tank is empty. It keeps slowing down, always saving enough for another hour, so it is still moving when the stream ends.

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
- A nearly full disk, checked once at start before any API quota is used: the script exits if there is less than 10 GB free on the disk that holds your home folder (where the yt-dlp window saves the video), or less than 1 GB on the disk that holds `_output/` with `--no-video`. How the check works: [youtube-downloader-app README → "Free disk space check"](../youtube-downloader-app/README.md#free-disk-space-check)

All errors are logged, and the CSV file includes the termination reason.

## Tips

- Start the script shortly after the stream begins for complete coverage
- For a stream longer than 8 hours, pass `--hours` with the expected length (see [Pacing the checks](#pacing-the-checks---hours))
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
- Check less often by passing a larger `--hours` (see [Pacing the checks](#pacing-the-checks---hours))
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
