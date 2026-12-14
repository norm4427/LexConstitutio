/* Research assistant, phase 3: an optional short summary of the top sources, written by a small language model that runs
   in the reader's own browser (WebGPU), then checked sentence by sentence against the numbered passages it cites.
   - Opt-in, desktop only (needs WebGPU); the model (Qwen2.5 1.5B Instruct, Apache-2.0, run with WebLLM, Apache-2.0) is
     downloaded once (about 1 GB) and cached by the browser. Nothing the reader types leaves the browser.
   - The model sees only the numbered passages (scholars' abstracts and AI-written passages are left out) and must end
     every sentence with the passage numbers it relies on.
   - The checker drops a sentence that cites no passage or a passage it was not given, quotes words not found verbatim in
     a cited passage, or whose content words mostly don't appear in the passages it cites. What is left is shown under an
     AI-generated label, each sentence linked to its sources. app-assistant.js calls LexAskSummary.mount(el, ctx). */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const WEBLLM = 'https://esm.run/@mlc-ai/web-llm@0.2.79';
  const MODEL = 'Qwen2.5-1.5B-Instruct-q4f16_1-MLC';
  const MAXP = 6, PCHARS = 900;
  let engine = null, loading = null;

  const supported = () => !!navigator.gpu && window.matchMedia('(min-width: 900px)').matches;

  /* ------------------------------------------------------------ the checker */
  const STOP = new Set(('a about above after again against all also although among an and any are as at be because been before being below between both but by can cannot could did do does doing done down during each either even ever every few for from further had has have having he her here hers him his how however i if in into is it its itself just made make may me might more most much must my no nor not now of off on once only or other our out over own per rather same shall she should since so some such than that the their them then there these they this those though through thus to too under until up upon us very was we were what when where whether which while who whom whose why will with within without would yet you your court held holds hold holding case cases said says stated state states').split(' '));
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .replace(/[‘’`]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, '-').replace(/\s+/g, ' ').trim();
  const stem = w => w.replace(/'s$/, '').replace(/(ies)$/, 'y').replace(/(ing|ed|es|s)$/, '').replace(/(al|ity|ion|ive)$/, '');
  const words = s => norm(s).replace(/[^a-z0-9' ]+/g, ' ').split(' ').filter(w => w.length >= 3 && !STOP.has(w)).map(stem).filter(w => w.length >= 3);
  const NEG = /\b(not|no|never|neither|nor|cannot|without|unconstitutional|invalid|reversed|struck)\b|n't\b/;

  function splitSentences(text) {
    return String(text).replace(/\s+/g, ' ').trim().split(/(?<=[.!?](?:\s*\[\d+(?:\s*,\s*\d+)*\])*[”"’)]?)\s+(?=[A-Z“"(])/).filter(s => s.trim());
  }

  // returns { kept: [{ text, cites }], dropped: [{ text, why }] }
  function verify(output, passages) {
    const byN = new Map(passages.map(p => [p.n, p]));
    const kept = [], dropped = [];
    for (const raw of splitSentences(output)) {
      const cites = [...new Set([...raw.matchAll(/\[(\d+(?:\s*,\s*\d+)*)\]/g)].flatMap(m => m[1].split(/\s*,\s*/).map(Number)))];
      const text = raw.replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g, '').replace(/\s+([.,;:!?])/g, '$1').trim();
      if (!text) continue;
      if (!cites.length) { dropped.push({ text, why: 'cites no source' }); continue; }
      if (cites.some(n => !byN.has(n))) { dropped.push({ text, why: 'cites a source it was not given' }); continue; }
      const src = cites.map(n => byN.get(n).text).join(' ');
      const nsrc = norm(src);
      const quotes = [...text.matchAll(/["“]([^"“”]{4,})["”]/g)].map(m => norm(m[1]).replace(/^[\s,.;:]+|[\s,.;:]+$/g, ''));
      if (quotes.some(q => !nsrc.includes(q))) { dropped.push({ text, why: 'quotes words not in its source' }); continue; }
      const have = new Set(words(src)), w = [...new Set(words(text))];
      const share = w.length ? w.filter(x => have.has(x)).length / w.length : 0;
      // at most one content word the cited passages don't use: an added clause ("but it does not prevent regulation") fails
      if (w.length < 2 || share < 0.8 || w.length - w.filter(x => have.has(x)).length > 1) { dropped.push({ text, why: 'not supported closely enough by its source' }); continue; }
      // a negation the sources never use is the commonest way a paraphrase flips a holding
      const neg = norm(text).match(NEG);
      if (neg && !NEG.test(nsrc)) { dropped.push({ text, why: 'adds a negation its source does not have' }); continue; }
      kept.push({ text, cites });
    }
    return { kept, dropped };
  }

  /* ------------------------------------------------------------ the model */
  const SYSTEM = `You summarize legal sources for a constitutional-law research site.
Use ONLY the numbered passages the user gives you. Do not add facts, cases, dates or opinions from your own knowledge.
Write 2 to 4 short plain sentences that answer the question as far as the passages allow.
End EVERY sentence with the number(s) of the passage(s) it relies on in square brackets, like [2] or [1, 3].
Stay close to the passages' own wording. Use quotation marks only for words copied exactly from a passage.
If the passages do not answer the question, write only: The sources do not answer this directly. [1]`;

  function prompt(q, passages) {
    return `Question: ${q}\n\nPassages:\n` + passages.map(p => `[${p.n}] ${p.title} (${p.label}): ${p.text}`).join('\n\n') + '\n\nAnswer with cited sentences only.';
  }

  function loadEngine(onProgress) {
    if (engine) return Promise.resolve(engine);
    if (!loading) loading = import(WEBLLM).then(webllm => webllm.CreateMLCEngine(MODEL, {
      initProgressCallback: r => onProgress(r)
    })).then(e => { engine = e; return e; }).catch(e => { loading = null; throw e; });
    else loading.then(() => {}, () => {});
    return loading;
  }

  /* ------------------------------------------------------------ the panel */
  const CONSENT = 'lc-ask-gen';
  const sig = ctx => ctx.q + '|' + ctx.passages.slice(0, MAXP).map(p => p.n + ':' + p.title).join('|');
  let done = null;   // the last summary, shown again when the page redraws for the same question and sources
  function mount(el, ctx) {
    if (!el) return;
    if (done && done.sig === sig(ctx)) { show(el, done.V, done.passages, done.ms, ctx); return; }
    if (!supported()) {
      el.innerHTML = window.matchMedia('(min-width: 900px)').matches
        ? '<p class="ra-gen-note">An AI summary of these sources can be written in browsers with WebGPU (recent Chrome or Edge on a desktop). This browser doesn\'t offer it.</p>' : '';
      return;
    }
    const ok = localStorage.getItem(CONSENT) === '1';
    el.innerHTML = `<div class="ra-gen-box"><button type="button" class="btn btn-ghost btn-sm" data-gen>${ok ? 'Write a short AI summary of these sources' : 'Write a short AI summary (one-time 1 GB download)'}</button>
      <span class="ra-gen-note">${ok ? 'Runs in your browser with the model already downloaded.' : 'Nothing downloads unless you press the button. The first time, your browser downloads a language model of about 1 GB and keeps it, so later summaries start at once. Best on Wi-Fi.'}</span></div>`;
    el.querySelector('[data-gen]').addEventListener('click', () => run(el, ctx));
  }

  async function run(el, ctx) {
    const passages = ctx.passages.slice(0, MAXP).map(p => ({ ...p, text: p.text.length > PCHARS ? p.text.slice(0, PCHARS).replace(/\s+\S*$/, '') + ' …' : p.text }));
    if (!passages.length) { el.innerHTML = '<p class="ra-gen-note">None of the top sources can be summarized (abstracts and AI-written passages are left out).</p>'; return; }
    el.innerHTML = '<p class="ra-semnote" role="status"><span class="spinner sm"></span><span data-st>Loading the summary model…</span></p>';
    const st = el.querySelector('[data-st]');
    try {
      const eng = await loadEngine(r => { if (st.isConnected) st.textContent = r.progress < 1 ? `Downloading the summary model (once): ${Math.round(r.progress * 100)}%` : 'Starting the summary model…'; });
      localStorage.setItem(CONSENT, '1');
      if (!el.isConnected) return;
      st.textContent = 'Writing the summary…';
      const t0 = performance.now();
      const res = await eng.chat.completions.create({
        messages: [{ role: 'system', content: SYSTEM }, { role: 'user', content: prompt(ctx.q, passages) }],
        temperature: 0, max_tokens: 320
      });
      const out = res.choices[0].message.content || '';
      if (!el.isConnected) return;
      done = { sig: sig(ctx), V: verify(out, passages), passages, ms: Math.round(performance.now() - t0) };
      show(el, done.V, done.passages, done.ms, ctx);
    } catch (e) {
      if (el.isConnected) el.innerHTML = `<p class="ra-semnote warn">The summary model couldn't run here (${esc(e && e.message || 'unknown error')}). The quoted sources above are unaffected.</p>`;
    }
  }

  function show(el, V, passages, ms, ctx) {
    const nums = new Map(passages.map(p => [p.n, p]));
    const none = V.kept.length === 1 && /^the sources do not answer this directly\.?$/i.test(V.kept[0].text);
    const body = !V.kept.length
      ? '<p>The model\'s summary could not be matched to the sources closely enough, so none of it is shown. Rely on the quoted sources above.</p>'
      : none ? '<p>The model found no direct answer in these sources.</p>'
        : `<p>${V.kept.map(k => esc(k.text) + ' ' + k.cites.map(n => `<a href="#ra-r${n}" data-jump="${n}" title="${esc(nums.get(n).title)}">[${n}]</a>`).join('')).join(' ')}</p>`;
    el.innerHTML = `<section class="ra-gen" aria-label="AI-generated summary">
      <div class="ra-gen-h"><span class="ra-ai">AI-generated</span><h3>Summary of the sources</h3></div>
      ${body}
      <p class="ra-fine">Written in your browser by a small language model (Qwen2.5 1.5B Instruct, Alibaba Cloud, Apache-2.0, run with WebLLM) from sources ${passages.map(p => '[' + p.n + ']').join(' ')} only, then checked: every sentence must cite its sources and use their words; ${V.dropped.length ? `${V.dropped.length} sentence${V.dropped.length > 1 ? 's were' : ' was'} dropped because ${V.dropped.length > 1 ? 'they' : 'it'} failed that check` : 'none failed'}. It can still misstate a source: read the sources before relying on it. Not legal advice. ${ms ? `(${(ms / 1000).toFixed(1)} s)` : ''}</p>
      ${V.dropped.length ? `<details class="ra-gen-drop"><summary>Dropped sentences</summary><ul>${V.dropped.map(d => `<li>${esc(d.text)} <small>(${esc(d.why)})</small></li>`).join('')}</ul></details>` : ''}
    </section>`;
    if (ctx.bindJumps) ctx.bindJumps(el);
  }

  // _preview renders a given text through the same check, for testing the panel without the model
  window.LexAskSummary = { mount, verify, supported, _preview: (el, out, passages, q) => show(el, verify(out, passages), passages, 0, { q, bindJumps: null }) };
})();
