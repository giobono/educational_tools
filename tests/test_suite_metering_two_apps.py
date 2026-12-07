"""
gioianie and sanzognie on metering and billing, the pages (OD's brief to
D2Dev of 29 Nov 2026 §2, `briefs/d2dev/2026-11-29_brief_od_d2dev_app_gate_and_suite_metering_v1_0.md`).

Most of what the brief's six points ask of the pages was built between 19 and
26 Nov (metering phase 3, the single callback, the fixes after test). These
tests record that state for both apps in one place, so that a later change to
either page that drops it fails here. They read the pages; they do not sign
in. What a signed-in browser shows is for the look on beta.
"""

import re

import pytest

from tests.test_metering_fixes_after_test import ROOT

PAGES = {
    "gioianie": ["apps/gioianie/index.html", "apps/gioianie/gioianie_iterate.html"],
    "sanzognie": ["apps/sanzognie/index.html"],
}
ALL = [(app, page) for app, pages in PAGES.items() for page in pages]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


# ---- point 1: sign-in through the shared component and the one callback ----------

@pytest.mark.parametrize("app, page", ALL)
def test_sign_in_is_the_shared_component(app, page):
    html = _read(page)
    for script in ("/apps/common/config.php", "/apps/common/signin.js", "/apps/common/metering.js",
                   "/apps/common/metering_strings.js"):
        assert f'src="{script}' in html, script
    assert f"window.ArtieMetering.init({{ appId: '{app}' }})" in html
    # No sign-in of the page's own, and no callback but the host's one.
    assert "callback.html" not in html and "kinde" not in html.lower()
    assert not (ROOT / "apps" / app / "auth").exists()
    assert (ROOT / "auth/callback.html").is_file()


# ---- points 2 and 3: every call carries the person and the project ---------------

@pytest.mark.parametrize("app, page", ALL)
def test_every_call_to_the_api_goes_through_the_shared_request(app, page):
    # callAppAPI and pollTask send the token and the chosen project
    # (edu_common.js), which is what lets the API meter the call against the
    # person and the project and open a task only for its maker.
    html = _read(page)
    assert re.search(rf"callAppAPI\('{app}', '", html), "the page starts no task through callAppAPI"
    assert re.search(rf"pollTask\('{app}', ", html)
    body = html.split("</head>")[1]
    assert "fetch(" not in body, "a call of the page's own would carry no sign-in"
    common = _read("edu_common.js")
    assert "headers['Authorization'] = `Bearer ${token}`" in common
    assert "headers['X-Project-Id'] = project" in common
    poll = common.split("window.pollTask = ")[1].split("\n};")[0]
    assert "_crFetch(" in poll, "a poll without the token is refused for an owned task"


@pytest.mark.parametrize("app, page", ALL)
def test_the_stop_and_the_account_states_are_the_shared_ones(app, page):
    assert "window.ArtieMetering.handled(err)" in _read(page)


# ---- point 4: a share used and a reset date, never Ebonis ------------------------

@pytest.mark.parametrize("app, page", ALL)
def test_no_eboni_is_named_on_the_page(app, page):
    assert "eboni" not in _read(page).lower()


def test_the_banner_shows_a_share_unless_a_host_is_set_otherwise_and_none_is():
    js = _read("apps/common/metering.js")
    assert "(cfg().allowanceDisplay || 'percent') === 'ebonis'" in js
    example = _read("apps/common/config.example.js")
    assert "allowanceDisplay: 'percent'" in example or "allowanceDisplay:" not in example


# ---- point 6: off on edu is the config's, and the template says so ----------------

@pytest.mark.parametrize("app", sorted(PAGES))
def test_the_app_is_switched_by_its_config_outside_the_tree(app):
    assert "config/apps/" in _read(f"apps/{app}/config.php")
    assert "appActive" in _read(f"apps/{app}/config.example.js")
    for page in PAGES[app]:
        assert "window.enforceAppActive();" in _read(page)


# ---- 30 Nov 2026: the way on from Phase 2 (OD's brief of that day, §1.4) -----------

def test_every_link_between_the_apps_goes_to_a_page_that_exists():
    # gioianie's Phase 2 page linked to `sanzognie.html`, which resolves to
    # /apps/gioianie/sanzognie.html: no such page (D2Dev's return of 29 Nov §7).
    html = _read("apps/gioianie/gioianie_iterate.html")
    assert 'href="sanzognie.html"' not in html
    # The same test then found the page's link back, `gioianie_index.html`, dead in the same way.
    assert 'gioianie_index.html' not in html
    assert '<a class="cr-bottom-btn" href="/apps/sanzognie/">Phase 3 · Coding →</a>' in html
    for app in ("gioianie", "sanzognie", "corres", "pluralitie"):
        for page in (ROOT / "apps" / app).glob("*.html"):
            for target in re.findall(r'class="cr-bottom-btn" href="([^"#?]+)"', page.read_text(encoding="utf-8")):
                where = (ROOT / target.lstrip("/")) if target.startswith("/") else (page.parent / target)
                assert (where / "index.html").is_file() if target.endswith("/") else where.is_file(), (page.name, target)
