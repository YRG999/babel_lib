# livechat.py
#   - See README_livechat.md for usage instructions and CHANGELOG_livechat.md for version history.
#   - Usage: python livechat.py [--cookies] [--no-video] [--hours N] [URL or video ID]
#            python livechat.py --check-quota
#   - Sign in to 1Password with `eval $(op signin)` and password to use environment variable secrets.
#   - On first run, this script will automatically prompt you to sign in to 1Password if needed.

import argparse
import os
import sys
import time
import csv
import logging
import json
import re
import subprocess
from datetime import datetime, time as dtime, timedelta
from pathlib import Path
from typing import Dict, Any, Callable, List, Optional, Tuple
from contextlib import contextmanager
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pytz
from dateutil import parser
from ytcommon.disk import LowDiskSpace, require_free_space

# Load environment variables from .env file
load_dotenv()

def ensure_1password_signin() -> bool:
    """
    Ensure user is signed into 1Password.
    Automatically prompts for sign-in if not authenticated.
    Returns True if sign-in was successful or already authenticated, False otherwise.
    """
    try:
        # Test if we can access 1Password without authentication
        result = subprocess.run(
            ["op", "account", "get"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            # Already signed in
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass
    
    # Not signed in, prompt user to sign in
    logging.info("1Password authentication required. Starting sign-in process...")
    try:
        # Run op signin interactively
        result = subprocess.run(
            ["op", "signin"],
            timeout=300  # 5 minute timeout for user to sign in
        )
        if result.returncode == 0:
            logging.info("Successfully signed in to 1Password.")
            return True
        else:
            logging.warning("1Password sign-in was not completed.")
            return False
    except FileNotFoundError:
        logging.error(
            "1Password CLI (op) is not installed.\n"
            "Install it from: https://developer.1password.com/docs/cli/get-started/"
        )
        return False
    except subprocess.TimeoutExpired:
        logging.error("1Password sign-in timed out.")
        return False
    except Exception as e:
        logging.error(f"Error during 1Password sign-in: {e}")
        return False

def get_youtube_api_key():
    """Fetch the YouTube API key from 1Password or environment."""
    # Get the API key from environment (which may contain an op:// reference)
    api_key_ref = os.getenv("YOUTUBE_API_KEY")
    if not api_key_ref:
        raise ValueError("YOUTUBE_API_KEY environment variable is not set")
    
    # If it's a 1Password secret reference, resolve it using op CLI
    if api_key_ref.startswith("op://"):
        # Ensure user is signed into 1Password
        if not ensure_1password_signin():
            raise ValueError(
                "Failed to authenticate with 1Password. "
                "Please sign in manually using: op signin"
            )
        
        try:
            result = subprocess.run(
                ["op", "read", api_key_ref],
                capture_output=True,
                text=True,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip()
            raise ValueError(
                f"Failed to retrieve API key from 1Password.\n"
                f"Error: {error_msg}"
            )
        except FileNotFoundError:
            raise ValueError(
                "1Password CLI (op) is not installed.\n"
                "Install it from: https://developer.1password.com/docs/cli/get-started/"
            )
    else:
        # If it's a plain API key, return it directly
        return api_key_ref

DEFAULT_DAILY_QUOTA = 10000
# Quota settings below are explained in README_livechat.md → "Quota Management".
# Google resets the API quota at midnight Pacific, so the local quota counter
# starts its new day on Pacific time. Output timestamps stay in Eastern Time.
QUOTA_TIMEZONE = pytz.timezone('US/Pacific')
# Google's own count, which includes every app using the same Cloud project
GOOGLE_QUOTAS_PAGE = "https://console.cloud.google.com/iam-admin/quotas"
# Expected stream length when --hours isn't given. It sets the wait between chat
# checks so the quota lasts the whole stream (README_livechat.md → "Pacing the checks").
DEFAULT_EXPECTED_HOURS = 8.0
# The pacing never plans for less than this much more stream. Without it the
# plan spends the last of the quota at the expected end, and a stream that runs
# longer is not captured from then on. With it the checks slow down instead.
MIN_PLANNING_SECONDS = 3600
# After the stream goes offline: check at the fastest rate for the first period,
# then at the slow wait, and stop the capture if the chat is still open at the limit.
OFFLINE_FAST_SECONDS = 120
OFFLINE_SLOW_WAIT_SECONDS = 60
OFFLINE_STOP_SECONDS = 1800

# Chat CSVs are saved here: a gitignored folder next to this script, whatever
# directory the command is run from. captions.py uses the same folder.
OUTPUT_DIR = Path(__file__).resolve().parent / "_output"

# Free disk space needed at start: a live stream video can run to tens of GB,
# a chat CSV to a few MB.
MIN_VIDEO_FREE_GB = 10
MIN_CHAT_FREE_GB = 1

def get_daily_quota_limit() -> int:
    """Return the daily quota limit from YOUTUBE_DAILY_QUOTA, or the default of 10,000.

    Set YOUTUBE_DAILY_QUOTA in .env only after Google has raised the project's quota;
    a higher number here does not raise Google's limit.
    """
    raw = os.getenv("YOUTUBE_DAILY_QUOTA", "").strip()
    if not raw:
        return DEFAULT_DAILY_QUOTA
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value <= 0:
        logging.warning(
            f"YOUTUBE_DAILY_QUOTA must be a positive whole number; using {DEFAULT_DAILY_QUOTA}."
        )
        return DEFAULT_DAILY_QUOTA
    return value

class LiveChatEnded(Exception):
    """Custom exception to indicate that the live chat has ended."""
    pass

class QuotaExceeded(Exception):
    """Custom exception to indicate that the API quota has been exceeded."""
    pass

class UnrecoverableAPIError(Exception):
    """Custom exception for unrecoverable API errors."""
    pass


class QuotaManager:
    """Share daily YouTube API quota usage across multiple processes."""

    def __init__(
        self,
        max_daily_quota: int = 10000,
        storage_path: Optional[Path] = None,
        timezone: Optional[pytz.BaseTzInfo] = None,
    ) -> None:
        self.max_daily_quota = max_daily_quota
        self.storage_path = Path(storage_path) if storage_path else Path(__file__).resolve().with_name('.youtube_quota.json')
        self.timezone = timezone or pytz.UTC
        try:
            import fcntl  # type: ignore

            self._lock_module = fcntl
        except ImportError:
            self._lock_module = None

    @contextmanager
    def _locked_file(self):
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        mode = 'r+' if self.storage_path.exists() else 'w+'
        with open(self.storage_path, mode) as file_handle:
            if self._lock_module:
                self._lock_module.flock(file_handle.fileno(), self._lock_module.LOCK_EX)
            try:
                yield file_handle
            finally:
                if self._lock_module:
                    self._lock_module.flock(file_handle.fileno(), self._lock_module.LOCK_UN)

    def _today_key(self) -> str:
        return datetime.now(self.timezone).strftime('%Y-%m-%d')

    def _default_state(self) -> Dict[str, Any]:
        return {
            'date': self._today_key(),
            'used': 0,
            'entries': [],
        }

    def _read_state(self, file_handle) -> Tuple[Dict[str, Any], bool]:
        file_handle.seek(0)
        raw = file_handle.read()
        dirty = False
        if raw:
            try:
                state = json.loads(raw)
            except json.JSONDecodeError:
                state = self._default_state()
                dirty = True
        else:
            state = self._default_state()
            dirty = True

        if state.get('date') != self._today_key():
            state = self._default_state()
            dirty = True

        if 'used' not in state:
            state['used'] = 0
            dirty = True

        if 'entries' not in state:
            state['entries'] = []
            dirty = True

        return state, dirty

    def _write_state(self, file_handle, state: Dict[str, Any]) -> None:
        file_handle.seek(0)
        file_handle.truncate()
        json.dump(state, file_handle)
        file_handle.flush()
        try:
            os.fsync(file_handle.fileno())
        except OSError:
            pass

    def remaining_quota(self) -> int:
        with self._locked_file() as file_handle:
            state, dirty = self._read_state(file_handle)
            remaining = max(self.max_daily_quota - state['used'], 0)
            if dirty:
                self._write_state(file_handle, state)
            return remaining

    def used_today(self) -> int:
        return self.max_daily_quota - self.remaining_quota()

    def todays_entries(self) -> List[Dict[str, Any]]:
        """Return today's logged entries (the file keeps the last 100)."""
        with self._locked_file() as file_handle:
            state, dirty = self._read_state(file_handle)
            if dirty:
                self._write_state(file_handle, state)
            return list(state['entries'])

    def mark_exhausted(self, note: str = '') -> None:
        """Record the whole quota as used, e.g. after Google answers quotaExceeded."""
        with self._locked_file() as file_handle:
            state, _ = self._read_state(file_handle)
            state['used'] = self.max_daily_quota
            state['entries'].append({
                'timestamp': datetime.now(self.timezone).isoformat(),
                'cost': 0,
                'note': note,
            })
            state['entries'] = state['entries'][-100:]
            self._write_state(file_handle, state)

    def log_consumption(self, cost: int, note: str = '') -> int:
        with self._locked_file() as file_handle:
            state, _ = self._read_state(file_handle)

            if cost > 0:
                state['used'] = min(self.max_daily_quota, state['used'] + cost)

            state['entries'].append({
                'timestamp': datetime.now(self.timezone).isoformat(),
                'cost': cost,
                'note': note,
            })
            state['entries'] = state['entries'][-100:]

            self._write_state(file_handle, state)
            return state['used']

    def register_session(self, video_id: str, expected_duration_seconds: float) -> None:
        hours = expected_duration_seconds / 3600.0
        note = f'Start session video={video_id} expected_hours={hours:.2f}'
        self.log_consumption(0, note)

def next_quota_reset(now: Optional[datetime] = None) -> datetime:
    """Return the next midnight Pacific, when Google resets the daily quota."""
    now = (now or datetime.now(QUOTA_TIMEZONE)).astimezone(QUOTA_TIMEZONE)
    next_day = now.date() + timedelta(days=1)
    # pytz needs localize() to pick the right offset (PST or PDT) for that date
    return QUOTA_TIMEZONE.localize(datetime.combine(next_day, dtime.min))

def format_quota_summary(quota_manager: QuotaManager, session_used: Optional[int] = None) -> List[str]:
    """Build the quota lines shown after a session and by --check-quota."""
    limit = quota_manager.max_daily_quota
    remaining = quota_manager.remaining_quota()
    if session_used is None:
        first = f"Quota: {limit - remaining:,} of {limit:,} units used today; {remaining:,} left."
    else:
        first = f"Quota: used {session_used:,} units this session; {remaining:,} of {limit:,} left today."

    now = datetime.now(pytz.UTC)
    minutes = int((next_quota_reset(now) - now).total_seconds() // 60)
    hours, minutes = divmod(minutes, 60)
    return [
        first,
        f"Resets at midnight Pacific (3 a.m. Eastern), in {hours} h {minutes:02d} min.",
        f"This is this script's own count. Google's count for the whole project: {GOOGLE_QUOTAS_PAGE}",
    ]

def print_quota_status(quota_manager: Optional[QuotaManager] = None, max_sessions: int = 5) -> None:
    """--check-quota: show today's quota from .youtube_quota.json. Uses no API units or API key."""
    quota_manager = quota_manager or QuotaManager(
        max_daily_quota=get_daily_quota_limit(),
        timezone=QUOTA_TIMEZONE,
    )
    for line in format_quota_summary(quota_manager):
        print(line)

    sessions = [
        entry for entry in quota_manager.todays_entries()
        if entry.get('note', '').startswith('Start session')
    ]
    if not sessions:
        print("\nNo livechat.py sessions recorded today.")
        return
    eastern = pytz.timezone('US/Eastern')
    print(f"\nSessions started today ({len(sessions)}; last {min(len(sessions), max_sessions)} shown):")
    for entry in sessions[-max_sessions:]:
        started = parser.parse(entry['timestamp']).astimezone(eastern).strftime('%H:%M ET')
        print(f"  {started}  {entry['note'][len('Start session '):]}")

class YouTubeLiveChatFetcher:
    def __init__(self, expected_duration_hours: float = DEFAULT_EXPECTED_HOURS, quota_manager: Optional[QuotaManager] = None):
        self.api_key = get_youtube_api_key()
        self.youtube = build('youtube', 'v3', developerKey=self.api_key)
        self.utc = pytz.UTC
        self.eastern = pytz.timezone('US/Eastern')  # Timestamps in the output

        # Configure logging for errors and info, excluding extraneous info in the console output
        logging.basicConfig(level=logging.INFO, format='%(message)s')

        # Quota management
        self.MAX_DAILY_QUOTA = get_daily_quota_limit()
        self.LIVE_CHAT_MESSAGES_COST = 5
        self.VIDEOS_LIST_COST = 1  # Cost for videos.list API call
        self.quota_manager = quota_manager or QuotaManager(
            max_daily_quota=self.MAX_DAILY_QUOTA,
            timezone=QUOTA_TIMEZONE,
        )
        self.session_units = 0  # Units this run spent, for the end-of-session summary

        # Expected live stream duration in seconds
        self.expected_duration = expected_duration_hours * 3600  # Convert hours to seconds

    def convert_to_eastern(self, timestamp: str) -> str:
        dt = parser.parse(timestamp)
        # Only set UTC if no timezone info present (dateutil.parser preserves tz if provided)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=self.utc)
        eastern_time = dt.astimezone(self.eastern)
        return eastern_time.strftime('%Y-%m-%d %H:%M:%S %Z')

    def get_chat_message(self, item: Dict[str, Any]) -> Dict[str, Any]:
        message_type = item['snippet']['type']
        author = item['authorDetails']['displayName']
        timestamp = self.convert_to_eastern(item['snippet']['publishedAt'])

        message_handlers = {
            'textMessageEvent': self._handle_text_message,
            'superChatEvent': self._handle_super_chat,
            'superStickerEvent': self._handle_super_sticker,
            'newSponsorEvent': self._handle_new_sponsor,
            'memberMilestoneChatEvent': self._handle_member_milestone,
            'giftMembershipReceivedEvent': self._handle_gift_membership_received,
            'membershipGiftingEvent': self._handle_membership_gifting,
            'messageDeletedEvent': self._handle_message_deleted,
        }

        handler = message_handlers.get(message_type, self._handle_other_event)
        message, superchat_amount = handler(item)

        return {
            'timestamp': timestamp,
            'author': author,
            'message': message,
            'type': message_type,
            'superchat_amount': superchat_amount
        }

    def _handle_text_message(self, item: Dict[str, Any]) -> tuple:
        return item['snippet'].get('displayMessage', ''), ''

    def _handle_super_chat(self, item: Dict[str, Any]) -> tuple:
        superchat_details = item['snippet'].get('superChatDetails', {})
        return superchat_details.get('userComment', ''), superchat_details.get('amountDisplayString', '')

    def _handle_super_sticker(self, item: Dict[str, Any]) -> tuple:
        superchat_details = item['snippet'].get('superStickerDetails', {})
        message = f"Super Sticker: {superchat_details.get('superStickerMetadata', {}).get('altText', '')}"
        return message, superchat_details.get('amountDisplayString', '')

    def _handle_new_sponsor(self, _: Dict[str, Any]) -> tuple:
        return "New Sponsor!", ''

    def _handle_member_milestone(self, item: Dict[str, Any]) -> tuple:
        details = item['snippet'].get('memberMilestoneChatDetails', {})
        months = details.get('memberMonth', '?')
        message = details.get('userComment', '')
        return f"Member Milestone ({months} months): {message}" if message else f"Member Milestone ({months} months)", ''

    def _handle_gift_membership_received(self, item: Dict[str, Any]) -> tuple:
        details = item['snippet'].get('giftMembershipReceivedDetails', {})
        gifter = details.get('gifterChannelId', 'Anonymous')
        tier = details.get('memberLevelName', 'membership')
        return f"Received gift {tier} from {gifter}", ''

    def _handle_membership_gifting(self, item: Dict[str, Any]) -> tuple:
        details = item['snippet'].get('membershipGiftingDetails', {})
        count = details.get('giftMembershipsCount', 1)
        tier = details.get('giftMembershipsLevelName', 'memberships')
        return f"Gifted {count} {tier}", ''

    def _handle_message_deleted(self, _: Dict[str, Any]) -> tuple:
        return "[Message Deleted]", ''

    def _handle_other_event(self, item: Dict[str, Any]) -> tuple:
        return f"Other event type: {item['snippet']['type']}", ''

    def fetch_live_chat(self, video_id: str, flush_interval: int = 300, video_started: bool = False) -> None:
        """Capture the live chat to a CSV in OUTPUT_DIR until the chat ends or is stopped.

        video_started says a yt-dlp download was opened in another terminal, so the
        closing lines point to that window for the video's location.
        """
        timestamp = datetime.now(self.eastern).strftime("%Y%m%d_%H%M%S")
        OUTPUT_DIR.mkdir(exist_ok=True)
        filename = OUTPUT_DIR / f"chat_log_{video_id}_{timestamp}.csv"
        last_flush_time = time.time()
        termination_reason = None  # Variable to hold termination reason
        start_time = time.time()

        self.quota_manager.register_session(video_id, self.expected_duration)

        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Timestamp (ET)', 'Author', 'Message', 'Message Type', 'SuperChat Amount'])

            try:
                live_chat_id = self._get_live_chat_id(video_id)
                if not live_chat_id:
                    termination_reason = "Live chat ID not found."
                    return

                remaining_quota = self.quota_manager.remaining_quota()
                if remaining_quota < self.LIVE_CHAT_MESSAGES_COST:
                    termination_reason = "No quota available for live chat messages."
                    logging.info(termination_reason)
                    return

                chat_response = self._get_initial_chat_response(live_chat_id)
                logging.info(self._pacing_message(chat_response, start_time))
                offline_since: Optional[float] = None  # When this run first saw the stream offline
                offline_slow_noted = False
                overrun_noted = False
                # False while chat_response still has to be written to the CSV. A retry
                # after an API error comes round with the same answer; this keeps its
                # messages from being written a second time.
                response_written = False

                while chat_response:
                    remaining_quota = self.quota_manager.remaining_quota()
                    just_went_offline = False
                    if not chat_response.get('offlineAt'):
                        offline_since = None  # Live (or live again): normal pacing
                        offline_slow_noted = False
                    elif offline_since is None:
                        offline_since = time.time()
                        just_went_offline = True
                    polling_interval = self._calculate_polling_interval(
                        chat_response, start_time, remaining_quota, offline_since
                    )
                    if offline_since is not None:
                        if just_went_offline:
                            logging.info(
                                f"The stream has gone offline. Checking every {polling_interval:.1f} s "
                                f"for {OFFLINE_FAST_SECONDS // 60} minutes to collect the last messages."
                            )
                        elif time.time() - offline_since >= OFFLINE_FAST_SECONDS and not offline_slow_noted:
                            offline_slow_noted = True
                            logging.info(
                                f"The chat is still open. Checking every {polling_interval:.0f} s until it closes, "
                                f"for up to {OFFLINE_STOP_SECONDS // 60} minutes after the stream went offline."
                            )
                    elif not overrun_noted and time.time() - start_time > self.expected_duration:
                        overrun_noted = True
                        logging.info(
                            f"The stream has run past the expected {self.expected_duration / 3600:g} h. "
                            f"Checks are slowing so the quota lasts: now about every {polling_interval:.0f} s."
                        )
                    try:
                        if not response_written:
                            last_flush_time = self._process_chat_response(
                                chat_response, writer, f, last_flush_time, flush_interval
                            )
                            response_written = True

                        if offline_since is not None and time.time() - offline_since >= OFFLINE_STOP_SECONDS:
                            termination_reason = (
                                f"Stream offline for {OFFLINE_STOP_SECONDS // 60} minutes and the chat "
                                "is still open; stopped to save quota."
                            )
                            logging.info(termination_reason)
                            break

                        if remaining_quota < self.LIVE_CHAT_MESSAGES_COST:
                            termination_reason = "Quota exhausted before next poll."
                            logging.info(termination_reason)
                            break

                        # Wait before the next check, not after it, so the wait
                        # always comes from the newest answer (e.g. one that
                        # has just reported the stream offline).
                        time.sleep(polling_interval)
                        chat_response = self._get_next_chat_response(chat_response, live_chat_id)
                        response_written = False

                    except HttpError as e:
                        try:
                            self._handle_http_error(e)
                        except (LiveChatEnded, QuotaExceeded, UnrecoverableAPIError) as ex:
                            logging.info(str(ex))
                            termination_reason = str(ex)
                            break  # Exit the loop gracefully
                        continue  # Retry after handling the error (the loop waits before the next check)
                    except QuotaExceeded as ex:
                        logging.info(str(ex))
                        termination_reason = str(ex)
                        break
                    except Exception as e:
                        logging.error(f"An unexpected error occurred: {e}")
                        termination_reason = f"An unexpected error occurred: {e}"
                        break

            except KeyboardInterrupt:
                logging.info("Interrupted by user.")
                termination_reason = "Interrupted by user."
            except QuotaExceeded as ex:
                logging.info(str(ex))
                termination_reason = str(ex)
            except HttpError as e:
                try:
                    self._handle_http_error(e)
                except (LiveChatEnded, QuotaExceeded, UnrecoverableAPIError) as ex:
                    logging.info(str(ex))
                    termination_reason = str(ex)
                else:
                    termination_reason = f"HTTP error during setup: {e}"
            finally:
                if termination_reason:
                    writer.writerow(['Termination Reason:', termination_reason])
                    f.flush()  # Ensure it's written to disk
                logging.info(f"Chat log saved to {filename}")
                # Only a plain 11-character ID is shown as a link
                if VIDEO_ID_RE.fullmatch(video_id):
                    logging.info(f"Stream: https://www.youtube.com/watch?v={video_id}")
                if video_started:
                    logging.info("Video: the other terminal window prints the saved file's path "
                                 "when the download finishes.")
                logging.info("")
                for line in format_quota_summary(self.quota_manager, self.session_units):
                    logging.info(line)

    def _get_live_chat_id(self, video_id: str) -> str:
        request = self.youtube.videos().list(
            part="liveStreamingDetails",
            id=video_id
        )

        try:
            video_response = self._execute_quota_guarded_request(
                self.VIDEOS_LIST_COST,
                f"videos.list video={video_id}",
                request.execute
            )
        except HttpError as e:
            logging.error(f"An HTTP error {e.resp.status} occurred while fetching live chat ID:\n{e.content}")
            return ''

        if 'items' not in video_response or not video_response['items']:
            logging.error(f"Video with id {video_id} not found or not a live stream.")
            return ''

        live_details = video_response['items'][0].get('liveStreamingDetails', {})
        live_chat_id = live_details.get('activeLiveChatId', '')
        if not live_chat_id:
            logging.error(f"Video {video_id} has no active live chat. Stream may have ended or not started.")
        return live_chat_id

    def _get_initial_chat_response(self, live_chat_id: str) -> Dict[str, Any]:
        request = self.youtube.liveChatMessages().list(
            liveChatId=live_chat_id,
            part="snippet,authorDetails",
            maxResults=2000  # API maximum (200-2000); each call costs 5 units regardless
        )

        return self._execute_quota_guarded_request(
            self.LIVE_CHAT_MESSAGES_COST,
            f"liveChatMessages.list initial live_chat_id={live_chat_id}",
            request.execute
        )

    def _get_next_chat_response(self, chat_response: Dict[str, Any], live_chat_id: str) -> Optional[Dict[str, Any]]:
        if 'nextPageToken' not in chat_response:
            return None

        request = self.youtube.liveChatMessages().list(
            liveChatId=live_chat_id,
            part="snippet,authorDetails",
            pageToken=chat_response['nextPageToken'],
            maxResults=2000  # API maximum (200-2000); each call costs 5 units regardless
        )

        return self._execute_quota_guarded_request(
            self.LIVE_CHAT_MESSAGES_COST,
            f"liveChatMessages.list page live_chat_id={live_chat_id}",
            request.execute
        )

    def _execute_quota_guarded_request(
        self,
        cost: int,
        note: str,
        request_callable: Callable[[], Dict[str, Any]]
    ) -> Dict[str, Any]:
        remaining = self.quota_manager.remaining_quota()
        if remaining < cost:
            raise QuotaExceeded(
                f"Quota exhausted: needed {cost} units for {note}, remaining={remaining}."
            )

        response = request_callable()
        self.quota_manager.log_consumption(cost, note)
        self.session_units += cost
        return response

    def _calculate_polling_interval(
        self,
        chat_response: Dict[str, Any],
        start_time: float,
        remaining_quota: int,
        offline_since: Optional[float] = None
    ) -> float:
        interval_hint_ms = chat_response.get('pollingIntervalMillis', 5000)
        interval_hint = max(interval_hint_ms / 1000.0, 5.0)

        # The stream has gone offline, so the chat is about to close, and its
        # messages can't be fetched afterwards. Stop pacing and check as often
        # as allowed for a short time, then once a minute so a chat that stays
        # open can't drain the quota. offline_since is when this run first saw
        # the stream offline. (_doc/programming_notes.md → "livechat.py: the
        # last messages when a chat ends".)
        if chat_response.get('offlineAt'):
            offline_for = time.time() - offline_since if offline_since is not None else 0.0
            if offline_for < OFFLINE_FAST_SECONDS:
                return interval_hint
            return max(interval_hint, OFFLINE_SLOW_WAIT_SECONDS)

        elapsed = max(time.time() - start_time, 0.0)
        remaining_time = max(self.expected_duration - elapsed, MIN_PLANNING_SECONDS)
        remaining_calls = max(remaining_quota // self.LIVE_CHAT_MESSAGES_COST, 1)

        budget_interval = remaining_time / remaining_calls if remaining_calls else remaining_time
        return max(interval_hint, budget_interval, 5.0)

    def _pacing_message(self, chat_response: Dict[str, Any], start_time: float) -> str:
        """Describe what --hours turns into: the checks left today and the wait between them."""
        remaining_quota = self.quota_manager.remaining_quota()
        checks_left = remaining_quota // self.LIVE_CHAT_MESSAGES_COST
        wait = self._calculate_polling_interval(chat_response, start_time, remaining_quota)
        return (
            f"Stream length: {self.expected_duration / 3600:g} h (change with --hours). "
            f"{checks_left:,} checks left today, so checking about every {wait:.1f} s."
        )

    def _process_chat_response(self, chat_response: Dict[str, Any], writer: csv.writer,
                               file_handle, last_flush_time: float, flush_interval: int) -> float:
        for item in chat_response['items']:
            try:
                chat_message = self.get_chat_message(item)
                self._print_chat_message(chat_message)
                writer.writerow([
                    chat_message['timestamp'],
                    chat_message['author'],
                    chat_message['message'],
                    chat_message['type'],
                    chat_message.get('superchat_amount', '')
                ])
            except KeyError as e:
                logging.error(f"Error processing message: {e}")
                continue

        current_time = time.time()
        if current_time - last_flush_time >= flush_interval:
            file_handle.flush()  # Flush the file buffer to disk
            last_flush_time = current_time

        return last_flush_time

    def _handle_http_error(self, e: HttpError) -> None:
        try:
            error_response = e.error_details[0]
            if isinstance(error_response, dict):
                reason = error_response.get('reason', '')
                message = error_response.get('message', '')
            else:
                reason = ''
                message = str(error_response)
        except (AttributeError, IndexError, KeyError):
            reason = ''
            message = ''

        if reason == 'rateLimitExceeded':
            logging.warning("Rate limit exceeded. Waiting before retrying...")
            time.sleep(60)  # Wait for 60 seconds before retrying
        elif reason == 'liveChatEnded':
            logging.info("Live chat has ended.")
            raise LiveChatEnded("Live chat has ended.")
        elif reason == 'quotaExceeded':
            logging.error("API quota has been exceeded.")
            # Google's count is the real one: record the quota as used up so the
            # summary, --check-quota and other running sessions agree with it.
            self.quota_manager.mark_exhausted("Google answered quotaExceeded")
            raise QuotaExceeded("API quota has been exceeded.")
        else:
            # For any other error, log the reason and message
            logging.error(f"An HTTP error occurred: {reason} - {message}")
            print(f"An HTTP error occurred: {reason} - {message}")
            raise UnrecoverableAPIError(f"An HTTP error occurred: {reason} - {message}")

    def _print_chat_message(self, chat_message: Dict[str, Any]) -> None:
        if chat_message['type'] == 'superChatEvent':
            print(f"{chat_message['timestamp']} - {chat_message['author']} ({chat_message['type']}): {chat_message['superchat_amount']} - {chat_message['message']}")
        else:
            print(f"{chat_message['timestamp']} - {chat_message['author']} ({chat_message['type']}): {chat_message['message']}")

def extract_video_id(url_or_id: str) -> str:
    """Extract video ID from YouTube URL or return as-is if already an ID."""
    # If it doesn't contain common URL patterns, assume it's already a video ID
    if not any(pattern in url_or_id for pattern in ['youtube.com', 'youtu.be']):
        return url_or_id

    # Common YouTube URL patterns
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',  # Standard and short URLs
        r'(?:embed\/)([0-9A-Za-z_-]{11})',  # Embed URLs
        r'(?:watch\?v=)([0-9A-Za-z_-]{11})',  # Watch URLs
    ]

    for pattern in patterns:
        match = re.search(pattern, url_or_id)
        if match:
            return match.group(1)

    # If no pattern matches, return original (might be an ID already)
    return url_or_id

def get_venv_activation_command() -> Optional[str]:
    """Detect if running in a virtual environment and return the activation command."""
    # Check if we're in a virtual environment
    venv_path = os.environ.get('VIRTUAL_ENV')

    if not venv_path:
        # Alternative check: compare sys.prefix with sys.base_prefix
        if hasattr(sys, 'base_prefix') and sys.prefix != sys.base_prefix:
            venv_path = sys.prefix
        else:
            return None

    # Build activation command based on platform
    import platform
    system = platform.system()

    if system == 'Windows':
        activate_script = os.path.join(venv_path, 'Scripts', 'activate.bat')
    else:  # Unix-like (macOS, Linux)
        activate_script = os.path.join(venv_path, 'bin', 'activate')

    if os.path.exists(activate_script):
        return activate_script

    return None

VIDEO_ID_RE = re.compile(r'[0-9A-Za-z_-]{11}')

def build_ytdlp_command(video_id: str, use_cookies: bool = False) -> str:
    """Return the yt-dlp command line that downloads the live stream.

    The result is run by a shell in a new terminal, so video_id must already have
    been checked against VIDEO_ID_RE. The cookie option is a fixed literal (Firefox),
    so it adds no user input to the command.

    `--print after_move:filepath` makes yt-dlp print the finished file's full path
    once the video is in its final place. `--print` also switches yt-dlp to quiet
    mode, so `--no-quiet` keeps the normal progress output. Both are fixed literals.
    """
    cookie_option = "--cookies-from-browser firefox " if use_cookies else ""
    return (f"yt-dlp {cookie_option}--live-from-start "
            f"--no-quiet --print after_move:filepath -- {video_id}")

def open_terminal_with_ytdlp(video_id: str, use_cookies: bool = False) -> bool:
    """Open a new terminal window and start downloading the live stream with yt-dlp.

    With use_cookies, yt-dlp reads the YouTube login cookies from Firefox.
    Returns False, without opening a terminal, if video_id isn't a valid YouTube ID.
    """
    # The ID is placed in a command string that a shell in the new terminal runs,
    # so anything but a plain 11-character ID could run extra commands there.
    # (The Windows branch needs shell=True for `start`; this check keeps it safe.)
    if not VIDEO_ID_RE.fullmatch(video_id):
        logging.error("Not a valid YouTube video ID; not opening a terminal for yt-dlp.")
        return False

    base_command = build_ytdlp_command(video_id, use_cookies)

    # Get virtual environment activation command if applicable
    venv_activate = get_venv_activation_command()

    # Detect platform
    import platform
    system = platform.system()

    if system == 'Darwin':  # macOS
        # Build the full command with venv activation
        if venv_activate:
            full_command = f'source "{venv_activate}" && {base_command}'
            logging.info(f"Activating virtual environment: {venv_activate}")
        else:
            full_command = base_command

        # Use osascript to open a new Terminal window
        # Need to escape quotes for AppleScript
        escaped_command = full_command.replace('"', '\\"')
        script = f'''
        tell application "Terminal"
            do script "{escaped_command}"
            activate
        end tell
        '''
        subprocess.Popen(['osascript', '-e', script])
        logging.info(f"Opened new terminal window with command: {full_command}")

    elif system == 'Linux':
        # Build the full command with venv activation
        if venv_activate:
            full_command = f'source "{venv_activate}" && {base_command}; exec bash'
        else:
            full_command = f'{base_command}; exec bash'

        # Try common Linux terminal emulators
        terminals = ['gnome-terminal', 'konsole', 'xterm']
        for term in terminals:
            try:
                if term == 'gnome-terminal':
                    subprocess.Popen([term, '--', 'bash', '-c', full_command])
                elif term == 'konsole':
                    subprocess.Popen([term, '-e', 'bash', '-c', full_command])
                else:
                    subprocess.Popen([term, '-e', 'bash', '-c', full_command])
                logging.info(f"Opened new terminal window ({term}) with command: {full_command}")
                break
            except FileNotFoundError:
                continue

    elif system == 'Windows':
        # Build the full command with venv activation
        if venv_activate:
            full_command = f'"{venv_activate}" && {base_command}'
        else:
            full_command = base_command

        subprocess.Popen(['start', 'cmd', '/k', full_command], shell=True)
        logging.info(f"Opened new command prompt with command: {full_command}")
    else:
        logging.warning(f"Unsupported platform: {system}. Please run manually: {base_command}")

    return True

def positive_hours(text: str) -> float:
    """argparse type for --hours: a number greater than zero."""
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a number of hours")
    # The second test rejects 'nan' and 'inf', which float() accepts
    if value <= 0 or value != value or value == float('inf'):
        raise argparse.ArgumentTypeError("hours must be a number greater than 0")
    return value

def parse_args(argv=None) -> argparse.Namespace:
    """Parse the command-line arguments."""
    arg_parser = argparse.ArgumentParser(
        description="Capture YouTube live chat to CSV and download the live stream with yt-dlp."
    )
    arg_parser.add_argument(
        "url", nargs="?",
        help="YouTube URL or video ID (quote URLs). Prompted for if omitted.",
    )
    arg_parser.add_argument(
        "--cookies", action="store_true",
        help="Download the video with Firefox login cookies (yt-dlp --cookies-from-browser firefox).",
    )
    arg_parser.add_argument(
        "--no-video", action="store_true",
        help="Capture the chat only; don't open a terminal to download the video.",
    )
    arg_parser.add_argument(
        "--hours", type=positive_hours, default=DEFAULT_EXPECTED_HOURS, metavar="N",
        help="Expected stream length in hours (default %(default)g). "
             "Sets how often the chat is checked so the daily quota lasts.",
    )
    arg_parser.add_argument(
        "--check-quota", action="store_true",
        help="Show today's API quota use and the time to the next reset, then exit. "
             "Reads the local count only: no API key, no units used.",
    )
    return arg_parser.parse_args(argv)

def main():
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format='%(message)s')

    if args.check_quota:
        print_quota_status()
        return

    # Once, before any API quota is used. The video goes to the folder the new
    # terminal starts in (usually the home folder); the chat CSV is a few MB.
    try:
        if args.no_video:
            require_free_space(str(OUTPUT_DIR), MIN_CHAT_FREE_GB, "the chat capture")
        else:
            require_free_space(str(Path.home()), MIN_VIDEO_FREE_GB,
                               "the live stream download")
    except LowDiskSpace as e:
        hint = "" if args.no_video else " (Use --no-video if you only need the chat.)"
        logging.error(f"Error: {e}{hint}")
        sys.exit(1)

    fetcher =YouTubeLiveChatFetcher(expected_duration_hours=args.hours)

    # Accept full YouTube URL or video ID, from the command line or a prompt
    url_input = args.url if args.url else input("Enter YouTube URL or video ID: ")
    video_id = extract_video_id(url_input)

    print(f"\nExtracted video ID: {video_id}")

    # The video is downloaded by default; --no-video captures the chat only
    video_started = False
    if args.no_video:
        print("Not downloading the video (--no-video).")
        if args.cookies:
            print("--cookies has no effect with --no-video: cookies are only used for the video download.")
    else:
        print(f"Opening new terminal window to download live stream...")
        if open_terminal_with_ytdlp(video_id, use_cookies=args.cookies):
            video_started = True
            time.sleep(2)  # Give terminal time to open
        else:
            print("Skipping the video download: the input is not an 11-character YouTube video ID.")

    print(f"\nStarting live chat capture...")

    # Start capturing chat
    fetcher.fetch_live_chat(video_id, video_started=video_started)

if __name__ == "__main__":
    main()
