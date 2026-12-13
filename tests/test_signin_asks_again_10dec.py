"""
Sign-in asks again when an email is typed (OD's brief to D2Dev of 10 Dec 2026,
`briefs/d2dev/2026-12-10_brief_od_d2dev_signin_asks_again_when_an_email_is_typed_v1_0.md`).

On 10 Dec a person signed in on edu, went to beta, typed a different email,
and was signed in as the first person: both hosts share the supplier, and a
typed email is only a hint. With an email typed, the request now also carries
`prompt: 'login'`; without one, it is unchanged and an open session is reused.

The options are built by `artieSignInOptions` in signin.js, run here in a
JavaScript engine (node if present, else macOS's JavaScriptCore through
osascript); without either the behaviour test is skipped.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("ARTIE_FRONT_END_ROOT") or Path(__file__).resolve().parents[1])
SIGNIN = ROOT / "apps/common/signin.js"


def options(hint):
    src = SIGNIN.read_text(encoding="utf-8")
    prog = f"var window = {{}};\n{src}\nJSON.stringify(window.artieSignInOptions({json.dumps(hint)}));"
    if shutil.which("node"):
        out = subprocess.run(["node", "-e", f"console.log((function(){{{prog.replace('JSON.stringify(', 'return JSON.stringify(', 1)}}})())"],
                             capture_output=True, text=True, check=True).stdout
    elif shutil.which("osascript"):
        out = subprocess.run(["osascript", "-l", "JavaScript", "-e", prog],
                             capture_output=True, text=True, check=True).stdout
    else:
        pytest.skip("no JavaScript engine on this machine")
    return json.loads(out.strip())


def test_a_typed_email_makes_the_supplier_show_its_form():
    assert options("g@geoffebbs.au") == {"authUrlParams": {"login_hint": "g@geoffebbs.au", "prompt": "login"}}


@pytest.mark.parametrize("hint", [None, ""])
def test_without_a_typed_email_an_open_session_is_reused(hint):
    assert options(hint) == {}


def test_sign_in_sends_those_options():
    assert "await k.login(window.artieSignInOptions(hint));" in SIGNIN.read_text(encoding="utf-8")
