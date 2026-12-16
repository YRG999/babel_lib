# BABEL_LIB

Named after the [Library of Babel](https://libraryofbabel.info/) website. This started as an experiment in randomness but now hosts a bunch of experimental programs. I got help from [chatGPT](https://chat.openai.com/), [Claude AI](https://claude.ai/), and [Gemini](https://gemini.google.com/), and [Github CoPilot](https://github.com/copilot) to write them.

- [Quick start](#quick-start)
- [Clone only the YouTube tools](#clone-only-the-youtube-tools)
- [Setup](#setup)
- [Run](#run)
- [encodeDecodeImage](#encodedecodeimage)
- [Games](#games)
- [Other](#other)
- [Radius](#radius)
- [Wordplay](#wordplay)
- [YouTube downloaders](#youtube-downloaders)
- [Additional documentation](#additional-documentation)

## Quick start

The most updated files are the two main YouTube downloaders:

- **Modern downloader CLI** – `youtube-downloader-app/src/main.py`
- **Live chat–focused CLI** – `ytdownload/livechat.py`

These both wrap `yt-dlp` under the hood to download videos and/or live chats.

### 1. Modern downloader CLI (`youtube-downloader-app/src/main.py`)

Requirements:

- Python virtualenv activated and dependencies installed (see [Setup](#setup)).
- `yt-dlp` installed (already in `requirements.txt`).

Run:

```zsh
cd youtube-downloader-app
python src/main.py
```

Then:

1. Paste a YouTube URL when prompted.
2. Choose whether to use cookies, download comments, transcripts, etc.
3. Let the script download the video and any selected extras into the output folder.

See [youtube-downloader-app README](/youtube-downloader-app/README.md) for more details and advanced options.

### 2. Live chat–focused CLI (`ytdownload/livechat.py`)

This script is optimized for grabbing live chat (and optionally video) for live streams.

Requirements:

- Python virtualenv activated and dependencies installed.
- `yt-dlp` installed.
- (Optional but recommended) `ffmpeg` installed for robust video merging:

  ```zsh
  brew install ffmpeg
  ```

Run:

```zsh
cd ytdownload
python livechat.py [--cookies] [--no-video] [--hours N] ["URL or video ID"]
```

Then:

1. Enter the YouTube URL or `VIDEO_ID` if you didn't give it on the command line. For a stream longer than 8 hours, pass `--hours` (see [Pacing the checks](ytdownload/README_livechat.md#pacing-the-checks---hours)).
2. The video downloads in a new terminal by default. Pass `--no-video` for chat only, or `--cookies` to download with Firefox login cookies.
3. Monitor progress in the terminal; output files (CSV, video) will be written into the current folder.

If you hit authentication or region errors, see [Using yt-dlp cookies](_doc/2024/Using_yt-dlp_cookies.md) and the [YouTube downloaders](#youtube-downloaders) section for cookie and browser-based login examples.

## Clone only the YouTube tools

This repo holds many small experiments. If you only want the three YouTube/Kick tools (`youtube-downloader-app/`, `youtube-study/` and `ytdownload/`), use a Git *sparse checkout*. It is a normal clone that puts only the folders you name on your disk.

```zsh
git clone --filter=blob:none --sparse "<repo URL>"
cd babel_lib
git sparse-checkout set youtube-downloader-app youtube-study ytdownload ytcommon
```

Replace `<repo URL>` with the address from the green **Code** button on this repo's GitHub page. This needs Git 2.37 or newer (check with `git --version`).

What you get:

- the three folders named in the last command, plus `ytcommon/`, the code they share
- the files at the top level of the repo: this `README.md`, `requirements.txt`, `pyproject.toml`, `.env.example`, `CLAUDE.md` and `.gitignore`. Sparse checkout always includes top-level files.

What is left out: `_doc/` (notes, reference and session summaries) and the other apps (`encodeDecodeImage/`, `games/`, `other/`, `radius/`, `wordplay/`, `dir_compare/`).

Good to know:

- **Setup is unchanged.** Follow [Setup](#setup). `requirements.txt` covers the whole repo, so it also installs a few packages that only the other apps use. They do no harm.
- **Links into `_doc/` won't open on your computer,** because that folder isn't there. Open them on the repo's GitHub page instead.
- **To update,** run `git pull` as usual. Only the three folders and the top-level files change on disk.
- **To add a folder,** run `git sparse-checkout add <folder>`. **To get everything,** run `git sparse-checkout disable`.

### In plain English

A normal clone is like photocopying a whole filing cabinet. A sparse checkout copies the cabinet's index, then puts only the three drawers you asked for on your desk. The cabinet is still the same one, so updates arrive the same way, and you can ask for another drawer at any time.

## Setup

For initial setup, create a virtual environment & run it:

```zsh
python -m venv venv
. venv/bin/activate
```

Then install requirements:

```zsh
pip install -r requirements.txt
```

Then, from the repo root, install the shared `ytcommon` package (once):

```zsh
pip install -e .
```

`ytcommon/` holds code that several tools use, such as the free disk space check in `youtube-downloader-app` and `ytdownload`. Without this step they stop with `No module named 'ytcommon'`. The `-e` ("editable") install points the venv at the folder rather than copying it, so a later edit to `ytcommon/` takes effect without installing again. Why it is a package, not a folder each script finds by path: [`_doc/programming_reference.md` → "A shared package: ytcommon and pip install -e"](_doc/programming_reference.md#a-shared-package-ytcommon-and-pip-install--e).

After the initial setup & requirements, you only have to run the second venv line to activate the virtual environment when running in the future.

### Upgrade yt-dlp

If necessary you may need to upgrade `yt-dlp`. For example, if you see "The following content is not available on this app" or similar errors when running `yt-dlp --live-from-start -- video_id`

Check version.

```zsh
yt-dlp --version
```

Install upgrade.

```zsh
pip install yt-dlp --upgrade
```

Or

```zsh
pip install -U yt-dlp
```

## Run

To run experiments, type `python` and the file name. For example, try this one:

```zsh
cd ytdownload
python download.py
```

## encodeDecodeImage

Code that encodes text into an image using simple least-significant-bit (LSB) steganography, and decodes it back.

- `create_image.py` – Creates an image of a blue cirle with a white background. Defines circle parameters, draws the circle, and saves the image. Useful for generating a clean base image to encode into.
- `encode_image.py` – Converts text to binary and encodes the bits into the RGB pixel values of an image, saving the result as `encoded_image.png`.
- `decode_image.py` – Reads pixel data from `encoded_image.png`, reconstructs the hidden binary data, converts it back to text, and prints the decoded message (or reports that no hidden message was found).
- `encode_decode_image.md` – Walkthrough and explanation of how the encoding/decoding works using PIL (`Pillow`) and LSB manipulation; serves as conceptual documentation for this mini‑project.
- `original_image.png` – Example unencoded source image used as the input to the encoding script.
- `encoded_image.png` – Example output image containing hidden text data produced by the encoding script.

## Games

- `dice_game.py` - experimental treasure hunt game.
- `dice_roll_anysided` - Roll a die with the number of sides specified by the user.
- `dice_rolls.py` - Rolls 2 6-sided dice.
- `die_roll_games.py` - 3 games
  - Choose the number of sides for the die and roll it.
  - Add to game 1 & see how many rolls it takes to roll the number again.
  - Play game 2 a number of times.
- `die_roll_probability.py` - guess how many rolls it will take for game 2 (work in progress)
- `die-roll-histogram` - roll a die and generate a histogram of the values.
- `squid_game.py` - red light green light sim.

## Other

- `business_assumptions.py` - calculate breakeven cost and amount of drivers needed for a hypothetical future business idea.
- `gnews_scraper.py` - Scrape the latest 5 Google News headlines based on `h4` top stories.
- `lat_long.py` - find latitude & longitude.
- `life.html` - Interactive artificial-life “soup” simulation (Tierra‑Lite v2) running entirely in the browser.
- `lifetime-metrics.html` - Lifetime metrics calculator; lets you explore how many hours you’ve spent on sleep, work, commuting, etc. given your habits.
- `moviesearch.py` - prints number of movies released in a range of years.
- `news_scraper.py` - BBC and NY Times headline scraper. Adapted [Indently's BBC News Headline scraper](https://www.youtube.com/watch?v=zo7yzIVpIJo) to scrape BBC news and New York Times headlines.
- `random_tarot.py` - Draw a random Major Arcana tarot card and show its meaning.
- `repeated_multiplication.py` - repeatedly multiply numbers.
- `retirement_calc.py` - calculate retirement.
- `savings_calc.py` - Calculate and export a 12‑month interest table for a savings account (principal, APY, monthly interest, and running balance).
- `timeline.py` - Generate a horizontal timeline PNG for a date range, with start/end labels, equidistant tick marks, and today highlighted if it falls inside the range.
- `wiki_articles.py` - Display the 10 most recently-updated articles.
- `word_count.py` - Count how many times a target word appears in a text file.
- `write_key.py` - asks for a key and value and adds it to a dictionary. If the dictionary doesn't exist, creates it.

## Radius

- `radius_notes.md` - Notes and step‑by‑step instructions for building a “draw a radius on a map” tool using Google Maps APIs and `folium`, including setup, code samples, and troubleshooting (e.g., `REQUEST_DENIED` / billing).
- `radius.py` - Python script that geocodes a hardcoded address (Empire State Building) with Google Maps, then uses `folium` to generate an HTML map (`map_with_radius.html`) showing a 1 km radius circle around the location.

## Wordplay

- `count_letters.py` - Count letters in a word.
- `define_word.py` - Define a word.
- `entername.py` - Enter your name and get greeted with the current time.
- `gen_pass.py` - Generate passphrase. Uses the `https://random-word-api.herokuapp.com/word` API endpoint to generate a passphrase.
- `gensen_worddict.py` - Expanded `random_sentence.py`. Pulls random words from the `https://random-word-api.herokuapp.com/word` API endpoint and strings them together to create a sentence, then verifies the sentence against the `language_tool_python` API.
- `givename.py` - Runs `entername.py` and passes in a hardcoded name.
- `random_phrase.py` - (Buggy) Generate random phrase.
- `random_sentence_save.py` - Same as `random_sentence.py` except saves to file.
- `word_or_phrase.py` - Asks if you want to generate a random phrase or define a word.

## YouTube downloaders

`youtube-downloader-app` is the more modern downloader to download videos and past livestreams including transcripts, comments, and live chat. `ytdownload` is the older version that is still useful for downloading livestreams. See [`python livechat.py`](#livechat-downloader) for details.

These use the `yt_dlp` [`YoutubeDL` Python class](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/YoutubeDL.py#L191) or [embedded CLI](https://github.com/yt-dlp/yt-dlp#embedding-yt-dlp) to download videos. You may want to install [`ffmpeg`](https://trac.ffmpeg.org/wiki/CompilationGuide/macOS) to handle some video conversion. Easiest way on macOS is through homebrew: `brew install ffmpeg`.

### youtube-downloader-app

Usage:

1. Run the application:

   ```zsh
   python src/main.py
   ```

2. Follow the prompts to enter the YouTube URL and choose your options regarding cookies and comments.

See [youtube-downloader-app README](/youtube-downloader-app/README.md) for more details.

### ytdownload

- `ytdownload/extract_functions.py` - Shared helpers for emoji/text extraction used by `download.py`.
- `ytdownload/download.py` - Download video, description, transcript, comments, and live chat; converts comments & live chat to CSV.

### ytcommon

Code shared by `youtube-downloader-app` and `ytdownload`, installed once with `pip install -e .` (see [Setup](#setup)):

- `ytcommon/disk.py` — the free disk space check run before a download starts. What it checks and when: [youtube-downloader-app README → "Free disk space check"](youtube-downloader-app/README.md#free-disk-space-check).

### youtube-study

Stand-alone analysis tools for files produced by `youtube-downloader-app` and `ytdownload`:

- `youtube-study/analysis/` — chat analysis (`analyze.py`), metadata extraction (`infojson2csv.py`), Kick chat filtering (`filter_chat.py`), Kick chat sentiment analysis with bot check (`kick-csv-analysis.py`), VOD offset backfill (`add_vod_offset.py`), timestamp converter (`timestamp_converter.py`).
- `youtube-study/convertcsv/convertcsv.py` — convert manually copied YouTube live chat text blocks to CSV.
- `youtube-study/word_frequency/word_freq.py` — count significant word frequencies in transcripts, filtering stopwords to surface names and places.
- `youtube-study/split_text/split_text.py` — split a large transcript into numbered files (default 16,000 characters each) to paste into an LLM chat window.
- `youtube-study/organize/rename_outputs.py` — rename download folders to `<upload_date>_<timestamp>_<video_id>` from the metadata inside them. Previews by default; `--apply` renames and writes an undo log.

### livechat downloader

To save live video and chat:

1. Copy the VIDEO_ID, which is the final segment in a YouTube URL, for example, `ABC123` in `https://www.youtube.com/watch?v=ABC123`.

2. Run the following to download the live chat and the video:

    ```zsh
    python livechat.py VIDEO_ID
    ```

    Without the VIDEO_ID, the script prompts for it. Add `--no-video` to capture the chat only.

3. The script opens a new terminal that downloads the live video from the start. If no terminal opens, run the command yourself:

    ```zsh
    yt-dlp --live-from-start -- VIDEO_ID
    ```

#### cookies

If the yt-dlp terminal shows the following error, sign in to YouTube in Firefox, quit Firefox, and run `python livechat.py --cookies VIDEO_ID`. The error:

```zsh
ERROR: [youtube] URL: Sign in to confirm you’re not a bot. Use --cookies-from-browser or --cookies for the authentication. See  https://github.com/yt-dlp/yt-dlp/wiki/FAQ#how-do-i-pass-cookies-to-yt-dlp  for how to manually pass cookies. Also see  https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies  for tips on effectively exporting YouTube cookies
```

`--cookies` runs this command for you. To run it by hand:

```zsh
yt-dlp --cookies-from-browser firefox --live-from-start -- URL
```

### Pass input from terminal

<https://superuser.com/questions/1409426/how-to-pass-input-to-a-script-from-terminal>

The following will start the program and begin downloading the `VIDEO_ID` provided in the link.

`printf '%s\n' "https://www.youtube.com/watch?v=VIDEO_ID" | python download.py`

### Twitter/x.com videos

To download using a guest token, use `yt-dlp X_URL`.

If you get the error "file name too long", use the following:

```zsh
yt-dlp -o "%(id)s.%(ext)s" X_URL
```

See more [Porteus forum discussion](https://forum.porteus.org/viewtopic.php?t=10408), [yt-dlp issue #5060](https://github.com/yt-dlp/yt-dlp/issues/5060), and [yt-dlp issue #1136](https://github.com/yt-dlp/yt-dlp/issues/1136).

***See [Using yt-dlp cookies](_doc/2024/Using_yt-dlp_cookies.md) if you need to log in to download***

### Instagram stories

Use `yt-dlp --cookies-from-browser firefox URL`.

See <https://github.com/yt-dlp/yt-dlp/issues/8290#issuecomment-1753826148>.

### Kick

For live streams, see [youtube-downloader-app → Live streams](youtube-downloader-app/README.md#live-streams--mainpy). This section covers replays.

Simple option:

```zsh
yt-dlp <kick_replay_url>
```

Previous option (if the above doesn't work, this is the old way):

[how-to-download-your-kick-replays](https://help.kick.com/en/articles/7832538-how-to-download-your-kick-replays)

1. Open your browser and press F12
2. Click the "Network" tab
3. Load the replay in your browser
4. In the network tab, search for m3u8
5. Right Click the file master.m3u8 and select Copy URL
6. Open your command line / terminal
7. If on Windows, go to the directory where the yt-dlp file has been installed
8. Run the following Command: ​`​yt-dlp <kick_replay_url>`

### merge files

Merge downloaded fragments with ffmpeg’s concat demuxer.

1. Create a file named filelist.txt with the files listed in order.

    ```txt
    file 'filename.f137.mp4.part'
    file 'filename.f140.mp4.part'
    ```

2. Run the ffmpeg command to merge them:

    ```zsh
    ffmpeg -f concat -safe 0 -i filelist.txt -c copy output.mp4
    ```

This will merge the fragments into output.mp4.

### Other download options

```python
# other options
ydl_opts = {
  'listformats': True, # list available formats
}

ydl_opts = {
  'format' : '00' # enter format ID
  'merge_output_format': 'mp4',  # Ensure the final output is in mp4 format
}

ydl_opts = {
  'format': 'bestvideo[height<=720]+bestaudio/best[height<=720]', # download up to 720p video
  'merge_output_format': 'mp4',  # Ensure the final output is in mp4 format
}
```

### Terminal commands

List formats

```zsh
yt-dlp -F "https://www.youtube.com/watch?v=VIDEO_ID"
```

Download best video and audio at the highest resolution

```zsh
yt-dlp -f "bestvideo+bestaudio/best" "https://www.youtube.com/watch?v=VIDEO_ID"
```

### Youtube live chat fetcher

- `ytdownload/livechat.py` - Fetch live chat during a live stream. Requires API key.
- Sign up to develop with the [Google Cloud Platform](https://console.cloud.google.com/), create a project, and activate the YouTube Data API v3.
- Create an `.env` file with `YOUTUBE_API_KEY=yourapikey` and `MAPS_API_KEY=yourmapsapikey`. `.env.example` lists every variable the scripts read.
- `livechat.py` downloads the video too unless you pass `--no-video`. It opens a terminal for yt-dlp only when the input resolves to an 11-character video ID.

## Additional documentation

- [programming_notes.md](_doc/programming_notes.md) — troubleshooting log
- [programming_reference.md](_doc/programming_reference.md) — reference notes and API links
- [_doc/README.md](_doc/README.md) — see for a full index of documentation files and session summaries.
