"""
Item 3, the record format, page side (OD's brief to D2Dev of 13 Dec 2026, the
seven items of SD-R31, §3):

- outcome 4: a note carries its piece of work when the page has one. CorRes
  names its run, pluralitie the run its session was opened on, and the note
  posts `work` only then;
- outcome 5: pluralitie's page offers the log line, as the other pages do.

Run from the work tree: `python -m pytest -q tests`. Plain stdlib.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])
LOG = (ROOT / "apps/common/user_log.js").read_text(encoding="utf-8")


def test_a_note_posts_its_work_only_when_the_page_has_one():
    assert "body: JSON.stringify(work ? { text, work } : { text })," in LOG
    assert "/^[a-z0-9_]{1,128}$/.test(w)" in LOG


def test_corres_and_pluralitie_name_their_piece_of_work():
    corres = (ROOT / "apps/corres/trial.js").read_text(encoding="utf-8")
    plur = (ROOT / "apps/pluralitie/pluralitie.js").read_text(encoding="utf-8")
    assert "window.ArtieUserLog.workOf = () => (run && run.run_id) || null;" in corres
    assert "window.ArtieUserLog.workOf = () => (session && session.source && session.source.run_id) || null;" in plur


def test_pluralitie_loads_the_log_before_its_own_script():
    html = (ROOT / "apps/pluralitie/index.html").read_text(encoding="utf-8")
    log = html.index('/apps/common/user_log.js?v=202612131400"')
    assert log < html.index("pluralitie.js?v=202612131400")
    assert log > html.index("/apps/common/signin.js")


def test_every_page_loads_the_same_log():
    pages = ["apps/corres/index.html", "apps/pluralitie/index.html", "apps/gioianie/index.html",
             "apps/gioianie/gioianie_iterate.html", "apps/sanzognie/index.html"]
    for p in pages:
        found = re.findall(r"user_log\.js\?v=(\d+)", (ROOT / p).read_text(encoding="utf-8"))
        assert found == ["202612131400"], p
