"""
ArtieOS v0.5 part 2, the page side (OD's brief to D2Dev of 9 Dec 2026, §2.3,
§2.5, §2.7 and §2.8). Read from the source as the page will serve it: there is
no JavaScript runtime on the test machine, so the wiring is checked as text.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


LOG = "apps/common/user_log.js"


# --- 2.8 The header lines of a carried file go into the log -------------------

def test_the_log_sends_the_hash_lines_at_the_head_of_a_csv_word_for_word():
    s = read(LOG)
    assert "function headerLines(text)" in s
    assert "if (!line.startsWith('#')) break;" in s
    # A download sends the lines it wrote; an upload, the lines of the file as it came back.
    assert "payload.header_lines = headerLines(typeof data === 'string' ? data : await headOf(data));" in s
    assert "/\\.csv$/i.test(name)" in s
