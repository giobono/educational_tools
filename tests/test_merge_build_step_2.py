"""
The merge build, step 2, the educational_tools half (D2Dev's brief to D1Dev of
31 Dec 2026, carrying OD's brief to D2Dev of that day, v1.1, §2), in the words
AD ruled on (AD's note of 31 Dec 2026, ebono_governance #156, §2):

  1  the six plain tables on Your frames;
  2  the emphasis threshold, sent to `readings` and recorded as a choice;
  3  the two new variations: any mention, and the number of groups;
  4  the exploratory line over every section that shows the results;
  5  the note on the download's readings/ folder.

The page tests run the real page (index.html and trial.js) in Node with jsdom,
the API replaced by bodies D2Dev's own engine produced at artie 21c7d6f from
planted corpora (tests/fixtures/corres_readings_21c7d6f.json: nothing in them
is a person's data). They skip where Node or jsdom is missing. jsdom is not a
dependency of this repository: `npm install --prefix <folder> jsdom` anywhere
outside it, then run with NODE_PATH=<folder>/node_modules.
"""
import json
import re
import shutil
import subprocess
from functools import lru_cache

import pytest

from tests.test_merge_build_step_0 import ROOT, code_only, text

BODIES = json.loads((ROOT / "tests/fixtures/corres_readings_21c7d6f.json").read_text(encoding="utf-8"))
DRIVER = """
const { JSDOM, VirtualConsole } = require('jsdom');
const [file, search] = process.argv.slice(1);
const errors = [], vc = new VirtualConsole();
vc.on('jsdomError', (e) => errors.push(String((e.detail && e.detail.stack) || e.message)));
const dom = new JSDOM(require('fs').readFileSync(file, 'utf8'), {
  url: 'http://localhost/' + search, runScripts: 'dangerously', virtualConsole: vc,
  beforeParse(w) {
    w.Response = Response; w.fetch = () => {}; w.scrollTo = () => {}; w.Element.prototype.scrollIntoView = () => {};
    if (!w.crypto || !w.crypto.randomUUID) Object.defineProperty(w, 'crypto', { value: require('crypto').webcrypto });
  } });
dom.window.DONE.then((out) => { if (errors.length) out.error = errors.join('; '); process.stdout.write(JSON.stringify(out), () => process.exit(0)); });
"""


@lru_cache
def node():
    exe = shutil.which("node")
    if not exe or subprocess.run([exe, "-e", "require('jsdom')"], capture_output=True).returncode:
        pytest.skip("Node with jsdom is not on this machine")
    return exe


HARNESS = """
const B = %s, SENT = [], OUT = {};
let answer = (method, path, body) => null;
window.CORRES_CONFIG = { apiBase: 'https://api.test' };
window.fetch = async (url, opt) => {
  const path = String(url).replace('https://api.test', '').replace('/v3/corres', ''), method = (opt || {}).method || 'GET';
  const body = opt && typeof opt.body === 'string' ? JSON.parse(opt.body) : null;
  if (method === 'POST') SENT.push([path, body]);
  let a = answer(method, path, body);
  if (!a && path === `/runs/${B.run.run_id}`) a = [200, B.run];
  if (!a && path === `/runs/${B.run.run_id}/frames`) a = [200, B.frames];
  if (!a && path === `/runs/${B.run.run_id}/readings`) a = [200, B.readings];
  if (!a) a = path === '/examples' ? [200, []] : [404, { detail: 'none: ' + path }];
  return new Response(JSON.stringify(a[1]), { status: a[0], headers: { 'Content-Type': 'application/json' } });
};
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const q = (s) => document.querySelector(s), qa = (s) => Array.from(document.querySelectorAll(s));
const tables = () => qa('#p5-readings table').map((t) => Array.from(t.rows).map((r) => Array.from(r.cells).map((c) => c.textContent)));
window.addEventListener('error', (e) => { OUT.error = String(e.message); });
window.addEventListener('unhandledrejection', (e) => { OUT.error = String(e.reason); });
"""


def page(tmp_path, body, before="", after=""):
    """Run the CorRes page on one run, then `after`, which fills OUT."""
    exe = node()
    src = text("apps/corres/index.html")
    main = src[src.index("<header class=\"tr-head\""):src.index("<script src=\"trial.js")]
    script = lambda s: "<script>" + s.replace("</script", "<\\/script") + "</script>"
    html = ("<!doctype html><meta charset='utf-8'><body>" + main + script(HARNESS % json.dumps(body) + before)
            + script(text("edu_common.js")) + script(text("apps/common/model_choice.js")) + script(text("apps/corres/glossary.js")) + script(text("apps/corres/trial.js"))
            + script("window.DONE = (async () => { try { await wait(100);" + after
                     + "} catch (e) { OUT.error = String(e && e.stack || e); } OUT.sent = SENT; return OUT; })();"))
    f = tmp_path / "page.html"
    f.write_text(html, encoding="utf-8")
    r = subprocess.run([exe, "-e", DRIVER, str(f), "?run=" + body["run"]["run_id"] if body.get("frames") else ""],
                       capture_output=True, timeout=40)
    assert r.stdout, r.stderr.decode("utf-8", "replace")[-1500:]
    out = json.loads(r.stdout.decode("utf-8"))
    assert "error" not in out, out["error"]
    return out


