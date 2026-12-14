"""
Item 7, page side (OD's brief to D2Dev of 13 Dec 2026, the seven items of
SD-R31, §5 outcome 4): the whole piece of work is offered on CorRes's export
page, and everything of mine on the account panel. Every new string is marked
as a placeholder until CD rules it.

Run from the work tree: `python -m pytest -q tests`. Plain stdlib.
"""
import os
from pathlib import Path

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_corres_offers_the_whole_piece_of_work_on_its_export_page():
    html, js = text("apps/corres/index.html"), text("apps/corres/trial.js")
    p7 = html[html.index('id="p7"'):html.index("</section>", html.index('id="p7"'))]
    assert 'id="p7-whole"' in p7 and 'data-placeholder="cd"' in p7
    assert "PLACEHOLDER WORDING, pending CD" in p7
    assert "fetchExport(`/runs/${run.run_id}/export/whole`)" in js


def test_the_account_panel_offers_everything_of_mine():
    js, strings = text("apps/common/metering.js"), text("apps/common/metering_strings.js")
    assert "`${apiBase()}/v1/account/export`" in js and "Authorization: `Bearer ${t}`" in js
    assert 'id="artie-account-export"' in js
    s25 = strings[strings.index("// S25"):strings.index("UNFILLED: {")]
    assert "PLACEHOLDER WORDING, pending CD" in s25 and "button:" in s25


def test_every_page_loads_the_new_scripts():
    for page in ["index.html", "apps/corres/index.html", "apps/pluralitie/index.html", "apps/gioianie/index.html",
                 "apps/gioianie/gioianie_iterate.html", "apps/sanzognie/index.html"]:
        html = text(page)
        assert "metering.js?v=202612141630" in html and "metering_strings.js?v=202612141530" in html, page
    assert "trial.js?v=202612141600" in text("apps/corres/index.html")
