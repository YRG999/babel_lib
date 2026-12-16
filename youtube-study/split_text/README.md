# README

`split_text.py` cuts a large text file, such as a stream transcript, into numbered files small enough to paste into an LLM chat window. The default is 16,000 characters per file, the most the chat window it was written for holds.

It was adapted from `clean_text.py` in the [reddit_sentiment](https://github.com/YRG999/reddit_sentiment) repo. The text-cleaning feature (and its NLTK dependency) was left out: this version only splits, and the text in each file is exactly as it was in the input.

To use `split_text.py`:

1. Run `python split_text.py <path/to/file.txt>`.
2. Optionally pass `--chars N` (or `-c N`) to change the size of each file (default: 16000).
3. Paste the files into the chat one at a time, in number order. If the text already fits in one paste, the program says so and writes nothing.

## Example

```zsh
python split_text.py transcript.txt
python split_text.py transcript.txt --chars 8000
python split_text.py transcript.txt -c 8000 -o pieces/
```

For a 40,000-character `transcript.txt` with the default size, the first command prints:

```text
Saved .../transcript_1.txt (15,985 characters)
Saved .../transcript_2.txt (15,955 characters)
Saved .../transcript_3.txt (8,939 characters)
3 files, 40,879 characters, max 16,000 each
```

## Options

| Option | Default | Description |
| --- | --- | --- |
| `INPUT_FILE` | required | The text file to split (UTF-8) |
| `--chars`/`-c N` | `16000` | Maximum characters per output file |
| `--output-dir`/`-o DIR` | the input file's folder | Folder for the output files; created if it doesn't exist |
| `--force` | off | Overwrite output files that already exist |

## Output files

- **Text longer than the limit:** `<name>_1.txt`, `<name>_2.txt`, `<name>_3.txt`, … (the input's own extension is kept).
- **Text that already fits:** no files are written, because the original file can be pasted as it is. The program prints a framed note instead:

  ```text
  ===============================================================================
  transcript.txt has 9,500 characters, already within
  the 16,000-character limit per file. No files written: paste the original file.
  ===============================================================================
  ```

- **Files from an earlier run:** if any output file already exists, the program stops before writing anything and lists them; pass `--force` to overwrite. After writing, it warns about numbered files for the same input that this run didn't write (for example, an old `_5` when this run made only three files), so they aren't mistaken for part of the new set.

Spaces and blank lines at the very start and end of the input are ignored, both in the character count and in the pieces.

## Where it splits

For each piece, the program looks at the first N characters and cuts:

1. at the last line break, unless that line break is in the first half of the piece (which would make the piece very short);
2. otherwise at the last space;
3. otherwise (one word longer than N) at exactly N characters.

Spaces and line breaks at the cut point are dropped, so the total of the files can be a few characters less than the input. No other text is lost or changed.

### In plain English

Think of cutting a long letter to fit into several envelopes. You'd rather cut between paragraphs than in the middle of a sentence, so the program first looks for the end of a line near the size limit. If the nearest line end is too far back, the envelope would go out half empty, so it cuts between two words instead. Only a single "word" longer than the whole envelope gets cut in the middle.

## Tests

```zsh
python -m unittest youtube-study/split_text/test_split_text.py
```

## Notes

- Input file must be UTF-8 encoded.
- The limit counts characters, not bytes or tokens. If the chat window's limit includes your own prompt, pass a smaller `--chars`.