SHOWN = "OUT.tables = tables(); OUT.text = q('#p5-readings').textContent; OUT.lines = qa('#p5-readings .tr-exploratory').map((x) => x.textContent); OUT.dl = !q('#p7-readings').hidden;"


# ── 1, 4 and 5: the tables, the line and the download ──────────────────────

def test_the_six_tables_on_your_frames(tmp_path):
    out = page(tmp_path, BODIES["counts"], after=SHOWN)
    values, frames, configs, cross, common, compared = out["tables"]
    assert values[1][1] == ("strong presence: above half the declared scale (ratings), "
                            "or above half the mean non-zero value (counts)")
    assert values[2] == ["Number of groups", "2", "chosen by the method"]
    assert values[3] == ["Emphasis threshold", "0.95", "provisional default"]
    p = BODIES["counts"]["readings"]["placement"]
    assert frames[0][-1] == "Expected by chance"
    assert frames[1][0] == "Frame A (F1)" and frames[1][5] == str(p["raises_count"]["F1"])
    assert frames[1][6:] == [str(p["emphasis"]["count"]["F1"]), f"{p['emphasis']['chance_count']['F1']:.1f}"]
    assert dict(configs[1:]) == {"Frame A (F1)": "43", "Frame A (F1) and Frame B (F2)": "2", "Frame B (F2)": "39", "neither": "34"}
    assert sum(int(c) for row in cross[1:] for c in row[1:]) == sum(p["configurations"].values())
    assert common[0] == ["Frames", "Holders", "Overlap", "Candidate openings", "The frontier"]
    assert compared[0][1:] == ["Observed", "Random groupings, 95th percentile", "Random groupings, median",
                               "Share of random groupings at or above"]
    assert out["lines"] == ["Exploratory run, not a result of the method."] * 3
    assert "Common ground is wide mention, connected alike in each group. It is not agreement." in out["text"]
    assert "It is not independent confirmation." in out["text"]
    assert "not yet tested: the chance check has not run yet" in out["text"]
    assert out["dl"] and "readings/ folder, with one CSV file for each table" in out["text"]


def test_insufficient_evidence_is_in_words_never_a_blank_or_a_zero(tmp_path):
    out = page(tmp_path, BODIES["short"], after=SHOWN)
    _, frames, configs, _, common, _ = out["tables"]
    f2 = next(r for r in frames if r[0] == "Group F2")
    assert f2[1] == "insufficient evidence: no distinguishing concepts, and 0 diffuse concepts, fewer than 2"
    assert f2[2:] == ["insufficient evidence"] * 6
    assert ["insufficient evidence", "2"] in configs
    pair = next(r for r in common if r[0] == "Frame A (F1) and Group F2")
    assert pair[1] == "Frame A (F1): 58; Group F2: insufficient evidence"
    assert pair[2:] == ["insufficient evidence: a holder set is empty"] * 3
    assert not [c for t in out["tables"] for r in t for c in r[1:] if c.strip() == ""]


def test_with_part_b_off_the_page_says_so_and_shows_the_rest(tmp_path):
    out = page(tmp_path, BODIES["partb_off"], after=SHOWN)
    assert len(out["tables"]) == 3                       # the values, each frame, the configurations
    assert out["tables"][1][1][5] == "58"                # raises still stands
    assert out["text"].count("not available on this server") >= 3
    assert "Part B" not in out["text"]


@pytest.mark.parametrize("name", list(BODIES))
def test_no_internal_name_reaches_the_screen(tmp_path, name):
    # AD's general rules: no step numbers, section numbers or [G]; "block" is "submission".
    said = page(tmp_path, BODIES[name], after=SHOWN)["text"]
    assert not re.search(r"\[[GPL]\]|\bstep \d|\bstop \d|\bB\.\d|\bC\.\d|§|\bblock|\bchance_|undefined|NaN|null", said), said


def test_ads_words_from_the_api_pass_straight_through(tmp_path):
    body = json.loads(json.dumps(BODIES["short"]))
    body["readings"]["values_used"].update(presence_rule="strong presence: above half the declared scale",
                                           number_of_groups_chosen_by="chosen by the method")
    out = page(tmp_path, body, after=SHOWN)
    assert out["tables"][0][1][1] == "strong presence: above half the declared scale"
    assert out["tables"][0][2][2] == "chosen by the method"


