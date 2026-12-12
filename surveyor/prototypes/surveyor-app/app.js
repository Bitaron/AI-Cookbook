// PROTOTYPE — throwaway. The pages design over one Engine state.
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var esc = function (t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
  function md(t) { // tiny markdown: headings, bold, inline code, bullets, links stay text
    return esc(t).split(/\n/).map(function (l) {
      l = l.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>');
      if (/^#{1,4} /.test(l)) return '<div style="font-weight:650;margin-top:8px">' + l.replace(/^#+ /, '') + '</div>';
      if (/^\s*[-*] /.test(l)) return '<div style="padding-left:14px;text-indent:-10px">• ' + l.replace(/^\s*[-*] /, '') + '</div>';
      return l ? '<div>' + l + '</div>' : '<div style="height:6px"></div>';
    }).join('');
  }
  function store(k, v) { try { if (v === undefined) return JSON.parse(localStorage.getItem('sv-' + k)); localStorage.setItem('sv-' + k, JSON.stringify(v)); } catch (e) { return null; } }

  var cfg = Object.assign({}, Engine.DEFAULT, store('cfg') || {});
  var S = Engine.init(cfg);
  var UI = { view: 'pages', focus: null, tab: 'decide', page: null, qa: {}, live: false, player: null, drawer: null, draft: {} };

  // ------------------------------------------------------------------ actions
  function act(a) {
    var before = S.pages.length;
    S = Engine.dispatch(S, a);
    if (S.pages.length > before) UI.page = S.pages[S.pages.length - 1].id;
    toast(S.last);
    autoFocus();
    render();
  }
  function autoFocus() {
    if (S.round && S.round.open) {
      var need = S.round.ids.filter(function (id) { return Engine.needsAnswer(S, S.tickets[id]); });
      if (!UI.focus || S.round.ids.indexOf(UI.focus) < 0 || !Engine.needsAnswer(S, S.tickets[UI.focus])) {
        if (need.length) { UI.focus = need[0]; UI.tab = 'decide'; }
      }
    } else if (S.last.changes.length && !S.last.refused) {
      UI.focus = null;
      if (S.pages.length) UI.page = S.pages[S.pages.length - 1].id;
    }
  }
  var toastTimer;
  function toast(last) {
    var el = $('toast');
    if (!last || (!last.refused && !last.changes.length)) return;
    el.className = 'toast on' + (last.refused ? ' bad' : '');
    el.innerHTML = last.refused ? '<b>Not now.</b><ul>' + last.refused.map(function (r) { return '<li>' + esc(r) + '</li>'; }).join('') + '</ul>'
      : last.changes.slice(-3).map(esc).join('<br>');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.className = 'toast'; }, last.refused ? 5200 : 3600);
  }
  function restart(newCfg) {
    if (newCfg) { cfg = newCfg; store('cfg', cfg); }
    S = Engine.init(cfg); UI.focus = null; UI.page = null; UI.qa = {};
    render();
  }

  // ------------------------------------------------------------------ shared: chips + briefing
  function statusChip(t) {
    var map = { fog: ['fog', ''], open: ['open', ''], briefed: ['needs you', 'you'], tentative: ['agent decided', 'tent'], locked: ['locked', 'ok'], fact: ['fact', 'ok'], moot: ['moot', 'x'] };
    var m = map[t.status] || [t.status, ''];
    if (t.status === 'briefed' && t.ready) m = ['answered', 'acc'];
    if (t.status === 'locked' && t.by === 'agent') m = ['agent decided', 'ok'];
    return '<span class="chip ' + m[1] + '">' + m[0] + '</span>';
  }
  function kindChips(t) {
    var c = ['<span class="chip">' + t.id + '</span>', '<span class="chip">' + t.kind + '</span>'];
    if (t.door) c.push('<span class="chip ' + (t.door === 'one-way' ? 'you' : '') + '">' + (t.door === 'one-way' ? 'one-way door' : 'two-way door') + '</span>');
    if (t.confidence) c.push('<span class="chip">' + t.confidence + '</span>');
    c.push(statusChip(t));
    if (t.mootPending) c.push('<span class="chip you">maybe moot</span>');
    if (t.stale) c.push('<span class="chip you">stale</span>');
    if (t.rewritten) c.push('<span class="chip acc">rewritten</span>');
    return c.join('');
  }

  function brief(id) {
    var t = S.tickets[id]; if (!t) return '';
    var tabs = [['decide', 'Decide']];
    if (t.diagram) tabs.push(['diagram', 'Diagram']);
    if (t.animation) tabs.push(['animation', 'Animation']);
    tabs.push(['ask', 'Ask'], ['research', 'Research']);
    if (!tabs.some(function (x) { return x[0] === UI.tab; })) UI.tab = 'decide';
    var body = UI.tab === 'decide' ? decide(t) : UI.tab === 'diagram' ? '<div class="dgwrap">' + DIAGRAMS.render(t.diagram) + '</div><p class="muted" style="font-size:13px">' + esc(DIAGRAMS.D[t.diagram].title) + '</p>'
      : UI.tab === 'animation' ? animation(t) : UI.tab === 'ask' ? askPane(t, 'ask') : askPane(t, 'research');
    return '<div class="brief"><div class="kicker">' + kindChips(t) + '</div><h3>' + esc(t.q) + '</h3>' +
      '<div class="tabs">' + tabs.map(function (x) { return '<button data-act="tab" data-tab="' + x[0] + '" class="' + (UI.tab === x[0] ? 'on' : '') + '">' + x[1] + '</button>'; }).join('') + '</div>' + body + '</div>';
  }

  function decide(t) {
    var waiting = S.round && S.round.open && S.round.ids.indexOf(t.id) >= 0;
    var h = '';
    if (t.kind === 'research') {
      h += '<div class="rec"><div class="k">' + (t.status === 'fact' ? 'Answered by research' : 'Research finding') + '</div><div>' + esc(t.fact) + '</div></div>';
      h += (t.sources || []).map(function (u) { return '<div class="src" style="font-size:13px"><a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(u) + '</a></div>'; }).join('');
      if (waiting && !t.ready) h += '<p><button class="primary" data-act="answer" data-id="' + t.id + '" data-choice="0">Confirm the finding</button></p>';
      if (t.status === 'open') h += '<p class="muted">Waiting for its turn on the frontier.</p>';
      return h;
    }
    if (t.status === 'locked' || t.status === 'moot') {
      h += '<div class="answered">' + (t.status === 'moot' ? esc(t.answer) : '<b>' + esc(t.answer) + '</b> · decided by ' + (t.by === 'agent' ? 'the agent (two-way door)' : 'you')) + '</div>';
    }
    var showCard = S.cfg.cards || t.status === 'tentative' || !waiting;
    if (showCard) {
      h += '<div class="rec"><div class="k">Recommended</div><div class="v">' + esc(t.options[t.rec]) + '</div></div>';
      h += '<dl class="facts"><dt>Why</dt><dd>' + esc(t.why || '') + '</dd><dt>If wrong</dt><dd>' + esc(t.ifWrong || '') + '</dd>' +
        (t.blockedBy ? '<dt>Rests on</dt><dd>' + t.blockedBy.join(', ') + '</dd>' : '') +
        (t.mootPending ? '<dt>Note</dt><dd>' + esc(t.mootPending) + '</dd>' : '') + (t.stale ? '<dt>Note</dt><dd>' + esc(t.stale) + '</dd>' : '') + '</dl>';
      if (waiting) {
        if (t.status === 'tentative' && !t.ready) h += '<p class="muted" style="font-size:13.5px">Already decided by the agent because it is cheap to reverse. Leave it, or pick another option.</p>';
        h += '<div class="opts">' + t.options.map(function (o, i) {
          var chosen = t.ready && t.choice === i;
          return '<button class="opt ' + (i === t.rec ? 'is-rec ' : '') + (chosen ? 'chosen' : '') + '" data-act="answer" data-id="' + t.id + '" data-choice="' + i + '"><span class="n">' + (i + 1) + '</span><span>' + (i === t.rec ? '<b>Accept:</b> ' : '') + esc(o) + '</span></button>';
        }).join('') + '</div>';
      } else if (t.status === 'open') h += '<p class="muted">On the map, not yet briefed. ' + (t.blockedBy ? 'Waits on ' + t.blockedBy.join(', ') + '.' : '') + '</p>';
    } else {
      // wayfinder-style grilling: one question at a time
      var qi = t.answers.filter(function (v) { return v != null; }).length;
      t.grill.forEach(function (g, i) {
        if (i > qi) return;
        var ans = t.answers[i];
        h += '<div class="grillq"><div class="q">' + (i + 1) + '. ' + esc(g.q) + '</div>' + (ans != null ? '<div class="muted">You: ' + esc(g.options[ans]) + '</div>'
          : '<div class="opts">' + g.options.map(function (o, j) { return '<button class="opt ' + (j === g.rec ? 'is-rec' : '') + '" data-act="answer" data-id="' + t.id + '" data-qi="' + i + '" data-choice="' + j + '"><span class="n">' + (j + 1) + '</span>' + esc(o) + (j === g.rec ? ' <span class="muted">(recommended)</span>' : '') + '</button>'; }).join('') + '</div>') + '</div>';
      });
      if (t.ready) h += '<div class="answered">All questions answered → <b>' + esc(t.options[t.choice]) + '</b></div>';
    }
    h += '<div class="side-actions">' + (S.cfg.dives ? '<button data-act="dive" data-id="' + t.id + '">Dive in a side session</button>' : '<button data-act="inline" data-id="' + t.id + '">Talk it through</button>') +
      '<button data-act="tab" data-tab="ask">Ask</button><button data-act="tab" data-tab="research">Research</button>' + (t.dived ? '<span class="chip acc">dive summary attached</span>' : '') + '</div>';
    return h;
  }

  function animation(t) {
    return '<div class="dgwrap" id="anim-host">' + DIAGRAMS.render(t.animation) + '</div>' +
      '<div class="player"><button data-act="anim" data-do="prev" aria-label="Previous step">◀</button><button class="primary" data-act="anim" data-do="play" id="anim-play">Play</button><button data-act="anim" data-do="next" aria-label="Next step">▶</button><span class="muted" id="anim-step"></span></div>' +
      '<div class="caption" id="anim-cap">Press Play, or step through.</div>';
  }
  function mountPlayer() {
    if (UI.player) { UI.player.destroy(); UI.player = null; }
    var host = document.querySelector('.drawer.on #anim-host');
    if (!host || !UI.focus) return;
    var t = S.tickets[UI.focus];
    UI.player = DIAGRAMS.Player(host, t.animation, function (i, n, text) {
      var c = document.querySelector('#anim-cap'); if (c) c.textContent = text;
      var st = document.querySelector('#anim-step'); if (st) st.textContent = 'step ' + (i + 1) + ' of ' + n;
    });
  }

  function askPane(t, kind) {
    var key = t.id + ':' + kind;
    var sugg = kind === 'ask' ? (t.asks || []).map(function (x) { return x.q; }) : (t.research || []).map(function (x) { return x.topic; });
    var hist = (UI.qa[key] || []).map(function (e) {
      return '<div class="qa"><div class="q">' + esc(e.q) + (e.live ? ' <span class="chip ok">live · claude -p</span>' : e.pending ? '' : ' <span class="chip">prepared</span>') + '</div>' +
        (e.pending ? '<div class="muted"><span class="spinner"></span> ' + (kind === 'research' ? 'researching… (can take a minute)' : 'thinking…') + '</div>' : '<div>' + md(e.a) + '</div>') +
        (e.sources && e.sources.length ? '<div class="src">' + e.sources.map(function (u) { return '<a href="' + esc(u) + '" target="_blank" rel="noopener">' + esc(u) + '</a>'; }).join('<br>') + '</div>' : '') + '</div>';
    }).join('');
    return '<p class="muted" style="margin-top:0;font-size:13.5px">' + (kind === 'ask' ? 'Ask anything about this decision.' : 'Send a research subagent after facts. It reports what it finds, not which option to pick.') +
      (UI.live ? ' Answers come live from <code>claude -p</code>.' : ' Offline: prepared answers only. Start <code>node server.mjs</code> for live ones.') + '</p>' +
      (sugg.length ? '<div class="sugg">' + sugg.map(function (q) { return '<button data-act="ask" data-kind="' + kind + '" data-id="' + t.id + '" data-q="' + esc(q) + '">' + esc(q) + '</button>'; }).join('') + '</div>' : '') +
      '<form data-form="' + kind + '" data-id="' + t.id + '" style="display:flex;gap:8px;margin:10px 0"><input name="q" placeholder="' + (kind === 'ask' ? 'Ask a question…' : 'What should be researched?') + '" value="' + esc(UI.draft[key] || '') + '" data-draft="' + key + '"><button class="primary">' + (kind === 'ask' ? 'Ask' : 'Research') + '</button></form>' + hist;
  }

  function ask(id, q, kind) {
    var t = S.tickets[id], key = id + ':' + kind;
    UI.qa[key] = UI.qa[key] || [];
    var entry = { q: q, pending: true };
    UI.qa[key].unshift(entry);
    UI.draft[key] = '';
    render();
    var canned = kind === 'ask' ? (t.asks || []).filter(function (x) { return x.q === q; })[0] : (t.research || []).filter(function (x) { return x.topic === q; })[0];
    if (UI.live) {
      fetch('/api/claude', { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ kind: kind, ticket: t.id + ': ' + t.q, context: 'Recommended so far: ' + (t.options ? t.options[t.rec] : t.fact || '') + '. Destination: ' + CONTENT.DESTINATION, question: q }) })
        .then(function (r) { return r.json(); })
        .then(function (r) {
          entry.pending = false; entry.live = r.ok; entry.a = r.text || '(no answer)';
          entry.sources = (entry.a.match(/https?:\/\/[^\s)\]>"']+/g) || []).slice(0, 6);
          S = Engine.dispatch(S, { type: 'NOTE', kind: kind, id: id, live: { usd: r.costUsd || 0, tokens: r.tokens || 0 } });
          render();
        })
        .catch(function () { offline(); });
    } else offline();
    function offline() {
      setTimeout(function () {
        entry.pending = false;
        if (canned) { entry.a = canned.a || canned.note; entry.sources = canned.sources || []; }
        else entry.a = 'No prepared answer for that one. Run the local server (node server.mjs) so Ask and Research go to claude -p.';
        S = Engine.dispatch(S, { type: 'NOTE', kind: kind, id: id });
        render();
      }, 450);
    }
  }

  // ------------------------------------------------------------------ view 3: pages
  function viewPages() {
    var nav = '<div class="pnav"><div class="grp">Session</div><button data-act="page" data-page="overview" class="' + (!UI.page || UI.page === 'overview' ? 'on' : '') + '">Overview</button>' +
      S.pages.map(function (pg) { return '<button data-act="page" data-page="' + pg.id + '" class="' + (UI.page === pg.id ? 'on' : '') + '">' + esc(pg.title) + '</button>'; }).join('') + '</div>';
    var pg = S.pages.filter(function (x) { return x.id === UI.page; })[0];
    return '<div class="pages">' + nav + '<div class="page"><article>' + (pg ? pageBody(pg, false) : overview()) + '</article></div></div>';
  }
  function overview() {
    if (S.phase === 'idle') return '<h1>Enterprise todo app</h1><p class="lede">An empty folder. surveyor will ask where you are going, then plan the way there in pages you can read at your own pace.</p><button class="primary" data-act="primary">Run /surveyor enterprise todo app</button>';
    var p = Engine.primary(S);
    var locked = S.order.filter(function (id) { return S.tickets[id].status === 'locked'; }).length;
    return '<h1>Enterprise todo app</h1><p class="lede">' + esc(S.charted.length ? CONTENT.DESTINATION : 'Setting the destination.') + '</p>' +
      '<div class="pcard"><div class="muted" style="font-size:13px">Now</div><div class="q">' + esc(p.waiting ? 'Waiting for you on ' + p.waiting.join(', ') : p.label) + '</div>' +
      '<div class="row">' + (p.action ? '<button class="primary" data-act="primary">' + esc(p.label) + '</button>' : '<button class="primary" data-act="page" data-page="' + (S.pages[S.pages.length - 1] || {}).id + '">Open the page</button>') + '</div></div>' +
      '<div class="pcard"><div class="muted" style="font-size:13px">So far</div><p style="margin:6px 0 0">' + locked + ' decisions locked · ' + S.buildOrder.length + ' build tickets · floors charted: ' + (S.charted.map(Engine.floorName).join(', ') || 'none') + '</p></div>';
  }
  function pageBody(pg, compact) {
    if (pg.kind === 'batch') {
      var b = S.history[pg.ref];
      var open = S.round && S.round.open && S.history.length - 1 === pg.ref;
      var need = b.ids.filter(function (id) { return open && Engine.needsAnswer(S, S.tickets[id]); }).length;
      return '<h1>' + esc(pg.title) + '</h1><p class="lede">' + (open ? (need ? need + ' need you. Agent-decided cards are already filled in; leave them to accept.' : 'All answered. Submit when ready.') : 'Closed.') + '</p>' +
        b.ids.map(function (id) { return pcard(S.tickets[id], open); }).join('') +
        (open && !need ? '<button class="primary" data-act="primary">' + esc(Engine.primary(S).label) + '</button>' : '');
    }
    if (pg.kind === 'map') {
      return '<h1>' + esc(pg.title) + '</h1><p class="lede">Decision tickets and what they wait on. Floors above the current one stay in fog.</p>' +
        Engine.FLOOR_IDS.filter(function (f) { return S.charted.indexOf(f) >= 0; }).map(function (f) {
          return '<h3>' + esc(Engine.floorName(f)) + '</h3>' + S.order.map(function (id) { return S.tickets[id]; }).filter(function (t) { return t.floor === f; }).map(function (t) {
            return '<div class="pcard" style="padding:10px 14px"><div>' + kindChips(t) + '</div><div class="q" style="font-size:15px">' + esc(t.q) + '</div><button class="link" data-act="open" data-id="' + t.id + '">Open</button></div>';
          }).join('');
        }).join('');
    }
    if (pg.kind === 'outline') return '<h1>Structure outline</h1><p class="lede">Modules and types the foundation decisions imply. Read it in a minute; it steers the build toward vertical slices.</p><pre class="code">' + CONTENT.OUTLINE.map(esc).join('\n') + '</pre>';
    if (pg.kind === 'spec') {
      var fl = pg.ref === 'all' || !pg.ref ? Engine.FLOOR_IDS : [pg.ref];
      var decs = S.order.map(function (id) { return S.tickets[id]; }).filter(function (t) { return fl.indexOf(t.floor) >= 0 && (t.status === 'locked' || t.status === 'fact'); });
      var stories = CONTENT.BUILD.filter(function (b) { return fl.indexOf(b.floor) >= 0; });
      return '<h1>' + esc(pg.title) + '</h1><p class="lede">' + esc(CONTENT.DESTINATION) + '</p><h3>Decisions</h3><ul>' + decs.map(function (t) { return '<li><b>' + t.id + '</b> ' + esc(t.answer) + '</li>'; }).join('') + '</ul>' +
        '<h3>User stories</h3><ul>' + stories.map(function (b) { return '<li>' + esc(b.title) + '</li>'; }).join('') + '</ul><h3>Test seams</h3><ul>' + stories.map(function (b) { return '<li>' + esc(b.ac) + '</li>'; }).join('') + '</ul>';
    }
    if (pg.kind === 'tickets') {
      var fl2 = pg.ref === 'all' || !pg.ref ? Engine.FLOOR_IDS : [pg.ref];
      return '<h1>' + esc(pg.title) + '</h1><p class="lede">Vertical slices an agent can pick up with <code>bd ready --label ready-for-agent</code>. Each links the decisions it rests on.</p>' +
        S.buildOrder.map(function (id) { return S.build[id]; }).filter(function (b) { return fl2.indexOf(b.floor) >= 0; }).map(function (b) {
          return '<div class="pcard ' + (b.status === 'rework' ? 'needs' : '') + '"><div><span class="chip">' + b.id + '</span> <span class="chip ' + (b.status === 'rework' ? 'you' : 'ok') + '">' + b.status + '</span></div><div class="q">' + esc(b.title) + '</div>' +
            '<div class="muted" style="font-size:14px">Done when: ' + esc(b.ac) + '</div><div class="row">' + b.restsOn.map(function (r) { return '<button class="link" data-act="open" data-id="' + r + '">' + r + '</button>'; }).join(' ') +
            (b.blockers.length ? '<span class="muted" style="font-size:13px">after ' + b.blockers.join(', ') + '</span>' : '') + (b.why ? '<span class="chip you">' + esc(b.why) + '</span>' : '') + '</div></div>';
        }).join('');
    }
    if (pg.kind === 'intake') {
      var f3 = S.findings.filter(function (x) { return x.floor === pg.ref; })[0];
      return '<h1>' + esc(pg.title) + '</h1><p class="lede">What building this floor taught, written back before the next floor is charted.</p>' +
        (f3 ? '<div class="pcard"><div class="q">Finding</div><p>' + esc(f3.text) + '</p></div>' : '') + '<h3>Glossary</h3><ul>' + S.glossary.map(function (g) { return '<li>' + esc(g) + '</li>'; }).join('') + '</ul>';
    }
    return '<h1>' + esc(pg.title) + '</h1>';
  }
  function pcard(t, open) {
    var needs = open && Engine.needsAnswer(S, t);
    var inner = '';
    if (open && (needs || t.status === 'tentative')) {
      if (t.kind === 'research') inner = '<p>' + esc(t.fact) + '</p><div class="row"><button class="primary" data-act="answer" data-id="' + t.id + '" data-choice="0">Confirm the finding</button></div>';
      else if (S.cfg.cards || t.status === 'tentative') {
        inner = '<div class="muted" style="font-size:14px">' + esc(t.why) + '</div><div class="row">' + t.options.map(function (o, i) {
          var on = (t.ready || t.status === 'tentative') && t.choice === i;
          return '<button class="' + (on ? 'primary' : '') + '" data-act="answer" data-id="' + t.id + '" data-choice="' + i + '">' + (i === t.rec ? 'Accept: ' : '') + esc(o) + '</button>';
        }).join('') + '</div>';
      } else {
        var qi = t.answers.filter(function (v) { return v != null; }).length, g = t.grill[qi];
        inner = g ? '<div style="margin-top:6px"><b>' + (qi + 1) + '/' + t.grill.length + '</b> ' + esc(g.q) + '</div><div class="row">' + g.options.map(function (o, j) { return '<button data-act="answer" data-id="' + t.id + '" data-qi="' + qi + '" data-choice="' + j + '">' + esc(o) + '</button>'; }).join('') + '</div>' : '';
      }
    } else if (t.answer) inner = '<div class="answered" style="margin:6px 0 0">' + esc(t.answer) + '</div>';
    else if (t.ready) inner = '<div class="muted">' + (t.options ? 'Answered: ' + esc(t.options[t.choice]) : 'Confirmed: ' + esc(t.fact)) + '</div>';
    return '<div class="pcard ' + (needs ? 'needs' : t.status === 'tentative' ? 'tent' : '') + '"><div>' + kindChips(t) + '</div><div class="q">' + esc(t.q) + '</div>' + inner +
      '<div class="row"><button class="link" data-act="open" data-id="' + t.id + '">' + (t.diagram ? 'Diagram, animation, ask, research' : 'Ask, research') + '</button></div></div>';
  }

  // ------------------------------------------------------------------ footer: what happens next
  function nextBar() {
    var p = Engine.primary(S);
    var what;
    if (p.waiting) what = '<b>Waiting for you:</b> ' + p.waiting.map(function (id) { return '<button class="link" data-act="open" data-id="' + id + '">' + id + '</button>'; }).join(', ');
    else if (S.phase === 'done') what = '<b>Planning finished.</b> Open the Judge to see whether it was worth it.';
    else what = '<span class="muted">Next:</span> <b>' + esc(p.label) + '</b>';
    var conceptsOn = CONTENT.CONCEPTS.filter(function (c) { return S.cfg[c.id]; }).length;
    return '<div class="what">' + what + '</div><span class="muted" style="font-size:13px">' + conceptsOn + '/' + CONTENT.CONCEPTS.length + ' concepts' + (conceptsOn === 0 ? ' · pure wayfinder' : '') + '</span>' +
      (p.action ? '<button class="primary" data-act="primary">' + esc(S.phase === 'idle' ? 'Start' : 'Continue') + '</button>' : '');
  }

  // ------------------------------------------------------------------ drawers: concepts, judge, briefing
  function openDrawer(name) {
    UI.drawer = name;
    ['brief', 'concepts', 'judge'].forEach(function (n) { $('d-' + n).classList.toggle('on', n === name); });
    $('scrim').classList.toggle('on', !!name);
    if (name === 'concepts') renderConcepts();
    if (name === 'judge') renderJudge();
    render();
  }
  var pendingCfg = null;
  function renderConcepts() {
    var c = pendingCfg || Object.assign({}, cfg);
    pendingCfg = c;
    var changed = CONTENT.CONCEPTS.some(function (x) { return !!c[x.id] !== !!cfg[x.id]; });
    $('d-concepts-body').innerHTML = '<p class="muted" style="margin-top:0">Each concept is borrowed from another tool or person. Turn them all off and the session behaves like wayfinder. Changes restart the session.</p>' +
      '<div class="row" style="display:flex;gap:8px;flex-wrap:wrap"><button data-act="preset" data-p="all">All on (surveyor)</button><button data-act="preset" data-p="none">All off (wayfinder)</button></div>' +
      CONTENT.CONCEPTS.map(function (x) {
        return '<label class="concept"><input type="checkbox" data-concept="' + x.id + '"' + (c[x.id] ? ' checked' : '') + '><div><span class="nm">' + esc(x.name) + '</span> <span class="from">from ' + esc(x.from) + '</span></div><div class="eff">' + esc(c[x.id] ? x.what : 'Off: ' + x.off) + '</div></label>';
      }).join('') +
      '<div style="display:flex;gap:8px;margin-top:14px"><button class="primary" data-act="apply"' + (changed ? '' : ' disabled') + '>Apply and restart</button><button data-act="judge">Compare in the judge</button></div>';
  }

  function renderJudge() {
    var cur = Engine.summary(S);
    var mine = Engine.autopilot(cfg), all = Engine.autopilot(Engine.DEFAULT), none = Engine.autopilot(Engine.NONE);
    function per(r, k) { return r.decided ? r[k] / r.decided : 0; }
    var rows = [
      ['Your minutes', function (r) { return r.min.toFixed(0); }],
      ['Your minutes per decision', function (r) { return per(r, 'min').toFixed(1); }],
      ['Questions you answered', function (r) { return r.asked; }],
      ['Decisions made', function (r) { return r.decided + (r.agent ? ' (' + r.agent + ' by agent)' : ''); }],
      ['Sessions', function (r) { return r.sessions; }],
      ['Answers wasted on moot or stale tickets', function (r) { return r.wasted; }],
      ['Build tickets needing rework', function (r) { return r.rework; }],
      ['Your minutes before agents can build', function (r) { return r.firstBuildMin == null ? '—' : r.firstBuildMin.toFixed(0); }],
      ['Model tokens', function (r) { return (r.tokens / 1e6).toFixed(2) + 'M'; }],
      ['Model cost (API prices)', function (r) { return '$' + r.usd.toFixed(2); }],
      ['Model cost per decision', function (r) { return '$' + per(r, 'usd').toFixed(3); }],
    ];
    var cols = [['This run so far', cur], ['Your concepts', mine], ['surveyor (all on)', all], ['wayfinder (all off)', none]];
    var nOn = CONTENT.CONCEPTS.filter(function (c) { return cfg[c.id]; }).length;
    var A = nOn ? mine : all, B = none, aName = nOn ? 'With your ' + nOn + ' concepts' : 'With all concepts on (surveyor)';
    var saveMin = per(B, 'min') ? (per(B, 'min') - per(A, 'min')) / per(B, 'min') : 0;
    var costRatio = per(B, 'usd') ? per(A, 'usd') / per(B, 'usd') : 1;
    var verdict = (nOn ? '' : 'You are running pure wayfinder. ') + aName + ', each decision costs you <b>' + per(A, 'min').toFixed(1) + ' min</b> against wayfinder\'s ' + per(B, 'min').toFixed(1) + ' (' + (saveMin >= 0 ? Math.round(saveMin * 100) + '% less' : Math.round(-saveMin * 100) + '% more') + '), at <b>' + costRatio.toFixed(2) + '×</b> the model cost per decision. Agents can start building after <b>' + (A.firstBuildMin || 0).toFixed(0) + ' min</b> of your time, against ' + (B.firstBuildMin || 0).toFixed(0) + '. ' +
      (saveMin > 0.15 ? '<b>Worth it</b> on human time.' : saveMin > 0 ? 'A small win on human time.' : 'Not worth it on human time.');
    // marginal value of each concept, removed from (or added to) your set
    var marg = CONTENT.CONCEPTS.map(function (c) {
      var alt = Object.assign({}, cfg); alt[c.id] = !cfg[c.id];
      var r = Engine.autopilot(alt);
      var dMin = per(r, 'min') - per(mine, 'min'), dUsd = per(r, 'usd') - per(mine, 'usd');
      return { c: c, on: !!cfg[c.id], dMin: cfg[c.id] ? dMin : -dMin, dUsd: cfg[c.id] ? dUsd : -dUsd, dWaste: (r.wasted + r.rework) - (mine.wasted + mine.rework) };
    });
    $('d-judge-body').innerHTML = '<p class="verdict">' + verdict + '</p>' +
      '<p class="muted" style="font-size:13px">Each column runs the whole session headlessly, accepting every recommendation, up to the end of floor 1 (with floors off, the whole map). Cost is an estimate from API list prices; live Ask and Research calls add their real cost (' + cur.live.calls + ' so far, $' + cur.live.usd.toFixed(3) + ').</p>' +
      '<div style="overflow-x:auto"><table class="jt"><thead><tr><th></th>' + cols.map(function (c) { return '<th>' + c[0] + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) { return '<tr><td>' + r[0] + '</td>' + cols.map(function (c) { return '<td>' + r[1](c[1]) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>' +
      '<h3 style="margin-top:22px">What each concept is worth</h3><p class="muted" style="font-size:13px;margin-top:0">Per decision, compared with your set without it. Saves are good.</p>' +
      '<div style="overflow-x:auto"><table class="jt"><thead><tr><th>Concept</th><th>Your min saved</th><th>Model $ saved</th><th>Waste avoided</th></tr></thead><tbody>' +
      marg.map(function (m) {
        function d(v, fmt) { var cls = v > 0.0005 ? 'good' : v < -0.0005 ? 'bad' : ''; return '<span class="delta ' + cls + '">' + (v > 0 ? '+' : '') + fmt(v) + '</span>'; }
        return '<tr><td>' + esc(m.c.name) + (m.on ? '' : ' <span class="chip">off</span>') + '</td><td>' + d(m.dMin, function (v) { return v.toFixed(2) + ' min'; }) + '</td><td>' + d(m.dUsd, function (v) { return '$' + v.toFixed(3); }) + '</td><td>' + (m.on ? m.dWaste : -m.dWaste) + '</td></tr>';
      }).join('') + '</tbody></table></div>';
  }

  // ------------------------------------------------------------------ render
  function render() {
    var v = $('v-pages');
    var keepScroll = v.scrollTop;
    v.innerHTML = viewPages();
    v.scrollTop = keepScroll;
    $('next').innerHTML = nextBar();
    if (UI.drawer === 'brief' && UI.focus) { $('d-brief-title').textContent = UI.focus; $('d-brief-body').innerHTML = brief(UI.focus); }
    if (UI.drawer === 'judge') renderJudge();
    if (UI.tab === 'animation') mountPlayer(); else if (UI.player) { UI.player.destroy(); UI.player = null; }
  }

  function openTicket(id) {
    UI.focus = id; UI.tab = 'decide';
    openDrawer('brief');
  }

  // ------------------------------------------------------------------ events
  document.addEventListener('click', function (ev) {
    if (ev.target.closest('[data-close]') || ev.target === $('scrim')) { pendingCfg = null; openDrawer(null); return; }
    var el = ev.target.closest('[data-act]'); if (!el) return;
    var A = el.getAttribute('data-act'), id = el.getAttribute('data-id');
    if (A === 'primary') { var p = Engine.primary(S); if (p.action) act(p.action); return; }
    if (A === 'answer') { var a = { type: 'ANSWER', id: id, choice: +el.getAttribute('data-choice') }; if (el.hasAttribute('data-qi')) a.qi = +el.getAttribute('data-qi'); act(a); return; }
    if (A === 'focus' || A === 'open') { openTicket(id); return; }
    if (A === 'pick') { act({ type: 'PICK', id: id }); return; }
    if (A === 'tab') { UI.tab = el.getAttribute('data-tab'); render(); return; }
    if (A === 'dive') { act({ type: 'NOTE', kind: 'dive', id: UI.focus }); return; }
    if (A === 'inline') { act({ type: 'NOTE', kind: 'inline', id: UI.focus }); return; }
    if (A === 'ask') { ask(id, el.getAttribute('data-q'), el.getAttribute('data-kind')); return; }
    if (A === 'anim' && UI.player) { var d = el.getAttribute('data-do'); if (d === 'play') { if (UI.player.playing()) { UI.player.stop(); el.textContent = 'Play'; } else { UI.player.play(); el.textContent = 'Pause'; } } else UI.player[d](); return; }
    if (A === 'page') { UI.page = el.getAttribute('data-page'); UI.focus = null; render(); return; }
    if (A === 'preset') { var src = el.getAttribute('data-p') === 'all' ? Engine.DEFAULT : Engine.NONE; pendingCfg = Object.assign({}, src); renderConcepts(); return; }
    if (A === 'apply') { var nc = pendingCfg; pendingCfg = null; openDrawer(null); restart(nc); toast({ changes: ['Session restarted with ' + CONTENT.CONCEPTS.filter(function (c) { return nc[c.id]; }).length + ' concepts.'] }); return; }
    if (A === 'judge') { openDrawer('judge'); return; }
  });
  document.addEventListener('change', function (ev) {
    var c = ev.target.getAttribute && ev.target.getAttribute('data-concept');
    if (c) { pendingCfg[c] = ev.target.checked; renderConcepts(); }
  });
  document.addEventListener('input', function (ev) { var k = ev.target.getAttribute && ev.target.getAttribute('data-draft'); if (k) UI.draft[k] = ev.target.value; });
  document.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var f = ev.target, kind = f.getAttribute('data-form');
    var q = f.querySelector('input').value.trim(); if (!q) return;
    ask(f.getAttribute('data-id'), q, kind);
  });
  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape' && UI.drawer) { pendingCfg = null; openDrawer(null); return; }
  });
  $('btn-concepts').onclick = function () { pendingCfg = null; openDrawer('concepts'); };
  $('btn-judge').onclick = function () { openDrawer('judge'); };
  $('btn-restart').onclick = function () { restart(); };

  fetch('/api/health').then(function (r) { return r.json(); }).then(function (j) {
    UI.live = !!j.live;
    $('live').innerHTML = '<span class="livedot' + (UI.live ? ' on' : '') + '"></span>' + (UI.live ? 'live Ask/Research' : 'offline');
    render();
  }).catch(function () {});

  render();
})();
