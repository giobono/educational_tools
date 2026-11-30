"""
A page loads the shared scripts with a version string no older than their
last change (AD's walk on beta, 1 Dec 2026, difference 1).

The free-concept-limit change of 1 Dec added `ArtieMetering.conceptNotice` to
apps/common/metering.js but left every page loading it as
`?v=202611261900`. Hostinger's CDN and the browser keep .js for seven days,
so gioianie's page called a function its cached metering.js did not have,
and Phase 1 ended in an error after its results were shown. The same thing
happened to the sign-in script on 21 Nov.

Every page loads the same version, and it is not one any page loaded
just before the commit that last changed the script.

Written first and run against the tree as it stood, where it failed.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ("apps/common/metering.js", "apps/common/metering_strings.js", "apps/common/signin.js")


def _pages():
    for p in ROOT.rglob("*"):
        if p.suffix in (".html", ".php") and "tests" not in p.parts and p.is_file():
            yield p


def _pat(script):
    return re.compile(r'<script src="/' + re.escape(script) + r'\?v=(\d{12})"')


def _loads(script):
    """The version each page in the working tree loads the script with."""
    pat = _pat(script)
    return {str(p.relative_to(ROOT)): m for p in _pages() for m in pat.findall(p.read_text(encoding="utf-8", errors="replace"))}


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout


def _loaded_before_last_change(script):
    """The versions pages loaded just before the commit that last changed the script."""
    commit = _git("log", "-1", "--format=%H", "--", script).strip()
    if not commit:
        return set()
    pat, seen = _pat(script), set()
    for page in _git("ls-tree", "-r", "--name-only", commit + "^").split():
        if page.endswith((".html", ".php")) and not page.startswith("tests/"):
            seen.update(pat.findall(_git("show", f"{commit}^:{page}")))
    return seen


def test_every_page_loads_a_version_changed_since_the_script_last_changed():
    for script in SCRIPTS:
        loads = _loads(script)
        assert loads, script
        assert len(set(loads.values())) == 1, (script, loads)
        (v,) = set(loads.values())
        stale = _loaded_before_last_change(script)
        assert v not in stale, f"{script} changed, but pages still load ?v={v}, the version from before the change"


def test_gioianie_survives_a_stale_metering_script():
    page = (ROOT / "apps/gioianie/index.html").read_text(encoding="utf-8")
    assert "typeof window.ArtieMetering.conceptNotice === 'function'" in page
