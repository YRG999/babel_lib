# Downloads a Kick.com VOD video and its full chat history to CSV + NDJSON.
# Chat is fetched via time-windowed polling of the Kick chat history API.

import csv
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone, timedelta

import click
import requests

from ytcommon.disk import LowDiskSpace, require_free_space

# Kick retired GET on the old single-video endpoint (kick.com/api/v1/video/{uuid}
# now answers 405, Allow: DELETE). VOD details come from the channel's video list
# instead. The newer list (web.kick.com) uses the same new-style IDs as browser
# URLs; the older one (kick.com/api/v2) is kept only to map old-style IDs.
KICK_CHANNEL_API = "https://kick.com/api/v2/channels/{slug}"
KICK_CHANNEL_VODS_API = "https://web.kick.com/api/v1/channels/{channel_id}/videos"
KICK_LEGACY_VODS_API = "https://kick.com/api/v2/channels/{slug}/videos"
KICK_VOD_PAGE = "https://kick.com/{slug}/videos/{vod_id}"
KICK_CHAT_API = "https://web.kick.com/api/v1/chat/{channel_id}/history"
START_TIME_MATCH_SECS = 5
CHAT_WINDOW_SECS = 5
DEFAULT_CHAT_DELAY_MS = 300
REQUEST_TIMEOUT = 30
MAX_RETRIES = 5

# Free disk space needed before a VOD starts. Kick's 1080p60 VODs come to about
# 2.5 GB per hour of stream (measured from full-length downloads); 3 leaves room.
# Chat files are a few MB, so chat-only needs little.
VIDEO_GB_PER_HOUR = 3
MIN_VIDEO_FREE_GB = 10
MIN_CHAT_FREE_GB = 1

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}


class KickNotFoundError(click.ClickException):
    pass


class VodFailed(click.ClickException):
    """A VOD's download failed after its kick_outputN/ folder was made."""

    def __init__(self, message: str, output_folder: str):
        super().__init__(message)
        self.output_folder = output_folder


def read_kick_archive(archive: str | None) -> set[str]:
    """Return the VOD IDs recorded in a download archive ("kick <id>" lines)."""
    if not archive or not os.path.exists(archive):
        return set()
    with open(archive, encoding="utf-8") as f:
        return {parts[1] for parts in (line.split() for line in f)
                if len(parts) == 2 and parts[0] == "kick"}


def record_kick_archive(archive: str | None, vod_id: str) -> None:
    """Add a VOD to the download archive once it has downloaded without error."""
    if archive:
        with open(archive, "a", encoding="utf-8") as f:
            f.write(f"kick {vod_id}\n")


def parse_vod_url(url: str) -> tuple[str, str]:
    m = re.search(r"kick\.com/([^/?#]+)/videos/([0-9a-f-]{36})", url)
    if not m:
        raise click.BadParameter(f"Could not find a channel and VOD UUID in URL: {url}")
    return m.group(1), m.group(2)


def parse_channel_url(url: str) -> str:
    """Return the channel name from a channel's video page, kick.com/<username>/videos."""
    m = re.match(r"https?://(?:www\.)?kick\.com/([^/?#]+)/videos/?$", url)
    if not m:
        raise click.BadParameter(f"Not a Kick channel video page (kick.com/<username>/videos): {url}")
    return m.group(1)


def fetch_with_retry(url: str, params: dict | None = None) -> dict:
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            if resp.status_code == 429:
                wait = 10 * (attempt + 1)
                click.echo(f"  Rate limited — waiting {wait}s...", err=True)
                time.sleep(wait)
                continue
            # 404 and 405 are permanent: retrying can't help. Other 4xx, such as
            # a Cloudflare 403, can be transient, so those still go through the
            # retry loop.
            if resp.status_code == 404:
                raise KickNotFoundError(f"404 Not Found: {url}")
            if resp.status_code == 405:
                raise click.ClickException(
                    f"405 Method Not Allowed: {url} — Kick no longer serves this "
                    "endpoint, so the script needs updating."
                )
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as e:
            if attempt == MAX_RETRIES - 1:
                raise click.ClickException(f"Request failed after {MAX_RETRIES} attempts: {e}")
            time.sleep(min(2 ** attempt, 8))
    raise click.ClickException(f"Still rate-limited after {MAX_RETRIES} attempts: {url}")


