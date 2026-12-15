# README

To use `convertcsv.py`:

1. Copy the livechat from an ongoing stream.
2. Save it as a text file in the `pastes/` folder next to the program. Create the folder if it isn't there (`mkdir pastes`): Git ignores it, so a fresh clone doesn't have it.
3. Run `python convertcsv.py` and enter the path of the text file when prompted, or pass it directly: `python convertcsv.py pastes/textfile.txt`.
4. The program saves the CSV next to the text file, so also in `pastes/`, and prints the output filename.

## CSV columns

- timestamp - Chat message timestamp captured from the transcript. Empty when the paste has no timestamps.
- user - Username handle (typically starting with `@`).
- rank - The `#1`, `#2` or `#3` badge YouTube shows under some usernames.
- membership - Membership badge text such as “Member (2 months)” or “New member”.
- member_status - Extended status details like “Member for 12 months”, when present.
- member_tier - Membership tier label such as “Support Group Members”, when provided.
- dollar_amount - Donation amount for Super Chats or similar paid messages.
- event - A gift the user sent or received. Empty for an ordinary message.
- message - Combined text of the chat message body.

### user

**Haven't tested** with live chat that doesn't include the username with an `@`.

### rank

The badge is only read from the line YouTube adds between the username and the message. A message someone typed as `#1` stays in `message`.

### event

| Line in the paste | event | message |
| --- | --- | --- |
| `@exampleuser sent Flower` | `Flower` | *(empty)* |
| `@examplegifter`, then `Sent 5 Example gift memberships` | `gift` | `5 Example gift memberships` |
| `@exampleuser`, then `received a gift membership by @examplegifter` | `received` | `a gift membership by @examplegifter` |

The gift name is kept as YouTube wrote it. A message someone typed that begins with "sent" stays in `message`.

## Pastes with and without timestamps

The script handles both. It looks for a timestamp line (such as `10:42 PM`) anywhere in the paste:

- **With timestamps:** each timestamp starts a new row.
- **Without timestamps:** each username line starts a new row.

In both, the script relies on an invisible character that YouTube puts in front of the text a person typed, and not in front of a username, badge or membership line. That is how it tells a username from a message that begins with an `@mention`, and a typed "5" from a dollar amount.

Two lines that are not chat are skipped in both: the "Welcome to live chat!" notice, and `Chat...`, the placeholder of the message box, which gets copied at the end of a paste.

Both formats were checked against a real paste. Why the invisible character matters: [programming_notes.md → convertcsv.py: a paste without timestamps merged most messages into a few rows](../../_doc/programming_notes.md#convertcsvpy-a-paste-without-timestamps-merged-most-messages-into-a-few-rows).

## Pastes and CSVs stay out of Git

A pasted chat and its CSV hold real usernames and message text. Keep both in `pastes/`: the root `.gitignore` ignores that folder, so they can't be committed by accident. A paste saved anywhere else in the repo is not ignored.

## Superchat .99 vs .00

Superchat ends in .99 if it was donated from iOS. Ends in .00 if it was another platform.

Source: <https://www.reddit.com/r/youtube/comments/buww7o/why_do_so_many_smart_chat_donations_end_in_99/>
