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
# Scripts and stylesheets alike: the CDN and the browser keep both for seven days.
SRC = re.compile(r'<(?:script src|link href)="([^"?]+)\?v=(\d{12})"')


def _pages(tree=None):
    """(page path, its text) for every page, in the working tree or at a commit."""
    if tree is None:
        for p in ROOT.rglob("*"):
            if p.suffix in (".html", ".php") and "tests" not in p.parts and p.is_file():
                yield str(p.relative_to(ROOT)), p.read_text(encoding="utf-8", errors="replace")
        return
    for page in _git("ls-tree", "-r", "--name-only", tree).split():
        if page.endswith((".html", ".php")) and not page.startswith("tests/"):
            yield page, _git("show", f"{tree}:{page}")


def _resolve(page, src):
    """The repository path a script address names, from the page that loads it."""
    if src.startswith(("http:", "https:", "//")):
        return None
    path = src.lstrip("/") if src.startswith("/") else str((Path(page).parent / src))
    return str(Path(path))


def _loads(tree=None):
    """{script: {page: version}} for every versioned local script."""
    out = {}
    for page, text in _pages(tree):
        for src, v in SRC.findall(text):
            script = _resolve(page, src)
            if script:
                out.setdefault(script, {})[page] = v
    return out


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout


def test_every_page_loads_a_version_changed_since_the_script_last_changed():
    stale = []
    for script, loads in _loads().items():
        if not (ROOT / script).is_file():
            continue
        if len(set(loads.values())) != 1:
            stale.append(f"{script}: pages load different versions {sorted(set(loads.values()))}")
            continue
        (v,) = set(loads.values())
        commit = _git("log", "-1", "--format=%H", "--", script).strip()
        before = _loads(commit + "^").get(script, {}) if commit else {}
        if v in set(before.values()):
            stale.append(f"{script} changed in {commit[:7]}, but pages still load ?v={v}, the version from before")
    assert not stale, "\n".join(stale)


def test_gioianie_survives_a_stale_metering_script():
    page = (ROOT / "apps/gioianie/index.html").read_text(encoding="utf-8")
    assert "typeof window.ArtieMetering.conceptNotice === 'function'" in page