def fetch_channel_id(slug: str) -> int:
    """Look up the numeric channel ID that the video list and chat APIs need."""
    try:
        data = fetch_with_retry(KICK_CHANNEL_API.format(slug=slug))
    except KickNotFoundError:
        raise click.ClickException(
            f"Kick channel {slug!r} not found. Check the channel name in the URL."
        ) from None
    channel_id = data.get("id") if isinstance(data, dict) else None
    if not isinstance(channel_id, int):
        raise click.ClickException(f"Kick returned no channel ID for {slug!r}.")
    return channel_id


def legacy_start_time(slug: str, legacy_id: str) -> datetime:
    """Find the start time of an old-style (UUIDv4) VOD ID in the older video list.

    The newer list only knows new-style IDs, so an old-style ID is matched to its
    VOD by start time instead.
    """
    listing = fetch_with_retry(KICK_LEGACY_VODS_API.format(slug=slug))
    for item in listing if isinstance(listing, list) else []:
        if (item.get("video") or {}).get("uuid") == legacy_id and item.get("start_time"):
            return parse_kick_datetime(item["start_time"])
    raise click.ClickException(
        f"Could not find old-style video ID {legacy_id} in {slug!r}'s video list. "
        "Open the video in a browser and retry with the URL from the address bar."
    )


def fetch_vod_list(channel_id: int) -> list[dict]:
    """Return the channel's video list as Kick sends it (about the last 30 days).

    Kick returns the whole list in one response; it has no pages. While the
    channel is live, the current stream is in the list too, with is_live true.
    """
    listing = fetch_with_retry(KICK_CHANNEL_VODS_API.format(channel_id=channel_id))
    items = listing.get("data") if isinstance(listing, dict) else None
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def list_vods(channel_id: int) -> list[dict]:
    """Return the channel's finished VODs, newest first.

    The live stream, if any, is left out: it has no finished VOD yet. The list
    is sorted here rather than trusting the order Kick happens to send.
    """
    vods = []
    for item in fetch_vod_list(channel_id):
        if item.get("is_live") or not item.get("id") or not item.get("start_time"):
            continue
        try:
            started = parse_kick_datetime(item["start_time"])
        except click.ClickException:
            continue
        vods.append((started, item))
    vods.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in vods]


def find_vod(channel_id: int, vod_id: str | None = None,
             start_dt: datetime | None = None) -> dict:
    """Return the VOD's entry from the channel's video list, by ID or by start time."""
    for item in fetch_vod_list(channel_id):
        if vod_id and item.get("id") == vod_id:
            return item
        if start_dt and item.get("start_time"):
            try:
                diff = abs((parse_kick_datetime(item["start_time"]) - start_dt).total_seconds())
            except click.ClickException:
                continue
            if diff <= START_TIME_MATCH_SECS:
                return item
    raise click.ClickException(
        f"Video {vod_id or start_dt} is not in the channel's list of VODs. It may "
        "be deleted, expired (Kick keeps VODs for about 30 days), subscriber-only "
        "or private. Check that the URL still plays in a browser."
    )


