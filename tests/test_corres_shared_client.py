"""
CorRes onto the shared client, and one way to follow a run (D2Dev's brief to
D1Dev of 2 Jan 2027, carrying OD's brief of that day, ebono_governance #167,
§3 moves 2 and 3):

  1  `callAppAPI` has what CorRes's own `call` had, and its three-argument
     form is as it was;
  2  `trial.js` has no client of its own;
  3  CorRes's four run routines use one, `startAndFollow`, on `pollTask`.

The behaviour tests run the real scripts in Node with jsdom and skip where
either is missing (see test_merge_build_step_2).
"""
import json
import re
import subprocess

import pytest

from tests.test_merge_build_step_0 import code_only, text
from tests.test_merge_build_step_2 import BODIES, GROUPS, VARIATION, node, page

DRIVER = """
const { JSDOM } = require('jsdom');
const dom = new JSDOM(require('fs').readFileSync(process.argv[1], 'utf8'), { url: 'http://localhost/', runScripts: 'dangerously',
  beforeParse(w) { w.Response = Response; w.FormData = FormData; } });
dom.window.DONE.then((out) => process.stdout.write(JSON.stringify(out), () => process.exit(0)));
"""


def client(tmp_path, body, before=""):
    """Run `body` on the shared client alone; REPLY answers, SEEN records."""
    f = tmp_path / "client.html"
    f.write_text("<!doctype html><meta charset='utf-8'><body><script>" + """
      const SEEN = [], OUT = {}; let REPLY = () => [200, '{"ok":true}'];
      window.CORRES_CONFIG = { apiBase: 'https://api.test' }; window.getToken = async () => 'tok';
      window.fetch = async (url, init) => { const i = init || {};
        SEEN.push({ url, method: i.method || 'GET', headers: i.headers, body: i.body instanceof FormData ? 'FORM' : i.body === undefined ? null : i.body });
        const [status, t, h] = REPLY(url, i); const r = new Response(t, { status, headers: h || {} }); Object.defineProperty(r, 'url', { value: url }); return r; };
      const caught = async (f) => { try { await f(); return null; } catch (e) { return { message: e.message, code: e.code, status: e.status, detail: e.detail === undefined ? null : e.detail }; } };
    """ + before + "</script><script>" + text("edu_common.js").replace("</script", "<\\/script") + "</script><script>window.DONE = (async () => { try {"
        + body + "} catch (e) { OUT.error = String(e.stack); } OUT.seen = SEEN; return OUT; })();</script>", encoding="utf-8")
    r = subprocess.run([node(), "-e", DRIVER, str(f)], capture_output=True, timeout=40)
    assert r.stdout, r.stderr.decode("utf-8", "replace")[-1500:]
    out = json.loads(r.stdout.decode("utf-8"))
    assert "error" not in out, out["error"]
    return out


# ── 1 the shared client ────────────────────────────────────────────────────

def test_the_three_argument_form_is_as_it_was(tmp_path):
    out = client(tmp_path, "OUT.got = await callAppAPI('gioianie', 'phase1/consolidate', { a: 1 });")
    (s,) = out["seen"]
    assert out["got"] == {"ok": True}
    assert (s["url"], s["method"], s["body"]) == ("https://api.test/v1/gioianie/phase1/consolidate", "POST", '{"a":1}')
    assert s["headers"]["Content-Type"] == "application/json" and s["headers"]["Authorization"] == "Bearer tok"
    assert s["headers"]["X-Request-Id"] and s["headers"]["Idempotency-Key"]


def test_a_version_a_get_a_form_and_a_reply_that_is_not_json(tmp_path):
    out = client(tmp_path, """
      await callAppAPI('corres', 'examples', null, { version: 'v3', method: 'GET' });
      await callAppAPI('corres', 'runs/upload', new FormData(), { version: 'v3', form: true });
      await callAppAPI('corres', 'runs/r/checks/request', undefined, { version: 'v3' });
      await callAppAPI('account', '', null, { method: 'GET' });
      REPLY = () => [200, 'plain words']; OUT.text = await callAppAPI('corres', 'x', null, { version: 'v3', method: 'GET' });
      OUT.raw = await (await callAppAPI('corres', 'x', null, { version: 'v3', method: 'GET', raw: true })).text();""")
    get, form, empty, account = out["seen"][:4]
    assert get["url"] == "https://api.test/v3/corres/examples" and get["method"] == "GET" and get["body"] is None
    assert "Idempotency-Key" not in get["headers"] and "Content-Type" not in get["headers"] and get["headers"]["X-Request-Id"]
    assert form["body"] == "FORM" and "Content-Type" not in form["headers"] and form["headers"]["Idempotency-Key"]
    assert empty["method"] == "POST" and empty["body"] is None and "Content-Type" not in empty["headers"]
    assert account["url"] == "https://api.test/v1/account"
    assert out["text"] == out["raw"] == "plain words"
    ids = [s["headers"]["X-Request-Id"] for s in out["seen"]]
    assert len(set(ids)) == len(ids)


