# YouTube Live Caption Fetcher

A Python tool that captures live transcriptions from YouTube live streams in real-time using local speech-to-text powered by Whisper.

## Features

- **Flexible URL Input**: Accept full YouTube URLs or video IDs
- **Local Transcription**: Uses mlx-whisper for on-device transcription (no API costs)
- **Apple Silicon Optimized**: Runs on GPU for fast transcription on M1/M2/M3 Macs
- **Real-Time Capture**: Transcribes audio in configurable chunks (default 10 seconds)
- **Multiple Model Sizes**: Choose accuracy vs. speed tradeoff
- **CSV Export**: Saves captions with timestamps to CSV
- **Automatic URL Refresh**: Handles stream URL expiration gracefully

## Requirements

- macOS with Apple Silicon (M1/M2/M3)
- Python 3.8+
- ffmpeg
- yt-dlp
- Required Python packages (see setup)

## Setup

### 1. Install Homebrew dependencies

```bash
brew install ffmpeg pkg-config
```

### 2. Install Python packages

```bash
pip install mlx-whisper yt-dlp pytz
```

Then install the repo's shared `ytcommon` package once, from the repo root: `pip install -e .`. The free disk space check comes from it. See the root README's "Setup".

The `mlx-whisper` installation includes these dependencies:

- `mlx` and `mlx-metal` - Apple's ML framework
- `torch` - PyTorch
- `huggingface_hub` - Model downloads
- `tiktoken` - Tokenization
- `numba` and `llvmlite` - JIT compilation

### 3. First Run Model Download

On first run, the Whisper model will be downloaded from Hugging Face:

- `tiny`: ~75 MB
- `base`: ~140 MB
- `small`: ~460 MB
- `medium`: ~1.5 GB
- `large-v3`: ~3 GB

## Usage

Run the script:

```zsh
python ytdownload/captions.py [--model SIZE] [--language CODE] [--chunk SECONDS] ["URL or video ID"]
```

