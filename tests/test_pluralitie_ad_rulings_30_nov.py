"""
pluralitie's page on AD's rulings of 30 Nov 2026 (OD's brief to D2Dev of 30
Nov 2026, the suite's final fixes, §1.4 and §1.7; AD's rulings note of 30 Nov
§3.1 and §3.2; CD's handoff of 30 Nov §1).

- "Carried by" is gone: the count is "documents with at least one member
  concept", in AD's words.
- Lift is gone, and P15, which spoke in lift, is left out and marked
  PENDING AD/CD for wording in residual terms.
- P9 is built as AD changed it, which CD accepted.

Written first and run against the tree as it stood, where each failed.
"""

from tests.test_pluralitie_on_artie import JS, PAGE, _page, _session, _text


def _new_session():
    s = _session()
    f1 = s["evidence"]["frames"][0]
    for old in ("documents_carrying", "documents_carrying_only_this_frame"):
        f1.pop(old)
    f1.update(documents_with_a_member_concept=1200, documents_with_no_member_concept_of_another_frame=400,
              strongest_pairs=[{"concepts": ["Economic", "Capacity <b>"], "documents_with_both": 120,
                                "residual": 3.1}],
              meets_other_frames=[{"frame": "Frame B", "documents_with_members_of_both": 300,
                                   "share_of_this_frames_documents": 0.25}])
    return s


def test_the_count_is_said_in_ads_words_and_never_carried_by(tmp_path):
    r = _page(tmp_path, _new_session(), search="?session=pls_0123456789abcdef")
    t = _text(r["evidence"])
    assert "1200 documents with at least one member concept, 36% of the corpus" in t
    assert "400 of them have no member concept of another frame" in t
    assert "300 documents have member concepts of both" in t
    assert "carried by" not in (t + _text(r["recap"])).lower()
    assert "1200 documents with at least one member concept" in _text(r["recap"])


def test_no_lift_is_shown_and_p15_waits_for_ad_and_cd(tmp_path):
    r = _page(tmp_path, _new_session(), search="?session=pls_0123456789abcdef")
    t = _text(r["evidence"])
    assert "together in 120 documents" in t and "times more often" not in t and "independent" not in t
    assert "PENDING AD/CD (P15)" in JS.read_text(encoding="utf-8")


def test_p9_is_built_as_ad_changed_it():
    page = PAGE.read_text(encoding="utf-8")
    assert ("The frames stay provisional until the reviewer's checks have been run in CorRes.") in page
    assert "until you run the reviewer's checks" not in page and "PENDING CD (P9)" not in page


def test_the_evidence_lede_does_not_say_carry():
    page = PAGE.read_text(encoding="utf-8")
    assert "how many documents have at least one of its member concepts" in page
    assert "how many documents carry it" not in page