@pytest.mark.parametrize("kind,rule", (("rating", "above half the declared scale"), ("count", "above half the mean non-zero value")))
def test_the_rule_that_applies_once_the_api_says_the_data_type(tmp_path, kind, rule):
    body = json.loads(json.dumps(BODIES["counts"]))
    body["readings"]["values_used"]["data_type"] = kind
    assert page(tmp_path, body, after=SHOWN)["tables"][0][1][1] == "strong presence: " + rule


def test_the_slot_for_evenness(tmp_path):
    out = page(tmp_path, BODIES["counts"], after=SHOWN)
    row = next(r for r in out["tables"][5] if r[0].startswith("Do they share"))
    assert row[1:] == ["not yet available"] * 4
    body = json.loads(json.dumps(BODIES["counts"]))
    body["readings"]["comparison"]["same_common_ground"] = {
        "observed": 0.61, "chance_95th": 0.4, "chance_median": 0.1, "share_of_chance_at_or_above": 0.0, "top_ten_in_both": 7}
    rows = [r for r in page(tmp_path, body, after=SHOWN)["tables"][5] if r[0].startswith("Do they share")]
    assert rows[0][1:] == ["0.610", "0.400", "0.100", "0.000"]
    assert rows[1][1:] == ["7"] + ["no chance reference yet (provisional)"] * 3


def test_a_server_without_the_readings_shows_nothing(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="answer = (m, p) => /readings$/.test(p) ? [404, { detail: 'Not Found' }] : null;",
               after="OUT.hidden = q('#p5-readings').hidden; OUT.dl = !q('#p7-readings').hidden;")
    assert out["hidden"] and not out["dl"]


# ── 2 the emphasis threshold ───────────────────────────────────────────────

def test_a_changed_threshold_is_sent_and_shown_as_yours(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="""
      answer = (m, p, b) => { if (m !== 'POST') return null; const r = JSON.parse(JSON.stringify(B.readings));
        r.values_used.emphasis_threshold = b.emphasis_quantile; r.values_used.emphasis_threshold_chosen_by = 'you'; return [200, r]; };""",
               after="q('#p5-threshold').value = '0.9'; q('#p5-threshold-go').click(); await wait(300);" + SHOWN)
    assert out["sent"] == [[f"/runs/{BODIES['counts']['run']['run_id']}/readings", {"emphasis_quantile": 0.9}]]
    assert out["tables"][0][3] == ["Emphasis threshold", "0.9", "you"]
    assert "recorded as your choice, and the results say which value was used" in out["text"]


def test_a_threshold_out_of_range_is_refused_in_ads_words(tmp_path):
    out = page(tmp_path, BODIES["counts"], after="""
      OUT.said = []; for (const v of ['2', '1', '0.4', '']) { q('#p5-threshold').value = v; q('#p5-threshold-go').click(); await wait(20); OUT.said.push(q('#p5-threshold-said').textContent); }""")
    assert out["said"] == ["The emphasis threshold must be at least 0.5 and below 1 (0.95 is the 95th percentile)."] * 4
    assert out["sent"] == []


# ── 3 the two variations ───────────────────────────────────────────────────

VARIATION = """
  const CHILD = 'child_1';
  answer = (m, p) => {
    if (m === 'POST' && /variations$/.test(p)) return [201, { run: { ...B.run, run_id: CHILD }, task_id: 't1' }];
    if (p === '/tasks/t1') return [200, STATE];
    if (p === '/runs/' + CHILD) return [200, { ...B.run, run_id: CHILD }];
    if (p === '/runs/' + CHILD + '/frames') return [200, { ...B.frames, run_id: CHILD, variation: { of: B.run.run_id, change: 'groups', label: 'Choose the number of groups' } }];
    if (p === '/runs/' + CHILD + '/readings') return [200, B.readings];
    return null; };"""
GROUPS = """OUT.before = q('[data-step2-variation="groups"]').disabled; const s = q('#p5-groups'); OUT.values = Array.from(s.options).map((o) => o.value);
  s.value = '4'; s.onchange(); q('[data-step2-variation="groups"]').click(); await wait(1500); OUT.after = q('#p5-tier').textContent; OUT.stop = q('#tr-stop').textContent; OUT.held = !q('#p5-readings').hidden;"""


def test_the_number_of_groups_reaches_the_api_as_value(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="const STATE = { state: 'succeeded' };" + VARIATION, after=GROUPS)
    assert out["before"] is True                         # nothing starts until a number is chosen
    assert out["values"] == [""] + [str(n) for n in range(3, 11)]
    assert out["sent"][0][1] == {"change": "groups", "value": 4}
    assert "This run is a variation of run" in out["after"]