def test_the_errors_a_page_reads(tmp_path):
    out = client(tmp_path, """
      const get = () => callAppAPI('corres', 'x', null, { version: 'v3', method: 'GET' });
      const as = (status, body) => { REPLY = () => [status, JSON.stringify(body)]; return caught(get); };
      OUT.coded = await as(422, { detail: { code: 'unanswered', message: 'Say where.', unanswered: ['Say where.'] } });
      OUT.sentence = await as(409, { detail: 'This item comes after the chance check.' });
      OUT.framework = await as(404, { detail: 'Not Found' });
      OUT.server = await as(500, { detail: { code: 'boom', message: 'Traceback in engine.py' } });
      OUT.rate = await as(429, { detail: { code: 'rate_limit_exceeded', message: 'x' } });""")
    assert out["coded"]["message"] == "Say where." and out["coded"]["code"] == "unanswered" and out["coded"]["status"] == 422
    assert out["coded"]["detail"]["unanswered"] == ["Say where."]
    # CorRes's API sends most of its sentences as the whole detail
    assert out["sentence"]["message"] == out["sentence"]["detail"] == "This item comes after the chance check."
    assert out["sentence"]["status"] == 409
    assert out["framework"]["message"] != "Not Found" and out["framework"]["status"] == 404
    assert "Traceback" not in out["server"]["message"] and "info@ebono.au" in out["server"]["message"]
    assert out["rate"]["message"].startswith("CorRes couldn't carry on")


def test_a_401_goes_to_sign_in_and_the_terms_are_asked_once(tmp_path):
    out = client(tmp_path, """
      window.signIn = async () => { OUT.signin = (OUT.signin || 0) + 1; };
      REPLY = () => [401, JSON.stringify({ detail: { code: 'unauthenticated', message: 'Sign in to use this.' } })];
      OUT.out = await caught(() => callAppAPI('corres', 'x', null, { version: 'v3', method: 'GET' }));
      let owed = true; window.ArtieMetering = { observeResponse() {}, projectId: () => null, requireTerms: async () => { OUT.terms = (OUT.terms || 0) + 1; owed = false; return true; } };
      REPLY = () => owed ? [403, JSON.stringify({ detail: { code: 'terms_required', message: 't' } })] : [200, '{"ok":1}'];
      OUT.after = await callAppAPI('corres', 'runs/upload', new FormData(), { version: 'v3', form: true });""")
    assert out["signin"] == 1 and out["out"]["code"] == "unauthenticated" and out["out"]["message"] == "Sign in to use this."
    assert out["terms"] == 1 and out["after"] == {"ok": 1} and out["seen"][-1]["body"] == "FORM"


def test_poll_task_takes_the_version_and_waits_for_the_page(tmp_path):
    out = client(tmp_path, """
      let n = 0; const order = OUT.order = [];
      REPLY = () => [200, JSON.stringify(++n < 2 ? { state: 'running', progress: n } : { state: 'succeeded', progress: n, result: 'R' })];
      OUT.got = await pollTask('corres', 't1', { version: 'v3', intervalMs: 5, onProgress: async (p) => { await new Promise((r) => setTimeout(r, 20)); order.push(p); } });
      order.push('done');
      n = 5; await pollTask('gioianie', 't2', { intervalMs: 5 });""")
    assert out["got"] == "R" and out["order"] == [1, 2, "done"]
    assert out["seen"][0]["url"] == "https://api.test/v3/corres/tasks/t1"
    assert out["seen"][-1]["url"] == "https://api.test/v1/gioianie/tasks/t2"


# ── 2 CorRes has no client of its own ──────────────────────────────────────

def test_trial_js_defines_no_call_and_no_fetch():
    js = code_only(text("apps/corres/trial.js"))
    assert not re.search(r"function call\b|\bcall\s*=|(?<![\w.])call\(", js)
    assert "fetch(" not in js
    assert "const api = (method, path, body, more) => callAppAPI('corres', path, body, { version: 'v3', method, ...more });" in js


def test_signed_out_nothing_is_asked_so_no_one_is_sent_away(tmp_path):
    body = {"run": BODIES["counts"]["run"]}
    before = "window.getToken = async () => TOKEN; let GONE = 0; window.signIn = async () => { GONE++; }; const ASKED = []; answer = (m, p) => { ASKED.push(p); return p === '/examples' ? [401, { detail: { code: 'unauthenticated', message: 'Sign in' } }] : null; };"
    after = "OUT.asked = ASKED; OUT.gone = GONE; OUT.box = q('#tr-examples').textContent;"
    out = page(tmp_path, body, before="const TOKEN = null;" + before, after=after)
    assert out["asked"] == [] and out["gone"] == 0 and out["box"] == ""


