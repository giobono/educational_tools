"""
The user log, page side (OD's brief to D2Dev of 9 Dec 2026, §4; SD's close of
9 Dec, D3). Read from the source as the page will serve it: there is no
JavaScript runtime on the test machine, so the wiring is checked as text.

- The three files a researcher carries (the typology CSV, phase 2's new
  concepts, the DTM CSV) are reported when the page hands them over, and when
  a page takes one in, by the SHA-256 of the exact bytes.
- Nothing is awaited: the log never delays or refuses an upload, and its
  failures are swallowed.
- The new words are in the strings file.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


PAGES = ["apps/gioianie/index.html", "apps/gioianie/gioianie_iterate.html",
         "apps/sanzognie/index.html", "apps/corres/index.html"]


def test_each_page_that_moves_a_carried_file_loads_the_log_after_sign_in():
    for p in PAGES:
        s = read(p)
        assert re.search(r'<script src="/apps/common/user_log\.js\?v=\d+"></script>', s), p
        assert s.index("/apps/common/signin.js") < s.index("/apps/common/user_log.js"), p


def test_the_typology_csv_download_is_reported_with_the_bytes_saved():
    s = read("apps/gioianie/index.html")
    assert "window.ArtieUserLog && window.ArtieUserLog.downloaded('gioianie', a.download, content);" in s


def test_phase_2_new_concepts_download_is_reported():
    s = read("apps/gioianie/gioianie_iterate.html")
    assert "const newConceptsName = `CR_Phase2_NewConcepts_${today()}.csv`;" in s
    assert "window.ArtieUserLog && window.ArtieUserLog.downloaded('gioianie', newConceptsName, newConceptsCsv);" in s


def test_the_dtm_csv_download_is_reported():
    s = read("apps/sanzognie/index.html")
    assert "window.ArtieUserLog && window.ArtieUserLog.downloaded('sanzognie', dtmName, dtmCsv);" in s


def test_every_upload_of_a_carried_file_is_reported_without_being_awaited():
    wanted = {
        "apps/gioianie/gioianie_iterate.html": ["window.ArtieUserLog && window.ArtieUserLog.uploaded('gioianie', file);"],
        "apps/sanzognie/index.html": ["window.ArtieUserLog && window.ArtieUserLog.uploaded('sanzognie', file);"],
        "apps/corres/trial.js": ["window.ArtieUserLog && window.ArtieUserLog.uploaded('corres', f);"],
    }
    for p, lines in wanted.items():
        s = read(p)
        for line in lines:
            assert line in s, (p, line)
        assert "await window.ArtieUserLog" not in s, p
    # sanzognie reports both the typology it codes against and a DTM resumed from.
    assert read("apps/sanzognie/index.html").count("ArtieUserLog.uploaded('sanzognie', file)") == 2


def test_the_log_never_throws_into_the_page_and_reports_nothing_signed_out():
    s = read("apps/common/user_log.js")
    assert "try { report('upload', app, (file && file.name) || 'file', file).catch(() => {}); } catch (_) {}" in s
    assert "try { report('download', app, name, content).catch(() => {}); } catch (_) {}" in s
    assert "if (!t) return;" in s
    assert "crypto.subtle.digest('SHA-256'" in s


def test_the_new_words_are_in_the_strings_file():
    s = read("apps/common/metering_strings.js")
    assert "S24: {" in s
    for key in ("link:", "title:", "note_label:", "note_button:", "note_saved:", "note_failed:"):
        assert key in s.split("S24: {", 1)[1].split("},", 1)[0], key
