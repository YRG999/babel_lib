"""Tests for split_text.py. Run: python -m unittest youtube-study/split_text/test_split_text.py"""

import os
import sys
import tempfile
import unittest

from click.testing import CliRunner

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_text import DEFAULT_CHARS, main, split_text  # noqa: E402


def make_text(n_lines: int, line_len: int = 79) -> str:
    """n_lines lines of words, each line_len characters plus a newline."""
    line = ("word " * (line_len // 5 + 1))[:line_len].rstrip()
    return "\n".join(f"{line} {i}" for i in range(n_lines)) + "\n"


class SplitTextTests(unittest.TestCase):
    def test_every_piece_within_limit(self):
        text = make_text(2000)
        for limit in (100, 1000, 16000):
            with self.subTest(limit=limit):
                self.assertTrue(all(len(b) <= limit for b in split_text(text, limit)))

    def test_short_text_is_one_piece(self):
        self.assertEqual(split_text("hello world", 100), ["hello world"])

    def test_prefers_line_break(self):
        text = "a" * 60 + "\n" + "b b b b " * 10
        blocks = split_text(text, 80)
        self.assertEqual(blocks[0], "a" * 60)

    def test_hard_cut_on_long_word(self):
        blocks = split_text("x" * 250, 100)
        self.assertEqual([len(b) for b in blocks], [100, 100, 50])

    def test_no_text_lost(self):
        text = make_text(500)
        joined = "".join(split_text(text, 1000))
        # Only whitespace at the cut points is dropped
        self.assertEqual(joined.replace("\n", "").replace(" ", ""),
                         text.replace("\n", "").replace(" ", ""))


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.runner = CliRunner()

    def tearDown(self):
        self.tmp.cleanup()

    def write_input(self, text: str, name: str = "transcript.txt") -> str:
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def outputs(self) -> list[str]:
        return sorted(n for n in os.listdir(self.dir) if n != "transcript.txt")

    def test_default_chars(self):
        path = self.write_input(make_text(500))  # 40,000 characters
        result = self.runner.invoke(main, [path])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.outputs(), ["transcript_1.txt", "transcript_2.txt", "transcript_3.txt"])
        for name in self.outputs():
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                self.assertLessEqual(len(f.read()), DEFAULT_CHARS)

    def test_chars_option(self):
        path = self.write_input(make_text(100))  # 8,000 characters
        result = self.runner.invoke(main, [path, "-c", "1000"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(len(self.outputs()), 9)

    def test_text_that_fits_writes_nothing(self):
        path = self.write_input("short text\n")
        result = self.runner.invoke(main, [path])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.outputs(), [])
        self.assertIn("10 characters, already within", result.output)
        self.assertIn("paste the original file", result.output)

    def test_trailing_whitespace_does_not_force_a_split(self):
        path = self.write_input("x" * 100 + "\n" * 20)
        result = self.runner.invoke(main, [path, "-c", "100"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.outputs(), [])

    def test_output_dir(self):
        path = self.write_input(make_text(100))
        out = os.path.join(self.dir, "pieces")
        result = self.runner.invoke(main, [path, "-c", "5000", "-o", out])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(sorted(os.listdir(out)), ["transcript_1.txt", "transcript_2.txt"])

    def test_existing_file_stops_without_force(self):
        path = self.write_input(make_text(500))
        self.write_input("old", "transcript_2.txt")
        result = self.runner.invoke(main, [path])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("--force", result.output)
        self.assertEqual(self.outputs(), ["transcript_2.txt"])  # nothing else written
        with open(os.path.join(self.dir, "transcript_2.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "old")

    def test_force_overwrites_and_warns_about_leftovers(self):
        path = self.write_input(make_text(500))
        self.write_input("old", "transcript_1.txt")
        self.write_input("old", "transcript_5.txt")
        result = self.runner.invoke(main, [path, "--force"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("transcript_5.txt", result.output)
        with open(os.path.join(self.dir, "transcript_1.txt"), encoding="utf-8") as f:
            self.assertNotEqual(f.read(), "old")

    def test_zero_chars_rejected(self):
        path = self.write_input("short text\n")
        result = self.runner.invoke(main, [path, "-c", "0"])
        self.assertNotEqual(result.exit_code, 0)

    def test_empty_file_rejected(self):
        path = self.write_input("  \n")
        result = self.runner.invoke(main, [path])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("empty", result.output)


if __name__ == "__main__":
    unittest.main()
