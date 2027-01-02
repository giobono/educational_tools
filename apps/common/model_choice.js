/* ============================================================================
 * apps/common/model_choice.js: what a language model may read, page side
 * (D2Dev's brief to D1Dev of 2 Jan 2027, the model gate, the pages' half; OD's
 * brief of that day, ebono_governance #167, §1).
 *
 * The platform decides, never a page. This asks it what a model may read of a
 * dataset (GET /v1/models/answer), shows the question it names next, in the
 * words it sends, and records the researcher's answer (POST
 * /v1/models/choice). Used by pluralitie, gioianie and sanzognie; CorRes uses
 * the two questions about where the data came from.
 *
 * Rows 25a, 25b and 25c come from the API and are not copied here. Rows 27 and
 * 27a are AD's (AD's note of 2 Jan 2027, #162), kept here once for the three
 * pages that ask them.
 *
 * Needs _crRequest and callAppAPI (edu_common.js), and ArtieUserLog.sha256
 * (user_log.js) where documents are uploaded.
 * ============================================================================ */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const SOURCE_ASK = 'Where did this data come from?';
  const SOURCES = [['own', 'My own'], ['another_academic', "Another academic's"], ['licensed', 'Licensed from a rights holder']];
  const CONFIRM = 'I confirm I have the right to analyse this data.';

  // D1Dev's words, for AD and CD to sight with the provisional rows 25b.
  const SAID = {
    no: app => `${app} needs a language model to read your documents, so it can't run on them without your yes. Your documents have not been sent.`,
    yes: app => `You have allowed ${app} to send these documents to a language model.`,
    withdraw: 'Stop allowing this',
    stopped: 'A language model is not available for this dataset at the moment. Please write to info@ebono.au.',
  };

  // ── the two calls ───────────────────────────────────────────────────────
  // `q` names the dataset, or the corpus id gioianie and sanzognie send.
  async function answer(q) {
    const qs = Object.entries(q).filter(([, v]) => v).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&');
    return (await _crRequest(`${window.CORRES_CONFIG.apiBase}/v1/models/answer?${qs}`, { method: 'GET' })).json();
  }
  const choose = body => callAppAPI('models', 'choice', body);

  // The gate's refusal inside an error, from a route or from a failed task;
  // null for any other error.
  function refusal(err) {
    const found = [err && err.detail, err && err.task && err.task.error]
      .find(d => d && d.code === 'model_not_allowed_for_dataset');
    return found || null;
  }

  // ── rows 27 and 27a ─────────────────────────────────────────────────────
  const sourceFields = () => SOURCES.map(([v, l]) => `<label><input type="radio" name="ds_kind" value="${v}"/> ${esc(l)}</label>`).join('')
    + `<label class="mc-confirm"><input type="checkbox" class="ds-confirmed"/> ${esc(CONFIRM)}</label>`;
  // The answer, or null until both are given. Neither has a default.
  function sourceOf(box) {
    const kind = box.querySelector('input[name=ds_kind]:checked'), sure = box.querySelector('.ds-confirmed');
    return kind && sure && sure.checked ? { kind: kind.value, confirmed: true } : null;
  }

  // ── the row the platform names next ─────────────────────────────────────
  // A row with options has a button for each; a row without is information.
  // The current choice is marked only when the page says it was made.
  function rowHtml(got, chosen) {
    const row = got && got.next && (got.words || {})[Object.keys(got.words || {})[0]];
    if (!row) return '';
    if (typeof row === 'string') return `<p>${esc(row)}</p>`;
    return `<p>${esc(row.text)}</p><p class="mc-options">${Object.entries(row.options).map(([reading, label]) =>
      `<button type="button" class="btn btn-outline" data-reading="${esc(reading)}" aria-pressed="${chosen === reading}">${esc(label)}</button>`).join('')}</p>`;
  }

  // ── a set of uploaded documents (gioianie, sanzognie) ───────────────────
  // One id for one set: the fingerprint of its files, whatever their order.
  // So it is the same through every phase that reads the set, on a retry, and
  // when sanzognie's corpus is chosen again to resume after the page was
  // closed; and a different set is a different dataset, asked about afresh.
  const hashes = new WeakMap();
  async function corpusId(app, files) {
    const all = await Promise.all(files.map(async f => {
      if (!hashes.has(f)) hashes.set(f, await window.ArtieUserLog.sha256(f));
      return hashes.get(f);
    }));
    return `${app}-${(await window.ArtieUserLog.sha256(all.sort().join('\n'))).slice(0, 32)}`;
  }

  // opts: app; box (the element to draw in); files() (the whole set, now);
  // failed(err) (the page's own line for an error).
  function forDocuments(opts) {
    const { app, box } = opts;
    let id = null, got = null, turn = 0, busy = false;

    function draw() {
      if (!got) { box.innerHTML = ''; return; }
      if (got.stopped) { box.innerHTML = `<div class="mc-box"><p>${esc(SAID.stopped)}</p></div>`; return; }
      if (got.answer === 'data') {
        box.innerHTML = `<div class="mc-box"><p>${esc(SAID.yes(app))} <button type="button" class="btn btn-outline mc-withdraw">${esc(SAID.withdraw)}</button></p></div>`;
        box.querySelector('.mc-withdraw').onclick = () => pick({ reading: 'results' });
        return;
      }
      box.innerHTML = `<div class="mc-box"><fieldset><legend>${esc(SOURCE_ASK)}</legend>${sourceFields()}</fieldset>
        ${rowHtml(got, got.choice)}<p class="mc-said" role="status">${got.choice === 'none' ? '' : esc(SAID.no(app))}</p></div>`;
      const buttons = Array.from(box.querySelectorAll('[data-reading]'));
      const ready = () => { const s = sourceOf(box); buttons.forEach(b => { b.disabled = !s; }); };
      box.querySelectorAll('input').forEach(i => { i.onchange = ready; });
      buttons.forEach(b => { b.onclick = () => { const s = sourceOf(box); if (s) pick({ reading: b.dataset.reading, source: s.kind, confirmed: true }); }; });
      ready();
    }

    async function pick(body) {
      if (busy) return; busy = true;
      const mine = id;
      try {
        const now = await choose({ corpus_id: mine, app, ...body });
        if (mine === id) { got = now; draw(); }
      } catch (err) { opts.failed(err); } finally { busy = false; }
    }

    // Call when the set changes. Asks again only if it is another set.
    async function refresh() {
      const mine = ++turn, files = opts.files();
      if (!files.length) { id = null; got = null; draw(); return; }
      try {
        const next = await corpusId(app, files);
        if (mine !== turn || (next === id && got)) return;
        id = next; got = null; draw();
        const now = await answer({ corpus_id: next, app });
        if (next === id) { got = now; draw(); }
      } catch (err) { if (mine === turn) opts.failed(err); }
    }

    // Before a run: the set's id if a model may read it, else null with the
    // question on the screen. Nothing of the documents is sent on a null.
    async function allowed() {
      await refresh();
      if (got && got.answer === 'data') return id;
      const said = box.querySelector('.mc-said'); if (said) said.textContent = SAID.no(app);
      if (got) box.scrollIntoView({ block: 'center' });
      return null;
    }

    // True when `err` is the gate's refusal: the question is shown again.
    function refused(err) {
      if (!refusal(err)) return false;
      got = null;
      allowed();
      return true;
    }
    return { refresh, allowed, refused };
  }

  window.ArtieModelChoice = { SOURCE_ASK, SAID, answer, choose, refusal, sourceFields, sourceOf, rowHtml, corpusId, forDocuments };
})();
