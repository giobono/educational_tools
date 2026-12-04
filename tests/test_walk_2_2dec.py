"""
The pages after AD's walk of 2 Dec 2026 (AD's brief to D2Dev of that day, the
fixes from walk 2; the OD human half countersigned the build).

- §2 row 16: S7, across pluralitie, gioianie and sanzognie, in three cases:
  A, nothing started; B, stopped part-way with work kept; C, stopped before
  anything finished. The headline names the app; "safe" and the download
  link appear only in B. CorRes, being free, never shows S7.
- §2 row 10: on sanzognie, S7's link reads the page's own words and gives
  the page's own CSV.
- §2 rows 11 and 12: sanzognie's caption claims only what sanzognie does,
  with the share, names CorRes, and isn't colour alone; the partial CSV's
  header says partial, why, and how many were coded.
- §2 rows 1 to 9: CorRes's stop offers the reviewer's report; "Ask for the
  checks" goes through the server and confirms only what it sent; the
  settings open in place; no duration, no stray "?", CorRes by name; a
  working mark in pluralitie.
- §3.3: an unmerged typology is said to be unmerged, with its count, and
  says so in the matrix's header.
- §4: the 30-concept message and the banner's "pause" sentence.

The pages' own scripts run under a JavaScript engine against stand-in DOMs.
Run against the pages at a91c806: the ten tests of this brief's changes
failed. Row 16's ten (the S7 matrix and CorRes) passed there too: they guard
behaviour built on 1 Dec, which row 16 asks to have tested. Row 12's test
failed there only on the new caption line: the partial header itself was
already right.
"""
import json
import re

import pytest

from tests.test_metering_fixes_after_test import METERING, ROOT, STUB, _run
from tests.test_paid_tier_b3_screens import FETCH, READ, STRINGS, _project, _text

SZ = (ROOT / "apps/sanzognie/index.html").read_text(encoding="utf-8")
GI = (ROOT / "apps/gioianie/index.html").read_text(encoding="utf-8")
GI2 = (ROOT / "apps/gioianie/gioianie_iterate.html").read_text(encoding="utf-8")
TR = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
TR_HTML = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")
PL = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
SAFE = "Everything you've already finished is safe."


def _page(tmp_path, app, *, then="", init_extra=""):
    acct = {"person": {"email": "r@example.test"},
            "projects": [_project(product="artie", used_pct=98.0)], "topups": {"enabled": False}}
    prog = (STUB % {"token": json.dumps("t"), "account": json.dumps(acct)}
            + FETCH % {"status": json.dumps({"credited": False})}
            + "\nwindow.location.search = '';\n"
            + STRINGS.read_text(encoding="utf-8") + METERING.read_text(encoding="utf-8")
            + f"\nwindow.ArtieMetering.init({{ appId: '{app}'{init_extra} }}).then(function () {{" + then + "});\n")
    return _run(prog, READ.replace("went:", "got: window.GOT || null, handled: window.HANDLED, went:"), tmp_path)


CASES = {
    "A": "null",
    "B": "{ task_id: 't1', result: { reason: 'allowance_exhausted', kept: { rows: [{ doc_id: 'd1' }] } } }",
    "C": "{ task_id: 't1', result: { reason: 'allowance_exhausted' } }",
}


# ---- §2 row 16 -------------------------------------------------------------------

@pytest.mark.parametrize("app", ["pluralitie", "gioianie", "sanzognie"])
@pytest.mark.parametrize("case", ["A", "B", "C"])
def test_s7_names_the_app_and_says_safe_and_offers_the_link_only_when_work_was_kept(tmp_path, app, case):
    r = _page(tmp_path, app, then=f"window.ArtieMetering.handled({{ code: 'allowance_exhausted', "
                                  f"scope: 'project', task: {CASES[case]} }});")
    t = _text(r["panel"]).replace("&#39;", "'")
    assert f"There isn't enough of your allowance left for this {app} task." in t
    assert (SAFE in t) is (case == "B")
    assert ("artie-partial-link" in r["panel"]) is (case == "B")


