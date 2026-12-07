"""
The pages before promotion (AD's brief to D2Dev of 3 Dec 2026 v1.1; the OD
human half released the build).

- §2 row 1: pluralitie's step 2 lists pairs above expectation, ranked by
  CorRes's residual, with the count beside it, under the brief's line.
- §2 rows 2 and 3: each concept shows CorRes's reason for its class, and its
  share as a share of documents.
- §2 row 4: step 3 says the model reads the figures and CorRes's measures.
- §2 row 5: CorRes's pages 5 and 6 both offer pluralitie while it is on at the
  host; while it is off, neither shows a link, and no CorRes text promises it.
- §3 row 13: a task held by the rate limit shows the server's waiting line.
- §3 row 16: the allowance line S18 is marked PENDING CD.
"""
import json
import re

from tests.test_metering_fixes_after_test import ROOT, _run
from tests.test_pluralitie_on_artie import _page, _session, _text

PL = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
PL_HTML = (ROOT / "apps/pluralitie/index.html").read_text(encoding="utf-8")
TR = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
TR_HTML = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")
COMMON = (ROOT / "edu_common.js").read_text(encoding="utf-8")
STRINGS = (ROOT / "apps/common/metering_strings.js").read_text(encoding="utf-8")


def _evidence(tmp_path, **f1):
    s = _session()
    s["evidence"]["frames"][0].update(f1)
    return _text(_page(tmp_path, s, search="?session=pls_0123456789abcdef")["evidence"])


def test_row_1_pairs_ranked_by_residual_with_the_count(tmp_path):
    t = _evidence(tmp_path, pairs_above_expectation=None, strongest_pairs=[
        {"concepts": ["future planning", "levee maintenance"], "documents_with_both": 12, "residual": 1.29},
        {"concepts": ["farm losses", "media coverage"], "documents_with_both": 15, "residual": 2.68},
        {"concepts": ["x", "y"], "documents_with_both": 20, "residual": -0.2}])
    assert "Pairs that occur together more often than their prevalence predicts" in t
    assert "Concepts that travel together" not in t
    assert t.index("farm losses + media coverage") < t.index("future planning + levee maintenance")
    assert "residual 2.68 · together in 15 documents" in t
    assert "x + y" not in t                                          # at or below zero: not listed


def test_rows_2_and_3_the_reason_and_the_share_of_documents(tmp_path):
    t = _evidence(tmp_path, members=[
        {"concept": "insurance claims", "class": "diffuse", "documents": 20, "share_of_corpus": 0.333,
         "basis": "weakly placed: no more pattern than chance (the signal test)"},
        {"concept": "evacuation", "class": "diffuse", "documents": 12, "share_of_corpus": 0.2,
         "basis": "weakly placed: drawn towards Frame A, but without a positive residual with it"}])
    assert "insurance claims in 33% of documents (20) weakly placed: no more pattern than chance (the signal test)" in t
    assert "weakly placed: drawn towards Frame A, but without a positive residual with it" in t


def test_row_4_step_3_says_the_figures_and_corres_measures():
    assert "A language model reads the figures above and CorRes's measures" in PL_HTML
    assert "reads the counts above" not in PL_HTML


def _side_step(tmp_path, enabled):
    fn = TR[TR.index("  function sideStep() {"):TR.index("\n  }\n", TR.index("  function sideStep() {")) + 4]
    prog = ("var EL = {}; function mk(id) { return EL[id] = EL[id] || { id: id, hidden: true, href: undefined,"
            " removeAttribute: function (a) { this[a] = undefined; } }; }"
            " function $(sel) { return mk(sel.replace('#', '')); }"
            f" var window = {{ APPS_ENABLED: {json.dumps(enabled)} }}; var run = {{ run_id: 'my_corpus_1' }};\n"
            + fn + "\nsideStep(); var OUT = ['p5', 'p6'].map(function (p) { return [EL[p + '-next'].hidden,"
            " EL[p + '-pluralitie'].href || null]; });")
    return _run(prog, "JSON.stringify(OUT)", tmp_path)


def test_row_5_pages_5_and_6_offer_pluralitie_while_it_is_on(tmp_path):
    assert _side_step(tmp_path, {"pluralitie": True}) == [
        [False, "/apps/pluralitie/?run=my_corpus_1"], [False, "/apps/pluralitie/?run=my_corpus_1"]]


def test_row_5_neither_page_links_to_it_while_it_is_off(tmp_path):
    for enabled in ({"pluralitie": False}, None):          # off, or the flag missing: off
        assert _side_step(tmp_path, enabled) == [[True, None], [True, None]]


def test_row_5_no_other_corres_text_promises_pluralitie():
    visible = re.sub(r"<!--.*?-->", "", TR_HTML, flags=re.S)
    for panel in ("p5-next", "p6-next"):
        start = visible.index(f'id="{panel}"')
        visible = visible[:start] + visible[visible.index("</div>", start):]
    assert "pluralitie" not in visible.lower()
    code = "\n".join(l for l in TR.splitlines() if not l.strip().startswith("//"))
    assert [m for m in re.findall(r"[`'\"][^`'\"\n]*pluralitie[^`'\"\n]*[`'\"]", code, re.I)
            if "/apps/pluralitie/" not in m and "APPS_ENABLED" not in m and "#" not in m] == []
    assert "sideStep();" in TR[TR.index("  function renderChecklist() {"):]


def test_row_13_the_waiting_line_is_shown_and_cleared(tmp_path):
    fn = COMMON[COMMON.index("function _crWaitingLine(text) {"):COMMON.index("window._crWaitingLine")]
    prog = ("var BODY = []; var NODES = {}; var document = { getElementById: function (id) { return NODES[id] || null; },"
            " createElement: function () { return { style: {}, setAttribute: function () {},"
            " remove: function () { delete NODES[this.id]; } }; }, body: { appendChild: function (n) { NODES[n.id] = n; } } };\n"
            + fn + "\n_crWaitingLine('gioianie is waiting: you have made 10 requests'); var shown = NODES['artie-waiting'].textContent;"
            " _crWaitingLine(null); var OUT = [shown, !!NODES['artie-waiting']];")
    shown, still = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert shown.startswith("gioianie is waiting") and still is False
    assert "task.progress && task.progress.waiting" in COMMON


def test_row_16_the_allowance_line_is_pending_cd():
    block = STRINGS[STRINGS.index("// S18"):STRINGS.index("S18: {")]
    assert "CD accepted 7 Dec" in block and "per person" in block
