"""
The new-accounts refusal sends a stranger to the live site (D2Dev's brief to
D1Dev of 31 Dec 2026, on the human half's instruction of about 17:16 after the
step 0a check on beta).

§2.1  S27 reads "Beta is closed to new researchers for now. Please use the live
      version at edu.ebono.au.", still marked PROVISIONAL and CD's;
§2.2  "edu.ebono.au" is an ordinary, escaped link to https://edu.ebono.au/, in
      S27 only;
§2.3  every page loads the changed scripts at a new version.

The page test runs the real metering.js and metering_strings.js against the
stand-in page of test_metering_fixes_after_test.py, in node or JavaScriptCore;
without either it is skipped, and the static tests below still run.
"""
import json
import re
from pathlib import Path

from test_metering_fixes_after_test import STUB, _run

ROOT = Path(__file__).resolve().parents[1]
STRINGS = ROOT / "apps/common/metering_strings.js"
METERING = ROOT / "apps/common/metering.js"
WORDS = "Beta is closed to new researchers for now. Please use the live version at edu.ebono.au."
PAGES = ("index.html", "apps/corres/index.html", "apps/pluralitie/index.html", "apps/gioianie/index.html",
         "apps/gioianie/gioianie_iterate.html", "apps/sanzognie/index.html")


def test_s27_has_the_new_words_still_provisional_and_cds():
    s = STRINGS.read_text(encoding="utf-8")
    assert f"S27: {{ text: '{WORDS}' }}" in s
    note = " ".join(s[:s.index("S27:")].splitlines()[-6:])
    assert "PROVISIONAL" in note and "CD" in note and "31 Dec 2026" in note
    assert "contact us" not in s[s.index("S27:"):s.index("S27:") + 200]


def test_the_link_is_made_in_s27_only():
    js = METERING.read_text(encoding="utf-8")
    assert "const LIVE_URL = 'https://edu.ebono.au/';" in js
    assert re.search(r"case 'new_accounts_closed':\s*closedToNewAccounts\(\);", js)
    body = js[js.index("function closedToNewAccounts()"):]
    body = body[:body.index("\n  }\n")]
    assert "withLinks(str('S27.text'))" in body                          # escaped first
    assert '<a href="${esc(LIVE_URL)}">edu.ebono.au</a>' in body
    # withLinks itself is unchanged: no general rule links the site's name
    wl = js[js.index("function withLinks(text)"):]
    assert "edu.ebono.au" not in wl[:wl.index("\n  }\n")]


def test_every_page_loads_the_changed_scripts_at_one_new_version():
    seen = set()
    for page in PAGES:
        html = (ROOT / page).read_text(encoding="utf-8")
        for name in ("metering.js", "metering_strings.js"):
            m = re.search(r"/apps/common/" + name + r"\?v=(\d{12})", html)
            assert m and m.group(1) >= "202612311725", (page, name)
            seen.add(m.group(1))
    assert len(seen) == 1, seen


def test_a_refused_stranger_sees_s27_with_a_link_to_live(tmp_path):
    """403 new_accounts_closed on /v1/account: the panel shows S27's words, and
    edu.ebono.au is a link whose href is https://edu.ebono.au/."""
    prog = STUB % {"token": json.dumps("t"), "account": "null"}
    prog += STRINGS.read_text(encoding="utf-8") + "\n"      # the real strings replace the stub's
    prog = prog.replace(
        "var fetch = function () { return Promise.resolve({ ok: true, json: function () { return Promise.resolve(ACCOUNT); } }); };",
        "var fetch = function () { return Promise.resolve({ ok: false, status: 403, statusText: 'Forbidden', json: function () {"
        " return Promise.resolve({ detail: { code: 'new_accounts_closed', message: 'Beta is closed to new researchers for now.' } }); } }); };")
    prog += METERING.read_text(encoding="utf-8")
    prog += "\nwindow.ArtieMetering.init({ appId: 'sanzognie' });\n"
    got = _run(prog, "JSON.stringify({ panel: registry['artie-panel'] ? registry['artie-panel'].innerHTML : null })", tmp_path)
    panel = got["panel"] or ""
    assert "Beta is closed to new researchers for now. Please use the live version at" in panel, panel
    assert '<a href="https://edu.ebono.au/">edu.ebono.au</a>' in panel, panel
