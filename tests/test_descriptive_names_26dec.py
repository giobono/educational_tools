"""
Descriptive names in what a person keeps, the page side (OD's brief to D2Dev
of 26 Dec 2026, §2 rows 4 and 10, as amended on CD-R1; SD's ruling of 26 Dec,
§2.1).

- Row 4: the platform's product is `academic`, and was `artie`. The panel
  counts a project of either as the platform's, so a project is offered the
  same before and after its row moves (§3.1, readers accept both).
- Row 10: pluralitie's `about` names the back end's commit `platform_commit`,
  and the footer says "Runs on platform". A server not yet moved still sends
  `artie_commit`, and the footer reads it.
"""
from __future__ import annotations

import json

from tests.test_metering_fixes_after_test import METERING, STUB, _run
from tests import test_pluralitie_on_artie as pl


def _chosen(tmp_path, platform_product: str, app: str = "pluralitie") -> str | None:
    acct = {"person": {"email": "r@example.test"}, "projects": [
        {"id": "g", "name": "gioianie stop", "product": "gioianie"},
        {"id": "a", "name": "Standard", "product": platform_product}]}
    prog = STUB % {"token": json.dumps("t"), "account": json.dumps(acct)} + METERING.read_text(encoding="utf-8")
    prog += f"\nwindow.ArtieMetering.init({{ appId: '{app}' }});\n"
    return _run(prog, "JSON.stringify({ chosen: window.ArtieMetering.projectId() })", tmp_path)["chosen"]


def test_a_project_of_the_new_platform_product_is_offered(tmp_path):
    assert _chosen(tmp_path, "academic") == "a"


def test_a_project_not_yet_moved_is_still_offered(tmp_path):
    assert _chosen(tmp_path, "artie") == "a"


def test_another_apps_project_is_still_not_offered(tmp_path):
    assert _chosen(tmp_path, "sanzognie") is None


def _footer(tmp_path, about: dict) -> str:
    stub = pl.STUB.replace("{ artie_commit: 'abc123def456', model: 'model-x' }", json.dumps(about))
    assert stub != pl.STUB
    prog = (stub % {"session": json.dumps(pl._session()), "search": json.dumps("?run=mfc_1")}
            + pl.JS.read_text(encoding="utf-8")
            + "\nready.forEach(function (f) { f(); });\nPromise.resolve().then(function () { return Promise.resolve(); })"
              ".then(function () {});\n")
    return pl._run(prog, pl.READ, tmp_path)["runsOn"]


def test_the_footer_names_the_platform_and_reads_the_new_key(tmp_path):
    runs_on = _footer(tmp_path, {"platform_commit": "abc123def456", "model": "model-x"})
    assert runs_on.startswith("Runs on platform abc123def456")
    assert "artie" not in runs_on


def test_the_footer_reads_the_old_key_from_a_server_not_yet_moved(tmp_path):
    runs_on = _footer(tmp_path, {"artie_commit": "abc123def456", "model": "model-x"})
    assert runs_on.startswith("Runs on platform abc123def456")


def test_the_pages_load_the_new_scripts():
    for page in ("index.html", "apps/corres/index.html", "apps/pluralitie/index.html", "apps/sanzognie/index.html",
                 "apps/gioianie/index.html", "apps/gioianie/gioianie_iterate.html"):
        assert "metering.js?v=202612261830" in (pl.ROOT / page).read_text(encoding="utf-8"), page
    assert "pluralitie.js?v=202612261830" in (pl.ROOT / "apps/pluralitie/index.html").read_text(encoding="utf-8")
