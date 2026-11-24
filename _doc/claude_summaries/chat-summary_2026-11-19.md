# Chat summary — 2026-11-19

## Session 1

### Age-restricted video and misleading end-of-run messages (youtube-downloader-app v2.6.4)

- **Symptom:** a download with `--cookies` printed `Error fetching PO Token from "bgutil:script-node" provider ... returncode 1`, then `[pot:bgutil:script-deno] Generating ...`. After Ctrl-C it printed `outputN is empty — the download likely failed`. Without `--cookies`, the same `<video URL>` failed with `Sign in to confirm your age`, but the run still ended with `All output files saved in: outputN` (only chat, description and `.info.json`).
- **Diagnosis:** the video is age-restricted, so `--cookies` is required. bgutil was healthy: plugin and script were both 1.3.1, and `generate_once.js` run by hand returned a valid token. On a re-run, both `script-node` and `script-deno` failed with `Failed to generate an integrity token`. A logged-in dry run (`yt-dlp -v --simulate --cookies-from-browser firefox`) showed `The provided YouTube account cookies are no longer valid`. The Firefox YouTube session is stale, and a fresh login is needed. No code can work around that. After logging in again, the warning persisted. yt-dlp copies only `cookies.sqlite`, not `cookies.sqlite-wal`, so it read the login-time snapshot, whose session cookies Google had already refreshed. The fix is to quit Firefox (Cmd-Q) before downloading. With valid cookies, token generation still failed for every format. Replaying the script with yt-dlp's `WEB_CREATOR` `--innertube-context` showed `Using challenge from /att/get` and then the failure, and without the context it worked. Upgraded bgutil (plugin + rebuilt script) 1.3.1 → 2.0.2, which mints from the homepage challenge and fixes GHSA-qpv9-8xfj-xx9m. Verified: the replay returns tokens from both runners, and a logged-in download of a public test video completed.
- **Fix:**
  - `main.py` catches `KeyboardInterrupt` and prints `Interrupted — …`.
  - `main.py` warns `no video file was saved` when a full download leaves no `.mp4`, `.mkv` or `.webm` (`VIDEO_EXTENSIONS`).
  - `downloader.py` prints a `--cookies` hint after yt-dlp errors when cookies weren't used.
- **Verification:** ran a public test video twice. Interrupted after 5 s, it printed `Interrupted — partial output in: …`. A full run printed `All output files saved in: …`. The no-video warning and the cookies hint weren't run end-to-end. That needs the user's age-restricted video without `--cookies`.
- **Files changed:**
  - `youtube-downloader-app/src/main.py` — interrupt handling, no-video warning
  - `youtube-downloader-app/src/downloader.py` — `--cookies` hint
  - `youtube-downloader-app/CHANGELOG.md` — `[2.6.4]` (also takes in the previously Unreleased README entries)
  - `youtube-downloader-app/README.md` — age-restricted and PO token fallback note under the `--cookies` example
  - `_doc/programming_notes.md` — new entry with "In plain English"
  - `_doc/README.md` — row for this summary
  - `requirements.txt`, `youtube-downloader-app/requirements.txt` — `bgutil-ytdlp-pot-provider>=2.0.2`
  - `youtube-downloader-app/README.md` — Installation step 4: clone 2.0.2, Node ≥ 22, upgrade commands
  - `CLAUDE.md`, `youtube-downloader-app/CLAUDE.md` — Node ≥ 22, plugin and script versions must match

### In plain English

The video was 18+, so YouTube needs your login before it hands it over. Without the login the downloader saved only the extras but claimed success. With the login, both token generators failed. At first that was because the login saved in Firefox had expired. Once it was fresh, it was because the old version of the token tool couldn't handle logged-in requests, and upgrading it fixed that. The downloader now says "interrupted" when you cancel, warns when no video was saved, and suggests `--cookies`.
