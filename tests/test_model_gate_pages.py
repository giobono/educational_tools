"""
The model gate, the pages' half (D2Dev's brief to D1Dev of 2 Jan 2027,
carrying OD's brief of that day, ebono_governance #167, §1):

  1  CorRes page 3: where the data came from, and the confirmation;
  2  pluralitie: the offer (25a) before the first draft, and the line for the
     MARPOR sample (25c);
  3  gioianie (both phases) and sanzognie: the source, the confirmation and the
     yes at upload, one corpus id for one set, and nothing sent without the yes.

Each runs the real page in Node with jsdom against a fake API, as
test_merge_build_step_2 does (see it for how to install jsdom), and skips where
either is missing. The fake gate below answers as artie's `model-gate` branch
does (`services/model_gate.py` at aeb008a). The MARPOR sample is tested by its
key alone: no row of it is read.
"""
import json
import re
import subprocess

import pytest

from tests.test_merge_build_step_0 import text
from tests.test_merge_build_step_2 import node

W = {
    "25a": {"text": "ROW 25a", "options": {"results": "Use the guide", "none": "Continue without it"}},
    "25b": {"text": "ROW 25b", "options": {"data": "Allow", "results": "Don't allow"}, "default": "results"},
    "25b:gioianie": {"text": "ROW gioianie", "options": {"data": "Allow", "results": "Don't allow"}, "default": "results"},
    "25b:sanzognie": {"text": "ROW sanzognie", "options": {"data": "Allow", "results": "Don't allow"}, "default": "results"},
    "25c": "ROW 25c",
}
DRIVER = """
const { JSDOM, VirtualConsole } = require('jsdom');
const errors = [], vc = new VirtualConsole();
vc.on('jsdomError', (e) => { const t = String((e.detail && e.detail.stack) || e.message); if (!/Not implemented/.test(t)) errors.push(t); });
const dom = new JSDOM(require('fs').readFileSync(process.argv[1], 'utf8'), {
  url: 'http://localhost/' + process.argv[2], runScripts: 'dangerously', virtualConsole: vc,
  beforeParse(w) {
    w.Response = Response; w.TextEncoder = TextEncoder; w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {};
    Object.defineProperty(w, 'crypto', { value: require('crypto').webcrypto });
    w.File = File; w.structuredClone = structuredClone;
  } });
dom.window.DONE.then((out) => { if (errors.length) out.error = errors.join('; '); process.stdout.write(JSON.stringify(out), () => process.exit(0)); });
"""
GATE = """
const W = %s, UNDER = { 'sample:marpor': 'results' }, RANK = ['none', 'results', 'data'];
const CHOICES = {}, CHOSEN = [], SENT = [], ASKED = [], OUT = {};
let STOPPED = false, api = () => null;
window.CORRES_CONFIG = { apiBase: 'https://api.test' }; window.APPS_ENABLED = {}; window.enforceAppActive = () => {};
window.ArtieMetering = { handled: () => false, observeResponse() {}, projectId: () => null, refresh: async () => {}, conceptNotice() {} };
function gateOf(key, app) {
  const mine = CHOICES[key] || 'none', under = UNDER[key];
  const answer = STOPPED ? 'none' : RANK[Math.min(RANK.indexOf(mine), RANK.indexOf(under || 'data'))];
  let next = mine === 'none' ? '25a' : under ? '25c' : mine === 'results' ? '25b' : null;
  if ((next === '25a' || next === '25b') && W['25b:' + app]) next = '25b:' + app;
  return { dataset: key, answer, undertaking: under || null, choice: mine, stopped: STOPPED,
           next: mine === 'none' ? '25a' : under ? '25c' : mine === 'results' ? '25b' : null, words: next ? { [next]: W[next] } : {} };
}
const refuse = (key, reads) => [403, { detail: { code: 'model_not_allowed_for_dataset', reason: 'r', dataset: key, reads, next: gateOf(key).next } }];
window.fetch = async (url, opt) => {
  const u = new URL(url, 'http://localhost/'), method = (opt || {}).method || 'GET', body = opt && opt.body ? JSON.parse(opt.body) : null;
  let a = null;
  if (u.pathname === '/v1/models/answer') {
    ASKED.push(u.search);
    a = [200, gateOf(u.searchParams.get('dataset') || 'corpus:' + u.searchParams.get('corpus_id'), u.searchParams.get('app'))];
  } else if (u.pathname === '/v1/models/choice') {
    CHOSEN.push(body);
    if (body.source && body.confirmed !== true) a = [422, { detail: { code: 'unanswered', message: 'ROW 28' } }];
    else { const key = body.dataset || 'corpus:' + body.corpus_id; CHOICES[key] = body.reading; a = [200, gateOf(key, body.app)]; }
  } else { if (method === 'POST') SENT.push([u.pathname, body]); a = api(method, u.pathname, body) || [404, { detail: { code: 'none', message: 'none ' + u.pathname } }]; }
  return new Response(JSON.stringify(a[1]), { status: a[0], headers: { 'Content-Type': 'application/json' } });
};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const q = (s) => document.querySelector(s), qa = (s) => Array.from(document.querySelectorAll(s));
const press = (label) => { const b = qa('button').find((x) => x.textContent === label); if (!b) throw new Error('no button: ' + label); b.click(); };
const has = (label) => qa('button').some((x) => x.textContent === label && !x.disabled);
window.addEventListener('unhandledrejection', (e) => { OUT.error = String(e.reason && e.reason.stack || e.reason); });
""" % json.dumps(W)


