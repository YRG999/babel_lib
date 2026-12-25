import random
import re
import shutil
import time
from typing import Any, Dict, List, Optional, Set, Tuple, cast
from yt_dlp import YoutubeDL
from yt_dlp.utils import make_archive_id


# Pauses for BitChute, which stops answering connections from an address that
# sends too many requests in a short time: after a 24-video channel run its API
# server (api.bitchute.com) ignored most connections for well over 5 minutes.
# Values in seconds.
BITCHUTE_PAUSES = {
    # yt-dlp's own option: before each page or API request.
    'sleep_interval_requests': 1,
    # Ours, a random time in this range before each channel/playlist video
    # after the first is looked up (see _match_filter). Not yt-dlp's
    # 'sleep_interval': that waits just before the file download, after the
    # video's API requests, so a video whose requests time out gets no pause
    # and the metadata pass (no file download) gets none at all.
    'between_videos': (5, 15),
}

# Waits before each new try of a URL whose download failed with a timeout, in
# seconds. Covers a site that is slow for a moment; a rate limit that lasts
# longer still needs a break of an hour or more.
TIMEOUT_RETRY_WAITS = (30, 90)


def _is_bitchute_url(url: str) -> bool:
    return bool(re.search(r"(?:^|[/.])bitchute\.com/", url, re.IGNORECASE))


def _is_youtube_url(url: str) -> bool:
    return bool(re.search(r"(?:^|[/.])(?:youtube\.com|youtu\.be)/", url, re.IGNORECASE))


class _ErrorRecordingYoutubeDL(YoutubeDL):
    """A YoutubeDL that keeps the error messages it reports, to tell a timeout apart.

    With 'ignoreerrors', download() only returns a non-zero code; the reason
    is in the messages passed to report_error().
    """

    def __init__(self, *args, **kwargs):
        self.errors: List[str] = []
        super().__init__(*args, **kwargs)

    def report_error(self, message, *args, **kwargs):
        self.errors.append(str(message))
        return super().report_error(message, *args, **kwargs)


def _read_archive_ids(path: str) -> Set[str]:
    """Return the entries of a yt-dlp download archive (empty if it doesn't exist).

    Each line is "<extractor> <id>", e.g. "youtube abc123" — the same strings
    yt-dlp compares against, so the set can be handed back to it as a
    read-only `download_archive`.
    """
    try:
        with open(path, encoding='utf-8') as f:
            return {line.strip() for line in f if line.strip()}
    except FileNotFoundError:
        return set()


def _has_no_fragments(fmt) -> bool:
    """True if a DASH format's fragment list is known to be empty.

    Post-live videos (a stream that recently ended and isn't processed yet)
    get their fragment lists from one HEAD request per format. If that request
    fails, the format is still listed but has zero fragments, and downloading
    it fails with "The downloaded file is empty". Generator-based fragments
    (still-live streams) are callables and are left alone.
    """
    fragments = fmt.get('fragments')
    if fragments is None or callable(fragments):
        return False
    try:
        return len(fragments) == 0
    except Exception:
        return True


def _skip_empty_formats(spec: str):
    """Build a yt-dlp format selector for `spec` that skips empty formats.

    If a chosen format (or a part of a merged video+audio pick) has no
    fragments, it is removed and selection reruns, so the next-best working
    format is downloaded instead of an empty file. Only chosen formats are
    checked, so a normal video costs no extra requests.
    """
    inner = YoutubeDL({'quiet': True}).build_format_selector(spec)

    def select(ctx):
        formats = list(ctx['formats'])
        while True:
            chosen = list(inner({**ctx, 'formats': formats}))
            if not chosen:
                return
            bad_ids = {
                part['format_id']
                for f in chosen
                for part in f.get('requested_formats', (f,))
                if _has_no_fragments(part)
            }
            if not bad_ids:
                yield from chosen
                return
            print(f"Skipping format(s) {', '.join(sorted(bad_ids))}: "
                  "no fragments available, trying the next best.")
            formats = [f for f in formats if f.get('format_id') not in bad_ids]

    return select


