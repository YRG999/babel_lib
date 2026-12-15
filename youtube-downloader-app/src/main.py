# CLI for downloading YouTube videos, metadata, and transcripts using yt-dlp.
# Converts subtitles to plain text and live chat to CSV automatically.
# For Kick live streams, tries yt-dlp first and falls back to kick_live_downloader.

import glob
import os
import re
import signal
import subprocess
from typing import Dict, List, Optional
import click
from downloader import YouTubeDownloader
from extract_comments import extract_comments_to_csv
from vtt_to_text import vtt_to_text
from livechat_to_csv import livechat_json_to_csv

# Download archive files given by name only (--archive channel_archive.txt) are kept here,
# next to this script. The folder is gitignored: the files list video IDs.
ARCHIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive")


def _resolve_archive_path(archive: str) -> str:
    """Return the absolute path of the --archive file.

    A bare file name goes in ARCHIVE_DIR (created if missing), whatever folder
    the command is run from. A path that names a folder is used as given.
    """
    if os.path.dirname(archive):
        return os.path.abspath(archive)
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    return os.path.join(ARCHIVE_DIR, archive)


def get_new_output_folder(base_name="output"):
    """Find a new output folder name like output1, output2, ..."""
    i = 1
    while True:
        folder = f"{base_name}{i}"
        if not os.path.exists(folder):
            os.makedirs(folder)
            return folder
        i += 1

def convert_transcripts():
    """Convert all VTT files to plain text (vtt_to_text drops repeated caption lines)."""
    vtt_files = glob.glob("*.vtt")
    if not vtt_files:
        click.echo("No .vtt subtitle files found to convert.", err=True)
    for vtt_file in vtt_files:
        vtt_to_text(vtt_file)


def convert_livechat():
    """Convert all live chat NDJSON files to CSV."""
    livechat_json_files = glob.glob("*.live_chat.json")
    for livechat_file in livechat_json_files:
        csv_file = livechat_file.rsplit('.', 1)[0] + '_livechat.csv'
        livechat_json_to_csv(livechat_file, csv_file)

def extract_comments():
    """Extract comments from info.json to CSV. Returns the info.json path, or None."""
    info_json_files = glob.glob("*.info.json")
    if info_json_files:
        latest_info_json = max(info_json_files, key=os.path.getctime)
        comments_csv = latest_info_json.replace('.info.json', '_comments.csv')
        extract_comments_to_csv(latest_info_json, comments_csv)
        return latest_info_json
    click.echo("No .info.json file found for comment extraction.", err=True)
    return None

# Containers a finished YouTube video download ends up in (audio-only .m4a
# doesn't count — it means the video part failed).
VIDEO_EXTENSIONS = ('.mp4', '.mkv', '.webm')

def _is_kick_live_url(url: str) -> bool:
    """Return True if url looks like a Kick channel page (live stream), not a VOD or clip."""
    # Kick live:  kick.com/username
    # Kick VOD:   kick.com/username/videos/UUID
    # Kick clip:  kick.com/username/clips/ID  or  kick.com/username?clip=...
    return bool(re.match(r"https?://(?:www\.)?kick\.com/[^/?#]+/?$", url))

def _is_kick_vod_url(url: str) -> bool:
    """Return True if url looks like a Kick VOD (contains /videos/UUID)."""
    return bool(re.search(r"kick\.com/[^/?#]+/videos/[0-9a-f-]{36}", url, re.IGNORECASE))

def _is_kick_channel_videos_url(url: str) -> bool:
    """Return True if url is a Kick channel's video page, kick.com/username/videos."""
    return bool(re.match(r"https?://(?:www\.)?kick\.com/[^/?#]+/videos/?$", url))

def _try_ytdlp(url: str, out_pattern: str) -> bool:
    """Run yt-dlp as a subprocess. Returns True if it exits cleanly."""
    result = subprocess.run(["yt-dlp", "-o", out_pattern, "--", url])
    return result.returncode == 0

def _sabr_ytdlp_path() -> str:
    """Path to the yt-dlp binary in the repo-root venv-sabr virtualenv."""
    repo_root = os.path.abspath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )
    return os.path.join(repo_root, "venv-sabr", "bin", "yt-dlp")

