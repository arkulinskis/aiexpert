/* For screenshots of member pages: sign up a fresh account and use the app through its own pages: a plan for a tester with one module
   checked off, a broken system repaired, a review sent, a test set labelled and saved, a project written to the end and published, a team.
   Resolves to window.SEED: {home, work} are full addresses. */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let at = 'start';
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(120); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const vis = (el) => !!el && el.getClientRects().length > 0;
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  const btn = (t) => $$('button').find((b) => vis(b) && b.textContent.trim() === t);
  async function press(t) { const b = await until(() => { const x = btn(t); return x && !x.disabled && x; }, 'button ' + t); b.click(); }
  async function go(hash, ready) {
    at = hash;
    if (location.hash !== hash) window.UI_READY = false;
    location.hash = hash;
    await until(() => window.UI_READY && ready(), hash);
  }
  try {
    await go('#auth/signup', () => $$('.au-card input').length >= 3);
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Alexandria Montgomery-Okonkwo Vandersteenhuyzen');
    type(inputs[1], 'shots' + Date.now() + Math.random().toString(36).slice(2, 6) + '@example.com');
    type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]');
    if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    window.SEED = { home: '#home', work: '' };

    await go('#plan', () => $$('.pl-form .anvil-role-btn-primary button').length);
    const job = $('.pl-form select');
    job.value = Array.from(job.options).find((o) => /QA/.test(o.textContent)).value;
    job.dispatchEvent(new Event('change', { bubbles: true }));
    $('.pl-form .anvil-role-btn-primary button').click();
    await until(() => $$('.pl-week').length >= 3 && $$('.pl-checks .tx-row').length === 3, 'plan built');
    $$('.pl-checks .tx-row button')[0].click();
    await until(() => $$('.pl-quiz .ch-q').length === 5, 'the short check');
    const RIGHT = /Real use, above all|not in the test$|Both, with the group|Too few cases|When users or the product/;
    $$('.pl-quiz .ch-q').forEach((q) => {
      const l = Array.from(q.querySelectorAll('label')).find((x) => RIGHT.test(x.textContent.trim()));
      if (l) l.querySelector('input').click();
    });
    await press('Check my answers');
    await until(() => btn('Put it back'), 'module off the plan');

    await go('#labs/broken/invoices', () => $$('.r2-tests li').length === 4);
    const set = (k, i) => $('[data-set="' + k + '"][data-i="' + i + '"]').click();
    set('cache', 1); set('filter', 2); set('send', 1);
    await until(() => $$('.r2-tests .ok').length === 4, 'visible tests pass');
    ['cache', 'filter', 'send'].forEach((c) => $('[data-cause="' + c + '"]').click());
    await press('Hand in the repair');
    await until(() => $$('.r2-tests li').length === 9 && $$('.r2-tests .ok').length === 9 && /Repaired/.test($('.r2-hand').textContent) && $('.r2-hand a[href="#module/sec-trifecta"]'), 'repaired, with its lesson');

    await go('#labs/review/average-score', () => $$('.r2-code button').length > 8);
    $('.r2-code [data-line="5"]').click();
    $$('[data-kind=test]')[0].click();
    await press('Send my review');
    await until(() => /Right: the decision/.test($('.r2-hand').textContent) && $('.r2-hand a[href^="#module/"]'), 'review checked, with its lesson');

    await go('#labs/bench', () => $$('.bw-items li').length === 8);
    [1, 0, 1, 0, 1, 0, 1, 1].forEach((v, i) => $('[data-v="' + v + '"][data-n="' + i + '"]').click());
    await until(() => $('.bw-nums'), 'kappa');
    type($('[data-name]'), 'Desk questions');
    await press('Save this set');
    await until(() => $$('.bw-sets li').length === 1, 'set saved');

    await go('#project', () => vis($('.pj-new input')));
    type($('.pj-new input'), 'Desk helper for the tool library');
    await sleep(100);
    await press('Start');
    const TEXT = 'Two volunteers answer the same questions every week while people with real problems wait behind them. We counted for a month: thirty questions make up most of it.';
    for (let n = 0; n < 7; n++) {
      await until(() => $$('.pj-stage').length === 7 && $$('.pj-stage')[n].classList.contains('on') && $$('.pj-field').length, 'stage ' + (n + 1));
      await sleep(250);
      $$('.pj-field textarea').filter(vis).forEach((t) => type(t, TEXT));
      $$('.pj-field select').filter(vis).forEach((s) => { s.selectedIndex = 1; s.dispatchEvent(new Event('change', { bubbles: true })); });
      $$('.pj-field input').filter(vis).forEach((t, i) => type(t, i ? 'https://example.com/desk' : 'A desk helper that knows when to stop'));
      await sleep(120);
      await press(n === 6 ? 'Save' : 'Save and go on');
    }
    await press('Publish my write-up');
    await press('Publish');
    await until(() => vis($('.pj-pub a.ui-btn')), 'published');
    window.SEED.work = $('.pj-pub a.ui-btn').getAttribute('href');

    await go('#team', () => vis($('.pj-new input')));
    type($('.pj-new input'), 'Desk team');
    await sleep(100);
    await press('Create the team');
    await until(() => vis($('.tm-link')), 'team made');
    await go('#home', () => $('.hm-top h1'));
    return window.SEED;
  } catch (e) {
    return { error: at + ': ' + String((e && e.message) || e) };
  }
})();