# live_status values of channel/playlist entries that are skipped, as Kick
# channel downloads skip the current stream: a stream that is live now or
# scheduled has no finished video yet, and its live chat would be followed
# until the stream ends (or, for a scheduled one, starts and then ends).
SKIPPED_LIVE_STATUS = {
    'is_live': 'live now',
    'is_upcoming': "a scheduled stream that hasn't started",
}

PLAYLIST_TYPES = ('playlist', 'multi_video')


def _is_nested_playlist(ydl: YoutubeDL, entry: dict) -> bool:
    """True if a playlist entry is itself a playlist, e.g. a channel's Videos tab.

    The same test yt-dlp uses before applying a match filter: a 'url' entry
    is a video only if its extractor says the URL is a single video.
    """
    if entry.get('_type') in PLAYLIST_TYPES:
        return True
    if entry.get('_type') not in ('url', 'url_transparent'):
        return False
    try:
        return not ydl.get_info_extractor(entry['ie_key']).is_single_video(entry['url'])
    except Exception:
        return False


def _resolve(ydl: YoutubeDL, url: str, ie_key: Optional[str] = None) -> dict:
    """Read a URL without downloading, following redirects to a playlist.

    process=False reads only the page: a playlist's entries stay a lazy
    generator, so only the pages actually iterated are fetched.
    """
    info = ydl.extract_info(url, download=False, process=False, ie_key=ie_key) or {}
    for _ in range(5):  # a channel URL may redirect a few times
        if info.get('_type') not in ('url', 'url_transparent') or not _is_nested_playlist(ydl, info):
            break
        info = ydl.extract_info(info['url'], download=False, process=False,
                                ie_key=info.get('ie_key')) or {}
    return cast(dict, info)


def _archive_key(entry: dict) -> Optional[str]:
    """The download archive line for a playlist entry, e.g. "youtube abc123".

    yt-dlp's own format (make_archive_id), from the extractor that will
    download the entry, so it matches what the archive file records.
    """
    extractor = entry.get('ie_key') or entry.get('extractor_key')
    if not extractor or not entry.get('id'):
        return None
    return make_archive_id(extractor, entry['id'])


def _pick_videos(ydl: YoutubeDL, playlist: dict, limit: int, chosen: Set[str],
                 archived: Set[str], counts: Dict[str, int]) -> int:
    """Choose the first `limit` finished videos at each level of a playlist.

    Follows yt-dlp's 'playlistend' (the first `limit` entries of each
    playlist, and of a channel's tabs), except that live and scheduled
    streams don't count, and neither do videos already in the download
    archive (`archived`, its lines): those are skipped, so `limit` is the
    number of videos the run downloads. Adds the chosen video IDs to
    `chosen`, counts the archived ones in counts['archived'] and the live
    and scheduled ones in counts['live'], and returns
    the largest entry position used at any level, for 'playlistend'.
    """
    taken = last = deepest = 0
    if limit < 1:
        return 0
    for index, entry in enumerate(playlist.get('entries') or [], start=1):
        if not entry:
            continue
        if _is_nested_playlist(ydl, entry):
            sub = entry if entry.get('_type') in PLAYLIST_TYPES else _resolve(
                ydl, entry['url'], entry.get('ie_key'))
            if sub.get('_type') in PLAYLIST_TYPES:
                deepest = max(deepest, _pick_videos(ydl, sub, limit, chosen,
                                                    archived, counts))
        elif entry.get('live_status') in SKIPPED_LIVE_STATUS:
            counts['live'] = counts.get('live', 0) + 1
            continue
        elif _archive_key(entry) in archived:
            counts['archived'] = counts.get('archived', 0) + 1
            continue
        elif entry.get('id'):
            chosen.add(entry['id'])
        taken += 1
        last = index
        if taken >= limit:
            break  # stop before the next entry, which could cost another page request
    return max(last, deepest)


def _max_videos_summary(limit: int, n_chosen: int, deepest: int,
                        counts: Dict[str, int]) -> str:
    """The line printed after listing for --max-videos, before the downloads.

    yt-dlp numbers its "[download] Downloading item N of M" lines against
    'playlistend' (`deepest`), the furthest entry position the listing had
    to reach. With archived or live entries passed over, M is larger than
    --max-videos, which reads as if the limit were ignored; this says why.
    """
    line = f"  --max-videos {limit}: downloading {n_chosen} new video(s)."
    if deepest <= n_chosen:
        return line
    skipped = []
    if counts.get('archived'):
        skipped.append(f"{counts['archived']} already in the archive")
    if counts.get('live'):
        skipped.append(f"{counts['live']} live or scheduled")
    why = " and ".join(skipped) if skipped else "the others"
    return (f'{line} yt-dlp will show "item N of {deepest}" because it looks '
            f"through the newest {deepest} entries to find them; {why} are skipped.")


