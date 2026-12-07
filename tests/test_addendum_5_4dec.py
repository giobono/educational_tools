"""
AD's Addendum 5 of 4 Dec 2026, §1 (the OD human half released the build):
CorRes's offer by mail on pages 5 and 6 quotes the run's name, which a
researcher can select and copy whole as plain text, and info@ebono.au opens an
email headed "CorRes checks: {run name}". CD's A9 words, with the name inserted.
"""
import re

from tests.test_metering_fixes_after_test import ROOT, _run

TR = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
CSS = (ROOT / "apps/corres/trial.css").read_text(encoding="utf-8")
HTML = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")


def _helpers():
    return "\n".join(re.search(rf"  function {n}\(\) {{.*?\n  }}\n|  function {n}\(\) {{.*?}}\n", TR, re.S).group(0)
                     for n in ("runName", "checksMail"))


def test_both_offers_quote_the_run_and_link_the_address():
    p5 = "If you'd like them, write to ${checksMail()}, quoting this run: ${runName()}, and we'll run them and email you the results."
    p6 = ("Write to ${checksMail()}, quoting this run: ${runName()}, and we'll run them for you and email you the "
          "results, with the records your reviewer will want.")
    assert p5 in TR and p6 in TR
    assert "with the name of this run" not in TR


def test_the_link_heads_the_email_with_the_run_and_the_name_is_plain_text(tmp_path):
    prog = ("var run = {run_id: 'my_corpus_20261204_024712_6b2b'};"
            "function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'); }\n" + _helpers())
    out = _run(prog, "JSON.stringify({mail: checksMail(), name: runName()})", tmp_path)
    assert out["mail"] == ('<a href="mailto:info@ebono.au?subject=CorRes%20checks%3A%20my_corpus_20261204_024712_6b2b">'
                           'info@ebono.au</a>')
    assert out["name"] == '<b class="tr-runname">my_corpus_20261204_024712_6b2b</b>'
    assert re.search(r"\.tr-runname \{[^}]*user-select: all", CSS)


def test_the_changed_files_carry_new_versions():
    # No older than Addendum 5's versions (a later change moves them on: CD's handoff of 7 Dec moved trial.js).
    import re
    for name in ("trial.js", "trial.css"):
        assert int(re.search(name.replace(".", r"\.") + r"\?v=(\d{12})", HTML).group(1)) >= 202612041330, name
