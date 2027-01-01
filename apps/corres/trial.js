// The CR3 trial's pages (AD trial brief v1.1 §3). One page at a time; each
// page shows the elapsed time of every step on it and the run's total, and
// carries a notes box whose notes are saved with the run by page and time.
(function () {
  'use strict';
  // The engine's address comes from this app's config (config/apps/corres/
  // config.js, served by config.php), never from a constant here; the prefix
  // is the engine's on the one API (OD's merge brief of 19 Nov 2026 §2.1).
  const C = window.CORRES_CONFIG || {};
  const PREFIX = '/v3/corres';
  const API = (C.apiBase || '') + PREFIX;
  // CorRes always signs in, as the other tools do (OD's brief amendment 2 of
  // 31 Dec 2026, §0.2). The page's half of the old switch, requireSignIn, is
  // not read: a host config that still sets it false changes nothing.
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const PAGES = ['p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7'];
  let run = null;          // the run's public state
  // A note added on this page carries its run as the piece of work (OD's brief
  // to D2Dev of 13 Dec 2026, §3 outcome 4).
  if (window.ArtieUserLog) window.ArtieUserLog.workOf = () => (run && run.run_id) || null;
  let frames = null;       // the frames view
  let started = null;      // when this run began, for the clock
  let reached = 1;         // the furthest page reached
  let busy = null;         // what the one progress indicator shows (AD brief of 20 Nov §4.1)
  let nextOverride = null; // where Next goes after a run that made a new run (a variation)

  // --- page 3 wording: trial brief v1.1 §3.1, placed as given ---------------
  const OPENING = 'Your file holds two kinds of information, and CorRes treats them differently. Concepts are what your documents say: the codes you applied. Your frames are built from these alone. Document details are facts about each document: who wrote it, when, what kind of document it is. They are never used to build the frames. Once the frames are found, they show who voices each frame, which is often the finding you’ll discuss in your article. Keeping the two apart matters: a label for the speaker treated as a concept can become a frame of its own. If your file has no document details, you’ll still get frames, but not who voices them.';
  const FQ1 = 'Do you intend to firm up these results for publication?';
  // AD plain-language review of 12 Nov (p3.fq2, a claim, placed as written).
  const FQ2 = 'Later, we can show how strongly each frame is tied to a kind of document (its author, its date, its type). Each comparison takes some time, so choose the few most likely to matter; you can add others at any point. The ones you choose now are reported as planned; any added later as exploratory. That distinction protects you from the suggestion that a comparison was chosen because of what it showed.';

  // --- hovers: AD plain-language review of 12 Nov §5 ------------------------------
  // One mechanism for every string: glossary.js holds each string's hover (by
  // its inventory id) and the glossary (by slug); a string with a slug and no
  // hover of its own shows the glossary's. Placeholders in a hover are filled
  // from `vars`. A link appears only once articlesBase is configured.
  const GL = window.CR3_GLOSSARY || {}, HV = window.CR3_HOVERS || {};
  function tipText(id, vars) {
    const h = HV[id]; if (!h) return '';
    let t = h.hover || ((GL[h.link] || {}).hover) || '';
    if (vars) t = t.replace(/\{([^}]+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
    return t;
  }
  function tip(id, vars) {
    const t = tipText(id, vars); if (!t) return '';
    const h = HV[id]; const link = C.articlesBase && h.link ? ` data-link="${esc(C.articlesBase + h.link)}"` : '';
    return `<button type="button" class="tr-tip" aria-label="What this means" aria-expanded="false" data-tip="${esc(t)}"${link}></button>`;
  }
  // A hover from the glossary alone, where a string's own hover needs a value
  // only each concept has (p5.frame.diffuse's {failed test}).
  function glossTip(slug) {
    const g = GL[slug]; if (!g) return '';
    const link = C.articlesBase ? ` data-link="${esc(C.articlesBase + slug)}"` : '';
    return `<button type="button" class="tr-tip" aria-label="What this means" aria-expanded="false" data-tip="${esc(g.hover)}"${link}></button>`;
  }
  // A hover whose text the engine builds: the academic form of a plain
  // sentence (AD note of 16 Nov §2.1).
  function rawTip(text, link) {
    return text ? `<button type="button" class="tr-tip" aria-label="What this means" aria-expanded="false" data-tip="${esc(text)}"${link ? ` data-link="${esc(link)}"` : ''}></button>` : '';
  }
  // Trial brief v1.2 §2.2 (F1, F16): a count with its noun in the right
  // number, and a time the engine recorded in UTC shown in the researcher's own.
  const cnt = (k, w, p) => `${k} ${k === 1 ? w : (p || w + 's')}`;
  const localTime = (iso) => { const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }); };
  const localDate = (iso) => { const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleDateString(undefined, { dateStyle: 'long' }); };
  const zone = () => { try { return Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { return ''; } };
  const pop = () => $('#tr-pop');
  let pinned = null;
  function openTip(b) {
    const p = pop(); p.textContent = b.dataset.tip;
    if (b.dataset.link) { const a = document.createElement('a'); a.href = b.dataset.link; a.target = '_blank'; a.textContent = 'Read more'; p.appendChild(a); }
    p.hidden = false; b.setAttribute('aria-expanded', 'true');
    const r = b.getBoundingClientRect(), w = p.offsetWidth;
    p.style.left = Math.max(8, Math.min(window.scrollX + r.left - 8, window.scrollX + document.documentElement.clientWidth - w - 8)) + 'px';
    p.style.top = (window.scrollY + r.bottom + 6) + 'px';
  }
  function closeTip() { pop().hidden = true; $$('.tr-tip[aria-expanded="true"]').forEach((b) => b.setAttribute('aria-expanded', 'false')); pinned = null; }
  document.addEventListener('mouseover', (e) => { const b = e.target.closest('.tr-tip'); if (b && !pinned) openTip(b); });
  document.addEventListener('mouseout', (e) => { const b = e.target.closest('.tr-tip'); if (b && !pinned) closeTip(); });
  document.addEventListener('focusin', (e) => { const b = e.target.closest('.tr-tip'); if (b && !pinned) openTip(b); });
  document.addEventListener('focusout', (e) => { if (e.target.closest('.tr-tip') && !pinned) closeTip(); });
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.tr-tip');
    if (b) { e.preventDefault(); if (pinned === b) closeTip(); else { closeTip(); openTip(b); pinned = b; } return; }
    if (pinned && !e.target.closest('#tr-pop')) closeTip();
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeTip(); });
  function fillTips(root) { $$('[data-tip-id]', root).forEach((el) => { if (!el.dataset.tipDone) { el.insertAdjacentHTML('beforeend', tip(el.dataset.tipId)); el.dataset.tipDone = '1'; } }); }

  // --- plumbing ---------------------------------------------------------------
  async function call(method, path, body, isForm, retried) {
    const opt = { method, headers: { 'X-Request-Id': crypto.randomUUID() } };
    if (method === 'POST') opt.headers['Idempotency-Key'] = crypto.randomUUID();
    // Sign-in without metering (§3): the token on every call, from signin.js
    // alone; no project header, because nothing here is charged.
    if (typeof window.getToken === 'function') {
      const tok = await window.getToken();
      if (tok) opt.headers['Authorization'] = `Bearer ${tok}`;
    }
    if (body && !isForm) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    if (body && isForm) opt.body = body;
    const r = await fetch(API + path, opt);
    const text = await r.text();
    let data; try { data = JSON.parse(text); } catch (e) { data = text; }
    if (!r.ok) {
      const d = data && data.detail;
      const code = d && typeof d === 'object' ? d.code : null;
      // The Terms once (S2/S3, shown by metering.js), then the call again.
      if (code === 'terms_required' && !retried && window.ArtieMetering
          && await window.ArtieMetering.requireTerms()) return call(method, path, body, isForm, true);
      const msg = typeof d === 'string' ? d : (d && d.message) || `Something went wrong (${r.status}). Try again; if it repeats, note it here.`;
      const err = new Error(msg); err.status = r.status; err.detail = d; err.code = code; throw err;
    }
    return data;
  }
  // An error's string comes from metering.js where its code has one (401
  // sends the person to sign in; S10–S15 by code); the page's toast otherwise.
  function fail(e) {
    if (window.ArtieMetering && window.ArtieMetering.handled(e)) return;
    stopLine(e && e.message ? e.message : String(e));
  }
  // AD's brief to D2Dev of 1 Dec 2026, items 9 and 12: every stop shows its
  // plain line, and the refusal of another person's run its own, on the page
  // the researcher is on, until the next action. A toast went in six seconds.
  // AD's brief to D2Dev of 2 Dec 2026, §2 row 3: a stop that points to the
  // reviewer's report offers it, from the stop itself; the report is built
  // for a run that stopped before its frames.
  function stopLine(text, opts) {
    const box = $('#tr-stop');
    box.textContent = String(text || '').trim();
    box.hidden = !box.textContent;
    if (!box.hidden && opts && opts.report && run && document.createElement) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'tr-btn tr-stop-report'; b.textContent = "Download the reviewer's report";
      b.onclick = downloadReviewer;
      box.appendChild(document.createTextNode(' ')); box.appendChild(b);
    }
    if (!box.hidden && box.scrollIntoView) box.scrollIntoView({ block: 'nearest' });
  }
  function clearStop() { const box = $('#tr-stop'); box.textContent = ''; box.hidden = true; }
  function toast(msg) { const t = $('#tr-toast'); t.textContent = msg; t.hidden = false; clearTimeout(toast._t); toast._t = setTimeout(() => { t.hidden = true; }, 6000); }
  // Trial brief v1.2 §2.2 (F10): whole seconds from a minute up, so neither
  // "1 min 60 s" nor "60.0 s" can appear; hours once there are any.
  const fmtS = (s) => {
    if (s == null) return '—';
    s = +s;
    if (s < 10) return `${s.toFixed(2)} s`;
    if (s < 59.95) return `${s.toFixed(1)} s`;
    const t = Math.round(s), h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), r = t % 60;
    return h ? `${h} h ${m} min` : `${m} min ${r} s`;
  };
  // --- AD brief of 20 Nov §4: one progress indicator, same place on every page ---
  // What runs now, in its plain words (inventory 4.3, 6.17, 6.18); the time so
  // far; and the estimate, which is the real figure for this host or nothing.
  function progressStart(title, estimate, note) {
    busy = { title, t0: Date.now(), estimate: estimate == null ? null : +estimate, line: '', note: note || '' };
    progressDraw(); $('#tr-progress').hidden = false;
  }
  function progressLine(line) { if (busy) { busy.line = line || ''; progressDraw(); } }
  function progressDraw() {
    if (!busy) return;
    const so = (Date.now() - busy.t0) / 1000;
    $('#tr-progress').innerHTML = `<b>Running: ${esc(busy.title)}</b>${busy.line ? `. ${esc(String(busy.line).replace(/\.$/, ''))}…` : ''}`
      + `<span class="tr-progress-time">${fmtS(so)} so far${busy.estimate != null ? ` · about ${fmtS(busy.estimate)}` : ''}</span>`
      + (busy.note ? `<span class="tr-small">${esc(busy.note)}</span>` : '');
  }
  function progressEnd() { busy = null; const p = $('#tr-progress'); p.hidden = true; p.innerHTML = ''; }
  setInterval(progressDraw, 1000);
  // §4.2–4.3: when a run finishes the page stays where it is and says the work
  // is ready; Next sits in the same place on every page, enabled when the next
  // page can be reached, and the app never moves on its own.
  // AD brief of 24 Nov 2026 §1 skipped page 6 for everyone at launch, because
  // its run buttons were live on a stored sample. Lifted by AD for testing on
  // 27 Nov 2026 (OD's amendment 1 to the pluralitie side-step brief, §2), on
  // terms: page 6 is read-only. A sample shows its stored checklist results,
  // reviewed card by card as before; a researcher's own file shows the Ask
  // for the checks offer; and no Run again, no variation and no settings
  // control can be reached, so nothing starts a computation from page 6.
  // AD may keep, vary or reinstate the skip after the test: to reinstate it,
  // SKIPPED = new Set(['p6']) and NEXT.p5 = 'p7'.
  // OD's brief of 14 Dec 2026, the page rebuild, §6: page 6 is taken out of the
  // flow, as above (the human half, 14 Dec 17:19: "whatever its purpose was it
  // has outlived it"). Its offer of the checks moved to page 5. An address
  // naming step=p6 opens page 5.
  const SKIPPED = new Set(['p6']);
  const P6_READ_ONLY = true;
  const NEXT = { p1: 'p2', p2: 'p3', p3: 'p4', p4: 'p5', p5: 'p7', p6: 'p7', p7: null };
  // What the next page needs before Next will take you there: a checked file
  // for page 3, a confirmed run for page 4, frames for pages 5 to 7.
  // AD's note of 23 Nov 2026 §2: a researcher's own file, as against a sample
  // (a sample's run carries its test corpus).
  const isUpload = () => !!run && !run.corpus;
    function nextAllowed(id) {
    if (id === 'p2') return true;
    if (id === 'p3') return !!run;
    if (id === 'p4') return !!run && reached >= 4;
    return !!frames;
  }
  function renderNext(cur) {
    const b = $('#tr-next'), n = nextOverride || NEXT[cur];
    b.hidden = !n;
    if (n) { b.disabled = !nextAllowed(n); b.onclick = () => { nextOverride = null; show(n); }; }
  }
  function ready(sentence) { $('#tr-ready').textContent = sentence || ''; }
  const current = () => PAGES.find((p) => $('#' + p).classList.contains('on')) || 'p1';
  // §5.2: what a stored result is, on every page that shows one. The estimate
  // is this host's, for the four checks on a file of this size.
  function renderStored() {
    const box = $('#tr-stored'), se = run && run.stored_example;
    if (!se) { box.hidden = true; box.textContent = ''; return; }
    // AD's note of 23 Nov 2026 §2: the old ending ("the checks take about
    // {estimate}") rested on main-run timings and could understate a day's work.
    box.textContent = `These are stored results for this sample, computed on ${localDate(se.computed)}. For your own file, we can run these checks and email you the results.`;
    box.hidden = false;
  }

  // --- AD's rights brief of 20 Nov 2026: the sighted statements, as written -----
  function rightsFull(r) {
    return `<div class="tr-rights"><b>${esc(r.heading)}</b>${r.paragraphs.map((t) => `<p>${esc(t)}</p>`).join('')}<p><b>${esc(r.cite_label || 'Please cite')}:</b> <i>${esc(r.cite)}</i> <a href="${esc(r.cite_url)}" target="_blank" rel="noopener">${esc(r.cite_url)}</a></p></div>`;
  }
  // The one-line form at the top of every page that shows a result from the
  // sample; "Rights and citation" opens the full statement under it.
  function renderRights() {
    const box = $('#tr-rights'), r = run && run.rights;
    if (!r) { box.hidden = true; box.innerHTML = ''; return; }
    // AD's brief to D2Dev of 1 Dec 2026, item 14: the statement and citation
    // open in place, with no "#" address; a disclosure the browser opens itself.
    box.innerHTML = `${esc(r.short)} <details id="tr-rights-more"><summary>Rights and citation.</summary>${rightsFull(r)}</details>`;
    box.hidden = false;
  }

  async function waitTask(taskId, onTick) {
    for (;;) {
      const t = await call('GET', `/tasks/${taskId}`);
      if (onTick) await onTick(t);
      if (['succeeded', 'failed', 'cancelled'].includes(t.state)) return t;
      await new Promise((r) => setTimeout(r, 1500));
    }
  }

  // --- navigation and the clock ------------------------------------------------
  function show(id) {
    if (SKIPPED.has(id)) id = 'p5';
    const n = PAGES.indexOf(id) + 1; if (n > reached) reached = n;
    PAGES.forEach((p) => $('#' + p).classList.toggle('on', p === id));
    renderSteps(id); renderNext(id); ready(''); window.scrollTo(0, 0);
    if (id === 'p4' && run && run.first_view && !busy) drawPage4().catch((e) => fail(e));
    if (id === 'p5' || id === 'p6' || id === 'p7') refreshFrames().catch((e) => fail(e));
  }
  function renderSteps(cur) {
    const nav = $('#tr-steps'); nav.innerHTML = '';
    let shown = 0;
    PAGES.forEach((p, i) => {
      if (SKIPPED.has(p)) return;
      shown += 1;
      const b = document.createElement('button');
      b.textContent = `${shown} ${$('#' + p).dataset.title}`; b.className = p === cur ? 'on' : '';
      b.disabled = i + 1 > reached || (i >= 3 && !run) || (i >= 4 && !frames);
      b.onclick = () => show(p); nav.appendChild(b);
    });
  }
  setInterval(() => { if (started) $('#tr-clock').textContent = 'This run: ' + fmtS((Date.now() - started) / 1000); }, 1000);
  $$('[data-go]').forEach((b) => { b.onclick = () => show(b.dataset.go); });

  // --- feedback to the people building the tool, on every page --------------------
  // OD's brief of 14 Dec 2026, the page rebuild, §4 (AD's handoff of 14 Dec §4):
  // the box is no longer a note kept with the run. It goes to the feedback
  // log, outside the person's folder, in no download, and is taken with their
  // data. Notes already kept in a run stay there. PLACEHOLDER WORDING, pending CD.
  function renderNotes() {
    $$('.tr-notes').forEach((box) => {
      const page = (box.closest('.tr-page') && box.closest('.tr-page').dataset.title) || box.dataset.page;
      box.classList.add('tr-feedback');
      box.innerHTML = `<label class="tr-small" style="display:block" data-placeholder="cd">Feedback to the people building ArtieEd: what worked, what didn't, what you wanted here. It goes to us, not into your analysis.</label>
        <textarea placeholder="Tell us about this page"></textarea>
        <br><button class="tr-btn">Send to the developers</button> <span class="saved" aria-live="polite"></span>`;
      $('button', box).onclick = async () => {
        const text = $('textarea', box).value; if (!text.trim()) return;
        try {
          await sendFeedback({ app: 'corres', page, text, run: run ? run.run_id : null });
          $('textarea', box).value = ''; $('.saved', box).textContent = 'Sent. Thank you.';
        } catch (err) { $('.saved', box).textContent = 'Not sent. Try again.'; }
      };
    });
  }
  async function sendFeedback(body) {
    const headers = { 'Content-Type': 'application/json' };
    if (typeof window.getToken === 'function') { const t = await window.getToken(); if (t) headers.Authorization = `Bearer ${t}`; }
    const base = (window.CORRES_CONFIG && window.CORRES_CONFIG.apiBase) || '';
    const r = await fetch(`${base}/v1/account/feedback`, { method: 'POST', headers, body: JSON.stringify(body) });
    if (!r.ok) throw new Error(String(r.status));
  }

  // --- page 1 ---------------------------------------------------------------------
  async function loadExamples() {
    try {
      // OD's merge brief of 19 Nov §4 (AD §3): only a corpus that is present
      // on this host is offered; an absent one is simply absent, and the
      // line above the buttons goes with the last of them.
      const ex = (await call('GET', '/examples')).filter((e) => e.available);
      // AD brief of 20 Nov §5: the stored result is the default where one
      // exists for the version now serving. The live run beside it is one
      // setting (CD brief of 20 Nov §3.2, D15): off for the launch, and turned
      // back on per surface with `sampleLiveRuns: true` in the app's
      // config.js once the load is known. A researcher's own file always
      // runs live.
      const liveRuns = C.sampleLiveRuns === true;
      $('#tr-examples').innerHTML = ex.map((e) => `<div class="tr-example"><button class="tr-btn" data-ex="${esc(e.id)}" data-mode="${e.stored ? 'stored' : 'live'}">${esc(e.title)}</button>`
        + (e.stored ? `<span class="tr-small">stored results, ${esc(localDate(e.stored.computed))}${liveRuns ? ` · <a href="#" data-ex="${esc(e.id)}" data-mode="live">run it now</a>` : ''}</span>` : '')
        + (e.id === 'marpor' ? tip('p1.example.marpor') : '')
        + (e.rights ? rightsFull(e.rights) : '') + '</div>').join('');
      $('#tr-samples').hidden = !ex.length;
      $$('[data-ex]').forEach((b) => { b.onclick = (ev) => { ev.preventDefault(); startExample(b.dataset.ex, b.dataset.mode); }; });
    } catch (e) {
      // Signed out: the shared panel asks the person to sign in; nothing to say here.
      if (e.status === 401 || e.status === 403) { $('#tr-examples').textContent = ''; return; }
      // Trial brief v1.2 §2.1 (E8): the address goes to the log, not the page.
      console.error('The analysis engine isn’t answering at ' + C.apiBase, e);
      $('#tr-examples').textContent = 'The analysis engine isn’t answering. Try again in a few minutes.';
    }
  }
  // OD brief to DnDev of 25 Nov 2026, §5A: from the click until the next page
  // draws, the choice shows it is working (the controls disabled, the one
  // progress indicator showing the sample's own title), so a second click is
  // neither needed nor possible. Before, nothing changed until the page did.
  let startingExample = false;
  async function startExample(id, mode) {
    if (startingExample) return;
    startingExample = true;
    const controls = $$('[data-ex]');
    controls.forEach((b) => { b.disabled = true; b.setAttribute('aria-disabled', 'true'); });
    const btn = controls.find((b) => b.dataset.ex === id && b.tagName === 'BUTTON');
    const title = btn ? btn.textContent : id;
    clearStop();
    progressStart(title, null);
    try {
      const t0 = performance.now();
      run = await call('POST', mode === 'stored' ? `/runs/example/${id}/stored` : `/runs/example/${id}`);
      started = Date.now(); frames = null;
      // A stored result is complete: every page can be reached, and the
      // review still happens in order (§5.4), so it opens at page 3.
      if (run.stored_example) { reached = Math.max(reached, 5); await refreshFrames(); }
      afterCheck((performance.now() - t0) / 1000);
    } catch (e) { fail(e); } finally {
      if (busy && busy.title === title) progressEnd();
      controls.forEach((b) => { b.disabled = false; b.removeAttribute('aria-disabled'); });
      startingExample = false;
    }
  }

  // --- page 2 ---------------------------------------------------------------------
  $('#tr-upload').onsubmit = async (ev) => {
    ev.preventDefault();
    const f = $('#tr-file').files[0]; if (!f) return;
    // OD's brief of 9 Dec 2026, part 2, §2.5: the server records this upload from the bytes it receives.
    clearStop();
    const fd = new FormData(); fd.append('file', f); fd.append('corpus_id', $('#tr-cid').value || 'upload');
    try { const t0 = performance.now(); run = await call('POST', '/runs/upload', fd, true); started = Date.now(); const s = (performance.now() - t0) / 1000; $('#p2-time').textContent = 'Upload and check took ' + fmtS(s); afterCheck(s); }
    catch (e) { fail(e); }
  };

  // --- page 3 ---------------------------------------------------------------------
  // OD's brief of 30 Nov 2026 §2 (AD's rulings note of 30 Nov, ruling 4):
  // sanzognie's low-confidence cells go back to the researcher, who corrects
  // them or accepts them, before the analysis starts. The API has already
  // taken the marks off, so a marked column stays a concept.
  function renderMarks() {
    // CD accepted 7 Dec: every sentence in this block is D2Dev's.
    const lc = run.low_confidence;
    const open = !!(lc && lc.status === 'open');
    $('#p3-go').disabled = open;
    if (!lc) { $('#p3-marks').innerHTML = ''; return; }
    const cols = Object.keys(lc.columns).map((col) => `${esc(col)} (${lc.columns[col]})`).join(', ');
    if (!open) {
      // CD's handoff of 4 Dec, A4 (AD's draft): the marked cells as a share of all of them.
      const share = lc.total ? ` of ${lc.total.toLocaleString('en-AU')} cells (${Math.round(lc.count / lc.total * 100)}%) were` : ' cells were';
      $('#p3-marks').innerHTML = `<p class="tr-small">${lc.total ? lc.count : cnt(lc.count, 'cell')}${lc.total ? share : ''} marked low-confidence by sanzognie: ${lc.corrected || 0} corrected, the rest accepted as coded. This is recorded in the decision log.</p>`;
      return;
    }
    $('#p3-marks').innerHTML = `<div class="tr-q"><p><strong>${lc.total ? `${lc.count} of ${lc.total.toLocaleString('en-AU')} cells (${Math.round(lc.count / lc.total * 100)}%)` : cnt(lc.count, 'cell')} in your file ${lc.count === 1 ? 'was' : 'were'} marked low-confidence by sanzognie</strong>, in ${cols}. Each column stays a concept. Check each cell against its document: change the score where it is wrong, then accept the rest as coded. What you decide is recorded in the decision log.</p>
      <table class="tr-marks"><thead><tr><th>Document</th><th>Concept</th><th>Score</th></tr></thead><tbody>
      ${lc.cells.map((x, i) => `<tr><td>${esc(x.document)}</td><td>${esc(x.column)}</td><td><input type="number" step="any" class="tr-mark" data-i="${i}" value="${esc(x.value)}" style="width:5rem"/></td></tr>`).join('')}
      </tbody></table>
      <button class="btn btn-outline" id="p3-marks-go">Accept the rest as coded</button></div>`;
    $('#p3-marks-go').onclick = async () => {
      const corrections = $$('.tr-mark').map((el) => ({ el, x: lc.cells[+el.dataset.i] }))
        .filter(({ el, x }) => el.value !== '' && +el.value !== +x.value)
        .map(({ el, x }) => ({ document: x.document, column: x.column, value: +el.value }));
      $('#p3-marks-go').disabled = true;
      try {
        run = await call('POST', `/runs/${run.run_id}/low-confidence`, { corrections });
        renderMarks();
      } catch (e) { fail(e); $('#p3-marks-go').disabled = false; }
    };
  }

  // AD's brief to D2Dev of 1 Dec 2026, item 8. CD accepted 7 Dec: the first sentence
  // of each is AD's draft; what follows is D2Dev's, and says what CorRes does:
  // below six concept columns G4 stops at its first step; below the document
  // minimum it stops once the documents that can't say anything are set
  // aside; either way before any view or frames are drawn. The figures are
  // G4's own, from the run (`minimums`). The concept count follows the roles
  // as the researcher sets them.
  const NUMBER_WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
  const word = (n) => (n >= 0 && n < NUMBER_WORDS.length ? NUMBER_WORDS[n] : String(n));
  function belowMinimum() {
    const min = run.minimums || { documents: 50, concepts: 6 };
    const sel = $$('#p3-roles select');
    const n = sel.length ? sel.filter((x) => x.value === 'concept').length : run.check.concepts.length;
    const docs = run.check.documents;
    const lines = [];
    if (n < min.concepts) lines.push(`CorRes needs at least ${word(min.concepts)} concept columns to find frames; your file has ${n}. With fewer, the analysis stops at its first step, before any view or frames are drawn.`);
    const blocks = sel.filter((x) => x.value === 'block').length;
    if (blocks > 1) lines.push(blockMany(blocks));
    if (docs < min.documents) lines.push(`CorRes needs at least ${min.documents} documents for a full analysis; your file has ${docs}. With fewer, the analysis stops after its first checks, before any view or frames are drawn.`);
    return lines;
  }
  function renderPrecheck() {
    const lines = belowMinimum();
    $('#p3-precheck').innerHTML = lines.length ? `<div class="tr-precheck">${lines.map((l) => `<p>${esc(l)}</p>`).join('')}</div>` : '';
    return lines.length > 0;
  }
  function afterCheck(secs) {
    const c = run.check;
    // The stray "?" after the opening paragraph is gone (item 8).
    $('#p3-opening').innerHTML = esc(OPENING);
    // AD response of 12 Nov §2 (countersigned 13 Nov): the combined detail,
    // a family that fails the single-select test, and identical documents on
    // yes/no data, each in its plain form.
    const sd = c.single_select_details || {}, ss = sd.combine || [];
    const failedSS = (sd.tested || []).filter((f) => !f.passes);
    const dg = (c.diagnostics || {}).identical;
    $('#p3-summary').innerHTML = (c.document_details.length
      ? `<p>${cnt(c.documents, 'document')}. ${cnt(c.concepts.length, 'concept')}. Document details: ${esc(c.document_details.join(', '))}.${tip('p3.summary')}</p>`
      // Never "the frames will be shown" when they can't be (item 8).
      : `<p>${cnt(c.documents, 'document')} and ${cnt(c.concepts.length, 'concept')}. No document details were found${belowMinimum().length ? '.' : ', so the frames will be shown without who voices them.'}</p>`)
      + ss.map((f) => `<p class="tr-small">${esc(f.name)}: treated as one detail with ${f.columns.length + 1} values (${esc(f.columns.map((col) => col.slice(f.name.length + 1)).join(', '))}, or none).</p>`).join('')
      + failedSS.map((f) => `<p class="tr-small">${esc(f.name)}: ${esc(f.reason_plain || f.reason)}.</p>`).join('')
      + (dg ? `<p class="tr-small">${cnt(dg.documents, 'document')} share their values with others (${cnt(dg.sets, 'set')}; the largest ${dg.largest_set}). On yes/no data that is expected, and nothing is changed.</p>` : '');
    const qTip = (id) => tip(id.startsWith('family_') ? 'p3.q.family' : id.startsWith('group_') ? 'p3.q.group' : id.startsWith('total_') ? 'p3.q.total' : 'p3.q.' + id);
    $('#p3-questions').innerHTML = c.questions.length ? c.questions.map((q) => `<div class="tr-q" data-q="${esc(q.id)}"><p>${esc(q.ask)}${qTip(q.id)}</p>${q.options.map((o, i) => `<label><input type="radio" name="q_${esc(q.id)}" value="${esc(o.value)}" ${i === 0 && !NO_DEFAULT.includes(q.id) ? 'checked' : ''}/> ${esc(o.label)}</label>`).join('')}<p class="tr-refused" data-refused-for="${esc(q.id)}" hidden></p>${q.id === 'scale' ? '<label>Top of the scale (for example 3 for a 0–3 rating) <input type="number" min="1" max="100" id="q-scale-max" style="width:5rem"/></label>' : ''}</div>`).join('')
      : '<div class="tr-q"><p>Your file is ready. Nothing in it needs a decision before the analysis.</p></div>';
    const roles = c.roles;
    $('#p3-roles').innerHTML = `<details><summary>Every column and what we think it is (change any)</summary><div class="tr-roles">${Object.keys(roles).map((col) => `<label>${esc(col)} <select data-col="${esc(col)}">${['concept', 'covariate', 'label', 'id', 'block', 'exclude'].map((r) => `<option value="${r}" ${roles[col] === r ? 'selected' : ''}>${{ concept: 'concept', covariate: 'document detail', label: 'label (shown, not analysed)', id: 'document identifier', block: ROLE_BLOCK, exclude: 'remove' }[r]}</option>`).join('')}</select></label>`).join('')}</div><p class="tr-small">${esc(BLOCK_HELP)}</p></details>`;
    renderBeforeTheRun();
    renderPrecheck();
    $$('#p3-roles select').forEach((x) => { x.addEventListener('change', renderPrecheck); });
    $('#fq1').textContent = FQ1; $('#fq2').textContent = FQ2;
    // AD brief of 20 Nov §2: the box (inventory 3.13) is shown only when the
    // file has at least one category detail; when there are none, nothing
    // replaces it.
    const cats = c.category_details || [];
    $('#fq2-box').hidden = !cats.length;
    $('#fq2-list').innerHTML = cats.map((d) => `<label><input type="checkbox" class="fq2" value="${esc(d)}"/> ${esc(d)}</label>`).join('')
      + '<label><input type="checkbox" id="fq2-unsure"/> Not sure yet</label>';
    $('#p3-time').textContent = 'Checking the file took ' + fmtS(run.timings && run.timings.check);
    $('#p3-go').hidden = !!run.stored_example;
    renderMarks();
    reached = Math.max(reached, 3); renderNotes(); renderStored(); renderRights(); show('p3');
  }
  // --- the questions before a run (the merge build, step 1) ------------------------
  // D2Dev's brief to D1Dev of 31 Dec 2026, §2 items 1, 3, 4 and 6, carrying
  // OD's brief of that day, §1B. The words are AD's rulings in AD's note of
  // 31 Dec 2026 (#156), rows 26 to 33; on screen "block" is "submission".
  // Blanks and scale are not answered for the researcher: the server refuses
  // a run while either is unanswered (§1B item 5), so the page selects none.
  const NO_DEFAULT = ['blanks', 'scale'];
  const ROLE_BLOCK = 'submission (which submission this row belongs to)';
  const BLOCK_HELP = 'If several rows come from one submission, mark the column that says which submission each row belongs to. At most one column. With none, each row is its own submission.';
  // AD's note of 31 Dec 2026 (#156), row 33.
  const blockMany = (n) => `${n} columns are marked as the submission column. Choose one.`;
  const STANDING_ASK = 'Where did this data come from?';
  // AD's note of 31 Dec 2026 (#156), row 27: the three kinds, and "agreed"
  // written as "agreed in writing".
  const STANDING_KINDS = [['own', 'Your own'], ['another_academic', 'Another academic’s'], ['licensed', 'Licensed from a rights holder']];
  const LICENCE_ASK = 'Which licence?';
  const CONTACT_ASK = 'Have you contacted the rights holder?';
  const CONTACT_STATES = [['not_contacted', 'Not contacted'], ['contacted', 'Contacted'], ['agreed', 'Agreed in writing']];
  const STANDING_NOTE = 'Any answer lets the run start. It is kept with the run and travels with every download.';
  const HYP_ASK = 'Hypotheses (optional)';
  const HYP_HELP = 'Name the concepts or groups whose relationship you expect, one per line.';
  const HYP_CONFIRMATORY = 'Only hypotheses stated here can be reported as confirmatory.';
  function renderBeforeTheRun() {
    $('#p3-standing').innerHTML = `<fieldset class="tr-q" data-q="data_standing"><legend>${esc(STANDING_ASK)}</legend>`
      + STANDING_KINDS.map(([v, l]) => `<label><input type="radio" name="ds_kind" value="${v}"/> ${esc(l)}</label>`).join('')
      + `<div id="ds-licensed" hidden><label>${esc(LICENCE_ASK)} <input type="text" id="ds-licence" maxlength="400"/></label>`
      + `<p>${esc(CONTACT_ASK)}</p>` + CONTACT_STATES.map(([v, l]) => `<label><input type="radio" name="ds_contact" value="${v}"/> ${esc(l)}</label>`).join('') + '</div>'
      + `<p class="tr-small">${esc(STANDING_NOTE)}</p><p class="tr-refused" data-refused-for="data_standing" hidden></p></fieldset>`;
    $$('input[name=ds_kind]').forEach((x) => { x.addEventListener('change', () => { $('#ds-licensed').hidden = dataKind() !== 'licensed'; }); });
    $('#p3-hypotheses').innerHTML = `<div class="tr-q"><p><label for="p3-hyp">${esc(HYP_ASK)}</label></p><p class="tr-small">${esc(HYP_HELP)}</p>`
      + `<textarea id="p3-hyp" rows="3" maxlength="4000"></textarea><p>${esc(HYP_CONFIRMATORY)}</p></div>`;
    showRefused(null);
  }
  function dataKind() { return ($('input[name=ds_kind]:checked') || {}).value || null; }
  // The standing as the API takes it, or null when no kind is chosen. A
  // licensed standing is sent as far as it is answered; the server says what
  // is missing.
  function dataStanding() {
    const kind = dataKind();
    if (!kind) return null;
    if (kind !== 'licensed') return { kind };
    return { kind, licence: ($('#ds-licence').value || '').trim(), rights_holder_contact: ($('input[name=ds_contact]:checked') || {}).value || null };
  }
  // §2 item 6: each sentence of the refusal beside the question it belongs
  // to. The server lists them in a fixed order (blanks, scale, data
  // standing), only those unanswered; the page works out the same list from
  // what it sent and pairs them. If the two lists differ, every sentence goes
  // under the button instead, so none is lost.
  function showRefused(sentences, sent) {
    $$('.tr-refused').forEach((p) => { p.textContent = ''; p.hidden = true; });
    if (!sentences || !sentences.length) return;
    const asked = run.check.questions.map((q) => q.id);
    const ids = NO_DEFAULT.filter((id) => asked.includes(id) && (sent || {})[id] == null);
    if (!(sent || {}).data_standing || (sent.data_standing.kind === 'licensed' && !(sent.data_standing.licence && sent.data_standing.rights_holder_contact))) ids.push('data_standing');
    const place = (id, text) => { const p = $(`.tr-refused[data-refused-for="${id}"]`); if (!p) return false; p.textContent = text; p.hidden = false; return true; };
    if (ids.length !== sentences.length || !ids.every((id, i) => place(id, sentences[i]))) stopLine(sentences.join(' '));
    const first = $('.tr-refused:not([hidden])'); if (first && first.scrollIntoView) first.scrollIntoView({ block: 'center' });
  }
  // §2 item 2 (D5): once the run is declared, the block column, the number
  // of blocks, the rows per block, and the blocks of unusual size.
  function renderBlocks() {
    const box = $('#p4-blocks'); if (!box) return;
    const b = run && run.declaration && run.declaration.blocks;
    if (!b) { box.innerHTML = ''; return; }
    const per = b.blocks ? (b.rows / b.blocks).toFixed(1) : '0';
    const flags = [];
    if (b.largest > 1) flags.push(`the largest has ${cnt(b.largest, 'row')}`);
    if (b.single_row_blocks) flags.push(`${cnt(b.single_row_blocks, 'submission')} ${b.single_row_blocks === 1 ? 'has' : 'have'} a single row`);
    box.innerHTML = `<div class="tr-card"><b>Submissions</b>: the submission column ${esc(b.column)} groups ${cnt(b.rows, 'row')} into ${cnt(b.blocks, 'submission')}, about ${per} rows each.`
      + (flags.length ? ` <span class="tr-small">Check the sizes: ${flags.join('; ')}.</span>` : '') + '</div>';
  }
  $('#p3-go').onclick = async () => {
    const answers = {};
    $$('.tr-q[data-q]').forEach((q) => { const v = $('input[type=radio]:checked', q); if (v) answers[q.dataset.q] = v.value; });
    const sm = $('#q-scale-max'); if (sm && sm.value) answers.scale_max = +sm.value;
    answers.roles = {}; $$('#p3-roles select').forEach((s) => { if (s.value !== run.check.roles[s.dataset.col]) answers.roles[s.dataset.col] = s.value; });
    // The merge build, step 1 (D8 and D7): the data standing, and the
    // hypotheses stated before the run. An unanswered standing is sent as
    // none: the server refuses it, and says why (§1B item 5).
    const standing = dataStanding(); if (standing) answers.data_standing = standing;
    answers.hypotheses = ($('#p3-hyp').value || '').split('\n').map((h) => h.trim()).filter(Boolean);
    const framing = { publish: ($('input[name=fq1]:checked') || {}).value === 'yes', attributes: $$('.fq2:checked').map((x) => x.value), not_sure_yet: $('#fq2-unsure').checked };
    $('#p3-go').disabled = true;
    clearStop(); showRefused(null);
    try {
      const t = await call('POST', `/runs/${run.run_id}/confirm`, { answers, framing, point_x: $('#tr-pointx').value });
      show('p4'); await runMain(t.task_id);
    } catch (e) {
      if (e.code === 'unanswered' && e.detail && Array.isArray(e.detail.unanswered)) showRefused(e.detail.unanswered, answers);
      else fail(e);
    } finally { $('#p3-go').disabled = false; }
  };

  // --- page 4 ---------------------------------------------------------------------
  function heat(canvas, labels, values, diverging) {
    const n = labels.length, ctx = canvas.getContext('2d');
    const pad = Math.min(160, 8 + Math.max(...labels.map((l) => l.length)) * 5.2);
    const top = 6;
    const cell = Math.max(3, Math.floor((canvas.width - pad) / n));
    canvas.height = top + n * cell + 6; ctx.clearRect(0, 0, canvas.width, canvas.height);
    let lim = 0; values.forEach((r) => r.forEach((v) => { lim = Math.max(lim, Math.abs(v)); })); lim = lim || 1;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const v = values[i][j]; let col;
      if (diverging) { const t = Math.max(-1, Math.min(1, v / lim)); col = t >= 0 ? `rgb(${255},${Math.round(255 * (1 - t))},${Math.round(255 * (1 - t))})` : `rgb(${Math.round(255 * (1 + t))},${Math.round(255 * (1 + t))},255)`; }
      else { const g = Math.round(255 * (1 - Math.max(0, Math.min(1, v)))); col = `rgb(${g},${g},${g})`; }
      ctx.fillStyle = col; ctx.fillRect(pad + j * cell, top + i * cell, cell, cell);
    }
    if (cell >= 7) {
      ctx.fillStyle = '#333'; ctx.font = `${Math.min(11, cell - 1)}px Barlow, sans-serif`; ctx.textAlign = 'right';
      labels.forEach((l, i) => ctx.fillText(l.slice(0, 26), pad - 4, top + i * cell + cell * 0.8));
    }
  }
  const STEP_LINES = [['declare', 'Reading how your file is set up'], ['binarise', 'Deciding what counts as \'present\''], ['admit', 'Setting aside documents and concepts that can\'t say anything about co-occurrence'], ['first_view', 'Drawing the first view'],
    ['associate', 'Measuring how far concepts appear together beyond what their frequencies predict'], ['stability', 'Splitting the corpus in half, many times, to find the groups that keep reappearing'], ['covariates', 'Relating each frame to the document details, to see who voices it'], ['structure', 'Reading the inside of each frame: which concepts set it apart, which are drawn towards another']];
  // AD's Addendum 2 of 3 Dec 2026, A3: no researcher can name a pair in this
  // version (no field for one; nothing reaches step 7), so the step isn't shown,
  // nor its running line. A1: "set it apart", "drawn towards" (CD accepted 7 Dec).
  const HIDDEN_LINE = /^Recording any specific pairs/;
  let fvDrawnFor = null;
  // The first view and the step lines, from the run's state: drawn as a live
  // run proceeds, and again whole when a stored result is opened at page 4.
  async function drawPage4() {
    renderBlocks();   // first: the counts don't wait for the first view, or depend on it
    if (run.first_view && fvDrawnFor !== run.run_id) {
      const fv = await call('GET', `/runs/${run.run_id}/first-view`);
      fvDrawnFor = run.run_id;
      heat($('#fv-canvas'), fv.concepts, fv.residuals, true);
      // AD brief of 20 Nov §3: the view is seriated (engine `_seriate`, the
      // leading eigenvectors of the residual matrix), so the clause about
      // placement is true of what is shown and stays until AD words it.
      $('#fv-caption').innerHTML = esc(`${fv.documents_admitted} documents and ${fv.concepts_admitted} concepts in play. Concepts that appear together more often than their frequencies predict are placed side by side: red means together more than expected, blue less. Drawn in ${fmtS(fv.seconds)}.`) + tip('p4.fv.caption');
    }
    const t = run.timings || {};
    $('#p4-lines').innerHTML = STEP_LINES.filter(([k]) => t[k] != null).map(([k, l]) => `<li class="done">${esc(l)}: ${fmtS(t[k])}${tip('p4.line.' + k)}</li>`).join('')
      + (run.running && run.running.line && !HIDDEN_LINE.test(String(run.running.line)) ? `<li>${esc(String(run.running.line).replace(/\.$/, ''))}…</li>` : '');
    if (!busy && frames && frames.defaults) renderDefaults();
  }
  function renderDefaults() {
    $('#p4-defaults').innerHTML = `<h3>What the app chose for you, and why${tip('p4.defaults.title')}</h3>` + frames.defaults.choices.map((c) => `<div class="tr-card"><b>${esc(c.fork)}</b>: ${esc(c.chosen)}.${c.reason ? ` <span class="tr-small">${esc(c.reason)}</span>` : ''}${c.id ? tip(c.id) : ''}</div>`).join('') + '<p class="tr-small">All five were chosen from the shape of your data before any result was seen.</p>';
  }
  async function runMain(taskId) {
    $('#p4-lines').innerHTML = ''; $('#p4-defaults').innerHTML = ''; fvDrawnFor = null; const t0 = Date.now();
    // AD brief of 24 Nov 2026 §3: the step and the time so far only. The
    // estimate (37 s shown, 1 min 38 s taken on the walk-through) returns when
    // it has been measured against real runs on the serving host and AD rules.
    progressStart('the main run', null);
    const done = await waitTask(taskId, async () => {
      run = await call('GET', `/runs/${run.run_id}`);
      progressLine(run.running && run.running.line);
      await drawPage4();
      $('#p4-time').textContent = 'This page so far: ' + fmtS((Date.now() - t0) / 1000);
    });
    progressEnd();
    // AD review of 12 Nov §5: a plain line, never G4's raw output; the
    // technical message is in the reviewer's report.
    // Trial brief v1.2 §2.2 (F4): the plain lines are sentences; the report
    // sentence is added once, and "couldn't continue" is not said before a
    // line that says the first view is still shown.
    if (done.state !== 'succeeded') {
      const er = done.error || {};
      // AD's brief to D2Dev of 2 Dec 2026, §2 rows 1 and 2: the server's line
      // names CorRes and says what follows, so the page adds no lead of its own.
      const plain = String(er.plain || "CorRes couldn't continue.").trim();
      const details = /reviewer's report\.?$/.test(plain) ? '' : " Details are in the reviewer's report.";
      stopLine(plain + details, { report: true }); return;
    }
    await refreshFrames();
    if (frames.defaults) renderDefaults();
    // §4.2: the page stays where it is; the work is ready, and Next waits.
    reached = Math.max(reached, 5); renderSteps(current()); renderNext(current()); ready('Your frames are ready');
  }

  // --- page 5 ---------------------------------------------------------------------
  async function refreshFrames() {
    if (!run) return;
    try { frames = await call('GET', `/runs/${run.run_id}/frames`); } catch (e) { if (e.status === 404) return; throw e; }
    run = await call('GET', `/runs/${run.run_id}`);
    renderFrames(); renderChecklist(); renderExport(); renderNotes(); renderStored(); renderRights();
    renderSteps(current()); renderNext(current());
    loadReadings();   // not awaited: the first reading of a large corpus takes several seconds
  }
  function concepts(list, withTarget, withFailed) { return list.length ? list.map((c) => esc(c.concept) + (withTarget && c.towards ? ` <span class="tr-small">(towards ${esc(c.towards)})</span>` : '') + (withFailed && (c.failed_test_plain || c.failed_test) ? ` <span class="tr-small">(${esc(c.failed_test_plain || c.failed_test)})</span>` : '')).join(', ') : '<span class="tr-small">none</span>'; }
  // AD's Addendum 3, C3: "best" says among what: the run's own range.
  function triedRange(f) {
    const ks = (f.by_k || []).filter((r) => r.evaluated !== false).map((r) => r.k);
    return ks.length ? `${Math.min(...ks)} to ${Math.max(...ks)}` : null;
  }
  // CD's handoff of 7 Dec 2026, G1: the same claim in two sentences. A run with
  // no tried range recorded keeps the line as built before.
  function chosenLine(nf, f) {
    const range = triedRange(f);
    return range ? `${nf}. CorRes tried ${range} groups; ${f.k} held up best.`
      : `${nf}, with ${cnt(f.k, 'group')} the number that held up best of those tried.`;
  }
  // OD's brief of 14 Dec 2026, the page rebuild, §1 (AD's handoff of 14 Dec §1):
  // "descriptive" and "confirmatory" are never printed for a frame; their
  // meanings are in the hover. PLACEHOLDER WORDING, pending CD.
  const CAN_SAY = 'This frame describes your documents. It has not yet been tested against a question you set.';
  const CAN_SAY_ALL = 'These frames describe your documents. They have not yet been tested against a question you set.';
  function renderFrames() {
    const f = frames;
    // Trial brief v1.2 §2.1 (F5): the frames' own tiers, listed when they differ.
    const tiers = f.frames.map((fr) => fr.tier);
    $('#p5-tier').innerHTML = (!tiers.length || tiers.every((t) => t === 'descriptive'))
      ? (isUpload()
        ? CAN_SAY_ALL + tip('p5.can_say') + ' The checks that test them take time to run. ' + (byMail()
          ? `If you'd like them, write to ${checksMail()}, quoting this run: ${runName()}, and we'll run them and email you the results.`
          : 'If you\'d like them, ask, and we\'ll run them and email you the results.')
        : CAN_SAY_ALL + tip('p5.can_say'))
      : tiers.every((t) => t === tiers[0])
        ? `How firm these frames are: <b>${esc(tiers[0])}</b>.` + tip('p5.tier.other')
        : `How firm these frames are: ${f.frames.map((fr) => `${esc(fr.name)} <b>${esc(fr.tier)}</b>`).join(', ')}.` + tip('p5.tier.other');
    // Once, as a next step, only where the researcher said yes to firming up for
    // publication (AD's handoff of 14 Dec §1; OD's brief of 14 Dec, the page
    // rebuild, §1.2). PLACEHOLDER WORDING, pending CD.
    if (run && run.framing && run.framing.publish) $('#p5-tier').innerHTML += `<p class="tr-next" data-placeholder="cd">You said you want to firm these up for publication. <a href="#" id="p5-reviewer-wants">Here is what your reviewer will want to know.</a></p>`;
    const rw = $('#p5-reviewer-wants'); if (rw) rw.onclick = (e) => { e.preventDefault(); show('p7'); };
    // B.6's caution, once the second grouping has run (AD response of 12 Nov §1.1).
    // AD note of 16 Nov §2.3: the figure is in the reviewer's report.
    if (f.b6_caution) $('#p5-tier').innerHTML += `<br><span class="tr-small">The two grouping methods agree only weakly, so where a concept sits depends partly on how the grouping is done.</span>${tip('p6.review.grouping.ari')}`;
    // A run started by a change after the first stop (AD note of 16 Nov §1.2).
    if (f.variation) $('#p5-tier').innerHTML += `<br><span class="tr-small">This run is a variation of run ${esc(f.variation.of)}: ${esc(f.variation.label.toLowerCase())}. Chosen after the first stop, so its results are exploratory.</span>`;
    // AD's Addendum 2 of 3 Dec 2026, A2: each card is headed "Frame A (F1)", as
    // in pluralitie and the reviewer's report; the name the researcher gives
    // it follows, in its own box.
    const letterOf = Object.fromEntries(f.frames.map((fr) => fr.id).sort().map((id, i) => [id, `Frame ${'ABCDEFGHIJKLMNOP'[i]}`]));
    $('#p5-table').innerHTML = f.frames.map((fr) => `<div class="tr-frame">
      <h3 class="tr-frame-head">${esc(letterOf[fr.id])} (${esc(fr.id)})</h3>
      <input class="tr-name" data-frame="${esc(fr.id)}" value="${esc(fr.name)}" aria-label="Your name for ${esc(letterOf[fr.id])}"/> ${fr.tier === 'descriptive' ? '' : `<span class="tr-small">How firm it is: ${esc(fr.tier)}</span>${tip('p5.frame.tier')}`}
      <div class="k">What you can say</div><div data-placeholder="cd">${esc(CAN_SAY)}${tip('p5.can_say')}</div>
      ${fr.relabelled ? `<div class="tr-small">This isn't a frame within any one kind of document: it appears only when the kinds are pooled (${esc(fr.relabelled)}). It marks a difference between them.${tip('p5.frame.relabelled')}</div>` : ''}
      <div class="k">Sets this frame apart${tip('p5.frame.distinguishing')}</div><div>${fr.distinguishing_note ? `<span class="tr-small">${esc(fr.distinguishing_note)}</span>` : concepts(fr.distinguishing)}</div>
      <div class="k">Drawn towards another frame${tip('p5.frame.bridging')}</div><div>${concepts(fr.bridging_candidates, true)}</div>
      <div class="k">Weakly placed${glossTip('distinguishing-bridging-diffuse')}</div><div>${concepts(fr.diffuse, false, true)}</div>
      ${fr.method_contingent.length ? `<div class="k">Depends on the grouping method${tip('p5.frame.contingent')}</div><div>${concepts(fr.method_contingent)}</div>` : ''}
      ${fr.outside_support.length ? `<div class="k">Too rare or too common to say anything${tip('p5.frame.outside')}</div><div>${concepts(fr.outside_support)}</div>` : ''}
      <div class="k">Who voices this frame${tip('p5.frame.shares')}</div>${fr.shares_by_population.some((s) => s.share != null) ? `<ul>${fr.shares_by_population.filter((s) => s.share != null).map((s) => `<li>${esc(s.population)} (${esc(s.detail)}; ${cnt(s.documents, 'document')}, about ${s.mean_concepts_per_document.toFixed(1)} concepts each): ${s.share.toFixed(2)}</li>`).join('')}</ul>` : '<div class="tr-small">no category details, so who voices it isn’t shown</div>'}
    </div>`).join('') + (f.unplaced.length ? `<div class="tr-frame"><div class="k">In no frame${tip('p5.unplaced')}</div><div>${concepts(f.unplaced)}</div></div>` : '')
      + (f.number_of_frames === 0 ? `<p>No group held up well enough to be called a frame, so everything here describes your documents: a picture of this corpus, not a finding about frames.${tip('p5.no_frame')}</p>` : '');
    $$('input.tr-name').forEach((inp) => { inp.onchange = async () => { await call('POST', `/runs/${run.run_id}/frames/${inp.dataset.frame}/name`, { name: inp.value }); refreshFrames(); }; });
    if (f.consensus) heat($('#sd-canvas'), f.consensus.concepts, f.consensus.values, false);
    const nf = `${cnt(f.number_of_frames, 'frame')} among ${cnt(+f.number_of_groups, 'group')}`;
    $('#p5-chosen').innerHTML = `<h3>What the app chose, and why</h3><p>${f.k === f.recommended_k ? `${chosenLine(nf, f)}${tip('p5.chosen.k')}` : `${nf}; you chose ${cnt(f.k, 'group')}, where ${f.recommended_k} held up best.${tip('p5.chosen.k_other')}`}</p>
      <table class="tr-k"><tr><th>Number of groups</th>${f.by_k.map((r) => `<td>${r.k}</td>`).join('')}</tr><tr><th>How well it held up${tip('p5.chosen.table')}</th>${f.by_k.map((r) => `<td>${r.evaluated ? r.reproducibility.toFixed(3) : 'not tried'}</td>`).join('')}</tr></table>
      ${f.compositional ? `<p class="tr-small">Your values are shares of a whole, so some of the 'together' and 'apart' between concepts is forced by the arithmetic. Read the frames with that in mind. Who voices each frame is not affected.${tip('p5.compositional')}</p>` : ''}
      <details class="tr-settings tr-small" id="values-used"><summary>Settings used in this run (all provisional)</summary><p id="values-used-text"></p></details>`;
    // Trial brief v1.2 §2.2 (F16): the counts come from the parameter record,
    // which the frames view carries as `settings`, not from this file.
    const pv = f.settings;
    // AD's brief to D2Dev of 2 Dec 2026, §2 row 5: the settings opened in a
    // pop-up cut off at the window's edge, and went after six seconds. They
    // now open in place, in the page's own width, at phone width too.
    $('#values-used-text').textContent = (pv
      ? `${pv.permutations} shuffles for the chance line; ${pv.splits} splits; ${pv.kmeans_starts} starts per grouping; ${pv.signal_shuffles} shuffles per concept for the pattern test; concepts count when in ${pv.support_min_documents} or more documents and fewer than ${Math.round(pv.support_max_share * 100)}%; at least ${pv.minimum_documents} documents and ${pv.minimum_concepts} concepts; class cut-offs ${pv.cutoff_own}, ${pv.cutoff_pull} and ${pv.cutoff_concentration}. All provisional.`
      : 'Every setting is in the settings record, in the download for your reviewer.');
    const w = f.where_you_stand;
    $('#p5-where').innerHTML = `<h3>Where you stand</h3>
      ${w.meets_reporting_minimum ? '' : `<p class="tr-small">Taken before the chance check: not yet enough to report from.${tip('p5.where.before')}</p>`}
      <ul>${w.how_firm.map((x) => `<li>${esc(x.sentence)}${x.academic ? rawTip(x.academic + (x.read_more_url ? '' : '\n\n' + x.read_more), x.read_more_url) : tip('p5.where.firm.' + x.tier)}</li>`).join('')}</ul>
      <p class="draft">Sentences you can use (draft wording):</p><ul>${w.sentences_you_can_use.map((s) => `<li>${esc(s.sentence)}</li>`).join('')}</ul>
      <p>${isUpload() ? 'Still to do: ☐ The checks against chance (on request)' : w.checklist_unticked.length ? 'Still to do: ' + w.checklist_unticked.map((m) => `☐ ${esc(m.item)}`).join(' · ') : 'Every checklist item has been run.'}</p>`;
    renderAskP5();
    sideStep();
    const t = run.timings || {};
    $('#p5-time').textContent = 'The main run took ' + fmtS(['associate', 'stability', 'covariates', 'structure', 'pairs'].reduce((a, k) => a + (+t[k] || 0), 0));
  }

  // --- page 5: Ask for the checks (AD brief of 24 Nov 2026 §2) -------------------
  // For a researcher's own file only. AD's brief to D2Dev of 2 Dec 2026, §2
  // row 4 and §3.4: the request is sent to info@ebono.au by the server, with
  // the run's name, the account's email and the date, and recorded in the
  // run. The page confirms only a request the server says it sent; if it
  // couldn't be sent, the page says so. Until 2 Dec page 6 opened a mailto:
  // link (a blank page without a mail program) and page 5 only noted it.
  const asked = () => ((run && run.check_requests) || []).some((r) => r.sent);
  async function sendCheckRequest() {
    const out = await call('POST', `/runs/${run.run_id}/checks/request`);
    run = await call('GET', `/runs/${run.run_id}`);
    return out;
  }
  function askButton(box, id) {
    box.insertAdjacentHTML('beforeend', `<button class="tr-btn tr-primary" id="${id}">Ask for the checks</button>`);
    const btn = $('#' + id);
    btn.onclick = async () => {
      btn.disabled = true;
      try {
        const out = await sendCheckRequest();
        askedSentence(box, out.email || await signedInEmail());
      } catch (e) { btn.disabled = false; fail(e); }
    };
  }
  // The sign-in email, from the platform's account route; null if the page
  // cannot read it, and the sentence then names no address.
  async function signedInEmail() {
    try {
      if (typeof window.getToken !== 'function') return null;
      const tok = await window.getToken(); if (!tok) return null;
      const r = await fetch(`${C.apiBase || ''}/v1/account`, { headers: { Authorization: `Bearer ${tok}` } });
      if (!r.ok) return null;
      const j = await r.json();
      return (j && j.person && j.person.email) || null;
    } catch (e) { return null; }
  }
  // §4's draft, CD accepted 7 Dec.
  function askedSentence(box, email) {
    box.innerHTML = `<p class="tr-asked">Your request has been sent. We'll email the results to ${email ? esc(email) : 'the email you signed in with'}, with the records your reviewer will want.</p>`;
  }
  // CD's handoff of 4 Dec, A9 and A10: until this server can send a request
  // (mail set up), the offer names info@ebono.au and no request button shows.
  function byMail() { return !(run && run.checks_by_request); }
  // AD's Addendum 5 of 4 Dec 2026, §1: the offer by mail names the run, the
  // address opens an email already headed with it, and the name is plain text
  // a researcher can select and copy whole (CD's A9, with the name inserted).
  function runName() { return `<b class="tr-runname">${esc(run.run_id)}</b>`; }
  function checksMail() {
    return `<a href="mailto:info@ebono.au?subject=${encodeURIComponent('CorRes checks: ' + run.run_id)}">info@ebono.au</a>`;
  }
  async function renderAskP5() {
    const box = $('#p5-ask'); if (!box) return;
    if (!isUpload()) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    if (asked()) { askedSentence(box, await signedInEmail()); return; }
    // Page 6's offer, here since page 6 left the flow (the page rebuild brief, §6).
    if (byMail()) {
      box.innerHTML = `<p>The checks test your frames against chance, under other settings and with a second grouping method. Write to ${checksMail()}, quoting this run: ${runName()}, and we'll run them for you and email you the results, with the records your reviewer will want.</p>`;
      return;
    }
    box.innerHTML = '';
    askButton(box, 'p5-ask-btn');
  }

  // The side step to pluralitie, from pages 5 and 6 (AD's brief to D2Dev of
  // 3 Dec 2026 v1.1, §2 row 5): this analysis, by its reference, only where
  // pluralitie is switched on for this host (apps-enabled.php). Where it is
  // off (Record 007 promotes with pluralitie off at edu), neither page shows
  // a link to it, and no CorRes text promises it: CorRes speaks only for
  // itself (AD's brief of 1 Dec §2.1). A missing flag counts as off.
  function sideStep() {
    const on = !!(window.APPS_ENABLED && window.APPS_ENABLED.pluralitie) && !!(run && run.run_id);
    for (const p of ['p5', 'p6']) {
      const next = $(`#${p}-next`), link = $(`#${p}-pluralitie`);
      if (!next || !link) continue;
      if (on) link.href = `/apps/pluralitie/?run=${encodeURIComponent(run.run_id)}`;
      else link.removeAttribute('href');
      next.hidden = !on;
    }
  }

  // --- page 6 ---------------------------------------------------------------------
  let liveItem = false;
  // AD's brief to D2Dev of 1 Dec 2026, item 15 (Annexe v2.2 §4.6): a finished
  // check shows only its "done in" time and an unfinished one no estimate. The
  // estimates were false: standard reruns "about 17 min 12 s" against 7 h 30 min
  // taken, the chance check "about 5 min" against 8 min 49 s.
  function renderChecklist() {
    const f = frames; if (!f) return;
    sideStep();
    if (isUpload()) { renderAskForChecks(); return; }
    $('#p6-ask').hidden = true; $('#p6-items').hidden = false;
    const review = f.checklist.find((i) => i.state === 'done' && !i.acknowledged);
    const rv = $('#p6-review');
    if (review && review.review) {
      rv.hidden = false;
      const rvars = reviewVars(review.result);
      rv.innerHTML = `<b>${esc(review.title)}: what changed</b><ul>${(review.review.lines || []).map((l, n) => `<li>${esc(l)}${tip((review.review.line_ids || [])[n] || '', rvars)}</li>`).join('')}${(review.review.tiers_changed || []).map((l) => `<li>${esc(l)}</li>`).join('')}</ul><button class="tr-btn tr-primary" id="ack">I've read this</button>`;
      $('#ack').onclick = async () => { await call('POST', `/runs/${run.run_id}/checklist/${review.key}/acknowledge`); refreshFrames(); };
    } else rv.hidden = true;
    $('#p6-items').innerHTML = f.checklist.filter((i) => i.shown).map((i) => {
      const can = i.available && !liveItem && !review && i.state !== 'running';
      return `<li class="tr-item"><div class="lab">${esc(i.label)}${tip('p6.item.label.' + i.label)}${i.state === 'done' ? ' · done in ' + fmtS(i.seconds) : ''}</div>
        <b>${esc(i.title)}</b>${tip('p6.item.' + i.key + '.title')}: ${esc(i.question)}<br><span class="tr-small">${[i.available ? '' : 'available after the chance check', i.key === 'compare_types' ? 'offered because ' + i.tracked.map((t) => `${esc(t.frame)} is strongly tied to ${esc(t.detail)}`).join('; ') : ''].filter(Boolean).join(' · ')}</span><br>
        ${i.key === 'bridging_readings' ? '<button class="tr-btn" data-bridge>Read the shared concepts</button>' : (P6_READ_ONLY ? '' : `<button class="tr-btn ${can ? 'tr-primary' : ''}" data-item="${i.key}" ${can ? '' : 'disabled'}>${i.state === 'done' ? 'Run again' : 'Run'}</button>`)}
        ${i.state === 'failed' ? `<div class="tr-small">This item couldn't finish: ${esc(i.plain_error || 'it stopped')}</div>` : ''}</li>`;
    }).join('');
    $$('[data-item]').forEach((b) => { b.onclick = () => runItem(b.dataset.item); });
    $$('[data-bridge]').forEach((b) => { b.onclick = showBridging; });
    $('#p6-notin').innerHTML = f.not_in_trial.map((x) => `<li>${esc(x)}: not in this version</li>`).join('');
    renderVariations();
  }
  // AD's note of 23 Nov 2026 §2: at launch a researcher's own file runs to its
  // frames, and the checks are run by the fleet on request. The button opens an
  // email to the address the edu pages publish, its subject naming the run.
  function renderAskForChecks() {
    $('#p6-review').hidden = true; $('#p6-items').hidden = true; $('#p6-items').innerHTML = '';
    $('#p6-variations').innerHTML = ''; $('#p6-bridging').innerHTML = '';
    // §2 row 6: no duration (Annexe v2.2 §4.6); §3.4: the offer, with no time promise.
    const box = $('#p6-ask');
    box.hidden = false;
    if (asked()) { signedInEmail().then((em) => askedSentence(box, em)); }
    else {
      box.innerHTML = byMail()
        ? `<p>The checks test your frames against chance, under other settings and with a second grouping method. Write to ${checksMail()}, quoting this run: ${runName()}, and we'll run them for you and email you the results, with the records your reviewer will want.</p>`
        : "<p>The checks test your frames against chance, under other settings and with a second grouping method. Ask, and we'll run them for you and email you the results, with the records your reviewer will want.</p>";
      if (!byMail()) askButton(box, 'p6-ask-btn');
    }
    $('#p6-notin').innerHTML = frames.not_in_trial.map((x) => `<li>${esc(x)}: not in this version</li>`).join('');
  }
  // Page 6: settings the researcher can change after the first stop (AD note of 16 Nov §1.2).
  function renderVariations() {
    const f = frames, box = $('#p6-variations'); if (!box) return;
    // Read-only (amendment 1 §2): no setting can be changed from here.
    if (P6_READ_ONLY) { box.innerHTML = ''; return; }
    const list = f.variations || [];
    box.innerHTML = (list.length || f.variation) ? '<h3>Settings you can change</h3>'
      + list.map((v) => `<div class="tr-card"><b>${esc(v.label)}</b><br><span class="tr-small">This starts a new run, with its own chance check. Chosen now, after the first stop, its results are exploratory.</span><br>
        <button class="tr-btn" data-variation="${esc(v.key)}" ${liveItem ? 'disabled' : ''}>Start the new run</button>
        ${v.runs.map((r) => `<br><a href="#" data-open-run="${esc(r)}">Open run ${esc(r)}</a>`).join('')}</div>`).join('')
      + (f.variation ? `<p class="tr-small">This run changed one setting from run <a href="#" data-open-run="${esc(f.variation.of)}">${esc(f.variation.of)}</a>: ${esc(f.variation.label.toLowerCase())}.</p>` : '') : '';
    $$('[data-variation]').forEach((b) => { b.onclick = () => runVariation(b.dataset.variation); });
    $$('[data-open-run]').forEach((a) => { a.onclick = async (e) => { e.preventDefault(); run = await call('GET', `/runs/${a.dataset.openRun}`); await refreshFrames(); show('p5'); }; });
  }
  async function runVariation(key) {
    if (P6_READ_ONLY) return;
    liveItem = true; renderChecklist();
    try {
      const out = await call('POST', `/runs/${run.run_id}/variations`, { change: key });
      run = out.run; frames = null; fvDrawnFor = null;
      progressStart('the new run', null); // AD brief of 24 Nov §3
      await waitTask(out.task_id, async () => {
        const r = await call('GET', `/runs/${run.run_id}`);
        progressLine(r.running ? r.running.line : 'Working');
      });
    } catch (e) { fail(e); }
    progressEnd(); liveItem = false; await refreshFrames();
    // §4.2: the new run's frames are ready; Next goes to them, the page stays.
    nextOverride = 'p5'; renderNext(current()); ready('Your frames are ready');
  }
  // Page 6 is read-only, and `runVariation` above refuses with it. The two
  // variations of the merge build's step 2 start from Your frames, here. `run` stays the run on the page until the new one has
  // succeeded, so nothing done meanwhile lands on the wrong run.
  async function runStep2Variation(key, value) {
    if (liveItem) return;
    clearStop(); liveItem = true; renderChecklist(); renderReadings();
    let next = null;
    try {
      const out = await call('POST', `/runs/${run.run_id}/variations`, value === undefined ? { change: key } : { change: key, value });
      progressStart('the new run', null); // AD brief of 24 Nov §3
      const done = await waitTask(out.task_id, async () => {
        const r = await call('GET', `/runs/${out.run.run_id}`);
        progressLine(r.running ? r.running.line : 'Working');
      });
      if (done && done.state !== 'succeeded') stopLine(String((done.error || {}).plain || "CorRes couldn't continue.").trim());
      else next = await call('GET', `/runs/${out.run.run_id}`);
    } catch (e) { fail(e); }
    progressEnd(); liveItem = false;
    if (next) { run = next; frames = null; fvDrawnFor = null; }
    await refreshFrames();
    if (!next) return;
    // §4.2: the new run's frames are ready; Next goes to them, the page stays.
    if (current() !== 'p5') { nextOverride = 'p5'; renderNext(current()); }
    ready('Your frames are ready');
  }
  // Values a review line's hover refers to ({ref}, {s}): the chance check's own.
  function reviewVars(res) {
    if (!res || !res.strength) return {};
    const f = (x) => (x == null ? '' : (+x).toFixed(3));
    return { ref: f(res.strength.reference), s: f(res.spread) };
  }
  async function runItem(key) {
    if (P6_READ_ONLY) return;
    liveItem = true; renderChecklist();
    const item = frames.checklist.find((i) => i.key === key) || { title: key }; const t0 = Date.now();
    progressStart(item.title, null, 'Nothing else starts while this runs. You can rename frames, browse the table and read the shared concepts.');
    try {
      const t = await call('POST', `/runs/${run.run_id}/checklist`, { item: key });
      await waitTask(t.task_id, async () => {
        const r = await call('GET', `/runs/${run.run_id}`);
        progressLine(r.running ? r.running.line : 'Working');
      });
    } catch (e) { fail(e); }
    progressEnd(); liveItem = false; await refreshFrames();
    $('#p6-time').textContent = `The last item took ${fmtS((Date.now() - t0) / 1000)}`;
  }
  // The stored value is the method's word; the label is AD's plain one (12 Nov).
  const READINGS = [['shared priority', 'shared priority'], ['distinct framings of the same problem', 'two framings of the same problem'], ['explicit disagreement', 'explicit disagreement'], ['co-mention only', 'mentioned together, nothing more']];
  async function showBridging() {
    const list = await call('GET', `/runs/${run.run_id}/bridging`);
    $('#p6-bridging').innerHTML = '<h3>Reading the shared concepts</h3>' + (list.length ? list.map((b) => `<div class="tr-card"><b>${esc(b.concept)}</b> sits in ${esc(b.frame)} and is pulled towards ${esc(b.towards)}: ${cnt(b.document_count, 'document')} ${b.document_count === 1 ? 'carries' : 'carry'} it alongside concepts from both.
      <div class="tr-doclist">${b.documents.slice(0, 60).map((d) => `${esc(d.document)} ${esc(d.label)}: with ${esc(d.with_own.join(', '))} | ${esc(d.with_other.join(', '))}`).join('<br>')}</div>
      <label>What the overlap means, in your reading${tip('p6.bridging.reading')} <select data-reading="${esc(b.concept)}"><option value="">not yet read</option>${READINGS.map(([v, l]) => `<option value="${esc(v)}" ${b.reading && b.reading.reading === v ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></label></div>`).join('') : '<p>No concept in this run is shared between frames.</p>');
    $$('[data-reading]').forEach((s) => { s.onchange = async () => { if (!s.value) return; await call('POST', `/runs/${run.run_id}/bridging/reading`, { concept: s.dataset.reading, reading: s.value }); toast('Reading recorded.'); }; });
  }

  // --- page 7 ---------------------------------------------------------------------
  // The two baskets fetch with the sign-in token, as every other call on the
  // page does, and hand the browser the response. A plain link or a new window
  // carries no token, so the engine answered `unauthenticated` to a signed-in
  // researcher at step 7 (AD handoff to OD of 20 Nov §3; OD brief of 21 Nov §1).
  async function downloadReviewer() {
    try {
      const r = await fetchExport(`/runs/${run.run_id}/export/reviewer`);
      const url = URL.createObjectURL(await r.blob());
      const a = document.createElement('a'); a.href = url; a.download = exportName(r, `corres_${run.run_id}_for_your_reviewer.zip`); a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) { fail(err); }
  }
  // Item 7 (OD's brief to D2Dev of 13 Dec 2026, §5): the whole piece of work.
  async function downloadWhole() {
    try {
      const r = await fetchExport(`/runs/${run.run_id}/export/whole`);
      const url = URL.createObjectURL(await r.blob());
      const a = document.createElement('a'); a.href = url; a.download = exportName(r, `corres_${run.run_id}_whole.zip`); a.click();
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) { fail(err); }
  }
  async function fetchExport(path) {
    const headers = { 'X-Request-Id': crypto.randomUUID() };
    if (typeof window.getToken === 'function') {
      const tok = await window.getToken();
      if (tok) headers['Authorization'] = `Bearer ${tok}`;
    }
    const r = await fetch(API + path, { headers });
    if (!r.ok) {
      let d = null; try { d = (await r.json()).detail; } catch (e) { /* not JSON */ }
      const msg = typeof d === 'string' ? d : (d && d.message) || `Something went wrong (${r.status}). Try again; if it repeats, note it here.`;
      const err = new Error(msg); err.status = r.status; err.detail = d; err.code = d && typeof d === 'object' ? d.code : null; throw err;
    }
    return r;
  }
  const exportName = (r, fallback) => { const m = /filename="?([^";]+)"?/.exec(r.headers.get('Content-Disposition') || ''); return m ? m[1] : fallback; };
  // --- what each document says (the merge build, step 2) --------------------------
  // D2Dev's brief to D1Dev of 31 Dec 2026, step 2, §2, carrying OD's brief of
  // that day, §2. The words are AD's rulings (AD's note of 31 Dec 2026,
  // ebono_governance #156, §2, rows 1 to 24), on OD's instruction to build
  // from them. Plain tables: the new stop 1 is build step 3.
  let readings = null, readingsFor = null;
  const INSUFFICIENT = 'insufficient evidence';
  // The API's strings as they stood at artie 21c7d6f, each with AD's ruling.
  // Anything else is shown as it comes, so once the API carries AD's words
  // this list does nothing and can go.
  const AD_WORDS = {
    'Wide mention, not agreement: shared association is not agreement (B.1).': 'Common ground is wide mention, connected alike in each group. It is not agreement.',
    'The claim it supports is convergence on the same coded data, never independence.': 'This shows whether two methods converge on the same coded data. It is not independent confirmation.',
    'step 5': 'chosen by the method',
    'the default [G]': 'provisional default',
    'The emphasis threshold is a quantile from 0.5 to below 1.': 'The emphasis threshold must be at least 0.5 and below 1 (0.95 is the 95th percentile).',
    'the chance check has not run': 'the chance check has not run yet',
    'the frames fail the chance check': 'the frames do not stand above chance',
    'insufficient evidence: no frame has a vocabulary': 'insufficient evidence: no frame has concepts to score',
    'not built: the draft does not define evenness; a question for AD': 'not yet available',
    'not built: it needs the draws of stop 3': 'not yet available: it needs the firming-up draws',
  };
  const THRESHOLD_RANGE = AD_WORDS['The emphasis threshold is a quantile from 0.5 to below 1.'];
  function said(t) {
    const s = String(t == null ? '' : t);
    if (Object.prototype.hasOwnProperty.call(AD_WORDS, s)) return AD_WORDS[s];
    const k = /^the run has no consensus at k = (\d+)$/.exec(s);
    if (k) return `no split-half agreement was computed at ${k[1]} groups`;
    return /^not available: /.test(s) ? 'not available on this server' : s;
  }
  const withWhy = (o) => said(o.status) + (o.why ? `: ${said(o.why)}` : '');
  // A figure, or the words: never a blank, and never a zero that stands for
  // "we can't say" (OD §2.1).
  const figure = (v, places) => (typeof v === 'number' && Number.isFinite(v) ? (places == null ? String(v) : v.toFixed(places)) : INSUFFICIENT);
  const table = (heads, rows) => `<div class="tr-scroll"><table class="tr-k"><tr>${heads.map((h) => `<th>${esc(h)}</th>`).join('')}</tr>${rows.map((r) => `<tr>${r.map((c, i) => (i ? `<td>${esc(c)}</td>` : `<th>${esc(c)}</th>`)).join('')}</tr>`).join('')}</table></div>`;
  // "Frame A (F1)", as the cards above are headed; and "F1+F2" as both. The
  // readings also cover groups that did not hold up as frames, which have no
  // card, so those are called groups.
  function frameWords(id) {
    const i = frames.frames.map((fr) => fr.id).sort().indexOf(id);
    return i < 0 ? `Group ${id}` : `Frame ${'ABCDEFGHIJKLMNOP'[i]} (${id})`;
  }
  const combination = (label) => (['neither', 'none', INSUFFICIENT].includes(label) ? label : label.split('+').map(frameWords).join(' and '));
  // AD's row 7: strong presence has two rules, one for ratings and one for
  // counts. The API doesn't yet say which data these are (`data_type`, asked
  // of D2Dev); until it does, both are given. After "each document against
  // its own highest code" neither is the rule, so the name stands alone.
  function presenceWords(rule) {
    if (rule === 'any mention') return 'any mention: any value above zero';
    if (rule !== 'strong presence') return said(rule);
    const chosen = (((frames.defaults || {}).choices || []).find((c) => /^your data are yes\/no/.test(c.chosen || '')) || {}).chosen;
    const type = readings.values_used.data_type || (chosen ? 'presence' : null);
    if (type === 'presence') return chosen || rule;
    if (type === 'percentage' || (frames.variation && frames.variation.change === 'normalise')) return rule;
    const rating = 'above half the declared scale', count = 'above half the mean non-zero value';
    return `${rule}: ${type === 'rating' ? rating : type === 'count' ? count : `${rating} (ratings), or ${count} (counts)`}`;
  }
  async function loadReadings() {
    const of = run.run_id;
    if (readingsFor !== of) { readings = null; readingsFor = of; }
    if (run.stage !== 'first_stop') { renderReadings(); return; }
    renderReadings(readings ? '' : 'Reading each document. This can take a few seconds the first time.');
    try {
      const got = await call('GET', `/runs/${of}/readings`);
      if (!run || run.run_id !== of) return;   // another run was opened meanwhile
      readings = got; renderReadings();
    } catch (e) {
      if (!run || run.run_id !== of) return;
      // 409: not there yet. 404: a server without this step.
      renderReadings(e.status === 409 || e.status === 404 ? '' : e.message);
    }
  }
  function valuesTable(r) {
    const u = r.values_used, v = r.placement.values || {};
    const rows = [['Presence rule', presenceWords(u.presence_rule), frames.variation && frames.variation.change === 'any_mention' ? 'you' : 'provisional default'],
      ['Number of groups', figure(u.number_of_groups), said(u.number_of_groups_chosen_by)],
      ['Emphasis threshold', figure(u.emphasis_threshold), said(u.emphasis_threshold_chosen_by)]];
    // AD's note, §1 item 1: fixed, and shown.
    if (v.presence_share != null) rows.push(['Share of a frame’s vocabulary needed to raise it', figure(v.presence_share), 'provisional default, fixed']);
    if (v.emphasis_shuffles != null) rows.push(['Shuffles behind “expected by chance”', figure(v.emphasis_shuffles), 'provisional default, fixed']);
    return table(['Value', 'In this run', 'Chosen by'], rows);
  }
  function framesTable(p) {
    const e = p.emphasis || {}, on = e.status === 'computed';
    return table(['Frame', 'Vocabulary', 'Vocabulary size', 'Presence threshold', 'Emphasis threshold (score)', 'Documents that raise it', 'Documents that emphasise it', 'Expected by chance'],
      p.frames.map((g) => {
        const v = p.vocabularies[g];
        const basis = v.basis === INSUFFICIENT ? `${INSUFFICIENT}${v.why ? `: ${said(v.why)}` : ''}` : v.basis + (v.test ? `; ${withWhy(v.test)}` : '');
        const emph = (o, places) => (on ? figure((o || {})[g], places) : said(e.status));
        return [frameWords(g), basis, v.size ? figure(v.size) : INSUFFICIENT, v.presence_threshold ? `${v.presence_threshold} of ${v.size}` : INSUFFICIENT,
          emph(e.threshold, 2), v.size ? figure(p.raises_count[g]) : INSUFFICIENT, emph(e.count), emph(e.chance_count, 1)];
      }));
  }
  function crossTable(p) {
    if ((p.emphasis || {}).status !== 'computed') return `<p>${esc(said((p.emphasis || {}).status))}</p>`;
    const last = (a, b) => (a === INSUFFICIENT) - (b === INSUFFICIENT) || a.localeCompare(b);
    const by = p.raises_by_emphasis, cols = Array.from(new Set(Object.values(by).flatMap((x) => Object.keys(x)))).sort(last);
    return table(['Raises', ...cols.map((c) => `Emphasises: ${combination(c)}`)], Object.keys(by).sort(last).map((a) => [combination(a), ...cols.map((c) => figure(by[a][c] || 0))]));
  }
  function commonGround(cg, p) {
    if (cg.status !== 'computed') return `<p>${esc(said(cg.status))}</p>`;
    return `<p>${esc(said(cg.meaning))}</p>` + table(['Frames', 'Holders', 'Overlap', 'Candidate openings', 'The frontier'], cg.pairs.map((x) => {
      const ok = x.status === 'computed';
      const holders = x.frames.map((g, i) => `${frameWords(g)}: ${p.vocabularies[g].size ? x.holders[i] : INSUFFICIENT}`).join('; ');
      return [x.frames.map(frameWords).join(' and '), holders, ok ? figure(x.overlap) : said(x.status), ok ? figure(x.openings) : said(x.status), ok ? (x.frontier.join(', ') || 'none') : said(x.status)];
    }));
  }
  function comparison(c) {
    if (c.status !== 'computed') return `<p>${esc(said(c.status))}</p>`;
    const measured = (label, x) => [label, ...['observed', 'chance_95th', 'chance_median', 'share_of_chance_at_or_above'].map((k) => figure(x[k], 3))];
    const waiting = (label, x) => [label, ...Array(4).fill(said((x || {}).status) || 'not yet available')];
    const rows = c.direction_follows_profiles.map((x) => measured(`Does direction ${x.direction} follow the frame profiles? (R²)`, x));
    rows.push(measured('Do the two methods group documents alike? (adjusted Rand)', c.group_documents_alike));
    // The slot for evenness (AD's note, §1 item 4). D2Dev adds the row; the
    // page expects it here, in the shape of the others, with the top-ten
    // count beside it as `top_ten_in_both`.
    const same = c.same_common_ground || {}, SAME = 'Do they share the same common ground?';
    rows.push('observed' in same ? measured(`${SAME} (rank correlation of evenness)`, same) : waiting(SAME, same));
    if ('top_ten_in_both' in same) rows.push([`${SAME} (concepts in both top-ten lists)`, figure(same.top_ten_in_both), ...Array(3).fill('no chance reference yet (provisional)')]);
    rows.push(waiting('Where do they disagree about a concept?', c.disagreement_by_concept));
    return `<p>${esc(said(c.claim))}</p>` + table(['Comparison', 'Observed', 'Random groupings, 95th percentile', 'Random groupings, median', 'Share of random groupings at or above'], rows);
  }
  // The two variations of this step. They stand here, and not in page 6's
  // list, because page 6 is out of the flow and read-only (14 Dec 2026).
  const STEP_2_VARIATIONS = ['any_mention', 'groups'];
  function step2Variations() {
    return (frames.variations || []).filter((v) => STEP_2_VARIATIONS.includes(v.key)).map((v) => `<div class="tr-card"><b>${esc(v.label)}</b><br>`
      + `<span class="tr-small">${esc(v.key === 'groups' ? `From the most reproducible number of groups${v.current ? ` (${v.current})` : ''}, to the number of groups you chose.` : `From ${presenceWords('strong presence')}, to ${presenceWords('any mention')}.`)}`
      + ' This starts a new run, with its own chance check. Chosen now, after the first stop, its results are exploratory.</span><br>'
      + (v.values ? `<label>Number of groups <select id="p5-groups"><option value="">Choose</option>${v.values.map((n) => `<option value="${+n}">${+n}</option>`).join('')}</select></label> ` : '')
      + `<button class="tr-btn" data-step2-variation="${esc(v.key)}" ${liveItem || v.values ? 'disabled' : ''}>Start the new run</button>`
      + v.runs.map((r) => `<br><a href="#" data-step2-run="${esc(r)}">Open run ${esc(r)}</a>`).join('') + '</div>').join('');
  }
  function renderReadings(note) {
    const box = $('#p5-readings'), dl = $('#p7-readings'); if (!box) return;
    if (dl) dl.hidden = !readings;
    if (!readings || !frames) { box.innerHTML = note ? `<p class="tr-small">${esc(note)}</p>` : ''; box.hidden = !note; return; }
    const r = readings, p = r.placement, line = `<p class="tr-exploratory">${esc(r.exploratory)}</p>`;
    const none = p.documents_insufficient, two = p.emphasises_two_or_more;
    box.hidden = false;
    box.innerHTML = `<h3>What each document says</h3>${line}
      <h4>The values this run used</h4>${valuesTable(r)}
      <p><label>Emphasis threshold <input type="number" id="p5-threshold" min="0.5" max="0.999" step="any" value="${esc(r.values_used.emphasis_threshold)}"/></label>
        <button class="tr-btn" id="p5-threshold-go">Use this threshold</button> <span class="tr-refused" id="p5-threshold-said" role="alert"></span><br>
        <span class="tr-small">Changing the threshold is recorded as your choice, and the results say which value was used.</span></p>
      ${step2Variations()}
      <h4>Each frame</h4><p>The frames against chance: ${esc(withWhy(p.corpus))}.</p>${framesTable(p)}
      <p class="tr-small">${none ? `${cnt(none, 'document')}: insufficient evidence, because none of the document’s concepts is scored. ` : ''}${p.documents_excluded_at_admission ? `${cnt(p.documents_excluded_at_admission, 'document')} set aside before the analysis. ` : ''}${(p.emphasis || {}).status === 'computed' ? `${cnt(two, 'document')} ${two === 1 ? 'emphasises' : 'emphasise'} two frames or more.` : ''}</p>
      <h4>Which frames each document raises</h4>${table(['Frames raised', 'Documents'], Object.keys(p.configurations).map((c) => [combination(c), figure(p.configurations[c])]))}
      <h4>Raises against emphasises</h4>${crossTable(p)}
      <h3>Common ground</h3>${line}${commonGround(r.common_ground, p)}
      <h3>The two methods compared</h3>${line}${comparison(r.comparison)}
      <p class="tr-small">The whole download holds a <b>readings/</b> folder, with one CSV file for each table.</p>`;
    $('#p5-threshold-go').onclick = setThreshold;
    const groups = $('#p5-groups'), start = (k) => $(`[data-step2-variation="${k}"]`);
    if (groups) groups.onchange = () => { start('groups').disabled = liveItem || !groups.value; };
    $$('[data-step2-variation]').forEach((b) => { b.onclick = () => runStep2Variation(b.dataset.step2Variation, b.dataset.step2Variation === 'groups' ? +groups.value : undefined); });
    $$('[data-step2-run]').forEach((a) => { a.onclick = async (e) => { e.preventDefault(); try { run = await call('GET', `/runs/${a.dataset.step2Run}`); await refreshFrames(); show('p5'); } catch (err) { fail(err); } }; });
  }
  async function setThreshold() {
    const of = run.run_id, q = parseFloat($('#p5-threshold').value), says = $('#p5-threshold-said'), go = $('#p5-threshold-go');
    if (!(q >= 0.5 && q < 1)) { says.textContent = THRESHOLD_RANGE; return; }
    says.textContent = ''; go.disabled = true;
    try {
      const got = await call('POST', `/runs/${of}/readings`, { emphasis_quantile: q });
      if (run && run.run_id === of) { readings = got; renderReadings(); }
    } catch (e) { if (e.status === 422 && typeof e.detail === 'string') says.textContent = said(e.detail); else fail(e); } finally { go.disabled = false; }
  }

  function renderExport() {
    if (!run) return;
    const article = $('#p7-article');
    article.href = '#';
    article.onclick = async (e) => {
      e.preventDefault();
      // The window opens on the click itself, so a popup blocker allows it; the
      // report is shown in it once fetched, from the page's own copy.
      const w = window.open('', '_blank');
      try {
        const r = await fetchExport(`/runs/${run.run_id}/export/article?tz=${encodeURIComponent(zone())}`);
        const url = URL.createObjectURL(await r.blob());
        if (w) w.location = url; else window.location = url;
      } catch (err) { if (w) w.close(); fail(err); }
    };
    // OD's brief of 14 Dec 2026, the page rebuild, §2: four buttons together.
    // "For your reviewer" is a folder inside the whole analysis, named as its
    // own download was; the warning names it.
    const whole = $('#p7-whole');
    if (whole) { whole.href = '#'; whole.onclick = (e) => { e.preventDefault(); downloadWhole(); }; }
    const rf = $('#p7-reviewer-folder');
    // The run id once (OD, 15 Dec 13:02), as the server names the folder.
    if (rf) rf.textContent = `corres_${run.run_id}_for_your_reviewer`;
    const M = window.ArtieMetering || {};
    const all = $('#p7-everything'), del = $('#p7-delete');
    if (all) all.onclick = (e) => { e.preventDefault(); (M.downloadEverything ? M.downloadEverything() : Promise.reject(new Error('no'))).catch(() => { const s = $('#artie-account-delete-said'); if (s) s.textContent = 'The download did not start. Try again.'; }); };
    if (del) del.onclick = (e) => { e.preventDefault(); if (M.deleteMyData) M.deleteMyData().catch(() => {}); };
    $('#p7-limit').innerHTML = frames && !frames.where_you_stand.meets_reporting_minimum
      ? `<p class="tr-tier">A report taken now is marked interim, because the chance check hasn't run.${tip('p7.limit')}</p>` : '';
  }

  // --- boot -------------------------------------------------------------------------
  fillTips(document); renderSteps('p1'); renderNotes(); loadExamples(); show('p1');
  // The route back from pluralitie (AD's dispatch of 27 Nov 2026 §1 item 1.2):
  // an address naming a run opens that run at the page asked for. It asks for
  // page 6, the reviewer's checklist, open again since 27 Nov 2026 (above).
  // The page is named `step` in the address, never `page`: `page` is the app
  // gate's own parameter, and an address carrying it answers 404 (28 Nov 2026).
  (async () => {
    const q = new URLSearchParams(window.location.search), id = q.get('run'), page = q.get('step');
    if (!id) return;
    try {
      run = await call('GET', `/runs/${encodeURIComponent(id)}`);
      await refreshFrames();
      if (!frames) return;               // a run with no frames yet has no page to return to
      reached = PAGES.length;
      show(PAGES.includes(page) ? page : 'p5');
    } catch (e) { fail(e); }
  })();
})();