def run(tmp_path, rel, after, *, before="", search="", own=""):
    """Run a real page with the shared scripts it loads, then `after`."""
    exe = node()
    src = text(rel)
    script = lambda s: "<script>" + s.replace("</script", "<\\/script") + "</script>"
    inline = max(re.findall(r"<script>(.*?)</script>", src, re.S), key=len) if not own else text(own)
    body = re.sub(r"<script\b[^>]*>.*?</script>", "", src[src.index("<body>") + 6:src.index("</body>")], flags=re.S)
    shared = [text(p) for p in ("edu_common.js", "apps/common/user_log.js", "apps/common/model_choice.js")]
    assert "/apps/common/model_choice.js" in src and "/apps/common/user_log.js" in src
    html = ("<!doctype html><meta charset='utf-8'><body>" + body + script(GATE + before) + "".join(map(script, shared)) + script(inline)
            + script("window.DONE = (async () => { try { await wait(60);" + after
                     + "} catch (e) { OUT.error = String(e && e.stack || e); } OUT.sent = SENT; OUT.chosen = CHOSEN; OUT.asked = ASKED; return OUT; })();"))
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    r = subprocess.run([exe, "-e", DRIVER, str(f), search], capture_output=True, timeout=40)
    assert r.stdout, r.stderr.decode("utf-8", "replace")[-1500:]
    out = json.loads(r.stdout.decode("utf-8"))
    assert "error" not in out, out["error"]
    return out


# ── 1 CorRes page 3 (the run itself: test_merge_build_step_2, the refused run) ──

def test_ads_rows_27_and_27a_word_for_word():
    js = text("apps/common/model_choice.js")
    for words in ("'Where did this data come from?'", "'My own'", "\"Another academic's\"", "'Licensed from a rights holder'",
                  "'I confirm I have the right to analyse this data.'"):
        assert words in js, words
    assert "checked/>" not in js and " checked " not in js.split("const sourceFields")[1].split("function sourceOf")[0]


def test_no_page_keeps_its_own_copy_of_the_platforms_rows():
    for rel in ("apps/common/model_choice.js", "apps/pluralitie/pluralitie.js", "apps/gioianie/index.html",
                "apps/gioianie/gioianie_iterate.html", "apps/sanzognie/index.html", "apps/corres/trial.js"):
        src = text(rel)
        for words in ("Use the guide", "Continue without it", "Allow this for", "called through Ebono", "manifesto-project"):
            assert words not in src, (rel, words)
        assert "model_not_available_for_dataset" not in src and "model_use" not in src, rel


# ── 2 pluralitie ───────────────────────────────────────────────────────────

def session(dataset):
    frame = {"id": "F1", "name": "Frame A", "documents_with_a_member_concept": 10, "share_of_corpus": 0.5,
             "documents_with_no_member_concept_of_another_frame": 4, "pairs_above_expectation": [], "typical_documents": [],
             "meets_other_frames": [], "members": [{"concept": "c1", "class": "distinguishing", "documents": 9,
                                                    "share_of_corpus": 0.4, "towards": None}]}
    return {"session_id": "pls_0", "dataset": dataset, "source": {"kind": "corres_run", "run_id": "r1"}, "drafts": None, "model": None,
            "evidence": {"run_id": "r1", "corpus": "C", "documents": 20, "concepts": 1, "checks_done": [], "frames": [frame], "unplaced": []},
            "frames": {"F1": {"name": "Frame A", "definition": None, "accepted": [], "conversation": []}}}


