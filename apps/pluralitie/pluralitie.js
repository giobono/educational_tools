// pluralitie: the frames, defined and discussed (26 Nov 2026).
//
// The page's whole job: open a finished CorRes run as a session on artie,
// show the evidence artie counted from the run's matrix, ask for the drafted
// definitions, carry the conversation on each frame, and record what the
// researcher accepts. Every count and every word of a draft comes from the
// server; nothing is computed here.
//
// The two calls that reach a model go through callAppAPI and pollTask, the
// route sanzognie takes: sign-in, the Terms, the hold and the stop are
// metering.js's, unchanged.
//
// The wording is CD's (CD's handoff to AD and OD of 27 Nov 2026, strings P12
// to P29), as AD sighted it the same day, built under OD's brief of 27 Nov
// (pluralitie as CR3's side step).
(function () {
  'use strict';

  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pct = x => `${Math.round((x || 0) * 100)}%`;
  const api = path => `${window.CORRES_CONFIG.apiBase}/v1/pluralitie/${path}`;

  let session = null;
  // A note added here carries the CorRes run the session was opened on, its
  // piece of work (OD's brief to D2Dev of 13 Dec 2026, §3 outcome 4).
  if (window.ArtieUserLog) window.ArtieUserLog.workOf = () => (session && session.source && session.source.run_id) || null;
  let busy = false;

  function showError(msg) { const b = $('pl-error'); b.textContent = msg; b.style.display = 'block'; b.scrollIntoView({ block: 'center' }); }
  function clearError() { $('pl-error').style.display = 'none'; }

  // An error from a call: the stop, capacity and account states are shown by
  // metering.js; anything else is said plainly here.
  function failed(err) {
    if (window.ArtieMetering && window.ArtieMetering.handled(err)) return;
    // AD's brief to D2Dev of 1 Dec 2026, item 11: another person's analysis is
    // refused in the server's own sentence, which names pluralitie (CD accepted 7 Dec),
    // with no code number and no "didn't finish". Elsewhere the server's
    // sentence, never "API error 403".
    if (err && err.detail && err.detail.message) err.message = err.detail.message;
    // The platform's model gate refused the call: the question it names is
    // shown, and the act is offered again once it is answered.
    if (err && err.code === 'model_not_allowed_for_dataset' && session) { refused(window.ArtieModelChoice.refusal(err)); return; }
    if (err && err.code === 'not_your_run') { showError(err.message); return; }
    // AD's brief to D2Dev of 2 Dec 2026, §2 row 2: every stop line names its app. CD accepted 7 Dec.
    // AD's Addendum 3, §3.1: a line that already names pluralitie stands alone.
    if (err && /^pluralitie /.test(err.message || '')) { showError(err.message); return; }
    showError(err && err.code ? `That pluralitie task didn't finish: ${window.plainError(err)}`
      : "We can't reach the service right now. Please try again in a few minutes.");
  }

  async function get(path) { return (await _crRequest(api(path), { method: 'GET' })).json(); }
  async function post(path, body) {
    return (await _crRequest(api(path), {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json();
  }

  // ── Step 1: open ───────────────────────────────────────────────────────
  async function listSamples() {
    try {
      const samples = await get('sources');
      $('pl-samples').innerHTML = samples.map(s => `
        <div class="pl-sample">
          <div><strong>${esc(s.title)}</strong>
          <span class="pl-sample-sub">a stored CorRes result, computed ${esc((s.stored.computed || '').slice(0, 10))} · ${esc(s.stored.documents)} documents, ${esc(s.stored.concepts)} concepts</span></div>
          <button class="btn btn-primary" data-sample="${esc(s.id)}">Open this analysis →</button>
        </div>`).join('');
      $('pl-samples').querySelectorAll('button').forEach(b => {
        b.onclick = () => openSample(b.dataset.sample);
      });
    } catch (err) { failed(err); }
  }

  // A sample opens as the researcher's own copy, made by CorRes's own copy
  // route (OD's amendment 1 of 27 Nov 2026 §1 row 2). The copy has an owner,
  // the stored run is never written to, and Back to CorRes lands on the copy.
  async function openSample(id) {
    if (busy) return; clearError();
    let copy;
    busy = true;
    try {
      copy = await (await _crRequest(
        `${window.CORRES_CONFIG.apiBase}/v3/corres/runs/example/${encodeURIComponent(id)}/stored`,
        { method: 'POST' })).json();
    } catch (err) { failed(err); return; } finally { busy = false; }
    return openSession({ run_id: copy.run_id });
  }

  async function openSession(body) {
    if (busy) return; busy = true; clearError();
    try {
      session = await post('sessions', body);
      const url = new URL(window.location.href);
      url.search = `?session=${session.session_id}`;
      window.history.replaceState(null, '', url);
      await loadGate(session.dataset);
      render();
    } catch (err) { failed(err); } finally { busy = false; }
  }

  async function resume(id) {
    try { session = await get(`sessions/${id}`); await loadGate(session.dataset); render(); }
    catch (err) { if (err.status === 404) { window.history.replaceState(null, '', window.location.pathname); listSamples(); } else failed(err); }
  }

  // ── Rendering ──────────────────────────────────────────────────────────
  const CLASS_LABEL = {
    distinguishing: 'sets this frame apart', bridging_candidate: 'drawn towards another frame',
    method_contingent: 'depends on the grouping method', diffuse: 'weakly placed',
    outside_support: 'too rare to place',
  };

  // Who set a working definition (CD's P21).
  const SET_BY = { 'model draft': 'drafted by the model', 'accepted proposal': 'proposal you accepted',
    researcher: 'written by you' };

  // AD's rulings note of 30 Nov 2026 §3.2: not "carried by". Until v3.0 B.9's
  // measure is built, the count is "documents with at least one member
  // concept", in those words. A session opened before 30 Nov holds the old
  // count, which counted something else, under its old name.
  // CD accepted 7 Dec: the words around AD's are D2Dev's.
  // AD's brief to D2Dev of 3 Dec 2026, §2 row 8 (CD accepted 7 Dec): every heading
  // carries both names once, "Frame A (F1): {name}", and text names a frame by
  // its letter. The letters follow the sorted ids, as CorRes gives them.
  function letters() {
    const ids = session.evidence.frames.map(f => f.id).sort();
    return Object.fromEntries(ids.map((id, i) => [id, `Frame ${'ABCDEFGHIJKLMNOP'[i]}`]));
  }
  function letterOf(name) {
    const L = letters();
    const f = session.evidence.frames.find(g => g.name === name);
    return f ? L[f.id] : name;
  }
  function heading(f, name) {
    const L = letters()[f.id];
    return `${L} (${f.id})${name && name !== L ? `: ${name}` : ''}`;
  }

  // §4 (CD accepted 7 Dec): the check's flags, beside the draft the researcher
  // accepts or rewrites. Nothing has been corrected.
  const FIELD_PLAIN = { name: 'the name', definition: 'the definition', discussion: 'the discussion',
    sets_apart: 'what sets it apart', meets: 'where it meets the other frames', questions: 'the questions',
    cautions: 'what the evidence cannot support' };
  const points = n => `${n} point${n === 1 ? '' : 's'} flagged`;
  // AD's Addendum 2 of 3 Dec 2026, B4: the points to check one by one, first;
  // the notes on wording in one line (the server's). CD accepted 7 Dec.
  const pointsOf = fid => (((session.flags || {})[fid]) || []).filter(fl => (fl.kind || 'point') === 'point');
  const wordingOf = fid => (((session.flags || {})[fid]) || []).filter(fl => fl.kind === 'wording');
  const nOf = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
  function checkBox(fid) {
    const pts = pointsOf(fid), words = wordingOf(fid);
    const items = pts.map(fl => `<li><strong>${esc(fl.rule_plain)}</strong>, in ${esc(FIELD_PLAIN[fl.field] || fl.field)}: ${esc(fl.why)} <q>${esc(fl.quote)}</q></li>`).join('');
    const wordLine = words.length ? ((session.wording_lines || {})[fid] || `${nOf(words.length, 'note')} on wording.`) : '';
    return `<div class="pl-check${pts.length ? ' pl-check-flagged' : ''}" id="check-${esc(fid)}">
      <strong>${nOf(pts.length, 'point')} to check, and ${nOf(words.length, 'note')} on wording.</strong>
      ${items ? `<ul>${items}</ul>` : ''}
      ${wordLine ? `<p class="pl-wording">Wording: ${esc(wordLine)}</p>` : ''}
      <p class="pl-aside">pluralitie checked the model's draft against CorRes's figures before showing it. Nothing has been corrected: read these points before you accept the definition or rewrite it.</p>
    </div>`;
  }

  const memberDocs = f => (f.documents_with_a_member_concept !== undefined
    ? f.documents_with_a_member_concept : f.documents_carrying);
  const noOther = f => (f.documents_with_no_member_concept_of_another_frame !== undefined
    ? f.documents_with_no_member_concept_of_another_frame : f.documents_carrying_only_this_frame);

  // AD's brief to D2Dev of 3 Dec 2026, §2 row 6: every pluralitie page that
  // follows CorRes offers Back to CorRes, landing on page 6 of this run.
  function backHref() {
    const src = session && session.source;
    return src && src.kind === 'corres_run'
      ? `/apps/corres/?run=${encodeURIComponent(src.run_id)}&step=p6` : '/apps/corres/';
  }

  function recap() {
    const ev = session.evidence, src = session.source;
    const frames = ev.frames.map(f => `<li><strong>${esc(heading(f, f.name))}</strong> — ${f.members.length} concept${f.members.length === 1 ? '' : 's'}${f.documents_with_a_member_concept !== undefined ? `, ${memberDocs(f)} documents with at least one member concept` : ''}</li>`).join('');
    const checks = (ev.checks_done || []).length
      ? `Checks already run in CorRes: ${ev.checks_done.map(c => esc(c.replace(/_/g, ' '))).join(', ')}.`
      : "The reviewer's checks have not yet been run in CorRes on this analysis, so these frames are provisional.";
    $('pl-choose').style.display = 'none';
    $('pl-recap').style.display = '';
    $('pl-recap').innerHTML = `
      <div class="pl-recap-head"><strong>${esc(ev.corpus)}</strong>
        <span class="pl-sample-sub">${src.kind === 'stored_sample' ? `stored CorRes result (${esc(src.description || '')})` : `CorRes analysis ${esc(ev.run_id)}`}</span></div>
      <div class="pl-stats">
        <div class="pl-stat"><span class="pl-stat-val">${ev.documents}</span><span class="pl-stat-label">documents analysed${ev.documents_excluded_by_corres ? ` (${ev.documents_excluded_by_corres} excluded by CorRes)` : ''}</span></div>
        <div class="pl-stat"><span class="pl-stat-val">${ev.concepts}</span><span class="pl-stat-label">concepts</span></div>
        <div class="pl-stat"><span class="pl-stat-val">${ev.frames.length}</span><span class="pl-stat-label">frames found by CorRes</span></div>
        <div class="pl-stat"><span class="pl-stat-val">${ev.unplaced.length}</span><span class="pl-stat-label">concepts in no frame</span></div>
      </div>
      <ul class="pl-recap-frames">${frames}</ul>
      <p class="pl-aside">${checks} The frames, their concepts and each concept's place are CorRes's findings. Nothing here changes them.
        <a href="/apps/pluralitie/">Open a different analysis</a></p>
      <p class="pl-back-top"><a href="${esc(backHref())}">← Back to CorRes</a></p>`;
  }

  function chips(members) {
    return members.map(m => `<span class="pl-chip ${m.class === 'distinguishing' ? 'pl-chip-cert' : 'pl-chip-uncert'}"
      title="${esc(CLASS_LABEL[m.class] || m.class)}${m.towards ? `, towards ${esc(letterOf(m.towards))}` : ''} · in ${m.documents} documents">
      ${esc(m.concept)}<span class="pl-chip-meta">${pct(m.share_of_corpus)}</span></span>`).join('');
  }

  // AD's brief to D2Dev of 3 Dec 2026 v1.1, §2 row 1: pairs above expectation,
  // ranked by CorRes's residual, the count beside it. A session opened before
  // then holds them ranked by count, under their old key: re-ranked here.
  function pairsOf(f) {
    if (f.pairs_above_expectation) return f.pairs_above_expectation;
    return (f.strongest_pairs || []).filter(p => (p.residual || 0) > 0)
      .sort((a, b) => (b.residual - a.residual) || (b.documents_with_both - a.documents_with_both));
  }
  // AD's Addendum 1 of 3 Dec 2026, §1: the server's selection of pairs (enough
  // to make sense of the frame; a pair below the run's support minimum is
  // marked). A session opened before it shows what it holds, unmarked.
  function shownOf(f) {
    if (f.pairs_shown) return f.pairs_shown;
    return { shown: pairsOf(f).slice(0, 8), no_positive_pair: [], floor: 10 };
  }
  // CD accepted 7 Dec: AD's words (§1 items 5 and 8).
  const fewMark = floor => `found together in fewer than ${floor} documents: too few to carry a claim; read with care.`;
  // CD's handoff of 4 Dec, B1 (AD's draft).
  const selectionLine = () => 'The pairs that best show this frame: every concept that sets it apart, in at least one pair. All pairs are in the report.';
  // Rows 2 and 3: each concept with CorRes's own reason for its class, and its
  // share said as a share of documents. CD accepted 7 Dec.
  function conceptItem(m) {
    const reason = m.basis || `${CLASS_LABEL[m.class] || m.class}${m.towards ? `, towards ${letterOf(m.towards)}` : ''}`;
    return `<li><span class="pl-doc-id">${esc(m.concept)}</span><span class="pl-doc-score">in ${pct(m.share_of_corpus)} of documents (${m.documents})</span><div class="pl-basis">${esc(reason)}</div></li>`;
  }

  function evidenceCard(f) {
    const by = cls => f.members.filter(m => m.class === cls);
    const groups = Object.keys(CLASS_LABEL).map(cls => by(cls).length
      ? `<div class="pl-frame-sub">${esc(CLASS_LABEL[cls])} — ${by(cls).length}</div><ul class="pl-docs pl-concepts">${by(cls).map(conceptItem).join('')}</ul>` : '').join('');
    // PENDING AD/CD (P15): the lift line is left out (OD's brief of 30 Nov 2026
    // §1.7); P15 stays (AD close of 3 Dec, D1) and waits for wording.
    const sel = shownOf(f);
    const pairs = sel.shown.map(p =>
      `<li${p.few ? ' class="pl-few"' : ''}><span class="pl-doc-id">${esc(p.concepts[0])} + ${esc(p.concepts[1])}</span><span class="pl-doc-score">residual ${p.residual} · together in ${p.documents_with_both} documents</span>${p.few ? `<div class="pl-basis">${esc(fewMark(sel.floor))}</div>` : ''}</li>`).join('')
      + sel.no_positive_pair.map(c => `<li><span class="pl-doc-id">${esc(c)}</span><span class="pl-doc-score">has no pair that occurs more often than prevalence predicts.</span></li>`).join('');
    const pairsNote = sel.shown.length
      ? `<p class="pl-aside">${esc(selectionLine(sel.floor))}</p>`
      : `<p class="pl-aside">No pair in this frame occurs together more often than prevalence predicts.</p>`;
    const meets = f.meets_other_frames.map(o => {
      const both = o.documents_with_members_of_both !== undefined ? o.documents_with_members_of_both : o.documents_carrying_both;
      // AD's brief to D2Dev of 2 Dec 2026, §3.2 (CD accepted 7 Dec): the overlap as a
      // count, with no share and nothing drawn from it.
      return `<li><span class="pl-doc-id">with ${esc(letterOf(o.frame))}</span><span class="pl-doc-score">${both} documents have member concepts of both</span></li>`;
    }).join('');
    // §3.2: CorRes's bridging candidates for the frame, or none. CD's Part F of
    // 4 Dec, F2.4, as AD's Addendum 7 of 6 Dec 2026 rules it: "concepts drawn
    // between frames", each "(in {frame}, drawn towards {frame})".
    const bc = f.bridging_candidates;
    const bridging = bc === undefined ? '' : `<li><span class="pl-doc-id">concepts drawn between frames</span><span class="pl-doc-score">${bc.length ? bc.map(b => `${esc(b.concept)} (in ${esc(letterOf(b.in))}, drawn towards ${esc(letterOf(b.towards))})`).join('; ') : 'none'}</span></li>`;
    const docs = f.typical_documents.map(t =>
      `<li><span class="pl-doc-id">${esc(t.label || t.document)}</span><span class="pl-doc-score">${t.carries.length} of ${t.of_members} concepts${t.also_carries_from_other_frames.length ? ` · also ${t.also_carries_from_other_frames.length} from other frames` : ' · none from other frames'}</span></li>`).join('');
    return `<div class="pl-frame">
      <div class="pl-frame-head"><h3 class="pl-frame-name">${esc(heading(f, f.name))}</h3></div>
      ${f.tier ? `<p class="pl-frame-tier">Tier in CorRes: ${esc(f.tier)}</p>` : ''}
      <p class="pl-frame-desc">${f.documents_with_a_member_concept !== undefined
        ? `${memberDocs(f)} documents with at least one member concept, ${pct(f.share_of_corpus)} of the corpus; ${noOther(f)} of them have no member concept of another frame.`
        : `${memberDocs(f)} documents counted for this frame as pluralitie counted them before 30 November 2026, ${pct(f.share_of_corpus)} of the corpus. Open the analysis again for the current count.`}${f.no_distinguishing_concept ? ' No concept sets this frame apart on its own. The count is of documents carrying its placed concepts.' : ''}</p>
      ${groups}
      <div class="pl-frame-sub">Pairs that occur together more often than their prevalence predicts</div>${pairs ? `<ul class="pl-docs">${pairs}</ul>` : ''}${pairsNote}
      ${meets || bridging ? `<div class="pl-frame-sub">Where it meets the other frames</div><ul class="pl-docs">${bridging}${meets}</ul>` : ''}
      ${docs ? `<div class="pl-frame-sub">Documents to read first</div><ul class="pl-docs">${docs}</ul>` : ''}
    </div>`;
  }

  // ── What a model may read (D2Dev's brief to D1Dev of 2 Jan 2027, the model
  // gate, §2.2) ── The platform answers; this page decides nothing. Until the
  // researcher takes up the guide (row 25a), neither model act (define,
  // discuss) is offered. `gate` is the platform's answer for this session's
  // dataset, or null where the session names none: the act is then offered,
  // and the platform's refusal says what to ask.
  let gate = null, gateFailed = false, declined = false;
  const withheld = () => gateFailed || !!(gate && gate.answer === 'none');
  // D1Dev's words, for AD and CD to sight: an analysis the platform can't
  // match to a dataset, so that no question would change its answer.
  const NO_DATASET = "pluralitie can't tell which dataset this analysis was made from, so a language model can't read it. You can still write each definition yourself.";
  async function loadGate(dataset) {
    gate = null; gateFailed = false; declined = false;
    if (!dataset) return;
    try { gate = await window.ArtieModelChoice.answer({ dataset, app: 'pluralitie' }); }
    catch (err) { gateFailed = true; failed(err); }
  }
  async function refused(no) {
    if (no && no.dataset) await loadGate(no.dataset);
    else gate = { answer: 'none', lost: true };
    render();
    $('pl-guide').scrollIntoView({ block: 'center' });
  }
  function renderGuide() {
    const box = $('pl-guide');
    // pluralitie reads results only, so a row about reading data (25b) is never shown here.
    const html = !gate ? '' : gate.lost ? `<p>${esc(NO_DATASET)}</p>`
      : gate.stopped ? `<p>${esc(window.ArtieModelChoice.SAID.stopped)}</p>`
        : gate.next === '25b' ? '' : window.ArtieModelChoice.rowHtml(gate, declined ? 'none' : null);
    box.innerHTML = html ? `<div class="mc-box">${html}</div>` : '';
    box.querySelectorAll('[data-reading]').forEach(b => { b.onclick = () => takeUp(b.dataset.reading); });
  }
  async function takeUp(reading) {
    if (busy) return; busy = true; clearError();
    try {
      gate = await window.ArtieModelChoice.choose({ dataset: gate.dataset, reading, app: 'pluralitie' });
      declined = reading === 'none';
      render();
    } catch (err) { failed(err); } finally { busy = false; }
  }
  // Without the guide the session stays open for the researcher's own writing.
  const writing = () => !!session.drafts || declined || !!(gate && (gate.lost || gate.stopped))
    || Object.values(session.frames).some(f => f.definition);
  // A message the gate refused is kept, and is in its box when the box is back.
  const unsent = {};

  function frameCard(f) {
    const fr = session.frames[f.id];
    const d = fr.definition || {};
    const draft = (session.drafts || {})[f.id] || {};
    // A session drafted before 27 Nov 2026 holds this field under its old name.
    const apart = draft.sets_apart || draft.distinct_from;
    const list = (xs, cls) => (xs && xs.length) ? `<ul class="${cls}">${xs.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
    const turns = fr.conversation.map((t, i) => {
      const last = i === fr.conversation.length - 1;
      const p = t.proposed;
      const proposal = p ? `<div class="pl-proposal">
          <div class="pl-frame-sub">Proposed revision</div>
          <p><strong>${esc(p.name)}</strong>. ${esc(p.definition)}</p>
          ${p.why ? `<p class="pl-aside">${esc(p.why)}</p>` : ''}
          ${last ? `<button class="btn btn-primary pl-accept" data-frame="${esc(f.id)}" data-turn="${i}">Accept this definition</button>
                    <span class="pl-actions-note">or keep talking to leave it as it is</span>` : ''}
        </div>` : '';
      return `<div class="pl-turn pl-turn-${t.who}"><span class="pl-turn-who">${t.who === 'researcher' ? 'You' : 'pluralitie'}</span><div class="pl-turn-text">${esc(t.text)}</div>${proposal}</div>`;
    }).join('');
    const earlier = fr.accepted.length ? `<details class="pl-earlier"><summary>${fr.accepted.length} earlier definition${fr.accepted.length === 1 ? '' : 's'}</summary>
      ${fr.accepted.map(a => `<p><strong>${esc(a.name)}</strong>. ${esc(a.definition)} <span class="pl-aside">(${esc(SET_BY[a.by] || a.by)})</span></p>`).join('')}</details>` : '';
    return `<div class="pl-frame" id="frame-${esc(f.id)}">
      <div class="pl-frame-head"><h3 class="pl-frame-name">${esc(heading(f, d.name || draft.name || f.name))}</h3>
        <span class="pl-by">${esc(SET_BY[d.by] || d.by || '')}</span></div>
      <p class="pl-definition">${esc(d.definition || '')}</p>
      ${Object.keys(draft).length ? `<p class="pl-check-note"><a href="#check-${esc(f.id)}">${pointsOf(f.id).length ? `The check found ${nOf(pointsOf(f.id).length, 'point')} to check in the model's draft` : "The check found nothing to check in the model's draft"}</a>, listed below it.</p>` : ''}
      ${earlier}
      <details class="pl-edit"${withheld() && !d.definition ? ' open' : ''}><summary>Rewrite this definition yourself</summary>
        <input class="pl-input pl-edit-name" data-frame="${esc(f.id)}" maxlength="80" type="text" value="${esc(d.name || f.name)}"/>
        <textarea class="pl-input pl-edit-def" data-frame="${esc(f.id)}" rows="3">${esc(d.definition || '')}</textarea>
        <button class="btn btn-outline pl-save" data-frame="${esc(f.id)}">Save my definition</button>
      </details>
      ${draft.discussion ? `<div class="pl-frame-sub">The evidence, discussed (first draft)</div><p class="pl-frame-desc">${esc(draft.discussion)}</p>` : ''}
      ${apart ? `<div class="pl-frame-sub">What sets it apart</div><p class="pl-frame-desc">${esc(apart)}</p>` : ''}
      ${draft.meets ? `<div class="pl-frame-sub">Where it meets the other frames</div><p class="pl-frame-desc">${esc(draft.meets)}</p>` : ''}
      ${(draft.questions || []).length ? `<div class="pl-frame-sub">Questions to take to your documents</div>${list(draft.questions, 'pl-questions')}` : ''}
      ${(draft.cautions || []).length ? `<div class="pl-warn"><strong>What the evidence cannot support</strong>${list(draft.cautions, 'pl-cautions')}</div>` : ''}
      ${Object.keys(draft).length ? checkBox(f.id) : ''}
      ${withheld() && !turns ? '' : `<div class="pl-frame-sub">Conversation</div>
      <div class="pl-convo">${turns || '<p class="pl-aside">Nothing said yet. Tell pluralitie what you found when you read the documents, or ask why it defined the frame this way.</p>'}</div>`}
      ${withheld() ? '' : `<div class="pl-say">
        <textarea class="pl-input pl-message" data-frame="${esc(f.id)}" maxlength="4000" placeholder="What did you find? Agree, disagree, or ask." rows="2">${esc(unsent[f.id] || '')}</textarea>
        <button class="btn btn-primary pl-send" data-frame="${esc(f.id)}">Send</button>
      </div>`}
    </div>`;
  }

  function render() {
    recap();
    const ev = session.evidence;
    // AD's handoff of 27 Nov 2026 §2.1 item 1: a concept CorRes found too rare
    // to place is in no frame, and is listed with that reason.
    const tooRare = ev.unplaced.filter(u => u.reason === 'too rare to place');
    const inNone = ev.unplaced.filter(u => u.reason !== 'too rare to place');
    $('card-evidence').style.display = '';
    $('pl-evidence').innerHTML = ev.frames.map(evidenceCard).join('')
      + (inNone.length ? `<p class="pl-aside">In no frame: ${inNone.map(u => esc(u.concept)).join(', ')}.</p>` : '')
      + (tooRare.length ? `<p class="pl-aside">Too rare to place: ${tooRare.map(u => esc(u.concept)).join(', ')}.</p>` : '');
    $('card-define').style.display = '';
    const drafted = !!session.drafts;
    $('pl-define-btn').textContent = drafted ? 'Draft all the definitions again' : 'Draft a definition of each frame →';
    $('pl-define-btn').className = drafted ? 'btn btn-outline' : 'btn btn-primary';
    $('pl-define-btn').style.display = withheld() ? 'none' : '';
    renderGuide();
    $('card-frames').style.display = writing() ? '' : 'none';
    $('card-export').style.display = writing() ? '' : 'none';
    if (writing()) { $('pl-frames').innerHTML = ev.frames.map(frameCard).join(''); wire(); }
    // §4: AD's sentence, with the count, over the drafts.
    $('pl-checked').textContent = session.checked_line || '';
    // P10, the route back (AD's dispatch of 27 Nov 2026 §1 item 1.2): to this
    // run in CorRes, at the reviewer's checklist. Only a researcher's own run
    // is opened there by its reference; since amendment 1 that includes a
    // sample, which opens here as the researcher's own copy. A session still
    // on the shared stored run (opened before then) goes to CorRes's front.
    $('pl-back-link').href = backHref();
    runsOn();
  }

  // ── Steps 3 and 4: the two metered calls, and what the researcher accepts ──
  async function metered(path, body) {
    const created = await callAppAPI('pluralitie', path, body);
    return pollTask('pluralitie', created.task_id);
  }

  // AD's brief to D2Dev of 2 Dec 2026, §2 row 9: a visible mark that the
  // model is working, with the time so far, while a draft or a reply is
  // being written. Before, the only sign was a line of italic text. CorRes,
  // gioianie and sanzognie already show their own progress.
  function working(el, label) {
    if (!el) return () => {};
    const t0 = Date.now();
    el.innerHTML = '<span class="pl-working" role="status" aria-live="polite"><span class="pl-working-bar" aria-hidden="true"><span></span></span>'
      + `<span class="pl-working-text">${label}</span> <span class="pl-working-time">0 s</span></span>`;
    el.style.display = '';
    const t = el.querySelector('.pl-working-time');
    const tick = setInterval(() => {
      const sec = Math.round((Date.now() - t0) / 1000);
      t.textContent = sec < 60 ? `${sec} s` : `${Math.floor(sec / 60)} min ${sec % 60} s`;
    }, 1000);
    return () => { clearInterval(tick); el.style.display = 'none'; el.innerHTML = ''; };
  }

  async function defineFrames() {
    if (busy || withheld()) return; busy = true; clearError();
    $('pl-define-btn').disabled = true;
    const done = working($('pl-defining'), 'Reading the evidence and drafting…');
    try {
      await metered('frames/define', { session_id: session.session_id });
      session = await get(`sessions/${session.session_id}`);
      render();
      $('card-frames').scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (err) { failed(err); }
    finally { busy = false; $('pl-define-btn').disabled = false; done(); }
  }

  async function send(frameId, btn) {
    const box = document.querySelector(`.pl-message[data-frame="${frameId}"]`);
    const message = box.value.trim();
    if (!message || busy || withheld()) return; busy = true; clearError();
    unsent[frameId] = message;
    btn.disabled = true; btn.textContent = 'Drafting a reply…';
    let mark = btn.parentNode.querySelector('.pl-reply-working');
    if (!mark) { mark = document.createElement('p'); mark.className = 'pl-running-text pl-reply-working'; btn.parentNode.appendChild(mark); }
    const done = working(mark, 'Drafting a reply…');
    try {
      await metered('frames/discuss', { session_id: session.session_id, frame_id: frameId, message });
      delete unsent[frameId];
      session = await get(`sessions/${session.session_id}`);
      render();
      const card = $(`frame-${frameId}`); if (card) card.querySelector('.pl-say').scrollIntoView({ block: 'center' });
    } catch (err) { failed(err); btn.disabled = false; btn.textContent = 'Send'; }
    finally { busy = false; done(); }
  }

  async function accept(frameId, name, definition, by) {
    if (busy) return; busy = true; clearError();
    try {
      session = await post(`sessions/${session.session_id}/accept`, { frame_id: frameId, name, definition, by });
      render();
    } catch (err) { failed(err); } finally { busy = false; }
  }

  function wire() {
    document.querySelectorAll('.pl-send').forEach(b => { b.onclick = () => send(b.dataset.frame, b); });
    document.querySelectorAll('.pl-accept').forEach(b => {
      b.onclick = () => {
        const p = session.frames[b.dataset.frame].conversation[Number(b.dataset.turn)].proposed;
        accept(b.dataset.frame, p.name, p.definition, 'accepted proposal');
      };
    });
    document.querySelectorAll('.pl-save').forEach(b => {
      b.onclick = () => {
        const f = b.dataset.frame;
        const name = document.querySelector(`.pl-edit-name[data-frame="${f}"]`).value.trim();
        const def = document.querySelector(`.pl-edit-def[data-frame="${f}"]`).value.trim();
        if (name && def) accept(f, name, def, 'researcher');
      };
    });
  }

  async function exportReport() {
    clearError();
    try {
      const res = await _crRequest(api(`sessions/${session.session_id}/export`), { method: 'GET' });
      window.downloadBlob(`pluralitie_frames_${window.today()}.md`, await res.text(), 'text/markdown');
    } catch (err) { failed(err); }
  }

  // ── What this runs on (OD's brief of 26 Nov, §2.5) ─────────────────────
  let about = null, front = null;
  async function runsOn() {
    try {
      if (!about) about = await (await fetch(api('about'))).json();
      if (!front) front = await (await fetch('version.php', { cache: 'no-store' })).json();
    } catch (e) { /* shown as unknown below */ }
    const called = session && session.model;
    $('pl-runs-on').textContent = `Runs on artie ${(about && about.artie_commit) || 'unknown'} · educational_tools ${(front && front.commit) || 'unknown'} · model ${called || (about && about.model) || 'unknown'}${called ? ' (called in this session)' : ' (none called yet)'}`;
  }

  document.addEventListener('DOMContentLoaded', () => {
    $('pl-define-btn').onclick = defineFrames;
    $('pl-export-btn').onclick = exportReport;
    $('pl-open-run').onclick = () => { const v = $('pl-run-id').value.trim(); if (v) openSession({ run_id: v }); };
    const q = new URLSearchParams(window.location.search);
    // Arriving from CorRes with ?run=<id> opens that analysis at once; a
    // return from sign-in or a reload resumes the session in the address.
    if (q.get('session')) resume(q.get('session'));
    else if (q.get('run')) openSession({ run_id: q.get('run') });
    else listSamples();
    runsOn();
  });
})();