def _comment_extractor_args(max_comments: Optional[int] = None,
                            max_parents: Optional[int] = None,
                            max_replies: Optional[int] = None,
                            max_replies_per_thread: Optional[int] = None,
                            max_depth: Optional[int] = None,
                            comment_sort: Optional[str] = None) -> Dict[str, List[str]]:
    """Build yt-dlp's YouTube extractor arguments for the comment options.

    yt-dlp takes the five limits as one positional list, 'max_comments':
    total, parents, replies, replies per thread, depth. A limit that wasn't
    given is sent as 'all'. Only the keys that were set are returned, so an
    empty dict means "yt-dlp's defaults".
    """
    args: Dict[str, List[str]] = {}
    limits = [max_comments, max_parents, max_replies, max_replies_per_thread, max_depth]
    if any(limit is not None for limit in limits):
        args['max_comments'] = ['all' if limit is None else str(limit) for limit in limits]
    if comment_sort:
        args['comment_sort'] = [comment_sort]
    return args

def _format_extractor_args(args: Dict[str, List[str]]) -> str:
    """Format extractor arguments as yt-dlp's command line writes them: 'a=1,2;b=3'."""
    return ";".join(f"{key}={','.join(values)}" for key, values in args.items())

def _download_youtube_sabr(url: str, cookies: bool, comments: bool,
                           comments_only: bool = False,
                           max_videos: Optional[int] = None,
                           archive: Optional[str] = None,
                           comment_args: Optional[Dict[str, List[str]]] = None) -> bool:
    """Download a YouTube video via the SABR dev build of yt-dlp in venv-sabr.

    SABR is YouTube's own streaming protocol; it is not subject to the per-URL
    data cap YouTube applies to regular https media URLs on distrusted IPs
    (e.g. VPN exits). Support comes from the unmerged yt-dlp PR #13515, so it
    lives in a separate virtualenv instead of the pinned stable yt-dlp.
    With comments_only, skips the media and fetches only the info JSON with
    comments (mirrors downloader.py's comments_only pass).
    Returns True if yt-dlp exits cleanly.
    """
    ytdlp = _sabr_ytdlp_path()
    if not os.path.exists(ytdlp):
        raise click.ClickException(
            "--sabr / --sabr-comments-only require the venv-sabr virtualenv at the repo root "
            "(see README 'SABR downloads'). Create it with:\n"
            "  python -m venv venv-sabr\n"
            '  venv-sabr/bin/pip install "yt-dlp[default,curl-cffi] @ '
            'git+https://github.com/yt-dlp/yt-dlp.git@refs/pull/13515/head" '
            "yt-dlp-getpot-wpc\n"
            "Google Chrome must be installed (the wpc token provider drives a "
            "logged-out, throwaway Chrome instance)."
        )
    # yt-dlp keeps only the last --extractor-args given for an extractor, so
    # everything for YouTube goes into one argument.
    youtube_args: Dict[str, List[str]] = {}
    if not comments_only:
        youtube_args['formats'] = ['duplicate']
    if comment_args and (comments or comments_only):
        youtube_args.update(comment_args)
    if comments_only:
        cmd = [
            ytdlp,
            "--skip-download",
            # Comments don't need media; don't abort if no formats resolve.
            "--ignore-no-formats-error",
            "--write-info-json", "--write-comments",
            "-o", "%(title)s.%(ext)s",
        ]
    else:
        cmd = [
            ytdlp,
            # Prefer SABR formats; fall back to the regular selectors if absent.
            "-f", "bv*[protocol=sabr]+ba[protocol=sabr]/b[protocol=sabr]/bv*+ba/best",
            "--merge-output-format", "mp4",
            "--write-subs", "--write-auto-subs",
            "--sub-langs", "en,en-US,en-GB,en-AU,live_chat",
            "--write-description", "--write-info-json",
            "-o", "%(title)s.%(ext)s",
        ]
        if comments:
            cmd.append("--write-comments")
    if youtube_args:
        cmd += ["--extractor-args", "youtube:" + _format_extractor_args(youtube_args)]
    if cookies:
        cmd += ["--cookies-from-browser", "firefox"]
    if max_videos:
        cmd += ["--playlist-end", str(max_videos)]
    if archive:
        cmd += ["--download-archive", archive]
        if comments_only:
            # --skip-download runs only write the archive when forced.
            cmd.append("--force-write-archive")
    cmd += ["--", url]
    # New process group: if the wpc PO token provider's nodriver Chrome fails
    # to attach and yt-dlp retries, the orphaned Chrome is left in this same
    # group (never closed by the plugin) even after yt-dlp itself has exited.
    # subprocess.run() discards the pid (its CompletedProcess has none), so
    # Popen is used directly to keep it for the killpg cleanup below.
    proc = subprocess.Popen(cmd, start_new_session=True)
    returncode = proc.wait()
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass  # expected: no leftover processes in the group
    else:
        click.echo(
            "Killed a leftover process in the SABR yt-dlp process group "
            "(likely an orphaned Chrome instance from a failed PO token attempt).",
            err=True,
        )
    return returncode == 0

