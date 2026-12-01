"""
S7 after AD's walk of 1 Dec 2026, item 10 (AD's brief to D2Dev of 1 Dec, §2.1;
OD countersigned the build).

On pluralitie at 98% used, S7 said "This month's allowance is used. Your
project has used its full allowance", said "Everything you've already
finished is safe" where nothing had been finished, and offered a download
link to `#` when no task had kept anything.

- The headline is CD's D3 line (CD close of 20 Nov), with the app named
  (AD ruling 2.1.5, by an {app} placeholder; PENDING CD).
- The "safe" sentence appears only when the stop kept finished work.
- The download link appears only when a task ran and kept something.

The real metering.js and metering_strings.js run against the stand-in page
of the paid-tier tests. Written first and run against the code as it
stood, where each failed.
"""
from tests.test_paid_tier_b3_screens import STRINGS, _page, _project, _text

D3 = "There isn't enough allowance left in this project for this sanzognie task."
SAFE = "Everything you've already finished is safe."


def _stop(tmp_path, task="null"):
    return _page(tmp_path, _project(used_pct=98.0),
                 then=f"window.ArtieMetering.handled({{ code: 'allowance_exhausted', scope: 'project', task: {task} }});")


def test_the_headline_is_cds_d3_line_naming_the_app(tmp_path):
    t = _text(_stop(tmp_path)["panel"]).replace("&#39;", "'")
    assert D3 in t
    assert "used its full allowance" not in t and "This month's allowance is used" not in t
    s = STRINGS.read_text(encoding="utf-8")
    entry = s[s.index("  // S7 — the stop"):s.index("  S7: {")]
    assert "PENDING CD" in entry


def test_with_no_task_neither_the_safe_sentence_nor_the_link_is_shown(tmp_path):
    r = _stop(tmp_path)
    t = _text(r["panel"]).replace("&#39;", "'")
    assert SAFE not in t
    assert "artie-partial-link" not in r["panel"]


def test_a_task_that_kept_nothing_shows_neither(tmp_path):
    r = _stop(tmp_path, task="{ task_id: 't1', result: { reason: 'allowance_exhausted' } }")
    t = _text(r["panel"]).replace("&#39;", "'")
    assert SAFE not in t and "artie-partial-link" not in r["panel"]


def test_a_task_that_kept_its_finished_work_shows_both(tmp_path):
    r = _stop(tmp_path, task="{ task_id: 't1', result: { reason: 'allowance_exhausted', kept: { rows: [{ doc_id: 'd1' }] } } }")
    t = _text(r["panel"]).replace("&#39;", "'")
    assert SAFE in t
    assert "artie-partial-link" in r["panel"]
