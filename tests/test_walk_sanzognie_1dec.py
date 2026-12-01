"""
sanzognie's page after AD's walk of 1 Dec 2026 (AD's brief to D2Dev of 1 Dec,
items 2, 3, 4 and 6, §2.3; OD countersigned the build).

The page's own script runs, under JavaScriptCore, against a stand-in DOM:
- item 4: each label names its own file, numbered one after another, in the
  files' name order (the walk saw DOC001 = doc-35 and only odd numbers);
- item 2 and §2.3: a document left out is named with its plain reason, and
  one "Try again" codes only those, at the larger cap where an answer was
  too long;
- item 3: after a stop, a queued document reads "not coded";
- item 6: a stop's kept rows are offered as a CSV in a full run's form,
  marked partial with the reason; a document left out is never a row of
  zeros, and the header names it (§2.3.4).

Written first and run against the page as it stood, where each failed.
"""
import json
import re
from pathlib import Path

from tests.test_metering_fixes_after_test import _run

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "apps/sanzognie/index.html").read_text(encoding="utf-8")
COMMON = (ROOT / "edu_common.js").read_text(encoding="utf-8")
SCRIPT = PAGE[PAGE.index("<script>\n// ── State"):].split("<script>", 1)[1].split("</script>", 1)[0]

DOM = r"""
var made = {};
function el(id) {
  if (!made[id]) made[id] = { id: id, innerHTML: '', textContent: '', value: '', disabled: false, style: {},
    classList: { add: function () {}, remove: function () {}, toggle: function () {} },
    addEventListener: function () {}, appendChild: function (c) { (this.kids = this.kids || []).push(c); },
    querySelector: function (q) { return el(this.id + ' ' + q); }, scrollIntoView: function () {} };
  return made[id];
}
var n = 0;
var document = { getElementById: el, createElement: function () { n += 1; return el('new' + n); },
                 querySelector: function () { return { value: 'rating' }; }, querySelectorAll: function () { return []; },
                 addEventListener: function () {} };
var window = { addEventListener: function () {} };
var console = { warn: function () {}, error: function () {}, log: function () {} };
var setTimeout = function (f) { f(); };
var DOWNLOADS = [];
"""


def _page(tmp_path, then, read):
    # The page's helpers come from edu_common.js on window; download() is captured.
    prog = (DOM + COMMON + "\nvar escHtml = window.escHtml, csvCell = window.csvCell, today = window.today,"
            " assignConceptIds = window.assignConceptIds, formatBytes = window.formatBytes;\n" + SCRIPT
            + "\ndownload = function (name, content) { DOWNLOADS.push({ name: name, content: content }); };\n" + then)
    return _run(prog, read, tmp_path)


def test_each_label_names_its_own_file_numbered_in_order(tmp_path):
    r = _page(tmp_path, "addFiles([{ name: 'doc-35.txt', size: 1 }, { name: 'doc-2.txt', size: 1 }, { name: 'doc-10.txt', size: 1 }]);"
                        "addFiles([{ name: 'doc-1.txt', size: 1 }]);",
              "JSON.stringify(corpusDocs.map(function (d) { return d.id + '=' + d.name; }))")
    assert r == ["DOC001_doc-2=doc-2.txt", "DOC002_doc-10=doc-10.txt", "DOC003_doc-35=doc-35.txt",
                 "DOC004_doc-1=doc-1.txt"]


CONCEPTS = "[{ term: 'access', concept_id: 1 }, { term: 'supply', concept_id: 2 }]"
SETUP = ("addFiles([{ name: 'doc-1.txt', size: 1 }, { name: 'doc-2.txt', size: 1 }, { name: 'doc-3.txt', size: 1 }]);"
         "var rows = reconstructDtmRows({ rows: [{ doc_id: 'DOC001_doc-1', extraction_method: 'text',"
         " scores: { '1': { value: 2, low_confidence: true }, '2': { value: 0, low_confidence: false } } }],"
         " provenance: { left_out: [{ doc_id: 'DOC002_doc-2', code: 'coding_too_long' }] } }, " + CONCEPTS + ");")


def test_a_document_left_out_is_named_with_its_reason_and_can_be_tried_again(tmp_path):
    r = _page(tmp_path, SETUP + "renderLeftOut([{ doc_id: 'DOC002_doc-2', code: 'coding_too_long' }]);",
              "JSON.stringify(made['sz-leftout'].innerHTML)")
    assert ("sanzognie couldn&#39;t code doc-2.txt: the answer was too long to finish. It wasn&#39;t charged "
            "twice. Try it again." in r) or ("sanzognie couldn't code doc-2.txt: the answer was too long to finish."
                                             " It wasn't charged twice. Try it again." in r)
    assert 'id="sz-retry"' in r and "ERROR" not in r.upper().replace("ERROR-DISPLAY", "")


def test_a_queued_document_after_a_stop_reads_not_coded(tmp_path):
    r = _page(tmp_path, "addFiles([{ name: 'doc-9.txt', size: 1 }]);",
              "JSON.stringify(szLine('not_reached', 'DOC001_doc-9'))")
    assert r == "doc-9.txt: not coded. This project's allowance is used."


def test_a_partial_matrix_is_a_full_runs_csv_marked_partial_and_left_outs_are_not_zero_rows(tmp_path):
    then = SETUP + ("exportDTM(rows, " + CONCEPTS + ", 'rating', true, { partial: SZ_REASONS.not_reached,"
                    " leftOut: [{ doc_id: 'DOC002_doc-2', code: 'coding_too_long' }], notReached: ['DOC003_doc-3'] });")
    r = _page(tmp_path, then, "JSON.stringify(DOWNLOADS)")
    (dl,) = r
    assert dl["name"].startswith("CR_Phase3_DTM_Partial_1docs_")
    lines = dl["content"].split("\n")
    assert "# Partial: the run stopped before every document was coded, because this project's allowance is used." in lines
    assert "# Left out: doc-2.txt (the answer was too long to finish)" in lines
    assert "# Not coded: 1 document (this project's allowance is used)" in lines
    data = [l for l in lines if l and not l.startswith("#")]
    assert data[0].startswith("Doc_ID,Full_Filename,Extraction_Method")
    assert len(data) == 2 and data[1].startswith("DOC001_doc-1") and data[1].endswith(",2[?],0")
    assert not any("DOC002" in l for l in data), "a document left out was written as a row of zeros"


def test_the_retry_sends_the_kept_rows_back_and_asks_for_the_larger_cap():
    assert "existing_dtm: existingDtm.length ? existingDtm : null" in SCRIPT
    assert "opts.only && lastRun ? lastRun.rows" in SCRIPT
    assert "longer: !!opts.longer" in SCRIPT
    assert re.search(r"runCoding\(\{ only: leftOut\.map\(x => x\.doc_id\), longer \}\)", SCRIPT)
