"""
CD's handoff of 7 Dec 2026 (the last strings marked PENDING CD), G1 and G5 to
G8, read from the source as the page will serve it. There is no JavaScript
runtime on the test machine, so the words and their wiring are checked as text.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_g1_corres_page_5_in_two_sentences():
    s = read("apps/corres/trial.js")
    assert "${nf}. CorRes tried ${range} groups; ${f.k} held up best." in s
    assert "${chosenLine(nf, f)}${tip('p5.chosen.k')}" in s


def test_g5_and_g6_name_the_app_where_the_poller_knows_it():
    s = read("edu_common.js")
    assert ("${app} couldn't finish this task. Please try again; if it happens again, write to info@ebono.au."
            in s)
    assert "${app} couldn't finish: the answer ran too long. You weren't charged. Try again." in s
    assert "window.friendlyTaskError(task.error, appId)" in s
    # Where the app can't be known, the built line stays.
    assert ('const CR_TASK_FAILED = "This couldn\'t finish. Please try again; if it happens again, '
            'write to info@ebono.au.";') in s


def test_a_line_naming_its_app_stands_alone():
    for p, app in (("apps/sanzognie/index.html", "sanzognie"), ("apps/gioianie/index.html", "gioianie"),
                   ("apps/gioianie/gioianie_iterate.html", "gioianie")):
        assert f"err && err.named && /^{app} /.test(err.message || '') ? err.message" in read(p), p


def test_g8_model_not_available_is_plain_and_names_the_app():
    s = read("apps/common/metering.js")
    assert "can't run this task right now: " in s
    assert "the AI model it uses isn't available. Please try again later, or write to info@ebono.au." in s
    assert "${esc(err.code)}: ${esc(err.message)}" not in s


def test_markers_answered_by_g1_and_g5_to_g7_are_gone():
    assert "C3 (PENDING CD)" not in read("apps/corres/trial.js")
    assert "PENDING CD" not in read("edu_common.js")
    for p in ("apps/gioianie/index.html", "apps/gioianie/gioianie_iterate.html", "apps/sanzognie/index.html"):
        assert "§3.1 (PENDING CD)" not in read(p), p
