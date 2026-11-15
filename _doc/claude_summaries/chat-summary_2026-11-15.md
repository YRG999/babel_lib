# Chat summary — 2026-11-15

## Session 1

### YouTube download produced an empty output folder (youtube-downloader-app v2.6.3)

- **Symptom:** `python src/main.py "<youtube URL>"` with yt-dlp 2026.10.26. The video pass printed `[info] Testing format 399` → `ERROR: generator raised StopIteration`. The metadata pass then failed with `Requested format is not available`. No `.vtt` files, and `outputN/` was empty.
- **Cause 1 (video pass):** `check_formats: 'selected'` (added in v2.4.2) makes yt-dlp test-download the chosen format inside a generator (`YoutubeDL._check_formats`). That code doesn't catch `StopIteration`, so per PEP 479 it surfaces as `RuntimeError: generator raised StopIteration` and aborts format selection instead of falling back.
- **Cause 2 (all `skip_download` passes):** `format: 'best'` requires a combined audio+video format, which YouTube's current default clients (`tv_samsung`, `visionos`) no longer return. yt-dlp still runs format selection with `skip_download` and raises before writing subtitles, live chat, description or `.info.json`. This also affected `--transcript-only`, `--metadata-only` and `--comments-only`.
- **Fix (`src/downloader.py`):** removed `check_formats: 'selected'`. New shared `meta_base` dict (`skip_download` + `ignore_no_formats_error: True`, no `format`) for all metadata-type passes, so yt-dlp warns and carries on when no format matches.
- **Verification:** `py_compile` OK. A simulated run on a public test video resolved formats with the new options (video pass `395+251`). That video still offers combined format 18, so it didn't reproduce the original failure. The final check is re-running the failing URL.
- **Files changed:**
  - `youtube-downloader-app/src/downloader.py` — fixes above
  - `youtube-downloader-app/CHANGELOG.md` — `[2.6.3]` (also takes in the previously Unreleased README and Pylance entries)
  - `_doc/programming_notes.md` — new entry with "In plain English"
  - `CLAUDE.md` — TODO notes path updated to `_notes/TODO/todo_*.md`
  - `_doc/README.md` — row for this summary

### In plain English

Downloads came back empty because both of the downloader's runs broke. The video run had a "test a sample first" option that a recent yt-dlp bug turned into a crash, so it's switched off now. The extras run (subtitles, chat, description) asked for a combined picture-and-sound file it never meant to download. YouTube doesn't offer those any more, so yt-dlp gave up. Now the extras run doesn't ask for a file and carries on regardless.

## Session 2

### Post-live video: skip formats with no fragments (follow-up to Session 1, still v2.6.3)

