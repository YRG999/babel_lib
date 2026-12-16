#!/usr/bin/env python3
"""Split a large text file into numbered files small enough to paste into an LLM chat window."""

import os
import re

import click

# The chat window this was written for holds at most 16,000 characters
DEFAULT_CHARS = 16000


def split_text(text: str, max_chars: int) -> list[str]:
    blocks = []
    while len(text) > max_chars:
        # Prefer a line break (keeps paragraphs intact in raw text), but only if
        # it isn't so early that it would produce a tiny block
        split_at = text.rfind("\n", 0, max_chars)
        if split_at < max_chars // 2:
            split_at = text.rfind(" ", 0, max_chars)
        if split_at <= 0:
            split_at = max_chars
        blocks.append(text[:split_at])
        text = text[split_at:].lstrip()
    if text:
        blocks.append(text)
    return blocks


def output_paths(input_file: str, output_dir: str, count: int) -> list[str]:
    """Name the output files <stem>_1<ext>, <stem>_2<ext>, ..."""
    stem, ext = os.path.splitext(os.path.basename(input_file))
    return [os.path.join(output_dir, f"{stem}_{i}{ext}") for i in range(1, count + 1)]


def callout(lines: list[str]) -> str:
    """Frame a message with rules and blank lines so it stands out in the terminal."""
    rule = "=" * max(len(line) for line in lines)
    return "\n".join(["", rule, *lines, rule, ""])


def leftover_files(input_file: str, output_dir: str, targets: list[str]) -> list[str]:
    """Find output files from an earlier run that this run won't overwrite."""
    if not os.path.isdir(output_dir):
        return []
    stem, ext = os.path.splitext(os.path.basename(input_file))
    pattern = re.compile(rf"^{re.escape(stem)}_\d+{re.escape(ext)}$")
    target_names = {os.path.basename(t) for t in targets}
    return sorted(
        os.path.join(output_dir, name)
        for name in os.listdir(output_dir)
        if pattern.match(name) and name not in target_names
    )


@click.command()
@click.argument("input_file", type=click.Path(exists=True, dir_okay=False, readable=True))
@click.option("--chars", "-c", type=click.IntRange(min=1), default=DEFAULT_CHARS, show_default=True,
              help="Maximum characters per output file")
@click.option("--output-dir", "-o", type=click.Path(file_okay=False), default=None,
              help="Folder for the output files (default: the input file's folder)")
@click.option("--force", is_flag=True, help="Overwrite output files that already exist")
def main(input_file, chars, output_dir, force):
    """Split INPUT_FILE into files of at most --chars characters each.

    The pieces are named <name>_1.txt, <name>_2.txt, ... If the whole text
    already fits, nothing is written: paste the original file.
    """
    with open(input_file, "r", encoding="utf-8") as f:
        # Leading and trailing whitespace would only pad the first and last piece
        text = f.read().strip()

    if not text:
        raise click.ClickException(f"{input_file} is empty or holds only whitespace; nothing to split")

    if len(text) <= chars:
        click.echo(callout([
            f"{os.path.basename(input_file)} has {len(text):,} characters, already within",
            f"the {chars:,}-character limit per file. No files written: paste the original file.",
        ]))
        return

    blocks = split_text(text, chars)

    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(input_file))
    targets = output_paths(input_file, output_dir, len(blocks))

    existing = [t for t in targets if os.path.exists(t)]
    if existing and not force:
        listing = "\n  ".join(existing)
        raise click.ClickException(f"These files already exist (use --force to overwrite):\n  {listing}")

    os.makedirs(output_dir, exist_ok=True)
    for path, block in zip(targets, blocks):
        with open(path, "w", encoding="utf-8") as f:
            f.write(block)
        click.echo(f"Saved {path} ({len(block):,} characters)")

    total = sum(len(b) for b in blocks)
    click.echo(f"{len(blocks)} files, {total:,} characters, max {chars:,} each")

    stale = leftover_files(input_file, output_dir, targets)
    if stale:
        listing = "\n  ".join(stale)
        click.echo(f"Warning: these files are from an earlier run and are not part of this set:\n  {listing}",
                   err=True)


if __name__ == "__main__":
    main()
