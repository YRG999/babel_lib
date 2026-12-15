# convertcsv.py version 2.5.0
# For converting YouTube live chat text files manually copied from videos to CSV format.
# See CHANGELOG.md for version history.

import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# Pre-built translation table: maps zero-width chars + narrow no-break space to removal/space
_ZW_TABLE = str.maketrans({
    "\u200b": None,
    "\u200c": None,
    "\u200d": None,
    "\ufeff": None,
    "\u202f": " ",
})

_TIMESTAMP_RE = re.compile(r"^\d{1,2}:\d{2}\s*[AP][Mm]$", re.IGNORECASE)
_DOLLAR_RE = re.compile(r"^(?:[A-Z]{0,3}\$)?\d+(?:[.,]\d{2})?$")
_MEMBER_STATUS_RE = re.compile(r"^member\s+for\b", re.IGNORECASE)
_MEMBER_TIER_RE = re.compile(r".*\bmembers?\b$", re.IGNORECASE)
_RANK_RE = re.compile(r"^#\d+$")

# Gift events. Order matters in _apply_event: "Sent 5 ... gift memberships" also
# matches the general _SENT_RE, so the membership pattern is tried first.
_SENT_MEMBERSHIPS_RE = re.compile(r"^sent\s+(.+\bgift memberships?)$", re.IGNORECASE)
_RECEIVED_GIFT_RE = re.compile(r"^received\s+(a gift membership\b.*)$", re.IGNORECASE)
_SENT_RE = re.compile(r"^sent\s+(.+)$", re.IGNORECASE)

# YouTube puts a zero-width character in front of the text a person typed.
# Usernames, badges, membership lines and notices don't have one.
_TYPED_MARKERS = "\u200b\u200c\u200d"

# Notices YouTube inserts into the chat. They belong to no user and are skipped.
_SYSTEM_NOTICE_PREFIXES = ("Welcome to live chat!",)
# Text copied along with the chat that isn't chat, matched as a whole line:
# "Chat..." is the placeholder in the box where a message is typed.
_PAGE_TEXT_LINES = ("Chat...",)


@dataclass
class MessageRow:
    timestamp: str = ""
    user: str = ""
    rank: str = ""
    membership: str = ""
    member_status: str = ""
    member_tier: str = ""
    dollar_amount: str = ""
    event: str = ""
    message_lines: list[str] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.user and not self.message_lines

    def to_csv_row(self) -> list[str]:
        return [
            self.timestamp,
            self.user,
            self.rank,
            self.membership,
            self.member_status,
            self.member_tier,
            self.dollar_amount,
            self.event,
            " ".join(self.message_lines),
        ]


def _normalize(line: str) -> str:
    return line.translate(_ZW_TABLE).strip()


def _is_typed(raw_line: str) -> bool:
    """True when the raw line starts with the marker YouTube puts before typed text."""
    stripped = raw_line.lstrip(" \t")
    return bool(stripped) and stripped[0] in _TYPED_MARKERS


def _apply_event(row: MessageRow, text: str) -> bool:
    """Fill row.event from a gift line. Returns False when text is not a gift line."""
    match = _SENT_MEMBERSHIPS_RE.match(text)
    if match:
        row.event = "gift"
        row.message_lines.append(match.group(1))
        return True
    match = _RECEIVED_GIFT_RE.match(text)
    if match:
        row.event = "received"
        row.message_lines.append(match.group(1))
        return True
    match = _SENT_RE.match(text)
    if match:
        row.event = match.group(1)
        return True
    return False


def _is_timestamp(line: str) -> bool:
    return bool(_TIMESTAMP_RE.match(line))


def _is_membership_line(line: str) -> bool:
    lowered = line.lower()
    return lowered.startswith("new member") or lowered.startswith("member (")


def _is_member_status(line: str) -> bool:
    return bool(_MEMBER_STATUS_RE.match(line))


def _is_member_tier(line: str) -> bool:
    return not _is_membership_line(line) and bool(_MEMBER_TIER_RE.match(line))


def _is_dollar_amount(line: str) -> bool:
    return bool(_DOLLAR_RE.match(line.replace(",", "")))


def parse(raw_lines: list[str]) -> list[list[str]]:
    lines = [_normalize(l) for l in raw_lines]
    rows: list[MessageRow] = []
    current: MessageRow | None = None
    # A paste with timestamps starts each row on the timestamp. A paste without
    # them starts each row on the username line instead.
    has_timestamps = any(_is_timestamp(l) for l in lines)

    def finalize() -> None:
        nonlocal current
        if current and not current.is_empty():
            rows.append(current)
        current = None

    def peek_next_nonempty(idx: int) -> str:
        for j in range(idx + 1, len(lines)):
            if lines[j]:
                return lines[j]
        return ""

    for i, line in enumerate(lines):
        if not line:
            continue

        typed = _is_typed(raw_lines[i])

        if _is_timestamp(line):
            finalize()
            current = MessageRow(timestamp=line)
            continue

        if not typed and (line.startswith(_SYSTEM_NOTICE_PREFIXES) or line in _PAGE_TEXT_LINES):
            continue

        if line.startswith("@"):
            if has_timestamps:
                nxt = peek_next_nonempty(i)
                if current is None or (nxt and _is_membership_line(nxt) and current.user):
                    finalize()
                    current = MessageRow()
                is_username = not current.user
            else:
                # Without timestamps, an "@" line that isn't typed text is always
                # the start of a new row. A typed one is a message with an @mention.
                is_username = not typed
                if is_username:
                    finalize()
                    current = MessageRow()

            if current is None:
                continue
            if is_username:
                # "@user  sent Flower" has the gift on the username line.
                handle, _, rest = line.partition(" ")
                rest = rest.strip()
                current.user = handle
                if rest and not _apply_event(current, rest):
                    current.message_lines.append(rest)
            else:
                current.message_lines.append(line)
            continue

        if current is None:
            continue

        if not current.user:
            current.user = line
        elif typed:
            # Typed text is always message text, even when it looks like a
            # membership tier ("I am a member") or a dollar amount ("5").
            current.message_lines.append(line)
        elif not typed and not current.rank and not current.message_lines and _RANK_RE.match(line):
            current.rank = line
        elif not typed and not current.event and not current.message_lines and _apply_event(current, line):
            pass
        elif not current.membership and _is_membership_line(line):
            current.membership = line
        elif not current.member_status and _is_member_status(line):
            current.member_status = line
        elif not current.member_tier and _is_member_tier(line):
            current.member_tier = line
        elif not current.dollar_amount and _is_dollar_amount(line):
            current.dollar_amount = line
        else:
            current.message_lines.append(line)

    finalize()
    return [row.to_csv_row() for row in rows]


_CSV_HEADER = [
    "timestamp", "user", "rank", "membership", "member_status",
    "member_tier", "dollar_amount", "event", "message",
]


def main() -> None:
    if len(sys.argv) > 1:
        input_path_str = sys.argv[1].strip()
    else:
        input_path_str = input("Enter input file name (e.g. input.txt): ").strip()
    if not input_path_str:
        raise ValueError("Input file name cannot be empty")

    input_path = Path(input_path_str)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    output_path = input_path.with_name(
        f"{input_path.stem}_output.csv" if input_path.suffix else f"{input_path.name}_output"
    )

    raw_lines = input_path.read_text(encoding="utf-8").splitlines()
    rows = parse(raw_lines)

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(_CSV_HEADER)
        writer.writerows(rows)

    print(f"Parsed {len(rows)} message rows from {input_path.name} to {output_path.name}")


if __name__ == "__main__":
    main()
