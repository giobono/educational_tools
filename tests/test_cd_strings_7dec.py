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


# ---- CD's handoff of 7 Dec, 09:33, §1: Part F of 4 Dec, built --------------------------------------

def test_f1_1_the_open_marks_give_the_share():
    s = read("apps/corres/trial.js")
    assert "`${lc.count} of ${lc.total.toLocaleString('en-AU')} cells (${Math.round(lc.count / lc.total * 100)}%)`" in s


def test_f3_1_the_button_is_extract_all_again():
    s = read("apps/gioianie/index.html")
    assert '<button class="export-btn" id="run-fresh-btn">Extract all again</button>' in s
    assert "btn.textContent = 'Extract all again';" in s and "' to extract every document again; that is charged.'" in s
    assert "Run fresh to extract" not in s


def test_f3_2_and_f3_3_end_with_try_it_again():
    for p, verb in (("apps/gioianie/index.html", "read"), ("apps/gioianie/gioianie_iterate.html", "check")):
        s = read(p)
        assert (f"gioianie couldn't {verb} {{file}}: the answer was too long to finish. You weren't charged for it. "
                "Try it again.") in s, p
        assert f"gioianie couldn't {verb} {{file}}: its answer couldn't be read. Try it again." in s, p
        assert f"gioianie couldn't {verb} {{file}}: the service didn't answer. Try it again." in s, p


def test_f4_2_matrix_complete():
    s = read("apps/sanzognie/index.html")
    assert "`Matrix complete: <em>${coded} documents coded</em>, ${concepts.length} concepts`" in s
    assert "`Partial matrix: <em>${coded} documents coded</em> before the stop" in s
    assert "DTM complete" not in s


def test_f5_2_the_rate_limit_names_its_app():
    s = read("edu_common.js")
    assert ("couldn't carry on: you've reached the most requests one person can make in a short time. `\n"
            "    + 'Wait a few minutes and try again. Nothing extra was charged.'") in s
    assert "Too many requests right now" not in s
    assert "_crFriendly(code, _crAppOf(res.url))" in s


def test_no_pending_cd_marker_is_left():
    for p in ROOT.rglob("*"):
        if p.suffix in (".js", ".html", ".php", ".py") and "tests" not in p.parts and p.is_file():
            assert "PENDING CD" not in p.read_text(encoding="utf-8", errors="replace"), p
