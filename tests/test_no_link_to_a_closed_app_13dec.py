"""
No link on any page leads to an app that refuses (OD's brief to D2Dev of 13 Dec
2026, the seven items of SD-R31, §2 outcome 1).

The earlier CorRes's routes, `/v2/corres/*`, are closed on the API, so nothing
outside `apps/corres_v2/` itself links to `/apps/corres_v2/`. The home page's
"The earlier version" was the one such link.

Links to gioianie and sanzognie, which edu switches off, come only from the
shared header (`edu_header.html`). `applyAppVisibility()` removes them after
the header loads on every page that loads it, which the last test holds.

Run from the work tree: `python -m pytest -q tests`. Plain stdlib.
"""
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])


def pages():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines()
            if f.endswith((".html", ".js", ".php")) and not f.startswith(("apps/corres_v2/", "tests/"))]


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8", errors="replace")


def test_no_page_links_to_the_earlier_corres():
    linked = [f for f in pages() if re.search(r"""href=["'][^"']*/apps/corres_v2/""", text(f))]
    assert linked == []


def test_the_home_page_no_longer_offers_the_earlier_version():
    home = text("index.html")
    assert "The earlier version (methodology v2.5)" not in home
    assert "Citing your analysis" in home


def test_every_page_that_loads_the_header_hides_switched_off_apps():
    loaders = [f for f in pages() if "loadFragment('edu-header', '/edu_header.html')" in text(f)]
    assert loaders
    for f in loaders:
        t = text(f)
        assert t.index("applyAppVisibility()", t.index("/edu_header.html')")) > 0, f