def test_the_download_and_the_feedback_go_through_it(tmp_path):
    body = BODIES["counts"]
    out = page(tmp_path, body, before="""
      URL.createObjectURL = () => 'blob:x'; URL.revokeObjectURL = () => {}; HTMLAnchorElement.prototype.click = function () { OUT.name = this.download; };
      answer = (m, p) => /export\\/whole$/.test(p) ? [200, { zip: 1 }] : p === '/v1/account/feedback' ? [200, {}] : null;""", after="""
      q('#p7-whole').onclick({ preventDefault() {} }); await wait(100);
      const f = q('#p5 .tr-feedback') || q('.tr-feedback'); f.querySelector('textarea').value = 'Good.'; f.querySelector('button').click(); await wait(100);
      OUT.said = f.querySelector('.saved').textContent;""")
    assert out["name"] == f"corres_{body['run']['run_id']}_whole.zip"
    assert out["sent"][-1][0] == "/v1/account/feedback" and out["sent"][-1][1]["text"] == "Good." and out["said"] == "Sent. Thank you."


# ── 3 one way to follow a run ──────────────────────────────────────────────

def routine(js, name):
    a = js.index(f"  async function {name}(")
    return js[a:js.index("\n  }\n", a)]


@pytest.mark.parametrize("name", ("runMain", "runVariation", "runStep2Variation", "runItem"))
def test_each_routine_uses_the_one(name):
    body = routine(code_only(text("apps/corres/trial.js")), name)
    assert body.count("startAndFollow({") == 1
    assert "pollTask" not in body and "progressStart" not in body and "progressEnd" not in body


def test_there_is_one_poller_and_wait_task_is_gone():
    js = code_only(text("apps/corres/trial.js"))
    assert "waitTask" not in js and js.count("pollTask(") == 1
    assert "intervalMs: 1500" in routine(js, "startAndFollow")


CONFIRM = """
  let n = 0; answer = (m, p) => /upload$/.test(p) ? [200, B.run] : /confirm$/.test(p) ? [200, { task_id: 't1' }]
    : p === '/tasks/t1' ? [200, TASKS[Math.min(n++, TASKS.length - 1)]]
    : p === '/runs/' + B.run.run_id ? [200, { ...B.run, running: n < TASKS.length ? { line: 'Splitting the corpus' } : null }] : null;"""
START = """
  Object.defineProperty(q('#tr-file'), 'files', { value: [new File(['a'], 'a.csv')] });
  q('#tr-upload').onsubmit(new Event('submit')); await wait(200); q('#p3-go').click(); await wait(250);
  OUT.progress = q('#tr-progress').textContent; OUT.waiting = (q('#artie-waiting') || {}).textContent; await wait(1700);
  OUT.stop = q('#tr-stop').textContent; OUT.report = !!q('.tr-stop-report'); OUT.ready = q('#tr-ready').textContent; OUT.left = q('#tr-progress').hidden; OUT.still = !!q('#artie-waiting');"""


def main_run(tmp_path, tasks):
    # No first view: it is drawn on a canvas, which jsdom does not have.
    body = {**BODIES["counts"], "run": {**BODIES["counts"]["run"], "first_view": None}}
    return page(tmp_path, body, before=f"const TASKS = {json.dumps(tasks)};" + CONFIRM, after=START)


def test_a_main_run_is_followed_to_its_frames(tmp_path):
    out = main_run(tmp_path, [{"state": "running", "progress": {"waiting": "CorRes is waiting its turn."}}, {"state": "succeeded", "result": {}}])
    assert "Running: the main run" in out["progress"] and "Splitting the corpus" in out["progress"]
    assert out["waiting"] == "CorRes is waiting its turn." and not out["still"]       # the server's line, while held
    assert out["ready"] == "Your frames are ready" and out["left"] and out["stop"] == ""


@pytest.mark.parametrize("state", ("failed", "cancelled"))
def test_a_main_run_that_stops_says_the_servers_line_and_offers_the_report(tmp_path, state):
    out = main_run(tmp_path, [{"state": state, "error": {"code": "x", "plain": "CorRes stopped before its frames."}}])
    assert out["stop"].startswith("CorRes stopped before its frames. Details are in the reviewer's report.")
    assert out["report"] and out["left"] and out["ready"] != "Your frames are ready"


def test_a_variation_refused_at_the_start_leaves_no_progress_line(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="const STATE = {};" + VARIATION + """
      const was = answer; answer = (m, p, b) => /variations$/.test(p) ? [409, { detail: 'Another run is going.' }] : was(m, p, b);""",
               after=GROUPS + "OUT.left = q('#tr-progress').hidden;")
    assert out["stop"] == "Another run is going." and out["left"] and out["held"]
