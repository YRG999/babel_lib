# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Versions before 2.0.0 are the history of `clean_text.py` in the [reddit_sentiment](https://github.com/YRG999/reddit_sentiment) repo, worked out from that repo's git log and CHANGELOG. Each entry gives the reddit_sentiment version it came from.

## [2.0.0] - 2026-12-16

### Changed

- Moved to `youtube-study/split_text/` and renamed `split_text.py`: the program now only splits text.
- Each piece is written to its own file, `<name>_1.txt`, `<name>_2.txt`, …, instead of one file with pieces separated by `---`. A text that already fits gets no output file, only a framed note giving its character count.
- Leading and trailing whitespace in the input is ignored.
- Splitting always runs, with a default of 16,000 characters per file. `--chars`/`-c N` sets the size (replaces `--split`/`-s N`).

### Added

- `--output-dir`/`-o DIR` to write the pieces to another folder (replaces `-o FILE`).
- Stops before overwriting existing output files unless `--force` is passed, and warns about leftover output files from an earlier run.
- Each saved file is reported with its character count.
- `test_split_text.py` unit tests.

### Removed

- Text cleaning (lowercasing, punctuation and stop-word removal, markup preprocessing) and the NLTK dependency.
- `--no-clean`, `--strip-urls` and `--stdout`.

## [1.4.0] - 2026-11-17

From reddit_sentiment 1.13.0.

### Added

- `--no-clean` to skip cleaning and keep the original text, e.g. with `--split N` to chunk a large file unchanged (default output `<input>_split.<ext>`).

### Changed

- `--split` prefers breaking at line breaks (falling back to spaces) so blocks keep paragraphs intact.

## [1.3.1] - 2026-04-08

From reddit_sentiment, released with the 2026-04-08 optimization commit.

### Changed

- Stop-word and punctuation sets are cached at module level instead of rebuilt on every call.

## [1.3.0] - 2026-04-07

From reddit_sentiment 1.7.0.

### Changed

- A preprocessing step before NLTK tokenization removes separator lines, markdown table separator rows, unicode arrows and dashes, and markdown bold/italic/header markers. An extended punctuation filter catches characters NLTK would otherwise keep.
- URLs are collapsed to their domain by default; `--strip-urls` removes them entirely.

## [1.2.0] - 2026-03-29

From reddit_sentiment 1.5.2.

### Added

- `--split`/`-s N` to split output into blocks of N characters (word-boundary safe), separated by `---`.

## [1.1.0] - 2026-03-29

From reddit_sentiment 1.5.1.

### Changed

- Writes to `<input>_cleaned.<ext>` by default instead of stdout; `--stdout` restores printing.

## [1.0.0] - 2026-03-29

From reddit_sentiment 1.5.0.

### Changed

- Rewritten as a stand-alone `click` CLI that takes a file path, with self-contained cleaning logic.

## [0.1.0] - 2025-07-14

From reddit_sentiment 0.8.0.

### Added

- `clean_text.py` text cleaning utility.
