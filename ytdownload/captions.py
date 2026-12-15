# captions.py
#   - Capture live transcriptions from YouTube live streams using yt-dlp + Whisper
#   - See README_captions.md for usage instructions and CHANGELOG_captions.md for version history.
#   - Usage: python captions.py [--model SIZE] [--language CODE] [--chunk SECONDS] [URL or video ID]
#   - With a URL it starts at once; without one it asks for each setting.
#   - Uses mlx-whisper (optimized for Apple Silicon)

import argparse
import os
import sys
import time
import csv
import logging
import re
import subprocess
import tempfile
import threading
import queue
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional
import pytz
from ytcommon.disk import LowDiskSpace, require_free_space

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(message)s')

# Defaults, used by the command-line flags and by the questions
DEFAULT_MODEL = "base"
DEFAULT_LANGUAGE = "en"
DEFAULT_CHUNK_SECONDS = 10

# Whisper model sizes and their mlx-whisper model names
MODEL_MAP = {
    'tiny': 'mlx-community/whisper-tiny-mlx',
    'base': 'mlx-community/whisper-base-mlx',
    'small': 'mlx-community/whisper-small-mlx',
    'medium': 'mlx-community/whisper-medium-mlx',
    'large': 'mlx-community/whisper-large-v3-mlx',
    'large-v3': 'mlx-community/whisper-large-v3-mlx',
}

# Caption CSVs are saved here: a gitignored folder next to this script, whatever
# directory the command is run from. livechat.py uses the same folder.
OUTPUT_DIR = Path(__file__).resolve().parent / "_output"

# Free disk space needed at start. The captions CSV is small and audio is kept
# in memory, so this only catches a disk that is already full.
MIN_FREE_GB = 1

VIDEO_ID_RE = re.compile(r'[0-9A-Za-z_-]{11}')

# Audio format Whisper expects: 16,000 samples a second, one channel,
# each sample a 2-byte number. So one second of audio is 32,000 bytes.
SAMPLE_RATE = 16000
BYTES_PER_SECOND = SAMPLE_RATE * 2


def check_dependencies() -> dict:
    """Check for required dependencies and return status."""
    status = {
        'yt-dlp': False,
        'ffmpeg': False,
        'mlx-whisper': False,
    }

    # Check yt-dlp
    try:
        result = subprocess.run(['yt-dlp', '--version'], capture_output=True, text=True)
        status['yt-dlp'] = result.returncode == 0
    except FileNotFoundError:
        pass

    # Check ffmpeg
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
        status['ffmpeg'] = result.returncode == 0
    except FileNotFoundError:
        pass

    # Check mlx-whisper
    try:
        import mlx_whisper
        status['mlx-whisper'] = True
    except ImportError:
        pass

    return status


def extract_video_id(url_or_id: str) -> str:
    """Extract video ID from YouTube URL or return as-is if already an ID."""
    if not any(pattern in url_or_id for pattern in ['youtube.com', 'youtu.be']):
        return url_or_id

    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
        r'(?:embed\/)([0-9A-Za-z_-]{11})',
        r'(?:watch\?v=)([0-9A-Za-z_-]{11})',
    ]

    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)

    return url_or_id


