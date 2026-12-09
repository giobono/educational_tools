"""
ArtieOS v0.5 part 2, the page side (OD's brief to D2Dev of 9 Dec 2026, §2.3,
§2.5, §2.7 and §2.8). Read from the source as the page will serve it: there is
no JavaScript runtime on the test machine, so the wiring is checked as text.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(p):
    return (ROOT / p).read_text(encoding="utf-8")


LOG = "apps/common/user_log.js"


# --- 2.8 The header lines of a carried file go into the log -------------------

def test_the_log_sends_the_hash_lines_at_the_head_of_a_csv_word_for_word():
    s = read(LOG)
    assert "function headerLines(text)" in s
    assert "if (!line.startsWith('#')) break;" in s
    # A download sends the lines it wrote; an upload, the lines of the file as it came back.
    assert "payload.header_lines = headerLines(typeof data === 'string' ? data : await headOf(data));" in s
    assert "/\\.csv$/i.test(name)" in s


# --- 2.3 The corpus's fingerprint ----------------------------------------------

def test_the_log_reports_a_corpus_as_one_set_of_fingerprints_and_names():
    s = read(LOG)
    assert "function uploadedSet(app, files)" in s
    assert "files: await Promise.all(list.map(async f => ({ name: f.name, sha256: await sha256(f) })))" in s
    assert "uploadedSet" in s.split("window.ArtieUserLog = {", 1)[1]


def test_each_page_that_takes_a_corpus_reports_it_as_the_run_starts_without_waiting():
    wanted = {
        "apps/gioianie/index.html": "window.ArtieUserLog && window.ArtieUserLog.uploadedSet('gioianie', activeDocs.map(d => d.file));",
        "apps/gioianie/gioianie_iterate.html": "if (!opts.only) window.ArtieUserLog && window.ArtieUserLog.uploadedSet('gioianie', activeDocs.map(d => d.file));",
        "apps/sanzognie/index.html": "window.ArtieUserLog && window.ArtieUserLog.uploadedSet('sanzognie', corpusDocs.map(d => d.file));",
    }
    for p, line in wanted.items():
        s = read(p)
        assert line in s, p
        assert "await window.ArtieUserLog" not in s, p


def test_the_gioianie_pages_keep_each_chosen_file_so_its_own_bytes_are_fingerprinted():
    assert "slots[idx] = { name: file.name, text: text.substring(0, 8000), file };" in read("apps/gioianie/index.html")
    assert "docSlots[idx] = { name: file.name, text: sanitiseText(text.substring(0, 8000)), file };" in read("apps/gioianie/gioianie_iterate.html")


# --- 2.5 The server computes the fingerprint where it sees the bytes ---------------

def test_corres_no_longer_reports_the_dtm_upload_the_server_does():
    assert "ArtieUserLog.uploaded('corres'" not in read("apps/corres/trial.js")


# --- 2.7 A failed log write leaves a trace: the page says so ----------------------

def test_a_note_the_server_did_not_record_is_not_shown_as_added():
    s = read(LOG)
    assert "return res.ok && (await res.json()).recorded === true;" in s
