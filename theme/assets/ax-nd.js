/* ax-nd.js: "The Line", a whole AI feature you can break, the reliability and permissions labs, and the 3D scenes.
   Loads after ax-labs.js (its real BM25 / fusion / rerank results feed The Line) and nd-stage.js (three.js on demand).

   AX.sys                    the arithmetic, no page needed: PRESETS, compute(spec), chain(spec), perms(config). Server twin: Systems.py.
   AX.line(el, opts)         The Line in el -> {destroy(), spec(), set(spec)}
                             opts: mode 'hero' (scene + switches) | 'lab' (everything), spec, onChange(specJson), onDone(score, json)
   AX.stack(el, tracksJson)  the member's 9 programs as towers of module plates -> destroy()
   AX.lab(el, 'system' | 'agent' | 'perms', done)   added to the labs of ax-labs.js

   The Line's model (simplified on purpose, and the page says so): each request goes through five steps in order.
     F  the right passage is in the top 3 (measured on the 10 test questions of the retrieval lab, or your own number)
     m  the model is wrong although it has the right passage       a  it says "I don't know" when the passage is missing
     T  the lookup works: 1 - t^(retries + 1)                      c  the check stops a wrong answer     f  it stops a right one
     right = F(1-m)T(1-f)    wrong = (F m + (1-F)(1-a)) T (1-c)    held back = everything else
   Steps are treated as independent of each other. */