class YouTubeDownloader:
    def __init__(
        self,
        use_cookies: bool = False,
        download_comments: bool = False,
        metadata_only: bool = False,
        transcript_only: bool = False,
        comments_only: bool = False,
        max_videos: Optional[int] = None,
        archive: Optional[str] = None,
        comment_args: Optional[Dict[str, List[str]]] = None,
    ):
        self.filenames = []
        self.use_cookies = use_cookies
        self.download_comments = download_comments
        self.metadata_only = metadata_only
        self.transcript_only = transcript_only
        self.comments_only = comments_only
        self.max_videos = max_videos
        self.archive = archive
        # yt-dlp YouTube extractor arguments for comments ('max_comments',
        # 'comment_sort'), built by main.py. None or empty: yt-dlp's defaults.
        self.comment_args = comment_args
        # Set by the match filter when the URL being downloaded is a list.
        self._saw_list_entry = False
        # Set by the match filter once a BitChute list entry has been let
        # through, so every later one (in either pass) waits first.
        self._bitchute_entry_seen = False

    def _progress_hook(self, d):
        if d['status'] == 'finished':
            filename = d.get('filename')
            if filename:
                self.filenames.append(filename)
                print(f"Finished downloading: {filename}")

    def _warn_if_missing_ffmpeg(self) -> None:
        if not shutil.which('ffmpeg'):
            print(
                "Warning: FFmpeg not found. yt-dlp may download separate audio/video "
                "streams and fail to merge them. Install FFmpeg to get a single "
                "audio+video file."
            )

    def _comment_opts(self) -> dict:
        """Options that make a pass fetch comments, with any limit or sort order."""
        opts: dict = {'getcomments': True}
        if self.comment_args:
            opts['extractor_args'] = {'youtube': self.comment_args}
        return opts

    def _choose_videos(self, urls: List[str]) -> Tuple[Optional[Set[str]], int]:
        """For --max-videos: the video IDs to download and the 'playlistend' to use.

        Lists each channel/playlist without downloading and picks its first
        N finished videos not yet in the download archive, so neither a live
        or scheduled stream nor a video saved before takes one of the N
        places (as in a Kick channel download). Returns (None, N) when no URL
        is a playlist, or when the listing fails: then the plain first N
        entries are used, as before.
        """
        limit = cast(int, self.max_videos)
        opts: Dict[str, Any] = {'quiet': True, 'no_warnings': True,
                                'remote_components': ['ejs:github']}
        if self.use_cookies:
            opts['cookiesfrombrowser'] = ('firefox',)
        if any(_is_bitchute_url(url) for url in urls):
            # Listing a channel past many archived videos reads many pages.
            opts['sleep_interval_requests'] = BITCHUTE_PAUSES['sleep_interval_requests']
        # The archive this run reads; with --no-archive, nothing is skipped.
        archived = _read_archive_ids(self.archive) if self.archive else set()
        print(f"Listing the newest {limit} video(s) to download; live and scheduled "
              "streams and videos already in the archive don't count...")
        chosen: Set[str] = set()
        counts: Dict[str, int] = {}
        deepest = 0
        any_playlist = False
        try:
            with YoutubeDL(cast(Any, opts)) as ydl:
                for url in urls:
                    info = _resolve(ydl, url)
                    if info.get('_type') in PLAYLIST_TYPES:
                        any_playlist = True
                        deepest = max(deepest, _pick_videos(ydl, info, limit, chosen,
                                                            archived, counts))
        except Exception as e:
            print(f"Warning: couldn't list the videos first ({e}); "
                  f"using the first {limit} entries, which may include a live or "
                  "scheduled stream or videos already in the archive.")
            return None, limit
        if not any_playlist:
            return None, limit
        if counts.get('archived'):
            print(f"  Passed over {counts['archived']} video(s) already in the archive.")
        if not chosen:
            print("  No video left to download: every finished video listed is "
                  "already in the archive.")
        else:
            print(_max_videos_summary(limit, len(chosen), deepest, counts))
        return chosen, deepest or limit

    def _match_filter(self, chosen: Optional[Set[str]], bitchute: bool = False):
        """A yt-dlp match_filter that skips live and scheduled channel/playlist entries.

        Only entries of a channel or playlist are filtered (they carry a
        playlist_index); a video URL given directly downloads whatever its
        state, so a live stream can still be saved on purpose. With
        --max-videos, entries not in `chosen` are skipped too: 'playlistend'
        applies to every level, so another tab can reach further than needed.

        With `bitchute`, it also waits BITCHUTE_PAUSES['between_videos']
        before each entry it lets through, except the first of the run. yt-dlp
        calls it with incomplete=True after the archive check and just before
        looking the entry up, so the pause comes before the video's API
        requests, in both passes, and archived videos cost none.
        """
        def match(info, *, incomplete=False):
            if info.get('playlist_index') is None:
                return None
            # Read by _download_url: a URL that gave list entries is a
            # channel or playlist, which is retried only when an archive
            # skips the videos already saved.
            self._saw_list_entry = True
            title = info.get('title') or info.get('id') or 'entry'
            reason = SKIPPED_LIVE_STATUS.get(info.get('live_status'))
            if reason:
                return f'Skipping "{title}": {reason}'
            if chosen is not None and info.get('id') not in chosen:
                return f'Skipping "{title}": beyond --max-videos {self.max_videos}'
            if bitchute and incomplete:
                if self._bitchute_entry_seen:
                    wait = random.uniform(*BITCHUTE_PAUSES['between_videos'])
                    print(f"BitChute: pausing {wait:.1f} s before the next video...")
                    time.sleep(wait)
                self._bitchute_entry_seen = True
            return None
        return match

    def download_video_info_comments(self, urls: List[str]) -> List[str]:
        skip_video = self.metadata_only or self.transcript_only or self.comments_only
        if not skip_video:
            self._warn_if_missing_ffmpeg()

        base_opts = {
            'progress_hooks': [self._progress_hook],
            'ignoreerrors': True,
            'remote_components': ['ejs:github'],
        }
        if self.use_cookies:
            base_opts['cookiesfrombrowser'] = ('firefox',)
        bitchute = any(_is_bitchute_url(url) for url in urls)
        if bitchute:
            low, high = BITCHUTE_PAUSES['between_videos']
            print(f"BitChute: pausing {BITCHUTE_PAUSES['sleep_interval_requests']} s between "
                  f"requests and {low}-{high} s between the videos of a channel or "
                  "playlist, so the site doesn't limit requests from your address.")
            base_opts['sleep_interval_requests'] = BITCHUTE_PAUSES['sleep_interval_requests']
        chosen: Optional[Set[str]] = None
        if self.max_videos:
            # Channel/playlist URLs: only the first N finished videos (newest
            # first). Not 'max_downloads': it raises MaxDownloadsReached, which
            # would abort the loop below and skip the metadata pass.
            # 'playlistend' and the chosen IDs give both passes the same videos.
            chosen, base_opts['playlistend'] = self._choose_videos(urls)
        base_opts['match_filter'] = self._match_filter(chosen, bitchute)

        # Base for passes that write files but no media. Don't pin a format:
        # YouTube's current clients offer no combined audio+video format, so
        # 'best' fails with "Requested format is not available" and aborts
        # the pass before subtitles/info.json/comments are written. Ignoring
        # the no-formats error lets yt-dlp warn and carry on.
        meta_base = {
            **base_opts,
            'skip_download': True,
            'ignore_no_formats_error': True,
        }

        if self.comments_only:
            passes = [{
                **meta_base,
                'writeinfojson': True,
                **self._comment_opts(),
            }]
        elif self.transcript_only:
            passes = [{
                **meta_base,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['en', 'en-US', 'en-GB', 'en-AU'],
            }]
        elif self.metadata_only:
            metadata_opts = {
                **meta_base,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['en', 'en-US', 'en-GB', 'en-AU', 'live_chat'],
                'writedescription': True,
                'writeinfojson': True,
            }
            if self.download_comments:
                metadata_opts.update(self._comment_opts())
            passes = [metadata_opts]
        else:
            # Two passes: the video first, then metadata + live chat. Within a
            # single pass yt-dlp downloads subtitles (including a potentially
            # slow live chat replay) before the video; downloading the video
            # first, immediately after its URLs are extracted, gives YouTube the
            # least room to reject them (HTTP 403) under its 2026 anti-download
            # enforcement.
            metadata_opts = {
                **meta_base,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['en', 'en-US', 'en-GB', 'en-AU', 'live_chat'],
                'writedescription': True,
                'writeinfojson': True,
            }
            if self.download_comments:
                metadata_opts.update(self._comment_opts())
            video_opts = {
                **base_opts,
                # Prefer separate best video + best audio, and fall back to
                # single-file best, skipping formats with no fragments (e.g.
                # a post-live video's 1080p listed but not yet served).
                'format': _skip_empty_formats('bv*+ba/best'),
                # No 'check_formats': 'selected' — with yt-dlp 2026.10.26 a
                # failing format test raised "generator raised StopIteration"
                # and aborted the download instead of falling back.
                # Only force the final container to mp4, if possible.
                'merge_output_format': 'mp4',
            }
            passes = [video_opts, metadata_opts]

        if self.archive:
            if len(passes) == 2:
                # The video pass reads and writes the archive file: it skips
                # IDs already in it and records each video once it's saved
                # (a failed video isn't recorded, so the next run retries it).
                # The metadata pass must skip only the IDs archived *before*
                # this run — not the ones the video pass just added — so it
                # gets a snapshot set, which yt-dlp reads but never writes.
                archived_before = _read_archive_ids(self.archive)
                passes[0]['download_archive'] = self.archive
                passes[1]['download_archive'] = archived_before
            else:
                # skip_download passes only write the archive when forced.
                passes[0]['download_archive'] = self.archive
                passes[0]['force_write_download_archive'] = True

        try:
            for ydl_opts in passes:
                for url in urls:
                    self._download_url(ydl_opts, url)
            return self.filenames
        except Exception as e:
            print(f"Error: {e}")
            return []

    def _download_url(self, ydl_opts: dict, url: str) -> None:
        """Run one pass for one URL, trying again after a timeout.

        A single video is tried again whole. A channel or playlist is tried
        again only when this pass writes the archive file, so the videos it
        already saved are skipped; otherwise a new try would download them all
        a second time.
        """
        waits = list(TIMEOUT_RETRY_WAITS)
        while True:
            self._saw_list_entry = False
            with _ErrorRecordingYoutubeDL(cast(Any, ydl_opts)) as ydl:
                print(f"Processing: {url}")
                if ydl.download([url]) == 0:
                    return
                errors = ydl.errors
            timed_out = any('timed out' in e.lower() for e in errors)
            # A str is the archive file; the metadata pass gets a read-only set.
            resumable = isinstance(ydl_opts.get('download_archive'), str)
            if timed_out and waits and (resumable or not self._saw_list_entry):
                wait = waits.pop(0)
                print(f"A connection timed out. Trying {url} again in {wait} s...")
                time.sleep(wait)
                continue
            break
        print(f"Warning: yt-dlp reported errors for {url} — see output above.")
        if timed_out:
            print(
                "Hint: a connection timed out. If it keeps happening, the site may be "
                "limiting requests from your address: wait an hour or more, then "
                "download fewer videos at a time (--max-videos)."
            )
            if self._saw_list_entry and not resumable:
                if ydl_opts.get('download_archive') is None:
                    print("  It wasn't tried again, because without the download archive "
                          "(--no-archive) a new try would download every video again.")
                else:
                    # The metadata pass: its archive is a read-only set, so a
                    # new try couldn't skip the videos it already covered.
                    print("  The metadata pass wasn't tried again, because a new try "
                          "would fetch the details of every video again. Videos the "
                          "first pass saved are in the archive; a video's missing "
                          "description or .info.json can be fetched by running its "
                          "own URL with --metadata-only.")
        elif _is_youtube_url(url) and not self.use_cookies:
            print(
                'Hint: if the error says "Sign in to confirm your age" '
                "(or the video is members-only/private), re-run with "
                "--cookies while logged in to YouTube in Firefox."
            )