def _fallback_kick_live(url: str, out: str) -> bool:
    """Fall back to kick_live_downloader for a Kick live stream."""
    from kick_live_downloader import download_kick_live
    click.echo("yt-dlp failed — falling back to kick_live_downloader (Playwright + ffmpeg)...")
    click.echo("Note: if Cloudflare blocks the headless browser, re-run kick_live_downloader.py directly with --headful.")
    return download_kick_live(page_url=url, out=out)

@click.command()
@click.argument('url')
@click.option('--cookies', is_flag=True, default=False,
              help='Use cookies from Firefox browser.')
@click.option('--comments', is_flag=True, default=False,
              help='Download and extract comments to CSV.')
@click.option('--metadata-only', is_flag=True, default=False,
              help='Skip video download; fetch metadata, subtitles, and live chat, '
                   'then convert transcripts and live chat.')
@click.option('--transcript-only', is_flag=True, default=False,
              help='Download subtitles only and convert to plain text.')
@click.option('--comments-only', is_flag=True, default=False,
              help='Download comments only (no video, subtitles, or live chat) '
                   'and extract to CSV. The info JSON is kept.')
@click.option('--video-only', is_flag=True, default=False,
              help='(Kick VOD or channel) Download video only, skip chat.')
@click.option('--chat-only', is_flag=True, default=False,
              help='(Kick VOD or channel) Download chat only, skip video.')
@click.option('--chat-delay', default=300, show_default=True,
              help='(Kick VOD or channel) Delay between chat API requests in milliseconds (min 100).')
@click.option('--sabr', is_flag=True, default=False,
              help='(YouTube full-download or --comments-only mode) Download via the SABR '
                   'dev build of yt-dlp in venv-sabr. Works around YouTube limiting regular '
                   'downloads to a few hundred KB on distrusted IPs (e.g. VPN exits). Slower: '
                   'YouTube paces SABR delivery.')
@click.option('--sabr-comments-only', is_flag=True, default=False,
              help='Shorthand for --sabr --comments-only: fetch only comments via the '
                   'SABR dev build in venv-sabr.')
@click.option('--max-videos', type=click.IntRange(min=1), default=None,
              help='(YouTube channel/playlist, Kick channel /videos page) Only process '
                   'the first N entries (for a channel, the N newest). A Kick stream '
                   'that is live now is never counted.')
@click.option('--archive', type=click.Path(dir_okay=False), default=None,
              help='(YouTube, Kick channel) Download archive file: skip videos already '
                   'recorded in it and record new ones, so a channel download can be '
                   'resumed. Use a separate file per mode (YouTube: full / '
                   '--metadata-only / --transcript-only / --comments-only; Kick: full / '
                   '--video-only / --chat-only). A file name alone is kept in '
                   'src/archive/; a path with a folder is used as given.')
@click.option('--max-comments', type=click.IntRange(min=0), default=None,
              help='(With --comments / --comments-only) Fetch at most N comments in total, '
                   'replies included. The five --max-* comment options are the fields of '
                   "yt-dlp's max_comments, in the same order; one left out means no limit.")
@click.option('--max-comment-parents', type=click.IntRange(min=0), default=None,
              help='(With --comments / --comments-only) At most N top-level comments.')
@click.option('--max-comment-replies', type=click.IntRange(min=0), default=None,
              help='(With --comments / --comments-only) At most N replies in total; '
                   '0 fetches no replies.')
@click.option('--max-replies-per-thread', type=click.IntRange(min=0), default=None,
              help='(With --comments / --comments-only) At most N replies under any one '
                   'comment.')
@click.option('--max-comment-depth', type=click.IntRange(min=1), default=None,
              help='(With --comments / --comments-only) How many levels to fetch: '
                   '1 = top-level comments only, 2 = also their replies.')