class LiveCaptionFetcher:
    """Fetch and transcribe live captions from YouTube streams."""

    def __init__(
        self,
        model_size: str = DEFAULT_MODEL,
        language: str = DEFAULT_LANGUAGE,
        chunk_duration: int = DEFAULT_CHUNK_SECONDS,
    ):
        """
        Initialize the caption fetcher.

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large, large-v3)
            language: Language code for transcription
            chunk_duration: Duration of each audio chunk in seconds
        """
        self.model_size = model_size
        self.language = language
        self.chunk_duration = chunk_duration
        self.eastern = pytz.timezone('US/Eastern')
        self._stop_event = threading.Event()
        self._ffmpeg: Optional[subprocess.Popen] = None  # the running audio capture

        # Map model sizes to mlx-whisper model names
        self.model_map = MODEL_MAP

    def _is_stream_live(self, video_id: str) -> bool:
        """Check if a YouTube stream is currently live."""
        url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            result = subprocess.run(
                ['yt-dlp', '--print', 'is_live', '--no-warnings', url],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode == 0:
                return result.stdout.strip().lower() == 'true'
        except Exception:
            pass
        return False

    def _get_stream_url(self, video_id: str) -> Optional[str]:
        """Get the audio stream URL for a YouTube video."""
        url = f"https://www.youtube.com/watch?v={video_id}"

        try:
            result = subprocess.run(
                [
                    'yt-dlp',
                    '-f', 'bestaudio/best',
                    '-g',  # Get URL only
                    '--no-warnings',
                    url,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
            else:
                logging.error(f"yt-dlp error: {result.stderr}")
                return None

        except subprocess.TimeoutExpired:
            logging.error("Timeout getting stream URL")
            return None
        except Exception as e:
            logging.error(f"Error getting stream URL: {e}")
            return None

    def _stream_audio_chunks(
        self,
        video_id: str,
        temp_dir: str,
        audio_queue: queue.Queue,
    ) -> None:
        """
        Read the stream's audio and put it on the queue in chunks.
        Runs in a separate thread.

        One ffmpeg process runs for as long as the connection lasts and sends
        raw audio down a pipe, so every moment of audio is read exactly once.
        (Starting a new ffmpeg for each chunk re-read audio the chunk before
        already had: _doc/programming_notes.md → "captions.py: caption lines
        written several times".) ffmpeg is restarted only when it stops: the
        stream URL expired, the network failed, or the stream ended.
        """
        logging.info("Starting audio capture...")
        consecutive_failures = 0
        max_failures = 5
        first_connection = True
        error_log = os.path.join(temp_dir, "ffmpeg_errors.log")

        try:
            while not self._stop_event.is_set():
                got_audio = False
                stream_url = self._get_stream_url(video_id)
                if stream_url:
                    got_audio = self._read_audio(
                        stream_url, audio_queue, error_log, from_live_edge=not first_connection,
                    )
                    first_connection = False

                if self._stop_event.is_set():
                    break

                # ffmpeg stopped, or there was no URL. Find out why.
                if got_audio:
                    consecutive_failures = 0
                else:
                    consecutive_failures += 1

                if not self._is_stream_live(video_id):
                    logging.info("Stream is no longer live, stopping")
                    break

                if consecutive_failures >= max_failures:
                    logging.error(f"Too many consecutive failures ({max_failures}), stopping")
                    break

                reason = self._last_ffmpeg_error(error_log)
                logging.info(f"Audio connection stopped{reason}; reconnecting...")
                # Wait a little longer after each failure in a row: 2, 4, 8... seconds
                self._stop_event.wait(min(2 ** max(consecutive_failures, 1), 30))
        except Exception as e:
            logging.error(f"Error capturing audio: {e}")
        finally:
            # Signal end of stream
            self._put(audio_queue, None)

    def _read_audio(
        self,
        stream_url: str,
        audio_queue: queue.Queue,
        error_log: str,
        from_live_edge: bool,
    ) -> bool:
        """Run one ffmpeg until it stops, cutting its audio into chunks.

        Returns True if at least one chunk was read. from_live_edge is used
        when reconnecting: ffmpeg then starts at the newest piece of the
        stream, not three pieces back, so less audio is read a second time.
        """
        import numpy as np

        chunk_bytes = self.chunk_duration * BYTES_PER_SECOND
        ffmpeg_cmd = [
            'ffmpeg',
            '-nostdin',
            '-loglevel', 'error',
            # Give up on a connection that sends nothing for 30 s (microseconds)
            '-rw_timeout', '30000000',
        ]
        # These two options exist only for HLS streams (a playlist of short
        # pieces), which is what YouTube serves for a live stream
        if 'm3u8' in stream_url:
            # Give up after about a minute without new audio, not ffmpeg's
            # default of 1000 reloads of the playlist
            ffmpeg_cmd += ['-m3u8_hold_counters', '12']
            if from_live_edge:
                ffmpeg_cmd += ['-live_start_index', '-1']
        ffmpeg_cmd += [
            '-i', stream_url,
            '-vn',  # No video
            '-f', 's16le',  # Raw samples, no file header
            '-acodec', 'pcm_s16le',
            '-ar', str(SAMPLE_RATE),  # 16kHz for Whisper
            '-ac', '1',  # Mono
            '-',  # Write to the pipe
        ]

        chunk_index = 0
        with open(error_log, 'wb') as errors:
            process = subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=errors)
        self._ffmpeg = process
        assert process.stdout is not None  # set because stdout=PIPE
        capture_start = datetime.now(self.eastern)

        try:
            while not self._stop_event.is_set():
                # Waits until a whole chunk has arrived; shorter only when ffmpeg stops
                data = process.stdout.read(chunk_bytes)
                data = data[:len(data) - (len(data) % 2)]  # whole 2-byte samples only

                if len(data) >= BYTES_PER_SECOND:  # ignore a tail under one second
                    audio = np.frombuffer(data, np.int16).astype(np.float32) / 32768.0
                    # The chunk's time comes from the amount of audio read so far,
                    # so the times stay in step with the sound
                    chunk_start = capture_start + timedelta(seconds=chunk_index * self.chunk_duration)
                    self._put(audio_queue, (audio, chunk_start))
                    chunk_index += 1

                if len(data) < chunk_bytes:
                    break  # ffmpeg stopped
        finally:
            self._stop_ffmpeg()
            # Closed here, by the thread that reads it, never by the main thread
            process.stdout.close()
            self._ffmpeg = None

        return chunk_index > 0

    def _put(self, audio_queue: queue.Queue, item) -> None:
        """Put an item on the queue, giving up once the capture has been stopped."""
        while True:
            try:
                audio_queue.put(item, timeout=1)
                return
            except queue.Full:
                if self._stop_event.is_set():
                    return

    def _stop_ffmpeg(self) -> None:
        """Stop the running ffmpeg, if there is one. Safe to call from either thread."""
        process = self._ffmpeg
        if process is None:
            return
        if process.poll() is None:
            # Stopped at once, not asked to finish: ffmpeg writes only to the
            # pipe, so there is no file it could leave half-written, and it can
            # take seconds to answer a request while it waits on the network
            process.kill()
        process.wait()

    def _last_ffmpeg_error(self, error_log: str) -> str:
        """Return ffmpeg's last error line for a log message, without any URL.

        Stream URLs carry signed access values, so they are replaced.
        """
        try:
            with open(error_log, 'r', encoding='utf-8', errors='replace') as f:
                lines = [line.strip() for line in f if line.strip()]
        except OSError:
            return ""
        if not lines:
            return ""
        return " (" + re.sub(r'https?://\S+', '<redacted>', lines[-1])[:200] + ")"

    def _transcribe_chunk(self, audio_file) -> list:
        """Transcribe an audio chunk (samples in memory, or a file path) and return segments."""
        import mlx_whisper

        model_name = self.model_map.get(self.model_size, 'mlx-community/whisper-base')

        try:
            result: dict = mlx_whisper.transcribe(
                audio_file,
                path_or_hf_repo=model_name,
                language=self.language,
                condition_on_previous_text=False,
            )
            return [
                seg for seg in result.get('segments', [])
                if seg.get('no_speech_prob', 0) < 0.6
                and seg.get('compression_ratio', 0) < 2.4
                and not re.search(r'\b(\w+)\b(?:\s+\1){3,}', seg.get('text', ''), re.IGNORECASE)
            ]
        except Exception as e:
            logging.error(f"Transcription error: {e}")
            return []

    def fetch_live_captions(self, video_id: str, flush_interval: int = 60) -> None:
        """
        Fetch and transcribe live captions from a YouTube stream.

        Args:
            video_id: YouTube video ID
            flush_interval: How often to flush CSV to disk (seconds)
        """
        self._stop_event.clear()

        timestamp = datetime.now(self.eastern).strftime("%Y%m%d_%H%M%S")
        OUTPUT_DIR.mkdir(exist_ok=True)
        filename = OUTPUT_DIR / f"captions_{video_id}_{timestamp}.csv"

        logging.info(f"Starting caption capture for video: {video_id}")
        logging.info(f"Output file: {filename}")
        logging.info(f"Model: {self.model_size}, Language: {self.language}")
        logging.info(f"Chunk duration: {self.chunk_duration}s")
        logging.info("Press Ctrl+C to stop\n")

        # Pre-load model by doing a test transcription
        logging.info("Loading Whisper model (this may take a moment on first run)...")
        import mlx_whisper
        model_name = self.model_map.get(self.model_size, 'mlx-community/whisper-base-mlx')

        audio_queue = queue.Queue(maxsize=5)
        last_flush_time = time.time()
        last_output_time = datetime.now(self.eastern)
        silence_marker_interval = 300  # seconds (5 minutes)
        termination_reason = None

        with tempfile.TemporaryDirectory() as temp_dir:
            # Start audio streaming thread
            audio_thread = threading.Thread(
                target=self._stream_audio_chunks,
                args=(video_id, temp_dir, audio_queue),
                daemon=True,
            )
            audio_thread.start()

            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Timestamp (ET)', 'Start', 'End', 'Text'])

                try:
                    while True:
                        try:
                            item = audio_queue.get(timeout=self.chunk_duration + 15)
                        except queue.Empty:
                            logging.warning("Audio queue timeout, checking stream...")
                            if not audio_thread.is_alive():
                                termination_reason = "Audio stream ended"
                                break
                            continue

                        if item is None:
                            termination_reason = "Stream ended"
                            break

                        audio, chunk_start_time = item

                        # Transcribe the chunk
                        segments = self._transcribe_chunk(audio)

                        wrote_speech = False
                        for segment in segments:
                            # Calculate actual timestamp
                            seg_start = segment.get('start', 0)
                            seg_end = segment.get('end', 0)
                            segment_time = chunk_start_time + timedelta(seconds=seg_start)
                            timestamp_str = segment_time.strftime('%Y-%m-%d %H:%M:%S %Z')

                            text = segment.get('text', '').strip()
                            if text:
                                print(f"{timestamp_str}: {text}")
                                writer.writerow([
                                    timestamp_str,
                                    f"{seg_start:.2f}",
                                    f"{seg_end:.2f}",
                                    text,
                                ])
                                last_output_time = datetime.now(self.eastern)
                                wrote_speech = True

                        if not wrote_speech:
                            now = datetime.now(self.eastern)
                            silence_secs = (now - last_output_time).total_seconds()
                            if silence_secs >= silence_marker_interval:
                                timestamp_str = now.strftime('%Y-%m-%d %H:%M:%S %Z')
                                print(f"{timestamp_str}: [silence]")
                                writer.writerow([timestamp_str, '', '', '[silence]'])
                                last_output_time = now

                        # Periodic flush
                        current_time = time.time()
                        if current_time - last_flush_time >= flush_interval:
                            f.flush()
                            last_flush_time = current_time

                except KeyboardInterrupt:
                    logging.info("\nInterrupted by user.")
                    termination_reason = "Interrupted by user"
                except Exception as e:
                    logging.error(f"Unexpected error: {e}")
                    termination_reason = f"Error: {e}"
                finally:
                    self._stop_event.set()
                    # The capture thread may be waiting for audio; stopping
                    # ffmpeg ends that wait
                    self._stop_ffmpeg()

                    if termination_reason:
                        writer.writerow(['Termination Reason:', termination_reason, '', ''])
                    f.flush()

                    logging.info(f"\nCaption log saved to {filename}")
                    # Only a plain 11-character ID is shown as a link
                    if VIDEO_ID_RE.fullmatch(video_id):
                        logging.info(f"Stream: https://www.youtube.com/watch?v={video_id}")

        # Wait for audio thread to finish
        audio_thread.join(timeout=5)


def print_dependency_instructions(status: dict) -> None:
    """Print installation instructions for missing dependencies."""
    print("\nMissing dependencies:")

    if not status['yt-dlp']:
        print("\n  yt-dlp: pip install yt-dlp")

    if not status['ffmpeg']:
        print("\n  ffmpeg:")
        print("    macOS:   brew install ffmpeg")
        print("    Ubuntu:  sudo apt install ffmpeg")
        print("    Windows: https://ffmpeg.org/download.html")

    if not status['mlx-whisper']:
        print("\n  mlx-whisper: pip install mlx-whisper")
        print("    (Optimized for Apple Silicon Macs)")

    print()


def positive_int(text: str) -> int:
    """argparse type for --chunk: a whole number greater than zero."""
    try:
        value = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a whole number of seconds")
    if value <= 0:
        raise argparse.ArgumentTypeError("seconds must be a whole number greater than 0")
    return value


def parse_args(argv=None) -> argparse.Namespace:
    """Parse the command-line arguments."""
    arg_parser = argparse.ArgumentParser(
        description="Transcribe a YouTube live stream to CSV with Whisper. "
                    "With a URL it starts at once; without one it asks for each setting."
    )
    arg_parser.add_argument(
        "url", nargs="?",
        help="YouTube URL or video ID (quote URLs). Prompted for if omitted.",
    )
    arg_parser.add_argument(
        "--model", choices=list(MODEL_MAP), default=DEFAULT_MODEL,
        help="Whisper model size (default %(default)s).",
    )
    arg_parser.add_argument(
        "--language", default=DEFAULT_LANGUAGE, metavar="CODE",
        help="Language code of the speech (default %(default)s).",
    )
    arg_parser.add_argument(
        "--chunk", type=positive_int, default=DEFAULT_CHUNK_SECONDS, metavar="SECONDS",
        help="Length of each audio chunk in seconds (default %(default)s).",
    )
    return arg_parser.parse_args(argv)


def ask_settings(args: argparse.Namespace) -> None:
    """Ask for each setting and the URL, and store the answers in args.

    Each question offers the value from the command line (or the default) in
    brackets; pressing Enter accepts it.
    """
    print("Whisper model sizes (runs on Apple Silicon GPU):")
    print("  tiny   - Fastest, least accurate")
    print("  base   - Good balance [default]")
    print("  small  - Better accuracy")
    print("  medium - High accuracy")
    print("  large-v3 - Best accuracy (requires more memory)")
    print()

    while True:
        answer = input(f"Enter model size [{args.model}]: ").strip().lower() or args.model
        if answer in MODEL_MAP:
            args.model = answer
            break
        print(f"  Not a model size. Choose one of: {', '.join(MODEL_MAP)}")

    args.language = input(f"Enter language code [{args.language}]: ").strip().lower() or args.language

    while True:
        answer = input(f"Enter chunk duration in seconds [{args.chunk}]: ").strip()
        if not answer:
            break
        try:
            args.chunk = positive_int(answer)
            break
        except argparse.ArgumentTypeError as e:
            print(f"  {e}")

    args.url = input("Enter YouTube URL or video ID: ").strip()


def main():
    # Parsed first, so --help works without the dependencies installed
    args = parse_args()

    # Check dependencies
    status = check_dependencies()
    missing = [k for k, v in status.items() if not v]

    if missing:
        print("Error: Missing required dependencies")
        print_dependency_instructions(status)
        sys.exit(1)

    # Once, before the settings prompts, so a full disk is reported first
    try:
        require_free_space(str(OUTPUT_DIR), MIN_FREE_GB, "the captions capture")
    except LowDiskSpace as e:
        print(f"Error: {e}")
        sys.exit(1)

    # A URL on the command line starts at once; without one, ask for everything
    if not args.url:
        ask_settings(args)

    model_size = args.model
    language = args.language
    chunk_duration = args.chunk
    video_id = extract_video_id(args.url)

    print(f"\nExtracted video ID: {video_id}")
    print(f"Model: {model_size}, Language: {language}, Chunk: {chunk_duration}s")
    print()

    # Create fetcher and start
    fetcher = LiveCaptionFetcher(
        model_size=model_size,
        language=language,
        chunk_duration=chunk_duration,
    )

    fetcher.fetch_live_captions(video_id)


if __name__ == "__main__":
    main()
