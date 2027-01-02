"""
CorRes and pluralitie after AD's walk of 1 Dec 2026 (AD's brief to D2Dev of
1 Dec, items 8, 9, 11, 12, 14 and 15; OD countersigned the build).

- Item 9: every stop's plain line reaches the screen and stays: each line
  artie's plain.py writes (tests/fixtures/corres_stop_lines.json, copied
  from artie's own fixture, which artie's test checks against plain.STOPS)
  is put through the page's own stopLine() and read back from the page. It
  was a toast that went after six seconds.
- Item 12: another person's run is refused in CorRes's own sentence, on the
  page, not in a toast.
- Item 8: page 3 says, before the run, when a file is below either minimum,
  and what follows; it never says frames will be shown when they can't be;
  the stray "?" after the opening paragraph is gone.
- Item 14: the rights statement opens in place, with no "#" address.
- Item 15: page 6 shows no estimate; a finished check shows its time.
- Item 11: pluralitie shows another person's analysis refused in its own
  sentence, with no code number and no "didn't finish".

Written first and run against the pages as they stood, where each failed.
"""
import json
import re
from pathlib import Path

from tests.test_metering_fixes_after_test import _run

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
HTML = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")
PL = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
LINES = json.loads((ROOT / "tests/fixtures/corres_stop_lines.json").read_text(encoding="utf-8"))


def _fn(src, name):
    """The text of one inner function of the page's script."""
    start = src.index(f"  function {name}(")
    end = src.index("\n  }\n", start) + 4
    return src[start:end]


STUB = r"""
var box = { textContent: '', hidden: true, scrollIntoView: function () {} };
function $(sel) { return sel === '#tr-stop' ? box : null; }
"""


def test_every_stop_line_reaches_the_screen_and_stays(tmp_path):
    prog = STUB + _fn(JS, "stopLine") + _fn(JS, "clearStop") + "\nvar SEEN = [];\n" + "".join(
        f"stopLine({json.dumps(line)}); SEEN.push([box.textContent, box.hidden]);\n" for line in LINES.values())
    seen = _run(prog, "JSON.stringify(SEEN)", tmp_path)
    assert len(seen) == len(LINES) == 20
    for (shown, hidden), line in zip(seen, LINES.values()):
        assert shown == line and hidden is False
    # Nothing takes it away but the next action.
    assert "setTimeout" not in _fn(JS, "stopLine")


def test_a_stopped_run_and_any_failed_call_use_the_lasting_line():
    # Since 2 Dec 2026 the server's line names CorRes, and the stop offers the
    # reviewer's report (AD's brief to D2Dev of that day, §2 rows 2 and 3).
    assert "stopLine(plain + details, { report: true }); return;" in JS
    assert "toast(lead + plain + details)" not in JS
    fail = _fn(JS, "fail")
    assert "stopLine(" in fail and "toast(" not in fail
    assert 'id="tr-stop"' in HTML and 'role="alert"' in HTML


def test_the_next_action_clears_it():
    assert JS.count("clearStop();") >= 3


def test_page_3_says_below_either_minimum_before_the_run(tmp_path):
    prog = ("var run = { minimums: { documents: 50, concepts: 6 }, check: { documents: 40, concepts: ['a', 'b'] } };\n"
            "function $$() { return []; }\n"
            + JS[JS.index("  const NUMBER_WORDS"):JS.index("  function renderPrecheck(")]
            + "\nvar OUT = belowMinimum(); run.check.documents = 60; run.check.concepts = ['a','b','c','d','e','f'];"
              " var NONE = belowMinimum();")
    r = _run(prog, "JSON.stringify([OUT, NONE])", tmp_path)
    out, none = r
    assert out == [
        "CorRes needs at least six concept columns to find frames; your file has 2. With fewer, the analysis stops "
        "at its first step, before any view or frames are drawn.",
        "CorRes needs at least 50 documents for a full analysis; your file has 40. With fewer, the analysis stops "
        "after its first checks, before any view or frames are drawn."]
    assert none == []


def test_page_3_never_promises_frames_it_cannot_show_and_loses_the_stray_question_mark():
    assert "No document details were found${belowMinimum().length ? '.' :" in JS
    assert "$('#p3-opening').innerHTML = esc(OPENING);" in JS
    assert "tip('p3.opening')" not in JS
    assert 'id="p3-precheck"' in HTML


def test_the_rights_statement_opens_in_place():
    fn = _fn(JS, "renderRights")
    assert "<details" in fn and "<summary>Rights and citation.</summary>" in fn
    assert 'href="#"' not in fn


def test_page_6_shows_no_estimate_and_a_finished_check_its_time():
    fn = _fn(JS, "renderChecklist")
    assert "estimate_seconds" not in fn and "About ${" not in fn
    assert "' · done in ' + fmtS(i.seconds)" in fn
    assert "startAndFollow({ line: item.title," in JS


def test_pluralitie_refuses_another_persons_analysis_in_its_own_sentence(tmp_path):
    fn = PL[PL.index("  function failed(err) {"):PL.index("\n  }\n", PL.index("  function failed(err) {")) + 4]
    prog = ("var SHOWN = []; function showError(m) { SHOWN.push(m); }\nvar window = {};\n" + fn
            + "\nvar e = new Error('API error 403: pluralitie can only open an analysis for the person who made it.');"
              " e.code = 'not_your_run'; e.status = 403;"
              " e.detail = { code: 'not_your_run', message: 'pluralitie can only open an analysis for the person who made it.' };"
              " failed(e);")
    (shown,) = _run(prog, "JSON.stringify(SHOWN)", tmp_path)
    assert shown == "pluralitie can only open an analysis for the person who made it."
