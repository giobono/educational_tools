"""
The merge build, step 1, the educational_tools half (D2Dev's brief to D1Dev of
31 Dec 2026, carrying OD's brief to D2Dev of that day, v1.1, §1A item 3 and
§1B). One group of tests for each of the brief's six items:

  1  roles: `block` beside the present roles, never proposed by the page;
  2  blocks: once the run is declared, the block column, the counts and the
     blocks of unusual size (`declaration.blocks`);
  3  hypotheses (optional), sent as `answers.hypotheses`, with the line
     *Only hypotheses stated here can be reported as confirmatory.*;
  4  data standing: three kinds, the licence and the contact for licensed
     data, no default, never a block on the run;
  5  pluralitie: where `source.model_use.allowed` is false, neither model act
     is offered and the message stands in their place; the 403 too;
  6  the refusal (422 `unanswered`): each sentence beside its question.

These read the code, not a page: this machine (Windows) has no JavaScript
engine, so the parse tests skip here and run on the Mac.
"""
import json
import re
import shutil
import subprocess

import pytest

from tests.test_merge_build_step_0 import ROOT, code_only, text


def trial():
    return code_only(text("apps/corres/trial.js"))


# ── 1 roles: block ─────────────────────────────────────────────────────────

def test_block_is_a_role_beside_the_present_ones():
    js = trial()
    assert "['concept', 'covariate', 'label', 'id', 'block', 'exclude']" in js
    assert "block: ROLE_BLOCK" in js


def test_the_page_proposes_no_block_column():
    # A column is selected as block only if the check's own roles say so; the
    # page adds no guess of its own.
    js = trial()
    assert "roles[col] === r ? 'selected'" in js
    assert not re.search(r"[^=!]=\s*'block'", js), "the page sets a block role itself"


def test_more_than_one_block_column_is_said_before_the_run():
    js = trial()
    assert "x.value === 'block'" in js
    assert "columns are marked as the submission column. Choose one." in js


# ── 2 blocks shown once declared ───────────────────────────────────────────

def test_the_blocks_are_shown_from_the_declaration():
    js = trial()
    m = re.search(r"function renderBlocks\(\) \{(.*?)\n  \}", js, re.S)
    assert m, "renderBlocks is missing"
    body = m.group(1)
    for key in ("run.declaration.blocks", "b.column", "b.blocks", "b.rows", "b.largest", "b.single_row_blocks"):
        assert key in body, key
    assert "renderBlocks();" in js
    assert 'id="p4-blocks"' in text("apps/corres/index.html")


# ── 3 hypotheses ───────────────────────────────────────────────────────────

def test_hypotheses_are_sent_one_per_line():
    js = trial()
    assert "answers.hypotheses = ($('#p3-hyp').value || '').split('\\n')" in js
    assert 'id="p3-hypotheses"' in text("apps/corres/index.html")


def test_the_page_says_only_these_are_confirmatory():
    assert "'Only hypotheses stated here can be reported as confirmatory.'" in trial()


# ── 4 data standing ────────────────────────────────────────────────────────

def test_the_three_kinds_and_the_licensed_questions():
    js = trial()
    for value in ("'own'", "'another_academic'", "'licensed'", "'not_contacted'", "'contacted'", "'agreed'"):
        assert value in js, value
    assert "licence:" in js and "rights_holder_contact:" in js
    assert "answers.data_standing = standing" in js
    assert 'id="p3-standing"' in text("apps/corres/index.html")


def test_the_standing_has_no_default():
    js = trial()
    m = re.search(r"function renderBeforeTheRun\(\) \{(.*?)\n  \}", js, re.S)
    assert m and "checked" not in m.group(1)


def test_blanks_and_scale_are_not_answered_for_the_researcher():
    js = trial()
    assert "const NO_DEFAULT = ['blanks', 'scale'];" in js
    assert "i === 0 && !NO_DEFAULT.includes(q.id) ? 'checked'" in js


def test_the_standing_never_blocks_the_button():
    # The page sends whatever is answered; only the server refuses.
    js = trial()
    assert not re.search(r"p3-go'\)\.disabled\s*=\s*!", js)


def test_the_words_are_ads():
    # AD's note of 31 Dec 2026 (#156): row 27, and "submission" on screen.
    js = trial()
    for words in ("'Your own'", "'Another academic’s'", "'Licensed from a rights holder'", "'Agreed in writing'",
                  "the submission column"):
        assert words in js, words
    words = js[js.index("const NO_DEFAULT"):js.index("function renderBeforeTheRun")]
    said = re.findall(r"'([^'\n]*)'|`([^`\n]*)`", words)
    assert said and not [w for pair in said for w in pair if re.search(r"\bblocks?\b", w)]


# ── 5 pluralitie ───────────────────────────────────────────────────────────

def pl():
    return code_only(text("apps/pluralitie/pluralitie.js"))


def test_pluralitie_withholds_both_model_acts():
    js = pl()
    assert "session.source && session.source.model_use" in js
    assert "$('pl-define-btn').style.display = withheld() ? 'none' : ''" in js
    assert "withheld() ? withheldLine() : `<div class=\"pl-say\">" in js
    assert "if (busy || withheld()) return;" in js
    assert "if (!message || busy || withheld()) return;" in js


def test_pluralitie_shows_the_servers_message():
    js = pl()
    assert "modelUse().message" in js
    assert 'id="pl-model-withheld"' in text("apps/pluralitie/index.html")


def test_pluralitie_handles_the_403():
    js = pl()
    assert "err.code === 'model_not_available_for_dataset'" in js
    assert "model_use: { allowed: false, message: err.message }" in js


# ── 6 the refusal ──────────────────────────────────────────────────────────

def test_each_unanswered_sentence_goes_beside_its_question():
    js = trial()
    assert "e.code === 'unanswered' && e.detail && Array.isArray(e.detail.unanswered)" in js
    assert "showRefused(e.detail.unanswered, answers)" in js
    # a slot beside each question the server can refuse
    assert 'data-refused-for="${esc(q.id)}"' in js
    assert 'data-refused-for="data_standing"' in js


def test_no_sentence_is_lost_when_the_lists_differ():
    assert "stopLine(sentences.join(' '))" in trial()


# ── the scripts parse, and the CDN gets a new version ──────────────────────

def _engine():
    if shutil.which("node"):
        return ["node", "-e"], "console.log({})"
    if shutil.which("osascript"):
        return ["osascript", "-l", "JavaScript", "-e"], "{}"
    pytest.skip("no JavaScript engine on this machine")


@pytest.mark.parametrize("rel", ("apps/corres/trial.js", "apps/pluralitie/pluralitie.js"))
def test_the_scripts_parse(rel):
    cmd, wrap = _engine()
    js = wrap.format("(new Function(" + json.dumps(text(rel)) + "), 'ok')")
    r = subprocess.run(cmd + [js], capture_output=True, text=True)
    assert r.stdout.strip() == "ok", (rel, r.stderr[:300])


@pytest.mark.parametrize("page,names", (
    ("apps/corres/index.html", ("trial.js", "trial.css")),
    ("apps/pluralitie/index.html", ("pluralitie.js",)),
))
def test_changed_files_load_at_a_new_version(page, names):
    src = text(page)
    for name in names:
        m = re.search(re.escape(name) + r"\?v=(\d{12})", src)
        assert m and m.group(1) >= "202612311905", (page, name)
