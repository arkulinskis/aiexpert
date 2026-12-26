/* For screenshots of member pages: sign up a fresh account and use the app through its own pages: a plan, a briefing
   read, two interviews (one finished, one at the curveball), two saved systems, one challenge answered.
   Resolves to window.SEED: {home, iv_done, iv_twist} are full addresses. */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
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
    if (location.hash !== hash) window.UI_READY = false;
    location.hash = hash;
    await until(() => window.UI_READY && ready(), hash);
  }
  async function room(i) {
    await go('#interview', () => $$('.iv-room').length === 8);
    $$('.iv-room button')[i].click();
    await until(() => /^#interview\/./.test(location.hash) && window.UI_READY && vis($('.iv-write input')), 'room ' + i);
  }
  async function ask(q, n) {
    type($('.iv-write input'), q); await sleep(100); await press('Ask');
    await until(() => $$('.iv-line').length === n || vis($('.iv-pick')), 'answer to ' + q);
  }
  async function design() {
    await press('Start my design');
    const box = await until(() => $$('.iv-write textarea').find(vis), 'design box');
    type(box, 'I would split the questions into three kinds. General ones go to search over approved articles. Fee questions go to a person. I would label two hundred real questions first and measure how many calls it saves.');
    await sleep(100); await press('Hand in my design');
    await until(() => btn('Reply and see the debrief'), 'the curveball');
  }
  try {
    await go('#auth/signup', () => $$('.au-card input').length >= 3);
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Alexandria Montgomery-Okonkwo Vandersteenhuyzen'); type(inputs[1], 'shots' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    window.SEED = { home: '#home' };

    await go('#plan', () => $$('.pl-form .anvil-role-btn-primary button').length);
    $('.pl-form .anvil-role-btn-primary button').click();
    await until(() => $$('.pl-week').length >= 3, 'plan built', 30000);
    await go('#module/core-tokens', () => $$('.md-steps .anvil-role-btn button').length);
    $('.md-steps .anvil-role-btn button').click();
    await sleep(2500);

    await room(0);
    await ask('How many customers write to you each day?', 1);
    await ask('What about bananas and pears?', 2);
    if (!vis($('.iv-pick'))) throw new Error('an unclear question should offer the topics');
    $$('.iv-pick button').find((b) => b.textContent === 'Budget and team').click();
    await until(() => $$('.iv-line').length === 2 && !vis($('.iv-pick')), 'answer after a hint');
    await ask('Which mistakes would hurt you most?', 3);
    await design();
    type($$('.iv-write textarea').find(vis), 'Check the outage system live before any troubleshooting, and show a notice first.');
    await sleep(100); await press('Reply and see the debrief');
    await until(() => $$('.iv-crit').filter(vis).length === 4 && $$('.iv-rate input[type=checkbox]').length === 6, 'debrief');
    $$('.iv-rate input[type=checkbox]').slice(0, 4).forEach((b) => b.click());
    await press('Save my rating');
    await until(() => /rated your design 67%/.test(document.body.innerText), 'rating saved');
    window.SEED.iv_done = location.hash;
    await room(1);
    await ask('Who may see which contracts?', 1);
    await design();
    window.SEED.iv_twist = location.hash;

    await go('#labs/system', () => $('.ln.is-lab') && vis($('.ss-form input')));
    type($('.ss-form input'), 'Help desk, first version'); await sleep(100); await press('Save these numbers');
    await until(() => $$('.ss-row').length === 1, 'saved system');
    $('[data-pre=production]').click(); await sleep(300);
    type($('.ss-form input'), 'With both searches and a check'); await sleep(100); await press('Save these numbers');
    // with payments on, the second one shows the offer instead (that is right for an ordinary account)
    await until(() => $$('.ss-row').length === 2 || vis($('.lifetime-offer')), 'second system or the offer');
    if (vis($('.lifetime-offer'))) { await press('Not now'); await until(() => !vis($('.lifetime-offer')), 'offer closed'); await press('Update'); await sleep(1500); }

    await go('#challenge/ch-core-tokens', () => vis($('.ch-form textarea')));
    type($('.ch-form textarea'), 'Shorten the summary, cache the system prompt, run it overnight in a batch and try a smaller model on fifty labelled calls.');
    await sleep(100); await press('Submit and compare');
    await until(() => $$('.ax-rub input').length >= 4 && $('.ch-model .model').textContent.length > 80, 'sample answer');
    await go('#home', () => $('.hm-top h1'));
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