- **Symptom after Session 1's fix:** re-running the same URL got past format selection, but `399+140` was chosen and the video part printed `[dashsegments] Total fragments: 0` → `ERROR: The downloaded file is empty`. Only the `.m4a` audio, description and `.info.json` were saved.
- **Cause:** the video was **post-live** (a stream that had recently ended and wasn't processed yet). yt-dlp builds post-live fragment lists from one HEAD request per format (`X-Head-Seqnum`, `_live_adaptive_fragments`). For format 399 that request failed, so the format was listed with an empty fragment list but still ranked best. This was also the real trigger for Session 1's crash: the DASH test path does `next(iter(fragments))` (`downloader/dash.py`), which raises `StopIteration` on the empty list.
- **Fix (`src/downloader.py`):** new `_skip_empty_formats(spec)`, a callable format selector (yt-dlp accepts a function as `format`), used for the video pass with `'bv*+ba/best'`. It runs the normal selector. If a chosen format, or a part of a merge (`requested_formats`), has an empty fragment list, it prints `Skipping format(s) …`, drops that format ID and reselects, so the next-best working video downloads. Only chosen formats are checked, so normal videos make no extra requests.
- **Verification:** `py_compile` OK, and Pylance shows no problems in `downloader.py`. Simulated on a public test video: normal selection is unchanged (`395+251`). After artificially emptying the chosen video format's fragments, the selector skipped it and picked the next format (`242+251`, then `604+251`). Confirmed by the user on the original post-live video: the empty format was skipped and a merged video downloaded.
- **Files changed:**
  - `youtube-downloader-app/src/downloader.py` — `_has_no_fragments()`, `_skip_empty_formats()`, video pass `format`
  - `youtube-downloader-app/CHANGELOG.md` — `[2.6.3]` StopIteration bullet extended with the post-live cause and the new selector
  - `_doc/programming_notes.md` — same entry's cause, fix and "In plain English" extended
  - `_doc/README.md` — this date's row mentions `_skip_empty_formats`

### In plain English

YouTube's menu for a just-ended livestream still listed the 1080p version, but that version was an empty box. yt-dlp always picks the top item, so it kept grabbing the empty box. Now the downloader looks inside the box yt-dlp picks. If it's empty, it crosses that item off and picks again, so you get the best version that actually has something in it.

## Session 3

### README: `--sabr` is no longer necessary (docs only)

- **Check:** the README had already called `--sabr` a fallback since v2.6.1 (2026-10-27), but that was buried mid-paragraph. Confirmed the history against `CHANGELOG.md` (2.4.2, 2.5.0, 2.6.1) and `_doc/programming_notes.md` ("YouTube 403 Forbidden").
- **Change:** the "SABR downloads" status now opens with "You no longer need `--sabr`" and the 2026-10-27 VPN verification. It then has a problem → mitigation → status table: PO tokens via bgutil (still required), the `android_vr` per-URL cap handled by `--sabr` (superseded by yt-dlp 2026.08.19's `visionos` and 2026.10.21's `tv_samsung` clients), and the two-pass download (still in place). A last line says when to fall back to `--sabr`. The `--sabr` option row now reads "Not needed since yt-dlp 2026.08.19, kept as a fallback" and links to the section.
- **Files changed:**
  - `youtube-downloader-app/README.md` — "SABR downloads" status and `--sabr` option row
  - `youtube-downloader-app/CHANGELOG.md` — `[Unreleased]` docs entry

### In plain English

The README already said the special `--sabr` mode was optional, but it was hard to spot. Now the section starts by saying you don't need it, then a short table explains each problem from August, what fixed it, and whether that fix still matters.

## Session 4

### README: replace "above"/"below" with named sections (docs only)

- **Why:** directional words assume the reader sees the page laid out visually. Screen-reader users, people on reflowed or mobile views, and anyone landing from a search link may not know what is "above". Naming the target, and linking it when it's another section, works for everyone.
- **Change:** in `youtube-downloader-app/README.md`, replaced all four directional references:
  - the `--sabr` option row's `see "SABR downloads" below` → one `Status and setup: see [SABR downloads](#sabr-downloads---sabr)` link (it also had a duplicate link)
  - two "above" references inside the SABR section → "this section's status table"
  - "The `<title>_chat.csv` above" in "Analysing Kick chat" → `written by a VOD download (see [VOD replays](#vod-replays))`
- **Files changed:**
  - `youtube-downloader-app/README.md` — four directional references replaced
  - `youtube-downloader-app/CHANGELOG.md` — `[Unreleased]` docs entry extended

### In plain English

Phrases like "see below" only make sense if you can see the page. The README now says which section to go to, with a link, so it works the same when read aloud by a screen reader.

## Session 5

### CLAUDE.md: rule against directional references (docs only)

- Added a **Documentation** rule to the root `CLAUDE.md`, next to the cross-linking rule: don't write "above", "below", "earlier" or "later in this file". Name the target and link it when it's a heading in another section, as Session 4 did in the youtube-downloader-app README. Session summaries are included, and quoting the words is allowed.
- **Files changed:** `CLAUDE.md`

### In plain English

Session 4's "say where, don't point" fix for the README is now a house rule for every doc in the repo, so future docs follow it from the start.
