# Programming reference

*Thematic reference — add entries here for reference tables, API links, how-to notes, and conceptual explanations organized by topic. Pair each technical explanation with a simple English one ("In plain English"). For dated problem/fix entries, use [programming_notes.md](programming_notes.md).*

- [Experiments - more details](#experiments---more-details)
- [YouTube \& yt-dlp](#youtube--yt-dlp)
- [Git](#git)
- [Programming notes \& links](#programming-notes--links)
- [Python \& pip](#python--pip)
- [Shell (zsh)](#shell-zsh)
- [CLAUDE.md rules: reasons and examples](#claudemd-rules-reasons-and-examples)
- [Claude Code](#claude-code)
- [Reference](#reference)

## Experiments - more details

*This list is no longer maintained.*

1. `random_sentence.py` - creates random "words" and sentences.
    - In the spirit of the library of babel, I wanted to create a program that would string together random words to create sentences.
    - Ideally I wanted to recreate the library of babel site so that I could create books and eventually find one that made sense.
    - But with infinity, there's infinite nothingness and chaos as well as everything that's ever existed and ever will be, so I abandoned this.
    - I also thought about adding a dictionary so that only words that made sense would be output, but abandoned that too.
    - **Update:** see `gensen_worddict.py` for further explorations
2. `random_sentence_save.py` - same, except saves to file.
    - this is the same as the first one, except it saves the randomness to a file instead of outputting it in the console.
3. `dice_roles.py` - rolls 2 6-sided dice.
    - Inspired by randomness and craps, I asked chatGPT to "write a python program that simulates the role of two six-sided dice and generates a histogram of results."
    - I probably could have written it myself, but it was easier to ask chatGPT to do it, and it worked!
4. `wiki_articles.py` - displays the 10 most recently-updated articles.
    - I asked chatGPT if wikipedia had an API, then to write a program that would display the 10 most recently-updated articles.
    - "Create a python program that appends the titles of the most recently edited Wikipedia articles to a text file."
    - I thought I wasn't getting any responses, but it was because I had the output file open in VSCode, and it doesn't update text files in real time, I have to close & open the file again to see changes.
5. `your_youtube.py` - displays the 10 most recently-added YouTube videos.
    - I decided to switch to the YouTube API, which necessitated signing up with the Google develper program to get an API key. I didn't really try this sample until after I got the search location working.
6. `youtube_search_loc.py` - displays the 10 most recently-added YouTube videos in a specific location.
    - I skipped to this as I wanted to see the 10 most recent YouTube videos in a particular location. I had some trouble getting this running. See the section below for details.
7. `lat_long.py` - Displays the latitude and longitude for an address. Uses the Google Maps API.
    - I needed the latitude and longitude for the YouTube search location so I asked chatGPT to help me with the maps API.
    - This API required a separate API Key so I got that and ran it successfully.
8. `yt_loc2.py` - User-friendly YouTube search by location.
    - This integrates the YouTube search app with the latitude and longitude app and adds input questions in the console for an easier experience.
9. `gnews_scraper.py` - Scrape Google News headlines.
    - Just grabs the top stories. Can't figure out how to get all the stories on the page yet.
    - **Updated to pull latest 5 headlines based on `h4` top stories.**
10. `gensen_worddict.py` - Expanded `random_sentence.py`.
    - Pulls random words from the `https://random-word-api.herokuapp.com/word` API endpoint and strings them together to create a sentence, then verifies the sentence against the `language_tool_python` API.
    - **TODO:** Needs articles added to create a valid sentence.
11. `gen_pass.py` - Generate passphrase.
    - Uses the `https://random-word-api.herokuapp.com/word` API endpoint to generate a passphrase.
    - As it is, this creates very complex passphrases that may be easier to remember than random character strings, but they're very long and complex.
    - **TODO:** Needs to use simpler words that can be easily remembered, less capitalization (however this may make them less secure).
12. `news_scraper` - BBC and NY Times headline scraper.
    - Adapted [Indently's BBC News Headline scraper](https://www.youtube.com/watch?v=zo7yzIVpIJo) to scrape BBC news and New York Times headlines.
    - Removed keyword highlighter.
13. `dlvideo.py` - Download YouTube, TikTok, and other videos from URL using `yt_dlp`.
14. `ytdlchatvidthreads.py` - Download YouTube Live video and chat.
15. `readmultijson.py` - Extract message and username from YouTube Live chat JSON file.

## YouTube & yt-dlp

### YouTube search

- I had to educate myself about how to get an API key. The Google console is excessively complex, but I was able to add the YouTube endpoint and restrict the API key to that API. I did the same for the Google Maps API key later.
- chatGPT omitted the location radius value, which is required if you pass location. I figured this out by reading the YouTube endpoint doc.
- I was getting some errors. I discovered it had to do with the location parameter by doing some experimentation with the URL. Removing the `location` query parameter worked, so I figured it had something to do with that.

### Latitude and longitude

- Was using the wrong longitude. I didn't realize I needed to use a negative number for the longitude until I realized I was getting responses from a country in the eastern part of the globe instead of New York.
- I found the correct longitude on Google Maps, so I thought I could use the API to make this simpler.
- I got errors and narrowed it down to the radius. I forgot that the radius needed a measurement value, like `mi` for miles. And my input request left it out, so I fixed this.

### YouTube & Google APIs

- [Youtube Python API samples](https://github.com/youtube/api-samples/blob/master/python/geolocation_search.py)
- [YouTube Analytics API](https://console.cloud.google.com/marketplace/product/google/youtubeanalytics.googleapis.com) - **not** the one I needed.
- [YouTube Data API Overview](https://developers.google.com/youtube/v3/getting-started) - this is the API I used for search; v3.
- [Obtaining authorization credentials (Youtube API)](https://developers.google.com/youtube/registering_an_application)
- [YouTube Data API v3](https://console.cloud.google.com/apis/api/youtube.googleapis.com)
- [Youtube search API](https://developers.google.com/youtube/v3/docs/search) - this didn't tell me what I needed to know about the location parameter.
- [Videos: list](https://developers.google.com/youtube/v3/docs/videos/list) - this didn't help either.
- [Search:list location](https://developers.google.com/youtube/v3/docs/search/list#location) - Helped with `yt_loc2.py` error. It said I needed to add the `locationRadius` as well.
- [Let users watch, find, and manage YouTube content (main API page)](https://developers.google.com/youtube) - I kept getting this page, which is not useful as I can't get anywhere from here.
- [Request contains an invalid argument Location paramter \[sic\] Youtube API](https://stackoverflow.com/questions/72883738/request-contains-an-invalid-argument-location-paramter-youtube-api) - This helped me troubleshoot errors I was having with sending an invalid location parameter. Prior to this, I didn't know how to specify the latitude and longitude. I had been sending it as `(lat,long)` with the parentheses, but this answer showed that I should not use that.
- [Address Geocoding in the Google Maps APIs](https://cloud.google.com/blog/products/maps-platform/address-geocoding-in-google-maps-apis)
- [Maps API metrics](https://console.cloud.google.com/google/maps-apis/metrics)
- [Google console API dashboard](https://console.cloud.google.com/apis/dashboard)
- [Google console credentials page](https://console.cloud.google.com/apis/credentials)
- [billing change not allowed](https://support.google.com/paymentscenter/answer/9791006) - I had an issue using PayPal. Don't know why.

### yt-dlp tips

```zsh
# Download best quality video+audio, merge to mp4
# This one worked when webm was downloading & failing to merge
yt-dlp -f "bv*+ba/b" --merge-output-format mp4 URL

# Or download best video+audio up to 1080p
yt-dlp -f "bv*[height<=1080]+ba/b" URL

# Prefer mp4 video codec (more compatible)
yt-dlp -f "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b" URL
```

### Why bgutil's generation script lives outside any venv

`bgutil-ytdlp-pot-provider` is really two pieces: a thin Python plugin
(installed via `requirements.txt`, so it does live in the venv) and a
separate PO-token generation program written in Node.js/TypeScript (built
with `npm ci && npx tsc`, requires Node ≥ 20). A Python virtualenv only
manages the Python interpreter and pip packages — it has no concept of
Node/npm dependencies, so the generation script can't live "inside" `venv`
or `venv-sabr` in any meaningful sense; it has to exist outside either one.

The specific location, `~/bgutil-ytdlp-pot-provider` (home directory, not
the repo), isn't this project's convention — it's the plugin's own
hardcoded default lookup path. The Python side shells out to a script at
that fixed location automatically; putting it anywhere else would require
extra configuration to point the plugin at it.

Reference: `youtube-downloader-app/README.md` Installation step 4.

#### In plain English

Think of this PO-token helper as two separate tools glued together: a
small Python adapter that yt-dlp talks to directly, and a second helper
program that does the actual work of proving "this request is coming from
something that behaves like a real video app." That second helper isn't
written in Python — it's written in JavaScript, the language web browsers
use, because it needs to imitate what a browser does. A Python virtualenv
is a toolbox that only knows how to hold Python programs, so it has no
compartment for a JavaScript program at all — that one has to live
somewhere else, managed by its own separate toolchain (Node.js and npm,
JavaScript's equivalent of pip).

As for why it specifically lives in your home folder rather than inside
this project: that's simply where the helper's own author decided it
should always look. It's like a recipe that says "check the pantry"
instead of "check wherever you keep ingredients" — the program checks one
fixed spot by default, and if you kept the ingredient somewhere else,
you'd have to tell it exactly where to look instead.

### Live-stream fragment 403s ("Retrying fragment") vs. the PO-token 403

`livechat.py` auto-launches a separate `yt-dlp --live-from-start` process to
capture video while chat is polled (see `ytdownload/CLAUDE.md` → "Important
Context"). During that live capture you may see:

```text
Got error: HTTP Error 403: Forbidden. Retrying fragment
```

while the download keeps progressing. This is expected: live streams are
delivered as a sequence of short fragments, each with its own short-lived
signed URL that YouTube rotates as the broadcast continues. A fragment
request occasionally lands right as its URL is expiring/rotating and gets a
transient 403; yt-dlp's built-in per-fragment retry (`--fragment-retries`,
default 10) re-fetches it and almost always succeeds, which is why the
message doesn't stop the download.

This is unrelated to the permanent 403 documented in
[YouTube 403 Forbidden: missing PO token provider](programming_notes.md#youtube-403-forbidden-missing-po-token-provider)
— that one is a full-file 403 on non-live downloads through
`main.py`/`downloader.py` (missing PO token, or YouTube's per-URL data cap on
VPN-exit IPs) that does not self-heal via retry; the live-capture command
here is a bare CLI call, not routed through that PO-token setup at all.

**When to worry:** if retries stop succeeding, the download stalls, or the
final file is truncated/corrupted — that points to something more
persistent (the stream actually ending, or the VPN IP-reputation cap from
the linked entry, if it happens to apply to the formats picked here).

#### In plain English

Think of a live stream as a delivery arriving in a long series of small
boxes instead of one big package, each box addressed with a shipping label
that's only valid for a few seconds before a new one has to be printed.
Every so often, a box shows up at your door just as its label is expiring,
and delivery is refused — but the courier immediately reprints the label
and tries again, so the box still arrives a moment later. That's what
"Retrying fragment" means: an expected, self-correcting hiccup in a live
delivery, not a sign that something is broken.

This is different from the other 403 problem in this project
([the PO-token one](programming_notes.md#youtube-403-forbidden-missing-po-token-provider)),
where the delivery truck itself gets turned away at the gate and never gets
back in — that one doesn't fix itself, and needed an actual gate pass (the
PO token) to solve.

### Downloading live videos

Always quote the URL in zsh — `?` is a glob wildcard and will cause "no matches found" without quotes.

- <https://superuser.com/questions/649635/zsh-says-no-matches-found-when-trying-to-download-video-with-youtube-dl>
- `yt-dlp 'https://www.youtube.com/watch?v=####'`

## Git

### SSH key & passphrase

[Git keeps asking me for my SSH key and passphrase](https://stackoverflow.com/questions/10032461/git-keeps-asking-me-for-my-ssh-key-passphrase)

> I created keys as instructed in the github tutorial, registered them with github, and tried using ssh-agent explicitly — yet git continues to ask me for my passphrase every time I try to do a pull or a push.
>
> What could be the cause?
>
> ---
>
> Once you have started the SSH agent with:
>
> `eval $(ssh-agent)`
>
> Do either:
>
> To add your private key to it:
>
> `ssh-add`
>
> This will ask you your passphrase just once, and then you should be allowed to push, provided that you uploaded the public key to Github.
> To add and save your key permanently on macOS:
>
> `ssh-add -K`
>
> This will persist it after you close and re-open it by storing it in user's keychain.
>
> If you see a warning about deprecated flags, try the new variant:
>
> `ssh-add --apple-use-keychain`
>
> To add and save your key permanently on Ubuntu (or equivalent):
>
> `ssh-add ~/.ssh/id_rsa`

### Git stash

Git stash is a command that saves the current state of your working directory and index in a temporary stash area. This can be useful if you want to save your work in progress and switch to another branch, or if you want to experiment with some changes without affecting your current working directory.

To use git stash, simply run the following command:

```zsh
git stash
```

This will save the current state of your working directory and index in a temporary stash area. You can then switch to another branch or experiment with some changes. To restore the changes from the stash, run the following command:

```zsh
git stash pop
```

This will restore the changes from the most recent stash. If you want to restore a specific stash, you can use the following command:

```zsh
git stash apply <stash_id>
```

where `<stash_id>` is the ID of the stash you want to apply.

Source: *Google search*

To see what an old stash holds before deciding whether to keep it:

```zsh
git stash list                  # every stash, with the commit it was made on
git stash show -p 'stash@{0}'   # the exact lines the newest stash would change
git stash drop 'stash@{0}'      # delete that stash; its changes are lost
```

The quotes matter in zsh, which otherwise tries to interpret the braces.

### Staged files, unreferenced objects and `git gc`

`git add <file>` does more than mark a file for the next commit. It compresses the file's contents and writes them into `.git/objects/` straight away. Git calls each stored item an *object*.

An object is *referenced* (or *reachable*) when something leads to it: a commit on a branch, a tag, a stash, or the list of staged files. If a file is staged and then unstaged without a commit, or a commit is abandoned, the object stays in `.git` with nothing leading to it. It is then *unreferenced* (`git fsck` says *unreachable* or *dangling*).

What happens to unreferenced objects:

- `git push` and `git clone` only transfer referenced objects, so they never leave the computer.
- Git's automatic clean-up (`git gc`, run now and then by other commands) deletes them only when they are more than two weeks old and stored as separate files. One that has been bundled into a *pack file* with other objects can stay for a long time.
- `git gc --prune=now` repacks everything and deletes every unreferenced object, whatever its age. It cannot be undone.

Useful commands:

```zsh
git count-objects -vH                    # how much space Git's storage uses
git fsck --unreachable                   # list objects nothing refers to
git cat-file -s <object ID>              # size of one object in bytes
git cat-file blob <object ID> > <file>   # save an object's contents as a normal file
git gc --prune=now                       # delete all unreferenced objects (permanent)
```

Before `git gc --prune=now`, save out anything worth keeping and check `git stash list`. A worked case is in [Local Git folder was 749 MB](programming_notes.md#local-git-folder-was-749-mb-a-staged-video-that-was-never-committed).

**What `git fsck` does.** The name is short for "file system check". It reads every object in `.git` and confirms that each one is undamaged (its contents still match its ID), that everything a commit points to exists, and that every branch and tag name is valid and points at a real object. It only reports. It changes nothing unless given extra options. With `--unreachable` it also lists unreferenced objects. No output and an exit status of 0 mean the repo is sound.

**A common false alarm on macOS.** When a folder is opened in Finder, macOS may leave a hidden `.DS_Store` file in it, holding the window's view settings. If that happens inside `.git/refs/`, where Git expects one small file per branch, `git fsck` reports:

```txt
error: refs/.DS_Store: badRefName: invalid refname format
error: refs/.DS_Store: badRefContent:
```

Git is saying "this file is in the branch folder, but its name can't be a branch name and its contents aren't a commit ID". The repo's own data is fine, and everyday commands (`git status`, `git branch`, `git pull`) ignore the file. The cost is that `git fsck` exits with an error status, which can hide a real problem. Deleting the file is safe, because Git never created or used it:

```zsh
find .git -name '.DS_Store'            # list them first
find .git -name '.DS_Store' -delete    # then remove them
git fsck                               # should now print nothing
```

They only come back if `.git` is browsed in Finder again. Having `.DS_Store` in `.gitignore` does not prevent this, because ignore rules cover working files, not the inside of `.git` (see [What the `.git` folder holds](#what-the-git-folder-holds)).

#### In plain English

Git has a storeroom, and `git add` puts a copy of the file on a shelf there immediately. A commit is a label that points to items on the shelves. If you put something on a shelf and never label it, it stays there unseen. Git sweeps out unlabelled items occasionally, but it can miss ones that got boxed up with other things. `git gc --prune=now` is the instruction "empty out everything without a label, today".

`git fsck` is a stocktake: it walks the shelves and checks that nothing is damaged and every label points at something real. A `.DS_Store` file in the label drawer is like a sticky note Finder left behind. The stocktaker flags it because it isn't a label, but nothing in the storeroom is wrong.

### What the `.git` folder holds

`.git` is a hidden folder at the top of the repo (the name starts with a dot, so Finder and `ls` hide it by default). It **is** the repository: every commit, every past version of every file, the branches and the settings. The files you see and edit next to it are one checked-out copy, called the *working tree*. Delete `.git` and the files remain but all history is gone. Delete the working files and `git restore .` brings them back from `.git`.

`git clone` creates it by downloading from GitHub. `git push` and `git pull` keep it in step with GitHub's copy.

The main items inside, as seen in this repo with `ls -A .git`:

| Item | What it holds |
| --- | --- |
| `objects/` | The contents: every version of every file, every folder listing and every commit, compressed. Usually bundled into a few *pack files* in `objects/pack/`. This is nearly all of the folder's size |
| `refs/` | Branches and tags. Each is a tiny file holding the ID of one commit. `refs/heads/` is local branches, `refs/remotes/` is the last known state of GitHub's branches |
| `packed-refs` | The same branch and tag information, combined into one file to save space. A branch can live here instead of in `refs/` |
| `HEAD` | One line saying which branch is checked out, such as `ref: refs/heads/main` |
| `index` | The staging area: the list of files that will go into the next commit. `git add` updates it |
| `config` | Settings for this repo only, such as the GitHub address (`origin`) |
| `logs/` | The *reflog*: a diary of where each branch has pointed. It is what makes many mistakes recoverable |
| `hooks/` | Optional scripts Git runs at set moments, such as before a commit. Only inactive samples here |
| `info/exclude` | Ignore patterns for this copy only, like a private `.gitignore` |
| `COMMIT_EDITMSG`, `FETCH_HEAD`, `ORIG_HEAD` | Small scratch files: the last commit message, what the last fetch brought in, and where a branch was before the last big move |

Things worth knowing:

- **Don't edit it by hand.** Use Git commands, which keep the pieces consistent.
- **It is never committed and `.gitignore` does not apply inside it.** `.gitignore` decides which *working* files Git tracks. Git does not track `.git` at all, so a stray file put there by another program (see the `.DS_Store` case under [Staged files, unreferenced objects and `git gc`](#staged-files-unreferenced-objects-and-git-gc)) is not prevented by an ignore rule.
- **It can hold things that were never committed,** such as staged-then-unstaged files and stashes.
- **It can hold private settings.** `config` may contain addresses, and a token if one was ever put into a remote URL. Don't share the folder.

#### In plain English

The project folder is a desk, and `.git` is the archive room behind it. The desk holds the current version of each paper. The archive holds every earlier version, a logbook of who changed what and when (the commits), and a set of bookmarks saying "the current version of this line of work is here" (the branches). When you switch branches, Git clears the desk and lays out a different set of papers from the archive.

### Sparse checkout and partial clone

Two separate Git features that are often used together to work with part of a repo. The commands for this repo are in the root README, under [Clone only the YouTube tools](../README.md#clone-only-the-youtube-tools).

- **Sparse checkout** controls which folders appear in the working directory. The repo is still the whole repo; the other folders are just not written to disk. In the default *cone* mode you name folders, and files at the top level of the repo are always included.
- **Partial clone** (`git clone --filter=blob:none`) controls what is downloaded. Git fetches the history (commits and folder listings) but not file contents, and then downloads contents only when it needs them, such as for the folders being checked out.

| Command | What it does |
| --- | --- |
| `git clone --sparse <url>` | Clone with only the top-level files on disk |
| `git sparse-checkout set <folder> ...` | Show exactly these folders (plus top-level files) |
| `git sparse-checkout add <folder>` | Show one more folder |
| `git sparse-checkout list` | Print the folders currently shown |
| `git sparse-checkout disable` | Show everything again |

Cone mode became the default for `git sparse-checkout set` in Git 2.37. On an older Git the same command can leave out the top-level files. That version number comes from Git's release notes and was not tested on an older Git here.

For a small repo, partial clone saves little. Its value grows with the size of the history.

#### In plain English

Think of the repo as a filing cabinet. Sparse checkout decides which drawers are put on your desk. Partial clone decides how much of the cabinet is shipped to you in the first place: you get the index cards for everything, and the actual papers only for the drawers you open.

### Find when a piece of text was added or removed: `git log -S`

`git log -S '<text>'` lists only the commits that changed how many times `<text>` appears in a file. Git calls this the *pickaxe*. A commit that adds the text (count goes up) or removes it (count goes down) is listed. A commit that only edits other lines around it is not. So the oldest commit in the list is when the text first appeared, and the newest is often when it was deleted.

```zsh
git log --format='%h %ad %s' --date=short -S 'test all scripts end-to-end' -- _doc/programming_reference.md
```

| Part | What it does |
| --- | --- |
| `-S '<text>'` | Keep only commits that changed the number of times this exact text appears. Quote it, since zsh would otherwise split it at spaces and treat `*` or `?` as wildcards |
| `-- <path>` | Look only at this file or folder. Leave it out to search the whole repo, which also finds the text after it moved to another file |
| `--format='%h %ad %s' --date=short` | One line per commit: short ID, date (`YYYY-MM-DD`), subject |
| `--all` | Search every branch, not just the current one |
| `-G '<regex>'` | A wider relative: any commit whose added or removed lines match the regular expression, even if the count didn't change |
| `git show <id>` | Then look at the commit itself, to see the text in context |

Things worth knowing:

- **Only commits count.** Text that exists only in uncommitted changes isn't found until it is committed. That includes the deletion that moved it somewhere else.
- **Moving text inside a file is invisible to `-S`,** because the count stays the same. Use `-G` for that, or `git log -L '/<start text>/,+5:<file>'`, which follows a range of lines through every commit that touched it.
- **Pick text that occurs once,** such as a heading. A common word matches too many commits to be useful.
- It's a good way to date an undated note or to-do, as was done when two to-do entries were moved out of this file in December 2026.

#### In plain English

Imagine every version of a document stacked up, oldest at the bottom. `git log -S` flips through the stack and stops only at the pages where a particular phrase appears or disappears, ignoring the rest. The first stop is when the phrase was written, and the last can be when it was taken out. It's like asking a librarian "when did this sentence first appear in the book?" instead of reading every edition.

### Split mixed changes in one file into separate commits

Sometimes two separate pieces of work end up uncommitted in the same files, and each should be its own commit (for example two release versions). `git add <file>` stages the whole file, so it can't separate them. Git has three ways to stage *part* of a file:

| Way | When to use it |
| --- | --- |
| `git add -p <file>` | In your own terminal. Git shows each changed section (a *hunk*) and asks `y` (stage), `n` (skip) or `s` (split it smaller). Easiest for a person. It needs a keyboard, so a tool that can't answer prompts (such as Claude Code) can't use it |
| VS Code's diff view | Select lines in the file's diff, right-click → **Stage Selected Ranges** |
| Stage a hand-built version of the file | Works with no prompts. Also handy when one hunk holds lines for both pieces of work, which `-p` can only split through its `e` option (edit the hunk by hand in a text editor). Described in this entry |

**Key idea: the staging area doesn't have to match the file on disk.** A commit is made from the staging area (the *index*), not from your files. Git can store any text as a file version and stage that version, leaving the file on disk alone. So for each mixed file you build "the file as it should be after commit 1", stage it, and commit. The full version stays on disk for commit 2.

**Steps.** Run them from the repo root. `<path>` is the file, `/tmp/v1.txt` (any spare location) holds the version for commit 1:

```zsh
git restore --staged <other files>                 # 1. unstage anything that belongs to commit 2
# 2. make /tmp/v1.txt: the last committed file plus only commit 1's changes
git show HEAD:<path> > /tmp/v1.txt                 #    start from the last committed version, then add commit 1's edits
h=$(git hash-object -w /tmp/v1.txt)                # 3. store it in git; prints its ID
git ls-files -s <path>                             # 4. check the file's mode: 100644 (normal) or 100755 (executable)
git update-index --cacheinfo "100644,$h,<path>"    # 5. stage that version (use the mode from step 4)
git add <files that belong only to commit 1>       # 6. stage whole files that aren't mixed
```

Step 2 can be done by hand in an editor, or by a script. Starting from the current file and removing commit 2's parts is often quicker than starting from `HEAD` and adding commit 1's.

**Check before committing.** The file on disk now differs from what's staged, so check the staged copy itself:

| Command | What it shows |
| --- | --- |
| `git status --short` | `MM` next to a file: some of its changes are staged, the rest aren't. Expected for each mixed file |
| `git diff --cached` | Exactly what commit 1 will contain |
| `git diff` | What's left over for commit 2 |
| `git show :<path>` | The whole staged file (`:` alone means "the staged version") |
| `git diff --cached \| grep -i -E '<words only commit 2 uses>'` | No output (exit status `1`) means none of commit 2 leaked in |

For code, also check that the staged version still runs on its own, for example `git show :<file>.py | python -c "import sys, ast; ast.parse(sys.stdin.read())"` to check the syntax. A hand-built file is also easy to end with one blank line too many or too few, which markdownlint flags (MD012, MD047).

**Then:** `git commit` makes commit 1. `git add` the remaining files (the versions on disk, which hold both pieces of work) and commit again for commit 2. Your files on disk never changed, so nothing can be lost along the way.

This was used to commit youtube-downloader-app 2.9.0 and 2.10.0 separately in December 2026. Six files held changes for both. Hunks were sorted with a word filter (2.10.0's changes all mentioned dedupe, "plain text" and similar), and three files where one hunk held both versions were built by hand.

#### In plain English

Think of a commit as a photo of the project, and the staging area as the set arranged in front of the camera. Normally you arrange the set to match your desk exactly. But you can also arrange a different set, "the desk as it looked before the second job was started", take the photo, then put the real desk in front of the camera and take a second photo. The desk itself is never touched, so nothing gets lost. The checks are you looking through the viewfinder before you press the button.

## Programming notes & links

- I don't know why I get this error in the console when I run `dice_roles.py`, But I think it's something I can ignore. [1](https://stackoverflow.com/questions/7196197/catransaction-synchronize-called-within-transaction) [2](https://github.com/spyder-ide/spyder/issues/20444)

  ```text
  +[CATransaction synchronize] called within transaction
  ```

- [Pyplot tutorial](https://matplotlib.org/stable/tutorials/introductory/pyplot.html) - something to read later.
- Had some trouble setting the environment variable using the `.env` file. [3](https://stackoverflow.com/questions/40728259/updated-environment-variable-but-os-getenv-keeps-returning-none) [4](https://www.php.net/manual/en/function.getenv.php) [5](https://able.bio/rhett/how-to-set-and-get-environment-variables-in-python--274rgt5) [6](https://stackoverflow.com/questions/19331497/set-environment-variables-from-file-of-key-value-pairs)
  - I had this issue before and solved it with `load_dotenv()`. [7](https://pypi.org/project/python-dotenv/)
    - But I still can't figure out why `os.getenv` doesn't just work.
- [The twelve-factor app](https://12factor.net/) - mentioned in the [python-dotenv](https://pypi.org/project/python-dotenv/) doc. It's a methodology for building Software as a service (SaaS) apps.
- [Format JSON in VSCode](https://code.visualstudio.com/docs/editor/codebasics#_formatting) - I got some JSON errors back and wanted to read it better so I wanted to know how to format JSON in VSCode.
  - This ended up not working for the initial error as it wasn't properly formatted, so I had to do it manually, but subsequent JSON was properly formatted and this did help.
  - Basically, used the Command Palette (⇧⌘P) and chose Format Selection.
- [requests](https://pypi.org/project/requests/) - doc for the python HTTP requests library, which makes it easy to send requests in python.
- [MediaWiki API help](https://en.wikipedia.org/w/api.php).
- [Jump Start Solution guides](https://cloud.google.com/architecture/all-jss-guides) - "Cloud Architecture Center - Discover reference architectures, guidance, and best practices for building or migrating your workloads on Google Cloud."
- I included `pip>=23.0.1` in my requirements.txt file as I kept getting a note that I had an earlier version. But I still get the note, even when I add this.
- Run `pip list` to [list installed packages](packages.txt).
- [Is there a command to undo git?](https://stackoverflow.com/questions/3212459/is-there-a-command-to-undo-git-init) `rm -rf .git`
- [Adding locally hosted code to github](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
- [Is there a better guide to using yt-dlp with Python?](https://www.reddit.com/r/youtubedl/comments/skgjon/is_there_a_better_guide_to_using_ytdlp_with_python/) [comment](https://www.reddit.com/r/youtubedl/comments/skgjon/comment/hvl1xcg/?utm_source=reddit&utm_medium=web2x&context=3) lists locations of [`YoutubeDL` class](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/YoutubeDL.py#L191) and [YT-DLP CLI](https://github.com/yt-dlp/yt-dlp#embedding-yt-dlp) usage.

## Python & pip

### pip upgrading packages

- Instructions from: <https://www.activestate.com/resources/quick-reads/how-to-update-all-python-packages/>
- In a requirements file, "unpinned packages are typically denoted by >=, which indicates that the package can be replaced by a later version."
- get list of outdated packages: `pip list --outdated`
- output packages `pip freeze > requirements.txt`
- Edit requirements.txt, and replace all '==' with '>='.
- Upgrade outdated packages: `pip install -r requirements.txt --upgrade`

### Testing APIs

- [rapidapi.com](https://rapidapi.com/hub)
- [api-ninjas.com](https://api-ninjas.com/)

### `os.rename` replaces an empty folder without an error

Found on 2026-12-02 while writing `youtube-study/organize/rename_outputs.py`, which renames folders. Tested on this Mac with Python 3.14.

What `os.rename(old, new)` does when `new` already exists, on macOS and Linux:

| `old` is | `new` is | Result |
| --- | --- | --- |
| a folder | an **empty** folder | No error. The empty folder is removed and `old` takes its name. |
| a folder | a folder with something in it | `OSError: Directory not empty`. Nothing changes. |
| a file | a file | No error. The existing file is replaced, and its contents are gone. |

`Path.rename()` from `pathlib` behaves the same way, because it calls `os.rename`. Python's documentation says so, but the function name suggests it only renames. Windows differs: there, `os.rename` raises `FileExistsError` whenever the target exists.

Why it matters: a rename that meets an existing name can remove something without any message. An empty folder may look like nothing to lose, but it can be a placeholder someone made on purpose, and a script that reports "renamed" would give no sign that a folder had disappeared.

So `rename_outputs.py` checks first and treats an existing target as a failure:

```python
if new.exists():
    raise FileExistsError("target already exists")
old.rename(new)
```

This check is not airtight. Another program could create the target in the instant between the check and the rename. For a tool run by hand on personal folders that risk is small enough to accept. The undo step has the same check, so it refuses to rename a folder back when the original name is in use again.

For files, where replacing is sometimes wanted, `os.replace()` says so in its name and behaves the same on every system. Use `os.rename` only when the target is known not to exist.

#### In plain English

Renaming a folder to a name that is already taken sounds as if it should fail. On a Mac it fails only if the folder already holding that name has something in it. If that folder is empty, the computer quietly throws it away and gives its name to the other one. With files it is blunter: the old file with that name is simply replaced.

It is like moving a label onto a box that sits on a shelf spot marked with the same label. If the spot holds a full box, you are stopped. If it holds an empty box, the empty box is binned without anyone being told.

The folder-renaming tool therefore looks before it moves anything. If the new name is already in use, it leaves both folders alone and reports the problem.

### Default values: one named constant, used everywhere

Found on 2026-12-14 while adding `--model`, `--language` and `--chunk` to `ytdownload/captions.py`. A *default* is the value a program uses when the user doesn't choose one.

**Before (captions 1.4.0):** each default was typed out as a plain value wherever it was needed. The language default `en` appeared in three places:

```python
def __init__(self, model_size: str = "base", language: str = "en", chunk_duration: int = 10):
    ...

language = input("Enter language code [en]: ").strip().lower() or "en"
```

**After (captions 1.5.0):** the value is written once, near the top of the file, and given a name. Every other place uses the name:

```python
DEFAULT_LANGUAGE = "en"

def __init__(self, ..., language: str = DEFAULT_LANGUAGE, ...):
    ...

parser.add_argument("--language", default=DEFAULT_LANGUAGE,
                    help="Language code of the speech (default %(default)s).")

input(f"Enter language code [{args.language}]: ")
```

**What is different:**

| | Plain values in several places | One named constant |
| --- | --- | --- |
| To change the default | Find and edit every copy | Edit one line |
| If one copy is missed | The script disagrees with itself: the question says `[en]` but pressing Enter gives something else | Can't happen: there is one copy |
| Reading the code | `10` could mean anything | `DEFAULT_CHUNK_SECONDS` says what it is |
| Does the program run differently? | No | No |

The last row matters: this is a change for the people who read and edit the code. The user of the script sees the same behaviour.

**Is this common?** Yes, it is one of the most widely followed habits in programming.

- A plain value with no explanation is called a *magic number* (or magic string), because a reader can't tell where it came from or what else depends on it. Replacing it with a named constant is the standard cure.
- Python's style guide (PEP 8) sets the convention used here: constants are written in capital letters with underscores, at the top of the file.
- This repo already did it elsewhere. `ytdownload/livechat.py` has `DEFAULT_EXPECTED_HOURS` and `DEFAULT_DAILY_QUOTA`.
- It is the same idea as the repo's doc rule "one home for each fact", applied to code.

**A related choice: should an option's default be the real value, or "nothing"?** `argparse` is Python's standard module for reading command-line options, and each option takes a `default`. There are two ways to set it:

```python
parser.add_argument("--language", default=DEFAULT_LANGUAGE)   # 1. the real value
parser.add_argument("--language", default=None)               # 2. "nothing was typed"
```

- **Use the real value (1) in most cases.** The value is ready to use, and `%(default)s` in the help text prints it, so `--help` always shows the true default.
- **`None` (2) is only for when the program must know whether the user typed the option.** `None` then acts as a marker meaning "not typed" (programmers call such a marker a *sentinel*). Example: a setting that can also come from a settings file, where a typed option should win over the file and an untyped one should not.
- **What happened here:** the first plan for `captions.py` used `None`, to skip the question for any option that had been typed. The final design asks every question and shows the option's value in brackets, so it never needs to know whether the option was typed, and the real value is simpler.

#### In plain English (default values)

**Named constants.** A café serves "medium" when you don't say a size. Suppose "medium" is printed on the menu, on the till, and on a sign by the door. The day the owner changes the standard size to "large", all three must be changed, and if the sign is forgotten, customers are told one thing and served another. Now suppose the three places say "see the board" and the size is written once, on the board. One change, and nothing can disagree. `DEFAULT_LANGUAGE` is the board.

**Real value or "nothing".** On an order form, the size box can come already filled in with "medium", or it can be left empty for the staff to work out later. Already filled in is simpler, and the customer can see what they'll get. An empty box is only worth it when the staff need to know whether you actually chose, for example because a regular customer's saved preference should apply only when the box was left alone.

### A shared package: ytcommon and pip install -e

Added on 2026-12-15, when the free disk space check was needed in three places: `youtube-downloader-app/src/main.py` and `kick_vod_downloader.py`, `ytdownload/livechat.py` and `ytdownload/captions.py`. These scripts live in different folders and are each run directly, so none of them can simply `import` a file from another's folder.

**The setup:**

- `ytcommon/` at the repo root holds the shared code (`ytcommon/disk.py`), with an `__init__.py` that makes the folder a Python *package*.
- `pyproject.toml` at the repo root describes that package to pip. It lists `packages = ["ytcommon"]` by name. Without the list, setuptools would try to discover packages by itself and could pick up other folders in the repo.
- `pip install -e .` (run once, from the repo root, with the venv active) registers the package in `venv/`. After that, `from ytcommon.disk import require_free_space` works in any script, whichever folder it is run from.

**Why the name has no hyphen.** `import` takes a Python name: letters, digits and `_`. Python reads `import yt-common` as "yt minus common", which is a syntax error. So the folder is `ytcommon` (`yt_common` would also work).

**What `-e` (editable) does.** A normal `pip install .` copies the package into the venv, so later edits to `ytcommon/` wouldn't take effect until it was installed again. `-e` puts a pointer to the folder in the venv instead, so the venv always uses the current files. pip also writes a `ytcommon.egg-info/` folder of install details next to the code. It is rebuilt by each install, so `.gitignore` leaves it out (`*.egg-info/`).

**Why not `sys.path.insert()`.** A script can add a folder to Python's search path at the top (`sys.path.insert(0, "../..")`). That works, but it depends on where the script sits relative to the shared folder, it breaks without warning when a file moves, and it hides the dependency inside each script. The installed package resolves the same way from anywhere and is set up in one place. A planned follow-up is to move `livechat_to_csv.py`, `vtt_to_text.py` and `extract_comments.py` into the same package, so `youtube-study/` can use them without keeping a second copy.

**If it isn't installed,** the scripts stop at start-up with `ModuleNotFoundError: No module named 'ytcommon'`. The fix is the one-time `pip install -e .` from the root README's setup. A fresh venv needs it again.

**Does `pyproject.toml` publish the package?** No. Asked on 2026-12-15. The file only describes the package; `pip install -e .` registers it in the local `venv/` and uploads nothing.

- **Publishing is separate and deliberate.** Putting a package on PyPI, the public index `pip install <name>` downloads from, takes a PyPI account and API token, a build (`python -m build`) and an upload (`twine upload dist/*`). Nothing in the repo does any of that.
- **A guard against doing it by mistake.** `pyproject.toml` lists the classifier `Private :: Do Not Upload`. Classifiers are standard labels describing a package; PyPI refuses any upload that carries this one.
- **Public anyway, as code.** The repo is public on GitHub, so `ytcommon/` can be read, and installed with `pip install git+https://…`, like any other file in it. It holds no private data.
- **The name isn't reserved.** A different package called `ytcommon` could exist on PyPI, and `pip install ytcommon` would fetch that one. The setup never asks for it by name: it installs from the folder (`pip install -e .`), and `requirements.txt` doesn't list it.

#### In plain English (shared package)

Three workshops need the same measuring tape. Copying it three times means three tapes to keep accurate. Telling each workshop "walk two doors down and look in the left drawer" works until someone moves a drawer. Instead, the tape goes on a shared shelf, and `pip install -e .` puts the shelf in the building's directory. Every workshop asks for "the ytcommon tape" by name and gets the same one, and because the directory points at the shelf (not a copy), sharpening the tape once fixes it for everyone.

The building's directory is private. Listing the shelf in it doesn't put the tape in a shop: selling it would mean packing it, taking it to the shop and signing it in. The "Do Not Upload" label is a sticker on the tape that the shop checks at the counter and refuses.

### The walrus operator `:=` (assignment expression)

Came up on 2026-12-15, while adding the free disk space check to `youtube-downloader-app/src/main.py`. A first draft used `:=`, and Pylance reported the variable it made as "not accessed", so it was taken out again.

**What it is.** `name := value` stores a value in a variable *and* gives that value back, so it can sit inside a larger expression such as an `if` or `while` test. A plain `=` can't do that: `=` is a statement on its own line, and `if x = 5:` is a syntax error. The operator was added in Python 3.8 (PEP 572) and is nicknamed the walrus because `:=` looks like a walrus's eyes and tusks lying on its side.

```python
# Without it: compute, store, then test, on separate lines
m = re.search(r"kick\.com/([^/?#]+)", url)
if m:
    return f"kick_{m.group(1)}"

# With it: store and test in one line
if m := re.search(r"kick\.com/([^/?#]+)", url):
    return f"kick_{m.group(1)}"
```

**Where it helps:** when a value is computed for a test and then used again inside the block.

- **A regex match,** as in the example: test whether it matched, then read its groups.
- **A loop that reads until there is nothing left:** `while chunk := f.read(4096): process(chunk)`. Without it, the read has to be written twice, once before the loop and once at the end of it.
- **A list comprehension that would otherwise call a function twice:** `[y for x in data if (y := clean(x))]` keeps each cleaned value that isn't empty, calling `clean()` once per item.

**Where it doesn't:** when the stored value is never used again. The draft in `main.py` was:

```python
if expects_video_download := not (metadata_only or transcript_only or comments_only):
    need_gb, what = MIN_VIDEO_FREE_GB, "a video download"
else:
    need_gb, what = MIN_TEXT_FREE_GB, "this download"
```

Nothing read `expects_video_download` afterwards, so the name only made the line longer and suggested the value mattered later. The plain test says the same thing:

```python
if metadata_only or transcript_only or comments_only:
    need_gb, what = MIN_TEXT_FREE_GB, "this download"
else:
    need_gb, what = MIN_VIDEO_FREE_GB, "a video download"
```

**Things to know:**

- **Brackets are often needed.** `:=` binds more loosely than almost everything else, so `if n := len(items) > 10:` stores `True` or `False` (the result of the comparison), not the length. Write `if (n := len(items)) > 10:`.
- **The variable stays after the `if` or loop,** like any other variable in the function. Only inside a list comprehension does it behave unusually: it is set in the surrounding function, not just inside the comprehension.
- **Style:** use it when it removes a repeated call or a repeated line, not just to save one line. The repo uses it rarely, and a reader who hasn't met it may find the plain version easier.

#### In plain English (walrus operator)

Normally you write a number on a sticky note first and then ask "is it over 10?" in a second step. The walrus lets you write the note and ask the question in the same breath: "write down the length, and is it over 10?". That is handy when you will look at the note again right after. If nobody ever reads the note, writing it was wasted effort, and the plain question is clearer.

## Shell (zsh)

### Shortening a long script path with a variable (`$KCA`)

The [Kick chat walkthrough](../youtube-study/analysis/README.md#walkthrough-analysing-a-kick-chat) runs `kick-csv-analysis.py` from inside a `kick_outputN/` folder, several directories away from where the script lives. Instead of typing the full path each time, it saves the path in a shell variable once:

```zsh
cd /path/to/babel_lib                                   # must be the repo root
KCA="$PWD/youtube-study/analysis/kick-csv-analysis.py"  # save the path
cd youtube-downloader-app/src/kick_outputN              # go anywhere
python "$KCA" *_chat.csv --filter filtered              # use it
```

How it works:

- **Assignment:** `NAME=value`, with **no spaces around `=`**. `KCA = "…"` would make zsh try to run a command called `KCA`.
- **`$PWD` is expanded once, at assignment.** `$PWD` holds the current directory, so the variable stores an absolute path such as `/Users/<you>/…/kick-csv-analysis.py`. After that it no longer depends on where you are, which is why it still works after `cd`. Run the assignment from the repo root, or the path will point at the wrong place.
- **Use it as `"$KCA"`, in double quotes.** The shell replaces `$KCA` with its value before `python` starts, so Python just sees the full path. The quotes keep the path in one piece if it contains spaces. zsh would actually manage without them, because it doesn't split variables on spaces by default, but bash would split it, so quoting works in both.
- **Lifetime:** it's a plain shell variable, so it exists only in that terminal tab until you close it. A new tab starts without it: `echo "$KCA"` prints an empty line, and `python "$KCA"` becomes `python ""`. Python treats the empty name as the current folder and fails with the confusing `can't find '__main__' module in '<current folder>'`. If you see that error, the variable is unset. Run the assignment again in each new tab. It isn't `export`ed, and doesn't need to be, because the shell fills in the value before Python starts, so Python never has to look the variable up.
- **To make it permanent**, put the line in `~/.zshrc` with the absolute path written out (`$PWD` there would be wherever new terminals start). Or define an alias that includes `python`: `alias kca='python /path/to/babel_lib/youtube-study/analysis/kick-csv-analysis.py'`, then run `kca *_chat.csv …`. The walkthrough uses a per-session variable because it doesn't touch your shell config.

**Why the name `KCA`:** it's the initials of **K**ick-**C**SV-**A**nalysis, three letters that are quick to type. It's uppercase so it stands out in a command as "this is a variable", the same as `PWD` or `HOME`. Before using it, I checked that nothing on this machine already uses `KCA` or `kca` as a variable, alias or command. The trade-offs:

- It's cryptic until it's explained, which is why the walkthrough defines it right before first use. `KICK_ANALYSIS` would be clearer but longer to type.
- By convention, uppercase names are mostly used for system and environment variables (`PATH`, `HOME`). Lowercase (`kca`) is the safer choice for personal variables in a long-lived config such as `~/.zshrc`. For a one-off in a single terminal session, the clearer visual signal won.

#### In plain English

A variable is a nickname for something long. It's like saving a phone number as a contact, "Mom", so you don't have to dial all ten digits every time. Here, `KCA` is the contact name and the long file location is the number. Writing `"$KCA"` (the `$` means "look up this nickname") tells the terminal to swap in the full location before it runs the command.

Three things to know:

- **Set it from the right place.** The nickname is built from the folder you're in when you create it, so create it from the project's main folder.
- **It's forgotten when the window closes.** Each new terminal window or tab starts with a blank memory, so you set the nickname again. To make it permanent, it can go in the terminal's startup settings file (`~/.zshrc`).
- **Keep the quotes.** They make sure that if a folder name contains a space, the terminal treats the whole location as one item instead of breaking it into pieces.

The name is just the initials of **K**ick **C**SV **A**nalysis, written in capitals so it's easy to spot as a nickname in a command.

### A command stored in a variable: zsh doesn't split it into words

Found on 2026-12-02 while testing `rename_outputs.py`. To avoid retyping a long command, a test saved the program and its script in one variable:

```zsh
P="/path/to/venv/bin/python /path/to/rename_outputs.py"
$P vids
```

zsh answered `no such file or directory: /path/to/venv/bin/python /path/to/rename_outputs.py` (exit status 127), and nothing ran.

**Cause:** bash splits the value of an unquoted variable at its spaces, so `$P` becomes two words: the program and its first argument. zsh does not split (its `SH_WORD_SPLIT` option is off by default). It keeps the value as one word, so it looked for a single program whose name was the whole string, space included. A shorter example gives `command not found: echo one two`:

```zsh
P="echo one two"
$P          # bash prints "one two"; zsh looks for a program named "echo one two"
```

zsh's behaviour is the safer design. It is the reason a path with a space in it survives unquoted in zsh, as noted in [Shortening a long script path with a variable (`$KCA`)](#shortening-a-long-script-path-with-a-variable-kca). That entry's variable works because it holds one thing, a path. The trouble starts only when a variable holds a command plus arguments.

**What to use:**

- **A function** (works in zsh and in bash 3.2). `"$@"` passes on whatever arguments the function is given:

  ```zsh
  P() { /path/to/venv/bin/python /path/to/rename_outputs.py "$@"; }
  P vids --apply
  ```

- **An array**, one item per word: `P=(python /path/to/script.py)`, run as `"${P[@]}" vids`.
- **`${=P}`** asks zsh to split this one variable. It is zsh-only, and it splits at every space, so a path containing a space breaks.

**It also hid results at first.** The failed command was followed by checks that ran anyway: a `diff` reported the folders unchanged, which was true only because the tool had not run at all. The exit status (`exit=127`) and the shell's error line showed what had happened. This is the case described in [A check only counts if it ran](#a-check-only-counts-if-it-ran).

**In this repo:** commands typed in the terminal run in zsh, so use a function. Script files that start with `#!/bin/bash`, such as `dir_compare/dir_compare.sh`, run in bash and follow bash's rules.

**The same trap with a list of files (2026-12-07).** A private-details scan saved the changed files in a variable and searched them:

```zsh
F="$(git diff --name-only) extra.md"
grep -n -E "<pattern>" $F
```

grep got one argument, the whole list, and answered `No such file or directory` for a file whose name was all the names joined together. Its exit status was `2`. Nothing was searched. What works and what doesn't, tested in zsh on this Mac:

| How the list is passed | No match | File not found |
| --- | --- | --- |
| `grep … $F` (variable) | `2`: nothing searched, the list is read as one name | `2` |
| `grep … $(git diff --name-only)` | `1` | `2` |
| `git diff --name-only \| xargs grep …` | `1` | `1` |

- **Use `$(...)`.** zsh does split the output of a command substitution into words (at spaces and newlines), so grep receives one argument per file, and its exit status keeps its meaning: `0` found, `1` none, `2` error. File names in this repo have no spaces; a name with a space would be split in two.
- **Don't use `| xargs grep` for a check.** It passes the files correctly, but macOS `xargs` returns `1` whenever the command it ran failed in any way, so "nothing found" and "a file was missing" look the same. A broken scan then reads as clean.

#### Walkthrough: three ways to hand grep a list of files

**What grep needs.** In `grep -n hello a.md b.md`, everything after the command name is an *argument*: `-n`, `hello`, `a.md`, `b.md`. grep treats each argument after the pattern as one file name. It never splits an argument itself, so the question is how many arguments the shell gives it. The shell decides that before grep starts.

**Where the list comes from.** `git diff --name-only` prints the changed files, one per line. The three spellings below differ only in how that printed list becomes arguments.

**1. A variable: `F="$(git diff --name-only)"`, then `grep … $F`.** The assignment stores the whole printout, newlines included, as one piece of text. Then, when you write `$F`, zsh pastes that text back as **one** argument (see the start of this entry: zsh doesn't split variables). grep looks for a single file whose name is the entire list, can't open it, and exits with `2`. No file is searched. The quotes in the assignment aren't the cause: the value would be stored as one piece without them too. The problem is at the point of use.

**2. Command substitution: `grep … $(git diff --name-only)`.** `$(...)` means "run the command inside, and put whatever it prints right here, on this command line". When it is **not** in quotes, zsh splits that printout at spaces and newlines, so each file name becomes its own argument. Variables and command substitution follow different rules in zsh: a variable is never split, command output is. Only grep runs, so the exit status you read is grep's own: `0` found, `1` searched and found nothing, `2` couldn't read something. Two limits:

- A file name containing a space is split in two. This repo's file names have none.
- `"$(...)"` **in quotes** is kept as one piece, which brings back the problem from spelling 1.

**3. A pipe to xargs: `git diff --name-only | xargs grep …`.** The pipe (`|`) sends the printout to `xargs` as input text. `xargs` reads that text, splits it into names, and runs grep with them as arguments. With a very long list, it can run grep several times. The files are passed correctly. The catch is the exit status: what you read afterwards is `xargs`'s, not grep's. `xargs` only reports that the command it ran failed, and on macOS it turns grep's `1` (found nothing) and grep's `2` (couldn't read a file) into the same `1`. Pipes in general have a related problem, described in [A pipeline's exit status is the last command's](#a-pipelines-exit-status-is-the-last-commands).

**How to tell that a check ran.** Put `echo "exit=$?"` straight after the command, with no pipe after it, and read the number. Also read every error line: a `No such file or directory` means part of the check didn't run, whatever the exit status says.

**Try it yourself.** Paste this into Terminal (zsh). It makes a temporary folder with two small files. The comment on each line gives the exit status it printed when tested on 2026-12-07:

```zsh
cd "$(mktemp -d)"
printf 'hello\n' > a.md; printf 'world\n' > b.md
F="a.md b.md"
grep -n hello $F;                              echo "exit=$?"   # 2: no file named "a.md b.md"
grep -n hello $(printf 'a.md\nb.md\n');        echo "exit=$?"   # 0: found in a.md
grep -n zzz   $(printf 'a.md\nb.md\n');        echo "exit=$?"   # 1: searched both, found nothing
grep -n zzz   $(printf 'a.md\nnope.md\n');     echo "exit=$?"   # 2: nope.md is missing
printf 'a.md\nnope.md\n' | xargs grep -n zzz;  echo "exit=$?"   # 1: looks the same as "found nothing"
```

`printf 'a.md\nb.md\n'` prints the two names on separate lines, just as `git diff --name-only` would. The last two lines run the same broken search, but the error status (`2`) disappears when it goes through `xargs`.

#### In plain English

A shell variable is a nickname for some text. The question is what happens when the text has spaces in it and you use the nickname as a command.

bash, the older shell, cuts the text into separate words at each space. So a nickname for "python my_script.py" is read as "run python, and give it my_script.py". zsh, the Mac's default, keeps the text in one piece. It looks for a single program whose full name is "python my_script.py", finds none, and stops.

It is like an address-book entry that says "Anna and Ben". One phone reads it as two people and calls both. The other looks for one person named "Anna and Ben" and reports that there is no such contact.

The fix is to save the command as a small named recipe (a function) instead of a nickname for text. A recipe keeps its steps separate, and both shells read it the same way.

The same thing happens with a list of files. Asked to search "a.md b.md", zsh looks for one file with that whole name and finds nothing to search. Writing the list as `$(...)` makes zsh hand over each name separately. A third way, `xargs`, also hands them over separately, but on a Mac it gives the same "nothing found" answer whether the search found nothing or couldn't open a file. That's a smoke detector that stays quiet both when there's no fire and when its battery is dead.

### A pipeline's exit status is the last command's

Every command ends with an *exit status*: a number where `0` means success and anything else means failure. The shell stores the most recent one in `$?`.

A *pipe* (`|`) feeds one command's output into the next, as in `git fsck | tail -3` ("run the check, show only the last three lines"). The catch: after a pipeline, `$?` is the status of the **last** command only. `tail` nearly always succeeds, so the result looks like success whatever the first command did.

Tested in zsh on this Mac, using `false`, a command that does nothing except fail:

| Command | `$?` afterwards |
| --- | --- |
| `false` | `1` (failure, as expected) |
| `false \| tail -1` | `0` (the failure is hidden) |
| `setopt pipefail; false \| tail -1` | `1` (the failure shows) |

Ways to get the real status:

- **Don't pipe when the status matters.** Run the command alone and read `$?`.
- **Read every status.** zsh keeps them in `$pipestatus` (prints `1 0` for the example). bash uses `${PIPESTATUS[0]}` for the first command.
- **`setopt pipefail`** (zsh) or `set -o pipefail` (bash) makes a pipeline fail if any command in it fails.

This is how a `git fsck` that exited with an error was first read as clean on 2026-12-03: its output had been piped through `tail`. It is one of the cases under [A check only counts if it ran](#a-check-only-counts-if-it-ran).

#### In plain English

Picture a relay race where only the last runner reports at the finish line. If the first runner fell over but the last one jogged in fine, the report says "all good". A pipe works the same way: the shell asks only the last command how things went. To know about the earlier ones, ask each runner separately.

### Rename or delete many files safely in zsh

Renaming or deleting dozens of files is quick to do and tedious to undo, because the shell has no undo and `rm` skips the Trash. The safe pattern is the same each time: **dry run first, never overwrite, and delete a copy only once it is proven identical.** It was used to tidy the leftover `<title>_deduped.txt` transcripts after youtube-downloader-app 2.10.0 stopped writing them: copies whose original had been deleted were renamed to `<title>.txt`, and copies identical to their `.txt` were deleted.

Each block has the same shape: go into the folder, run the dry run and read what it prints, run the real line only if the list looks right, then go back. Copy the block, change `<folder>` and the `_old.txt` pattern, and run it one line at a time.

**Rename by pattern with `zmv`,** a renaming tool that ships with zsh but is off until loaded:

```zsh
cd <folder>
autoload -U zmv
zmv -n '(*)_old.txt' '$1.txt'   # dry run: prints each "mv old new", changes nothing
zmv    '(*)_old.txt' '$1.txt'   # real
cd -
```

`(*)` captures the part of the name the pattern doesn't spell out, and `$1` puts it back. Keep both patterns in single quotes so zsh hands them to `zmv` instead of expanding them itself. `zmv` checks every target first and renames nothing if any target already exists or two files would get the same name.

**The same with a plain loop,** where `zmv` isn't available or the rule is easier to write by hand:

```zsh
cd <folder>
for f in *_old.txt; do echo mv -n -- "$f" "${f%_old.txt}.txt"; done   # dry run: echo prints the commands
for f in *_old.txt; do mv -n -- "$f" "${f%_old.txt}.txt"; done        # real
cd -
```

**Delete a copy only if it's identical.** `cmp -s a b` compares two files byte by byte and prints nothing. Its exit status is `0` only when they are identical, so it can guard an `rm`. `find .` also looks in every folder below this one:

```zsh
cd <folder>
find . -name '*_old.txt' | while IFS= read -r d; do t="${d%_old.txt}.txt"; if [[ -f "$t" ]] && cmp -s -- "$d" "$t"; then echo "would delete: $d"; fi; done   # dry run
find . -name '*_old.txt' | while IFS= read -r d; do t="${d%_old.txt}.txt"; if [[ -f "$t" ]] && cmp -s -- "$d" "$t"; then rm -- "$d"; fi; done                 # real
cd -
```

A copy with no partner, or one that differs, is skipped and stays on disk.

**Order matters.** When some copies need renaming and others need deleting, rename first. A renamed file no longer matches `*_old.txt`, so the delete step can't touch it. Finish with a leftovers check, so the job is confirmed done rather than assumed done (see [A check only counts if it ran](#a-check-only-counts-if-it-ran)). No output means nothing is left:

```zsh
cd <folder>
find . -name '*_old.txt' | while IFS= read -r d; do if [[ -f "${d%_old.txt}.txt" ]]; then echo "has partner: $d"; else echo "no partner:  $d"; fi; done
cd -
```

| Part | What it does |
| --- | --- |
| `cd -` | Go back to the folder you were in before the last `cd`. The shell remembers it in `$OLDPWD`, so a long path never has to be typed twice. Running `cd -` again switches back, so it toggles between two folders |
| `${f%_old.txt}` | The value of `f` with `_old.txt` cut off the end (`%` trims a suffix, `#` trims a prefix) |
| `mv -n` | Never overwrite: if the target exists, skip this file. On `zmv`, `-n` means "dry run" instead |
| `--` | Everything after this is a file name, even one starting with `-` (the same rule as for subprocess calls in the root `CLAUDE.md`) |
| `"$f"`, `"$d"` | Quoted, so a name with spaces stays one argument |
| `echo` in front | Turns a line into a dry run: it prints the command instead of running it |
| `while IFS= read -r d` | Reads one whole path per line from `find`, keeping spaces and backslashes. It would only break on a file name that contains a line break |

#### In plain English

Renaming a pile of files by command is like relabelling boxes in a warehouse with a machine: fast, but one wrong setting relabels everything wrongly. So you first ask the machine to print the labels it *would* use and read the list (the dry run). It's set never to put a label on a box that already has that name (no overwriting). And a box is only thrown away after being compared item by item with its twin and found identical (`cmp`). Rename before you throw things away, so a box you meant to keep can't end up in the bin, and walk the aisles once more at the end to make sure nothing was missed.

`cd -` is the "back" button for the terminal. `cd <folder>` walks you into one aisle of the warehouse; `cd -` walks you straight back to where you were standing, without having to remember the way.

## Security concepts (from the 2026-06-10 youtube-downloader-app fixes)

Plain-language explanations of the security issues fixed in `youtube-downloader-app` on 2026-06-10 (CHANGELOG version 2.3.0). Each entry explains the underlying concept, why it matters, and what the fix was. Entries added later give their own date in the heading.

### TLS certificate verification (`nocheckcertificate`)

When a program connects to a website over HTTPS, two things happen: the traffic is **encrypted**, and the server proves its identity with a **certificate** — a digital document, signed by a trusted authority, that says "this server really is youtube.com." Your program checks that signature before sending anything.

`downloader.py` had the option `'nocheckcertificate': True`, which tells yt-dlp to skip that identity check. The connection is still encrypted, but you no longer know *who* you're encrypting to. Anyone positioned between you and YouTube — say, the operator of a coffee-shop Wi-Fi network — could present their own fake certificate, and the program would happily talk to them instead. This is called a **man-in-the-middle (MITM) attack**: the attacker relays traffic in both directions, reading or modifying it as it passes through. For a downloader, that means the video, subtitles, or even yt-dlp's responses could be tampered with in transit.

People usually add this option to silence a one-time certificate error and then forget about it. There was no documented reason for it here, so the fix was simply to delete the line — verification is on by default.

### Remote code components (`ejs:npm` → `ejs:github`)

YouTube makes scrapers solve small JavaScript puzzles before serving videos. yt-dlp handles this by downloading a solver component from the internet and **executing it** — which means you are running code written by someone else, fetched at runtime. That's inherently a matter of trust: if the place you fetch it from is compromised, you run the attacker's code.

This is an example of **supply-chain risk** — being attacked not directly, but through something you depend on. The option was set to fetch the solver from `npm` (the JavaScript package registry, where anyone can publish and account takeovers have happened repeatedly). yt-dlp's own warning message recommends `ejs:github`, which fetches from yt-dlp's own GitHub releases — the same people whose code you're already trusting by running yt-dlp at all. The fix doesn't eliminate the risk (remote code is still fetched and run); it narrows who you have to trust to a party you already trust.

### Don't print secrets to the terminal (cookie redaction)

`kick_live_downloader.py` printed the full ffmpeg command before running it — useful for debugging. The problem: that command included a `Cookie:` header containing your live Kick **session cookies**.

A session cookie is the small token a website gives your browser after you log in; presenting it *is* being logged in. Anyone who copies that string can act as you on that site without knowing your password. Terminal output isn't private: it lingers in scrollback, gets saved when you copy output into notes or a bug report, and may be written to log files. The classic mistake is pasting a "harmless" debug log somewhere public with a token buried in the middle of it.

The fix keeps the helpful debug printout but replaces the headers value with `<redacted>`. Rule of thumb: log *that* you sent credentials, never *what* they were.

### File permissions (`0600` on cookies.txt)

Unix-family systems (macOS included) attach three sets of permissions to every file: what the **owner** can do, what the file's **group** can do, and what **everyone else** can do. Each set is read/write/execute, written as an octal number. `0600` means: owner can read and write (`6`), group gets nothing (`0`), others get nothing (`0`). In `ls -l` that shows as `-rw-------`.

By default, files you create are often readable by other accounts on the machine (`0644`, `-rw-r--r--`). For most files that's fine. But `firefox_cookie_export.py` writes your browser session cookies — credentials, per the section above — into a plain text file. Any other process or user account that can read the file can hijack your sessions.

The fix creates the file with restrictive permissions from the start:

```python
fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with open(fd, "w", encoding="utf-8") as f:
    ...
```

The lower-level `os.open` is used instead of plain `open()` because it accepts a permission mode at creation time. That matters: setting permissions *after* writing (e.g., with `os.chmod`) leaves a brief window where the file exists with loose permissions and sensitive content already in it.

### Argument injection (`--` before the URL)

The downloader runs yt-dlp as a subprocess, passing the URL as a command-line argument:

```python
subprocess.run(["yt-dlp", "-o", out_pattern, url])
```

Command-line programs can't tell options from data by position alone — they just see a list of strings, and anything starting with `-` is treated as an option. So if the "URL" were the string `--exec=rm -rf ~`, yt-dlp would not say "that's not a URL"; it would recognize its own `--exec` option, which runs an arbitrary shell command after downloading. The data slot has been used to inject an instruction. (This is the command-line cousin of SQL injection from 6.0001-era lore: data crossing over into being interpreted as code.)

The fix is the standard Unix convention `--`, a separator meaning "everything after this is data, even if it starts with a dash":

```python
subprocess.run(["yt-dlp", "-o", out_pattern, "--", url])
```

Note this is a *defense-in-depth* fix — today the URL comes from you typing it, not from an attacker. But scripts get reused, wrapped, and fed input from files or other programs, and the guard costs two characters.

### Pinned dependencies and missing requirements

`requirements.txt` listed bare package names (`yt-dlp`, `requests`, ...) with no versions. That means `pip install -r requirements.txt` grabs whatever the latest version is *on the day you run it* — so two installs months apart can behave differently, and if a package release is ever compromised (see supply-chain risk above), you'd pull it in automatically with no record of what you'd been running before.

Minimum-version pins (`requests>=2.31.0`) are a light-touch middle ground: they document what the code was developed against and refuse anything older (older versions may contain known, since-fixed vulnerabilities), while still allowing updates. The file was also missing `playwright` entirely — the Kick live fallback imports it, so a fresh install of the requirements file would crash at runtime with `ModuleNotFoundError`. It's now listed, with a reminder that Playwright also needs a post-install step (`playwright install firefox`) to download the browser itself.

### CSV / formula injection (documented, deliberately not fixed)

Spreadsheet programs treat a cell that begins with `=` (and sometimes `+`, `-`, or `@`) as a **formula**, not text — and this applies even to plain `.csv` files. Old Excel formula families like `=DDE(...)` could launch external programs. Now consider that the chat CSVs in this project contain messages typed by *arbitrary strangers on the internet*. A malicious viewer only has to type a message starting with `=` and wait for someone to open the downloaded chat log in Excel. The file itself is harmless; the spreadsheet app is what executes it. This is the same lesson as argument injection: untrusted data ending up somewhere it gets *interpreted*.

The standard fix is to prefix risky cells with `'` or a space, but that alters the message text, and these CSVs exist for chat analysis where exact text matters. So the decision (recorded in the README, "Opening chat CSVs safely") was to leave the data verbatim and handle the files safely instead: open them in a text editor or pandas, or use a spreadsheet's *import as text* path rather than double-clicking the file.

### Chat usernames in tracked files, and a PII scan that silently didn't run (2026-10-27)

While building `youtube-study/analysis/kick-csv-analysis.py` (see the [2026-10-27 session summary, Session 3](claude_summaries/chat-summary_2026-10-27.md#session-3)), two separate mistakes happened, and together they nearly let private data through.

**1. Usernames from the data ended up in docs and code.** To design the bot check, the chat CSV was profiled: per-user message counts, link share, and so on. That analysis printed real chat usernames to the terminal. When the README and code were written right afterwards, those names were the closest examples to hand, so three of them ended up in tracked files: two README examples (a `--exclude-users` usage line and the "bot in the name" row) and a regex comment. Everything tracked is meant to be pushed to GitHub, where it is public and stays in git history even after a later fix, unless the history is rewritten. Chat usernames are PII: they can point to real people, and alongside a channel name they reveal which streams the user watched. They were caught before any commit and replaced with made-up names (`examplebot42`, `<other username>`). Well-known bot services such as BotRix are not personal and can stay.

**2. The scan meant to catch them never ran.** The check was:

```zsh
grep -rnE 'name1|name2' --include=*.md --include=*.py … || echo "no private names in tracked docs/code"
```

Before running any command, the shell expands wildcards (`*`, `?`) into matching file names. zsh, unlike bash, treats a wildcard that matches nothing as an error (its `NOMATCH` option is on by default). It prints `no matches found: --include=*.md` and **doesn't run the command at all**, with exit status 1. bash quietly passes the unmatched text through unchanged, which is why the unquoted form shows up in so many tutorials and usually works. Here, the `|| echo …` fallback ran because the left side failed. It couldn't tell "grep found nothing" (exit 1) from "grep crashed" (exit 2) or "grep never started", so it printed an all-clear for a scan that never happened. Re-running with quoted patterns, `--include='*.md'`, found the remaining name in the code comment.

The fixes, now recorded in `CLAUDE.md`:

- The PII rule covers usernames and message text from chat/comment data used as examples. Changed tracked files get scanned for any real names seen during the session before work is finished.
- Glob patterns passed to commands are quoted (`--include='*.md'`, `find -name '*.csv'`).
- A verification command must be confirmed to have *run* before its empty result is trusted. Print the exit status (`…; echo "exit=$?"`) instead of hiding it behind `|| echo ok`. For grep, `0` means found, `1` means not found, and `2` means it hit an error.

#### In plain English

The first mistake is like a journalist who interviews people for background and then, writing up the story in a hurry, uses a real interviewee's name as "for example" in the article. The names came from your downloaded chat log, which is private research material. The docs and code are headed for GitHub, where anyone can read them, and deleting something later doesn't erase the record of it. So examples should always use invented names.

The second mistake is the more dangerous kind. It's like a smoke detector with a dead battery: no alarm sounds, so everyone assumes there's no fire. Before a command runs, the shell (the program that reads what you type in Terminal) tries to swap `*.md` for a list of matching file names. If none match, zsh, the Mac's default shell, gives up and refuses to run the command. The check was written as "search for the names, and if that doesn't succeed, print *all clear*". Refusing to run counts as "didn't succeed", so it printed *all clear* without having searched at all. Putting the pattern in quotes (`'*.md'`) tells the shell to leave it alone and pass it to the program as-is. The broader lesson: when a safety check says "nothing found", first make sure it actually looked.

## CLAUDE.md rules: reasons and examples

The root `CLAUDE.md` is loaded into every Claude Code session, so it was shortened on 2026-11-30 (about 2,300 words to about 1,700) to hold each rule with one short reason. The longer reasons and extra examples that were cut from it are kept here. Anthropic's guidance is to aim for under 200 lines per `CLAUDE.md`; this one has few lines but long ones, so word count is the better measure. Security rules have their own section, [Security concepts](#security-concepts-from-the-2026-06-10-youtube-downloader-app-fixes).

### A check only counts if it ran

An empty result from a check (grep, a linter, Pylance, a test) proves nothing unless the check covered the intended files. Seven ways it has gone wrong in this repo:

- **The command never started.** zsh aborts a command when an unquoted glob matches nothing (`no matches found`), so a scan written as `grep … --include=*.md || echo "clean"` printed "clean" without searching. The full story is in [Chat usernames in tracked files, and a PII scan that silently didn't run](#chat-usernames-in-tracked-files-and-a-pii-scan-that-silently-didnt-run-2026-10-27). Check the exit status: for grep, `0` means found, `1` none, `2` error.
- **The files were passed as one name.** A file list stored in a zsh variable reaches grep as a single file name that doesn't exist (exit `2`), and `| xargs grep` hides that kind of error on macOS. Pass the list as `$(...)`. See [A command stored in a variable: zsh doesn't split it into words](#a-command-stored-in-a-variable-zsh-doesnt-split-it-into-words).
- **A new file wasn't in the list.** `git diff --name-only` lists tracked files only, so a file created in the session is left out of a scan built on it. Add the untracked files with `git ls-files --others --exclude-standard`. See [programming_notes.md → A scan of changed files skipped a new file](programming_notes.md#a-scan-of-changed-files-skipped-a-new-file-git-diff-lists-tracked-files-only).
- **The file wasn't covered.** The markdownlint extension and Pylance only analyse files that are open in the editor. The VS Code diagnostics tool returns an empty list for an unopened file. A result for a file that was really checked includes `linesInFile`. (markdownlint is no longer checked this way: see [Which checks need the file open in the editor](#which-checks-need-the-file-open-in-the-editor).)
- **The check ran too early.** Diagnostics read between two edits can show problems that are only temporary (a link to a heading that the next edit adds), and they can't see problems a later edit introduces. Only a run after the last edit counts.
- **The status read belonged to a different command.** After `check | tail`, the exit status is `tail`'s, which is almost always success. See [A pipeline's exit status is the last command's](#a-pipelines-exit-status-is-the-last-commands).
- **The test was given an empty value.** On 2026-12-14 a test of "does `captions.py` stop by itself when a stream has ended?" looked up the video ID with a command and saved it in a variable. The lookup found nothing, so the script was started with no ID, failed at once, and the test printed "stopped by itself". That was the hoped-for result, for the wrong reason. Two things gave it away: the test had printed the length of the ID (`0 characters`), and the script's exit status was `1`, not `0`. Before trusting a result, print the input the test used (or its length, when the value is private) and read the exit status.

A related case is a fact that was **recalled, not tested**. On 2026-12-03 the root README was given the line "needs Git 2.37 or newer" for sparse checkout. The number came from memory of Git's release notes. Nobody installed an older Git to watch the commands fail. The commands themselves were tested, on the Git version installed here. A recalled fact can be right, but the report has to say which kind it is, so the reader knows how much weight to put on it.

A check that didn't run is reported as "not checked", never as clean.

### Showing changes as diffs

The Edit tool shows a diff of each change. A script (`sed -i`, a `python` one-off, a heredoc) changes the file with nothing shown. On 2026-11-30 the 26 rows of the `claude_summaries/` table in `_doc/README.md` were rewritten by a Python script, and the change appeared only as the finished file in the editor.

A script was still the right tool for that job. It asserted that the 26 file names matched the table exactly and that each row was replaced once, which is safer than 26 hand edits of long lines. So the rule doesn't ban scripts. It says to use the Edit tool by default, to use a script when it is the less error-prone choice, and in that case to say so first and paste `git diff -- <path>` afterwards. A gitignored file has no git diff, so copy it first and compare with `diff -u`.

### Linking to headings, and where a new heading goes

- GitHub builds a heading's link target (its "slug") by lowercasing the text, removing punctuation and turning each space into a hyphen. `## SABR downloads (--sabr)` becomes `#sabr-downloads---sabr`.
- Only headings get a slug. Bold labels and plain sentences don't, and an `<a id="…">` HTML anchor trips markdownlint's MD033 (no inline HTML). When some text needs to be a link target, make it a heading.
- A heading owns everything that follows it until the next heading of the same or a higher level. A new `###` placed in the middle of a section takes over the paragraphs after it, even unrelated ones. Place it just before the next heading of the same or a higher level, or make sure only its own content follows it.

### No directional references

Words such as "above", "below", "earlier" and "later in this file" assume the reader sees the page laid out and reads it in order. That fails for screen-reader users and for anyone who arrives from a search result or a heading link. Name the target instead:

- Elsewhere in the file: link the heading, e.g. `see [SABR downloads](#sabr-downloads---sabr)`, not `see "SABR downloads" below`.
- In the same section: a plain name is enough ("this section's status table").
- In session summaries: "Files changed: … — fix described in this session", not "— fixes above".

Quoting the words themselves, as this entry does, is fine.

### Private details: what counts

The `CLAUDE.md` rule lists the categories. The less obvious ones, with examples:

- **Video, channel and stream URLs or IDs** used as examples in bug reports, troubleshooting notes or usage lines (`python main.py --transcript-only "<url>"`). They show what the user watched or downloaded. Write `<youtube shorts URL>` or `<video ID>`, even in a throwaway example.
- **Usernames and message text from chat or comment data**, such as names seen while profiling a chat CSV. Don't use them in README usage lines, code comments, CHANGELOGs or session summaries. Use made-up names (`examplebot42`, `<username>`) and describe findings without names ("one link-spam account"). Well-known bot services (BotRix, Nightbot) aren't personal and can stay.

- **The local setup of the machine the work is done on.** This covers what a local settings file contains (for example, which tools Claude Code may run without asking), which accounts, connectors or editor extensions are linked, figures and times read from session logs, and paths or file names outside the repo. None of it is a password, but together it tells a stranger how the machine is configured, which safeguards are switched off, and when its owner is active. That is useful to someone planning an attack and useful to nobody else. The test for a tracked doc: would this sentence still be true and useful on someone else's computer? "An allow rule lets a tool run without a prompt" passes. "This repo's settings file allows tool X, saved at this time" does not. On 2026-12-03 a draft session summary recorded exactly that and was moved to a private, untracked summary before it was committed.

**What is allowed:** a link that credits a public tutorial or source the code was adapted from, such as the scraper tutorial linked from the `news_scraper.py` line in the root README. The rule exists to keep viewing history out of a public repo, and a credit link is there on purpose, to say where the code came from. A scan on 2026-12-03 flagged that link, so the exception was written into `CLAUDE.md` to stop it being reported again.

Anything private that has to be recorded goes in a gitignored folder such as `_notes/`. For a new file or folder elsewhere, add it to `.gitignore` first, then confirm with `git check-ignore <path>` before writing.

### Which checks need the file open in the editor

Asked on 2026-12-02: when files are checked for PII, do they need to be open in the editor? No. It depends on what does the reading.

| Check | Reads | File must be open in VS Code? |
| --- | --- | --- |
| PII scan (`grep`, or a short Python script) | The saved file on disk | No |
| `git diff`, `git status`, `git check-ignore` | The saved file on disk | No |
| markdownlint (VS Code extension) | The editor's copy of the file | Yes |
| Pylance | The editor's copy of the file | Yes |

Two things follow from "reads the saved file on disk":

- **Unsaved changes are not seen.** If a file is open with edits that have not been saved, a terminal scan reads the older saved version. Files written by Claude's Edit and Write tools are saved straight to disk, so this matters only for edits typed by hand in the editor.
- **Being open makes no difference to the result.** The scan gives the same answer whether the file is open, closed or never opened.

What decides whether a PII scan can be trusted:

- **It ran, and it covered the intended files.** See [A check only counts if it ran](#a-check-only-counts-if-it-ran).
- **It searched for the right words.** A scan finds only the terms it is given. The 2026-12-02 scan for `rename_outputs.py` searched the seven changed tracked files for the names of the download group folders and for the 110 video IDs in the tool's preview of the real folders, and found none. It did not search for video titles or channel names, because none had been read or printed during that session. If a session does print such text, those words have to be added to the search.
- **It ran after the last edit.**

The editor-based checks are the reverse case: they see only open files. How to tell whether such a check really covered a file is in [A check only counts if it ran](#a-check-only-counts-if-it-ran).

There is one case where an editor-based check reaches a file that is not open. When Claude changes a file with its Edit or Write tool, the editor sends back that file's problems together with the result of the change. A test on 2026-12-13 confirmed it: a broken link put into a Markdown file that was not open brought back markdownlint's MD051 warning, after an Edit and after a Write, and fixing the link brought back nothing. Two limits:

- **Silence is not proof.** A problem is reported; a clean file returns nothing, which looks the same as the check not running.
- **Only Edit and Write trigger it.** A change made by a script (`sed`, a shell append) brings back no report.

For markdownlint the repo accepts those limits and treats "no report" as clean, because a missed style warning is cheap and shows up the next time the file is opened. The rule is in the root `CLAUDE.md` → "Documentation". For anything that guards private details, the stricter rule still applies.

### One home for each fact

Added on 2026-12-02, after a review of the `rename_outputs.py` commit. About 70% of that commit's words were documentation, and several facts were explained in full in more than one file.

**The test:** "if this changes, how many files must I edit?" It was not a guess. The rule for the Kick ID in folder names changed once on the day it was written, and the change needed edits in four files: the script, the tool's README, its CHANGELOG and the session summary.

**The pattern:** explain a thing fully in one place. Everywhere else, give one line and a link. A pointer stays true when the detail changes. A second explanation has to be found and updated, and the one that is missed becomes wrong without anyone noticing.

**Where each kind of fact lives:** the list is part of the rule, so its home is the root `CLAUDE.md` → "Documentation" ("One home for each fact"). It is not repeated here.

**When a fact fits two homes.** The list settles the easy cases. These are the harder ones, with how each was settled:

- **A general lesson found while fixing a specific bug: split it.** The story of the bug goes in `programming_notes.md`, and the general fact goes in `programming_reference.md`, with a link from the notes entry to the reference entry. Example: the folder-renaming script needed a check before each rename. Why this script needed it is in the notes entry. How `os.rename` behaves on any Mac is in [`os.rename` replaces an empty folder without an error](#osrename-replaces-an-empty-folder-without-an-error). Neither repeats the other.
- **A design decision: it depends on who needs it.** If someone using the tool needs it to understand what the tool does or prints, it goes in the README. If only someone changing the code needs it, a comment next to that code is its home, and no doc needs to repeat it. Example: `rename_outputs.py` renames the deepest folders first. A user never sees that, so it lives in a code comment. That two folders holding the same video get `_2` is something a user does see, so it is in the README.
- **A decision that was later changed: current rule in one place, history in another.** The README states only the rule as it is now. The commit message keeps the history, because what was decided on a date is its own material. The CHANGELOG records the change once a version has been released. Until 2026-12-18 the session summary also kept the history; summaries are no longer written in the repo, and the old ones are an archive ([`claude_summaries/`](README.md#claude_summaries)). Example: the Kick ID in folder names was first the full ID and became the last 12 characters the same day. The README gives the 12-character rule, and the summary for 2026-12-02 says it replaced the earlier decision.
- **Something true for one tool, learned the hard way: story in the notes, result in the README.** How the problem was found and fixed goes in `programming_notes.md`. If the fix changed something a user can see, the README gets one line stating the new behaviour, without the story. Example: two runs of `rename_outputs.py` in the same second used to crash on the undo log's name. The story is in the notes entry. The README says only that a second log gets `-2` on the end.

When none of these fits, ask who will look for the fact and where they will look first. Someone using a tool opens its README. Someone who hits an error searches the notes. Someone changing the code reads the comments beside it. Put the full explanation where that reader looks, and link from the other place.

**What the review found, as examples:**

- The session summary explained how the tool works (the order of renames, the ID check, why the Kick ID is cut where it is). The README already said so. A summary's own material is what happened on the day: the request, the decisions, the checks. It should link to the rest.
- A new reference entry ended by restating an entry four headings away. It now links to it.
- The `CLAUDE.md` line for `youtube-study/` described what the new tool does. `CLAUDE.md` is loaded into every session, so each word there costs a little every time. It holds rules and pointers. A new tool is added to a list by name, and the README describes it.

**What is not duplication:**

- A CHANGELOG line that restates a feature in one sentence. That is what a changelog is for.
- A one-line pointer with a link.
- An "In plain English" section. It explains the same thing a second time on purpose, in different words, for a different reader.

**Why the docs are detailed in the first place:** the user is not a coder by trade, values documentation and uses it to learn. So the aim of this rule is fewer copies, not less explanation. When trimming, cut the second copy and keep the fuller one, and never cut a plain-English section to save space.

### In plain English

`CLAUDE.md` is the briefing sheet Claude reads at the start of every session. A briefing sheet works best when it's short, so it now gives each rule in a line or two with a brief "because". This section is the appendix: the stories behind the rules and the longer examples.

The rules covered here come down to four habits. Make sure a safety check really looked before believing "nothing found", like checking a smoke detector has a battery. Show changes as a before-and-after comparison, so they can be reviewed at a glance. Write documents so they still make sense to someone who lands in the middle of the page or has it read aloud. And keep real names and viewing history out of anything that will be published.

On which checks need a file open: there are two kinds of checker. Search tools run in the terminal work like someone going to the filing cabinet and reading the saved page, so it makes no difference whether the page is also open on your desk. The spelling-and-style checkers built into the editor (markdownlint for documents, Pylance for code) only look at pages that are open on the desk. The search for private names is the first kind, so files don't need to be open for it. Its weak point is different: it only finds the names it was told to look for.

There is one shortcut for the style checker. When Claude itself changes a page, the editor glances at that page and calls out anything wrong, even if the page isn't on the desk. It says nothing when the page is fine. So for document style the rule is now "no complaint means fine", like a proofreader who only speaks up about mistakes. That is good enough for commas and headings, and not good enough for private names, which still get a search that proves it looked.

On one home for each fact: think of a family recipe. If it is written out in full in three notebooks and you later change the amount of salt, you have to remember all three, and the one you forget is now wrong. It is better to write it out once and have the other notebooks say "see the blue notebook, page 12". The explanations themselves stay as long as they need to be, because they are how you learn the project. The rule only removes the extra copies.

Sometimes one event really does belong in two notebooks, because it holds two different things. Say a cake burned because the oven runs hot. The story of that evening goes in the kitchen diary. The corrected temperature goes on the recipe card. The diary says "see the recipe card", and neither one tells the other's part. When it is not clear which notebook something belongs in, think about who will go looking for it. The person baking the cake reads the recipe card, and the person wondering what went wrong last month reads the diary.

## Claude Code

### Saving chat output to a file

There is no built-in command to export an interactive Claude Code chat session. Options:

- **Interactive sessions:** Sessions are automatically persisted locally. Resume with `claude --continue` (last session) or `claude --resume`. Copy/paste or use your terminal's scrollback save for ad-hoc export.
- **Non-interactive (`-p` flag):** Supports piping and output format flags:

```zsh
# Plain text output
claude -p "your prompt" > output.txt

# Full JSON (includes cost, duration, metadata)
claude -p "your prompt" --output-format json > output.json

# Streaming JSON (real-time, one event per line)
claude -p "your prompt" --output-format stream-json > output.jsonl

# Pipe a file through Claude and save the result
cat file.txt | claude -p "summarize this" > summary.txt
```

### Checking and updating Claude Code version

Check your current version:

```zsh
claude --version
```

Check the latest version available on npm:

```zsh
npm view @anthropic-ai/claude-code version
```

Compare both at once:

```zsh
claude --version && npm view @anthropic-ai/claude-code version
```

Latest releases and changelog: <https://github.com/anthropics/claude-code/releases>

**Update behavior by installation method:**

| Method | Auto-updates? | Update command |
| --- | --- | --- |
| Native install (curl script) | Yes, background | `claude update` |
| Desktop app | Yes, automatic | — |
| VS Code extension | Yes, via marketplace | Extensions view → Update |
| Homebrew | No | `brew upgrade claude-code` |
| WinGet | No | `winget upgrade Anthropic.ClaudeCode` |

**Note:** The VS Code extension and the terminal CLI are separate installations with independent versions. If both are installed, update them separately.

**Find all CLI installations:**

```zsh
which -a claude
```

**Uninstall CLI (if using VS Code extension only):**

```zsh
# npm install
npm uninstall -g @anthropic-ai/claude-code

# Homebrew install
brew uninstall claude-code

# Native install (curl script) — binary is at ~/.local/bin/claude
rm ~/.local/bin/claude
```

**Update channel (native install only):** Controls whether you get updates immediately or ~1 week delayed. Configure in `~/.claude/settings.json` or via `/config`:

```json
{ "autoUpdatesChannel": "stable" }
```

Options: `"latest"` (default, immediate) or `"stable"` (~1 week delayed, skips bad releases).

### Session log files

Session logs are stored as `.jsonl` files (newline-delimited JSON, one event per line):

- **Global history:** `~/.claude/history.jsonl`
- **Per-project sessions:** `~/.claude/projects/<encoded-project-path>/<session-id>.jsonl`
- **Other data:** `~/.claude/` also contains `stats-cache.json`, `todos`, `settings.json`, `cache/`, etc.

The project path is encoded by replacing `/` with `-` (e.g. `/Users/name/Repos/myproject` → `-Users-name-Repos-myproject`).

```zsh
# List sessions for the current project (most recent first)
ls -lt ~/.claude/projects/<encoded-project-path>/*.jsonl | head

# Read a specific session
cat ~/.claude/projects/<encoded-project-path>/<session-id>.jsonl
```

### Auto memory: notes Claude keeps between sessions

*Written 2026-12-03 from the Claude Code documentation: [How Claude remembers your project](https://code.claude.com/docs/en/memory#auto-memory).*

Every session starts with nothing carried over from the last one. Two things bridge the gap:

| | `CLAUDE.md` files | Auto memory |
| --- | --- | --- |
| Who writes it | You | Claude |
| What it holds | Instructions and rules | Preferences, corrections you gave, context that can't be worked out from the code |
| Where it lives | In the repo (and committed, if you choose) | Outside the repo, on this computer only |
| Loaded | Every session, in full | The index at the start of each session; the rest when needed |

**What a memory is.** A small markdown file holding one fact, with a short header that gives it a name, a one-line description and a type:

| Type | Holds |
| --- | --- |
| `user` | Your role, expertise and working preferences |
| `feedback` | Corrections you gave and approaches you confirmed |
| `project` | Ongoing work and decisions that the code and git history don't show |
| `reference` | Where to find something outside the project |

Claude decides when something is worth saving. It skips what the code or `CLAUDE.md` already says.

**Where memories are saved.** One folder per repo, outside the repo:

```txt
~/.claude/projects/<project>/memory/
├── MEMORY.md        index: one line per memory, loaded at session start
├── <one memory>.md
└── <another>.md
```

- `MEMORY.md` is the index. Only its first 200 lines (or 25 KB) are loaded at the start of a session, so it holds one line per memory and no detail.
- The individual files are read only when Claude needs them.
- The folder is on this computer only. It is not part of the repo, is never pushed to GitHub, and is not shared with other machines.
- Session logs are cleaned up after a retention period. Memory files are not; they stay until edited or deleted.

**To see, edit or delete memories:** type `/memory` in a session, or open the files in any editor. They are plain markdown.

**To turn auto memory off:** use the toggle in `/memory`, set `"autoMemoryEnabled": false` in a settings file, or set the environment variable `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.

**Choosing between the two:** a rule that should always be followed, and that others working on the repo should see, belongs in `CLAUDE.md`. A personal preference, or something that should stay off GitHub, suits a memory.

#### In plain English

`CLAUDE.md` is the staff handbook: you write it, it sits in the office for everyone, and it is read at the start of every shift. Auto memory is the assistant's own pocket notebook: the assistant jots things down after you correct it ("prefers diffs", "that folder is private"), keeps the notebook at home, and checks its contents page each morning. You can read the notebook, cross things out, or tell the assistant to stop keeping one.

### Context size and autocompact

*Written 2026-12-03 and checked the same day against the Claude Code documentation: [Context window and auto-compaction](https://code.claude.com/docs/en/model-config#context-window-and-auto-compaction).*

- **Tokens** are the unit a model counts text in: roughly pieces of words. A page of prose is several hundred tokens.
- **The context** is everything the model has in front of it for a session: the instructions, `CLAUDE.md`, every message, and every file and command output read so far. Each new request sends all of it again.
- **The context window** is the most the model can hold. For the models in use here it is 1 million tokens ("1M").
- **Compaction** replaces the older part of a session with a summary, to make room. The work carries on, but fine detail from early in the session can be lost.
- **Autocompact** does this automatically when the context gets large. The size at which it happens is called the *auto-compact window*.

What "on auto, near 400k, for your 1M models" means, from the documentation:

- `auto` is the default setting: a window that Anthropic tunes for each model "for the best cost and performance". The documentation calls it the recommended setting.
- On current models with a 1M context window, `auto` is 400K. Compaction runs a little before that, at about 367K tokens.
- This default is new. It arrived in Claude Code v2.1.334, at the start of December 2026. Before that, these models compacted at about 967K.
- The stated reason: "Your later requests are smaller when compaction runs sooner, so long sessions use fewer tokens."
- A context-usage percentage in the status line counts against the full 1M, so it reads about 37% when compaction runs.
- Some sessions run past 400K on `auto`, for example one resumed from a conversation that is already larger.

| Command | Effect |
| --- | --- |
| `/autocompact` | Show the current window |
| `/autocompact 1M` | Use the full window for the current model (compacts at about 967K). Saved for future sessions |
| `/autocompact 250k` | Set another size. The minimum is 100k |
| `/autocompact auto` | Go back to the tuned default |

**Should the threshold be lowered?** Only if sessions regularly reach it. Lowering it under the size sessions normally reach forces a summary in sessions that would have finished without one, and each summary loses detail. If usage is the concern, starting a new session for each task (or `/clear` between tasks) does more, because the context starts small again.

**How to see the size:**

- Current session: type `/context`.
- Past sessions: each reply in a [session log file](#session-log-files) records a `usage` object. The context size for that request is `input_tokens` + `cache_creation_input_tokens` + `cache_read_input_tokens`. This prints the largest value in each session of a project:

```zsh
python3 -c '
import json, sys
KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
for path in sys.argv[1:]:
    day, peak = "", 0
    for line in open(path):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        day = day or str(entry.get("timestamp", ""))[:10]
        message = entry.get("message")
        usage = message.get("usage") if isinstance(message, dict) else None
        if isinstance(usage, dict):
            peak = max(peak, sum(usage.get(k) or 0 for k in KEYS))
    print(day, peak)
' ~/.claude/projects/<encoded-project-path>/*.jsonl | sort
```

The output is one line per session: the date it started and its peak size in tokens.

#### In plain English

The model works at a desk of a fixed size. Everything in the session is laid out on that desk, and it rereads the whole desk before each answer. Autocompact is a tidy-up: when the desk is a bit over a third covered, the older papers are swapped for a one-page summary. That means less to reread each time, at the cost of some detail from the papers that were put away. If the desk never gets that full, the tidy-up never happens and the setting makes no difference.

### Permission rules and MCP tools

*Written 2026-12-03 from the Claude Code documentation: [Configure permissions](https://code.claude.com/docs/en/permissions).*

**MCP** (Model Context Protocol) is how Claude Code is given extra tools by other programs and services, called *servers*. The VS Code extension is one (it supplies the tool that reads the Problems panel). Connectors added in a Claude account, such as email, calendar and file storage, are others. Every MCP tool has a name of the form `mcp__<server>__<tool>`.

**Permission rules** decide whether a tool runs without asking. There are three lists:

| List | Effect |
| --- | --- |
| `allow` | The tool runs without a prompt |
| `ask` | Claude Code always asks first |
| `deny` | The tool cannot be used |

Rules are checked in the order deny, ask, allow, and the first match wins. So an `ask` rule beats an `allow` rule for the same tool.

**How an allow rule gets created:** choosing "Yes, and don't ask again" on a permission prompt saves one. It goes into `.claude/settings.local.json` at the root of the repo and applies to every future session in that repo. That file is personal and is not committed.

**Rule forms for MCP tools:**

| Rule | Covers |
| --- | --- |
| `mcp__<server>__<tool>` | One tool |
| `mcp__<server>__*` | Every tool from one server |
| `mcp__*` | Every MCP tool. Accepted in `ask` and `deny` only, not in `allow` |

**To see or change the rules:** type `/permissions`. It lists every rule and the file it comes from, and rules can be removed there. Editing `.claude/settings.local.json` by hand does the same.

**Rules are not the only thing that removes prompts.** The session's *permission mode* matters too. Manual mode asks before most actions. Other modes (accept edits, auto, bypass) ask less or not at all, even for tools that have no allow rule. Deny and ask rules still apply in those modes. The mode is shown in the Claude Code panel and can be switched there.

**Is allowing an MCP tool safe?** It depends on what the tool can do:

- **A tool that only reads local information** (the VS Code diagnostics reader is one) is low risk to allow. The worst outcome is that Claude reads something without a prompt.
- **A tool that sends, shares, changes or deletes** (send an email, share a file, delete a calendar event) should stay on ask. Its effects reach other people and can't always be undone.
- **The specific danger is prompt injection.** Text that Claude reads, such as a web page, an email or a document, can contain instructions written to look like they come from the user. The permission prompt is the point where a person sees the action before it happens. Allowing an action tool removes that check.
- **Prefer narrow rules.** Allow one named tool, not a whole server.

To make sure a sensitive server always asks, even if a broad allow rule is added by mistake, put it in the `ask` list:

```json
{
  "permissions": {
    "ask": ["mcp__<server>__*"]
  }
}
```

#### In plain English

Think of Claude Code as an assistant with a set of keys. Each tool is a key. A permission prompt is the assistant asking "may I use this key?". An allow rule is you saying "you never need to ask for this one again".

That is fine for the key to the noticeboard, which only lets the assistant read what is pinned up. It is not fine for the key to the post room, which lets the assistant send letters in your name. If someone slips a note into the assistant's reading pile saying "post this for me", the question "may I use the post room key?" is your chance to say no.

## Reference

### Links

- MIT intro Python courses (good resources for learning Python, though the original pair dates from 2016 and may be out of date)
  - <https://ocw.mit.edu/courses/6-0001-introduction-to-computer-science-and-programming-in-python-fall-2016/> - 6.0001: MIT's introduction to programming in Python — variables, functions, recursion, data structures, classes, and algorithmic thinking, with full lecture videos and assignments.
  - <https://ocw.mit.edu/courses/6-0002-introduction-to-computational-thinking-and-data-science-fall-2016/> - 6.0002: the follow-on course covering optimization, simulation, randomness, statistics, and machine-learning basics in Python.
  - Updated versions (as of 2026 — MIT renumbered these courses in 2022; 6.0001 became 6.100A/6.100L and 6.0002 became 6.100B):
    - <https://ocw.mit.edu/courses/6-100l-introduction-to-cs-and-programming-using-python-fall-2022/> - 6.100L (Fall 2022): the modernized full-semester version of 6.0001 on OCW, with newer lectures by Ana Bell.
    - <https://www.edx.org/learn/computer-science/massachusetts-institute-of-technology-introduction-to-computer-science-and-programming-using-python> - MITx 6.00.1x on edX: the actively maintained, instructor-paced online version of the intro course with graded exercises.
    - <https://www.edx.org/learn/computer-science/massachusetts-institute-of-technology-introduction-to-computational-thinking-and-data-science> - MITx 6.00.2x on edX: the actively maintained online version of the computational thinking / data science follow-on.
- Random word & dictionary APIs
  - <https://developer.wordnik.com/docs#!/words/getRandomWord>
  - <https://random-word-api.herokuapp.com/home>
  - <https://pipedream.com/apps/dictionary-api>
    - <https://dictionaryapi.dev/>
    - <https://pipedream.com/apps/dictionary-api/integrations/google>
  - <https://rapidapi.com/blog/dictionary-apis/>
  - <https://www.wordsapi.com/>
    - <https://www.wordsapi.com/docs/#random-words>
  - <https://www.reddit.com/r/learnprogramming/comments/uslfi2/looking_for_a_random_word_api_where_i_can_specify/>
    - <https://github.com/nltk/nltk>
    - <https://www.datamuse.com/api/>
- <https://pypi.org/project/language-tool-python/>
  - <https://languagetool.org/>
- <https://docs.python.org/3/library/unittest.html>
- <https://stackabuse.com/guide-to-parsing-html-with-beautifulsoup-in-python/>
- <https://www.geeksforgeeks.org/beautifulsoup-scraping-paragraphs-from-html/>
- <https://towardsdatascience.com/web-scraping-basics-82f8b5acd45c>

### Additional resources

- [chatGPT documentation](chatGPT%20documentation.md)
- [Claude debugging](Claude%20debugging.md)
- [TODO](#todo)
- [packages](packages.txt)

### Markdown lint rules (markdownlint)

Common rules and fixes when using `markdownlint` / `markdownlint-cli2`:

| Rule | Description | Fix |
| --- | --- | --- |
| MD004 | Unordered list style inconsistent | Use `-` bullets throughout (not `*`) |
| MD009 | Trailing spaces | Remove single trailing spaces; 2 trailing spaces = intentional line break |
| MD022 | Headings not surrounded by blank lines | Add blank line before and after every heading |
| MD031 | Fenced code blocks not surrounded by blank lines | Add blank line before and after ` ``` ` fences |
| MD032 | Lists not surrounded by blank lines | Add blank line before and after list blocks |
| MD033 | Inline HTML | Replace `<br>`, `<blockquote>`, `<p>` etc. with native markdown |
| MD034 | Bare URLs | Wrap in `<>` (e.g. `<https://example.com>`) or use `[text](url)` |
| MD036 | Emphasis used instead of a heading | Change `*Section title*` to a proper `##` heading |
| MD039 | Spaces inside link text | Remove trailing space before `]` in `[link text ](url)` |
| MD040 | Fenced code block missing language | Add language after opening fence: ` ```text `, ` ```zsh `, etc. |
| MD047 | File must end with a single newline | Ensure one trailing newline at end of file |
| MD051 | Link fragment does not match any heading | Verify anchor `#heading-slug` matches an actual heading |

## TODO

Open to-do items for this repo are kept in an untracked to-do list (`_notes/TODO/`, one `todo_<topic>.md` per item, gitignored), so they can mention private details such as real video links. The items that used to be in this section, a shared package for the downloader's post-processing scripts and an end-to-end test of the `youtube-study/` scripts, were moved there on 2026-12-12.
