"""
The app gate serves only pages (OD's brief to D2Dev of 29 Nov 2026 §1,
`briefs/d2dev/2026-11-29_brief_od_d2dev_app_gate_and_suite_metering_v1_0.md`).

Found on 28 Nov (D2Dev's correction return §4): `app_gate.php` took `page`
from the address and served the matching file in the app's folder as HTML, so
`?page=config.php` answered with that script's source. The outcome asked for:
only a plain `.html` file name inside the app's own folder is served; a name
with a slash, `..` or any other extension answers 404; every page the apps use
today still opens.

The gate itself is run, under PHP's own command line, in a copy of the tree
that has no `config/` beside it (so every app is switched on, as the gate's
own default has it). Written first and run against the gate as it stood,
where the refusals failed.
"""

import shutil
import subprocess
from urllib.parse import parse_qsl

import pytest

from tests.test_metering_fixes_after_test import ROOT

APPS = ["gioianie", "sanzognie", "corres", "corres_v2", "pluralitie"]
PHP = shutil.which("php")

RUNNER = r"""<?php
parse_str($argv[1], $_GET);
register_shutdown_function(function () {
    $body = ob_get_clean();
    echo json_encode(['status' => http_response_code() ?: 200, 'bytes' => strlen($body),
                      'sha' => sha1($body), 'head' => substr($body, 0, 60)]);
});
ob_start();
require __DIR__ . '/app_gate.php';
"""


@pytest.fixture(scope="module")
def gate(tmp_path_factory):
    if not PHP:
        pytest.skip("no PHP on this machine")
    web = tmp_path_factory.mktemp("site") / "public_html"
    web.mkdir()
    shutil.copy(ROOT / "app_gate.php", web / "app_gate.php")
    (web / "apps").symlink_to(ROOT / "apps")
    (web / "run.php").write_text(RUNNER, encoding="utf-8")

    def ask(query):
        # `query` is the raw query string, as .htaccess hands it on: PHP decodes it.
        import json
        out = subprocess.run([PHP, str(web / "run.php"), query], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)
    return ask


def _pages(app):
    return sorted(p.name for p in (ROOT / "apps" / app).glob("*.html"))


def test_every_page_the_apps_use_today_still_opens(gate):
    import hashlib
    seen = 0
    for app in APPS:
        assert "index.html" in _pages(app), app
        for page in _pages(app):
            r = gate(f"app={app}&page={page}")
            want = hashlib.sha1((ROOT / "apps" / app / page).read_bytes()).hexdigest()
            assert (r["status"], r["sha"]) == (200, want), (app, page, r)
            seen += 1
        # The address with no page of its own is the app's front page.
        assert gate(f"app={app}")["status"] == 200
    assert seen >= 6          # five front pages and gioianie's second page


def test_a_page_named_twice_is_decided_on_the_last_as_the_web_server_hands_it_on(gate):
    # `.htaccess` appends the address's own query (QSA) after the gate's.
    assert gate("app=corres&page=index.html&page=config.php")["status"] == 404
    assert gate("app=corres&page=index.html&step=p6")["status"] == 200


@pytest.mark.parametrize("app", APPS)
@pytest.mark.parametrize("page", [
    "config.php",                      # the finding: a script's source
    "config.example.js",               # any other extension
    "index.html.php", "index.php", "index.htm", "index",
    "../index.html", "../../app_gate.php", "..",            # out of the folder
    "..%2Findex.html", "%2e%2e%2findex.html",               # the same, encoded
    "..%2F..%2Fapp_gate.php", "%2Fetc%2Fpasswd",
    "vendor/index.html", "vendor%2Findex.html",             # a slash, plain and encoded
    "..%5Cindex.html", "index.html%00.php", "index.html/", ".html", "",
])
def test_anything_that_is_not_a_plain_html_name_is_refused(gate, app, page):
    r = gate(f"app={app}&page={page}")
    assert (r["status"], r["bytes"]) == (404, 0), r


def test_a_refused_name_is_refused_not_cleaned_into_a_good_one(gate):
    # Before 29 Nov the gate stripped what it did not like and served what was
    # left, so `ind/ex.html` opened the front page. A name is now taken whole.
    for page in ("ind%2Fex.html", "index%20.html", "in!dex.html"):
        assert gate(f"app=corres&page={page}")["status"] == 404, page


def test_a_page_that_is_not_one_name_is_refused_without_an_error(gate):
    for query in ("app=corres&page[]=index.html", "app[]=corres&page=index.html", "app=nosuch&page=index.html",
                  "page=index.html", "app=corres&page=nosuch.html"):
        r = gate(query)
        assert (r["status"], r["bytes"]) == (404, 0), (query, r)


def test_the_real_app_files_the_gate_must_not_print_exist():
    # So the refusals above are of files that are there, not of missing ones.
    for app in APPS:
        assert (ROOT / "apps" / app / "config.php").is_file()
