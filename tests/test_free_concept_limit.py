"""
Free accounts: a typology of more than 30 concepts (OD's brief to D2Dev of
1 Dec 2026, §2; Geoff, 1 Dec 06:00).

- sanzognie's start is refused by the API (402 `free_concept_limit`); the
  shared metering script shows Geoff's message in place of an error.
- gioianie shows the same message at the end of Phase 1 when the typology is
  over the project's `free_concept_limit` (from /v1/account; null when the
  project holds bought use).
- The words are Geoff's, marked PENDING CD; the limit is the server's.

Written first and run against the tree as it stood, where each failed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STRINGS = (ROOT / "apps/common/metering_strings.js").read_text(encoding="utf-8")
METERING = (ROOT / "apps/common/metering.js").read_text(encoding="utf-8")
GIOIANIE = (ROOT / "apps/gioianie/index.html").read_text(encoding="utf-8")

GEOFF = ("Your typology tests {nn} concepts. This is likely to exceed the limit of a free account. "
         "We recommend that you reduce the number of concepts, or purchase additional processing power "
         "to complete your analysis. If you have a large number of documents to analyse, you may need "
         "to top up as you go.")


def test_ads_draft_replaces_geoffs_words_and_is_marked_pending_cd():
    # AD's brief to D2Dev of 2 Dec 2026, §4: AD's draft replaces Geoff's
    # wording of 1 Dec ("tests … likely to exceed … processing power").
    i = STRINGS.index("S22")
    assert GEOFF.replace("'", "\\'") not in STRINGS
    assert "{app}\\'s free limit is {limit} concepts; your typology has {nn}." in STRINGS[i:i + 1200]
    assert "CD accepted 7 Dec" in STRINGS[i - 400:i + 1200]


def test_the_refusal_is_shown_by_the_metering_script():
    assert "case 'free_concept_limit'" in METERING
    block = METERING[METERING.index("function conceptLimit"):][:1500]
    assert "S22.text" in block and "nn:" in block


def test_the_limit_comes_from_the_account_not_the_page():
    block = METERING[METERING.index("function conceptNotice"):][:800]
    assert "free_concept_limit" in block
    assert "30" not in block


def test_gioianie_shows_it_after_phase_1():
    i = GIOIANIE.index("showResults(allTerms,")
    assert "ArtieMetering.conceptNotice(allTerms.length)" in GIOIANIE[i:i + 900]


def test_the_scripts_still_parse():
    import subprocess
    for f in ("apps/common/metering.js", "apps/common/metering_strings.js"):
        src = (ROOT / f).read_text(encoding="utf-8")
        js = "new Function(" + repr(src).replace("\\n", "\\n") + "); 'ok'"
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", js], capture_output=True, text=True)
        assert r.stdout.strip() == "ok", (f, r.stderr[:300])