def pl(tmp_path, dataset, after, before="", key=None):
    api = "const S = %s, KEY = %s;" % (json.dumps(session(dataset)), json.dumps(key or dataset)) + """
      api = (m, p, b) => {
        if (p === '/v1/pluralitie/sessions/pls_0') return [200, S];
        if (/\\/accept$/.test(p)) { S.frames[b.frame_id].definition = { name: b.name, definition: b.definition, by: b.by }; return [200, S]; }
        if (/frames\\/(define|discuss)$/.test(p)) { if (gateOf(KEY).answer === 'none') return refuse(KEY, 'results'); return [202, { task_id: 't' }]; }
        if (/tasks\\/t$/.test(p)) { S.drafts = { F1: { discussion: 'DISCUSSED' } }; S.frames.F1.definition = { name: 'N', definition: 'D', by: 'model draft' }; return [200, { state: 'succeeded', result: {} }]; }
        return null; };
      const shown = (id) => q('#' + id).style.display !== 'none';
      const acts = () => [shown('pl-define-btn'), qa('.pl-send').length]; """ + before
    return run(tmp_path, "apps/pluralitie/index.html", after, before=api, search="?session=pls_0", own="apps/pluralitie/pluralitie.js")


def test_the_offer_is_shown_before_the_first_draft_and_taken_up(tmp_path):
    out = pl(tmp_path, "upload:abc", """
      OUT.guide = q('#pl-guide').textContent; OUT.before = acts(); OUT.frames = shown('card-frames');
      press('Use the guide'); await wait(60); OUT.after = acts(); OUT.left = q('#pl-guide').textContent;
      q('#pl-define-btn').click(); await wait(150); OUT.drafted = q('#pl-frames').textContent; OUT.say = acts();""")
    assert "ROW 25a" in out["guide"] and out["before"] == [False, 0] and out["frames"] is False
    assert out["chosen"] == [{"dataset": "upload:abc", "reading": "results", "app": "pluralitie"}]
    assert out["after"] == [True, 0] and out["left"] == ""        # 25b is never shown here
    assert [s[0] for s in out["sent"]] == ["/v1/pluralitie/frames/define"]
    assert "DISCUSSED" in out["drafted"] and out["say"] == [True, 1]


def test_continuing_without_it_leaves_the_researchers_own_writing(tmp_path):
    out = pl(tmp_path, "upload:abc", """
      press('Continue without it'); await wait(60); OUT.acts = acts(); OUT.open = q('.pl-edit').open;
      OUT.convo = /Conversation/.test(q('#pl-frames').textContent); OUT.pressed = q('[data-reading="none"]').getAttribute('aria-pressed');
      q('.pl-edit-def').value = 'Mine.'; q('.pl-save').click(); await wait(60);
      OUT.mine = q('.pl-definition').textContent; OUT.still = acts(); OUT.exp = shown('card-export'); OUT.can = has('Use the guide');""")
    assert out["acts"] == [False, 0] and out["open"] and not out["convo"] and out["pressed"] == "true"
    assert out["chosen"][0]["reading"] == "none"
    assert out["mine"] == "Mine." and out["still"] == [False, 0] and out["exp"] and out["can"]
    assert [s[0] for s in out["sent"]] == ["/v1/pluralitie/sessions/pls_0/accept"]


def test_the_marpor_sample_gets_its_line_and_keeps_the_guide(tmp_path):
    out = pl(tmp_path, "sample:marpor", """
      press('Use the guide'); await wait(60); OUT.guide = q('#pl-guide').textContent; OUT.buttons = qa('#pl-guide button').length; OUT.acts = acts();""")
    assert out["guide"] == "ROW 25c" and out["buttons"] == 0 and out["acts"] == [True, 0]


def test_a_refusal_shows_the_question_and_the_act_comes_back(tmp_path):
    # A session that names no dataset: the refusal names it.
    out = pl(tmp_path, None, """
      OUT.asked0 = ASKED.length; OUT.offered = acts(); q('#pl-define-btn').click(); await wait(80);
      OUT.guide = q('#pl-guide').textContent; OUT.acts = acts(); press('Use the guide'); await wait(60); OUT.after = acts();""", key="upload:old")
    assert out["asked0"] == 0 and out["offered"] == [True, 0]
    assert "ROW 25a" in out["guide"] and out["acts"] == [False, 0] and out["after"] == [True, 0]
    assert out["chosen"][0]["dataset"] == "upload:old"


