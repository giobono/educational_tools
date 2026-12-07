"""
gioianie's page offers "Run fresh" beside a reused extraction (OD's brief to
D2Dev of 30 Nov 2026, §3; AD's rulings note of 30 Nov, ruling 5).

The API reports each reuse in the typology's `extraction_documents`, with the
original's date. The page says which documents were reused and from when,
and offers to run them fresh, which is charged; the new words are D2Dev's and
marked PENDING CD.

Written first and run against the tree as it stood, where each failed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "apps/gioianie/index.html").read_text(encoding="utf-8")


def test_the_page_reads_which_extractions_were_reused():
    assert "extraction_documents" in PAGE and ".reused" in PAGE and "original_date" in PAGE


def test_run_fresh_is_offered_and_sends_run_fresh():
    assert 'id="run-fresh-btn"' in PAGE
    assert "params.run_fresh = true" in PAGE


def test_the_offer_says_it_is_charged_and_is_marked_pending_cd():
    block = PAGE[PAGE.index("function showReused"):]
    assert "CD accepted 7 Dec" in block[:400]
    assert "charged" in block[:2000]
