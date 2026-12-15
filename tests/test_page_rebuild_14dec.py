"""
The page rebuild (OD's brief to D2Dev of 14 Dec 2026, on AD's handoff of the
same day), page side.

§1 "Descriptive" and "confirmatory" are not printed for a frame; each says
   what can be said of it; the next step once, where the researcher said yes.
§2 Page 7 holds four buttons together; "For your reviewer" and "My log" are
   gone as buttons; no page shows the same button twice.
§3 The deletion confirmation carries the retention statement.
§4 The box on each page is feedback to the developers, set apart, sent to the
   feedback log, never kept with the run.
§6 Page 6 is out of the flow; its offer of the checks is on page 5.

Every new string is marked as a placeholder until CD rules it.

Run from the work tree: `python -m pytest -q tests`. Plain stdlib.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def p7():
    html = text("apps/corres/index.html")
    start = html.index('id="p7"')
    return html[start:html.index("</section>", start)]


# §1 -------------------------------------------------------------------------------

def test_no_frame_is_called_descriptive_or_confirmatory_on_the_page():
    js = text("apps/corres/trial.js")
    render = js[js.index("function renderFrames()"):js.index("$$('input.tr-name')")]
    printed = re.sub(r"tip\('[^']*'\)|=== 'descriptive'|!== 'descriptive'", "", render)
    assert "<b>descriptive</b>" not in printed and "confirmatory" not in printed
    assert "This frame describes your documents. It has not yet been tested against a question you set." in js
    assert '<div class="k">What you can say</div>' in render


def test_the_next_step_appears_once_only_where_the_researcher_said_yes():
    js = text("apps/corres/trial.js")
    assert "if (run && run.framing && run.framing.publish)" in js
    assert "You said you want to firm these up for publication." in js
    assert "Here is what your reviewer will want to know." in js


def test_the_meanings_are_in_the_hover():
    g = text("apps/corres/glossary.js")
    entry = g[g.index('"p5.can_say"'):g.index('"p5.tier.descriptive"')]
    assert "descriptive" in entry and "Confirmatory" in entry


# §2 -------------------------------------------------------------------------------

def test_page_7_holds_the_four_buttons_together():
    page = p7()
    for control in ('id="p7-whole"', 'id="p7-article"', 'id="p7-everything"', 'id="p7-delete"'):
        assert control in page
    shown = re.sub(r"<!--.*?-->", "", page, flags=re.S)          # what a person sees, not the comments
    assert 'id="p7-reviewer"' not in shown.replace('id="p7-reviewer-folder"', "")
    assert "For your reviewer" not in shown
    assert "To share with a reviewer, export the" in page and 'id="p7-reviewer-folder"' in page
    assert "Download everything of yours before you delete it. Deleting cannot be undone." in page
    assert "PLACEHOLDER WORDING, pending CD" in page


def test_the_warning_names_the_reviewer_folder_as_the_archive_holds_it():
    js = text("apps/corres/trial.js")
    assert "rf.textContent = `corres_${run.run_id}_for_your_reviewer`" in js     # the run id once (OD, 15 Dec)
    assert "corres_${run.corpus_id}_${run.run_id}" not in js


def test_my_log_has_left_the_foot_line_and_add_a_line_stays():
    js = text("apps/common/user_log.js")
    mount = js[js.index("async function mount()"):]
    assert "artie-user-log-get" not in mount
    assert 'id="artie-user-log-note"' in mount


def test_no_page_shows_the_same_button_twice():
    corres = text("apps/corres/index.html")
    assert "accountActsOnPage: true" in corres                       # page 7 has them
    home = text("index.html")
    assert "accountActsOnPage" not in home                            # the bar keeps them
    bar = text("apps/common/metering.js")
    bar = bar[bar.index("function renderBar"):bar.index("function renderAccount")]
    assert "state.actsOnPage ? ''" in bar


# §3 -------------------------------------------------------------------------------

def test_the_confirmation_carries_the_retention_statement():
    s = text("apps/common/metering_strings.js")
    s26 = s[s.index("// S26"):s.index("UNFILLED: {")]
    assert "Deleting your data protects your privacy." in s26
    assert "neither Ebono nor any language model we use can reach it through our tools" in s26


# §4 -------------------------------------------------------------------------------

def test_the_box_is_feedback_set_apart_and_not_kept_with_the_run():
    js = text("apps/corres/trial.js")
    notes = js[js.index("function renderNotes()"):js.index("async function sendFeedback")]
    assert "/runs/${run.run_id}/notes" not in notes
    assert "box.classList.add('tr-feedback')" in notes and "Feedback to the people building ArtieEd" in notes
    assert "`${base}/v1/account/feedback`" in js
    assert ".tr-feedback" in text("apps/corres/trial.css")


# §6 -------------------------------------------------------------------------------

def test_page_6_is_out_of_the_flow_and_its_offer_is_on_page_5():
    js = text("apps/corres/trial.js")
    assert "const SKIPPED = new Set(['p6']);" in js and "p5: 'p7'" in js
    ask = js[js.index("async function renderAskP5()"):js.index("function sideStep()")]
    assert "if (byMail())" in ask and "The checks test your frames against chance" in ask