def test_a_refused_message_is_not_lost(tmp_path):
    out = pl(tmp_path, "upload:abc", """
      CHOICES['upload:abc'] = 'none'; q('.pl-message').value = 'What I found.'; q('.pl-send').click(); await wait(80);
      OUT.boxes = qa('.pl-message').length; press('Use the guide'); await wait(60); OUT.kept = q('.pl-message').value;""",
             before="CHOICES['upload:abc'] = 'results'; S.drafts = { F1: { discussion: 'd' } }; S.frames.F1.definition = { name: 'N', definition: 'D', by: 'model draft' };")
    assert out["boxes"] == 0 and out["kept"] == "What I found."


def test_an_analysis_with_no_dataset_at_all_says_so(tmp_path):
    out = pl(tmp_path, None, "q('#pl-define-btn').click(); await wait(80); OUT.guide = q('#pl-guide').textContent; OUT.acts = acts(); OUT.write = qa('.pl-save').length;",
             before="const was = api; api = (m, p, b) => /define$/.test(p) ? [403, { detail: { code: 'model_not_allowed_for_dataset', reason: 'r', dataset: null, reads: 'results', next: null } }] : was(m, p, b);")
    assert "can't tell which dataset" in out["guide"] and out["acts"] == [False, 0] and out["write"] == 1


def test_a_dataset_stopped_on_notice_offers_no_model_act(tmp_path):
    out = pl(tmp_path, "upload:abc", "OUT.guide = q('#pl-guide').textContent; OUT.acts = acts(); OUT.write = qa('.pl-save').length;",
             before="STOPPED = true; CHOICES['upload:abc'] = 'results';")
    assert "not available for this dataset" in out["guide"] and out["acts"] == [False, 0] and out["write"] == 1


# ── 3 gioianie and sanzognie ───────────────────────────────────────────────

DOCS = "const doc = (n, t) => new File([t || ('text of ' + n)], n);"
CSV = "new File(['Concept_ID,Term,Definition\\n1,access,d\\n2,supply,d\\n'], 't.csv')"
TASK = {
    "gioianie": {"concepts": [], "provenance": {}},
    "iterate": {"results": [], "provenance": {}},
    "sanzognie": {"rows": [], "provenance": {"left_out": [{"doc_id": "DOC001_a", "code": "coding_too_long"}]}},
}
PAGES = {
    "gioianie": ("apps/gioianie/index.html", "gioianie", "/v1/gioianie/phase1/consolidate",
                 "await handleFile(0, doc('a.txt')); await handleFile(1, doc('b.txt')); await wait(80);",
                 "await handleFile(2, doc('c.txt')); await wait(80);"),
    "iterate": ("apps/gioianie/gioianie_iterate.html", "gioianie", "/v1/gioianie/phase2/saturation-check",
                "typology = [{ term: 'access', definition: 'd' }]; addDocFile(doc('a.txt')); addDocFile(doc('b.txt')); await wait(100);",
                "addDocFile(doc('c.txt')); await wait(100);"),
    "sanzognie": ("apps/sanzognie/index.html", "sanzognie", "/v1/sanzognie/phase3/code-documents",
                  "typology = [{ term: 'access', definition: 'd' }]; addFiles([doc('a.txt'), doc('b.txt')]); await wait(80);",
                  "addFiles([doc('c.txt')]); await wait(80);"),
}
API = DOCS + """
  const RESULT = %s;
  URL.createObjectURL = () => 'blob:x'; URL.revokeObjectURL = () => {};
  api = (m, p, b) => m === 'POST' && b && b.corpus
    ? (gateOf('corpus:' + b.corpus.corpus_id).answer === 'data' ? [202, { task_id: 't' }] : refuse('corpus:' + b.corpus.corpus_id, 'data'))
    : /tasks\\/t$/.test(p) ? [200, { state: 'succeeded', result: RESULT }] : null;
  const box = () => q('#model-yes').textContent;
  const go = async () => { q('#run-btn').click(); await wait(150); };
  const say = (kind) => { q('#model-yes input[value=' + kind + ']').click(); q('#model-yes .ds-confirmed').click(); };
"""


def up(tmp_path, name, after, before=""):
    rel, _, _, load, more = PAGES[name]
    return run(tmp_path, rel, after.replace("LOAD;", load).replace("MORE;", more), before=API % json.dumps(TASK[name]) + before)