| Argument | Effect |
| --- | --- |
| `URL or video ID` | Optional. With it, the script starts at once and asks nothing. Without it, the script asks for each setting (see [Without a URL](#without-a-url)). Quote URLs, because zsh expands an unquoted `?`. |
| `--model SIZE` | Whisper model: `tiny`, `base`, `small`, `medium`, `large` or `large-v3`. Default `base`. See [Model Selection Guide](#model-selection-guide). |
| `--language CODE` | Language of the speech, e.g. `en` for English. Default `en`. |
| `--chunk SECONDS` | Length of each audio chunk, a whole number of seconds. Default `10`. |

The URL can be in any of these formats:

- Full URL: `https://www.youtube.com/watch?v=VIDEO_ID`
- Short URL: `https://youtu.be/VIDEO_ID`
- Live URL: `https://www.youtube.com/live/VIDEO_ID`
- Just the ID: `VIDEO_ID`

### Example

```txt
$ python ytdownload/captions.py "https://www.youtube.com/watch?v=VIDEO_ID"

Extracted video ID: VIDEO_ID
Model: base, Language: en, Chunk: 10s

Starting caption capture for video: VIDEO_ID
Output file: /path/to/ytdownload/_output/captions_VIDEO_ID_20260120_143052.csv
Model: base, Language: en
Chunk duration: 10s
Press Ctrl+C to stop

Loading Whisper model (this may take a moment on first run)...
Starting audio capture...
2026-01-20 14:30:52 EST: Hello everyone, welcome to the stream...
2026-01-20 14:31:02 EST: Today we're going to be talking about...
```

To change one setting and keep the other defaults, add its flag:

```zsh
python ytdownload/captions.py --model small "https://www.youtube.com/watch?v=VIDEO_ID"
```

When the capture stops, for any reason, the script prints where the file is and which stream it came from:

```txt
Caption log saved to /path/to/ytdownload/_output/captions_VIDEO_ID_20260120_143052.csv
Stream: https://www.youtube.com/watch?v=VIDEO_ID
```

### Without a URL

Run with no URL and the script asks four questions: model size, language code, chunk duration, and the URL or video ID. Each of the first three shows its default in brackets, and Enter accepts it. A flag changes the value in the brackets, so `--language fr` makes the second question `Enter language code [fr]:`. An answer that isn't a model size or a whole number of seconds is asked again.

```txt
$ python ytdownload/captions.py

Enter model size [base]:
Enter language code [en]:
Enter chunk duration in seconds [10]:
Enter YouTube URL or video ID: https://www.youtube.com/watch?v=VIDEO_ID
```

### Where the file is saved

`ytdownload/_output/captions_VIDEO_ID_TIMESTAMP.csv`. The `_output/` folder sits next to the script, is created on the first run, and is the same one `livechat.py` uses. It doesn't matter which folder you run the command from. Git ignores the folder, so a capture can't end up in a commit.

## Model Selection Guide

| Model | Speed | Accuracy | Memory | Best For |
| ------- | ------- | ---------- | -------- | ---------- |
| tiny | Fastest | Basic | ~1 GB | Quick testing, clear audio |
| base | Fast | Good | ~1 GB | General use, recommended |
| small | Medium | Better | ~2 GB | Important recordings |
| medium | Slower | High | ~5 GB | Professional use |
| large-v3 | Slowest | Best | ~10 GB | Maximum accuracy needed |

## Output Format

The script creates a CSV file with the following columns:

- **Timestamp (ET)**: Eastern Time wall-clock timestamp of when the words were spoken. This is the primary time reference — computed as the moment the capture connected, plus the amount of audio read before this chunk, plus the segment's Start offset. Because it counts audio, not the clock, the times stay in step with the sound and never go backwards. They run later than the live moment by a roughly constant amount (see [Latency](#latency)).
- **Start**: Start time of the segment within its audio chunk (seconds). Not a wall-clock time — resets to 0 at the beginning of each chunk.
- **End**: End time of the segment within its audio chunk (seconds). Same frame of reference as Start.
- **Text**: The transcribed text. `[silence]` rows have an empty Start and End and indicate that no speech was detected for 5 or more consecutive minutes.

Example output:

```csv
Timestamp (ET),Start,End,Text
2026-01-20 14:30:52 EST,0.00,3.42,"Hello everyone, welcome to the stream"
2026-01-20 14:30:55 EST,3.42,7.18,"Today we're going to be talking about"
```

In this example, both rows come from the same 10-second audio chunk:

- `Start: 0.00, End: 3.42` — spoken in the first 3.4 seconds of the chunk
- `Start: 3.42, End: 7.18` — spoken from 3.4s to 7.2s into the chunk
- The **Timestamp** for each row is `chunk_capture_start + Start`, so it reflects the actual wall-clock time those words were spoken

Each transcribed segment is written to the CSV immediately. The file buffer is flushed to disk every 60 seconds, so in the worst case you could lose up to 60 seconds of captions if the process is killed ungracefully. A clean exit (Ctrl+C or stream ending naturally) always flushes before closing.

The last row includes the termination reason (stream ended, user interrupt, etc.)

## How It Works

1. **Stream URL Acquisition**: Uses yt-dlp to get the live audio stream URL
2. **Audio Capture**: one ffmpeg process stays connected to the stream and sends the sound to the script as raw audio, through a pipe
3. **Audio Chunking**: the script cuts that audio into chunks (default 10 seconds) by counting it. See [Why one ffmpeg, not one per chunk](#why-one-ffmpeg-not-one-per-chunk)
4. **Transcription**: Each chunk is transcribed using mlx-whisper on the GPU
5. **Output**: Captions are printed to console and saved to CSV
6. **Reconnecting**: if ffmpeg stops (the stream URL expired, or the network failed), the script checks that the stream is still live, fetches a new URL and starts ffmpeg again

### Architecture

```txt
YouTube Live Stream
       │
       ▼
   yt-dlp (get stream URL)
       │
       ▼
   ffmpeg (one process, raw audio through a pipe)
       │
       ▼
   captions.py (cut into chunks)
       │
       ▼
   mlx-whisper (transcribe on GPU)
       │
       ▼
   CSV file + console output
```

### Why one ffmpeg, not one per chunk

Up to version 1.4.0 the script started a new ffmpeg for every chunk. On some streams that wrote most caption lines several times. A new ffmpeg begins a few pieces behind the live point of the stream and reads them at download speed, so each new one re-read sound the one before already had.

With one ffmpeg that stays connected, every moment of sound is read once. "10 seconds" is an exact amount of data (320,000 bytes at the audio format Whisper uses), and the script reads that amount each time, waiting until it has arrived.

- **One small repeat is still possible** when ffmpeg has to be started again after a dropped connection or an expired URL. A restart begins at the newest piece of the stream, so at most about one piece (a few seconds) can be read twice. This happens rarely, perhaps once in several hours.
- How the problem was found, and the other fixes that were considered: [`_doc/programming_notes.md`](../_doc/programming_notes.md#captionspy-caption-lines-written-several-times).

## Cost & Runtime

**There are no API costs.** Everything runs locally on your Mac:

- `yt-dlp` fetches a stream URL from YouTube for free
- `ffmpeg` reads the audio directly from that URL
- `mlx-whisper` transcribes on your Apple Silicon GPU — no cloud, no tokens, no billing

The only resources consumed are electricity and GPU time on your own machine.

**It can run for hours.** The script is designed to run for the full duration of a live stream. The main limits are:

- **Stream URL expiration** — YouTube stream URLs expire periodically; ffmpeg then stops, and the script fetches a new URL and starts it again
- **Disk space** — audio is kept in memory, a few chunks at most, and never written to disk; only the CSV grows
- **GPU memory** — the Whisper model stays loaded the whole time (~500 MB for `base`); no other memory accumulates

The only things that stop it are Ctrl+C, the stream ending naturally, or five reconnections in a row that produce no audio.

### What the always-open ffmpeg costs

Keeping one ffmpeg running for the whole capture is safe, and cheaper than the earlier design. It does the same job as a media player left playing the stream.

| Resource | Cost | Why it doesn't grow |
| --- | --- | --- |
| ffmpeg's memory | about 15 MB | It holds only the piece of audio it is working on |
| Audio waiting in the script | under 5 MB at the very most | A 10-second chunk is 0.64 MB, and the waiting line holds at most 5 chunks |
| The pipe between them | 64 KB or less | The operating system fixes its size |
| CPU for ffmpeg | close to 0% of one core | Decoding audio is light work |
| The Whisper model | ~500 MB for `base` | The largest cost by far. It was the same before the change |

- **Measured on 2026-12-14** with a stand-in live stream: ffmpeg stayed between 14 and 16.5 MB for three minutes. A run of several hours has not been measured. Activity Monitor shows the `ffmpeg` process if you want to watch one.
- **If transcription falls behind,** memory still doesn't grow. The waiting line fills, the pipe fills, and ffmpeg pauses until there is room. In a test where nothing read the pipe for 40 seconds, ffmpeg sat at 15.5 MB and 0% CPU. The cost is that the captions fall further behind the live stream. That can happen with a large model on a slower Mac; a smaller model fixes it.
- **Compared with one ffmpeg per chunk:** that design started a new program, made a new secure connection and fetched the playlist again every few seconds. One long-running ffmpeg does each of those once.

#### In plain English

Think of a garden hose filling buckets. The tap (ffmpeg) runs the whole time, and you carry each full bucket (10 seconds of sound) to be emptied (transcribed). The hose holds a fixed, small amount of water however long the tap is open, so leaving it on doesn't flood anything. If you fall behind and all your buckets are full, the hose has a nozzle that stops the flow until you bring an empty one back: nothing spills, you are just running late. The earlier design unscrewed the hose and screwed it back on for every bucket.

## Latency

The transcription delay is approximately:

- **Chunk duration** (default 10s) + **Transcription time** (~1-3s for base model)
- Total: ~11-15 seconds behind the audio the script receives
- The audio itself arrives a little behind the live stream, because ffmpeg starts a few pieces back from the live point (about 15 seconds on a stream with 5-second pieces). The first chunks therefore appear quickly, and the times in the CSV run later than the moment the words were spoken by about that much.

For lower latency, reduce chunk duration (e.g., 5 seconds), but this may affect accuracy for sentences that span chunk boundaries.

## Error Handling

The script handles:

- Stream URL expiration (new URL, ffmpeg restarted)
- Network errors and timeouts (a connection that sends nothing for 30 seconds is dropped and restarted)
- ffmpeg capture failures (up to five restarts in a row without audio)
- Transcription errors
- Keyboard interrupts (Ctrl+C)
- Stream ending naturally
- A full disk, checked once at start before the settings questions: with less than 1 GB free on the disk that holds `_output/`, the script exits. How the check works: [youtube-downloader-app README → "Free disk space check"](../youtube-downloader-app/README.md#free-disk-space-check)

All errors are logged, and the CSV file includes the termination reason.

## Tips

- Start with the `base` model - it's a good balance of speed and accuracy
- Use shorter chunk durations (5-7s) for lower latency if needed
- The script works best with clear audio; background music may affect accuracy
- You can run this alongside `livechat.py` to capture both chat and captions
- Press Ctrl+C to stop - the CSV is saved with all captured captions

## Troubleshooting

### "yt-dlp error" or no stream URL

- Verify the video ID is correct
- Ensure the stream is currently live
- Check your internet connection

### Transcription is slow

- Use a smaller model (tiny or base)
- Increase chunk duration to reduce processing overhead
- Ensure no other GPU-intensive tasks are running

### "mlx-whisper not found"

- Run: `pip install mlx-whisper`
- Ensure you're using the correct Python environment

### ffmpeg errors

- Verify ffmpeg is installed: `which ffmpeg`
- Try: `brew reinstall ffmpeg`

### Model download fails

- Check internet connection
- Try a smaller model first
- Hugging Face may have rate limits; try again later

## Comparison with livechat.py

| Feature | livechat.py | captions.py |
| --------- | ------------- | ----------------- |
| Data source | YouTube API | Audio stream |
| Captures | Chat messages | Spoken words |
| API key needed | Yes | No |
| Quota limits | Yes (10k/day) | No |
| Works offline | No | After model download |
| Latency | ~5 seconds | ~10-15 seconds |

## License

Part of the babel_lib repository.

## Related Documentation

- [CHANGELOG_captions.md](CHANGELOG_captions.md) - Version history
- [README.md](README.md) - ytdownload toolkit overview
