# CLI for downloading YouTube videos, metadata, and transcripts using yt-dlp.
# Converts subtitles to plain text and live chat to CSV automatically.
# For Kick live streams, tries yt-dlp first and falls back to kick_live_downloader.

import glob
import os
import re
import signal
import subprocess
from typing import Any, Dict, List, Optional, cast
import click
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError
from ytcommon.disk import LowDiskSpace, require_free_space
from downloader import YouTubeDownloader
from extract_comments import extract_comments_to_csv
from vtt_to_text import vtt_to_text
from livechat_to_csv import livechat_json_to_csv

# Download archive files are kept here, next to this script, when named without
# a folder (the default name, or --archive-name channel_archive.txt). The folder
# is gitignored: the files list video IDs.
ARCHIVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive")

# Free disk space needed before a YouTube or Kick live download starts. Kick VODs
# are checked one by one in kick_vod_downloader.py, from each VOD's length.
MIN_VIDEO_FREE_GB = 10
MIN_TEXT_FREE_GB = 1


def _resolve_archive_path(archive: str) -> str:
    """Return the absolute path of the download archive file.

    A bare file name goes in ARCHIVE_DIR (created if missing), whatever folder
    the command is run from. A path that names a folder is used as given.
    """
    if os.path.dirname(archive):
        return os.path.abspath(archive)
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    return os.path.join(ARCHIVE_DIR, archive)


class _SilentLogger:
    """A yt-dlp logger that discards every message."""

    def debug(self, msg: str) -> None:
        pass

    info = warning = error = debug


def _archive_channel(url: str, cookies: bool) -> str:
    """Return "<site>_<channel>" for the default archive file name.

    Kick URLs and YouTube @handle URLs hold the channel name. For any other
    YouTube URL (watch?v=, youtu.be, playlist, /channel/ID) yt-dlp looks up
    the channel's @handle, which takes a few seconds; "youtube_other" if that fails.
    A BitChute video URL is looked up the same way ("bitchute_other" if that fails).
    """
    m = re.search(r"kick\.com/([^/?#]+)", url)
    if m:
        return f"kick_{m.group(1)}"
    m = re.search(r"bitchute\.com/channel/([^/?#]+)", url)
    if m:
        return f"bitchute_{m.group(1)}"
    m = re.search(r"youtube\.com/@([^/?#]+)", url)
    if m:
        return f"youtube_{m.group(1)}"
    # A BitChute video URL: look its channel up, like a YouTube one.
    site = "bitchute" if re.search(r"bitchute\.com/", url, re.IGNORECASE) else "youtube"

    click.echo("Looking up the channel name for the download archive...")
    opts: Dict[str, Any] = {'quiet': True, 'no_warnings': True,
                            'remote_components': ['ejs:github'],
                            # quiet still prints errors; a failed lookup is
                            # reported below instead.
                            'logger': _SilentLogger()}
    if cookies:
        opts['cookiesfrombrowser'] = ('firefox',)
    try:
        # cast: yt-dlp types its options as a TypedDict, as in downloader.py.
        with YoutubeDL(cast(Any, opts)) as ydl:
            # process=False: read the page only, without resolving formats or
            # a playlist's entries.
            info = ydl.extract_info(url, download=False, process=False) or {}
    except DownloadError as e:
        info = {}
        # "ERROR: [youtube] <id>: This video is unavailable" -> the last part only
        reason = str(e).splitlines()[0] if str(e) else ""
        reason = re.sub(r"^ERROR:\s*(\[[^\]]*\]\s*[^:\s]+:\s*)?", "", reason)
    else:
        reason = "no channel name in the page"
    if site == "bitchute":
        # BitChute's channel_id is the name in bitchute.com/channel/<name>/, so a
        # video shares its channel's archive; its uploader_id is a profile ID.
        channel = info.get('channel_id') or ''
    else:
        # uploader_id is the @handle, the same name a youtube.com/@handle URL gives.
        channel = (info.get('uploader_id') or info.get('channel_id') or '').lstrip('@')
    if not channel:
        click.echo(f"  Couldn't find the channel ({reason}); using {site}_other.")
        return f"{site}_other"
    return f"{site}_{channel}"


def _default_archive_name(url: str, cookies: bool, mode: Optional[str]) -> str:
    """Return the default archive file name, e.g. kick_<user>_chat-only.txt.

    Each mode gets its own file: a mode that skips the video still records the
    ID, and a shared file would make a later full download skip that video.
    """
    name = _archive_channel(url, cookies)
    if mode:
        name += f"_{mode}"
    return re.sub(r"[^\w\-]", "_", name) + ".txt"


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

# BitChute's own pages at bitchute.com/<word>, which are not channel names.
_BITCHUTE_RESERVED_PATHS = {
    'video', 'channel', 'playlist', 'embed', 'torrent', 'search', 'profile',
    'accounts', 'notifications', 'settings', 'help', 'api', 'static',
}

