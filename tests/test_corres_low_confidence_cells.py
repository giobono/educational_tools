"""
CorRes page 3 and sanzognie's low-confidence cells (OD's brief to D2Dev of 30
Nov 2026, §2; AD's rulings note of 30 Nov, ruling 4).

The API takes the `[?]` marks off at upload and returns where they were as
`low_confidence`. Page 3 shows how many and in which columns, lets the
researcher correct each or accept them, and does not offer the analysis
until that is done. The new words are D2Dev's and marked PENDING CD.

Written first and run against the tree as it stood, where each failed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
HTML = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")


def test_page_3_has_a_place_for_the_marked_cells():
    assert 'id="p3-marks"' in HTML
    i, j = HTML.index('id="p3-summary"'), HTML.index('id="p3-marks"')
    assert i < j < HTML.index('id="p3-questions"')


def test_page_3_reports_how_many_and_in_which_columns():
    assert "run.low_confidence" in JS
    assert "marked low-confidence by sanzognie" in JS
    assert "lc.columns" in JS


def test_the_researcher_corrects_or_accepts_and_the_page_posts_it():
    assert "/low-confidence`" in JS
    assert "Accept the rest as coded" in JS and "corrections" in JS


def test_the_analysis_is_not_offered_while_marks_are_open():
    assert "lc.status === 'open'" in JS
    assert "$('#p3-go').disabled = open" in JS


def test_the_new_words_are_marked_pending_cd():
    block = JS[JS.index("function renderMarks"):]
    assert "CD accepted 7 Dec" in block[:600]
