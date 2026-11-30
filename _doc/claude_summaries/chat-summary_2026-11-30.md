# Chat summary — 2026-11-30

## Session 1

### Review of the root `CLAUDE.md` security practices (livechat 3.3.1)

- **Question:** is the "Security Practices" section still up to date, and does the code follow it?
- **Rules the code follows** (checked with grep over the tracked `.py` files, exit statuses confirmed):
  - No `nocheckcertificate` or `verify=False`.
  - `remote_components` is `ejs:github`.
  - Every yt-dlp subprocess call has `--` before the URL.
  - The ffmpeg debug print redacts its cookie headers.
  - `firefox_cookie_export.py` creates its file as `0600`.
  - `.env` and the cookie file names are gitignored, and no key-shaped strings are in tracked files.
- **Found and fixed:**
  1. **Shell command built from unchecked input.** `livechat.py` → `open_terminal_with_ytdlp()` put the video ID into a command string that a shell runs in a new terminal window (AppleScript `do script` on macOS, `bash -c` on Linux, `cmd /k` with `shell=True` on Windows). `extract_video_id()` returns non-URL input unchanged, so pasted text such as `x; some-command` would have run the second command. The function now accepts only an 11-character `[0-9A-Za-z_-]` ID and returns `False` otherwise; `main()` then skips the video download with a message and carries on with chat capture.
  2. **Two unpinned dependencies.** `folium` and `google-api-python-client` in the root `requirements.txt` now have `>=` pins, set to the versions installed in the venv.
  3. **`.env.example` was missing `MAPS_API_KEY2`**, which `radius/radius.py` reads.
  4. **Three Pylance "is not accessed" hints in `livechat.py`**, cleared with no change in behavior. Two event handlers ignore their `item` argument, which the dispatch table still has to pass, so the parameter is renamed `_`. A first try with `_item` didn't clear the hint: Pylance only treats the bare `_` as deliberately unused. An unused `error_content` variable is removed from `_handle_http_error()`.
- **`CLAUDE.md` additions:**
  - "Secrets" bullet: prefer `op://` secret references over plaintext values in `.env`, never print a resolved value, and keep `.env.example` in step with the variable names.
  - "Subprocess calls" bullet: a list doesn't protect an item that is itself a shell command line, so validate user input against a strict pattern before it goes into one.
  - Section intro: "Last reviewed" (2026-11-30) and "Review again" (by 2027-05-31, or sooner when a change adds a subprocess call, a secret or credential file, a dependency, or a network/TLS setting).
- **`_doc/programming_notes.md`:** new entry "livechat.py: video ID could run shell commands in the new terminal", with the problem, cause, fix, the choices made (`fullmatch`, allow-list over escaping) and an "In plain English" subsection. It also says what happens if YouTube ever changes its ID format (the check fails safely by skipping the download) and lists the steps to update the pattern; yt-dlp and `extract_video_id()` already assume the same 11-character format.
- **Verification:**
  - The ID pattern was tested against a valid ID, a URL-like string, an ID with `; command` appended, an ID with a trailing newline, and an empty string. Only the valid ID passed.
  - `livechat.py` compiles. The terminal launch itself wasn't run (it needs a live stream), and the Windows and Linux branches can't be tested on this Mac.
- **Not changed:** the Windows branch still uses `shell=True`, because `start` is a `cmd` builtin. The new check runs before it.
- **Files changed:**
  - `ytdownload/livechat.py`: `VIDEO_ID_RE`, the check in `open_terminal_with_ytdlp()`, the skip message in `main()`, and the unused-variable cleanup
  - `ytdownload/CHANGELOG_livechat.md`: `[3.3.1]`
  - `requirements.txt`: two `>=` pins
  - `.env.example`: `MAPS_API_KEY2`
  - `CLAUDE.md`: the two "Security Practices" bullets and the review dates described in this session
  - `_doc/programming_notes.md`: new entry with "In plain English"
  - `README.md`: live chat fetcher notes
  - `_doc/README.md`: row for this summary

### In plain English

The security rules were checked against the actual code, like walking a building with the fire-safety checklist. Almost everything passed. One door was unlocked: the live chat tool took whatever was typed as a "video ID" and handed it to a new terminal window as part of a command. A normal ID is harmless, but pasted text with extra commands in it would have been run too. The tool now checks that the ID looks like a real one (11 letters, digits, dashes or underscores) and refuses anything else. Two smaller items were tidied up at the same time, and the checklist itself gained two lines so the same gap is caught next time.

## Session 2

### Shorter summary index in `_doc/README.md`

- **Problem:** each row of the `claude_summaries/` table had grown into a small summary of its summary file (up to about 70 words, with option names, error text and causes), which duplicated the files.
- **Change:** all 26 rows are rewritten as topic phrases, at most 17 words each and usually far fewer, with released versions kept as short tags. The rows were shortened from their existing text. A new line under the folder heading says the table is a scan list and the detail is found by searching the summary files. The other tables in the file are unchanged.
- **Rule added:** root `CLAUDE.md` → "Session Summaries" now says how to write a row: one to three phrases, about 12 words, no option names, function names, file paths, error text or explanations, and a later session on the same date adds a phrase to the existing row.
- **Diff rule added:** the rows were rewritten with a Python script, so no diff of the change was shown. Root `CLAUDE.md` → "General Rules" now says to change files with the Edit tool, and when a script is the only practical way, to say so and paste the `git diff` afterwards.
- **Files changed:** `_doc/README.md`, `CLAUDE.md`.

### Shorter root `CLAUDE.md`

- **Question:** how long should a `CLAUDE.md` be? Anthropic's guidance is under 200 lines, because the file is loaded into every session and long files are followed less reliably. The root file was 147 lines but about 2,300 words, since many bullets were whole paragraphs.
- **Change:** cut to 122 lines and about 1,700 words (about a quarter) without dropping a rule. Each rule keeps one short reason.
  - Long bullets are reduced to the rule, one example and a short reason. The private-details bullet is now a short list.
  - Repeats are removed: quoting in zsh is stated once (in "Development Environment"), and "confirm the check ran" once (in "General Rules").
  - "Key Submodules" is one line per folder, and "Setup" lists only the tools that need more than `pip install`.
- **Nothing lost:** the longer reasons and examples moved to a new `_doc/programming_reference.md` section, "CLAUDE.md rules: reasons and examples", with an "In plain English" subsection. The setup detail that was cut is in `youtube-downloader-app/README.md`.
- **Files changed:** `CLAUDE.md`, `_doc/programming_reference.md`.

### In plain English (summary index)

The index of session notes had turned into a second copy of the notes. It is now more like the labels on folder tabs: a few words per day saying what the work was about. The full story stays inside each folder, and a rule was written down so new labels stay short.

The briefing sheet Claude reads at the start of every session got the same treatment. It had grown to several pages, so each rule was cut down to a line or two with a brief "because", and the longer stories behind the rules moved to an appendix in the reference notes.
