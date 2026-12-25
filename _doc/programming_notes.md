# Programming notes

*Troubleshooting log — add new entries here when you encounter and solve a specific problem. Include: date, problem, cause, fix, and references, plus an "In plain English" subsection explaining it without jargon. For reference tables, API links, and conceptual notes organized by topic, use [programming_reference.md](programming_reference.md).*

- [BitChute "Connection to api.bitchute.com timed out": the site limits requests](#bitchute-connection-to-apibitchutecom-timed-out-the-site-limits-requests)
- [Kick channel run: "14 of 24 VOD(s) downloaded" but 24 folders](#kick-channel-run-14-of-24-vods-downloaded-but-24-folders)
- [captions.py: the capture never stopped after the stream ended](#captionspy-the-capture-never-stopped-after-the-stream-ended)
- [captions.py: caption lines written several times](#captionspy-caption-lines-written-several-times)
- [convertcsv.py: a paste without timestamps merged most messages into a few rows](#convertcsvpy-a-paste-without-timestamps-merged-most-messages-into-a-few-rows)
- [livechat.py: the last messages when a chat ends](#livechatpy-the-last-messages-when-a-chat-ends)
- [A scan of changed files skipped a new file: git diff lists tracked files only](#a-scan-of-changed-files-skipped-a-new-file-git-diff-lists-tracked-files-only)
- [livechat.py: quota day reset on Eastern time, not Pacific](#livechatpy-quota-day-reset-on-eastern-time-not-pacific)
- [Kick VOD "405 Method Not Allowed": Kick retired the video details endpoint](#kick-vod-405-method-not-allowed-kick-retired-the-video-details-endpoint)
- [Local Git folder was 749 MB: a staged video that was never committed](#local-git-folder-was-749-mb-a-staged-video-that-was-never-committed)
- [rename_outputs.py: undo log crash and a stale log message, found in testing](#rename_outputspy-undo-log-crash-and-a-stale-log-message-found-in-testing)
- [YouTube "No video formats found" with cookies: outdated yt-dlp in the venv](#youtube-no-video-formats-found-with-cookies-outdated-yt-dlp-in-the-venv)
- [livechat.py: video ID could run shell commands in the new terminal](#livechatpy-video-id-could-run-shell-commands-in-the-new-terminal)
- [YouTube "generator raised StopIteration" and "Requested format is not available"](#youtube-generator-raised-stopiteration-and-requested-format-is-not-available)
- [Kick VOD "Requested resource not found": yt-dlp now needs UUIDv7](#kick-vod-requested-resource-not-found-yt-dlp-now-needs-uuidv7)
- [Pylance errors in main.py: wrong interpreter](#pylance-errors-in-mainpy-wrong-interpreter)
- [YouTube 403 Forbidden: missing PO token provider](#youtube-403-forbidden-missing-po-token-provider)
- [Kick VOD 404: new UUIDv7 video URLs](#kick-vod-404-new-uuidv7-video-urls)
- [Claude Code custom skills: project vs user level](#claude-code-custom-skills-project-vs-user-level)
- [Claude Code skills: simplify, loop, schedule, and more](#claude-code-skills-simplify-loop-schedule-and-more)
- [kick_vod_downloader.py: FixupM3u8 failure and missing chat](#kick_vod_downloaderpy-fixupm3u8-failure-and-missing-chat)
- [ytdownload docs reorganization and changelog reconstruction](#ytdownload-docs-reorganization-and-changelog-reconstruction)
- [VSCode Python terminal activating twice](#vscode-python-terminal-activating-twice)
- [Updated yt-dlp to download videos](#updated-yt-dlp-to-download-videos)
- [Download kick videos](#download-kick-videos)
- [Couldn't solve JS challenge](#couldnt-solve-js-challenge)
- [Markdownlint bullets `*` or `-`](#markdownlint-bullets--or--)
- [Python venv hung](#python-venv-hung)
- [VS Code black screen UI](#vs-code-black-screen-ui)
- [Update GitHub CLI passphrase & add once](#update-github-cli-passphrase--add-once)
- [yt-dlp downloading audio-only webm](#yt-dlp-downloading-audio-only-webm)

## BitChute "Connection to api.bitchute.com timed out": the site limits requests

- *Thu, Dec 24, 2026*

**Problem:** after a BitChute channel download of 24 videos, single video downloads (`main.py "https://www.bitchute.com/video/<video ID>/"`) failed, three times over five minutes. The video pass ended with `ERROR: [BitChute] <video ID>: Unable to download media API JSON: … 'Connection to api.bitchute.com timed out. (connect timeout=20.0)'`. The metadata pass a moment later sometimes got through, leaving a description and `.info.json` but no video, and the run printed `Warning: no video file was saved`.

**Cause:** BitChute limits requests from one address by ignoring some of its connections to `api.bitchute.com` instead of answering with an error. yt-dlp's BitChute extractor calls that API three times for every video, in each pass. Timed with `curl` from the same Mac:

| Server | Result |
| --- | --- |
| `api.bitchute.com` | Some tries got no connection within 30 s; others connected after exactly 15 s, and a few at once |
| `www.bitchute.com` (the website) | Connected at once |

The 15 s is macOS's connection retry schedule (new tries after 1, 2, 4 and 8 s): the server dropped the first tries and answered a later one. IPv6 and IPv4 behaved the same, so it wasn't a slow IPv6 fallback. Two things made it worse:

- **Nothing retried.** The BitChute extractor doesn't use yt-dlp's `extractor_retries` (only the media download has `retries`), so one dropped connection lost the whole video pass.
- **Channel runs had no pauses.** Every video's requests went out back to back.

**Fix (youtube-downloader-app 3.3.0, `downloader.py`):**

- **Pauses for BitChute URLs** (`BITCHUTE_PAUSES`): yt-dlp's `sleep_interval_requests` of 1 s before each request, and `sleep_interval`/`max_sleep_interval` of 5–15 s before each video download.
- **A new try after a timeout, for any site** (`_download_url()`, waits in `TIMEOUT_RETRY_WAITS`: 30 s, then 90 s). `_ErrorRecordingYoutubeDL` overrides `report_error()` to keep each error message, because with `ignoreerrors` `download()` returns only a code. A channel or playlist is tried again only when the pass writes the archive file, so videos already saved are skipped. The match filter records whether the URL gave list entries.
- **The hints after a failure fit the error.** A timeout gets advice to wait and download fewer videos; the `--cookies` hint appears only for a YouTube URL.
- `main.py`: a BitChute video URL's default archive is now `bitchute_<channel>.txt` (from the video's `channel_id`), not `youtube_other.txt`.

User guide: [youtube-downloader-app README → "BitChute and other sites"](../youtube-downloader-app/README.md#bitchute-and-other-sites).

**Follow-up (3.4.1): the 5–15 s pause was in the wrong place.** On the next channel run (`--max-videos 5`) only the video that got saved had a pause in front of it, and most of the others timed out. yt-dlp waits for `sleep_interval` in `FileDownloader.download()`, just before it fetches the media file. By then the video's three API requests have already been made. So a video whose API requests timed out never reached the pause, and the next video's requests followed 1 s later. The metadata pass (`skip_download`) never fetches a file, so it never paused at all. The pause now lives in the `match_filter`, which yt-dlp calls with `incomplete=True` for each list entry after the archive check and before looking the entry up (`YoutubeDL.__process_playlist`). It waits `BITCHUTE_PAUSES['between_videos']` (5–15 s) before every entry it lets through except the first of the run, in both passes. `sleep_interval`/`max_sleep_interval` are no longer set. The same run printed the `--no-archive` hint although it had an archive, because the timeout was in the metadata pass, whose archive is a read-only set. That pass now gets its own hint.

**How it was checked:** `_download_url()` was run with yt-dlp's `download()` replaced by a stand-in that fails with a timeout. A video was tried 3 times, a channel with an archive file 3 times, and a channel without one, or with the metadata pass's read-only set, once; a YouTube error that isn't a timeout was tried once and got the cookies hint. A real connection to an address that never answers (`socket_timeout` 2 s) confirmed the captured message contains `timed out`. A real download couldn't be tested while the limit lasted.

### In plain English (BitChute timeouts)

Picture a shop counter where the clerk, after one customer has asked for 24 things in a row, starts pretending not to hear them. The customer isn't told "come back later"; their questions just go unanswered, and now and then one gets a reply. The program used to ask once, give up and go home empty-handed. Now it pauses politely between questions on BitChute, so the clerk is less likely to start ignoring it. If a question goes unanswered, it waits half a minute and asks again, then a minute and a half. If the clerk is still ignoring it after that, only a longer break helps, and the program now says so.

The first version of the pause had a flaw. The program paused only just before carrying an item out of the shop, after it had already asked the clerk about it. When a question went unanswered, nothing was carried out, so there was no pause, and the next question came straight away. The second trip, which only collects the paperwork, never carries anything out, so it never paused either. Now the program pauses before each new question, whatever happened with the one before.

## Kick channel run: "14 of 24 VOD(s) downloaded" but 24 folders

- *Tue, Dec 15, 2026*
- **Session:** [chat-summary_2026-12-15.md](claude_summaries/chat-summary_2026-12-15.md)

**Problem:** a download of a whole Kick channel (`main.py "https://kick.com/<username>/videos"`, no `--max-videos`) ran for several days, made 24 `kick_outputN/` folders, and ended with `Done: 14 of 24 VOD(s) downloaded.` The folders made it look as if more had downloaded than the message said.

**What the folders showed:**

| Folders | Contents | Meaning |
| --- | --- | --- |
| The first 14 | `metadata.json`, a complete `.mp4` (5–77 GB), `_chat.csv`, `_chat.ndjson` | Downloaded |
| The 15th | `metadata.json`, a 60 GB `.mp4.part` and fragment files | Failed partway through the video |
| The last 9, all made within one minute | `metadata.json`, and a `.part` of 0–14 MB or nothing | Failed within seconds of starting |

**Cause:** the laptop's disk filled up. The 15th VOD used the last free space, and from then on yt-dlp failed at once on each remaining VOD. The count of 14 was correct. Three things in `kick_vod_downloader.py` (2.11.0) made it confusing:

- `download_vod()` creates the `kick_outputN/` folder and writes `metadata.json` before the video download starts, so a failed VOD still leaves a folder.
- When yt-dlp exits with an error, `download_vod()` stops before the chat step, so a failed VOD has no chat (the same order as [kick_vod_downloader.py: FixupM3u8 failure and missing chat](#kick_vod_downloaderpy-fixupm3u8-failure-and-missing-chat)). Every finished VOD has chat; there is no limit on how many get it.
- The closing error listed the failed VODs by title only. Several had the same title, and nothing linked a title to a folder.

**Fix (youtube-downloader-app 3.0.0):**

- **Disk check before each VOD,** before its folder is made: about 3 GB per hour of the VOD, at least 10 GB (1 GB for `--chat-only`). If there isn't enough, the channel run stops, lists the VODs not started and makes no more folders. A check only at the start would not have caught this run: the disk had room then. The check lives in the new shared `ytcommon/disk.py` ([programming_reference.md → "A shared package: ytcommon and pip install -e"](programming_reference.md#a-shared-package-ytcommon-and-pip-install--e)), which `main.py`, `livechat.py` and `captions.py` also use once at start.
- **Failed VODs are listed with their folders,** one per line with start time and title, marked as safe to delete. `download_vod()` raises `VodFailed`, a `ClickException` that carries the folder name.
- **A download archive is kept by default** (`src/archive/kick_<username>.txt`), so running the same command again downloads only the VODs that failed or were not started. Before, the archive was kept only with `--archive`, and this run had none, so a rerun would have fetched all 24 again.

User guide: [youtube-downloader-app README → "Free disk space check"](../youtube-downloader-app/README.md#free-disk-space-check) and ["Kick channel: newest VODs"](../youtube-downloader-app/README.md#kick-channel-newest-vods).

**How it was checked:** `download_channel()` was run in a scratch folder with Kick's API, yt-dlp and the chat download replaced by stand-ins: five VODs with the same title, yt-dlp failing on the second, and the disk check failing from the fourth. The run made three folders, recorded the two good VODs in the archive, and ended with the failed VOD and its folder plus the two VODs not started. A second run with the same archive skipped the two recorded VODs and downloaded the other two.

**Recovering a run like this one:** Kick keeps VODs for about 30 days, so get the missing ones soon. Make an archive of the VODs that finished (one `kick <id>` line per finished folder, the `id` from its `metadata.json`), named as the default (`src/archive/kick_<username>.txt`). Delete the folders of the failed VODs, and run the same command again.

### In plain English (14 of 24)

Think of a removal company that sets out a labelled box for each room before packing it. Halfway through, the van is full. The packers keep going, setting out a box for each remaining room, finding no room for anything and moving on. At the end the foreman's sheet says "14 of 24 rooms packed", and that is right: ten boxes are empty or half full. The fix is for the packers to check the van before setting out each box, to stop when it is full, and to give the foreman a list of which boxes are the empty ones. The checklist (the archive) means the next trip only packs the rooms that weren't done.

## captions.py: the capture never stopped after the stream ended

- *Mon, Dec 14, 2026*
- **Session:** [chat-summary_2026-12-14.md](claude_summaries/chat-summary_2026-12-14.md)

**Problem:** a capture running `ytdownload/captions.py` 1.4.0 went on after its stream had ended. The terminal printed the same two lines again and again until Ctrl+C:

```txt
Audio queue timeout, checking stream...
Audio capture timeout, continuing...
```

**Cause:** three things in the 1.4.0 code combined.

- **ffmpeg waits on a stream that has gone quiet.** A live stream is a playlist of short audio pieces. When a stream ends without an end marker in the playlist, ffmpeg keeps reloading the playlist to look for new pieces, up to 1,000 times by default (`-m3u8_hold_counters`). It does not exit.
- **The script's time limit skipped its own safety counter.** The script gave each ffmpeg 40 seconds. When that ran out, this code ran:

  ```python
  except subprocess.TimeoutExpired:
      logging.warning("Audio capture timeout, continuing...")
      consecutive_failures += 1
      continue          # back to the top of the loop
  ```

  The counter went up, but the line that reads it (`if consecutive_failures >= max_failures: break`) sits further down the loop, and `continue` jumps over it. So the count was never looked at on this path.
- **The "is it still live?" check could no longer happen.** It ran after every 10 good chunks, or after a 403 error. A stream that has gone quiet produces neither.

**Fix (captions 1.5.0):** the capture was rewritten for another reason ([captions.py: caption lines written several times](#captionspy-caption-lines-written-several-times)), and the new shape removes this fault:

- ffmpeg is told to give up after 12 reloads without new audio (`-m3u8_hold_counters 12`), and after 30 seconds with no answer from the network (`-rw_timeout`).
- Every time ffmpeg stops, for any reason, the code arrives at the same few lines: ask YouTube whether the stream is still live, stop if it is not, and stop after five reconnections in a row that brought no audio. No path skips them.

**How it was checked:**

| Test | Result |
| --- | --- |
| A made-up playlist with no end marker and no new pieces, with `-m3u8_hold_counters 12` | ffmpeg stopped by itself after 28 seconds |
| The same playlist with ffmpeg's default | still running after 100 seconds |
| A made-up playlist with an end marker | ffmpeg stopped at once |
| `captions.py` 1.5.0 started on a real stream that had just ended | printed `Stream is no longer live, stopping`, wrote `Stream ended` as the termination reason, and exited after 14 seconds |
| `captions.py` 1.5.0 capturing a live stream until it ended (run by the user) | the capture ended properly |

The made-up playlist was built with ffmpeg from 20 seconds of test tone (`-f hls -hls_time 5`), and the `#EXT-X-ENDLIST` and `#EXT-X-PLAYLIST-TYPE` lines were then removed, which is how a live playlist that has stopped growing looks.

The last row is the whole sequence in one real run. The rows before it tested its two halves apart: ffmpeg giving up, and what the script does once ffmpeg has stopped.

**Still printed:** in the half minute before ffmpeg gives up, 1.5.0 can print `Audio queue timeout, checking stream...` once or twice. It is harmless there.

**The general lesson:** a counter protects a loop only if every path through the loop reaches the line that reads it. When a loop has several `continue` statements, check each one against the loop's exit tests. The safer shape is one place, reached by every path, that decides whether to carry on.

### In plain English (the capture that never stopped)

Picture a night guard told: "if the building stays empty for five rounds in a row, lock up and go home." The guard keeps a tally. But the tally is only read at the front desk, and after an empty round the guard takes a shortcut that never passes the desk. The tally reaches fifty and nobody looks at it, so the guard walks rounds all night in an empty building.

Two more things made it worse. The guard's instructions said to try each door a thousand times before deciding it was shut. And the one phone call that would have settled it ("is anyone still working tonight?") was only made after every tenth round that found people, which had stopped happening.

In the new version every round ends at the front desk, whatever happened on it. The same two questions are asked there each time: is the building still in use, and how many empty rounds in a row is that?

## captions.py: caption lines written several times

- *Mon, Dec 14, 2026*
- **Session:** [chat-summary_2026-12-14.md](claude_summaries/chat-summary_2026-12-14.md)

**Problem:** a test capture with `ytdownload/captions.py` wrote most sentences two to four times, with times a second or two apart. Of 132 rows, 88 had the same text as an earlier row. A caption file made by the same code on another stream had far fewer repeats (141 of 885 rows), so the problem had gone unnoticed.

**How the script captured audio (up to 1.4.0):** for every chunk it started a new ffmpeg with `-t 10`, meaning "record 10 seconds, then stop", and wrote the result to a temporary `.wav` file.

**Cause:** a YouTube live stream is delivered as HLS: a playlist of short audio pieces, with new ones added as the stream goes on. Two facts about ffmpeg and HLS combine badly:

- A new ffmpeg does not start at the newest piece. It starts three pieces back (`-live_start_index`, default `-3`).
- Pieces that already exist are downloaded as fast as the network allows, not at the speed of the sound.

On the test stream each piece was 5 seconds long. Three pieces are 15 seconds of audio that already exist, which is more than the 10 seconds asked for. So each ffmpeg finished without waiting for any new audio.

**How it was confirmed:** three captures were run one after another with the script's own ffmpeg command, and measured:

| Check | Result |
| --- | --- |
| Time taken to record 10 seconds of audio | 1.4 seconds, each time |
| Where the start of capture 2 is found in capture 1 | 5.05 seconds in (a new piece had appeared between them) |
| Where the start of capture 3 is found in capture 2 | 0.00 seconds in: the same audio again |

The overlap was found by sliding the first 2 seconds of one capture along the one before it and measuring how alike the sound is at each position (a correlation). A first attempt compared the raw bytes and found nothing. That test was too strict: two separate conversions of the same sound differ slightly in their numbers, so they are never identical byte for byte.

**Why the rate differs between streams:** it depends on the length of the pieces. With 2-second pieces, three pieces are only 6 seconds, so ffmpeg has to wait for 4 seconds of new audio, and consecutive chunks overlap much less.

**Fixes considered:**

| Option | Result | Verdict |
| --- | --- | --- |
| One ffmpeg for the whole capture, sending raw audio through a pipe; the script cuts it into chunks by counting bytes | Every moment of audio is read once | **Chosen** |
| One ffmpeg that writes numbered chunk files itself (its `segment` output) | Same | Rejected: the script would have to work out when each file is finished being written |
| Keep one ffmpeg per chunk, but start at the newest piece (`-live_start_index -1`) | Overlaps or skips audio, depending on timing | Rejected: reduces the problem, doesn't remove it |
| Keep one ffmpeg per chunk and delete repeated text afterwards | The same audio is still transcribed several times | Rejected: hides the symptom, wastes GPU time, and would delete a phrase someone really said twice |
| Let yt-dlp download and pass the audio to ffmpeg | Every moment read once | Rejected: two linked processes to manage |
| Another tool (streamlink) or a streaming-Whisper library | Every moment read once | Rejected: a new dependency and a rewrite |

**The fix (captions 1.5.0):** ffmpeg writes raw audio (`-f s16le`, 16,000 samples a second, one channel, 2 bytes a sample) to its standard output, and the script reads it:

```python
chunk_bytes = self.chunk_duration * BYTES_PER_SECOND   # 10 s × 32,000 = 320,000 bytes
data = process.stdout.read(chunk_bytes)                # waits until that much has arrived
audio = np.frombuffer(data, np.int16).astype(np.float32) / 32768.0
```

- `read(n)` on a pipe returns exactly `n` bytes, or fewer only when the other end has closed. So a short read means ffmpeg has stopped, and the script then checks whether the stream is still live and reconnects.
- mlx-whisper accepts audio as an array in memory, so no temporary file is needed.
- On a reconnect, ffmpeg is started with `-live_start_index -1`, so at most about one piece is read a second time.
- ffmpeg's messages go to a file, not a pipe. A pipe that nobody reads fills up, and the program writing to it then stops and waits.
- ffmpeg is stopped with `kill`, not `terminate`. While waiting on the network it took 5 seconds to answer `terminate`; it writes only to the pipe, so stopping it at once loses nothing.

**Result on the same stream:** 33 rows with 0 repeats in 100 seconds, and no row with a time before the row preceding it. Stopping ffmpeg partway through a run produced one "reconnecting" line and no repeated chunk.

**Not tested:** a real URL expiry several hours into a capture. It goes through the reconnect path that was tested by stopping ffmpeg by hand. A stream that ends on its own was tested afterwards: [captions.py: the capture never stopped after the stream ended](#captionspy-the-capture-never-stopped-after-the-stream-ended).

**What the always-open ffmpeg costs in memory and CPU:** [README_captions.md → What the always-open ffmpeg costs](../ytdownload/README_captions.md#what-the-always-open-ffmpeg-costs).

### In plain English

Picture taking notes from a radio show by phoning a hotline that plays the show. The old script hung up and redialled for every 10 seconds of notes. But the hotline doesn't join you at the live moment: each call starts about 15 seconds back and plays that part at high speed to catch you up. So every call began by replaying what the previous call had already played, and the same sentences were written down again and again.

The fix is to stay on one call for the whole show and count off every 10 seconds of what you hear. Nothing is heard twice, because the call never restarts. If the line drops, you redial once, and you might hear a few seconds again at that one moment.

The reason it looked fine on other shows: some hotlines replay only a few seconds when you call, so the repeats were short and easy to miss.

## convertcsv.py: a paste without timestamps merged most messages into a few rows

- *Mon, Dec 14, 2026* (convertcsv 2.5.0)
- **Session:** [chat-summary_2026-12-14.md](claude_summaries/chat-summary_2026-12-14.md)

**Problem:** a hand-copied YouTube live chat converted to about a tenth of the rows it should have had. Each row's `message` held several people's usernames and messages run together. The first sign was a new kind of line, `@exampleuser sent Flower`, landing whole in the `user` column.

**Cause:** there were four separate causes, and the gift line was the smallest.

- **No timestamps in the paste.** `parse()` started a new row when it met a timestamp line. With none in the paste, a username line only started a row when a membership line ("New member") followed it. Every other username was added to the row before it as message text.
- **The gift on the username line.** The code took the whole `@` line as the username.
- **A badge line.** YouTube now shows `#1`, `#2` or `#3` under some usernames. It arrived as a line of its own before the message and was joined to the front of the message.
- **A notice line.** "Welcome to live chat! …" belongs to no user and was added to the previous person's message.

The paste did hold the information needed to split the rows. YouTube puts a zero-width space (U+200B, a character with no width on screen) in front of the text a person typed. Username, badge, membership and notice lines have none. In the sample, every typed line had the marker and no username line did. But `_normalize()` removed zero-width characters from every line *before* the parser decided what kind of line it was, so the marker was gone by the time it was needed.

**Fix (2.5.0):**

- `parse()` keeps the raw line next to the cleaned one. `_is_typed()` reads the raw line to see whether it starts with the marker. The cleaned line is still what goes into the CSV.
- The script checks once whether the paste has any timestamp. If it has none, every `@` line that is not typed starts a new row. If it has timestamps, rows start on the timestamp as they did before.
- In both formats a typed line is always message text, including one that begins with an `@mention`, ends in "member" or is only a number. Before, the last two were filed as a membership tier and a dollar amount.
- A username line is split at its first space: the handle goes to `user`, and the remaining text is checked for a gift.
- New columns `rank` and `event`. What goes in each is in the [convertcsv README → CSV columns](../youtube-study/convertcsv/README.md#csv-columns).
- The notice line is skipped. So is `Chat...`, the placeholder of the message box, which is copied at the end of a paste.

**How it was checked:**

- The paste without timestamps gave one row per username line, with no username containing a space, and the counts of badges, gifts and membership lines matched counts taken from the paste with `grep`.
- The old script was loaded from Git (`git show HEAD:<path>`) and run beside the new one. On a made-up timestamped paste, the rows were the same apart from the two new, empty columns.
- A real paste with timestamps was added during the session. It carried the same marker: every typed line had it and no username line did. Old and new scripts gave the same number of rows, and the rows that differed were only the ones with a badge or the `Chat...` line.

**Left open:** a paste from before YouTube added the marker has not been seen. Its lines would all count as "not typed", and the script then falls back to its earlier rules.

**The general lesson:** clean a value after deciding what it is, not before. Cleaning removes detail, and the detail may be the only thing that tells two kinds of line apart.

### In plain English

Picture a stack of letters where the sender's name is always written in blue ink and the letter itself in black. A helper is asked to type them up, one sender per row. The old instructions said "start a new row each time you see a date stamp". That worked until a stack arrived with no date stamps, and the helper typed nearly everything into a handful of very long rows.

The ink colour would have solved it: blue means "a new sender starts here". But the helper had been photocopying every page in black and white first, to tidy it up, and only then reading it. The copies looked cleaner and had lost the one clue that mattered.

The fix is to look at the original page to decide what a line is, and use the tidy copy only for what gets typed up. The new kinds of line (a gift, a `#1` badge, a house notice) then each get their own place and stop being mixed into someone's message.

## livechat.py: the last messages when a chat ends

- *Sun, Dec 13, 2026*
- **Session:** [chat-summary_2026-12-13.md](claude_summaries/chat-summary_2026-12-13.md)

**Background (what `--hours` does):** each chat check costs 5 quota units, and a day's quota pays for 2,000 checks. `--hours` is the expected stream length (default 8). The script divides the time left by the checks left and waits that long between checks, so the quota lasts the whole stream. On a full quota, 8 hours gives a wait of about 14.4 seconds; with less quota left, or once a stream runs past its expected length, the wait can reach a minute or more. The full explanation, with a table and a plain-English part, is in [README_livechat.md → Pacing the checks](../ytdownload/README_livechat.md#pacing-the-checks---hours).

**Problem:** can that wait lose the messages posted just before the chat ends? Does YouTube hand over the last messages, or only answer "chat ended"?

**Cause:** Google's documentation does not settle it. What it does say:

- Once a chat has ended, every request gets HTTP 403 with the reason `liveChatEnded`, and no messages. The older `chatEndedEvent` message type is "no longer emitted", so the error is the only end signal.
- "After the broadcast ends, live chat is no longer available for that event." So messages that were not collected in time cannot be fetched through this API afterwards.
- A successful answer from `liveChatMessages.list` can carry `offlineAt`: "The date and time when the underlying livestream went offline", "only present if the stream is already offline". That field could not appear in a successful answer unless some answers still arrive after the stream stops. This is an inference; Google does not say it outright.
- How long the chat stays open after the stream goes offline is not stated. A search found no measurement by other developers.

So there is a window between "stream offline" and "chat closed" in which the last messages can still be collected, and its length is unknown. A check that falls after the window gets the 403 and loses whatever was posted since the previous check. Before this fix the script ignored `offlineAt` and kept its paced wait until the 403 arrived.

**Fix (v3.7.0):** as soon as an answer carries `offlineAt`, `_calculate_polling_interval()` stops pacing. It works in three steps, timed from the moment the script first sees the stream offline:

| Time since the stream was seen offline | Wait between checks | Most it can cost |
| --- | --- | --- |
| 0 to 2 minutes | The shortest allowed: 5 seconds, or YouTube's `pollingIntervalMillis` if longer | 24 checks, 120 units |
| 2 to 30 minutes | 60 seconds | 28 checks, 140 units |
| After 30 minutes | The capture stops, with the reason in the CSV's last row | 0 |

- **Why limits at all:** without them, a chat that stays open after its stream would be checked every 5 seconds for as long as it stays open, about 3,600 units an hour.
- **Why so little is lost by slowing down:** the first answer that says "offline" already contains everything posted up to then. Later checks only collect what is typed after the stream is over.
- **The three numbers** are constants at the top of `livechat.py` (`OFFLINE_FAST_SECONDS`, `OFFLINE_SLOW_WAIT_SECONDS`, `OFFLINE_STOP_SECONDS`). They are guesses, since the length of the window is unknown.
- **A second fix was needed for the first one to work.** The loop worked out a wait, fetched the next answer, and only then slept. So each wait came from the answer before the newest one, and the first "offline" answer was still followed by one full paced wait. The loop now sleeps before each check, so the wait comes from the newest answer.

Checked offline against a made-up stream and a made-up clock: a chat that never closes (24 fast checks, 28 slow ones, then the stop row), a chat that closes after 40 seconds, and a stream that comes back live. Not checked against a real stream.

**Still open:**

- Whether anything is lost in practice. Test: capture one stream with `livechat.py` and with the downloader app's chat download, then compare the last rows of the two files.
- How long YouTube keeps a chat open. In a real capture, the time between the "stream has gone offline" line and the end of the capture is the answer; tune the three numbers from that.
- The fast checks need quota that is still unspent. The pacing used to spend the last of it at the expected end. It now always keeps some back by never planning for less than one more hour ([README_livechat.md → Pacing the checks](../ytdownload/README_livechat.md#pacing-the-checks---hours)), but after a long overrun little is left: in the offline test, a 10-hour stream under `--hours 8` ended with 60 units, enough for 12 checks.

**References:**

- [LiveChatMessages resource](https://developers.google.com/youtube/v3/live/docs/liveChatMessages): the `liveChatEnded` and "no longer available" wording
- [LiveChatMessages: list](https://developers.google.com/youtube/v3/live/docs/liveChatMessages/list): `offlineAt`, `pollingIntervalMillis`, `nextPageToken`
- [REST reference: liveChatMessages](https://developers.google.com/youtube/data/reference/rest/v3/liveChatMessages) and [liveChatMessages.list](https://developers.google.com/youtube/data/reference/rest/v3/liveChatMessages/list): the same facts in the newer reference
- [LiveChatMessages: streamList](https://developers.google.com/youtube/v3/live/docs/liveChatMessages/streamList): the streaming alternative to polling, not used by the script
- [YouTube Live Streaming API errors](https://developers.google.com/youtube/v3/live/docs/errors) and [YouTube Data API errors](https://developers.google.com/youtube/data/reference/rest/v3/errors): the error table that lists `liveChatEnded`
- Two public projects that handle the same error, found in the search: [one that resets its stored chat ID on `liveChatEnded`](https://github.com/clear-bg/NSS-Result-Tracker/pull/420) and [one that concludes an ended chat cannot be fetched](https://github.com/shinjo15/agent_moderator/issues/38)

### In plain English (last messages when a chat ends)

Picture a shop with a letterbox that you empty every so often. While the shop is open, it doesn't matter much how often you come by: the letters wait for you. But when the shop closes for good, the letterbox is sealed, and anything still inside is gone.

YouTube's chat works the same way. The script empties the letterbox every few seconds, and it spaces its visits out to save its daily allowance (that spacing is what `--hours` sets). The risk is at closing time: if the box is sealed between two visits, the last few letters are lost. Google's manual doesn't say how long the box stays open after the stream stops.

It does give a warning sign, though. Once the stream has stopped, each answer includes a note saying "the stream went offline at this time". The script now watches for that note. When it appears, the script stops saving its allowance and comes by as often as it is allowed, so it has the best chance of one last visit before the box is sealed.

It doesn't keep that up for ever, because some boxes are never sealed. After two minutes of frequent visits it comes by once a minute, and after half an hour it stops coming and writes down why. By then it already has every letter posted while the shop was open.

## A scan of changed files skipped a new file: git diff lists tracked files only

- *Sun, Dec 13, 2026*
- **Session:** [chat-summary_2026-12-13.md](claude_summaries/chat-summary_2026-12-13.md)

**Problem:** the private-details scan takes its file list from `git diff --name-only`. A session that creates a file, such as the first session summary of a day, would report "nothing found" for a file the scan never opened. To get the new summary into the list, Claude ran `git add -N` on it without asking. That made the scan work, but it changed the Git index, which the user had not asked for.

**Cause:** `git diff` compares files Git already tracks. A file that has never been added is *untracked*, and `git diff` doesn't mention it at all. `git add -N` ("intent to add") records in the index that the file will be added, without staging its content, so the file then shows up in `git diff`. It is still a change to the index: `git status --short` shows the file as added (`A`) instead of untracked (`??`), and a later `git commit -a` would include it.

**Fix:** leave the index alone and build the list from two read-only commands:

```zsh
grep -n -E "<pattern>" $(git diff --name-only HEAD) $(git ls-files --others --exclude-standard)
```

- `git diff --name-only HEAD` lists every tracked file that differs from the last commit, staged or not. Without `HEAD` it leaves out changes that are already staged.
- `git ls-files --others --exclude-standard` lists the untracked files, minus anything `.gitignore` covers.

The `git add -N` was undone with `git reset -- <file>`, which puts the file back to untracked and leaves its content alone. The rule is now in the root `CLAUDE.md` → "Development Environment", and this case is listed in [programming_reference.md → A check only counts if it ran](programming_reference.md#a-check-only-counts-if-it-ran).

### In plain English (scan skipped a new file)

Git keeps a list of the files it is looking after. `git diff` answers one question: "which files on my list have changed?" A file created a minute ago isn't on the list yet, so `git diff` says nothing about it, the same way a class register can't mark a pupil absent who was never enrolled.

The scan for private details used that answer as its to-do list, so a new file was never on it. The shortcut taken was to pencil the new file onto Git's list, which worked but altered the list without permission. The better way is to ask Git a second question, "which files here are *not* on your list?", and scan both answers. Asking questions changes nothing.

## livechat.py: quota day reset on Eastern time, not Pacific

- *Mon, Dec 7, 2026*
- **Session:** [chat-summary_2026-12-07.md](claude_summaries/chat-summary_2026-12-07.md)

**Problem:** `livechat.py` ran out of YouTube Data API quota. Reviewing the quota code against Google's documentation turned up three issues: the script's local counter could disagree with Google about when the day starts, the 10,000-unit limit was hardcoded, and each chat request asked for the smallest batch allowed.

**Cause:** `YouTubeLiveChatFetcher` passed `timezone=self.eastern` to `QuotaManager`. `QuotaManager` uses that time zone only to decide the date key in `.youtube_quota.json` (`_today_key()`), so its count reset at midnight Eastern, while Google resets at midnight Pacific. From midnight to 3 a.m. Eastern the script reported a full quota that Google had not yet restored. Google's `quotaExceeded` error was still caught, so a run ended cleanly, but earlier than the script predicted. Separately, `MAX_DAILY_QUOTA = 10000` was a literal, so a quota increase from Google would have gone unused. And `maxResults=200` (commented "maximum") was the API's minimum; the allowed range is 200–2,000.

**Fix (v3.5.0):** the quota counter now uses `US/Pacific`; `self.eastern` still formats every output timestamp. `get_daily_quota_limit()` reads `YOUTUBE_DAILY_QUOTA` from `.env` (default 10,000, with a warning on an invalid value). Both `liveChatMessages.list` calls ask for 2,000 messages. Checked offline against a temporary quota file, without using API units. How to ask Google for more quota: [README_livechat.md → Requesting more quota](../ytdownload/README_livechat.md#requesting-more-quota).

### In plain English

The script keeps its own tally of how much of Google's daily allowance it has spent, so it can pace itself through a stream. Google refills the allowance at midnight in California, but the script's tally was reset at midnight in New York, three hours too soon. For those three hours the script believed it had a full tank when it was still running on yesterday's fuel.

Now both clocks agree. The limit can also be raised in the settings file if Google grants more. And each time the script checks the chat, it now carries away up to 2,000 messages instead of 200. Each check costs the same, so on a very busy chat it needs fewer checks to keep up.

## Kick VOD "405 Method Not Allowed": Kick retired the video details endpoint

- *Sat, Dec 5, 2026*
- **Session:** [chat-summary_2026-12-05.md](claude_summaries/chat-summary_2026-12-05.md)

**Problem:** every `kick_vod_downloader.py` run failed before downloading anything, with `Error: Request failed after 5 attempts: 405 Client Error: Method Not Allowed for url`. Recording the same VOD with `yt-dlp "<master.m3u8 URL>"` from DevTools worked.

**Cause:** the script's first request, `GET kick.com/api/v1/video/{uuid}`, now returns `405` with the header `Allow: DELETE`, for real and made-up IDs alike: Kick no longer serves reads there. The old channel list `kick.com/api/v2/channels/{slug}/videos` still answers, but its `source` playlist field is now empty for every VOD, so the v2.6.2 fix in [Kick VOD "Requested resource not found": yt-dlp now needs UUIDv7](#kick-vod-requested-resource-not-found-yt-dlp-now-needs-uuidv7) had nothing to pass yt-dlp. The retry loop only stopped early on `404`, so a permanent `405` took four retries (about 15 s) to surface. Endpoints that still work, checked with a public channel: `GET web.kick.com/api/v1/channels/{channel_id}/videos` (keyed by the new-style IDs in browser URLs, with `title`, `start_time`, `duration` in seconds, `channel.id`, `is_live`; it listed about 30 days of VODs, matching each entry's `original_expires_at`), yt-dlp's `kick:vod` extractor on a new-style page URL, and the unchanged chat history API. `web.kick.com/api/v1/videos/{id}` (the thumbnail path without `/thumbnail`) is not a details endpoint: `404`.

**Fix (v2.7.1):** `kick_vod_downloader.py` looks up the channel ID (`kick.com/api/v2/channels/{slug}`), then finds the VOD in the newer list by its new-style ID. An old-style ID is first looked up in the old list for its start time, then matched in the newer list within 5 s. The video is downloaded with yt-dlp from `kick.com/<channel>/videos/<new-style ID>`. A VOD still marked `is_live` stops with a message to use `main.py` with the channel URL. `fetch_with_retry()` now raises at once on `405`, as it does on `404`.

### In plain English

Before downloading a Kick video, the downloader asks Kick for the video's details: when the stream started, how long it ran and which channel it belongs to. The chat download needs those details. Kick closed the counter that used to answer that question. A "405" is Kick saying "this counter exists, but it doesn't take this kind of request any more". Because the downloader didn't know that this answer is final, it asked four more times before giving up.

The fix asks a different counter: the channel's list of recent videos, which has the same details. That list also uses the same video number as the address in your browser, so the browser address can be passed straight in again. The video itself is fetched by yt-dlp, which already knows Kick's current system. And a "405" now stops the downloader at once.

## Local Git folder was 749 MB: a staged video that was never committed

- *Thu, Dec 3, 2026*
- **Session:** [chat-summary_2026-12-03.md](claude_summaries/chat-summary_2026-12-03.md)

**Problem:** the tracked files in this repo add up to about 1 MB, but the hidden `.git` folder on this Mac was 749 MB. It was noticed while measuring how much a new clone downloads.

**Cause:** one MP4 video was stored inside `.git`, in a pack file several months old. No commit, branch or stash referred to it. The likely story is that a downloaded video was staged with `git add` and then unstaged without being committed. Why the copy stays behind is explained in [Staged files, unreferenced objects and `git gc`](programming_reference.md#staged-files-unreferenced-objects-and-git-gc).

The video was never pushed, so GitHub and anyone cloning the repo were not affected. A fresh clone's `.git` folder is about 400 KB.

**How it was found:**

```zsh
du -sh .git                      # 749M
git count-objects -vH            # size-pack: 747.59 MiB
ls -lh .git/objects/pack/        # one 747M pack next to a 410K one
git verify-pack -v .git/objects/pack/<pack name>.idx   # one blob, 808 million bytes
git fsck --unreachable           # lists that blob as unreachable
git cat-file blob <object ID> | head -c 32 | xxd       # starts with "ftypisom": an MP4 file
```

**The three sizes, which looked contradictory at first:**

| Number | What it measures |
| --- | --- |
| 771 MB | The video itself, as a normal file |
| 747 MB | The same video as stored in `.git`. Git compresses what it stores, and video barely compresses (about 3% here) |
| 749 MB | The whole `.git` folder: the stored video plus about 2 MB for everything else |

All three are in the units `du` and `ls -lh` print, where 1 MB means 1,048,576 bytes. In units of exactly one million bytes the video is 808 MB, which is the figure `git verify-pack` gives.

**Fix:**

```zsh
# 1. Save the video out of Git first (the target folder is gitignored)
git cat-file blob <object ID> > videos/<name>.mp4
git hash-object --no-filters videos/<name>.mp4    # prints the same object ID: the copy is exact

# 2. Drop the one old stash (see the note on the stash)
git stash drop

# 3. Remove every object nothing refers to. This cannot be undone.
git gc --prune=now
```

**Result:** `.git` went from 749 MB to 744 KB. `git fsck --unreachable` lists nothing, and the commit count (138) and working files are unchanged.

**The stash:** there was one old stash holding a single added line for a file in a folder that no longer exists. It was dropped. The commands for looking inside a stash before dropping it are in [Git stash](programming_reference.md#git-stash).

**Side note:** the `git fsck` run after the clean-up printed `error: refs/.DS_Store: badRefName` and exited with an error status. Finder left three `.DS_Store` files inside `.git` (one of them in `.git/refs/`), and Git complains that the one in `refs/` isn't a valid branch name. The repo's data is sound. What the check does, why this error appears and how to clear it are in [Staged files, unreferenced objects and `git gc`](programming_reference.md#staged-files-unreferenced-objects-and-git-gc). The three files were then deleted with `find .git -name '.DS_Store' -delete`, and `git fsck` printed nothing and exited with status 0. The error status was missed on the first run because the output had been piped through `tail`; see [A pipeline's exit status is the last command's](programming_reference.md#a-pipelines-exit-status-is-the-last-commands).

### In plain English

Git keeps its own private storeroom (the `.git` folder) with a copy of every file you have ever handed it. Handing a file over happens at `git add`, before you commit. A large video was handed over once by mistake and then taken back off the list, but the storeroom copy stayed on the shelf. Nothing pointed to it, so nobody saw it, and it took up 749 MB.

The fix was to carry the video out of the storeroom to a normal folder, check the copy was exact, and then ask Git to throw away everything on its shelves that nothing points to.

## rename_outputs.py: undo log crash and a stale log message, found in testing

- *Wed, Dec 2, 2026*
- **Session:** [chat-summary_2026-12-02.md](claude_summaries/chat-summary_2026-12-02.md)

**Background:** `youtube-study/organize/rename_outputs.py --apply` renames download folders and writes an undo log named `rename_log_<YYYYMMDD>_<HHMMSS>.csv`. The log is what `--undo` reads to put the old names back. Both defects were found by the test run on a made-up folder tree, before the tool was used on real folders, and both had the same root cause.

**Root cause:** the code assumed that a file name with a time stamp down to the second is unique. It is not when two runs start within the same second. That is unlikely when typing commands by hand, and easy when a script or a test runs the tool several times in a row, which is how it showed up.

**Defect 1, the crash.** A second `--apply` run in the same second ended with a traceback:

```txt
FileExistsError: [Errno 17] File exists: '<folder>/rename_log_20261202_061837.csv'
```

The log is opened in mode `"x"` ("create, and fail if the file exists"). That mode was chosen on purpose, so a run can never overwrite an earlier undo log. So the crash was the safe way to fail: with mode `"w"` the second run would have replaced the first run's log without an error, and the first run could no longer be undone. The crash also came before any folder was renamed, because the log is opened first.

**Defect 2, the stale message.** A run with nothing left to rename does not create a log. It still printed `Undo log: <path>` and a `To reverse:` line naming a log, as if it had written one. The message was decided by this test:

```python
if log_path.exists():
    print(f"Undo log: {log_path}")
```

That asks "is there a file with this name?", when the question was "did this run write a log?". The two differ when an earlier run in the same second already made a file with that name. The run then pointed at the earlier run's log. Nothing was lost, but the output was untrue, and a user who followed the `To reverse:` line would have undone a different run from the one they had just watched.

**Fix:** a small helper, `_unused()`, takes the wanted file name and returns it if it is free, or adds `-2`, `-3` and so on until the name is free. It is used for the undo log and for the default preview CSV, which had the same weakness (it would have overwritten a preview written in the same second).

- Defect 1: the second run now writes `rename_log_<date>_<time>-2.csv`. Mode `"x"` stays as a second safeguard.
- Defect 2: the log name is now always one that does not exist when the run starts. If the run renames nothing, no file is created, the `exists()` test is false, and the run prints `Nothing to rename.` So `exists()` now does mean "this run wrote it".

**Checked after the fix:** three `--apply` runs one after another in the same second gave one log, then `Nothing to rename.`, then a second log ending `-2`. Undoing both logs restored the original folder listing.

**Related, for undo:** when several runs have been applied, undo the newest log first. A later run can rename a folder that an earlier run had already renamed, and the logs only reverse cleanly in that order.

**Two other things from the same session** are written up in the reference file, because they apply beyond this script:

- [`os.rename` replaces an empty folder without an error](programming_reference.md#osrename-replaces-an-empty-folder-without-an-error): why the script checks the target before every rename.
- [A command stored in a variable: zsh doesn't split it into words](programming_reference.md#a-command-stored-in-a-variable-zsh-doesnt-split-it-into-words): why the first test command never ran.

### In plain English

Each time the tool renames folders, it writes a receipt listing every old and new name, so the changes can be reversed. The receipts are named after the time they were written, down to the second.

The mistake was assuming no two receipts could have the same name. If the tool ran twice within one second, the second run wanted a name that was already taken.

- **First problem:** the tool was told never to write over an existing receipt, so the second run stopped with an error. Stopping was better than the alternative, which was to wipe out the first receipt and lose the way back.
- **Second problem:** a run with nothing to do writes no receipt. It still said "here is your receipt", because it looked in the drawer, saw a receipt with the right time on it, and assumed that was its own. It was the previous run's.

It is like a deli counter whose ticket machine prints the time instead of a number. Two customers arriving in the same second get the same ticket. The fix is what a careful clerk would do: if that ticket is already out, write "-2" on the new one.

## YouTube "No video formats found" with cookies: outdated yt-dlp in the venv

- *Tue, Dec 1, 2026*
- **Session:** [chat-summary_2026-12-01.md](claude_summaries/chat-summary_2026-12-01.md)

**Problem:** `python livechat.py --cookies "<video URL>"` opened the yt-dlp terminal, which failed with `ERROR: [youtube] <video ID>: No video formats found!; please report this issue…`. The stream was age-restricted, so without cookies it failed differently, with `Sign in to confirm your age`.

**Cause:** the venv had yt-dlp 2026.10.26, one release behind 2026.11.23. A verbose dry run (`yt-dlp -v --simulate --cookies-from-browser firefox --live-from-start -- "<video ID>"`) showed everything before the format step working: the Firefox cookies were valid and bgutil returned a PO token. Then the JS challenge solver crashed on YouTube's current player:

```txt
WARNING: [youtube] [jsc] Error solving n challenge request using "deno" provider: … TypeError: a.addOnDisposeCallback is not a function
WARNING: [youtube] <video ID>: n challenge solving failed: Some formats may be missing.
```

Every format URL needs its `n` value solved, so a failed solve leaves no formats at all. The final error does not mention the solver. The warning lines before it do.

Two things that did not help:

- `yt-dlp -U` does not update a pip-installed yt-dlp, so it can't confirm that the venv is current. `pip index versions yt-dlp` shows the installed and the latest version.
- `--remote-components ejs:github` changed nothing. yt-dlp kept the solver from the installed `yt-dlp-ejs` package (0.8.0, which is also the newest on PyPI). The fix was in yt-dlp itself: 2026.11.23 picks a different variant of the player script (`Forcing "tv" player JS variant`, where 2026.10.26 used `main`), and the same solver handles that one.

**Fix:** `pip install -U "yt-dlp[default,curl-cffi]"` in the repo venv (2026.10.26 → 2026.11.23). The same dry run then ended with `Downloading 1 format(s): 398+140`. Tested first in a throwaway venv, so the repo venv was only changed once the new version was known to work. No code change was needed, and `livechat.py --cookies` builds the right command.

**Next time:** for any yt-dlp failure that ends in `No video formats found` or `Requested format is not available`, run the command with `-v --simulate` and read the `WARNING` lines. Then check the version with `pip index versions yt-dlp` before looking at cookies or PO tokens.

Before reproducing any failure, search `youtube-downloader-app/CHANGELOG.md` and this file for the exact error text: it may already be fixed. Added 2026-12-12, after an old `Requested format is not available` report on a comments-only download turned out to match the 2.6.3 CHANGELOG entry. Reproducing it would have taken about an hour, because the error came only after every comment had been fetched; the search took seconds. When a rerun is still needed to confirm a fix, make it a short one (for comments, see the app README → "Limiting comments").

### In plain English

YouTube hands out video links with a small puzzle attached, and the downloader has to solve the puzzle before a link works. YouTube changes the puzzle every so often. The downloader installed here was a month old and could not solve the newest one, so it ended up with no usable links and reported that it found no video.

It is like a locksmith whose key-cutting guide is one edition out of date. The customer is at the right door with the right ID (the login cookies were fine), but the guide has no entry for the new lock. Getting the current edition fixed it.

The misleading part was the advice in the error message. It says to confirm the version with `yt-dlp -U`, but that command only updates copies installed a different way. For this project the update command is `pip install -U "yt-dlp[default,curl-cffi]"`.

One more habit from a later case: when a machine breaks, read the repair log before taking it apart. The CHANGELOG and this file are that log. A search for the error's exact words can show in seconds that the fault was already fixed, where recreating it could take an hour.

## livechat.py: video ID could run shell commands in the new terminal

- *Mon, Nov 30, 2026*
- **Session:** [chat-summary_2026-11-30.md](claude_summaries/chat-summary_2026-11-30.md)

**Problem:** found while reviewing the root `CLAUDE.md` "Security Practices" against the code; nothing had gone wrong in use. `ytdownload/livechat.py` asks for a YouTube URL or video ID and, if you choose to download the video too, opens a new terminal window that runs `yt-dlp --live-from-start -- <video ID>`. Text typed or pasted at that prompt could run extra commands in the new terminal. For example, `x; some-command` would run `yt-dlp … -- x` and then `some-command`.

**Cause (two things together):**

1. `extract_video_id()` only extracts an ID when the input contains `youtube.com` or `youtu.be`. Any other input is returned unchanged, on the assumption that it is already an ID.
2. `open_terminal_with_ytdlp()` puts that value into a command *string*, and a shell in the new window runs the string: AppleScript `do script "…"` on macOS, `bash -c "…"` on Linux, `cmd /k …` with `shell=True` on Windows. A shell treats `;`, `&&`, `$(…)` and backticks as instructions, wherever they appear in the string.

The existing safeguards didn't cover this. `subprocess.Popen` was given a list (as the security rules ask), but one item of that list was the whole command line, so the shell still interpreted everything in it. The `--` before the ID stops yt-dlp from reading the ID as an option. It means nothing to the shell, which splits the line into commands before yt-dlp ever starts.

**Fix (livechat 3.3.1):** `open_terminal_with_ytdlp()` now checks the ID against `VIDEO_ID_RE = re.compile(r'[0-9A-Za-z_-]{11}')` with `fullmatch` before building any command. If the ID doesn't match, it logs an error, opens no terminal and returns `False`. `main()` then prints that the video download was skipped, and chat capture carries on. Notes on the choices:

- `fullmatch`, not `match` with `$`: in Python, `$` also matches just before a trailing newline, so `"<11-char ID>\n"` would have passed.
- The check is inside `open_terminal_with_ytdlp()`, next to the shell string it protects, so any future caller is covered. `extract_video_id()` is unchanged, because the YouTube API call simply fails on a bad ID without running anything.
- The Windows branch keeps `shell=True`, because `start` is a `cmd` builtin. The check runs before it.
- Escaping the value (e.g. `shlex.quote`) was rejected. Three different shells are involved (AppleScript plus zsh, bash, `cmd`), each with its own quoting rules, and a video ID has a fixed, known shape, so an allow-list is simpler and safer.

Tested the pattern on a valid ID, a too-short ID, an ID followed by `; echo hi`, an ID with a trailing newline, a `$(…)` string, a URL-like string and an empty string: only the valid ID passed. The terminal launch itself was not run (it needs a live stream), and the Windows and Linux branches can't be tested on a Mac.

**If YouTube ever changes its video ID format:** the 11-character format has been stable since YouTube launched, but YouTube has never promised to keep it. A new format would make the check fail safely: every video download would be skipped with the message `Skipping the video download: the input is not an 11-character YouTube video ID.`, chat capture would still run, and no command would be executed. The check adds no new assumption, because the same `[0-9A-Za-z_-]{11}` pattern is already used by `extract_video_id()` in `livechat.py` and `captions.py`, and by yt-dlp's own YouTube extractor (`yt_dlp/extractor/youtube/_video.py`). To fix it:

1. Update yt-dlp first (`pip install -U yt-dlp`). It has to learn the new format before any download can work, and its new pattern shows what a valid ID now looks like.
2. Change `VIDEO_ID_RE` in `livechat.py` to match the new format. Keep it a strict allow-list with `fullmatch`: a fixed set of safe characters and a fixed length or range (e.g. `{11,16}`). Never allow spaces or shell characters such as `;`, `&`, `|`, `$`, backticks or quotes.
3. Change the three `{11}` patterns in `extract_video_id()` the same way, in both `livechat.py` and `captions.py`, so IDs are still pulled out of URLs.
4. Update the skip message in `main()` if the length changed, and add a `CHANGELOG_livechat.md` entry.

**Also cleaned up:** three Pylance "is not accessed" hints in the same file, with no change in behavior. Two event handlers (`_handle_new_sponsor`, `_handle_message_deleted`) return a fixed message and ignore their `item` argument, but must still accept it because every handler is called as `handler(item)`. Renaming the parameter `_item` did not clear the hint; only the bare `_` did. An unused `error_content` variable was removed from `_handle_http_error()`.

**References:** root `CLAUDE.md` → "Security Practices" ("Subprocess calls" now covers shell command strings); [programming_reference.md → Argument injection](programming_reference.md#argument-injection----before-the-url) for the related `--` rule.

### In plain English

The live chat tool can open a second window and type a download command into it for you. It built that command by taking whatever you entered as the "video ID" and writing it at the end of the line.

Imagine handing a note to an assistant who does exactly what the note says. You write "fetch video" and leave a blank for the video's code. If someone fills the blank with "ABC, and then empty the filing cabinet", the assistant does both, because to them it's all one set of instructions. Nobody was attacking the tool here. The risk was pasting the wrong thing from the clipboard and having it run as a command.

The fix checks the blank before the note is handed over. A real YouTube video code has so far always been exactly 11 characters, made only of letters, digits, dashes and underscores. Anything else is refused: no window opens, the tool says it skipped the download, and the chat capture keeps going. If YouTube ever changes the shape of its codes, the tool will refuse the new ones until the check is updated, which is the safe way to be wrong. The steps for that update are in this entry's "If YouTube ever changes its video ID format" paragraph.

## YouTube "generator raised StopIteration" and "Requested format is not available"

- *Sun, Nov 15, 2026*
- **Session:** [chat-summary_2026-11-15.md](claude_summaries/chat-summary_2026-11-15.md)

**Problem:** `python main.py "<youtube URL>"` left an empty `outputN/` folder. The video pass printed `[info] Testing format 399` and then `ERROR: generator raised StopIteration`. The metadata pass then failed with `ERROR: [youtube] <video ID>: Requested format is not available`, so no subtitles, live chat, description or `.info.json` were written either.

**Cause (two separate bugs, yt-dlp 2026.10.26):**

1. *Video pass.* The video was **post-live** (a stream that recently ended and isn't processed yet). For post-live formats yt-dlp builds each fragment list lazily from one HEAD request (`X-Head-Seqnum` header, `_live_adaptive_fragments` in `extractor/youtube/_video.py`). For the top video format (399) that request failed, so the format was listed with **zero fragments** but still ranked best. `downloader.py` set `check_formats: 'selected'` (added in v2.4.2), so yt-dlp test-downloaded it. The DASH test path does `next(iter(fragments))` (`downloader/dash.py`), which raises `StopIteration` on an empty list. That runs inside a generator (`YoutubeDL._check_formats`) that only catches `DownloadError`/`OSError`/`ValueError`/network errors. Python ([PEP 479](https://peps.python.org/pep-0479/)) turns a `StopIteration` leaving a generator into `RuntimeError: generator raised StopIteration`, so format selection aborts instead of falling back. With `check_formats` removed, the same format failed later as `ERROR: The downloaded file is empty` (`[dashsegments] Total fragments: 0`), and only the `.m4a` audio was saved.
2. *Metadata pass (and `--transcript-only` / `--metadata-only` / `--comments-only`).* These `skip_download` passes set `format: 'best'`. In yt-dlp `best` means a single file with both video and audio. YouTube's current default clients (`tv_samsung`, `visionos`) offer only separate video and audio streams, so nothing matches. yt-dlp selects formats even when it won't download them, and raises before writing subtitles or metadata.

**Fix (v2.6.3):** removed `check_formats: 'selected'` from the video pass. Its own comment said it couldn't detect YouTube's per-URL data cap anyway, and since 2026.08.19 that cap no longer applies. The video pass's `format` is now a callable selector from `_skip_empty_formats('bv*+ba/best')` in `downloader.py` (yt-dlp accepts a function as `format`). It runs the normal selector. If a chosen format, or a part of a video+audio merge (`requested_formats`), has an empty fragment list, it drops that format ID, prints `Skipping format(s) …` and reruns, so the next-best working video downloads. Only the chosen formats' fragments are checked, so ordinary videos (no `fragments` key) cost nothing extra. Verified by simulation (emptying the picked video format's fragments made the selector move to the next one), then on the original post-live video, which downloaded as a merged video. All `skip_download` passes now share a `meta_base` dict with no `format` and with `ignore_no_formats_error: True`. If nothing matches, yt-dlp warns and carries on (the same approach as `--ignore-no-formats-error` in `main.py`'s SABR comments-only path).

### In plain English

The downloader runs twice per video: once to get the video, once to get the extras (subtitles, chat, description). Both runs broke.

The first run broke because of a livestream that had only just ended. YouTube's menu still listed the 1080p version, but that version was an empty box with no pieces in it yet. yt-dlp always grabs the top item on the menu. First its "taste test" choked on the empty box and crashed. With the taste test off, it downloaded the empty box and gave up, keeping only the sound. Now the downloader looks inside whichever box yt-dlp picks. If it's empty, it crosses that item off the menu and asks again, so you get the best version that actually has something in it, such as 720p.

The second run asked for "the best single file with picture and sound together". It didn't even want to download that file, only the extras. YouTube stopped offering combined files and now sends picture and sound separately, so yt-dlp answered "no such file" and gave up before saving the extras. It was like a shop refusing to give you a receipt because the item you weren't buying is out of stock. Now the extras run doesn't ask for a file at all, and is told to carry on if none matches.

## Kick VOD "Requested resource not found": yt-dlp now needs UUIDv7

- *Tue, Oct 27, 2026*
- **Session:** [chat-summary_2026-10-27.md](claude_summaries/chat-summary_2026-10-27.md)

**Problem:** `kick_vod_downloader.py` fetched the VOD metadata fine, then the video step failed with `ERROR: [kick:vod] <video ID>: NOT_FOUND: Requested resource not found`. The `kick.com/<channel>/videos/<legacy UUID>` URL the script used didn't open in a browser either.

**Cause:** yt-dlp 2026.10.26 rewrote its Kick VOD extractor. Instead of `kick.com/api/v1/video/{uuid}`, it now calls `POST web.kick.com/api/v1/stream/{id}/playback`, which only knows new-style UUIDv7 IDs. Since v2.4.1 the downloader had always given yt-dlp a legacy-UUID URL (see [Kick VOD 404: new UUIDv7 video URLs](#kick-vod-404-new-uuidv7-video-urls)). That was required then and is rejected now. Kick's frontend no longer routes legacy IDs, which is why the browser showed nothing. Diagnosis: `api/v1/video/{legacy uuid}` → 200, the metadata's `source` `master.m3u8` and its variant playlists → 200, `yt-dlp -F <kick URL>` → `NOT_FOUND`.

**Fix (v2.6.2):** pass yt-dlp the `source` HLS playlist from the metadata the script already fetches. yt-dlp's generic HLS downloader handles it with no Kick API call, so the ID style no longer matters. Fallbacks: if `source` is missing, use the original URL when it's UUIDv7 (yt-dlp's extractor then does login/subscription checks); otherwise raise a clear `ClickException` before running yt-dlp. The echoed source has its query string stripped in case Kick ever signs these URLs. Verified on a ~15.7 h legacy-UUID VOD: 1080p60 selected, 5649 fragments, ~15 MiB/s.

### In plain English

Every Kick video has two ID numbers, an old style and a new style. Our downloader asks Kick for the video's details using the old number, because that is the only one Kick's details service understands. Then it gave the old number to yt-dlp, the tool that actually downloads the video. Until this week yt-dlp also spoke "old number". The newest yt-dlp switched to a different Kick service that only understands new numbers, so it answered "not found" even though the video was right there.

Think of it as asking a librarian for a book by an old catalogue number after the library re-labelled its shelves. The fix skips the librarian entirely. The details Kick already sent us include the video's exact shelf location, its playlist link, so we hand yt-dlp that link and it fetches the video directly. Old number or new, it works.

## Pylance errors in main.py: wrong interpreter

- *Sat, Oct 3, 2026*
- **Session:** [chat-summary_2026-10-03.md](claude_summaries/chat-summary_2026-10-03.md)

**Problem:** VS Code's Problems panel showed four Pylance errors in `youtube-downloader-app/src/main.py`, even though `python src/main.py --help` ran fine from the venv:

- `Import "click" could not be resolved`
- `No parameter named "standalone_mode"` on `kick_vod_main(args, standalone_mode=False)`
- `Arguments missing for parameters "video_only", "chat_only", "chat_delay"` on the same call
- `Arguments missing for parameters "url", "cookies", ...` on the bare `main()` call at the bottom of the file

**Cause:** VS Code's selected Python interpreter was not the repo's shared `venv/` (where `click` is installed). Only the first error is real; the other three follow from it. `@click.command()` replaces the decorated function with a `click.Command` object, whose `__call__` reads arguments from `sys.argv` and accepts `main()`-style keywords like `standalone_mode`. When Pylance can't resolve `click`, the decorators become `Unknown`, so Pylance falls back to the undecorated function signature. It then reports every click-supplied parameter as a missing argument and `standalone_mode` as an unknown keyword. The workspace's `"reportGeneralTypeIssues": "none"` override doesn't hide these, because missing imports and call-argument errors are reported by separate rules (`reportMissingImports`, `reportCallIssue`).

**Fix:** Pointed VS Code at the repo venv in the workspace's (gitignored) `.vscode/settings.json`:

```json
"python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
```

All four diagnostics cleared and no code changes were needed. Note that `defaultInterpreterPath` only applies until an interpreter is picked manually. If the errors come back, run **Python: Select Interpreter** and choose `./venv/bin/python`.

### In plain English

VS Code has a built-in proofreader (Pylance) that reads the code and flags mistakes. To check the code properly, it needs to look at the same toolbox of installed add-ons that the program uses when it runs. VS Code was pointing the proofreader at a different toolbox, one without `click`, the add-on that turns `main.py` into a command-line tool.

Without `click` to look at, the proofreader couldn't understand the code that says "fill in these values from what the user typed on the command line." So it saw `main()` called with nothing in the brackets and complained that 11 values were missing. In reality `click` fills those in when the program runs. One missing add-on produced four complaints, but the code itself was fine all along: it ran correctly the whole time.

The fix was a one-line setting telling VS Code to use the project's own toolbox (`venv`), and all four complaints disappeared.

## YouTube 403 Forbidden: missing PO token provider

- *Tue, Aug 18, 2026*
- **Session:** [chat-summary_2026-08-18.md](claude_summaries/chat-summary_2026-08-18.md)

**Problem:** `python main.py "https://www.youtube.com/watch?v=..."` failed with `ERROR: unable to download video data: HTTP Error 403: Forbidden`, with or without `--cookies`. Format listing (`yt-dlp -F`) still worked — only fetching the actual media bytes 403'd.

**Cause:** YouTube now requires a GVS PO token to serve media URLs. yt-dlp was already at the latest version (2026.7.4) and the JS challenge side was fine (deno found), but `yt-dlp -v` showed `PO Token Providers: none`. Cookies don't help — the PO token is separate from login. Forcing `--extractor-args "youtube:player_client=android"` downloads video but loses automatic captions, so it's not a usable workaround for this app.

**Fix (v2.4.2):** Installed the [bgutil-ytdlp-pot-provider](https://github.com/Brainicism/bgutil-ytdlp-pot-provider) plugin (the yt-dlp wiki's recommended provider) in script mode: `pip install bgutil-ytdlp-pot-provider` (added to both requirements files), plus a one-time clone + build of its generation script at the default location `~/bgutil-ytdlp-pot-provider` (`cd server && npm ci && npx tsc`, Node ≥ 20). yt-dlp auto-detects both, so no code changes were needed. Verified: `yt-dlp -v` now lists `bgutil:script-node` / `bgutil:script-deno` providers and the previously failing video downloads.

**Note:** each run prints a harmless `WARNING: [youtube] [pot:bgutil:http] Error reaching GET http://127.0.0.1:4416/ping` — the plugin probes for its optional server mode first, then falls back to the script. Ignore it (the app itself sets `no_warnings`, so it only appears in direct CLI runs).

**Second cause (v2.4.2, same day):** with the PO token in place, small test fetches (`--test`, 10 KB) always succeeded but *full* downloads still 403'd. Isolated to a per-URL data cap: a 64 KB-chunked download died after ~400 KB; 1 MB chunks and unchunked requests were rejected immediately. Root of it: for this connection (a commercial VPN exit), YouTube forces the SABR-only streaming experiment on the web clients ([yt-dlp #12482](https://github.com/yt-dlp/yt-dlp/issues/12482)), removing their normal https URLs — the only https formats left come from the `android_vr` client, which the bgutil provider cannot make PO tokens for, and YouTube caps those tokenless URLs at a few hundred KB. Confirmed it is not chat traffic, not elapsed time (URLs survive a 90 s wait), not the cached visitor ID (`--rm-cache-dir` changed nothing), and not exit-specific (two different VPN exits behaved identically). HLS fallback is unavailable (manifests not offered; `ios` HLS needs an unsupported PO token variant). `downloader.py` mitigations: default mode split into two passes (video first, immediately after URL extraction; metadata + live chat second) plus `check_formats: 'selected'`. Full downloads on a VPN IP additionally need one of: a non-flagged IP (VPN off / split tunnel), fresh logged-in cookies (`--cookies`, account risk on VPN IPs), or yt-dlp's SABR support once [PR #13515](https://github.com/yt-dlp/yt-dlp/pull/13515) merges (see [TODO: check back after 2026-09](#todo-check-back-after-2026-09) below). Note: `--cookies` reads live Firefox cookies, and yt-dlp warns `The provided YouTube account cookies are no longer valid` if the browser session has expired or rotated — the flag only helps while actually logged in to YouTube in Firefox.

**Resolution (v2.5.0, same day) — SABR via `--sabr`:** installed the PR #13515 dev build of yt-dlp into a separate gitignored `venv-sabr` and added a `--sabr` flag to `main.py` that routes the video download through it as a subprocess. SABR is not subject to the per-URL cap. Two lessons from getting it working:

1. **SABR video streams re-validate the PO token mid-stream** and reject bgutil's synthetic tokens at a deterministic ~5 MB (`This stream requires a GVS PO Token to continue and the one provided is invalid`); a full 70 MB *audio* stream passed, so the re-check is video-specific. Fix: use [yt-dlp-getpot-wpc](https://github.com/coletdjnz/yt-dlp-getpot-wpc) in `venv-sabr` instead — it mints browser-attested tokens by driving a logged-out, throwaway Chrome instance (nodriver; fresh temp profile, cookies cleared, loads only youtube.com, window minimized). bgutil must be *uninstalled* from `venv-sabr`: when both are present, bgutil outranks wpc and video downloads keep failing.
2. **`nodriver` 0.50.3 packaging bug:** ships a Latin-1 `±` byte in `cdp/network.py` (`#: JSON (±Inf).`), so importing the wpc plugin dies with `SyntaxError: Non-UTF-8 code starting with '\xb1'`. One-time fix: re-encode the file latin-1 → UTF-8 (snippet in the app README's "SABR downloads" section). Upstream bug: [nodriver#35](https://github.com/ultrafunkamsterdam/nodriver/issues/35) (open since 2026-03-31, no maintainer response; reported on Linux/Py3.14 — reproduced here on macOS, so it's the wheel, not the platform).

**Security review of `yt-dlp-getpot-wpc`** (done before installing, by downloading the wheel — v1.1.2 — and reading the source, `yt_dlp_plugins/extractor/getpot_wpc.py`):

- **What it runs:** an automated Chrome instance (via the `nodriver` library) plus Google's own BotGuard attestation JavaScript — the same code every visitor to youtube.com executes. The window is launched visible but immediately minimized (BotGuard detects headless browsers); don't close it mid-download.
- **Profile isolation (verified in source):** no `user_data_dir` is passed to nodriver, so Chrome starts with a fresh temporary profile — the real Chrome profile is never touched. The plugin then explicitly calls `browser.cookies.clear()` before loading anything, and loads exactly one page (`youtube.com`). Result: a guaranteed logged-out guest session; tokens are visitor-bound, never account-bound, and no personal cookies or logins are involved.
- **Exposure to Google:** a clean automated-browser fingerprint from the current IP — equivalent to opening a fresh private-mode window on youtube.com. Not the user's browsing identity or account.
- **Local attack surface:** an unprivileged Chromium process under the user account with Chromium's own sandbox — the same risk class as the Playwright automation this repo already uses for the Kick live fallback.
- **Supply chain:** open source, maintained by a yt-dlp core maintainer (coletdjnz) — the same trust tier as `bgutil-ytdlp-pot-provider`, which the yt-dlp wiki recommends alongside it. Installed only in the isolated `venv-sabr`, not the main venv.
- **Why a browser at all:** PO tokens come from BotGuard, which probes its environment to attest "real browser". bgutil coaxes tokens out of BotGuard in a bare Deno runtime (synthetic, "cold start" tokens) — good enough for the initial check, rejected by the mid-stream re-check on video. wpc lets the attestation run where it expects to run, so the token is genuine.

Also ruled out along the way: `android_vr`'s supposedly token-exempt format 18 ([yt-dlp #17348](https://github.com/yt-dlp/yt-dlp/issues/17348), the 2026-08-02 change that started all of this) still 403s from this IP, and `--http-chunk-size` cannot dodge the cap (64 KB chunks died cumulatively at ~400 KB). Verified end-to-end: `python main.py --sabr <url>` downloads the full video + chat + metadata on the VPN.

**Reference:** [yt-dlp PO-Token-Guide](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide)

### TODO: check back after 2026-09

**Path to retiring `--sabr` (2026-08-27):** The `--sabr`/`venv-sabr` split, the wpc PO token provider, and the [process-group cleanup added in v2.5.2](claude_summaries/chat-summary_2026-08-27.md) for orphaned Chrome instances it can leave behind all exist only because SABR support isn't in stable yt-dlp yet. Once PR #13515 merges, re-test: `pip install -U yt-dlp` in the main venv, run a normal (non-`--sabr`) download against the same VPN-exit IP that currently 403s, and if the full video downloads via SABR formats without the separate build, retire `venv-sabr`, `_sabr_ytdlp_path()`, the `--sabr` flag, and its README/CLAUDE.md setup docs. Still open even after the merge: whether stable yt-dlp's SABR handling still needs a browser-attested token provider like wpc, since mid-stream re-validation rejecting bgutil's synthetic tokens was the whole reason wpc was added (see above) — or whether that gets a first-party fix too.

**Follow-up (2026-10-27) — the cap went away without SABR.** Checked back to answer "is `--sabr` still needed with yt-dlp 2026.08.19?" ([session](claude_summaries/chat-summary_2026-10-27.md)). PR #13515 is *still* unmerged (last activity 2026-10-25; the maintainer called it a large, lower-priority review on 2026-08-21, and now publishes a prebuilt [`sabr` pre-release](https://github.com/bashonly/yt-dlp/releases/tag/sabr) of the branch instead). But the premise behind `--sabr` is gone: the capped URLs came from `android_vr`, the only client still offering https formats in August, and YouTube killed that client entirely on 2026-08-17 ([yt-dlp #17456](https://github.com/yt-dlp/yt-dlp/issues/17456) — "ALL formats ... are 403'd"). yt-dlp 2026.08.19 removed it from the defaults and added the `visionos` client ([#17461](https://github.com/yt-dlp/yt-dlp/pull/17461), [#17184](https://github.com/yt-dlp/yt-dlp/pull/17184)); 2026.10.21 added `tv_samsung` as a default. `yt-dlp -v -F` with stable 2026.10.26 now shows the default clients as `tv_samsung`, `visionos`, `web`, with a full https DASH ladder (144p–2160p plus format 18) from `tv_samsung` and HLS from `visionos`; the SABR-only `web` client isn't even fetched. Re-tested on the same kind of commercial VPN exit that failed in August: a 229 MB 4K stream, the audio stream, the merge, subtitles, and a 300-comment paged fetch all completed through the normal `main.py` path — no 403, no `--sabr`. Conclusion: keep `--sabr` as a documented fallback (the cap was IP-reputation enforcement and could return against the new clients), but it is no longer the required path, and the retire-`venv-sabr` TODO moves to "check back after 2027-01". Note `venv-sabr` itself was stale at 2026.07.04 — a SABR build that predates the client changes; the README now says to re-run the install line to refresh it.

### In plain English

Think of downloading a YouTube video as picking up a package from a warehouse. Our downloader could still walk up to the front desk and get the list of available packages (that part worked fine), but when it went to the loading dock to actually pick one up, the guard turned it away — that's the "403 Forbidden" error.

Why? YouTube added a new kind of entry pass. To hand over the actual video file, its servers now want a special one-time ticket ("PO token") proving the request comes from something that behaves like a real YouTube player. Being logged in doesn't help — the ticket is a separate thing from your account, which is why using browser cookies made no difference. Our tools simply had nothing that could produce this ticket.

The fix was to install a small, community-trusted helper (recommended by the yt-dlp project itself) that generates these tickets automatically. It was set up once — installed alongside the other tools plus a small one-time build step in the home folder — and now every download quietly gets a valid ticket behind the scenes. Nothing about how you run the downloader changed, and no project code had to be modified.

One cosmetic side effect: downloads now print a warning about not reaching `127.0.0.1:4416`. That's just the helper first checking whether a faster "always-on" version of itself is running before falling back to its normal mode. It's expected and safe to ignore.

**Update, same day:** the ticket fixed part of the problem, but downloads still failed. It turned out YouTube treats connections coming from commercial VPN services with extra suspicion: it hides the download links that would accept our ticket, and the leftover links it does offer get cut off after the first few hundred kilobytes — enough to pass a quick check, never enough for a whole video. No download tool can talk its way past that; the connection itself has to look trustworthy. The practical options are downloading without the VPN (or excluding YouTube from it), or waiting for the downloader project to finish support for YouTube's new streaming protocol, which sidesteps the hidden-link problem.

**Final resolution:** we didn't wait — a pre-release version of the downloader already speaks that new streaming protocol, so it now lives in its own separate toolbox (`venv-sabr`) and is used only when you add `--sabr` to the download command. Two more wrinkles surfaced: partway into a video, YouTube demands the ticket be shown again, and this time it checks harder — our machine-made tickets failed the second inspection. The answer was a second helper that gets tickets the honest way: it briefly opens a real, logged-out, throwaway Chrome window (you'll see it appear minimized in the dock — don't close it), lets YouTube's own checks run in it, and passes the resulting genuine ticket along. Nothing about your personal browser, profile, or account is involved. With that in place, full videos download over the VPN again — just more slowly, because YouTube feeds this protocol at its own pace.

**Two months later (October 2026):** the VPN problem solved itself from the other direction. The only download links YouTube had still been offering to VPN connections came from one particular "player" identity, and that was the one being cut off after a few hundred kilobytes. YouTube shut that player down completely in mid-August, and the downloader project immediately switched to newer player identities that YouTube serves whole files to — VPN or not. So the ordinary download command works again on the VPN, and the separate `--sabr` toolbox is now a spare key kept in the drawer rather than the front door. The downloader's new-protocol support still hasn't been merged into its official release, so the toolbox stays separate for now.

Why would the helper ever run as a little local web server? Two reasons. First, the ticket-maker isn't written in the same programming language as the downloader, so the downloader can't just call it like one of its own functions — it has to hand the request to a separate program and wait for the answer. A tiny web server listening on your own machine (that's what the `127.0.0.1:4416` address is — your computer talking to itself, nothing on the internet) is a standard way for two programs in different languages to pass messages. Second, making each ticket involves starting up a mini JavaScript environment and running YouTube's own checking code, which takes a few seconds every time. An always-running server pays that startup cost once and then stays warm, so people who download constantly get their tickets faster. For occasional use like ours, that speed-up isn't worth keeping an extra program running in the background, so we use the simpler mode: the downloader just launches the ticket-maker fresh for each download and lets it exit when done.

## Kick VOD 404: new UUIDv7 video URLs

- *Sun, Aug 2, 2026*
- **Session:** [chat-summary_2026-08-02.md](claude_summaries/chat-summary_2026-08-02.md)

**Problem:** `kick_vod_downloader.py` failed with `Error: Request failed after 5 attempts: 404 Client Error: Not Found for url: https://kick.com/api/v1/video/{uuid}` — but the VOD played fine in a browser.

**Cause:** Kick's frontend switched to UUIDv7 video IDs in `/videos/` URLs (recognizable by the timestamp prefix, e.g. `019f...`). The `api/v1/video/{uuid}` endpoint — also what yt-dlp's Kick extractor calls — still only accepts the legacy UUIDv4 IDs, so both the metadata fetch and the yt-dlp download 404 on new-style URLs. The endpoint itself is fine: legacy UUIDs still return 200.

**Fix (v2.4.1):** A UUIDv7's first 48 bits encode its creation time in ms since epoch, which matches the VOD's livestream `start_time` to the second. On a 404, the downloader now fetches `GET kick.com/api/v2/channels/{slug}/videos` (public, no auth), matches the decoded timestamp against each entry's `start_time` (±5 s), and uses the matching entry's legacy `video.uuid` for both the metadata fetch and the yt-dlp URL. Also stopped retrying 404s in `fetch_with_retry` (permanent errors were retried 5× with backoff); other 4xx like transient Cloudflare 403s on the chat API still retry.

**Limitation:** the channel videos listing returns only the latest 30 VODs and ignores `cursor`/`page`/`offset`/`limit`, so a new-style URL for an older VOD fails with an explanatory error message.

## Claude Code custom skills: project vs user level

- *Sat, Apr 4, 2026*
- **Session:** [chat-summary_2026-04-04.md](claude_summaries/chat-summary_2026-04-04.md)

Custom skills are slash commands you define yourself. Each skill is a directory containing a `SKILL.md` file with YAML frontmatter and markdown instructions.

### Project vs user level

| Level | Path | Applies to |
| --- | --- | --- |
| User | `~/.claude/skills/<name>/SKILL.md` | All your projects |
| Project | `.claude/skills/<name>/SKILL.md` | This project only |

**Use user-level** for skills that apply everywhere — session summaries, personal workflows, general-purpose helpers.

**Use project-level** for skills tied to a specific repo — deploy scripts, project-specific conventions, team workflows (commit to version control so the whole team gets them).

### SKILL.md format

```yaml
---
name: skill-name
description: What it does and when Claude should use it
---

Instructions here...
```

All frontmatter fields are optional, but `description` is recommended — Claude uses it to decide when to invoke the skill automatically. Without `disable-model-invocation: true`, Claude can also trigger it on its own when relevant.

### Creating a skill (VS Code)

```zsh
mkdir -p ~/.claude/skills/my-skill
# create ~/.claude/skills/my-skill/SKILL.md with frontmatter + instructions
```

Quit and restart VS Code after creating a new skill — the VS Code extension does not pick up new skills via live reload.

### Documentation

Full reference: <https://code.claude.com/docs/en/slash-commands>

### Asking Claude to suggest skills for a project

```txt
Analyze this project and suggest custom skills that would be useful. Consider what tasks I do repeatedly, what conventions are specific to this repo, and what workflows could be automated.
```

Or to run the interactive setup flow (requires `CLAUDE_CODE_NEW_INIT=1` in environment):

```zsh
CLAUDE_CODE_NEW_INIT=1 claude
# then run /init
```

This walks through skills and hooks interactively before writing anything.

---

## Claude Code skills: simplify, loop, schedule, and more

- *Sat, Mar 28, 2026*
- **Session:** [chat-summary_2026-03-28.md](claude_summaries/chat-summary_2026-03-28.md)

Claude Code skills are slash commands that expand into full prompts for common tasks. Invoke them by typing `/skill-name` in the Claude Code chat input.

### `/simplify`

Reviews recently changed code for quality, redundancy, and efficiency, then fixes any issues found. Works on whatever was last edited. To target a specific file, just ask directly:

```txt
Simplify and clean up src/main.py
```

### `/update-config`

Configures Claude Code behavior via `settings.json` using plain English. Use it to set up automated hooks (actions that run before/after tool calls), set permissions, or define environment variables:

```txt
/update-config allow running ffmpeg commands without asking
/update-config whenever I finish editing a python file, remind me to test it manually
/update-config set PYTHONPATH=src
```

### `/loop`

Runs a prompt on a recurring interval. Useful for polling long-running processes or monitoring output:

```txt
/loop 5m check if any new output folders were created
```

Defaults to 10 minutes if no interval is given.

### `/schedule`

Creates a scheduled remote agent that runs on a cron schedule — for automating tasks that should repeat over time, not just for the current session.

### `/keybindings-help`

Customize keyboard shortcuts in `~/.claude/keybindings.json`. Use when you want to rebind keys, add chord shortcuts, or change the submit key.

### `/claude-api`

Scaffolds or assists with apps built using the Anthropic SDK or Claude Agent SDK. Triggered automatically when code imports `anthropic` or `@anthropic-ai/sdk`.

---

## kick_vod_downloader.py: FixupM3u8 failure and missing chat

- *Sat, Mar 28, 2026*

### Problem

`kick_vod_downloader.py` downloaded the video successfully (100%) but failed during post-processing:

```txt
[FixupM3u8] Fixing MPEG-TS in MP4 container of "VIDEO.mp4"
ERROR: Postprocessing: Conversion failed!
Error: yt-dlp failed (see output above).
```

Chat was also not downloaded.

### Cause

Two separate issues:

1. **FixupM3u8 failure** — FFmpeg was not installed. The `FixupM3u8` post-processor requires FFmpeg to remux the HLS MPEG-TS stream into a proper MP4 container after download.
2. **Chat not downloaded** — The script raises an exception when yt-dlp exits with a non-zero code ([kick_vod_downloader.py:254-255](../youtube-downloader-app/src/kick_vod_downloader.py#L254-L255)), exiting before it reaches the chat download step.

### Fix

Install FFmpeg:

```zsh
brew install ffmpeg
```

To get the chat without re-downloading the video, use `--chat-only`:

```zsh
python src/kick_vod_downloader.py --chat-only "KICK_VOD_URL"
```

To fix the already-downloaded video without re-downloading, remux directly with FFmpeg:

```zsh
ffmpeg -i "VIDEO.mp4" -c copy "VIDEO_fixed.mp4"
```

Note: yt-dlp does **not** automatically skip re-downloading after a post-processing failure — running it again will restart the download. Use the FFmpeg remux approach instead.

### What FFmpeg does during remux

The downloaded `.mp4` file is actually an MPEG-TS transport stream with the wrong extension — ffmpeg detects this automatically (`Input #0, mpegts`). With `-c copy` it reads the TS container and rewrites the streams into a proper MP4 container with no re-encoding and no quality loss.

The input has three streams; only two are mapped to the output:

| Stream | Codec | Details | Output |
| --- | --- | --- | --- |
| Video | H.264 High | 1920×1080, 60fps | Mapped (stream 0) |
| Audio | AAC LC | 48kHz stereo | Mapped (stream 1) |
| Data | timed_id3 | HLS metadata | Dropped |

Performance is fast — ~924× real-time on Apple Silicon. An 18h39m VOD remuxed in 1m12s. Muxing overhead is ~0.18%, so output file size is essentially identical to input.

### Disk space

Large VODs (65+ GiB) can fill the disk, causing errors like `ENOSPC: no space left on device` in unrelated tools. Check usage with:

```zsh
df -h
du -sh ~/* 2>/dev/null | sort -rh | head -20
```

To avoid filling the disk, download to an external drive by `cd`-ing there before running the script, or pass an explicit output path.

## ytdownload docs reorganization and changelog reconstruction

- *Mon, Mar 9, 2026*

Reorganized all documentation in `ytdownload/` and reconstructed a full version history for `livechat.py`.

### New tool: `csv_to_livechat.py`

Created to convert a `livechat.py` CSV export to yt-dlp `.live_chat.json` format for replay in [mpv-youtube-chat](https://github.com/BanchouBoo/mpv-youtube-chat). Key problem: `livechat.py` saves wall-clock Eastern Time timestamps; `.live_chat.json` requires millisecond offsets from stream start (`videoOffsetTimeMsec`).

Start time detection waterfall:

1. `--start` flag (Unix timestamp or date string)
2. `INFO.json` positional arg (`release_timestamp` field)
3. `--video` flag: reads `creation_time` via ffprobe, compares to first chat message, recommends which to use
4. Interactive prompt

Recommendation logic for `--video` mode:

- Gap 0–600s: video `creation_time` is likely the live download start → recommended
- First chat is earlier than video: stream was already live when downloaded → first chat recommended
- Gap > 600s: suspiciously large offset → first chat recommended as conservative estimate

### Changelog extraction

Extracted embedded changelogs from `README_livechat.md` and `README_livecaptions.md` into standalone files:

- `CHANGELOG_livechat.md`
- `CHANGELOG_captions.md` (renamed from `CHANGELOG_livecaptions.md` to match the `livecaptions.py` → `captions.py` rename)

### Changelog reconstruction for `livechat.py`

Rebuilt a full 19-version history from two sources:

- **git log**: `git log --follow --diff-filter=R` and `git show HASH:file | head` to identify which versions were committed and on what dates
- **`_notes/youtube/live-chat-fetch/`**: 14 archived files (v1–v13) with `ls -lT` for file modification timestamps

**Key finding**: The script was in the repository as far back as 2024-08-11 (commit `1523731`) as `youtubedl/youtube-live-chat-fetcher.py`, not 2025-01-21 as originally thought. It passed through multiple filenames before becoming `livechat.py`:

| Filename | First git commit |
| --- | --- |
| `youtubedl/youtube-live-chat-fetcher.py` | 2024-08-11 |
| `ytdownload/youtube-live-chat-fetcher.py` | 2024-08-24 |
| `ytdownload/youtube_live_chat_fetcher.py` | 2024-09-08 |
| `ytdownload/youtube_live_chat_fetcher14.py` | 2024-09-15 |
| `ytdownload/livechat.py` | 2025-01-21 |

### Proper SemVer renumbering

All 19 historic versions (originally numbered v1–v16) were renumbered using semantic versioning. Final range: 1.0.0–3.3.0. Each entry notes the historic version number.

Major version bumps:

- **2.0.0** (historic v2): breaking — auth method changed from OAuth to API key, requiring new `.env` config
- **3.0.0** (historic v15): `QuotaManager` introduces cross-session persistent state file (`.youtube_quota.json`), fundamentally changing the behavior model between runs

The rename to `livechat.py` was split into its own entry (2.12.0) as a minor version.

### Documentation files changed

| File | Action |
| --- | --- |
| `csv_to_livechat.py` | Created |
| `README_csv_to_livechat.md` | Created |
| `CHANGELOG_csv_to_livechat.md` | Created |
| `CHANGELOG_livechat.md` | Created (extracted from README, reconstructed) |
| `CHANGELOG_captions.md` | Renamed from `CHANGELOG_livecaptions.md` |
| `README_captions.md` | Renamed from `README_livecaptions.md`, updated references |
| `README_livechat.md` | Removed embedded changelog, added link |
| `README.md` | Added Related Documentation table linking all READMEs and CHANGELOGs |

### README.md clarifications and cleanup

- Clarified in the Core Tools table that `livechat.py` does not do transcription and that `captions.py` is run separately from `livechat.py` — these are independent parallel tools
- Converted all 8 tables in `README.md` from padded/aligned style to markdownlint compact style (`| --- |` separators, no column padding)

### Marking untested code

`csv_to_livechat.py` was written but never run. Best practice for untested code:

1. **In the source file** — add a comment in the header: `# NOTE: This script has not been tested. Use with caution.`
2. **In the changelog** — add an `[Unreleased]` section at the top (the [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) convention) with a note that the code is untested

When the code has been tested and works, remove the header comment, drop the `[Unreleased]` section, and commit.

### Debugging `captions.py`

Several bugs found while running live:

| Error | Cause | Fix |
| --- | --- | --- |
| "Requested format is not available" | `bestaudio` format not available for live streams | Change format selector to `bestaudio/best` |
| HuggingFace 401 "Repository Not Found" | Model names in `model_map` missing `-mlx` suffix | Add `-mlx` to all entries (e.g. `whisper-base-mlx`) |
| IDE error on `result.get` | `import mlx_whisper` is lazy (inside function), so type checker can't infer return type | Add `result: dict =` annotation |
| Transcript duplication (phrases repeated 10+ times) | Whisper hallucinating during silence with default `condition_on_previous_text=True` | Set `condition_on_previous_text=False` + filter segments where `no_speech_prob >= 0.6` |
| "to to to to to" × 50, repetitive nonsense | Hallucinations not caught by `no_speech_prob` — Whisper was confident but pattern-matching noise | Add `compression_ratio < 2.4` per-segment filter (repetitive text compresses extremely well) |
| "DON DON DON..." × 200 | Short segments bypass `compression_ratio` filter — zlib overhead prevents ratio from exceeding 2.4 for short strings | Add regex filter: discard segments where any word repeats 4+ times consecutively (`\b(\w+)\b(?:\s+\1){3,}`) |
| Timestamps ~1 minute in the future | ffmpeg downloads buffered YouTube CDN audio faster than real-time, so `chunk_index * chunk_duration` accumulated ahead of wall clock | Record `chunk_capture_start = datetime.now()` immediately before each ffmpeg call; use that as the chunk timestamp |

### Silence markers in `captions.py`

Added silence markers to the CSV output: after 5 minutes with no transcribed speech, writes a `[silence]` row (with current timestamp, empty Start/End). Resets each time speech or a silence marker is written, so markers appear every 5 minutes throughout a long silent period. Implemented entirely in the main transcription loop — no changes to the audio thread.

### Keep a Changelog: `### Added` vs `### Fixed`

Silence markers are a new feature, not a bug fix. In [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) format, a single version entry can have multiple subsections (`### Added`, `### Changed`, `### Fixed`, etc.). Split them when a version contains both new features and bug fixes.

## VSCode Python terminal activating twice

- *Thu, Feb 26, 2026*

### Problem

When opening a new VSCode terminal, `source .../venv/bin/activate` was running twice instead of once.

### Cause

Two extensions were both activating the environment independently:

- **`ms-python.python`** (main Python extension) — activates via `python.terminal.activateEnvironment: true`
- **`ms-python.vscode-python-envs`** (new Python Environments extension, GA Feb 2026) — activates via `python-envs.terminal.autoActivationType: "command"` (its default)

Neither extension checks whether the other has already activated, so both fire on every new terminal.

### Background

`vscode-python-envs` is Microsoft's new dedicated environment manager, designed to support the broader ecosystem (venv, conda, uv, hatch, pixi, etc.) with a unified UI and plugin API. It hit general availability in February 2026 after a year in preview. It is intended to eventually supersede the environment management parts of the main Python extension, including deprecating `python.terminal.activateEnvironment`.

### Fix (forward-looking approach)

Disable the legacy setting and use the new extension's `shellStartup` mode, which is Microsoft's recommended future default (activates before the first prompt, integrates better with Copilot terminal):

```json
"python.terminal.activateEnvironment": false,
"python-envs.terminal.autoActivationType": "shellStartup"
```

`shellStartup` activates silently before the first prompt appears. `command` (the current default) runs the activation command visibly after the terminal opens.

### Follow-up: `shellStartup` stopped activating (Dec 16, 2026)

After a VS Code update in December 2026, new terminals stopped activating the venv at all, even freshly opened ones. The settings were unchanged, the extension still had `./venv/bin/python` selected for the folder, and its log still said the terminal "should be activated by shell startup script". No error was shown.

`shellStartup` works in two stages. The Python Environments extension puts the activation command in an environment variable (`VSCODE_PYTHON_ZSH_ACTIVATE` for zsh). VS Code's own zsh [shell integration](https://code.visualstudio.com/docs/terminal/shell-integration) script then runs it when the shell starts. The extension didn't change, so the update most likely broke the second stage, which belongs to VS Code.

**Fix:** switch the user setting to `command`, which doesn't depend on shell integration and works in any shell:

```json
"python.terminal.activateEnvironment": false,
"python-envs.terminal.autoActivationType": "command"
```

Keep the legacy setting `false`, or the double activation in this entry comes back. Then restart VS Code, or run **Developer: Reload Window**, and open a new terminal with `+`. Closing and reopening terminals isn't enough: after the change, the extension's log still said `shellStartup`, so the running extension kept the old value until it restarted. Terminal tabs restored after a reload reconnect to their old shells, so only a new one shows whether the change worked. `shellStartup` can be tried again after a later VS Code update. It's quieter, but if it fails again, go back to `command`.

### In plain English

Opening a terminal with the venv on is a two-person job in `shellStartup` mode. The Python extension leaves a note saying "switch on the venv", and VS Code's terminal setup is supposed to read the note as the shell starts. After the update, the note was still being left, but nobody read it. `command` mode is like doing it yourself: the extension types the switch-on line into the terminal the way you would, so it doesn't depend on anyone reading notes. The cost is one visible line at the top of each new terminal.

### References

- [Terminal Auto-Activation Explained (Microsoft Wiki)](https://github.com/microsoft/vscode-python-environments/wiki/Terminal-Auto%E2%80%90Activation-Explained)
- [Settings Review: Python ext & Python Envs ext — Issue #861](https://github.com/microsoft/vscode-python-environments/issues/861)
- [Activation ignored when python.terminal.activateEnvironment is disabled — Issue #602](https://github.com/microsoft/vscode-python-environments/issues/602)
- [Python Environments Extension for VS Code — Feb 2026 release announcement](https://devblogs.microsoft.com/python/python-in-visual-studio-code-february-2026-release/)
- [Dedicated Python Environments Tool Rolls Out — Visual Studio Magazine](https://visualstudiomagazine.com/articles/2025/08/18/dedicated-python-environments-tool-rolls-out-in-vs-code-update.aspx)

## Updated yt-dlp to download videos

- *Thu, Nov 27, 2025*

### Background

yt-dlp requires an external JS runtime (Deno or Node) for full YouTube support, including solving JS challenges.

### Problem

After installing Deno and Node, yt-dlp was still only downloading `.m4a` audio, not `.mp4` video. Video files weren't appearing at all.

### Fix

Install the yt-dlp EJS Python package:

```zsh
pip install -U "yt-dlp[default]"
```

### References

- [[Announcement] External JavaScript runtime now required for full YouTube support #15012](https://github.com/yt-dlp/yt-dlp/issues/15012)
- [Deno](https://deno.com/)
- [Deno on GitHub](https://github.com/denoland/deno/)
- [yt-dlp EJS wiki](https://github.com/yt-dlp/yt-dlp/wiki/EJS)
- [Node.js](https://nodejs.org/en)

## Download kick videos

### Problem

```txt
yt-dlp https://kick.com/user/videos/12345
[kick:vod] Extracting URL: https://kick.com/user/videos/12345
[kick:vod] 12345: Downloading API JSON
WARNING: [kick:vod] The extractor is attempting impersonation, but no impersonate target is available.
ERROR: [kick:vod] 12345: Unable to download JSON metadata: HTTP Error 403: Forbidden
```

### Fix

```zsh
pip install "yt-dlp[default,curl-cffi]"
```

To download, enter the video URL from the address bar, same as YouTube:

```zsh
kick VIDEO_URL
```

### References

- [yt-dlp impersonation docs](https://github.com/yt-dlp/yt-dlp#impersonation)

## Couldn't solve JS challenge

### Problem

```zsh
(venv) user@hostname babel_lib % yt-dlp --cookies-from-browser firefox -v -F "https://www.youtube.com/watch?v=VIDEO_ID"
[debug] Command-line config: ['--cookies-from-browser', 'firefox', '-v', '-F', 'https://www.youtube.com/watch?v=VIDEO_ID']
[debug] Encodings: locale UTF-8, fs utf-8, pref UTF-8, out utf-8, error utf-8, screen utf-8
[debug] yt-dlp version stable@2025.11.12 from yt-dlp/yt-dlp [335653be8] (pip)
[debug] Python 3.14.0 (CPython arm64 64bit) - macOS-26.1-arm64-arm-64bit-Mach-O (OpenSSL 3.6.0 1 Oct 2025)
[debug] exe versions: ffmpeg 8.0 (setts), ffprobe 8.0
[debug] Optional libraries: Cryptodome-3.23.0, brotli-1.2.0, certifi-2025.11.12, mutagen-1.47.0, requests-2.32.5, sqlite3-3.51.0, urllib3-2.5.0, websockets-15.0.1
[debug] JS runtimes: deno-2.5.6
[debug] Proxy map: {}
Extracting cookies from firefox
[debug] Extracting cookies from: "/Users/username/Library/Application Support/Firefox/Profiles/PROFILE-ID.default-release/cookies.sqlite"
[debug] Firefox cookies database version: 16
Extracted 63 cookies from firefox
[debug] Request Handlers: urllib, requests, websockets
[debug] Plugin directories: none
[debug] Loaded 1844 extractors
[debug] [youtube] Found YouTube account cookies
[debug] [youtube] [pot] PO Token Providers: none
[debug] [youtube] [pot] PO Token Cache Providers: memory
[debug] [youtube] [pot] PO Token Cache Spec Providers: webpo
[debug] [youtube] [jsc] JS Challenge Providers: bun (unavailable), deno, node (unavailable), quickjs (unavailable)
[youtube] Extracting URL: https://www.youtube.com/watch?v=VIDEO_ID
[youtube] VIDEO_ID: Downloading webpage
[debug] [youtube] Detected YouTube Premium subscription
[debug] [youtube] Forcing "main" player JS variant for player 89e685a2
original url = /s/player/89e685a2/player_es6.vflset/en_US/base.js
[youtube] VIDEO_ID: Downloading tv downgraded player API JSON
[youtube] VIDEO_ID: Downloading web creator player API JSON
[youtube] VIDEO_ID: Downloading player 89e685a2-main
[youtube] [jsc:deno] Solving JS challenges using deno
[debug] [youtube] [jsc:deno] Checking if npm packages are cached
[debug] [youtube] [jsc:deno] Running deno: deno run --ext=js --no-code-cache --no-prompt --no-remote --no-lock --node-modules-dir=none --no-config --cached-only -
WARNING: [youtube] [jsc] Remote components challenge solver script (deno) and NPM package (deno) were skipped. These may be required to solve JS challenges. You can enable these downloads with --remote-components ejs:github (recommended) or --remote-components ejs:npm , respectively. For more information and alternatives, refer to https://github.com/yt-dlp/yt-dlp/wiki/EJS
WARNING: [youtube] VIDEO_ID: Signature solving failed: Some formats may be missing.
WARNING: [youtube] VIDEO_ID: n challenge solving failed: Some formats may be missing.
WARNING: Only images are available for download. use --list-formats to see them
[info] Available formats for VIDEO_ID:
ID EXT RESOLUTION FPS │ PROTO │ VCODEC MORE INFO
────────────────────────────────────────────────────
sb3 mhtml 48x27 0 │ mhtml │ images storyboard
sb2 mhtml 80x45 0 │ mhtml │ images storyboard
sb1 mhtml 160x90 0 │ mhtml │ images storyboard
sb0 mhtml 320x180 0 │ mhtml │ images storyboard
```

### Fix

Add `'remote_components': 'ejs:npm',` to `ydl_opts` in `download_video_info_comments` in [downloader.py](../youtube-downloader-app/src/downloader.py).

Current `downloader.py` setup:

- Lets yt-dlp choose the best formats (no explicit `format`)
- Enables EJS solving via `remote_components='ejs:npm'`
- Uses browser cookies when `use_cookies=True`
- Muxes output to MP4 when possible via `merge_output_format='mp4'`

To debug a failing URL directly in the terminal:

```zsh
yt-dlp --cookies-from-browser firefox --remote-components ejs:npm -F "URL"
```

## Markdownlint bullets `*` or `-`

### Question

Why does markdownlint recommend asterisks for unordered bullets sometimes and hyphens other times?

### Answer

The relevant rule is **MD004 – Unordered list style**, which controls whether you use `-`, `*`, `+`, or a "consistent" style. Config options:

- `"dash"` → always use `-`
- `"asterisk"` → always use `*`
- `"plus"` → always use `+`
- `"consistent"` → whatever the first bullet in the file or list is, all others must match

The default for MD004 is `"consistent"`, defined in the markdownlint rule docs.

### References

- [MD004 rule docs](https://github.com/DavidAnson/markdownlint/blob/main/doc/Rules.md#md004)

## Python venv hung

### Problem

`python -V` hung with no output.

### Fix

Remove and reinstall the virtual environment:

```zsh
which python3
python3 -V
cd /Users/username/Repos/babel_lib
rm -rf venv
python3 -m venv venv
. venv/bin/activate
python -V
pip install -r requirements.txt
```

## VS Code black screen UI

- *Tue, Jan 6, 2026*
- [Related GitHub issue #282662](https://github.com/microsoft/vscode/issues/282662)

### Problem

VS Code UI turns black after running for over a day without restarting. This is a GPU/hardware acceleration issue in Electron that appears after long uptimes.

### Fix

**If terminals must stay running — reload without closing VS Code:**

Use the Command Palette even if the UI is black:

1. Press `Cmd`+`Shift`+`P`
2. Type `Reload Window` and press `Enter`

Terminal processes reconnect after the reload. Note: tabs are preserved but virtual environments need to be re-activated manually.

**Permanent fix (requires full restart):**

1. Press `Cmd`+`Shift`+`P`
2. Type `Preferences: Configure Runtime Arguments` and select it
3. In `argv.json`, add:

   ```json
   {
     "disable-hardware-acceleration": true
   }
   ```

4. Save and fully restart VS Code.

## Update GitHub CLI passphrase & add once

### Update SSH key passphrase

Change the passphrase on an existing key without regenerating it:

```zsh
ssh-keygen -p -f ~/.ssh/id_ed25519
```

Replace `id_ed25519` with your actual key filename if different.

### Enter passphrase only once

Add your SSH key to `ssh-agent` to cache the passphrase for the session.

#### macOS

1. **Start the ssh-agent**:

   ```zsh
   eval "$(ssh-agent -s)"
   ```

2. **Configure automatic loading** — edit or create `~/.ssh/config`:

   ```zsh
   touch ~/.ssh/config
   ```

   (`touch` produces no output on success. Verify with `ls -la ~/.ssh/config`.)

   Add these lines:

   ```txt
   Host github.com
     AddKeysToAgent yes
     UseKeychain yes
     IdentityFile ~/.ssh/id_ed25519
   ```

   Omit `UseKeychain` if you have no passphrase.

3. **Add key to ssh-agent**:

   ```zsh
   ssh-add --apple-use-keychain ~/.ssh/id_ed25519
   ```

This stores the passphrase in macOS Keychain — you'll only be asked once.

#### Windows (Git Bash)

Add to `~/.profile` or `~/.bashrc`:

```bash
env=~/.ssh/agent.env
agent_load_env () { test -f "$env" && . "$env" >| /dev/null ; }
agent_start () {
    (umask 077; ssh-agent >| "$env")
    . "$env" >| /dev/null ; }
agent_load_env
agent_run_state=$(ssh-add -l >| /dev/null 2>&1; echo $?)
if [ ! "$SSH_AUTH_SOCK" ] || [ $agent_run_state = 2 ]; then
    agent_start
    ssh-add
elif [ "$SSH_AUTH_SOCK" ] && [ $agent_run_state = 1 ]; then
    ssh-add
fi
unset env
```

Prompts once when Git Bash opens, then remembers for the session.

### References

- [Working with SSH key passphrases](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/working-with-ssh-key-passphrases)
- [Generating a new SSH key and adding it to the ssh-agent](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent)

## yt-dlp downloading audio-only webm

### Problem

yt-dlp downloads an audio-only `.webm` instead of video with audio.

### Fix

Explicitly specify video and audio streams and merge them:

```zsh
yt-dlp -f "bestvideo+bestaudio" --merge-output-format mp4 URL
```

Or prefer single-file formats to avoid merging:

```zsh
yt-dlp -f "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" URL
```

Merging requires ffmpeg: `brew install ffmpeg`

## Age-restricted YouTube video: "no video" without cookies, bgutil error with them

Date: 2026-11-19 (youtube-downloader-app v2.6.4).

### Problem

- **Without `--cookies`:** every client (`tv_samsung`, `web_embedded`, `visionos`) returned `Sign in to confirm your age`, so there were no video formats. The metadata pass still saved the live chat, description and `.info.json`, and `main.py` reported `All output files saved in: outputN` even though there was no video.
- **With `--cookies`:** yt-dlp printed `Error fetching PO Token from "bgutil:script-node" provider: PoTokenProviderError('_get_pot_via_script failed with returncode 1')`, then `[pot:bgutil:script-deno] Generating a gvs PO Token for web_creator client`. The run was cancelled with Ctrl-C at that point, and `main.py` printed `outputN is empty — the download likely failed`.

### Cause

- Age-restricted videos need a logged-in session. No client works around that, so `--cookies` (with Firefox logged in to YouTube) is required.
- With cookies, yt-dlp uses the logged-in `web_creator` client, which needs a GVS PO token. bgutil registers two script runners. When `script-node` fails, yt-dlp falls back to `script-deno`, so the node error is a warning, not a fatal error. The install was fine: plugin and script were both 1.3.1, and `node build/generate_once.js` and `deno run -A src/generate_once.ts` run by hand returned valid tokens. On a re-run, **both** runners failed with `Failed to generate an integrity token` (bgutil's `SessionManager.generateTokenMinter` hides the underlying error). A logged-in dry run, `yt-dlp -v --simulate --cookies-from-browser firefox -- "<video URL>"`, then showed `The provided YouTube account cookies are no longer valid`: the Firefox session had been rotated or had expired. So the token failure came with stale account cookies. Since the age-restricted video needs a valid login anyway, the fix is to log in again.
- **Logging in again wasn't enough while Firefox was running.** The same warning appeared, and yt-dlp still extracted 76 cookies. Firefox keeps recent cookie changes in `cookies.sqlite-wal` (SQLite write-ahead log) and only merges them into `cookies.sqlite` at checkpoints or on quit. yt-dlp's `_open_database_copy` (`yt_dlp/cookies.py`) copies **only** `cookies.sqlite` to a temp dir, so it reads the snapshot from login time (16:15 in this case). By then Google had refreshed the session cookies (`__Secure-1PSIDTS`, `SIDCC`), and the new values existed only in the `-wal` file (last written 16:41). YouTube rejects the superseded values as "rotated".
- **With valid cookies, the token step still failed** in a loop, once per format. Both runners printed `Failed to generate an integrity token`. The trigger was the `--innertube-context` that yt-dlp passes for the logged-in `WEB_CREATOR` client (visible in `yt-dlp -v`). Running `generate_once.js -c <video ID> --innertube-context '<that JSON>' --verbose` reproduced it, printing `Using challenge from /att/get` before failing. The same command without the context succeeded. bgutil 1.3.1 only fetched the BotGuard challenge from `/att/get`. 1.3.2 added minting from the homepage challenge + ytcfg ("mitigating 403s for clients in certain A/B tests"), and 2.0.0 fixed a remote code execution advisory (GHSA-qpv9-8xfj-xx9m).
- The empty folder came from the Ctrl-C during the Deno fallback, not from the PO token error. `main.py`'s `finally:` block reported every empty folder as "likely failed".

### Fix

- **Usage:** first check the cookies: run `yt-dlp -v --simulate --cookies-from-browser firefox -- "<video URL>"` and look for `no longer valid`. If they're stale, log in to YouTube in Firefox again, then **quit Firefox completely (Cmd-Q)** so it merges the WAL into `cookies.sqlite`. Re-run the check, then run the download with `--cookies` while Firefox stays closed. Reopening YouTube in Firefox rotates the cookies again. Let the PO token step finish. To see the real error behind `returncode 1`, run the script directly: `cd ~/bgutil-ytdlp-pot-provider/server && node build/generate_once.js -c "<video ID>"`. Its stderr shows what failed.
- **bgutil upgrade:** plugin and script upgraded 1.3.1 → 2.0.2 (README Installation step 4 has the commands, Node ≥ 22). With 2.0.2, the `WEB_CREATOR` reproduction returns tokens from both runners, and a logged-in `--cookies-from-browser firefox` download of a public test video completed (one Deno token, video + audio merged).
- **Code (v2.6.4):** `main.py` catches `KeyboardInterrupt` and prints `Interrupted — …` instead of "likely failed". It also warns `no video file was saved` when a full download leaves no `.mp4`, `.mkv` or `.webm`. `downloader.py` adds a hint to re-run with `--cookies` after yt-dlp errors when cookies weren't used.

### In plain English

The video was marked 18+, so YouTube won't hand it out until you prove who you are, the way a cinema asks for ID. Without your login, the downloader only got the "poster and programme" (chat, description), and it wrongly said everything was fine. With your login, YouTube also asks for a security stamp (the PO token). But the "login" Firefox handed over was an expired ID card, and both stamp machines (Node, then Deno) refused to stamp. The machines themselves work fine. Logging in again in Firefox gives the downloader a valid card. One catch: while Firefox is open, it keeps the newest version of the card in a side drawer (the `-wal` file), and yt-dlp only looks in the main drawer. Quitting Firefox tidies everything into the main drawer. Even with a valid card, the old stamp machine (bgutil 1.3.1) only knew one way to get its stamping template, and YouTube had closed that window for logged-in "creator" requests. The new version (2.0.2) knows a second way in. Now the downloader says "you cancelled" when you cancel, warns when no video was saved, and reminds you to use `--cookies` for 18+ videos.
