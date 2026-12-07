"""AD's Addendum 7 of 6 Dec 2026, §5: CD's Part F words for pluralitie's page
(F2.1 on step 2; F2.4, "concepts drawn between frames")."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "apps" / "pluralitie"


def test_step_2_names_the_pairs_not_concepts_travelling_together():
    t = (ROOT / "index.html").read_text()
    assert "which pairs occur together more often than their prevalence predicts, and where the frames meet." in t
    assert "travel together" not in t


def test_the_meets_list_names_concepts_drawn_between_frames():
    js = (ROOT / "pluralitie.js").read_text()
    assert '<span class="pl-doc-id">concepts drawn between frames</span>' in js
    assert "(in ${esc(letterOf(b.in))}, drawn towards ${esc(letterOf(b.towards))})" in js
    assert '<span class="pl-doc-id">bridging candidates</span>' not in js
