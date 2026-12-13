"""
"My log" for one piece of work (OD's brief to D2Dev of 10 Dec 2026, ArtieOS
v0.5 step 5, §1.6 and §4). When the page's address carries `?work=<run id>`,
the link asks the server for that piece of work's records only, and names the
file for it; otherwise it asks for the whole log, as before. No new words: how
a person chooses a piece of work waits for the redesign of the log.

Checked as text, as the other user-log tests are.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "apps/common/user_log.js").read_text(encoding="utf-8")


def test_the_link_reads_the_piece_of_work_from_the_address_and_checks_its_form():
    assert "const work = new URLSearchParams(window.location.search).get('work');" in JS
    assert "/^[a-z0-9_]{1,128}$/.test(work)" in JS


def test_the_request_and_the_file_name_carry_it_only_when_there_is_one():
    assert "`${apiBase()}/v1/records/log${work ? `?work=${encodeURIComponent(work)}` : ''}`" in JS
    assert "a.download = `my_artie_log_${new Date().toISOString().slice(0, 10)}${work ? `_${work}` : ''}.txt`;" in JS


def test_the_corres_page_loads_the_new_file():
    s = (ROOT / "apps/corres/index.html").read_text(encoding="utf-8")
    assert re.search(r'user_log\.js\?v=202612131400"', s)  # changed again 13 Dec (notes carry their work)
