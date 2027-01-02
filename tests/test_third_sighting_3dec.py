"""
The pages after AD's third sighting (AD's brief to D2Dev of 3 Dec 2026; the OD
human half released the build).

- §2 row 5: the allowance banner names its app, and says a running task stops
  keeping what it finished only where an app charges as it goes (sanzognie,
  gioianie); pluralitie, whose task's cost is held before it starts, says only
  that new tasks don't start.
- §2 row 6: pluralitie's first step offers Back to CorRes, landing on page 6.
- §2 row 7: gioianie's 30-concept notice describes the next step without
  speaking for sanzognie.
- §2 row 8: pluralitie's headings carry both names once, "Frame A (F1):
  {name}", and its lines name other frames by letter.
- §4: the check's flags are shown beside each draft, with AD's sentence.
"""
import json

import pytest

from tests.test_metering_fixes_after_test import METERING, ROOT, STUB, _run
from tests.test_paid_tier_b3_screens import FETCH, READ, STRINGS, _project, _text

PL = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
PL_HTML = (ROOT / "apps/pluralitie/index.html").read_text(encoding="utf-8")


def _page(tmp_path, app, project, then=""):
    acct = {"person": {"email": "r@example.test"}, "projects": [project], "topups": {"enabled": False}}
    prog = (STUB % {"token": json.dumps("t"), "account": json.dumps(acct)}
            + FETCH % {"status": json.dumps({"credited": False})}
            + "\nwindow.location.search = '';\n"
            + STRINGS.read_text(encoding="utf-8") + METERING.read_text(encoding="utf-8")
            + f"\nwindow.ArtieMetering.init({{ appId: '{app}' }}).then(function () {{" + then + "});\n")
    return _run(prog, READ, tmp_path)


RUNNING = "A task already running stops, and keeps what it has finished."


@pytest.mark.parametrize("app, running", [("sanzognie", True), ("gioianie", True), ("pluralitie", False)])
def test_the_banner_names_its_app_and_says_only_what_is_true_there(tmp_path, app, running):
    r = _page(tmp_path, app, _project(product="artie", used_pct=98.0, warning=98))
    t = _text(r["banner"]).replace("&#39;", "'")
    assert t.startswith(f"{app}: ")
    assert "At 100%, new tasks don't start." in t
    assert (RUNNING in t) is running


def test_gioianies_notice_does_not_speak_for_sanzognie(tmp_path):
    r = _page(tmp_path, "gioianie", _project(product="artie", free_concept_limit=30),
              then="window.ArtieMetering.conceptNotice(41);")
    t = _text(r["panel"]).replace("&#39;", "'")
    assert "Your typology has 41 concepts. Coding is free for up to 30; above that, you'll need to top up." in t
    assert "sanzognie" not in t and "free limit" not in t


def test_pluralitie_offers_back_to_corres_in_its_first_step():
    recap = PL[PL.index("  function recap() {"):PL.index("  function chips(")]
    assert '<a href="${esc(backHref())}">← Back to CorRes</a>' in recap
    assert "`/apps/corres/?run=${encodeURIComponent(src.run_id)}&step=p6`" in PL
    assert "$('pl-back-link').href = backHref();" in PL


def _pl_fns():
    return PL[PL.index("  function letters() {"):PL.index("  const memberDocs")]


SESSION = {
    "evidence": {"frames": [{"id": "F2", "name": "Frame B"}, {"id": "F1", "name": "Frame A"}]},
    "flags": {"F1": [{"rule": "counts", "rule_plain": "A count that isn't one of CorRes's figures",
                      "field": "discussion", "why": "“up to 13 of 13”: at most 9 of 13.",
                      "quote": "Typical documents carry up to 13 of 13 <b>"}], "F2": []},
}


def test_headings_carry_both_names_and_lines_use_the_letter(tmp_path):
    prog = ("var esc = s => String(s == null ? '' : s).replace(/[&<>\"']/g, c => ({ '&': '&amp;', '<': '&lt;', "
            "'>': '&gt;', '\"': '&quot;', \"'\": '&#39;' }[c]));\n"
            f"var session = {json.dumps(SESSION)};\n" + _pl_fns()
            + "\nvar OUT = [heading(session.evidence.frames[1], 'Immediate impacts'), "
              "heading(session.evidence.frames[0], 'Frame B'), letterOf('Frame A'), checkBox('F1'), checkBox('F2')];")
    h1, h2, letter, flagged, clean = _run(prog, "JSON.stringify(OUT)", tmp_path)
    assert h1 == "Frame A (F1): Immediate impacts"
    assert h2 == "Frame B (F2)"
    assert letter == "Frame A"
    # Since AD's Addendum 2 (B4): points to check, counted apart from wording notes.
    assert "1 point to check, and 0 notes on wording." in flagged and "pl-check-flagged" in flagged
    assert "in the discussion" in flagged and "&lt;b&gt;" in flagged      # quoted, escaped, not rewritten
    assert "Nothing has been corrected" in flagged
    assert "0 points to check, and 0 notes on wording." in clean


def test_the_check_is_shown_beside_each_draft_with_ads_sentence():
    assert "${Object.keys(draft).length ? checkBox(f.id) : ''}" in PL
    assert "$('pl-checked').textContent = session.checked_line || '';" in PL
    assert 'id="pl-checked"' in PL_HTML
    for old in ('<span class="pl-frame-num">${esc(f.id)}</span>',):
        assert old not in PL


def test_pluralities_front_says_where_frames_meet_not_pull_against():
    assert "pull against" not in PL_HTML and "where frames meet" in PL_HTML


def test_every_changed_script_has_a_new_version():
    for page in ("apps/pluralitie/index.html", "apps/sanzognie/index.html", "apps/gioianie/index.html",
                 "apps/corres/index.html"):
        html = (ROOT / page).read_text(encoding="utf-8")
        # 3 Dec or later: a later brief bumps these again (202612031400, v1.1).
        # Bumped again by later briefs (Addendum 3 of 4 Dec: 202612041200); never the 2 Dec version.
        assert "metering.js?v=202612021900" not in html and "metering_strings.js?v=202612021900" not in html, page
        # A version from December on (14 Dec: changed again, for item 7's download).
        assert "metering.js?v=202612" in html and "metering_strings.js?v=202612" in html, page
    # Bumped again by later briefs the same day (202612031400, 202612032100).
    # A version from December on (13 Dec: the script changed again, for the log line).
    assert ("pluralitie.js?v=202612" in PL_HTML or "pluralitie.js?v=2027" in PL_HTML) and "pluralitie.css?v=2026120" in PL_HTML
    assert "pluralitie.js?v=202612031100" not in PL_HTML
