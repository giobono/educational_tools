"""
The pages after AD's Addenda 1 and 2 of 3 Dec 2026 (to the brief v1.1; the OD
human half released the build).

- Addendum 1 §1: pluralitie's step 2 shows the server's selection of pairs,
  marks a pair below the run's floor, names a concept with no pair, says when
  there is none, and says in one line that the list is a selection.
- Addendum 2 A1: CorRes page 5 uses the one vocabulary; "shared" is struck.
- A2: each card is headed "Frame A (F1)".
- A3: no step promises pairs a researcher can't name.
- A4: the help marker is drawn, not typed.
- A5: the expectation's words in the glossary.
- B4: points to check first, wording in one line.
"""
from tests.test_metering_fixes_after_test import ROOT
from tests.test_pluralitie_on_artie import _page, _session, _text

PL = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
TR = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
TR_CSS = (ROOT / "apps/corres/trial.css").read_text(encoding="utf-8")
GL = (ROOT / "apps/corres/glossary.js").read_text(encoding="utf-8")


def _ev(tmp_path, **f1):
    s = _session()
    s["evidence"]["frames"][0].update(f1)
    return _text(_page(tmp_path, s, search="?session=pls_0123456789abcdef")["evidence"])


def test_add1_the_selection_its_marks_and_its_line(tmp_path):
    t = _ev(tmp_path, pairs_shown={
        "floor": 10, "no_positive_pair": ["road access"],
        "shown": [{"concepts": ["telecommunications", "evacuation"], "documents_with_both": 7, "residual": 3.159, "few": True},
                  {"concepts": ["local knowledge", "mental health"], "documents_with_both": 11, "residual": 2.276, "few": False}]})
    assert "telecommunications + evacuation residual 3.159 · together in 7 documents found together in fewer than 10 documents: too few to carry a claim; read with care." in t
    assert "local knowledge + mental health residual 2.276 · together in 11 documents" in t
    assert "road access has no pair that occurs more often than prevalence predicts." in t
    assert "A selection: the pairs found together in at least 10 documents" in t and "Every pair is in the report you download." in t


def test_add1_no_pair_at_all_is_said_plainly(tmp_path):
    t = _ev(tmp_path, pairs_shown={"floor": 10, "no_positive_pair": [], "shown": []})
    assert "No pair in this frame occurs together more often than prevalence predicts." in t


def test_a1_one_vocabulary_and_shared_struck():
    for src in (TR, GL):
        assert "Shared with another frame" not in src and "shared with another frame" not in src
        assert "Marks this frame out" not in src and "marks this frame out" not in src
    assert "Sets this frame apart${tip('p5.frame.distinguishing')}" in TR
    assert "Drawn towards another frame${tip('p5.frame.bridging')}" in TR
    assert "held between" not in GL


def test_a2_each_card_is_headed_frame_a_f1():
    assert '<h3 class="tr-frame-head">${esc(letterOf[fr.id])} (${esc(fr.id)})</h3>' in TR


def test_a3_no_step_promises_pairs_that_cant_be_named():
    lines = TR[TR.index("const STEP_LINES"):TR.index("const HIDDEN_LINE")]
    assert "Recording any specific pairs" not in lines
    assert "!HIDDEN_LINE.test(String(run.running.line))" in TR


def test_a4_the_help_marker_is_drawn_not_typed():
    assert ">?</button>" not in TR
    assert '.tr-tip::before { content: "?"; }' in TR_CSS


def test_a5_the_expectation_in_the_glossary():
    assert "against what each concept's frequency alone predicts" in GL and "own habits" not in GL


def test_b4_points_first_and_wording_in_one_line():
    box = PL[PL.index("  function checkBox(fid) {"):PL.index("  const memberDocs")]
    assert "pointsOf(fid), words = wordingOf(fid)" in box
    assert box.index("${items ?") < box.index("${wordLine ?")
    assert "to check" in box and "on wording" in box