def test_a_variation_that_fails_leaves_the_run_on_the_page(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="const STATE = { state: 'failed', error: { plain: 'It stopped.' } };" + VARIATION, after=GROUPS)
    assert out["stop"].startswith("It stopped.") and out["held"] and "variation of run" not in out["after"]


def test_any_mention_is_started_where_it_is_offered(tmp_path):
    out = page(tmp_path, BODIES["counts"], before="const STATE = { state: 'succeeded' };" + VARIATION, after=SHOWN + """
      q('[data-step2-variation="any_mention"]').click(); await wait(300);""")
    assert out["sent"][0][1] == {"change": "any_mention"}
    assert "to any mention: any value above zero." in out["text"]
    out = page(tmp_path, BODIES["short"], after="OUT.offered = qa('[data-step2-variation]').map((b) => b.dataset.step2Variation);")
    assert out["offered"] == ["groups"]                  # yes/no data: not offered


def test_page_6_stays_read_only():
    js = code_only(text("apps/corres/trial.js"))
    assert "const P6_READ_ONLY = true;" in js
    assert js.split("async function runVariation(key) {")[1].lstrip().startswith("if (P6_READ_ONLY) return;")


# ── step 1, on the same real page ──────────────────────────────────────────

def test_a_refused_run_shows_each_sentence_beside_its_question(tmp_path):
    check = {**BODIES["counts"]["run"]["check"], "questions": [
        {"id": "blanks", "ask": "Blanks?", "options": [{"value": "zero", "label": "Zero"}, {"value": "missing", "label": "Missing"}]}]}
    body = {"run": {**BODIES["counts"]["run"], "stage": "checked", "check": check}}
    out = page(tmp_path, body, before="""
      answer = (m, p) => /upload$/.test(p) ? [200, B.run] : /confirm$/.test(p)
        ? [422, { detail: { code: 'unanswered', message: 'Say blanks. Say where.', unanswered: ['Say blanks.', 'Say where.'] } }] : null;""", after="""
      Object.defineProperty(q('#tr-file'), 'files', { value: [new File(['a'], 'a.csv')] });
      q('#tr-upload').onsubmit(new Event('submit')); await wait(200);
      OUT.checked = qa('#p3-questions input:checked, #p3-standing input:checked').length;
      OUT.asLoaded = qa('#p3-roles select').filter((s) => s.value === 'block').length;
      const cols = qa('#p3-roles select'); cols[1].value = 'block'; cols[2].value = 'block'; cols[2].dispatchEvent(new Event('change'));
      OUT.many = q('#p3-precheck').textContent; cols[2].value = 'concept';
      q('#p3-hyp').value = 'one\\n\\n two '; q('#p3-go').click(); await wait(200);
      OUT.blanks = q('[data-refused-for="blanks"]').textContent; OUT.standing = q('[data-refused-for="data_standing"]').textContent;
      q('input[name=ds_kind][value=licensed]').click(); q('#p3-go').click(); await wait(200);
      OUT.licence = qa('#p3-standing input[type=text]').length;
      q('#p3-standing .ds-confirmed').click(); q('#p3-go').click(); await wait(200);""")
    assert out["checked"] == 0 and out["asLoaded"] == 0 and out["licence"] == 0
    assert "2 columns are marked as the submission column. Choose one." in out["many"]
    assert (out["blanks"], out["standing"]) == ("Say blanks.", "Say where.")
    first, half, second = (out["sent"][i][1]["answers"] for i in (-3, -2, -1))
    assert "data_standing" not in half                   # a source without the confirmation is no answer
    assert "data_standing" not in first and "blanks" not in first and first["hypotheses"] == ["one", "two"]
    assert list(first["roles"].values()) == ["block"]
    assert second["data_standing"] == {"kind": "licensed", "confirmed": True}


def test_the_blocks_are_shown_once_declared(tmp_path):
    body = json.loads(json.dumps(BODIES["counts"]))
    body["run"]["declaration"] = {"blocks": {"column": "sub", "blocks": 40, "rows": 120, "largest": 9, "single_row_blocks": 1}}
    out = page(tmp_path, body, after="q('#tr-steps button:nth-child(4)').click(); await wait(300); OUT.t = q('#p4-blocks').textContent;")
    assert out["t"] == ("Submissions: the submission column sub groups 120 rows into 40 submissions, about 3.0 rows each."
                        " Check the sizes: the largest has 9 rows; 1 submission has a single row.")


def test_changed_files_load_at_a_new_version():
    src = text("apps/corres/index.html")
    for name in ("trial.js", "trial.css"):
        m = re.search(re.escape(name) + r"\?v=(\d{12})", src)
        assert m and m.group(1) >= "202612311920", name