(function () {
  'use strict';
  var AX = window.AX = window.AX || {};
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function clamp(x, a, b) { x = +x; return isFinite(x) ? Math.max(a, Math.min(b, x)) : a; }
  function one(x) { return (Math.round(x * 1000) / 10).toFixed(1); }          // share -> "91.1"
  function num(n) { return Math.round(n).toLocaleString('en-US'); }
  function copy(o) { return JSON.parse(JSON.stringify(o)); }
  var uid = 0;
  function nid(p) { uid += 1; return 'nd-' + p + '-' + uid; }

  /* ================================================================ the arithmetic */
  var PRESETS = {
    demo: { bm25: false, dense: true, rerank: false, own: false, recall: 0.8, m: 0.06, a: 0.1, tool: true, t: 0.08, retries: 0, check: false, c: 0.7, f: 0.03, volume: 2000 },
    production: { bm25: true, dense: true, rerank: true, own: false, recall: 1, m: 0.06, a: 0.8, tool: true, t: 0.08, retries: 2, check: true, c: 0.7, f: 0.03, volume: 2000 },
    outage: { bm25: false, dense: false, rerank: false, own: false, recall: 0, m: 0.06, a: 0.1, tool: true, t: 0.08, retries: 2, check: true, c: 0.7, f: 0.03, volume: 2000 },
    flaky: { bm25: true, dense: true, rerank: true, own: false, recall: 1, m: 0.06, a: 0.8, tool: true, t: 0.4, retries: 0, check: true, c: 0.7, f: 0.03, volume: 2000 }
  };
  function clean(s) {
    var d = PRESETS.demo; s = s || {};
    function v(k) { return s[k] == null ? d[k] : s[k]; }
    return { bm25: !!v('bm25'), dense: !!v('dense'), rerank: !!v('rerank'), own: !!v('own'), recall: clamp(v('recall'), 0, 1), m: clamp(v('m'), 0, 1), a: clamp(v('a'), 0, 1),
      tool: !!v('tool'), t: clamp(v('t'), 0, 1), retries: Math.round(clamp(v('retries'), 0, 5)), check: !!v('check'), c: clamp(v('c'), 0, 1), f: clamp(v('f'), 0, 1),
      volume: Math.round(clamp(v('volume'), 1, 10000000)) };
  }
  function questions(s) {   // the retrieval lab's 10 questions, really searched with the chosen parts
    var run = AX.labTest.retrieve({ bm25: s.bm25, dense: s.dense, rerank: s.rerank, k: 60 });
    return run.map(function (r) {
      var top = r.ranked.slice(0, 3).filter(function (x) { return x[1] > 0; }).map(function (x) { return x[0]; });
      return { q: r.q, rel: r.rel, top: top, found: r.rel.some(function (d) { return top.indexOf(d) >= 0; }) };
    });
  }
  function outcome(F, s) {
    var T = s.tool ? 1 - Math.pow(s.t, s.retries + 1) : 1, c = s.check ? s.c : 0, f = s.check ? s.f : 0;
    var fromModel = F * s.m, fromSearch = (1 - F) * (1 - s.a), idk = (1 - F) * s.a, good = F * (1 - s.m);
    return { right: good * T * (1 - f), wrongSearch: fromSearch * T * (1 - c), wrongModel: fromModel * T * (1 - c), wrong: (fromSearch + fromModel) * T * (1 - c),
      idk: idk, stopped: (1 - idk) * (1 - T), caught: (fromSearch + fromModel) * T * c, alarm: good * T * f,
      held: idk + (1 - idk) * (1 - T) + (fromSearch + fromModel) * T * c + good * T * f };
  }
  function compute(spec) {
    var s = clean(spec), qs = s.own ? [] : questions(s);
    var F = s.own ? s.recall : qs.filter(function (q) { return q.found; }).length / qs.length;
    var r = outcome(F, s);
    r.recall = F;
    r.questions = qs.map(function (q) { var o = outcome(q.found ? 1 : 0, s); return { q: q.q, rel: q.rel, top: q.top, found: q.found, right: o.right, wrong: o.wrong, held: o.held }; });
    r.wrongPerDay = r.wrong * s.volume;
    return r;
  }
  function per100(r) {      // 100 answers in whole numbers that add up to 100 (largest remainder)
    var ks = ['right', 'wrong', 'held'], raw = ks.map(function (k) { return r[k] * 100; }), out = raw.map(Math.floor);
    var left = 100 - out.reduce(function (a, b) { return a + b; }, 0);
    raw.map(function (x, i) { return [x - Math.floor(x), i]; }).sort(function (a, b) { return b[0] - a[0]; }).slice(0, Math.max(0, left)).forEach(function (x) { out[x[1]]++; });
    return { right: out[0], wrong: out[1], held: out[2] };
  }

  /* an agent with n steps. p = one try succeeds, d = the check after a step notices a failed try, R = retries,
     review = share of finished runs a person reads, eye = share of wrong runs that person catches */
  function chain(s) {
    var x = (1 - s.p) * s.d, g = x >= 1 ? s.R + 1 : (1 - Math.pow(x, s.R + 1)) / (1 - x);
    var S = s.p * g, E = (1 - s.p) * (1 - s.d) * g, on = S + E, calls = 0;
    for (var i = 0; i < s.n; i++) calls += Math.pow(on, i) * g;
    var right = Math.pow(S, s.n), wrong0 = Math.pow(on, s.n) - right, caught = wrong0 * s.review * s.eye;
    return { right: right, wrong: wrong0 - caught, caught: caught, stopped: 1 - Math.pow(on, s.n), calls: calls, step: S, silent: E, k4: Math.pow(right, 4) };
  }

  /* permissions: three jobs, seven tools, two sessions */
  var TOOLS = [
    { id: 'orders', name: 'Read customer orders', legs: ['private'] },
    { id: 'export', name: 'Export the whole customer table', legs: ['private'] },
    { id: 'inbox', name: 'Read incoming customer emails', legs: ['untrusted'] },
    { id: 'web', name: 'Open any web page', legs: ['untrusted', 'out'], why: 'A page can carry instructions, and an address it opens can carry data out.' },
    { id: 'reply', name: 'Send an email', legs: ['out'] },
    { id: 'sales', name: 'Read daily sales totals', legs: ['private'] },
    { id: 'post', name: 'Post to the internal team channel', legs: [], why: 'Stays inside the company, so it is not a way out in this example.' }
  ];
  var JOBS = [
    { id: 'answer', name: 'Answer a customer who asks where their order is', needs: ['inbox', 'orders', 'reply'] },
    { id: 'market', name: 'Summarise three competitor web pages for the team', needs: ['web', 'post'] },
    { id: 'daily', name: 'Post yesterday’s sales total to the team channel', needs: ['sales', 'post'] }
  ];
  var LEGS = { 'private': 'Private data', untrusted: 'Text from strangers', out: 'A way out' };
  // config: {a: [tool ids], b: [tool ids], approve: [tool ids a person must approve]}
  function perms(cfg) {
    var sess = [cfg.a || [], cfg.b || []], ok = cfg.approve || [];
    var sessions = sess.map(function (ids) {
      var legs = { 'private': [], untrusted: [], out: [] }, open = [];
      ids.forEach(function (id) {
        var t = TOOLS.filter(function (x) { return x.id === id; })[0];
        t.legs.forEach(function (l) { legs[l].push(id); if (l === 'out' && ok.indexOf(id) < 0) open.push(id); });
      });
      return { legs: legs, all: !!(legs['private'].length && legs.untrusted.length && legs.out.length), exposed: !!(legs['private'].length && legs.untrusted.length && open.length), open: open };
    });
    var used = {}, jobs = JOBS.map(function (j) {
      var at = -1; sess.forEach(function (ids, i) { if (at < 0 && j.needs.every(function (n) { return ids.indexOf(n) >= 0; })) at = i; });
      if (at >= 0) j.needs.forEach(function (n) { used[at + n] = 1; });
      return { id: j.id, works: at >= 0, session: at };
    });
    var extra = []; sess.forEach(function (ids, i) { ids.forEach(function (id) { if (!used[i + id]) extra.push([i, id]); }); });
    var gates = ok.filter(function (id) { return sess[0].indexOf(id) >= 0 || sess[1].indexOf(id) >= 0; });
    var needless = gates.filter(function (id) { return !sessions.some(function (s, i) { return s.all && sess[i].indexOf(id) >= 0 && s.legs.out.indexOf(id) >= 0; }); });
    var works = jobs.every(function (j) { return j.works; }), exposed = sessions.some(function (s) { return s.exposed; });
    return { sessions: sessions, jobs: jobs, extra: extra, gates: gates, needless: needless, works: works, exposed: exposed, done: works && !exposed && !extra.length && !needless.length };
  }
  AX.sys = { PRESETS: PRESETS, clean: clean, compute: compute, outcome: outcome, per100: per100, chain: chain, perms: perms, TOOLS: TOOLS, JOBS: JOBS };

  /* ================================================================ 3D pieces shared by both scenes */
  function kit(ctx) {
    var T = ctx.THREE, mats = [];
    function mat(token, fallback, o) {
      var m = new T.MeshStandardMaterial(Object.assign({ roughness: 0.62, metalness: 0.02 }, o || {}));
      mats.push([m, token, fallback]); m.color.copy(ctx.color(token, fallback)); return m;
    }
    function rbox(w, h, d, r) {           // a box with rounded corners and a soft bevel, standing on y = 0
      r = Math.min(r || 0.12, w / 2 - 0.01, d / 2 - 0.01); var b = Math.min(0.045, h / 3, r / 2), W = w / 2 - b, D = d / 2 - b, q = Math.max(0.01, r - b);
      var s = new T.Shape(); s.moveTo(-W + q, -D); s.lineTo(W - q, -D); s.quadraticCurveTo(W, -D, W, -D + q); s.lineTo(W, D - q); s.quadraticCurveTo(W, D, W - q, D);
      s.lineTo(-W + q, D); s.quadraticCurveTo(-W, D, -W, D - q); s.lineTo(-W, -D + q); s.quadraticCurveTo(-W, -D, -W + q, -D);
      var g = new T.ExtrudeGeometry(s, { depth: Math.max(0.01, h - 2 * b), bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 3, curveSegments: 6 });
      g.rotateX(-Math.PI / 2); g.translate(0, b, 0); return g;
    }
    function mesh(geo, m, x, y, z, parent) {
      var o = new T.Mesh(geo, m); o.position.set(x || 0, y || 0, z || 0); o.castShadow = o.receiveShadow = true; (parent || ctx.scene).add(o); return o;
    }
    function light(span) {
      ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
      ctx.renderer.toneMapping = T.NoToneMapping;
      var hemi = new T.HemisphereLight(0xffffff, 0xb9c4cc, 1.9), key = new T.DirectionalLight(0xfff4e6, 2.3), rim = new T.DirectionalLight(0xcfe6ff, 0.7);
      key.position.set(-5, 13, 8); rim.position.set(9, 6, -9); key.castShadow = true;
      key.shadow.mapSize.set(ctx.small ? 1024 : 2048, ctx.small ? 1024 : 2048); key.shadow.radius = 5; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03;
      var c = key.shadow.camera; c.left = c.bottom = -span; c.right = c.top = span; c.near = 1; c.far = 40;
      ctx.scene.add(hemi, key, rim);
      var ground = new T.Mesh(new T.PlaneGeometry(90, 90), new T.ShadowMaterial({ opacity: 0.16 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ground.position.y = -0.01;
      ctx.scene.add(ground);
      return function (dark) { hemi.intensity = dark ? 1.25 : 1.9; key.intensity = dark ? 1.9 : 2.3; ground.material.opacity = dark ? 0.45 : 0.16; };
    }
    function isDark() { var c = ctx.color('--c-bg', '#fff'); return c.r + c.g + c.b < 1; }
    function tint(after) { mats.forEach(function (m) { m[0].color.copy(ctx.color(m[1], m[2])); }); if (after) after(isDark()); }
    function watch(fn) {                  // light <-> dark while the page is open
      var mo = new MutationObserver(fn), mq = matchMedia('(prefers-color-scheme: dark)');
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
      if (mq.addEventListener) mq.addEventListener('change', fn);
      return function () { mo.disconnect(); if (mq.removeEventListener) mq.removeEventListener('change', fn); };
    }
    function fit(dir, pts, pad) {         // nearest camera along dir that keeps every point in view, then centred
      var cam = ctx.camera, c = new T.Vector3(), d = new T.Vector3().fromArray(dir).normalize(), v = new T.Vector3(), lo = 4, hi = 120;
      new T.Box3().setFromPoints(pts).getCenter(c);
      function at(m) { cam.position.copy(c).addScaledVector(d, m); cam.lookAt(c); cam.updateMatrixWorld(); cam.updateProjectionMatrix(); }
      function edges() { var e = [9, -9, 9, -9]; pts.forEach(function (p) { v.copy(p).project(cam); e[0] = Math.min(e[0], v.x); e[1] = Math.max(e[1], v.x); e[2] = Math.min(e[2], v.y); e[3] = Math.max(e[3], v.y); }); return e; }
      for (var turn = 0; turn < 4; turn++) {
        lo = 4; hi = 120;
        for (var i = 0; i < 20; i++) { var mid = (lo + hi) / 2, e; at(mid); e = edges(); if (e[1] - e[0] < 2 * pad[0] && e[3] - e[2] < 2 * pad[1]) hi = mid; else lo = mid; }
        at(hi); e = edges();              // slide the target so the empty space is the same on both sides
        var half = Math.tan(cam.fov * Math.PI / 360) * hi, right = new T.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new T.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
        c.addScaledVector(right, (e[0] + e[1]) / 2 * half * cam.aspect).addScaledVector(up, (e[2] + e[3]) / 2 * half); at(hi);
      }
    }
    return { T: T, mat: mat, rbox: rbox, mesh: mesh, light: light, tint: tint, watch: watch, fit: fit, isDark: isDark };
  }
  function pin(ctx, node, vec) {          // put an HTML label over a point of the scene, kept inside the frame
    var v = vec.clone().project(ctx.camera), w = ctx.el.clientWidth, h = ctx.el.clientHeight, hw = node.offsetWidth / 2, hh = node.offsetHeight / 2;
    var x = Math.max(hw + 4, Math.min(w - hw - 4, (v.x + 1) / 2 * w)), y = Math.max(hh + 4, Math.min(h - hh - 4, (1 - v.y) / 2 * h));
    node.style.transform = 'translate(' + Math.round(x - hw) + 'px,' + Math.round(y - hh) + 'px)';
  }

  /* ================================================================ The Line, drawn */
  var X = [-5.6, -2.9, 0, 2.9, 5.7];      // search, rank, model, lookup, check
  function lineScene(host, get, labels, onPick) {
    if (!window.ND) return null;
    return window.ND.stage(host, { fov: 30, build: function (ctx) {
      var k = kit(ctx), T = k.T, mesh = k.mesh, rbox = k.rbox, root = new T.Group(); ctx.scene.add(root);
      var relight = k.light(13);
      var deck = k.mat('--c-surface', '#fff'), side = k.mat('--c-surface-2', '#eef0f3'), ink = k.mat('--nd-metal', '#3a434e', { roughness: 0.42, metalness: 0.25 }), green = k.mat('--c-brand', '#0b6e5b'),
        verm = k.mat('--c-accent', '#e4572e'), paper = k.mat('--nd-paper', '#fffdf8', { roughness: 0.8 }), ghost = k.mat('--nd-ghost', '#cfd5dc', { roughness: 0.9 }), grey = k.mat('--nd-held', '#8a95a3');
      // the bench: a long rounded slab, a lower plinth, the channel the requests run in
      mesh(rbox(16.6, 0.34, 3.5, 0.5), deck, 0.2, 0.16, 0, root); mesh(rbox(16.0, 0.18, 2.9, 0.4), ink, 0.2, 0, 0, root);
      mesh(rbox(15.4, 0.05, 0.62, 0.3), side, -0.1, 0.49, 0, root);
      [-0.38, 0.38].forEach(function (z) { mesh(rbox(15.4, 0.12, 0.07, 0.03), ink, -0.1, 0.49, z, root); });
      var parts = X.map(function (x, i) { var g = new T.Group(); g.position.set(x, 0.5, 0); root.add(g); g.userData.station = i; return { g: g, pulse: 0, lift: 1 }; });
      function own(list) { list.forEach(function (o) { o.userData.on = o.material; }); return list; }
      // 1 search: two racks of index cards, words behind and meaning in front
      var racks = [-1, 1].map(function (sgn) {
        var g = new T.Group(); g.position.z = sgn * 1.02; parts[0].g.add(g);
        mesh(rbox(1.75, 0.16, 0.78, 0.12), ink, 0, 0, 0, g);
        var cards = []; for (var i = 0; i < 9; i++) { var c = mesh(rbox(0.09, 0.86 + (i * 7 % 4) * 0.09, 0.6, 0.03), i % 3 === 1 ? green : paper, -0.68 + i * 0.17, 0.14, 0, g); c.rotation.z = -0.07; cards.push(c); }
        return { g: g, cards: own(cards) };
      });
      // 2 rank: a sorter, five bars from best to worst over the channel
      var posts = [-1, 1].map(function (s) { return mesh(rbox(0.2, 1.75, 0.2, 0.08), ink, 0, 0, s * 0.86, parts[1].g); });
      mesh(rbox(0.36, 0.14, 1.96, 0.1), ink, 0, 1.72, 0, parts[1].g);
      var bars = own([1.42, 1.16, 0.9, 0.64, 0.4].map(function (w, i) { return mesh(rbox(0.26, 0.13, w, 0.05), i ? paper : green, 0, 1.46 - i * 0.2, 0, parts[1].g); }));
      // 3 model: a frame with stacked layers that light up in turn
      [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(function (p) { mesh(rbox(0.17, 2.3, 0.17, 0.07), ink, p[0] * 0.92, 0, p[1] * 0.92, parts[2].g); });
      mesh(rbox(2.1, 0.17, 2.1, 0.22), ink, 0, 2.28, 0, parts[2].g);
      var glow = [0, 1, 2, 3, 4, 5].map(function (i) { var m = k.mat('--c-brand', '#0b6e5b', { emissive: new T.Color(0x000000), roughness: 0.4 }); return mesh(rbox(1.62, 0.13, 1.62, 0.18), m, 0, 0.72 + i * 0.25, 0, parts[2].g); });
      // 4 lookup: a small jointed arm that reaches to a database drum
      mesh(new T.CylinderGeometry(0.34, 0.4, 0.26, 28), ink, -0.1, 0.13, -1.05, parts[3].g);
      var arm = new T.Group(); arm.position.set(-0.1, 0.26, -1.05); parts[3].g.add(arm);
      mesh(rbox(0.24, 1.25, 0.24, 0.1), paper, 0, 0, 0, arm); mesh(new T.SphereGeometry(0.19, 20, 14), green, 0, 1.3, 0, arm);
      var fore = new T.Group(); fore.position.y = 1.3; arm.add(fore);
      var f1 = mesh(rbox(0.17, 1.12, 0.17, 0.07), paper, 0, 0, 0, fore); f1.rotation.x = Math.PI / 2 + 0.35;
      var claw = mesh(new T.CylinderGeometry(0.13, 0.17, 0.2, 20), green, 0, -0.42, 1.08, fore);
      var drum = own([0, 1, 2].map(function (i) { return mesh(new T.CylinderGeometry(0.52, 0.52, 0.22, 36), i === 1 ? green : paper, 0.1, 0.15 + i * 0.27, 1.1, parts[3].g); }));
      var armParts = own([arm.children[0], arm.children[1], f1, claw]);
      // 5 check: an arch with a scanning bar
      var arch = [-1, 1].map(function (s) { return mesh(rbox(0.34, 1.7, 0.26, 0.1), paper, 0, 0, s * 0.82, parts[4].g); }); arch.push(mesh(rbox(0.42, 0.26, 1.92, 0.12), paper, 0, 1.66, 0, parts[4].g)); own(arch);
      var scan = mesh(rbox(0.1, 0.06, 1.34, 0.02), verm, 0, 0.7, 0, parts[4].g); scan.castShadow = false;
      // the trays: 10 x 10 answers that reached people, and the ones held back
      function tray(x, z, w, d, m) { mesh(rbox(w, 0.2, d, 0.2), ink, x, 0, z, root); mesh(rbox(w - 0.24, 0.05, d - 0.24, 0.14), m, x, 0.18, z, root); }
      tray(10.7, 0, 3.5, 3.5, side); tray(5.7, 3.9, 3.5, 1.9, side);
      var ball = new T.SphereGeometry(0.135, 18, 12);
      function heap(m, n) { var h = new T.InstancedMesh(ball, m, n); h.castShadow = true; h.receiveShadow = true; h.frustumCulled = false; root.add(h); return h; }
      var heaps = { right: heap(green, 100), wrong: heap(verm, 100), held: heap(grey, 100) }, M = new T.Matrix4();
      var order = []; for (var i = 0; i < 100; i++) order.push(i); for (i = 99; i > 0; i--) { var j = (i * 7919 + 31) % (i + 1), sw = order[i]; order[i] = order[j]; order[j] = sw; }
      function fill() {
        var p = per100(get().result), out = p.right + p.wrong, r = 0, w = 0;
        for (var i = 0; i < 100; i++) {
          var cell = order[i]; M.makeTranslation(10.7 + (cell % 10 - 4.5) * 0.31, 0.36, (Math.floor(cell / 10) - 4.5) * 0.31);
          if (i < p.wrong) heaps.wrong.setMatrixAt(w++, M); else if (i < out) heaps.right.setMatrixAt(r++, M);
        }
        for (i = 0; i < p.held; i++) { M.makeTranslation(5.7 + (i % 10 - 4.5) * 0.31, 0.36 + Math.floor(i / 50) * 0.24, 3.9 + (Math.floor((i % 50) / 10) - 2) * 0.31); heaps.held.setMatrixAt(i, M); }
        heaps.right.count = r; heaps.wrong.count = w; heaps.held.count = p.held;
        for (var h in heaps) heaps[h].instanceMatrix.needsUpdate = true;
      }
      // the requests on the move: each one's fate is drawn from the computed shares, and it turns red where it goes wrong
      var N = ctx.small ? 8 : 13, moving = [], coat = { plain: ink, right: green, wrong: verm, held: grey }, capsule = new T.SphereGeometry(0.2, 22, 16);
      function fate() {
        var s = get().spec, r = get().result, u = Math.random(), F = Math.random() < r.recall, x = { turn: 2, end: 'right', at: 9 };
        if (!F) { if (u < s.a) return { turn: 2, end: 'held', at: 2 }; x = { turn: 0, end: 'wrong', at: 9 }; } else if (u < s.m) x = { turn: 2, end: 'wrong', at: 9 };
        if (s.tool && Math.random() < Math.pow(s.t, s.retries + 1)) return { turn: x.turn, end: 'held', at: 3, was: x.end };
        if (s.check && Math.random() < (x.end === 'wrong' ? s.c : s.f)) return { turn: x.turn, end: 'held', at: 4, was: x.end };
        return x;
      }
      for (i = 0; i < N; i++) { var o = mesh(capsule, ink, 0, 0.75, 0, root); moving.push({ o: o, x: -8 + i * (17.5 / N), f: fate(), side: 0 }); }
      function dress(b) {
        var past = b.x > X[b.f.turn] + 0.1, end = b.f.was || b.f.end;
        b.o.material = !past ? coat.plain : (b.f.end === 'held' && b.x >= X[b.f.at]) ? coat.held : (end === 'held' ? coat.held : coat[end]);
        b.o.position.set(b.x, 0.75, 0);
        if (b.f.end === 'held' && b.x >= X[b.f.at]) { b.o.position.set(X[b.f.at] + (5.7 - X[b.f.at]) * b.side, 0.75 + Math.sin(b.side * Math.PI) * 0.9 - b.side * 0.35, 3.9 * b.side); }
        else if (b.x > 8.2) { var u = Math.min(1, (b.x - 8.2) / 2.4); b.o.position.y = 0.75 + Math.sin(u * Math.PI) * 0.35 - u * 0.35; }
      }
      moving.forEach(function (b) { if (b.f.end === 'held' && b.x > X[b.f.at]) b.x = X[b.f.at] - 1; dress(b); });
      // on / off
      function paint(list, on) { list.forEach(function (o) { o.material = on ? o.userData.on : ghost; }); }
      function state() {
        var s = get().spec, any = s.own || s.bm25 || s.dense;
        paint(racks[0].cards, s.own || s.bm25); paint(racks[1].cards, s.own || s.dense);
        paint(bars, !s.own && s.rerank && any); paint(armParts, s.tool); paint(drum, s.tool); paint(arch, s.check); scan.visible = s.check;
        parts[0].on = any; parts[1].on = !s.own && s.rerank && any; parts[2].on = true; parts[3].on = s.tool; parts[4].on = s.check;
        fill();
      }
      function low(o, on, dt) { var to = on ? 1 : 0.2; o.scale.y += (to - o.scale.y) * (dt ? Math.min(1, dt * 7) : 1); }
      function settle(dt) {
        var s = get().spec; low(racks[0].g, s.own || s.bm25, dt); low(racks[1].g, s.own || s.dense, dt);
        [1, 3, 4].forEach(function (i) { low(parts[i].g, parts[i].on, dt); });
      }
      ctx.pickables = parts.map(function (p) { return p.g; });
      var narrow = null, tags = labels || [], TAGPOS = [[X[0], 2.0, 0], [X[1], 2.75, 0], [X[2], 3.5, 0], [X[3], 2.75, 0], [X[4], 2.9, 0], [10.7, 1.0, -2.0], [5.7, 0, 5.3]], tmp = new T.Vector3();
      function place() { root.updateMatrixWorld(true); tags.forEach(function (n, i) { if (n) { tmp.fromArray(TAGPOS[i]); if (narrow && i < 5) tmp.set(X[i], 0.6, i % 2 || i === 4 ? -3.3 : 3.3); if (narrow && i === 5) tmp.set(12.9, 0.4, 0); if (narrow && i === 6) tmp.set(7.4, 0.4, 3.9); root.localToWorld(tmp); pin(ctx, n, tmp); } }); }
      function look(w, h) {
        narrow = w / h < 1.25; root.rotation.y = narrow ? -Math.PI / 2 : 0; host.classList.toggle('is-narrow', narrow);
        root.updateMatrixWorld(true);
        var b = [[-8.2, 0, -1.8], [-8.2, 0, 1.8], [-1, 2.9, -1], [1, 2.9, -1], [12.5, 0, -1.8], [12.5, 0, 1.8], [12.5, 0.6, -1.8], [4, 0, 4.9], [7.5, 0, 4.9], [5.7, 2.5, -1]].concat(narrow ? [[0, 0, -4.9], [0, 0, 4.9]] : []).map(function (p) { return new T.Vector3().fromArray(p).applyMatrix4(root.matrixWorld); });
        if (narrow) k.fit([0.02, 1.7, 1], b, [0.96, 0.95]); else k.fit([0.06, 0.74, 1], b, [0.97, 0.84]);
        place();
      }
      var unwatch = k.watch(function () { k.tint(relight); if (h2) h2.redraw(); });
      var h2 = null; setTimeout(function () { h2 = host.__nd; }, 0);
      k.tint(relight); state(); settle(0);
      host.__line = function () { state(); if (ctx.still) settle(0); if (host.__nd) host.__nd.redraw(); };
      return {
        frame: function (t, dt) {
          if (ctx.still) return;
          settle(dt);
          moving.forEach(function (b) {
            if (b.f.end === 'held' && b.x >= X[b.f.at]) { b.side += dt * 1.1; if (b.side >= 1) { b.x = -8.2; b.side = 0; b.f = fate(); } }
            else { var was = b.x; b.x += dt * 2.1; X.forEach(function (sx, i) { if (was < sx && b.x >= sx) parts[i].pulse = 1; }); if (b.x > 10.6) { b.x = -8.2; b.f = fate(); } }
            dress(b);
          });
          parts.forEach(function (p) { p.pulse = Math.max(0, p.pulse - dt * 1.7); });
          racks.forEach(function (r) { r.cards.forEach(function (c, i) { c.position.y = 0.14 + Math.max(0, Math.sin(parts[0].pulse * Math.PI) - Math.abs(i - 4) * 0.16) * 0.22; }); });
          bars.forEach(function (b, i) { b.position.x = Math.sin(parts[1].pulse * Math.PI) * (i % 2 ? 0.16 : -0.16); });
          glow.forEach(function (g, i) { g.material.emissive.copy(g.material.color).multiplyScalar(Math.max(0, Math.sin((parts[2].pulse * 1.6 - i * 0.12) * Math.PI)) * 0.55); });
          arm.rotation.y = Math.sin(parts[3].pulse * Math.PI) * 0.5; fore.rotation.x = Math.sin(parts[3].pulse * Math.PI) * 0.22;
          scan.position.y = 0.35 + (0.5 + 0.5 * Math.sin(t * 2.2)) * 1.15;
        },
        resize: look,
        pick: function (o) { while (o && o.userData.station == null) o = o.parent; if (o) onPick(o.userData.station); },
        dispose: function () { unwatch(); host.__line = null; }
      };
    } });
  }

  /* ================================================================ The Line, with its switches */
  var STATIONS = ['Search', 'Rank', 'Model', 'Lookup', 'Check'];
  var ARTICLES = {};
  function still(p) {                     // the picture without WebGL: the same five steps and the same 100 answers
    var h = '<svg viewBox="0 0 640 190" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" aria-hidden="true"><line x1="24" y1="80" x2="440" y2="80" stroke="var(--c-line)" stroke-width="10" stroke-linecap="round"/>';
    STATIONS.forEach(function (n, i) { h += '<rect x="' + (30 + i * 82) + '" y="50" width="62" height="60" rx="10" fill="var(--c-surface)" stroke="var(--fig-line)"/><text x="' + (61 + i * 82) + '" y="85" text-anchor="middle" font-size="13" fill="var(--c-ink)">' + n + '</text>'; });
    for (var i = 0; i < 100; i++) h += '<circle cx="' + (464 + (i % 10) * 16) + '" cy="' + (20 + Math.floor(i / 10) * 16) + '" r="5.5" fill="var(' + (i < p.wrong ? '--c-accent' : i < p.wrong + p.right ? '--c-brand' : '--fig-line') + ')"/>';
    return h + '</svg>';
  }
  AX.line = function (el, opts) {
    opts = opts || {};
    var lab = opts.mode === 'lab', s = clean(opts.spec || PRESETS[lab ? 'demo' : 'production']), r = compute(s), fired = false, given = false, focusQ = 4, live = null, dead = false;
    AX.labTest.CORPUS && AX.labTest.CORPUS.forEach(function (d) { ARTICLES[d[0]] = d[1]; });
    function tog(k, label, hint) { return '<label class="ln-tog"><input type="checkbox" data-k="' + k + '"><span><b>' + label + '</b>' + (hint ? '<small>' + hint + '</small>' : '') + '</span></label>'; }
    function sl(k, label, max, step, hint) { var i = nid(k); return '<div class="ln-sl" data-row="' + k + '"><label for="' + i + '">' + label + (hint ? '<small>' + hint + '</small>' : '') + '</label><input type="range" id="' + i + '" min="0" max="' + max + '" step="' + step + '" data-k="' + k + '"><output for="' + i + '" data-o="' + k + '"></output></div>'; }
    var h = '<div class="ln ' + (lab ? 'is-lab' : 'is-hero') + '"><div class="ln-stage" data-r="stage"><div class="nd-still" data-r="still">' + still(per100(r)) + '</div>' +
      STATIONS.map(function (n, i) { return '<button type="button" class="ln-tag" data-st="' + i + '"><i></i>' + n + '</button>'; }).join('') +
      '<span class="ln-tag flat" data-tr="out"></span><span class="ln-tag flat" data-tr="held"></span></div>' +
      '<div class="ln-sum" role="status" aria-live="polite"><p class="ln-count"><span class="g"><b data-n="right"></b> right</span><span class="w"><b data-n="wrong"></b> wrong, and nobody knows</span><span class="h"><b data-n="held"></b> held back</span></p><p class="ln-say" data-r="say"></p></div>' +
      '<div class="ln-pre" role="group" aria-label="Start from">' + [['production', 'Production'], ['demo', 'The demo'], ['outage', 'Search is down'], ['flaky', 'Lookup is flaky']].map(function (p) { return '<button type="button" class="ui-btn sm" data-pre="' + p[0] + '">' + p[1] + '</button>'; }).join('') + '</div>';
    if (lab) {
      h += '<div class="ln-desk"><div class="ln-ctl"><section><h3>Search and rank</h3>' + tog('bm25', 'Keyword search', 'real BM25, finds exact codes') + tog('dense', 'Meaning search', 'simulated with a small synonym map') + tog('rerank', 'Rank the top 10 again') +
        tog('own', 'Use my own number instead', 'the share of your test questions where the right passage came back') + sl('recall', 'Right passage found', 1, 0.01) + '</section>' +
        '<section><h3>Model</h3>' + sl('m', 'Wrong even with the right passage', 0.4, 0.01) + sl('a', 'Says “I don’t know” when it is missing', 1, 0.05) + '</section>' +
        '<section><h3>Lookup in another system</h3>' + tog('tool', 'The answer needs a lookup') + sl('t', 'A try fails', 0.6, 0.01) + sl('retries', 'Retries after a failure', 5, 1) + '</section>' +
        '<section><h3>Check before sending</h3>' + tog('check', 'Check every answer') + sl('c', 'Wrong answers it stops', 1, 0.01, 'measure it on labelled answers') + sl('f', 'Right answers it stops by mistake', 0.3, 0.01) + '</section>' +
        '<section class="ln-vol"><label>Requests a day <input type="number" min="1" max="10000000" step="100" data-k="volume"></label></section></div>' +
        '<div class="ln-out"><h3>Where the wrong answers start</h3><div class="ln-src" data-r="src"></div><p class="lab-verdict" data-r="verdict" role="status"></p>' +
        '<div data-r="walk"></div></div></div>' +
        '<details class="ln-how"><summary>How this is worked out, and what it leaves out</summary><p>Search is run for real on the ten test questions and sixteen articles of the retrieval lab. The other shares are yours to set. Every request then goes through the steps in order, and each step is treated as independent of the others:</p>' +
        '<p class="ln-eq">right = found × (1 − model error) × lookup works × (1 − false stops)<br>wrong = (found × model error + not found × (1 − “I don’t know”)) × lookup works × (1 − stopped by the check)<br>lookup works = 1 − (share of tries that fail) <sup>tries</sup></p>' +
        '<p>Real systems are messier: failures come together, a hard question is hard for every step, and a wrong passage sometimes still leads to a right answer. Use this to see which part to measure and fix first, not to promise a number.</p></details>';
    }
    el.innerHTML = h + '</div>';
    function q(sel) { return el.querySelector(sel); }
    var tags = Array.prototype.slice.call(el.querySelectorAll('[data-st]')).concat([q('[data-tr=out]'), q('[data-tr=held]')]);
    function say(p) {
      var any = s.own || s.bm25 || s.dense, worst = r.wrongSearch >= r.wrongModel ? 'search' : 'model';
      if (!any) return 'With search off the model still answers. It has nothing to go on, so ' + (p.right ? 'almost every' : 'every') + ' answer it does give is made up' + (s.check ? ', and the check lets some of them through.' : '.');
      if (s.tool && r.stopped > 0.2) return 'The lookup fails so often that ' + Math.round(r.stopped * 100) + ' of 100 people get no answer. Retries would fix most of that.';
      if (r.wrong < 0.02) return 'No single part is perfect. Together they let ' + one(r.wrong) + ' wrong answers in 100 through.';
      return 'Most wrong answers start in ' + (worst === 'search' ? 'search: the right passage never reached the model.' : 'the model: it had the right passage and still got it wrong.') + (s.check ? '' : ' Nothing checks them on the way out.');
    }
    function draw(quiet) {
      r = compute(s); var p = per100(r);
      ['right', 'wrong', 'held'].forEach(function (k) { q('[data-n=' + k + ']').textContent = p[k]; });
      q('[data-r=say]').textContent = say(p);
      q('[data-tr=out]').textContent = 'What people see: ' + (p.right + p.wrong); q('[data-tr=held]').textContent = 'Held back: ' + p.held;
      var on = [s.own || s.bm25 || s.dense, !s.own && s.rerank && (s.bm25 || s.dense), true, s.tool, s.check];
      el.querySelectorAll('[data-st]').forEach(function (b, i) { b.classList.toggle('off', !on[i]); if (i === 2) { b.disabled = true; b.title = 'The model is always there'; } else b.setAttribute('aria-pressed', String(!!on[i])); });
      if (!q('.nd-canvas')) q('[data-r=still]').innerHTML = still(p);
      el.querySelectorAll('[data-pre]').forEach(function (b) { b.setAttribute('aria-pressed', String(JSON.stringify(clean(PRESETS[b.getAttribute('data-pre')])) === JSON.stringify(Object.assign({}, s, { recall: PRESETS[b.getAttribute('data-pre')].recall, volume: 2000 })))); });
      if (lab) {
        el.querySelectorAll('.ln-desk [data-k]').forEach(function (i) { var k = i.getAttribute('data-k'); if (i.type === 'checkbox') i.checked = s[k]; else if (document.activeElement !== i || i.type === 'range') i.value = s[k]; });
        el.querySelectorAll('[data-o]').forEach(function (o) { var k = o.getAttribute('data-o'); o.textContent = k === 'retries' ? s.retries : Math.round(s[k] * 100) + '%'; });
        function show(k, v) { q('[data-row=' + k + ']').hidden = !v; }
        show('recall', s.own); show('t', s.tool); show('retries', s.tool); show('c', s.check); show('f', s.check);
        ['bm25', 'dense', 'rerank'].forEach(function (k) { q('[data-k=' + k + ']').disabled = s.own; });
        var tot = Math.max(r.wrong, 1e-9);
        q('[data-r=src]').innerHTML = [['Search missed the passage', r.wrongSearch], ['The model misread it', r.wrongModel]].map(function (x) {
          return '<div><span>' + x[0] + '</span><b>' + one(x[1]) + ' in 100</b><i style="--w:' + (r.wrong > 0 ? x[1] / tot : 0) + '"></i></div>'; }).join('') +
          '<p class="small muted">Right passage in the top 3: <b>' + Math.round(r.recall * 100) + '%</b>. Held back: ' + one(r.idk) + ' said “I don’t know”, ' + one(r.stopped) + ' lookup failed, ' + one(r.caught) + ' caught by the check, ' + one(r.alarm) + ' stopped by mistake.</p>';
        var ok = r.wrong <= 0.02 && r.right >= 0.85 && s.m >= 0.0599 && !s.own, v = q('[data-r=verdict]');
        v.className = 'lab-verdict' + (ok && !given ? ' ok' : '');
        v.textContent = 'About ' + num(r.wrongPerDay) + ' wrong answers a day at ' + num(s.volume) + ' requests. ' + (ok && given ? 'This one was ready-made. Start from “The demo” and get here yourself to reach the goal.' : ok ? 'Goal reached with the same model: you fixed the system around it.' : s.own ? 'Your own number is in use. Switch it off to play for the goal.' : s.m < 0.0599 ? 'The goal keeps the model at 6% wrong or worse: fix the parts around it.' : 'Goal: at most 2 wrong and at least 85 right in 100, with the model left at 6%.');
        walk();
        if (ok && !given && !fired && opts.onDone) { fired = true; opts.onDone(100, JSON.stringify({ right: Math.round(r.right * 1000) / 10, wrong: Math.round(r.wrong * 1000) / 10, recall: Math.round(r.recall * 100), retries: s.retries })); }
      }
      var host = q('[data-r=stage]'); if (host.__line) host.__line();
      if (!quiet && opts.onChange) opts.onChange(JSON.stringify(s));
    }
    function walk() {                     // follow one real test question
      var box = q('[data-r=walk]');
      if (s.own) { box.innerHTML = '<p class="small muted">Following single questions needs the example search, so it is off while your own number is in use.</p>'; return; }
      var x = r.questions[focusQ], T = s.tool ? 1 - Math.pow(s.t, s.retries + 1) : 1, any = s.bm25 || s.dense;
      box.innerHTML = '<h3>Follow one question through</h3><label class="ln-pick">Question <select data-q>' + r.questions.map(function (y, i) { return '<option value="' + i + '"' + (i === focusQ ? ' selected' : '') + '>' + (y.found ? '' : 'Missed: ') + esc(y.q) + '</option>'; }).join('') + '</select></label><ol class="ln-walk">' +
        '<li class="' + (x.found ? 'ok' : 'no') + '"><b>Search</b><span>' + (x.top.length ? 'Top results: ' + x.top.map(function (d) { return x.rel.indexOf(d) >= 0 ? '<mark>' + esc(ARTICLES[d] || d) + '</mark>' : esc(ARTICLES[d] || d); }).join(', ') + '. ' : 'Nothing came back. ') + (x.found ? 'The right article is there.' : 'The right article, “' + esc(ARTICLES[x.rel[0]] || '') + '”, is not.') + '</span></li>' +
        '<li class="' + (x.found ? 'ok' : 'no') + '"><b>Model</b><span>' + (x.found ? 'Answers correctly ' + Math.round((1 - s.m) * 100) + ' times in 100.' : 'Has no source. It admits that ' + Math.round(s.a * 100) + ' times in 100 and makes something up the other ' + (100 - Math.round(s.a * 100)) + '.') + '</span></li>' +
        '<li class="' + (T > 0.98 ? 'ok' : 'no') + '"><b>Lookup</b><span>' + (s.tool ? 'Works ' + one(T) + ' times in 100 with ' + (s.retries + 1) + (s.retries ? ' tries.' : ' try.') : 'Not needed.') + '</span></li>' +
        '<li class="' + (s.check ? 'ok' : 'no') + '"><b>Check</b><span>' + (s.check ? 'Stops ' + Math.round(s.c * 100) + ' in 100 wrong answers, and ' + Math.round(s.f * 100) + ' in 100 right ones.' : 'There is none. Whatever comes out is sent.') + '</span></li></ol>' +
        '<p class="ln-end">For this question: <b class="g">' + one(x.right) + '</b> right, <b class="w">' + one(x.wrong) + '</b> wrong, <b>' + one(x.held) + '</b> held back in 100.</p>';
    }
    function flip(i) {
      if (i === 0) { var any = s.own || s.bm25 || s.dense; s.own = false; s.bm25 = s.dense = !any; } else if (i === 1) { s.own = false; s.rerank = !s.rerank; } else if (i === 3) s.tool = !s.tool; else if (i === 4) s.check = !s.check;
      draw();
    }
    function onClick(e) {
      var b = e.target.closest('button'); if (!b || !el.contains(b)) return;
      if (b.hasAttribute('data-st')) flip(+b.getAttribute('data-st'));
      else if (b.hasAttribute('data-pre')) { var v = s.volume; given = b.getAttribute('data-pre') !== 'demo'; s = clean(PRESETS[b.getAttribute('data-pre')]); s.volume = v; draw(); }
    }
    function onInput(e) {
      var k = e.target.getAttribute('data-k');
      if (e.target.hasAttribute('data-q')) { focusQ = +e.target.value; walk(); q('[data-q]').focus(); return; }
      if (!k) return;
      if (e.target.type === 'number' && !(parseFloat(e.target.value) > 0)) return;
      s[k] = e.target.type === 'checkbox' ? e.target.checked : parseFloat(e.target.value) || 0; s = clean(s); draw();
    }
    el.addEventListener('click', onClick); el.addEventListener('input', onInput);
    draw(true);
    live = lineScene(q('[data-r=stage]'), function () { return { spec: s, result: r }; }, tags, function (i) { if (i !== 2) flip(i); });
    return { spec: function () { return JSON.stringify(s); }, set: function (j) { given = true; s = clean(typeof j === 'string' ? JSON.parse(j) : j); draw(true); },
      destroy: function () { if (dead) return; dead = true; el.removeEventListener('click', onClick); el.removeEventListener('input', onInput); if (live) live.dispose(); el.innerHTML = ''; } };
  };

  /* ================================================================ your programs as towers */
  AX.stack = function (el, json) {
    var tr = JSON.parse(json), live = null;
    el.innerHTML = '<div class="nd-still sk-still" aria-hidden="true"><div>' + tr.map(function (t) { return '<span>' + t.mods.map(function (m) { return '<i class="' + (m >= 100 ? 'on' : m > 0 ? 'mid' : '') + '"></i>'; }).join('') + '</span>'; }).join('') + '</div></div>' +
      tr.map(function (t) { var d = t.mods.filter(function (m) { return m >= 100; }).length; return '<a class="ln-tag sk-tag' + (d ? '' : ' off') + '" href="#tracks/' + esc(t.id) + '" title="' + esc(t.title) + '" aria-label="' + esc(t.title) + ': ' + d + ' of ' + t.mods.length + ' modules complete">' + esc(t.code) + '</a>'; }).join('');
    var tags = Array.prototype.slice.call(el.querySelectorAll('.sk-tag'));
    if (window.ND) live = window.ND.stage(el, { fov: 28, build: function (ctx) {
      var k = kit(ctx), T = k.T, root = new T.Group(); ctx.scene.add(root); var relight = k.light(12);
      var deck = k.mat('--c-surface', '#fff'), ink = k.mat('--nd-metal', '#3a434e', { roughness: 0.42, metalness: 0.25 }), green = k.mat('--c-brand', '#0b6e5b'), mid = k.mat('--nd-mid', '#8fc7b8'), ghost = k.mat('--nd-ghost', '#cfd5dc', { roughness: 0.9 }), verm = k.mat('--c-accent', '#e4572e');
      var small = ctx.el.clientWidth < 560, cols = small ? 5 : tr.length, pts = [], plate = k.rbox(1.18, 0.3, 1.18, 0.2), towers = [];
      tr.forEach(function (t, i) {
        var row = Math.floor(i / cols), inRow = Math.min(cols, tr.length - row * cols), x = (i % cols - (inRow - 1) / 2) * 1.72, z = small ? row * 4.6 - 2.4 : 0, g = new T.Group();
        g.position.set(x, 0.3, z); g.userData.id = t.id; root.add(g); towers.push(g);
        t.mods.forEach(function (m, j) { var o = k.mesh(plate, m >= 100 ? green : m > 0 ? mid : ghost, 0, 0.04 + j * 0.37, 0, g); o.rotation.y = (j % 2 ? 1 : -1) * 0.03; });
        if (t.cert) { k.mesh(new T.CylinderGeometry(0.035, 0.035, 0.72, 12), ink, 0, 0.04 + t.mods.length * 0.37 + 0.34, 0, g); k.mesh(k.rbox(0.5, 0.3, 0.04, 0.05), verm, 0.27, 0.04 + t.mods.length * 0.37 + 0.38, 0, g); }
        pts.push(new T.Vector3(x, 0.05, z + 1.25));
      });
      var W = cols * 1.72 + 0.6, D = small ? 8.4 : 2.7; k.mesh(k.rbox(W, 0.3, D, 0.4), deck, 0, 0, small ? 0.2 : 0.25, root);
      ctx.pickables = towers; var over = null;
      var unwatch = k.watch(function () { k.tint(relight); if (el.__nd) el.__nd.redraw(); }); k.tint(relight);
      return {
        resize: function () { k.fit([0.1, small ? 1.15 : 0.6, 1], [[-W / 2, 0, D / 2 + 0.4], [W / 2, 0, D / 2 + 0.4], [-W / 2, 0, -D / 2], [W / 2, 0, -D / 2], [-W / 2 + 0.6, 2.5, 0], [W / 2 - 0.6, 2.5, 0]].map(function (p) { return new T.Vector3().fromArray(p); }), [0.97, 0.9]); tags.forEach(function (n, i) { pin(ctx, n, pts[i]); }); },
        frame: function (t) { if (ctx.still) return; towers.forEach(function (g, i) { var up = over === i ? 0.14 : 0; g.position.y += (0.3 + up - g.position.y) * 0.15; }); },
        pick: function (o) { while (o && !o.userData.id) o = o.parent; if (o) window.location.hash = '#tracks/' + o.userData.id; },
        dispose: unwatch
      };
    } });
    return function () { if (live) live.dispose(); el.innerHTML = ''; };
  };

  /* ================================================================ lab: how reliable is a chain of steps? */
  function labAgent(el, done) {
    var s = { n: 10, p: 0.95, d: 0, R: 0, review: 0, eye: 0.9 }, fired = false;
    var F = [['n', 'Steps in the task', 1, 20, 1, 'fewer, bigger steps mean fewer places to fail'], ['p', 'One step works', 0.7, 1, 0.01, 'measured per step, not guessed'], ['d', 'The check after a step notices a failure', 0, 1, 0.05, 'a schema, a test, a look at the result'], ['R', 'Retries when it notices', 0, 4, 1, 'only for steps that are safe to repeat'], ['review', 'Finished runs a person reads', 0, 1, 0.05, 'they catch 9 wrong runs in 10 here']];
    el.innerHTML = '<div class="lab lab-agent"><div class="lab-brief"><b>The agent:</b> it reads an invoice, matches the order, checks tax, books the payment and tells the supplier. Ten steps, each right 95 times in 100. <b>One wrong step the agent does not notice spoils the whole run.</b></div>' +
      '<div class="ag-run" data-r="run" aria-hidden="true"></div><div class="lab-cols"><div class="lab-ctl">' + F.map(function (x) { var i = nid(x[0]); return '<div class="lab-sl"><label for="' + i + '"><b>' + x[1] + '</b><small>' + x[5] + '</small></label><div class="row"><input type="range" id="' + i + '" min="' + x[2] + '" max="' + x[3] + '" step="' + x[4] + '" value="' + s[x[0]] + '" data-k="' + x[0] + '"><output data-o="' + x[0] + '"></output></div></div>'; }).join('') +
      '</div><div class="lab-out"><div class="lab-kpis four"><div><span>Right</span><b data-r="right"></b></div><div><span>Wrong, sent</span><b data-r="wrong"></b></div><div><span>Stopped or caught</span><b data-r="stop"></b></div><div><span>Calls per run</span><b data-r="calls"></b></div></div>' +
      '<p data-r="more" class="small muted"></p><p class="lab-verdict" data-r="verdict" role="status"></p></div></div>' +
      '<details class="ln-how"><summary>How this is worked out, and what it leaves out</summary><p class="ln-eq">with no checks: right = (one step works) <sup>steps</sup>, so 0.90 <sup>7</sup> = 47.8% and 0.95 <sup>10</sup> = 59.9%</p><p>With checks, a failed try that is noticed is tried again; when retries run out the run stops. A failure nobody notices goes on to the end and counts as wrong. Steps are treated as independent and equally hard, and merging steps is assumed not to make each one harder. Real agents break both rules, so measure your own steps from traces.</p></details></div>';
    function q(x) { return el.querySelector(x); }
    function draw() {
      var r = chain(s), one95 = Math.abs(s.p - 0.95) < 0.001;
      F.forEach(function (x) { q('[data-o=' + x[0] + ']').textContent = x[0] === 'n' || x[0] === 'R' ? s[x[0]] : Math.round(s[x[0]] * 100) + '%'; });
      q('[data-r=right]').textContent = one(r.right) + '%'; q('[data-r=wrong]').textContent = one(r.wrong) + '%'; q('[data-r=stop]').textContent = one(r.stopped + r.caught) + '%'; q('[data-r=calls]').textContent = r.calls.toFixed(1);
      q('[data-r=more]').textContent = 'The same task done right four times in a row: ' + one(r.k4) + '%. A person reads ' + Math.round(s.review * (1 - r.stopped) * 100) + ' runs in 100 and catches ' + one(r.caught) + '.';
      var line = ''; for (var i = 1; i <= s.n; i++) { var a = Math.pow(r.step, i); line += '<i style="--h:' + a.toFixed(3) + '"><b>' + Math.round(a * 100) + '</b></i>'; } q('[data-r=run]').innerHTML = line;
      var ok = r.right >= 0.95 && r.wrong <= 0.02 && s.review <= 0.5 && s.p <= 0.9501, v = q('[data-r=verdict]'); v.className = 'lab-verdict' + (ok ? ' ok' : '');
      v.textContent = ok ? 'Goal reached with the same model. You shortened the chain, made failures loud and kept a person for the rest.' : !one95 && s.p > 0.95 ? 'The goal keeps each step at 95% or worse. A better model is not the lever you control.' : s.d === 0 && s.R > 0 ? 'Retries do nothing yet: nothing notices a failure, so nothing is retried.' : r.stopped > 0.1 ? 'Failures are loud now, which is safer. Allow a retry so the run can recover.' : 'Goal: at least 95% right and at most 2% wrong, with a person reading no more than half the runs.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ steps: s.n, detect: s.d, retries: s.R, review: s.review, right: Math.round(r.right * 1000) / 10, wrong: Math.round(r.wrong * 1000) / 10 })); }
    }
    function on(e) { var k = e.target.getAttribute('data-k'); if (k) { s[k] = +e.target.value; draw(); } }
    el.addEventListener('input', on); draw();
    return function () { el.removeEventListener('input', on); };
  }

  /* ================================================================ lab: who may do what? */
  function labPerms(el, done) {
    var c = { a: TOOLS.map(function (t) { return t.id; }), b: [], approve: [] }, fired = false;
    el.innerHTML = '<div class="lab lab-perms"><div class="lab-brief"><b>The assistant:</b> one agent holds every tool a small shop has. Three jobs must keep working. A session is <b>exposed</b> when it can read private data, reads text written by strangers, and has a way to send something out that nobody approves. Then hidden instructions in one email are enough. Take tools away, use a second session, and ask a person only where it counts.</div>' +
      '<div class="pm-wrap"><table class="lab-table pm"><caption class="ui-sr">Which session has which tool</caption><thead><tr><th scope="col">Tool</th><th scope="col">Session A</th><th scope="col">Session B</th><th scope="col">A person approves</th></tr></thead><tbody>' + TOOLS.map(function (t) {
        return '<tr><th scope="row">' + esc(t.name) + '<small>' + (t.legs.length ? t.legs.map(function (l) { return LEGS[l]; }).join(' + ') : 'None of the three') + (t.why ? '. ' + esc(t.why) : '') + '</small></th>' + ['a', 'b', 'approve'].map(function (k) { return '<td data-l="' + (k === 'approve' ? 'Approve' : 'Session ' + k.toUpperCase()) + '">' + (k === 'approve' && t.legs.indexOf('out') < 0 ? '<span class="muted" aria-hidden="true">·</span>' : '<input type="checkbox" data-s="' + k + '" data-t="' + t.id + '" aria-label="' + esc(t.name) + ', ' + (k === 'approve' ? 'a person approves each use' : 'session ' + k.toUpperCase()) + '">') + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table>' +
      '<div class="pm-side"><div data-r="sess" class="pm-sess"></div><h3>The three jobs</h3><ul data-r="jobs" class="pm-jobs"></ul><p class="lab-verdict" data-r="verdict" role="status"></p></div></div>' +
      '<p class="small muted">A simplified rule of thumb, after Simon Willison’s “lethal trifecta”. It finds the riskiest combination, not every risk: a real review also looks at each tool’s own rights, logging, and what an approval screen shows.</p></div>';
    function q(x) { return el.querySelector(x); }
    function name(id) { return TOOLS.filter(function (t) { return t.id === id; })[0].name; }
    function draw() {
      var r = perms(c);
      el.querySelectorAll('[data-s]').forEach(function (i) { i.checked = c[i.getAttribute('data-s')].indexOf(i.getAttribute('data-t')) >= 0; });
      q('[data-r=sess]').innerHTML = r.sessions.map(function (x, i) { var empty = !(i ? c.b : c.a).length;
        return '<div class="' + (x.exposed ? 'bad' : 'ok') + '"><b>Session ' + 'AB'[i] + ': ' + (empty ? 'empty' : x.exposed ? 'exposed' : x.all ? 'guarded by a person' : 'one leg missing') + '</b><span>' + Object.keys(LEGS).map(function (l) { return '<i class="' + (x.legs[l].length ? 'on' : '') + '">' + LEGS[l] + '<em class="ui-sr">' + (x.legs[l].length ? ' yes' : ' no') + '</em></i>'; }).join('') + '</span></div>'; }).join('');
      q('[data-r=jobs]').innerHTML = JOBS.map(function (j, i) { var w = r.jobs[i]; return '<li class="' + (w.works ? 'ok' : 'no') + '"><b>' + (w.works ? 'Works' : 'Broken') + '</b> ' + esc(j.name) + (w.works ? '' : '<small>Needs, in one session: ' + j.needs.map(name).join(', ') + '</small>') + '</li>'; }).join('');
      var v = q('[data-r=verdict]'); v.className = 'lab-verdict' + (r.done ? ' ok' : '');
      v.textContent = r.done ? 'Goal reached. The one job that truly needs all three has a person at the way out, and nothing holds a tool it doesn’t use.' : r.exposed ? 'Still exposed through: ' + r.sessions.map(function (x) { return x.exposed ? x.open.map(name).join(', ') : ''; }).filter(Boolean).join('; ') + '.' : !r.works ? 'Safe, but a job is broken. A system that can’t do its work gets its limits removed.' : r.extra.length ? 'Safe and working. Now remove what no job uses: ' + r.extra.map(function (x) { return name(x[1]) + ' (' + 'AB'[x[0]] + ')'; }).join(', ') + '.' : 'Working and safe, but someone approves things that don’t need it: ' + r.needless.map(name).join(', ') + '. People stop reading when every box asks.';
      if (r.done && !fired && done) { fired = true; done(100, JSON.stringify({ a: c.a.join(','), b: c.b.join(','), approve: c.approve.join(',') })); }
    }
    function on(e) { var k = e.target.getAttribute('data-s'), t = e.target.getAttribute('data-t'); if (!k) return; var i = c[k].indexOf(t); if (e.target.checked && i < 0) c[k].push(t); if (!e.target.checked && i >= 0) c[k].splice(i, 1); draw(); }
    el.addEventListener('change', on); draw();
    return function () { el.removeEventListener('change', on); };
  }

  var MORE = { agent: labAgent, perms: labPerms, system: function (el, done) { var h = AX.line(el, { mode: 'lab', onDone: done }); el.__system = h; return function () { el.__system = null; h.destroy(); }; } };
  var first = AX.lab;
  AX.lab = function (el, name, onDone) {
    if (!MORE[name]) return first ? first(el, name, onDone) : function () {};
    if (!el) return function () {};
    return MORE[name](el, function (score, detail) { if (onDone) { try { onDone(score, detail); } catch (e) { console.error(e); } } });
  };
})();
