"""
Deleting one's data, page side (OD's brief to D2Dev of 13 Dec 2026, §6 outcome
1): from the account panel, after one confirmation that says what goes and
what stays. Every new string is marked as a placeholder until CD rules it.

Run from the work tree: `python -m pytest -q tests`. Plain stdlib.
"""
import os
from pathlib import Path

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])


def text(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def test_the_account_panel_offers_deletion_with_one_confirmation():
    js = text("apps/common/metering.js")
    assert 'id="artie-account-delete"' in js
    body = js[js.index("async function deleteMyData"):js.index("async function refresh")]
    assert body.index("window.confirm(str('S26.confirm'))") < body.index("/v1/account/delete-data")
    assert "JSON.stringify({ confirm: true })" in body and "res.status === 409" in body


def test_the_confirmation_says_what_goes_and_what_stays():
    s = text("apps/common/metering_strings.js")
    s26 = s[s.index("// S26"):s.index("UNFILLED: {")]
    assert "PLACEHOLDER WORDING, pending CD" in s26
    confirm = s26[s26.index("confirm:"):s26.index("done:")]
    # Since 14 Dec the confirmation carries the retention statement (the page
    # rebuild brief, §3): what goes, the two exceptions, and what stays.
    for goes in ("your uploads, analyses, log and any feedback", "cannot be undone", "Download everything of yours"):
        assert goes in confirm
    for exception in ("Backups taken before maintenance keep a copy for up to 30 days",
                      "held by that model\\'s provider under its own terms"):
        assert exception in confirm
    assert "Your account, sign-in, purchases and charges are kept. They name no analysis." in confirm


def test_the_slim_bar_offers_both_acts_too():
    """CorRes and the home page show the slim bar, which has no account panel;
    found on stop 2's walk (14 Dec)."""
    js = text("apps/common/metering.js")
    bar = js[js.index("function renderBar"):js.index("function renderAccount")]
    assert 'id="artie-bar-export"' in bar and 'id="artie-bar-delete"' in bar
    assert "downloadEverything()" in bar and "deleteMyData()" in bar


def test_after_deletion_the_page_starts_again_without_the_run():
    """Found on stop 2's walk: pluralitie still showed the deleted run."""
    js = text("apps/common/metering.js")
    body = js[js.index("async function deleteMyData"):js.index("async function refresh")]
    assert "window.location.replace(window.location.pathname)" in body
    assert body.index("if (!out.deleted)") < body.index("window.location.replace")
