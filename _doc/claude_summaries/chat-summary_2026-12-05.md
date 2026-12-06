# Chat summary — 2026-12-05

## Session 1

### Finding the Kick live-stream instructions

- **Request:** how to download a live Kick stream, and whether the tool for it is `youtube-downloader-app/src/main.py` or something in `ytdownload/`.
- **Answer:** `main.py` with the channel URL. `ytdownload/` is YouTube-only. The full steps were already in [youtube-downloader-app → Live streams](../../youtube-downloader-app/README.md#live-streams--mainpy).
- **Gap found:** the root README's Kick section covers only replays and did not point to the live-stream steps.
- **Change:** a one-line link from the root README's [Kick](../../README.md#kick) section to the live-stream steps.

### Kick VOD downloads failed with 405 (youtube-downloader-app 2.7.1)

- **Request:** a Kick VOD from a stream that had just ended failed with `Request failed after 5 attempts: 405 Client Error: Method Not Allowed`. The user got the video with the DevTools `master.m3u8` steps, then asked for the downloader to take the browser URL again.
- **Cause and fix:** see [Kick VOD "405 Method Not Allowed"](../programming_notes.md#kick-vod-405-method-not-allowed-kick-retired-the-video-details-endpoint) and the 2.7.1 entry in the app's [CHANGELOG](../../youtube-downloader-app/CHANGELOG.md).
- **How it was checked:**
  - Every probe used made-up IDs or the public channel from yt-dlp's own Kick tests, never the user's video. yt-dlp's sample VOD had expired, so a current VOD from the same channel's list stood in.
  - The new lookup functions were called directly against that channel: lookup by new-style ID, matching an old-style ID by start time, a missing channel, a missing video, and the immediate failure on `405`. All returned what was expected.
  - Pylance reported no problems in `kick_vod_downloader.py`, and `--help` runs. pyflakes is not installed, so it did not run.
  - The chat API response shape is unchanged.
  - The user tested a full download, video and chat, by hand, and it worked.
- **Open:**
  - The newer video list returned 19 VODs (about 30 days). Whether it pages past that was not checked.
  - Some 5-second chat windows returned only 1–3 messages for a large channel. That may be normal or may mean the chat API now returns a sample. Worth comparing with a full run.
