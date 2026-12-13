/* ============================================================================
 * apps/common/user_log.js — the user log, page side (OD's brief to D2Dev of
 * 9 Dec 2026, §4; SD's close of 9 Dec, D3).
 *
 * The data file a researcher carries is never changed. When the page hands a
 * file to the person, or the person gives the page one, this computes the
 * SHA-256 of the file's bytes exactly as saved or chosen and reports it to
 * POST /v1/records/log. The server links an upload to a matching download, or
 * records it as new.
 *
 * **It never refuses or delays anything.** Nothing here is awaited by the
 * page, every failure is swallowed, and a signed-out page reports nothing.
 *
 * It also shows, for a signed-in person, one small line at the foot of the
 * page: a link to download their log, and a box to add a line of their own.
 * Its words are in apps/common/metering_strings.js under S24.
 *
 * Uses getToken() from signin.js and the page's CORRES_CONFIG.apiBase.
 * ============================================================================ */

(function () {
  const apiBase = () => (window.CORRES_CONFIG && window.CORRES_CONFIG.apiBase) || '';
  const S = () => ((window.ARTIE_STRINGS || {}).S24) || {};

  async function token() {
    try { return (typeof window.getToken === 'function') ? await window.getToken() : null; }
    catch (_) { return null; }
  }

  async function bytesOf(data) {
    if (typeof data === 'string') return new TextEncoder().encode(data);
    if (data && typeof data.arrayBuffer === 'function') return new Uint8Array(await data.arrayBuffer());
    return new Uint8Array(data);
  }

  async function sha256(data) {
    const digest = await crypto.subtle.digest('SHA-256', await bytesOf(data));
    return Array.from(new Uint8Array(digest)).map(b => b.toString(16).padStart(2, '0')).join('');
  }

  // The `#` lines at the head of a carried CSV, word for word (OD's brief of
  // 9 Dec 2026, part 2, §2.8). Nothing is parsed or judged; the file is not changed.
  function headerLines(text) {
    const out = [];
    for (const line of String(text || '').replace(/^\uFEFF/, '').split(/\r?\n/)) {
      if (!line.startsWith('#')) break;
      out.push(line.slice(0, 2000));
      if (out.length === 200) break;
    }
    return out;
  }

  async function headOf(file) {
    return (file && typeof file.slice === 'function') ? await file.slice(0, 262144).text() : '';
  }

  async function post(t, payload) {
    await fetch(`${apiBase()}/v1/records/log`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${t}` },
      body: JSON.stringify(payload),
    });
  }

  async function report(kind, app, name, data) {
    const t = await token();
    if (!t) return;
    const hash = await sha256(data);
    const payload = { kind, app, name, sha256: hash };
    if (/\.csv$/i.test(name)) {
      payload.header_lines = headerLines(typeof data === 'string' ? data : await headOf(data));
    }
    await post(t, payload);
  }

  // Fire and forget: the page never waits, and nothing here can throw into it.
  function downloaded(app, name, content) {
    try { report('download', app, name, content).catch(() => {}); } catch (_) {}
  }
  function uploaded(app, file) {
    try { report('upload', app, (file && file.name) || 'file', file).catch(() => {}); } catch (_) {}
  }

  // A corpus: each chosen file's own bytes fingerprinted, reported as one set
  // when the run starts (part 2, §2.3). Fingerprints and names only, never
  // content. It runs beside the work; if the person leaves first, nothing is
  // recorded, and that is acceptable.
  async function reportSet(app, files) {
    const t = await token();
    const list = Array.from(files || []).filter(f => f && typeof f.arrayBuffer === 'function');
    if (!t || !list.length) return;
    await post(t, {
      kind: 'upload', app,
      files: await Promise.all(list.map(async f => ({ name: f.name, sha256: await sha256(f) }))),
    });
  }
  function uploadedSet(app, files) {
    try { reportSet(app, files).catch(() => {}); } catch (_) {}
  }

  async function downloadLog() {
    const t = await token();
    if (!t) return;
    // One piece of work, when the address names one (ArtieOS v0.5 step 5,
    // §1.6): `?work=<run id>`. Otherwise the whole log, as before.
    const work = new URLSearchParams(window.location.search).get('work');
    if (work && !/^[a-z0-9_]{1,128}$/.test(work)) return;
    const res = await fetch(`${apiBase()}/v1/records/log${work ? `?work=${encodeURIComponent(work)}` : ''}`, { headers: { Authorization: `Bearer ${t}` } });
    if (!res.ok) return;
    const url = URL.createObjectURL(await res.blob());
    const a = document.createElement('a');
    a.href = url;
    a.download = `my_artie_log_${new Date().toISOString().slice(0, 10)}${work ? `_${work}` : ''}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }

  // The piece of work the page has, if any (OD's brief to D2Dev of 13 Dec
  // 2026, the seven items of SD-R31, §3 outcome 4): a page that has one sets
  // `ArtieUserLog.workOf` to a function returning its run id. A note written
  // there carries it as `artieos.work`. A page without one sends none.
  function pageWork() {
    let w = null;
    try { const f = window.ArtieUserLog && window.ArtieUserLog.workOf; w = (typeof f === 'function') ? f() : null; } catch (_) { w = null; }
    return (typeof w === 'string' && /^[a-z0-9_]{1,128}$/.test(w)) ? w : null;
  }

  async function addNote(text) {
    const t = await token();
    if (!t || !text.trim()) return false;
    const work = pageWork();
    const res = await fetch(`${apiBase()}/v1/records/note`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${t}` },
      body: JSON.stringify(work ? { text, work } : { text }),
    });
    // Part 2, §2.7: a line the server could not write answers 200 with
    // recorded: false, and is not shown as added.
    return res.ok && (await res.json()).recorded === true;
  }

  // One line at the foot of the page, for a signed-in person only.
  async function mount() {
    if (document.getElementById('artie-user-log') || !(await token())) return;
    const s = S();
    const box = document.createElement('div');
    box.id = 'artie-user-log';
    box.className = 'artie-user-log';
    box.style.cssText = 'margin:1.5rem auto;max-width:60rem;padding:0 1rem;font-size:.85rem;opacity:.85';
    box.innerHTML = `<a href="#" id="artie-user-log-get" title="${s.title || ''}">${s.link || 'My log'}</a>
      · <label for="artie-user-log-note">${s.note_label || ''}</label>
      <input id="artie-user-log-note" type="text" maxlength="4000" style="width:18rem">
      <button type="button" id="artie-user-log-add">${s.note_button || 'Add'}</button>
      <span id="artie-user-log-said" aria-live="polite"></span>`;
    document.body.appendChild(box);
    document.getElementById('artie-user-log-get').onclick = (e) => { e.preventDefault(); downloadLog().catch(() => {}); };
    document.getElementById('artie-user-log-add').onclick = async () => {
      const input = document.getElementById('artie-user-log-note');
      const said = document.getElementById('artie-user-log-said');
      let ok = false;
      try { ok = await addNote(input.value); } catch (_) {}
      said.textContent = ok ? (s.note_saved || '') : (s.note_failed || '');
      if (ok) input.value = '';
    };
  }

  window.addEventListener('artie:signed-in', () => { mount().catch(() => {}); });
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { mount().catch(() => {}); });
  } else {
    mount().catch(() => {});
  }

  // `workOf` is set by a page that has a piece of work (see pageWork).
  window.ArtieUserLog = { downloaded, uploaded, uploadedSet, sha256, downloadLog, addNote, workOf: null };
})();