@pytest.mark.parametrize("name", list(PAGES))
def test_the_questions_are_asked_at_upload_and_the_yes_lets_the_run_go(tmp_path, name):
    _, app, route, _, _ = PAGES[name]
    out = up(tmp_path, name, """LOAD; OUT.box = box(); OUT.ticked = qa('#model-yes input:checked').length; OUT.early = has('Allow');
      await go(); OUT.unasked = SENT.length; OUT.said = q('.mc-said').textContent;
      q('#model-yes input[value=own]').click(); OUT.half = has('Allow'); q('#model-yes .ds-confirmed').click();
      press('Allow'); await wait(60); OUT.yes = box(); await go(); OUT.err = q('#error-display').textContent;""")
    assert "Where did this data come from?" in out["box"] and f"ROW {app}" in out["box"]
    assert out["ticked"] == 0 and not out["early"] and not out["half"]      # no default, and both are needed
    assert out["unasked"] == 0 and "Your documents have not been sent." in out["said"]
    (choice,) = out["chosen"]
    assert choice == {"corpus_id": choice["corpus_id"], "app": app, "reading": "data", "source": "own", "confirmed": True}
    assert "You have allowed" in out["yes"] and out["err"] == ""
    (sent,) = [s for s in out["sent"] if s[0] == route]
    assert sent[1]["corpus"]["corpus_id"] == choice["corpus_id"] and re.fullmatch(app + "-[0-9a-f]{32}", choice["corpus_id"])


@pytest.mark.parametrize("name", list(PAGES))
def test_after_dont_allow_nothing_is_sent(tmp_path, name):
    out = up(tmp_path, name, "LOAD; say('licensed'); press(\"Don't allow\"); await wait(60); OUT.said = q('.mc-said').textContent; await go(); OUT.run = q('#run-btn').disabled;")
    assert out["chosen"][0]["reading"] == "results" and out["chosen"][0]["source"] == "licensed"
    assert out["sent"] == [] and "can't run on them without your yes" in out["said"]
    assert out["run"] is False                            # the researcher can still change their mind


@pytest.mark.parametrize("name", list(PAGES))
def test_another_set_is_another_dataset_and_is_asked_afresh(tmp_path, name):
    out = up(tmp_path, name, "LOAD; say('own'); press('Allow'); await wait(60); MORE; OUT.box = box(); await go();")
    assert "Where did this data come from?" in out["box"] and out["sent"] == []


@pytest.mark.parametrize("name", list(PAGES))
def test_the_yes_can_be_withdrawn(tmp_path, name):
    out = up(tmp_path, name, "LOAD; say('own'); press('Allow'); await wait(60); press('Stop allowing this'); await wait(60); await go(); OUT.box = box();")
    assert [c["reading"] for c in out["chosen"]] == ["data", "results"] and out["sent"] == []
    assert "Where did this data come from?" in out["box"]


@pytest.mark.parametrize("name", list(PAGES))
def test_a_refusal_from_the_route_shows_the_question_again(tmp_path, name):
    out = up(tmp_path, name, "LOAD; say('own'); press('Allow'); await wait(60); for (const k in CHOICES) CHOICES[k] = 'none'; await go(); await wait(60); OUT.box = box(); OUT.err = q('#error-display').textContent; OUT.run = q('#run-btn').disabled;")
    assert "Where did this data come from?" in out["box"] and out["err"] == "" and out["run"] is False


def test_a_double_press_starts_one_run(tmp_path):
    out = up(tmp_path, "gioianie", "LOAD; say('own'); press('Allow'); await wait(60); q('#run-btn').click(); q('#run-btn').click(); await wait(200);")
    assert len(out["sent"]) == 1


def test_sanzognie_keeps_one_id_across_a_retry_and_a_resume(tmp_path):
    out = up(tmp_path, "sanzognie", """LOAD; say('own'); press('Allow'); await wait(60); await go(); q('#sz-retry').click(); await wait(150);
      q('#corpus-clear-btn').click(); await wait(40); OUT.cleared = box();
      addFiles([doc('b.txt'), doc('a.txt')]); priorRows = { 'a.txt': { docId: 'DOC001_a', docName: 'a.txt', scores: {}, lowConf: [] } };
      await wait(80); OUT.again = box(); await go();""")
    runs = [s[1]["corpus"] for s in out["sent"]]
    assert [len(c["documents"]) for c in runs] == [2, 1, 1]
    assert len({c["corpus_id"] for c in runs}) == 1 and len(out["chosen"]) == 1
    assert out["cleared"] == "" and "You have allowed" in out["again"]


def test_phase_2_forgets_a_document_that_is_removed(tmp_path):
    out = up(tmp_path, "iterate", "LOAD; const a = ASKED.length; q('.slot-clear').click(); await wait(80); OUT.more = ASKED.length - a; OUT.note = q('#doc-count-note').textContent;")
    assert out["more"] == 1 and out["note"] == "1 document loaded"
