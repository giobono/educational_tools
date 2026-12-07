"""
gioianie after AD's walk of 1 Dec 2026, item 7 and §2.3 (AD's brief to D2Dev
of 1 Dec; OD countersigned the build).

In the walk the saturation check dropped 7 of 11 documents with no reasons.
- Phase 1: with an extraction failed, nothing is consolidated until the
  researcher chooses; each document is named with its plain reason, and
  the choice is "Try again" (the larger cap) or "Go on without".
- What went forward without is recorded with the typology.
- The saturation check names each document it could not check, with its
  reason, and "Try again" checks only those, at the larger cap.

The pages' own scripts run under JavaScriptCore against a stand-in DOM.
Written first and run against the pages as they stood, where each failed.
"""
import re
from pathlib import Path

from tests.test_metering_fixes_after_test import _run
from tests.test_walk_sanzognie_1dec import DOM

ROOT = Path(__file__).resolve().parents[1]
COMMON = (ROOT / "edu_common.js").read_text(encoding="utf-8")


def _script(page):
    html = (ROOT / page).read_text(encoding="utf-8")
    blocks = re.findall(r"<script>(.*?)</script>", html, re.S)
    return max(blocks, key=len)


def _page(tmp_path, page, then, read):
    prog = (DOM + "var navigator = {}; var location = { search: '' };\n" + COMMON
            + "\nvar escHtml = window.escHtml, csvCell = window.csvCell, today = window.today,"
            " assignConceptIds = window.assignConceptIds, formatBytes = window.formatBytes;\n"
            + "var CALLS = []; runPhase1 = null;\n" + _script(page) + "\n" + then)
    return _run(prog, read, tmp_path)


LEFT = "[{ doc_id: 'doc-2', title: 'doc-02.txt', code: 'extraction_too_long' }]"


def test_phase_1_asks_before_going_on_without_a_failed_document(tmp_path):
    r = _page(tmp_path, "apps/gioianie/index.html", f"showIncomplete({LEFT}, 6);",
              "JSON.stringify(made['gi-decision'].innerHTML)")
    t = r.replace("&#39;", "'")
    assert "gioianie couldn't process 1 of your documents" in t and "Nothing has been consolidated yet." in t
    assert "gioianie couldn't read doc-02.txt: the answer was too long to finish. You weren't charged for it." in t
    assert 'id="gi-retry"' in t and 'id="gi-go-on"' in t
    assert "error" not in t.lower()


def test_the_choices_send_retry_and_go_on():
    s = _script("apps/gioianie/index.html")
    assert "runPhase1(false, 'retry')" in s and "runPhase1(false, 'go_on')" in s
    assert "params.failed_extractions = failedChoice" in s
    assert "err.code === 'extractions_incomplete'" in s


def test_what_went_forward_without_is_said_with_the_typology(tmp_path):
    r = _page(tmp_path, "apps/gioianie/index.html", f"showLeftOut({LEFT});",
              "JSON.stringify(made['gi-decision'].innerHTML)")
    assert "built without 1 document, as you chose" in r and "doc-02.txt" in r


def test_the_saturation_check_names_each_document_it_could_not_check(tmp_path):
    left = "[{ doc_id: 'doc-3', title: 'doc-03.txt', code: 'saturation_too_long' }, { doc_id: 'doc-6', title: 'doc-06.txt', code: 'saturation_parse_failed' }]"
    r = _page(tmp_path, "apps/gioianie/gioianie_iterate.html", f"showSatLeftOut({left});",
              "JSON.stringify(made['gi-sat-leftout'].innerHTML)")
    t = r.replace("&#39;", "'")
    assert "gioianie couldn't process 2 of your documents" in t
    assert "gioianie couldn't check doc-03.txt: the answer was too long to finish. You weren't charged for it." in t
    assert "gioianie couldn't check doc-06.txt: its answer couldn't be read." in t
    assert 'id="gi-sat-retry"' in t


def test_the_saturation_retry_checks_only_those_at_the_larger_cap_and_keeps_the_rest():
    s = _script("apps/gioianie/gioianie_iterate.html")
    assert "runPhase2({ only: leftOut.map(x => x.title), longer: true })" in s
    assert "longer: !!opts.longer" in s
    assert "allResults = keptResults.concat(" in s


def test_the_typology_csv_names_what_was_left_out(tmp_path):
    then = ("showLeftOut(" + LEFT + "); var GOT = null; Blob = function (parts) { GOT = parts.join(''); };"
            " URL = { createObjectURL: function () { return 'u'; }, revokeObjectURL: function () {} };"
            " document.createElement = function () { return { click: function () {} }; };"
            " exportCSV([{ term: 't', definition: 'd', ambiguous: false, ambiguity_note: '', source_docs: [] }]);")
    r = _page(tmp_path, "apps/gioianie/index.html", then, "JSON.stringify(GOT)")
    assert "# Left out, as you chose: gioianie couldn't read doc-02.txt: the answer was too long to finish." in r
