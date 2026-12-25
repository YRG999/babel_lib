# rename_outputs.py version 1.1.0
# Renames download folders to <upload_date>_<timestamp>_<video_id>, using the
# metadata files inside each folder. Files inside a folder are never renamed.
# Preview by default: nothing is renamed without --apply.
# Usage: python rename_outputs.py ROOT [--apply] [--standard-only] [--csv FILE]
#        python rename_outputs.py --undo RENAME_LOG.csv

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")

# A video ID becomes part of a folder name, so it must not be able to contain
# a path separator or "..".
_ID_RE = re.compile(r"[A-Za-z0-9_-]+")
_DATE_RE = re.compile(r"\d{8}")
# chat_log_<video_id>_<YYYYMMDD>_<HHMMSS>.csv, as written by ytdownload/livechat.py
_CHAT_LOG_RE = re.compile(r"chat_log_([A-Za-z0-9_-]+)_(\d{8})_(\d{6})\.csv")
# A Kick VOD ID is a UUID. Only its last group (12 characters) goes in the name.
_UUID_RE = re.compile(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-([0-9a-fA-F]{12})")
# Folder names the downloaders create themselves.
_STANDARD_RE = re.compile(r"(kick_)?output\d+")
# This script's own output files, which do not make a folder "hold files".
_OWN_FILE_RE = re.compile(r"rename_(preview|log)_\d{8}_\d{6}\.csv")

CHAT_LOG_NOTE = "approximate: chat capture start time"


def _load_json(path: Path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _epoch(value):
    """Return value as whole seconds, or None if it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value)


def _check(date, timestamp, video_id, label):
    """Validate one (date, timestamp, id) set. Returns (found, problems)."""
    if timestamp is None:
        return [], [f"{label} has no timestamp"]
    if not isinstance(date, str) or not _DATE_RE.fullmatch(date):
        return [], [f"{label} has no upload date"]
    video_id = "" if video_id is None else str(video_id)
    if not _ID_RE.fullmatch(video_id):
        return [], [f"{label} has a missing or unsafe video ID"]
    return [(date, timestamp, video_id)], []


def derive_from_infojson(files):
    """Read yt-dlp .info.json files. Returns (found, problems)."""
    found, problems = [], []
    for path in files:
        if not path.name.endswith(".info.json"):
            continue
        data = _load_json(path)
        if not isinstance(data, dict):
            problems.append("unreadable .info.json")
            continue
        if data.get("_type", "video") != "video":
            problems.append("playlist-level .info.json (no upload date)")
            continue
        timestamp = _epoch(data.get("timestamp"))
        date = data.get("upload_date")
        if date is None and timestamp is not None:
            date = datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y%m%d")
        ok, bad = _check(date, timestamp, data.get("id"), ".info.json")
        found += ok
        problems += bad
    return found, problems


def _parse_kick_time(value):
    if not isinstance(value, str):
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:  # Kick's zone-less times are UTC
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _kick_short_id(*values):
    """Return the last 12 characters of the first value that is a UUID.

    The last group is random in both UUID styles Kick uses. The first group
    of the newer style (version 7) is a clock reading, so it is not used.
    """
    for value in values:
        match = _UUID_RE.fullmatch(value) if isinstance(value, str) else None
        if match:
            return match.group(1)
    return None


def derive_from_kick(files):
    """Read the metadata.json written by the Kick VOD downloader.

    Two formats exist. Downloader 2.7.1 and later save the VOD's entry from
    Kick's channel video list: start_time and id at the top level. Earlier
    versions saved the old video details, with these inside "livestream".
    """
    for path in files:
        if path.name != "metadata.json":
            continue
        data = _load_json(path)
        if not isinstance(data, dict):
            return [], ["metadata.json is not Kick VOD metadata"]
        if isinstance(data.get("livestream"), dict):  # before downloader 2.7.1
            stream = data["livestream"]
            # Prefer the ID used in Kick's current URLs; older metadata has only uuid.
            ids = (stream.get("vod_id"), data.get("uuid"))
        elif "start_time" in data and "id" in data:  # downloader 2.7.1 and later
            stream = data
            ids = (data.get("id"),)
        else:
            return [], ["metadata.json is not Kick VOD metadata"]
        if data.get("is_live"):
            return [], ["Kick metadata.json is for a stream that was still live"]
        start = _parse_kick_time(stream.get("start_time")) or _parse_kick_time(stream.get("created_at"))
        if start is None:
            return [], ["Kick metadata.json has no start time"]
        short_id = _kick_short_id(*ids)
        return _check(start.strftime("%Y%m%d"), int(start.timestamp()), short_id, "Kick metadata.json")
    return [], []


def derive_from_chatlog(files):
    """Read the video ID, date and time from chat_log_*.csv file names."""
    found, problems = [], []
    for path in files:
        match = _CHAT_LOG_RE.fullmatch(path.name)
        if not match:
            continue
        video_id, date, time = match.groups()
        try:
            started = datetime.strptime(date + time, "%Y%m%d%H%M%S").replace(tzinfo=EASTERN)
        except ValueError:
            problems.append("chat_log file name has an invalid date")
            continue
        found.append((date, int(started.timestamp()), video_id))
    return found, problems


# Tried in this order; the first source that gives a name wins.
_SOURCES = [
    (".info.json", derive_from_infojson),
    ("Kick metadata.json", derive_from_kick),
    ("chat_log", derive_from_chatlog),
]


def derive(files):
    """Returns (candidate, source, reason). candidate is None when skipped."""
    problems = []
    for label, reader in _SOURCES:
        found, bad = reader(files)
        problems += bad
        ids = {video_id for _, _, video_id in found}
        if len(ids) > 1:
            return None, label, f"ambiguous: {label} files name {len(ids)} different videos"
        if found:
            # Several files for one video: use the earliest.
            return min(found, key=lambda c: c[1]), label, ""
    return None, "", "; ".join(dict.fromkeys(problems)) or "no metadata file"


def plan_renames(root: Path, standard_only: bool = False):
    """Work out a new name for every folder under root. Changes nothing.

    Returns a list of row dicts: path, new_name, source, status, reason.
    """
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        # Hidden folders are left alone; os.walk does not descend into symlinks.
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        folder = Path(dirpath)
        files = sorted(
            folder / name for name in filenames
            if not name.startswith(".") and not _OWN_FILE_RE.fullmatch(name)
        )
        if not files:
            continue  # empty, or only holds other folders
        candidate, source, reason = derive(files)
        rows.append({
            "path": folder, "candidate": candidate, "new_name": "",
            "source": source, "status": "skipped", "reason": reason,
        })

    # Give out names one parent folder at a time, so duplicates get _2, _3.
    by_parent = defaultdict(list)
    for row in rows:
        if row["candidate"]:
            row["base"] = "{}_{}_{}".format(*row["candidate"])
            by_parent[row["path"].parent].append(row)
    for parent, group in by_parent.items():
        taken = set()
        # Folders already carrying their name keep it, whatever the order.
        group.sort(key=lambda r: (not r["path"].name.startswith(r["base"]), r["path"].name))
        for row in group:
            current = row["path"].name
            n = 1
            while True:
                name = row["base"] if n == 1 else f"{row['base']}_{n}"
                if name == current or (name.lower() not in taken and not (parent / name).exists()):
                    break
                n += 1
            taken.add(name.lower())
            notes = []
            if n > 1:
                notes.append("duplicate")
            if row["source"] == "chat_log":
                notes.append(CHAT_LOG_NOTE)
            row["new_name"] = name
            row["reason"] = "; ".join(notes)
            if name == current:
                row["status"] = "ok"
            elif standard_only and not _STANDARD_RE.fullmatch(current):
                row["status"] = "suggestion only"
            else:
                row["status"] = "rename"
    return rows


def _unused(path: Path) -> Path:
    """Return path, or path with -2, -3... added if that file already exists."""
    n = 1
    candidate = path
    while candidate.exists():
        n += 1
        candidate = path.with_name(f"{path.stem}-{n}{path.suffix}")
    return candidate


def apply_plan(rows, log_path: Path) -> int:
    """Rename every row with status 'rename'. Returns the number of failures.

    The undo log is only created when there is something to rename.
    """
    # Deepest first, so renaming a parent never invalidates a child's path.
    todo = sorted(
        (r for r in rows if r["status"] == "rename"),
        key=lambda r: len(r["path"].parts), reverse=True,
    )
    if not todo:
        return 0
    failures = 0
    with open(log_path, "x", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["old_path", "new_path"])
        for row in todo:
            old = row["path"]
            new = old.with_name(row["new_name"])
            try:
                # os.rename would silently replace an empty folder.
                if new.exists():
                    raise FileExistsError("target already exists")
                old.rename(new)
            except OSError as exc:
                row["status"] = "failed"
                row["reason"] = str(exc)
                failures += 1
                continue
            writer.writerow([old, new])
            fh.flush()  # the log stays accurate if the run is interrupted
            row["status"] = "renamed"
    return failures


def undo(log_path: Path) -> int:
    """Reverse the renames recorded in an undo log. Returns failures."""
    with open(log_path, newline="", encoding="utf-8") as fh:
        entries = [(Path(r["old_path"]), Path(r["new_path"])) for r in csv.DictReader(fh)]
    failures = 0
    for old, new in reversed(entries):
        if old.parent != new.parent:
            problem = "log row moves a folder to another parent"
        elif not new.is_dir():
            problem = "renamed folder not found"
        elif old.exists():
            problem = "original name is already in use"
        else:
            problem = ""
            try:
                new.rename(old)
            except OSError as exc:
                problem = str(exc)
        if problem:
            failures += 1
            print(f"failed    {new}  ({problem})")
        else:
            print(f"restored  {new.name}  ->  {old}")
    print(f"\n{len(entries) - failures} restored, {failures} failed.")
    return failures


def _display(path: Path, root: Path) -> str:
    return root.name if path == root else str(path.relative_to(root))


def print_table(rows, root: Path) -> None:
    width = max((len(r["status"]) for r in rows), default=0)
    for row in rows:
        line = f"{row['status']:<{width}}  {_display(row['path'], root)}"
        if row["new_name"]:
            line += f"  ->  {row['new_name']}  [{row['source']}]"
        if row["reason"]:
            line += f"  ({row['reason']})"
        print(line)
    counts = Counter(r["status"] for r in rows)
    print("\n" + ", ".join(f"{n} {status}" for status, n in sorted(counts.items())) if rows else "No folders with files found.")


def write_csv(rows, csv_path: Path, root: Path) -> None:
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["folder", "new_name", "source", "status", "reason"])
        for row in rows:
            writer.writerow([
                _display(row["path"], root), row["new_name"],
                row["source"], row["status"], row["reason"],
            ])


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Rename download folders to <upload_date>_<timestamp>_<video_id>. "
                    "Preview only unless --apply is given."
    )
    parser.add_argument("root", nargs="?", help="Folder to search (recursively)")
    parser.add_argument("--apply", action="store_true",
                        help="Rename the folders and write an undo log")
    parser.add_argument("--standard-only", action="store_true",
                        help="Only rename folders named outputN or kick_outputN; "
                             "list other folders as suggestions")
    parser.add_argument("--csv", metavar="FILE",
                        help="Where to write the table as CSV "
                             "(preview default: rename_preview_<date>_<time>.csv in ROOT)")
    parser.add_argument("--undo", metavar="LOG",
                        help="Reverse the renames recorded in a rename_log_*.csv")
    args = parser.parse_args()

    if args.undo:
        if args.root or args.apply or args.standard_only or args.csv:
            parser.error("--undo takes only the log file")
        log_path = Path(args.undo)
        if not log_path.is_file():
            parser.error(f"undo log not found: {log_path}")
        return 1 if undo(log_path) else 0

    if not args.root:
        parser.error("ROOT is required (or use --undo LOG)")
    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"not a folder: {root}")

    rows = plan_renames(root, args.standard_only)
    # If ROOT itself gets a new name, keep this script's files next to it.
    root_named = any(r["path"] == root and r["new_name"] for r in rows)
    out_dir = root.parent if root_named else root
    stamp = datetime.now(EASTERN).strftime("%Y%m%d_%H%M%S")

    failures = 0
    log_path = _unused(out_dir / f"rename_log_{stamp}.csv")
    if args.apply:
        failures = apply_plan(rows, log_path)

    print_table(rows, root)

    if args.csv or not args.apply:
        csv_path = Path(args.csv) if args.csv else _unused(out_dir / f"rename_preview_{stamp}.csv")
        write_csv(rows, csv_path, root)
        print(f"Table written to: {csv_path}")
    if args.apply:
        if log_path.exists():
            print(f"Undo log: {log_path}")
            print(f"To reverse: python {Path(__file__).name} --undo \"{log_path}\"")
        else:
            print("Nothing to rename.")
    else:
        print("Preview only: nothing was renamed. Add --apply to rename.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
