"""
Crawlers, as SD-R23 §4 corrects SD's ruling of 23 Oct, on CD's list (CD's
handoff to D2Dev of 8 Dec 2026, §2).

beta: every response noindex, robots.txt silent. edu: the home page, the
method specifications and each switched-on app's landing page may be indexed;
everything else is noindex, and robots.txt is silent so the header is read.

The .htaccess rules are read as files; the gate's own decision is run under
PHP's built-in server, which (unlike the command line) shows the headers.
Written first, and run against the tree as it stood, where each failed.
"""

import shutil
import socket
import subprocess
import time
import urllib.request

import pytest

from tests.test_metering_fixes_after_test import ROOT

PHP = shutil.which("php")


def _ht():
    return (ROOT / ".htaccess").read_text(encoding="utf-8")


def test_robots_txt_is_silent_on_both_hosts():
    ht = _ht()
    assert not (ROOT / "robots.txt").exists()
    assert not (ROOT / "robots_beta.txt").exists()
    assert "robots_beta" not in ht and "RewriteRule ^robots" not in ht


def test_every_beta_response_is_still_noindex():
    ht = _ht()
    assert "SetEnvIfNoCase Host ^beta\\.ebono\\.au$ EDU_BETA_HOST" in ht
    assert 'Header always set X-Robots-Tag "noindex, nofollow" env=EDU_BETA_HOST' in ht


def test_pages_off_the_indexed_list_carry_noindex_on_edu():
    ht = _ht()
    files = ht[ht.index("<FilesMatch \"^(callback"):]
    files = files[:files.index("</FilesMatch>")]
    for name in ("callback\\.html", "edu_header\\.html", "contact\\.php", "apps-enabled\\.php"):
        assert name in files, name
    assert 'Header always set X-Robots-Tag "noindex, nofollow"' in files
    # An indexed page with something in its address is noindex.
    assert "RewriteCond %{QUERY_STRING} ." in ht
    assert "RewriteRule ^(index\\.html)?$ - [E=EDU_QUERY_PAGE:1]" in ht
    assert "RewriteRule ^methods/ - [E=EDU_QUERY_PAGE:1]" in ht
    assert 'Header always set X-Robots-Tag "noindex, nofollow" env=EDU_QUERY_PAGE' in ht


@pytest.fixture(scope="module")
def served(tmp_path_factory):
    if not PHP:
        pytest.skip("no PHP on this machine")
    site = tmp_path_factory.mktemp("site")
    web = site / "public_html"
    web.mkdir()
    shutil.copy(ROOT / "app_gate.php", web / "app_gate.php")
    (web / "apps").symlink_to(ROOT / "apps")
    cfg = site / "config" / "apps"
    for app, on in (("gioianie", "false"), ("sanzognie", "false"), ("corres", "true"),
                    ("pluralitie", "true"), ("corres_v2", "true")):
        (cfg / app).mkdir(parents=True)
        (cfg / app / "config.js").write_text(f"window.X = {{ appActive: {on} }};\n", encoding="utf-8")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([PHP, "-S", f"127.0.0.1:{port}", "-t", str(web)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)

    def ask(query, host="edu.ebono.au"):
        req = urllib.request.Request(f"http://127.0.0.1:{port}/app_gate.php?{query}", headers={"Host": host})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.headers.get("X-Robots-Tag")
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("X-Robots-Tag")
    yield ask
    proc.terminate()
    proc.wait(timeout=5)


def test_a_switched_on_apps_landing_page_may_be_indexed_on_edu(served):
    assert served("app=corres&page=index.html") == (200, None)
    assert served("app=pluralitie&page=index.html") == (200, None)


def test_everything_else_the_gate_serves_is_noindex(served):
    noindex = "noindex, nofollow"
    assert served("app=corres&page=index.html&run=my_corpus_1")[1] == noindex      # a run in the address
    assert served("app=pluralitie&page=index.html&session=abc")[1] == noindex      # a session
    assert served("app=corres&page=index.html&project=prj_1")[1] == noindex        # a project
    assert served("app=corres&page=index.html&topup=done")[1] == noindex           # a return from purchase
    assert served("app=corres_v2&page=index.html")[1] == noindex                   # superseded
    assert served("app=gioianie&page=index.html") == (403, noindex)                # switched off
    assert served("app=sanzognie&page=index.html") == (403, noindex)
    assert served("app=gioianie&page=gioianie_iterate.html")[1] == noindex         # a second page


def test_on_beta_the_gate_marks_every_page_noindex(served):
    assert served("app=corres&page=index.html", host="beta.ebono.au")[1] == "noindex, nofollow"


def test_the_refusal_says_isnt_available_here_on_both_routes():
    for name in ("app_gate.php", "edu_common.js"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "isn't available here." in text, name
        assert "switched off here" not in text, name
