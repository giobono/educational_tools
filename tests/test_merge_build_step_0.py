"""
The merge build, step 0, the educational_tools half (D2Dev's brief to D1Dev of
31 Dec 2026, carrying OD's brief amendment 2 of the same day):

  §2.1  a verified identity with no account, while the host has closed new
        accounts, is refused by the API (403 new_accounts_closed) and every
        tool on the shared panel says so in plain words (S27, provisional,
        CD's to set);
  §2.2  CorRes cannot be used signed out: requireSignIn is not read, a host
        config that still sets it false changes nothing, and signed out (or
        refused) the page shows nothing of the tool;
  §2.3  CorRes loads the shared header, whose links follow each app's
        appActive through apps-enabled.php, with no second switch.

Run against `develop` 5073ac4 after it was written: 13 failed, 6 passed, 4
skipped (no JavaScript engine on Windows). The six that pass there guard what
already held and must still hold: pluralitie reads nothing of CorRes's switch,
no new sign-in callback, two CorRes files that never read the switch, and the
header following appActive through apps-enabled.php.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def code_only(src):
    """The source with // and /* */ comments and HTML comments removed, so a
    test reads what runs, not what is said about it."""
    src = re.sub(r"<!--.*?-->", "", src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)(^|[^:'\"])//.*$", r"\1", src)


CORRES = ("apps/corres/index.html", "apps/corres/trial.js", "apps/corres/config.php",
          "apps/corres/config.example.js", "apps/corres/trial.css")


# ── §2.1 the refusal, in plain words ───────────────────────────────────────

def test_s27_says_beta_is_closed_and_where_to_ask():
    strings = text("apps/common/metering_strings.js")
    m = re.search(r"S27:\s*\{\s*text:\s*'([^']*(?:\\'[^']*)*)'", strings)
    assert m, "S27 is missing"
    words = m.group(1)
    assert words.startswith("Beta is closed to new researchers for now.")
    # where to ask: the live site, since the human half's instruction of
    # 31 Dec, about 17:16 (D2Dev's brief, the refusal points to live)
    assert "edu.ebono.au" in words


def test_s27_is_marked_provisional_and_cds():
    strings = text("apps/common/metering_strings.js")
    before = strings[:strings.index("S27:")].splitlines()[-6:]
    note = " ".join(before)
    assert "PROVISIONAL" in note and "CD" in note


def test_the_shared_panel_shows_s27_for_new_accounts_closed():
    js = code_only(text("apps/common/metering.js"))
    assert re.search(r"case 'new_accounts_closed':\s*closedToNewAccounts\(\);\s*return true;", js)
    assert "showPanel('S27'" in js
    # beside the other account refusals, in the one place every tool calls
    i = js.index("function handled(err)")
    assert i < js.index("case 'new_accounts_closed'") < js.index("case 'email_unverified'") + 200


def test_corres_hands_its_errors_to_the_shared_panel_unconditionally():
    js = code_only(text("apps/corres/trial.js"))
    assert "if (window.ArtieMetering && window.ArtieMetering.handled(e)) return;" in js


# ── §2.2 CorRes cannot be used signed out ──────────────────────────────────

@pytest.mark.parametrize("rel", CORRES)
def test_no_corres_file_reads_requiresignin(rel):
    assert "requireSignIn" not in code_only(text(rel)), rel


def test_the_template_config_has_no_switch():
    js = code_only(text("apps/corres/config.example.js"))
    keys = re.findall(r"(?m)^\s*(\w+)\s*:", js[js.index("window.CORRES_CONFIG"):])
    assert "requireSignIn" not in keys
    assert keys == ["apiBase", "appId", "appActive"], keys      # §2.3: no second switch added either


def test_a_host_config_that_still_sets_requiresignin_false_changes_nothing():
    """The page's sign-in starts whatever the config holds: the init call and
    the token on every call depend on no config value."""
    page = code_only(text("apps/corres/index.html"))
    script = page[page.rindex("<script>"):]
    assert "CORRES_CONFIG" not in script
    assert "await M.init({ appId: 'corres'" in script
    js = code_only(text("apps/corres/trial.js"))
    assert "SIGN_IN" not in js
    for m in re.finditer(r"if \(([^)]*getToken[^)]*)\)", js):
        assert "C." not in m.group(1) and "CORRES_CONFIG" not in m.group(1), m.group(0)


def test_signed_out_the_page_shows_nothing_of_the_tool():
    page = text("apps/corres/index.html")
    assert '<body class="corres-out">' in page
    for tag in ('<header class="tr-head" data-corres-tool>', '<main class="tr-main" data-corres-tool>',
                '<footer class="tr-foot" data-corres-tool>'):
        assert tag in page, tag
    css = code_only(text("apps/corres/trial.css"))
    assert re.search(r"body\.corres-out \[data-corres-tool\]\s*\{\s*display:\s*none !important;", css)
    # the sign-in panel's mount is not part of the tool, so S1 and S27 show
    mount = page.index('<div id="artie-metering"></div>')
    assert "data-corres-tool" not in page[mount:mount + 40]


def test_the_tool_is_shown_only_to_a_signed_in_person_with_an_account():
    script = code_only(text("apps/corres/index.html"))
    script = script[script.rindex("<script>"):]
    assert "const signedIn = !!(await M.token());" in script
    assert "const account = signedIn ? await M.refresh().catch(() => null) : null;" in script
    assert "document.body.classList.toggle('corres-out', !account);" in script
    assert "window.addEventListener('artie:signed-in'" in script


def test_pluralitie_reads_nothing_of_corress_switch():
    for p in (ROOT / "apps" / "pluralitie").rglob("*"):
        if p.is_file() and p.suffix in (".js", ".html", ".php"):
            assert not re.search(r"requireSignIn|REQUIRE_SIGNIN", p.read_text(encoding="utf-8")), p


def test_no_new_sign_in_callback_is_added():
    """OD-SIGNIN-SINGLE-CALLBACK: CorRes signs in through the shared script and
    its one callback; nothing in its pages names another redirect address."""
    for rel in CORRES:
        src = code_only(text(rel))
        assert not re.search(r"redirect_uri|redirectUri|/callback", src), rel


# ── §2.3 CorRes shows the shared header ────────────────────────────────────

def test_corres_loads_the_shared_header_as_sanzognie_does():
    page = text("apps/corres/index.html")
    assert '<div id="edu-header" class="cr-nav"></div>' in page
    assert page.index('id="edu-header"') < page.index('<header class="tr-head"')   # its own steps stay below
    for needed in ('<script src="/apps-enabled.php"></script>', '/edu_common.js?v=', '/edu_common.css'):
        assert needed in page, needed
    script = code_only(page)[code_only(page).rindex("<script>"):]
    for call in ("await loadFragment('edu-header', '/edu_header.html');", "markActiveNav();", "applyAppVisibility();"):
        assert call in script, call


def _header_links():
    return re.findall(r'<a class="cr-phase-link" href="([^"]+)"', text("edu_header.html"))


def _visible(enabled):
    """applyAppVisibility's rule (edu_common.js): every link whose address
    contains /apps/<id>/ for a switched-off app is removed; nothing else."""
    rule = text("edu_common.js")
    assert "querySelectorAll(`a[href*=\"/apps/${appId}/\"]`).forEach(a => a.remove())" in rule
    return [h for h in _header_links() if not any(f"/apps/{a}/" in h for a, on in enabled.items() if not on)]


def _apps_enabled(tmp_path, off=()):
    """Run the real apps-enabled.php against a config tree built for the test."""
    php = shutil.which("php")
    if not php:
        pytest.skip("no php on this machine")
    site = tmp_path / "public_html"
    site.mkdir()
    shutil.copy(ROOT / "apps-enabled.php", site / "apps-enabled.php")
    for app in ("gioianie", "sanzognie", "corres", "corres_v2", "pluralitie"):
        d = tmp_path / "config" / "apps" / app
        d.mkdir(parents=True)
        (d / "config.js").write_text(
            f"window.CORRES_CONFIG = {{ apiBase: 'x', appId: '{app}', appActive: {'false' if app in off else 'true'} }};\n",
            encoding="utf-8")
    out = subprocess.run([php, str(site / "apps-enabled.php")], capture_output=True, text=True).stdout
    return json.loads(out[out.index("=") + 1:].strip().rstrip(";"))


def test_with_every_tool_on_the_header_links_to_every_tool(tmp_path):
    enabled = _apps_enabled(tmp_path)
    assert all(enabled.values()), enabled
    assert _visible(enabled) == _header_links()
    assert "/apps/corres/" in _header_links()


def test_switching_a_tool_off_in_its_config_takes_only_its_link_out(tmp_path):
    enabled = _apps_enabled(tmp_path, off=("sanzognie",))
    assert enabled["sanzognie"] is False and all(v for k, v in enabled.items() if k != "sanzognie"), enabled
    before, after = _header_links(), _visible(enabled)
    assert "/apps/sanzognie/" not in after
    assert [h for h in before if "/apps/sanzognie/" not in h] == after      # no other change


# ── the scripts parse, and the CDN gets a new version ──────────────────────

def _engine():
    if shutil.which("node"):
        return ["node", "-e"], "console.log({})"
    if shutil.which("osascript"):
        return ["osascript", "-l", "JavaScript", "-e"], "{}"
    pytest.skip("no JavaScript engine on this machine")


@pytest.mark.parametrize("rel", ("apps/common/metering.js", "apps/common/metering_strings.js", "apps/corres/trial.js",
                                 "apps/corres/index.html"))
def test_the_scripts_parse(rel):
    cmd, wrap = _engine()
    src = text(rel)
    if rel.endswith(".html"):
        src = src[src.rindex("<script>") + 8:src.rindex("</script>")]
        src = "(async () => {" + src + "})"
    js = wrap.format("(new Function(" + json.dumps(src) + "), 'ok')")
    r = subprocess.run(cmd + [js], capture_output=True, text=True)
    assert r.stdout.strip() == "ok", (rel, r.stderr[:300])


def test_corres_loads_its_changed_files_at_a_new_version():
    page = text("apps/corres/index.html")
    for name in ("trial.js", "trial.css", "/apps/common/metering.js", "/apps/common/metering_strings.js"):
        m = re.search(re.escape(name) + r"\?v=(\d{12})", page)
        assert m and m.group(1) >= "202612311700", name   # 202612311725 since the refusal points to live