@click.option('--comment-sort', type=click.Choice(['top', 'new']), default=None,
              help='(With --comments / --comments-only) Order to fetch comments in: '
                   "top comments first, or newest first (yt-dlp's default).")
def main(url, cookies, comments, metadata_only, transcript_only, comments_only, video_only, chat_only, chat_delay, sabr, sabr_comments_only, max_videos, archive, max_comments, max_comment_parents, max_comment_replies, max_replies_per_thread, max_comment_depth, comment_sort):
    """Download a YouTube video (or just its metadata/transcript) and convert outputs.

    URL is the full video URL. Always quote it in zsh/bash to prevent
    the shell from interpreting '?' as a glob wildcard:

        python src/main.py "https://www.youtube.com/watch?v=VIDEO_ID"

    For Kick VODs, downloads video and full chat history:

        python src/main.py "https://kick.com/username/videos/UUID"

    For a Kick channel's video page, downloads the N newest finished VODs
    (a stream that is live now is skipped), each into its own kick_outputN/:

        python src/main.py --max-videos 5 "https://kick.com/username/videos"

    For Kick live streams, yt-dlp is tried first. If it fails, the download
    automatically falls back to kick_live_downloader (Playwright + ffmpeg):

        python src/main.py "https://kick.com/username"

    By default, downloads the video, subtitles, description, and info JSON,
    then converts subtitles to plain text (repeated caption lines removed)
    and live chat to CSV.
    Comments are not downloaded unless --comments is specified.

    --comments-only skips everything except comments: they are extracted to
    <title>_comments.csv. The .info.json is kept for debugging or
    re-extracting the CSV later. Combine it with --sabr (or use the
    --sabr-comments-only shorthand) to fetch comments via venv-sabr.

    To fetch only some comments, e.g. the top 100 or the newest 100,
    without replies:

        python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort top "URL"

        python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort new "URL"
    """
    # Expand the shorthand first so it goes through the same checks below.
    if sabr_comments_only:
        sabr = comments_only = True

    if sum([metadata_only, transcript_only, comments_only]) > 1:
        raise click.UsageError(
            "--metadata-only, --transcript-only, and --comments-only are mutually exclusive."
        )

    if sabr and (metadata_only or transcript_only):
        raise click.UsageError(
            "--sabr only applies to the full download mode and --comments-only."
        )
    is_kick = (_is_kick_vod_url(url) or _is_kick_live_url(url)
               or _is_kick_channel_videos_url(url))
    if sabr and is_kick:
        raise click.UsageError("--sabr is YouTube-only.")
    if (max_videos or archive) and (_is_kick_vod_url(url) or _is_kick_live_url(url)):
        raise click.UsageError(
            "--max-videos and --archive work for YouTube and for a Kick channel's "
            "video page (kick.com/<username>/videos), not a single Kick VOD or live stream."
        )
    if _is_kick_channel_videos_url(url) and (
            cookies or comments or comments_only or metadata_only or transcript_only):
        raise click.UsageError(
            "--cookies, --comments, --comments-only, --metadata-only and --transcript-only "
            "are YouTube-only. For a Kick channel, use --video-only or --chat-only."
        )
    comment_args = _comment_extractor_args(
        max_comments, max_comment_parents, max_comment_replies,
        max_replies_per_thread, max_comment_depth, comment_sort,
    )
    if comment_args and is_kick:
        raise click.UsageError("The comment limit and sort options are YouTube-only.")
    if comment_args and not (comments or comments_only):
        raise click.UsageError(
            "The comment limit and sort options need --comments or --comments-only."
        )
    if comment_args:
        # The same text works in a plain yt-dlp command:
        #   yt-dlp --extractor-args "youtube:<this>" ...
        click.echo(f"yt-dlp comment settings: {_format_extractor_args(comment_args)}")
    if archive:
        # Resolve now: the download runs after chdir into a new outputN/
        # folder, where a relative path would start a fresh archive each run.
        given = archive
        archive = _resolve_archive_path(given)
        click.echo(f"Download archive: {archive}")
        if not os.path.dirname(given) and os.path.isfile(given) and not os.path.exists(archive):
            # An archive made before 2.11.0 sits in the folder the command was
            # run from. It is no longer read, so say so before re-downloading.
            click.echo(
                f"Warning: {given} exists in the current folder but is not used. "
                f"Archives named without a folder are kept in {ARCHIVE_DIR}. "
                f"Move it there to keep its history, or pass it as ./{given}."
            )

    if _is_kick_channel_videos_url(url):
        click.echo(f"Detected Kick channel video page: {url}")
        from kick_vod_downloader import download_channel, parse_channel_url
        download_channel(parse_channel_url(url), max_videos, archive,
                         video_only, chat_only, chat_delay)
        return

    if _is_kick_vod_url(url):
        click.echo(f"Detected Kick VOD URL: {url}")
        from kick_vod_downloader import main as kick_vod_main
        args = [url]
        if video_only:
            args.append("--video-only")
        if chat_only:
            args.append("--chat-only")
        args += ["--chat-delay", str(chat_delay)]
        kick_vod_main(args, standalone_mode=False)
        return

    output_folder = get_new_output_folder()
    original_cwd = os.getcwd()
    os.chdir(output_folder)
    # A full YouTube download should leave a video file; the other modes don't.
    expects_video = not (_is_kick_live_url(url) or metadata_only
                         or transcript_only or comments_only)
    interrupted = False

    try:
        if _is_kick_live_url(url):
            # Try yt-dlp first; fall back to Playwright + ffmpeg on failure.
            click.echo(f"Detected Kick live stream URL: {url}")
            click.echo("Attempting download with yt-dlp...")
            success = _try_ytdlp(url, out_pattern="%(title)s.%(ext)s")
            if not success:
                success = _fallback_kick_live(url, out="kick_live.mp4")
            if not success:
                raise click.ClickException(
                    "Both yt-dlp and kick_live_downloader failed. "
                    "Try running kick_live_downloader.py directly with --headful."
                )
        elif sabr and comments_only:
            click.echo("Downloading comments via SABR dev build (venv-sabr)...")
            if not _download_youtube_sabr(url, cookies, comments, comments_only=True,
                                          max_videos=max_videos, archive=archive,
                                          comment_args=comment_args):
                raise click.ClickException("SABR comments download failed.")
            # Keep the .info.json — useful for debugging and re-extracting the CSV.
            extract_comments()
        elif sabr:
            click.echo("Downloading via SABR dev build (venv-sabr)...")
            if not _download_youtube_sabr(url, cookies, comments,
                                          max_videos=max_videos, archive=archive,
                                          comment_args=comment_args):
                raise click.ClickException("SABR download failed.")
            convert_transcripts()
            convert_livechat()
            if comments:
                extract_comments()
        else:
            downloader = YouTubeDownloader(
                use_cookies=cookies,
                download_comments=comments,
                metadata_only=metadata_only,
                transcript_only=transcript_only,
                comments_only=comments_only,
                max_videos=max_videos,
                archive=archive,
                comment_args=comment_args,
            )
            downloader.download_video_info_comments([url])

            if comments_only:
                # Keep the .info.json — useful for debugging and re-extracting the CSV.
                extract_comments()
            else:
                convert_transcripts()
                if not transcript_only:
                    convert_livechat()
                    if comments:
                        extract_comments()

    except KeyboardInterrupt:
        interrupted = True
        raise

    finally:
        os.chdir(original_cwd)
        saved = os.listdir(output_folder)
        if interrupted:
            # Ctrl-C: report a cancellation, not a failed download.
            if saved:
                click.echo(f"Interrupted — partial output in: {output_folder}", err=True)
            else:
                click.echo(f"Interrupted — nothing was saved in {output_folder}.", err=True)
        elif saved and expects_video and archive and not any(
            f.lower().endswith(VIDEO_EXTENSIONS) for f in saved
        ):
            # Normal when every video was already in the archive (only the
            # channel/playlist's own .info.json is written then).
            click.echo(
                f"No new video saved in {output_folder}. Videos already in the "
                "archive are skipped; if a new one was expected, check the output "
                "above for errors.",
                err=True,
            )
        elif saved and expects_video and not any(
            f.lower().endswith(VIDEO_EXTENSIONS) for f in saved
        ):
            click.echo(
                f"Warning: no video file was saved in {output_folder} — only "
                "metadata/chat. Check the output above for errors.",
                err=True,
            )
        elif saved:
            click.echo(f"All output files saved in: {output_folder}")
        else:
            click.echo(
                f"Warning: {output_folder} is empty — the download likely failed. "
                "Check the output above for errors.",
                err=True,
            )

if __name__ == "__main__":
    main()
