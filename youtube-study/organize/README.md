# README

Stand-alone scripts that organize the folders produced by `youtube-downloader-app` and `ytdownload`.

## rename_outputs.py

Renames each download folder to `<upload_date>_<timestamp>_<video_id>`, for example `output7` becomes `20261202_1796186883_12aB45CD6e7`. The folders then sort by date and show which video they hold. Only folders are renamed. The files inside keep their names.

By default the script is a preview: it prints the proposed names, writes them to a CSV, and renames nothing. Add `--apply` to rename.

```zsh
python rename_outputs.py videos/                      # preview: print the table and write it to a CSV
python rename_outputs.py videos/ --csv my_list.csv    # preview, with a chosen CSV name
python rename_outputs.py videos/ --apply              # rename, and write an undo log
python rename_outputs.py videos/ --apply --standard-only
python rename_outputs.py --undo videos/rename_log_20261202_153000.csv
python rename_outputs.py "videos/<group>/output7"     # one folder
```

`ROOT` is searched recursively. Hidden folders and symlinked folders are left alone.

### Options

| Option | Effect |
| --- | --- |
| `--apply` | Rename the folders and write an undo log. Without it, nothing is renamed. |
| `--standard-only` | Rename only folders named `outputN` or `kick_outputN`. Other folders are listed as `suggestion only`. |
| `--csv FILE` | Where to write the table as CSV. A preview always writes one; the default is `rename_preview_<date>_<time>.csv` in `ROOT`. With `--apply`, a CSV is written only when this option is given. |
| `--undo LOG` | Reverse the renames recorded in a `rename_log_*.csv`. |

### Where the name comes from

A folder qualifies if it holds one of these files, whatever the folder is called. The first source that works is used:

| Order | File | upload_date | timestamp | video_id |
| --- | --- | --- | --- | --- |
| 1 | `*.info.json` for a video (yt-dlp) | `upload_date`, or the UTC date of `timestamp` if it is missing | `timestamp` | `id` |
| 2 | `metadata.json` (Kick VOD) | UTC date of `start_time` | `start_time` as epoch seconds | last 12 characters of `id` |
| 3 | `chat_log_<video_id>_<YYYYMMDD>_<HHMMSS>.csv` (`livechat.py`) | date in the file name | date and time in the file name, read as US Eastern time, as epoch seconds | ID in the file name |

A Kick VOD ID is 36 characters long (`xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`), so only its last group of 12 characters goes in the folder name, for example `20261130_1796081400_0000000000b7`. The full ID stays in `metadata.json` inside the folder.

- The Kick VOD downloader has written two formats of `metadata.json`, and both are read:
  - **Version 2.7.1 and later:** the VOD's entry from Kick's channel video list. `start_time` and `id` are at the top level. `id` is the ID in Kick's current web addresses.
  - **Before 2.7.1:** Kick's older video details, which hold these inside a `livestream` section. The start time is `livestream.start_time`. The ID is `livestream.vod_id`, the one in Kick's current web addresses, or `uuid`, Kick's older ID for the same video, when `vod_id` is missing or is not a full ID.
- Both formats give the same kind of ID, so a folder's name looks the same whichever format its `metadata.json` has.
- A `metadata.json` for a stream that was still live (`is_live` is true) is skipped, because it has no finished video. The downloader refuses such streams, so this should not happen.
- The last group is used because it is random in both kinds of ID. The first group of the newer kind is a clock reading, so videos made close together share it.

A name taken from a chat log is approximate: the date and time are when chat capture started, not when the video was uploaded. These rows are marked `approximate: chat capture start time`.

### The table and CSV

Each folder that holds files gets one row. The CSV columns are `folder`, `new_name`, `source`, `status` and `reason`.

| Status | Meaning |
| --- | --- |
| `rename` | Will be renamed with `--apply`. |
| `renamed` | Was renamed in this run. |
| `ok` | Already has its name, so running the script again is safe. |
| `suggestion only` | Has a proposed name but is left alone because of `--standard-only`. |
| `skipped` | No name could be derived. The reason is given. |
| `failed` | The rename was tried and did not work. The reason is given. |

Reasons a folder is skipped:

- `no metadata file`: for example, a folder that holds only text files.
- `playlist-level .info.json (no upload date)`: the file describes a playlist or channel, not one video.
- `ambiguous`: the files in the folder name more than one video.
- An unreadable `.info.json`, or a missing timestamp, upload date or start time.
- `missing or unsafe video ID`: the ID may hold only letters, digits, `_` and `-`, because it becomes part of a folder name.

Folders that hold no files of their own (empty, or only other folders) are not listed.

### Duplicates

When two folders in the same parent folder hold the same video, the second gets `_2` on the end (then `_3`, and so on), and the row is marked `duplicate`.

### Undo

`--apply` writes `rename_log_<date>_<time>.csv` in `ROOT`, with one `old_path,new_path` row per rename. If a log with that name already exists, the new one gets `-2` on the end, so a log is never overwritten. `--undo` reads that file and renames each folder back, newest rename first. It refuses a row if the renamed folder is missing or the original name is in use again.

When several runs have been applied, undo the newest log first.

The preview CSV and the undo log hold real video IDs. Keep them in a gitignored folder.

### Exit status

`0` on success, `1` if any rename or undo row failed, `2` for a usage error.
