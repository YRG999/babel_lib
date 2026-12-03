# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-02

### Added

- `rename_outputs.py`: renames download folders to `<upload_date>_<timestamp>_<video_id>`. The name comes from a video `.info.json`, a Kick `metadata.json`, or a `chat_log_*.csv` file name, in that order. Files inside the folders are not renamed.
- Kick names use a short ID: the last 12 characters of `livestream.vod_id`, or of `uuid` when `vod_id` is missing. The full 36-character ID stays in `metadata.json`.
- Preview by default: prints the proposed names and writes them to `rename_preview_<date>_<time>.csv` in the searched folder, or to the file given with `--csv FILE`. Nothing is renamed without `--apply`.
- `--apply` renames the folders and writes an undo log, `rename_log_<date>_<time>.csv`. `--undo LOG` reverses a run.
- `--standard-only` renames only folders named `outputN` or `kick_outputN` and lists other folders as suggestions.
- Folders without usable metadata are skipped and listed with the reason. Two folders holding the same video get `_2`, `_3` on the end.