def _normalize_bitchute_url(url: str) -> str:
    """Rewrite a short BitChute channel URL into the form yt-dlp recognizes.

    yt-dlp's BitChute channel extractor matches only bitchute.com/channel/<name>/.
    The short form bitchute.com/<name> falls through to yt-dlp's generic
    extractor, which fails. Any other URL is returned unchanged.
    """
    m = re.match(r"https?://(?:www\.|old\.)?bitchute\.com/([^/?#]+)/?$", url, re.IGNORECASE)
    if not m or m.group(1).lower() in _BITCHUTE_RESERVED_PATHS:
        return url
    new_url = f"https://www.bitchute.com/channel/{m.group(1)}/"
    click.echo(f"Using BitChute channel URL: {new_url}")
    return new_url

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
              help='(YouTube or BitChute channel/playlist, Kick channel /videos page) '
                   'Download N videos: for a channel, the N newest not yet in the '
                   'download archive. Videos in the archive, and streams that are '
                   'live now or scheduled, are never counted.')
@click.option('--archive-name', 'archive', type=click.Path(dir_okay=False), default=None,
              help='(YouTube, Kick VOD or channel) Download archive file to use instead '
                   'of the default. Every download keeps an archive: videos already '
                   'recorded in it are skipped and new ones are recorded, so a channel '
                   'download can be resumed. The default is <site>_<channel>.txt in '
                   'src/archive/, with the mode added for the other modes (e.g. '
                   'kick_<user>_chat-only.txt). A file name alone is kept in '
                   'src/archive/; a path with a folder is used as given. Use a separate '
                   'file per mode.')
@click.option('--no-archive', is_flag=True, default=False,
              help='Keep no download archive: download even videos recorded in one, '
                   'and record nothing.')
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
def main(url, cookies, comments, metadata_only, transcript_only, comments_only, video_only, chat_only, chat_delay, sabr, sabr_comments_only, max_videos, archive, no_archive, max_comments, max_comment_parents, max_comment_replies, max_replies_per_thread, max_comment_depth, comment_sort):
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

    For a BitChute channel, the short URL bitchute.com/<name> is rewritten to
    bitchute.com/channel/<name>/, the form yt-dlp recognizes:

        python src/main.py --max-videos 5 "https://www.bitchute.com/<name>"

    By default, downloads the video, subtitles, description, and info JSON,
    then converts subtitles to plain text (repeated caption lines removed)
    and live chat to CSV.
    Comments are not downloaded unless --comments is specified.

    Every download except a Kick live stream keeps a download archive in
    src/archive/ (e.g. youtube_<handle>.txt, kick_<user>_chat-only.txt), so
    videos downloaded before are skipped. --no-archive turns it off;
    --archive-name picks another file.

    --comments-only skips everything except comments: they are extracted to
    <title>_comments.csv. The .info.json is kept for debugging or
    re-extracting the CSV later. Combine it with --sabr (or use the
    --sabr-comments-only shorthand) to fetch comments via venv-sabr.

    To fetch only some comments, e.g. the top 100 or the newest 100,
    without replies:

        python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort top "URL"

        python src/main.py --comments-only --max-comments 100 --max-comment-replies 0 --comment-sort new "URL"
    """
    # First, so every check and the archive name see the URL yt-dlp will get.
    url = _normalize_bitchute_url(url)
    # Expand the shorthand before the checks, so it goes through them too.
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
    if max_videos and (_is_kick_vod_url(url) or _is_kick_live_url(url)):
        raise click.UsageError(
            "--max-videos works for YouTube and for a Kick channel's video page "
            "(kick.com/<username>/videos), not a single Kick VOD or live stream."
        )
    if archive and no_archive:
        raise click.UsageError("--archive-name and --no-archive are mutually exclusive.")
    if (archive or no_archive) and _is_kick_live_url(url):
        raise click.UsageError(
            "A Kick live stream keeps no download archive, so --archive-name and "
            "--no-archive don't apply."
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
    named = bool(archive)
    if not (archive or no_archive or _is_kick_live_url(url)):
        mode = next((m for m, on in [
            ("metadata-only", metadata_only), ("transcript-only", transcript_only),
            ("comments-only", comments_only), ("video-only", video_only),
            ("chat-only", chat_only)] if on), None)
        archive = _default_archive_name(url, cookies, mode)
    if archive:
        # Resolve now: the download runs after chdir into a new outputN/
        # folder, where a relative path would start a fresh archive each run.
        given = archive
        archive = _resolve_archive_path(given)
        click.echo(f"Download archive: {archive}")
        if (named and not os.path.dirname(given) and os.path.isfile(given)
                and not os.path.exists(archive)):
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
        from kick_vod_downloader import download_from_url
        download_from_url(url, video_only, chat_only, chat_delay, archive)
        return

    # Once, before the folder is made. A full disk is rare, and yt-dlp itself
    # stops with an error if the disk fills during the download.
    if metadata_only or transcript_only or comments_only:
        need_gb, what = MIN_TEXT_FREE_GB, "this download"
    else:
        need_gb, what = MIN_VIDEO_FREE_GB, "a video download"
    try:
        require_free_space(os.getcwd(), need_gb, what)
    except LowDiskSpace as e:
        raise click.ClickException(str(e))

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
                "archive are skipped (use --no-archive to download them again); "
                "if a new one was expected, check the output above for errors.",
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
        elif archive:
            # Normal for a video already in the archive: both passes skip it.
            os.rmdir(output_folder)
            click.echo(
                "Nothing new to download: everything at this URL is already in the "
                "download archive (use --no-archive to download it again). If "
                "something new was expected, check the output above for errors.",
                err=True,
            )
        else:
            click.echo(
                f"Warning: {output_folder} is empty — the download likely failed. "
                "Check the output above for errors.",
                err=True,
            )

if __name__ == "__main__":
    main()