def test_corres_never_shows_s7(tmp_path):
    # CorRes's page loads the metering script for sign-in only, with no
    # banner, and nothing it calls is charged, so no call of it can end in an
    # allowance stop. What CorRes's server does send is not S7's.
    assert "banner: false" in TR_HTML or "banner:false" in TR_HTML.replace(" ", "")
    assert "allowance_exhausted" not in TR
    for code in ("stopped", "not_your_run", "not_sent"):
        r = _page(tmp_path, "corres", init_extra=", banner: false, accountBar: true",
                  then=f"window.HANDLED = window.ArtieMetering.handled({{ code: '{code}' }});")
        assert r["handled"] is False
        assert "allowance" not in _text(r["panel"] or "").lower()


# ---- §2 row 10 -------------------------------------------------------------------

def test_sanzognie_s7_link_reads_the_pages_words_and_gives_the_pages_csv(tmp_path):
    r = _page(tmp_path, "sanzognie", then=(
        "window.ArtieMetering.setPartial('Download the coded documents so far (CSV)', function () { window.GOT = 'csv'; });"
        "window.ArtieMetering.handled({ code: 'allowance_exhausted', scope: 'project', task: " + CASES["B"] + " });"
        "registry['artie-partial-link'].onclick({ preventDefault: function () {} });"))
    assert "Download the coded documents so far (CSV)" in r["panel"]
    assert "Download a record of the task so far" not in r["panel"]
    assert r["got"] == "csv"
    assert "window.ArtieMetering.setPartial(SZ_PARTIAL_LABEL" in SZ
    assert "const SZ_PARTIAL_LABEL = 'Download the coded documents so far (CSV)';" in SZ


# ---- §2 rows 11 and 12 ------------------------------------------------------------

def _fn(src, name):
    start = src.index(f"function {name}(")
    end = src.index("\n}\n", start) + 3
    return src[start:end]