def parse_kick_datetime(s: str) -> datetime:
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%dT%H:%M:%S+00:00",
    ):
        try:
            return datetime.strptime(s, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise click.ClickException(f"Could not parse Kick datetime: {s!r}")


def extract_message_row(msg: dict) -> dict:
    sender = msg.get("sender") or {}
    identity = sender.get("identity") or {}
    badges = identity.get("badges") or []
    badge_types = ", ".join(b["type"] for b in badges if b.get("type"))

    created_at = msg.get("created_at", "")
    try:
        dt = parse_kick_datetime(created_at)
        created_at = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except (click.ClickException, ValueError):
        pass

    metadata_raw = msg.get("metadata")
    amount = ""
    if metadata_raw:
        if isinstance(metadata_raw, str):
            try:
                metadata_raw = json.loads(metadata_raw)
            except (json.JSONDecodeError, TypeError):
                pass
        if isinstance(metadata_raw, dict):
            amount = str(metadata_raw.get("amount") or metadata_raw.get("value") or "")

    return {
        "timestamp": created_at,
        "username": sender.get("username", ""),
        "user_id": sender.get("id", ""),
        "message": msg.get("content", ""),
        "type": msg.get("type", ""),
        "badges": badge_types,
        "color": identity.get("color", ""),
        "amount": amount,
        "message_id": msg.get("id", ""),
        "metadata": json.dumps(msg.get("metadata")) if msg.get("metadata") else "",
    }


def download_chat(channel_id: int, start_dt: datetime, duration_secs: int,
                  output_base: str, chat_delay_ms: int):
    end_dt = start_dt + timedelta(seconds=duration_secs)
    total_windows = (duration_secs + CHAT_WINDOW_SECS - 1) // CHAT_WINDOW_SECS
    current = start_dt
    seen_ids: set = set()
    all_messages: list = []

    click.echo(f"Fetching chat: {start_dt.isoformat()} → {end_dt.isoformat()}")
    click.echo(f"  ~{total_windows} windows ({CHAT_WINDOW_SECS}s each, {chat_delay_ms}ms delay)")
    # The delay alone sets a floor; each request's own time comes on top.
    min_minutes = total_windows * chat_delay_ms / 1000 / 60
    click.echo(f"  Takes at least ~{min_minutes:.0f} min (the delay alone; request time adds more).")

    window_num = 0
    while current < end_dt:
        window_num += 1
        if window_num % 60 == 0:
            pct = (current - start_dt).total_seconds() / duration_secs * 100
            click.echo(f"  {pct:.0f}% — window {window_num}/{total_windows}, {len(all_messages)} messages so far")

        time.sleep(chat_delay_ms / 1000.0)

        ts = current.strftime("%Y-%m-%dT%H:%M:%S.000Z")
        url = KICK_CHAT_API.format(channel_id=channel_id)
        try:
            data = fetch_with_retry(url, params={"start_time": ts})
            messages = (data.get("data") or {}).get("messages") or []
            for msg in messages:
                msg_id = msg.get("id")
                if msg_id and msg_id not in seen_ids:
                    seen_ids.add(msg_id)
                    all_messages.append(msg)
        except click.ClickException as e:
            click.echo(f"  Warning: skipping window {ts}: {e}", err=True)

        current += timedelta(seconds=CHAT_WINDOW_SECS)

    all_messages.sort(key=lambda m: m.get("created_at", ""))
    click.echo(f"  Collected {len(all_messages)} unique messages.")

    ndjson_path = output_base + "_chat.ndjson"
    with open(ndjson_path, "w", encoding="utf-8") as f:
        for msg in all_messages:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
    click.echo(f"  Raw NDJSON: {ndjson_path}")

    csv_path = output_base + "_chat.csv"
    # youtube-study/analysis/kick-csv-analysis.py reads this file and requires
    # vod_offset, timestamp, username, message and type: renaming or removing
    # one of them breaks it.
    fieldnames = ["vod_offset", "timestamp", "username", "user_id", "message", "type",
                  "badges", "color", "amount", "message_id", "metadata"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for msg in all_messages:
            row = extract_message_row(msg)
            try:
                msg_dt = parse_kick_datetime(msg.get("created_at", ""))
                offset_secs = int((msg_dt - start_dt).total_seconds())
                h, rem = divmod(max(offset_secs, 0), 3600)
                m, s = divmod(rem, 60)
                row["vod_offset"] = f"{h}:{m:02}:{s:02}"
            except (click.ClickException, ValueError):
                row["vod_offset"] = ""
            writer.writerow(row)
    click.echo(f"  Chat CSV:   {csv_path}")


def get_new_output_folder(base_name="kick_output"):
    i = 1
    while True:
        folder = f"{base_name}{i}"
        if not os.path.exists(folder):
            os.makedirs(folder)
            return folder
        i += 1


@click.command()
@click.argument("url")
@click.option("--video-only", is_flag=True, default=False,
              help="Download video only, skip chat.")
@click.option("--chat-only", is_flag=True, default=False,
              help="Download chat only, skip video.")
@click.option("--chat-delay", default=DEFAULT_CHAT_DELAY_MS, show_default=True,
              help="Delay between chat API requests in milliseconds (min 100).")
def main(url, video_only, chat_only, chat_delay):
    """Download a Kick.com VOD and its full chat history.

    URL must be a Kick VOD URL containing a UUID:

        python src/kick_vod_downloader.py "https://kick.com/username/videos/UUID"

    Outputs to a new kick_outputN/ folder:
      - metadata.json        The VOD's entry from Kick's channel video list.
                             Read by youtube-study/organize/rename_outputs.py
                             (top-level start_time and id): update that script
                             if this layout changes.
      - <title>_chat.ndjson  Raw chat messages (one JSON object per line)
      - <title>_chat.csv     Chat in CSV (timestamp, username, message, type, badges, ...)
      - <title>.mp4          Video (unless --chat-only)

    Run on its own, this script keeps no download archive; main.py does.
    """
    download_from_url(url, video_only, chat_only, chat_delay)


def download_from_url(url: str, video_only: bool, chat_only: bool, chat_delay: int,
                      archive: str | None = None) -> None:
    """Download one VOD from its URL into a new kick_outputN/.

    archive is a file of "kick <id>" lines: a VOD listed in it is skipped, and
    the VOD is added once it has downloaded without error.
    """
    if video_only and chat_only:
        raise click.UsageError("--video-only and --chat-only are mutually exclusive.")

    chat_delay = max(100, chat_delay)

    slug, vod_id = parse_vod_url(url)
    click.echo(f"VOD ID: {vod_id}")

    click.echo("Fetching VOD metadata...")
    channel_id = fetch_channel_id(slug)
    if vod_id[14] == "7":  # UUID version digit: 7 = new-style ID, as in browser URLs
        meta = find_vod(channel_id, vod_id=vod_id)
    else:
        click.echo("  Old-style video ID — matching it to the new ID by start time...")
        meta = find_vod(channel_id, start_dt=legacy_start_time(slug, vod_id))
        click.echo(f"  New-style ID: {meta.get('id')}")

    # The archive holds the list's new-style ID, which an old-style URL maps to.
    if meta["id"] in read_kick_archive(archive):
        click.echo("This VOD is already in the download archive, so it was skipped. "
                   "Use --no-archive to download it again.")
        return

    try:
        download_vod(meta, slug, channel_id, video_only, chat_only, chat_delay)
    except LowDiskSpace as e:
        raise click.ClickException(str(e))
    record_kick_archive(archive, meta["id"])


def download_channel(slug: str, max_videos: int | None, archive: str | None,
                     video_only: bool, chat_only: bool, chat_delay: int) -> None:
    """Download the newest finished VODs of a channel, each into its own kick_outputN/.

    max_videos None means every VOD Kick still lists (about the last 30 days).
    archive is a file of "kick <id>" lines: VODs listed in it are skipped, and
    each VOD is added once it has downloaded without error, so a later run picks
    up where this one stopped.
    """
    if video_only and chat_only:
        raise click.UsageError("--video-only and --chat-only are mutually exclusive.")
    chat_delay = max(100, chat_delay)

    click.echo(f"Fetching the video list of Kick channel {slug!r}...")
    channel_id = fetch_channel_id(slug)
    vods = list_vods(channel_id)
    click.echo(f"  {len(vods)} finished VODs listed (Kick keeps about 30 days; "
               "a stream that is live now is left out).")

    done = read_kick_archive(archive)
    if done:
        skipped = [v for v in vods if v["id"] in done]
        vods = [v for v in vods if v["id"] not in done]
        click.echo(f"  {len(skipped)} already in the archive, skipped.")

    if max_videos is not None:
        if len(vods) < max_videos:
            click.echo(f"  Asked for {max_videos}; only {len(vods)} VODs available.")
        vods = vods[:max_videos]
    if not vods:
        click.echo("Nothing to download.")
        return

    def label(vod: dict) -> str:
        # Kick titles can contain line breaks; keep each VOD on one line.
        return " ".join((vod.get("title") or vod["id"]).split())

    click.echo(f"\nDownloading {len(vods)} VOD(s), newest first:")
    for i, vod in enumerate(vods, 1):
        click.echo(f"  {i}. {vod.get('start_time')}  {label(vod)}")
    if max_videos is None and not video_only:
        click.echo("Note: chat for many VODs can take hours. Use --max-videos to limit the run.")

    failed: list[tuple[dict, str | None]] = []  # (VOD, its folder if one was made)
    not_started: list[dict] = []
    for i, vod in enumerate(vods, 1):
        click.echo(f"\n=== VOD {i} of {len(vods)}: {label(vod)} ===")
        try:
            download_vod(vod, slug, channel_id, video_only, chat_only, chat_delay)
        except LowDiskSpace as e:
            # Checked before the VOD's folder is made. Each later VOD would fail
            # the same way, so stop here instead of leaving broken folders.
            click.echo(f"Error: {e}", err=True)
            not_started = vods[i - 1:]
            break
        except click.ClickException as e:
            click.echo(f"Error: {e.format_message()} — moving on to the next VOD.", err=True)
            failed.append((vod, e.output_folder if isinstance(e, VodFailed) else None))
            continue
        record_kick_archive(archive, vod["id"])

    downloaded = len(vods) - len(failed) - len(not_started)
    click.echo(f"\nDone: {downloaded} of {len(vods)} VOD(s) downloaded.")
    if not (failed or not_started):
        return

    lines = []
    if failed:
        lines.append(f"{len(failed)} VOD(s) failed. Their folders hold only partial "
                     "files and are safe to delete:")
        for vod, folder in failed:
            where = f"{folder}/" if folder else "(no folder made)"
            lines.append(f"  {vod.get('start_time')}  {label(vod)}  → {where}")
    if not_started:
        lines.append(f"{len(not_started)} VOD(s) not started because the disk is "
                     "nearly full (no folders made):")
        for vod in not_started:
            lines.append(f"  {vod.get('start_time')}  {label(vod)}")
    if archive:
        lines.append("Run the same command again to retry them: VODs in the archive "
                     "are skipped.")
    else:
        lines.append("Running the same command again retries every VOD, because "
                     "--no-archive was given.")
    raise click.ClickException("\n".join(lines))


def download_vod(meta: dict, slug: str, channel_id: int, video_only: bool,
                 chat_only: bool, chat_delay: int) -> None:
    """Download one VOD (video and/or chat) from its video-list entry into a new kick_outputN/.

    Raises LowDiskSpace, before any folder is made, when the disk lacks room for
    the VOD, and VodFailed (naming the folder) when a download step fails.
    """
    vod_id = meta.get("id")
    if meta.get("is_live"):
        raise click.ClickException(
            "This stream is still live, so there is no finished VOD yet. Wait until "
            "it ends, or record it live with: python src/main.py \"https://kick.com/<username>\""
        )

    channel = meta.get("channel") or {}
    channel_username = channel.get("slug") or channel.get("username") or slug
    channel_id = channel.get("id") or channel_id
    title = meta.get("title") or vod_id
    start_time_str = meta.get("start_time", "")
    duration_raw = meta.get("duration") or 0

    # yt-dlp's kick:vod extractor reads new-style IDs only. Build the page URL from
    # the list's ID, so an old-style URL is downloaded through its new ID.
    video_url = KICK_VOD_PAGE.format(slug=channel_username, vod_id=vod_id)
    click.echo(f"  Video source: {video_url} (yt-dlp kick:vod extractor)")

    click.echo(f"  Title:    {title}")
    click.echo(f"  Channel:  {channel_username}  (id={channel_id})")
    click.echo(f"  Start:    {start_time_str}")
    click.echo(f"  Duration: {duration_raw} (raw)")

    # The newer list gives seconds. Older Kick responses sometimes gave
    # milliseconds, so a value over 3 days' worth of seconds is still converted.
    duration_secs = int(duration_raw)
    if duration_secs > 86400 * 3:
        duration_secs = duration_secs // 1000
        click.echo(f"  Duration: {duration_secs}s (converted from ms)")
    else:
        click.echo(f"  Duration: {duration_secs}s")

    # Before the folder is made, so a full disk leaves nothing behind.
    if chat_only:
        need_gb, what = MIN_CHAT_FREE_GB, "the chat"
    else:
        hours = duration_secs / 3600
        need_gb = max(MIN_VIDEO_FREE_GB, hours * VIDEO_GB_PER_HOUR)
        what = f"this {hours:.1f}-hour VOD"
    free = require_free_space(os.getcwd(), need_gb, what)
    click.echo(f"  Disk:     {free:.0f} GB free (needs about {need_gb:.0f} GB)")

    output_folder = get_new_output_folder()
    safe_title = re.sub(r"[^\w\- ]", "_", f"{channel_username}_{title}")[:80].strip()
    original_cwd = os.getcwd()
    os.chdir(output_folder)

    try:
        with open("metadata.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
        click.echo(f"  Metadata: {output_folder}/metadata.json")

        if not chat_only:
            click.echo("\nDownloading video via yt-dlp...")
            result = subprocess.run(["yt-dlp", "-o", f"{safe_title}.%(ext)s", "--", video_url])
            if result.returncode != 0:
                raise click.ClickException("yt-dlp failed (see output above).")

        if not video_only:
            if not start_time_str:
                raise click.ClickException("start_time missing from VOD metadata — cannot download chat.")
            if duration_secs <= 0:
                raise click.ClickException("VOD duration is zero or missing — cannot download chat.")

            start_dt = parse_kick_datetime(start_time_str)
            click.echo("")
            download_chat(
                channel_id=int(channel_id),
                start_dt=start_dt,
                duration_secs=duration_secs,
                output_base=safe_title,
                chat_delay_ms=chat_delay,
            )

    except click.ClickException as e:
        # Name the folder, so a channel run can say which folders are incomplete.
        raise VodFailed(e.format_message(), output_folder) from e

    finally:
        os.chdir(original_cwd)
        click.echo(f"\nAll output saved in: {output_folder}/")


if __name__ == "__main__":
    main()