def _rows(n_docs, marked):
    rows = [{"docId": f"DOC{i:03d}", "docName": f"doc-{i:02d}.txt", "method": "text",
             "scores": {"a": 1, "b": 0, "c": 2, "d": 0}, "lowConf": []} for i in range(1, n_docs + 1)]
    for k in range(marked):
        rows[k % n_docs]["lowConf"].append("abcd"[k // n_docs])
    return rows


CONCEPTS = [{"term": t, "concept_id": i} for i, t in enumerate("abcd", 1)]


def test_the_caption_states_the_share_names_corres_and_claims_only_what_sanzognie_does(tmp_path):
    prog = _fn(SZ, "markedCaption") + (f"\nvar OUT = [markedCaption({json.dumps(_rows(10, 6))}, {json.dumps(CONCEPTS)}),"
                                       f" markedCaption({json.dumps(_rows(10, 0))}, {json.dumps(CONCEPTS)})];")
    marked, none = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert marked == ("6 of 40 cells (15%) are marked [?]: sanzognie gave them a low-confidence score. "
                      "Take this file to CorRes, where you'll correct or accept each marked cell.")
    assert none == "None of the 40 cells is marked [?]. Take this file to CorRes."
    code = "\n".join(ln for ln in SZ.splitlines() if not ln.lstrip().startswith("//"))
    assert "highlighted in amber" not in code and "Phase 3.2" not in code
    # Not colour alone: a marked cell reads [?] in the table.
    assert "td.textContent = (val || '·') + (isLC ? ' [?]' : '');" in SZ


def test_the_partial_csv_says_partial_why_and_how_many_were_coded(tmp_path):
    stubs = ("var SAVED = null; function download(n, c) { SAVED = { name: n, content: c }; }"
             " function today() { return '2026-12-02'; } function csvCell(x) { return String(x); }"
             " var corpusDocs = []; var typologyUnmerged = null; var console = { warn: function () {} };"
             " function assignConceptIds(c) { return { items: c, idsAreSynthetic: false }; }\n"
             + SZ[SZ.index("const SZ_REASONS = {"):SZ.index("function szLine(")])
    prog = (stubs + _fn(SZ, "markedCaption") + _fn(SZ, "exportDTM")
            + f"\nexportDTM({json.dumps(_rows(2, 1))}, {json.dumps(CONCEPTS)}, 'rating', false,"
              " { partial: SZ_REASONS.not_reached, leftOut: [], notReached: ['DOC003', 'DOC004', 'DOC005'] });")
    saved = _run(prog, "JSON.stringify(SAVED)", tmp_path)
    head = [ln for ln in saved["content"].splitlines() if ln.startswith("#")]
    assert saved["name"] == "CR_Phase3_DTM_Partial_2docs_2026-12-02.csv"
    assert head[1].startswith("# PARTIAL · 2 documents coded")
    assert "# Partial: the run stopped before every document was coded, because your allowance for this month is used." in head
    assert "# Not coded: 3 documents (your allowance for this month is used)" in head
    assert "# 1 of 8 cells (12.5%) are marked [?]: sanzognie gave them a low-confidence score. " \
           "Take this file to CorRes, where you'll correct or accept each marked cell." in head


# ---- §3.3 ------------------------------------------------------------------------

def test_an_unmerged_typology_says_so_with_its_count(tmp_path):
    assert "`# Unmerged: gioianie's candidate list, before the merge step: ${terms.length} concepts.`," in GI
    sz_fns = SZ[SZ.index("function isUnmerged("):SZ.index("function parseTypologyCSV(")]
    prog = sz_fns + ("\nvar OUT = [isUnmerged('# CORRELATING RESONANCE — PHASE 1 CANDIDATE TERM LIST\\nConcept_ID,Term'),"
                     " isUnmerged(\"# Unmerged: gioianie's candidate list, before the merge step: 101 concepts.\"),"
                     " isUnmerged('Concept_ID,Term\\n3,local knowledge'), unmergedLine(101)];")
    candidate, marked, final, line = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert candidate is True and marked is True and final is False
    assert line == "You've skipped consolidation, so this typology goes forward unmerged, with 101 concepts."
    # The fact travels with the matrix, in its header, and is said on gioianie's Phase 2 page too.
    assert "...(typologyUnmerged ? [`# Unmerged typology: ${unmergedLine(typologyUnmerged)}`] : [])," in SZ
    assert "showUnmerged(text, typology.length);" in GI2


# ---- CorRes, §2 rows 1 to 8 -------------------------------------------------------

def _tfn(name):
    start = TR.index(f"  function {name}(")
    return TR[start:TR.index("\n  }\n", start) + 4]


def test_a_stop_offers_the_reviewers_report_from_the_stop_itself(tmp_path):
    stub = ("var made = []; var box = { textContent: '', hidden: true, kids: [], scrollIntoView: function () {},"
            " appendChild: function (k) { this.kids.push(k); } };"
            " var document = { createElement: function (t) { var e = { tag: t }; made.push(e); return e; },"
            " createTextNode: function (s) { return { text: s }; } };"
            " function $(s) { return s === '#tr-stop' ? box : null; } var run = { run_id: 'r1' };"
            " function downloadReviewer() { window.DL = 1; } var window = {};\n")
    prog = (stub + _tfn("stopLine") + "\nstopLine(\"CorRes couldn't continue: it needs at least 50 documents"
            " for a full analysis, and your file has 40. Details are in the reviewer's report.\", { report: true });"
            " box.kids[1].onclick(); var OUT = [box.textContent, box.hidden, box.kids[1].textContent, window.DL];")
    text, hidden, button, clicked = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert text.startswith("CorRes couldn't continue") and hidden is False
    assert button == "Download the reviewer's report" and clicked == 1
    assert "stopLine(plain + details, { report: true }); return;" in TR
    assert "\"The run couldn't continue. \"" not in TR      # the server's line names CorRes


def test_ask_for_the_checks_goes_through_the_server_and_confirms_only_what_it_sent():
    assert "mailto:" not in TR.split("function renderAskForChecks()")[1].split("\n  }\n")[0]
    assert "call('POST', `/runs/${run.run_id}/checks/request`)" in TR
    assert "const asked = () => ((run && run.check_requests) || []).some((r) => r.sent);" in TR
    assert ("Your request has been sent. We'll email the results to ${email ? esc(email) : 'the email you "
            "signed in with'}, with the records your reviewer will want.") in TR
    assert "Your request is recorded" not in TR
    # On a failed send, fail() shows the server's sentence and nothing confirms.
    ask = _tfn("askButton")
    assert "catch (e) { btn.disabled = false; fail(e); }" in ask and ask.index("sendCheckRequest") < ask.index("askedSentence")


def test_page_6_has_no_duration_no_stray_question_mark_and_says_corres():
    assert "from an hour to a day" not in TR
    assert "<h2>Firm up: the checklist</h2>" in TR_HTML and 'data-tip-id="p6.title"' not in TR_HTML
    assert "corres treats" not in TR and "CorRes treats them differently" in TR
    assert '<p class="tr-eyebrow">CorRes</p>' in TR_HTML


def test_the_settings_open_in_place_within_the_page():
    assert '<details class="tr-settings tr-small" id="values-used">' in TR
    assert "$('#values-used').onclick" not in TR
    css = (ROOT / "apps/corres/trial.css").read_text(encoding="utf-8")
    assert "max-width: min(30rem, calc(100vw - 2rem))" in css
    assert ".tr-settings { max-width: 100%; overflow-wrap: anywhere; }" in css


# ---- §2 row 9 --------------------------------------------------------------------

def test_pluralitie_shows_a_working_mark_with_the_time_while_drafting(tmp_path):
    fn = PL[PL.index("  function working(el, label) {"):PL.index("\n  }\n", PL.index("  function working(el, label) {")) + 4]
    stub = ("var T = []; function setInterval(f) { T.push(f); return 1; } function clearInterval() { T = []; }"
            " var timeEl = { textContent: '' }; var el = { innerHTML: '', style: {}, querySelector: function () { return timeEl; } };"
            " var now = 0; var Date = { now: function () { return now; } };\n")
    prog = stub + fn + ("\nvar stop = working(el, 'Reading the evidence and drafting…'); var shown = el.innerHTML;"
                        " now = 75000; T[0](); var t = timeEl.textContent; stop();"
                        " var OUT = [shown, t, el.innerHTML, el.style.display];")
    shown, t, after, display = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert 'class="pl-working-bar"' in shown and 'role="status"' in shown
    assert "Reading the evidence and drafting…" in shown
    assert t == "1 min 15 s"
    assert after == "" and display == "none"
    assert "working($('pl-defining'), 'Reading the evidence and drafting…')" in PL
    assert "working(mark, 'Drafting a reply…')" in PL


# ---- §4 --------------------------------------------------------------------------

def test_the_30_concept_message_and_the_banners_pause_sentence(tmp_path):
    s = STRINGS.read_text(encoding="utf-8")
    assert ("S22: { text: '{app}\\'s free limit is {limit} concepts; your typology has {nn}. Merge or remove "
            "concepts to come within it, or top up your allowance to code with all {nn}.' }") in s
    assert "purchase additional processing power" not in s
    assert "At 100%, new tasks don\\'t start. A task already running stops, and keeps what it has finished." in s
    assert "New requests pause when it reaches 100%" not in s
    r = _page(tmp_path, "sanzognie", then="window.ArtieMetering.handled({ code: 'free_concept_limit', "
                                          "detail: { concepts: 41, limit: 30 } });")
    t = _text(r["panel"]).replace("&#39;", "'")
    assert ("sanzognie's free limit is 30 concepts; your typology has 41. Merge or remove concepts to come "
            "within it, or top up your allowance to code with all 41.") in t


# ---- §2 row 2: every stop line names its app ----------------------------------------

def test_every_stop_line_on_the_pages_names_its_app(tmp_path):
    s = STRINGS.read_text(encoding="utf-8")
    assert "heading: 'You\\'ve reached your share of this project, so this {app} task can\\'t go on.'," in s   # S8
    assert "S21: { text: '{app} stopped because our service restarted." in s
    assert "{app}" in s[s.index("  S7: {"):s.index("  S8: {")] and "{app}" in s[s.index("  S22:"):]
    assert "`That pluralitie task didn't finish: ${window.plainError(err)}`" in PL
    assert "showError(`gioianie stopped during Phase 1: ${window.plainError(err)}`)" in GI
    assert "showError(`gioianie stopped during the saturation check: ${window.plainError(err)}`)" in GI2
    assert "showError(`sanzognie stopped while coding: ${window.plainError(err)}`)" in SZ
    for src in (PL, GI, GI2, SZ):
        assert "That didn't finish:" not in src and "Error during" not in src
    # S8 and S21 as shown, filled with the app.
    r = _page(tmp_path, "gioianie", then="window.ArtieMetering.handled({ code: 'allowance_exhausted', scope: 'member', task: null });")
    assert "so this gioianie task can't go on." in _text(r["panel"]).replace("&#39;", "'")
    r = _page(tmp_path, "pluralitie", then="window.ArtieMetering.handled({ code: 'interrupted_by_restart', task: null });")
    assert "pluralitie stopped because our service restarted" in _text(r["panel"])
