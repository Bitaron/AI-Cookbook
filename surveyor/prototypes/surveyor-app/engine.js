// PROTOTYPE — throwaway. The planning session as a pure state machine (no DOM).
// Engine.init(cfg) -> state; Engine.dispatch(state, action) -> state; Engine.autopilot(cfg) -> metrics.
var Engine = (function (C) {
  'use strict';

  // ---------- cost model (used only by the judge, never in the flow) ----------
  var PRICES = { opus: { label: 'Opus 5.5', in: 4, out: 20, read: 0.2 }, sonnet: { label: 'Sonnet 5.5', in: 2, out: 10, read: 0.1 }, haiku: { label: 'Haiku 5.5', in: 0.1, out: 0.5, read: 0.01 } };
  var WRITE = 1.25, SYS = 18000, SKILL = 6000;
  var P = {
    start:     { m: 'opus',   start: SYS + SKILL + 1500, turns: 2,  toolIn: 1000, out: 500,  fin: 500 },
    chart:     { m: 'opus',   start: SYS + SKILL + 2000, turns: 4,  toolIn: 2000, out: 1500, fin: 2500 },
    research:  { m: 'haiku',  start: SYS + 2500,         turns: 6,  toolIn: 6000, out: 200,  fin: 700 },
    brief:     { m: 'sonnet', start: SYS + 3700,         turns: 4,  toolIn: 3000, out: 300,  fin: 450 },
    prototype: { m: 'sonnet', start: SYS + 4000,         turns: 16, toolIn: 2000, out: 1200, fin: 500 },
    merge:     { m: 'opus',   start: 30000,              turns: 1,  toolIn: 0,    out: 1200, fin: 1200 },
    grill:     { m: 'opus',   start: 30000,              turns: 1,  toolIn: 0,    out: 700,  fin: 700 },
    ticket:    { m: 'opus',   start: SYS + 5000,         turns: 6,  toolIn: 2500, out: 500,  fin: 600 },
    spec:      { m: 'opus',   start: 40000,              turns: 2,  toolIn: 500,  out: 1500, fin: 3000 },
    tospec:    { m: 'opus',   start: SYS + 4000,         turns: 8,  toolIn: 2000, out: 900,  fin: 3000 },
    tickets:   { m: 'opus',   start: 42000,              turns: 2,  toolIn: 500,  out: 2000, fin: 4000 },
    totickets: { m: 'opus',   start: SYS + 4000,         turns: 10, toolIn: 2000, out: 900,  fin: 4000 },
    intake:    { m: 'sonnet', start: SYS + 4000,         turns: 8,  toolIn: 5000, out: 300,  fin: 800 },
    outline:   { m: 'opus',   start: 40000,              turns: 2,  toolIn: 500,  out: 1500, fin: 1500 },
    dive:      { m: 'opus',   start: SYS + SKILL + 4000, turns: 8,  toolIn: 2500, out: 900,  fin: 400 },
    inline:    { m: 'opus',   start: 45000,              turns: 3,  toolIn: 600,  out: 900,  fin: 900 },
    ask:       { m: 'sonnet', start: SYS + 3000,         turns: 2,  toolIn: 1500, out: 300,  fin: 400 },
    rewrite:   { m: 'opus',   start: 35000,              turns: 1,  toolIn: 0,    out: 500,  fin: 500 },
  };
  function run(p, extra) {
    var t = { read: 0, write: 0, out: 0 }, ctx = p.start + (extra || 0), prev = 0;
    for (var i = 0; i < p.turns; i++) {
      var shared = i === 0 ? Math.min(SYS, ctx) : prev;
      t.read += shared; t.write += ctx - shared;
      var o = i === p.turns - 1 ? p.fin : p.out; t.out += o;
      prev = ctx; ctx += o + (i < p.turns - 1 ? p.toolIn : 0);
    }
    var pr = PRICES[p.m];
    t.usd = (t.write * pr.in * WRITE + t.read * pr.read + t.out * pr.out) / 1e6;
    t.tokens = t.read + t.write + t.out;
    return t;
  }

  // ---------- human minutes ----------
  var H = { page: 1, card: 0.8, accept: 0.2, correct: 1.5, skim: 0.15, grillQ: 2.5, findings: 3, session: 1.5,
    outline: 4, spec: 2, specQuiz: 5, ticketsReview: 3, toTickets: 6, ask: 1, research: 2, dive: 5, inline: 6, intake: 2, size: 0.5 };

  var DEFAULT = {}; C.CONCEPTS.forEach(function (c) { DEFAULT[c.id] = true; });
  var NONE = {}; C.CONCEPTS.forEach(function (c) { NONE[c.id] = false; });
  var FLOOR_IDS = C.FLOORS.map(function (f) { return f.id; }).filter(function (id) { return id !== 'dest'; });
  var TBY = {}; C.TICKETS.forEach(function (t) { TBY[t.id] = t; });

  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  function floorName(id) { return C.FLOORS.filter(function (f) { return f.id === id; })[0].name; }

  function init(cfg) {
    var s = {
      cfg: Object.assign({}, DEFAULT, cfg || {}), phase: 'idle', cmd: '', cur: null, charted: [],
      tickets: {}, order: [], round: null, roundN: 0, fog: {}, pipe: null, build: {}, buildOrder: [],
      findings: [], glossary: [], log: [], pages: [],
      m: { min: 0, asked: 0, sessions: 0, side: 0, you: 0, agent: 0, corrected: 0, wasted: 0, rework: 0, rewritten: 0,
           tokens: 0, usd: 0, events: [], live: { usd: 0, tokens: 0, calls: 0 }, firstBuildMin: null },
      last: { label: '', changes: [], refused: null }, focus: null,
    };
    C.TICKETS.forEach(function (t) { s.tickets[t.id] = Object.assign(clone(t), { status: 'fog', answers: [] }); });
    FLOOR_IDS.forEach(function (f) { s.fog[f] = []; });
    return s;
  }

  // ---------- helpers ----------
  function say(s, who, text, ref) { s.log.push({ who: who, text: text, ref: ref || null }); }
  function cost(s, label, key, extra) { var t = run(P[key], extra); s.m.tokens += t.tokens; s.m.usd += t.usd; s.m.events.push({ label: label, model: P[key].m, tokens: t.tokens, usd: t.usd }); }
  function mins(s, n) { s.m.min += n; }
  function resolved(t) { return t && (t.status === 'locked' || t.status === 'fact' || t.status === 'moot'); }
  function inScope(s, t) { return t.floor !== 'dest' && (s.cfg.floors ? t.floor === s.cur : true) && t.status !== 'fog'; }
  function scope(s) { return s.order.map(function (id) { return s.tickets[id]; }).filter(function (t) { return inScope(s, t); }); }
  function frontier(s) {
    return scope(s).filter(function (t) {
      return t.status === 'open' && (t.blockedBy || []).every(function (b) { return resolved(s.tickets[b]); });
    });
  }
  function undecided(s) { return scope(s).filter(function (t) { return !resolved(t); }); }
  function autoTentative(s, t) { return s.cfg.tentative && t.door === 'two-way' && (t.confidence === 'Confident' || t.confidence === 'Likely'); }
  function needsAnswer(s, t) {
    if (t.status === 'tentative' && !t.ready) return false;
    return !t.ready;
  }
  function addPage(s, kind, title, ref) { s.pages.push({ id: 'p' + s.pages.length, kind: kind, title: title, ref: ref }); }

  function mootCheck(s, t) {
    if (!t.mootIf) return null;
    var by = s.tickets[t.mootIf.id];
    return by && by.status === 'locked' && by.choice === t.mootIf.choice ? t.mootIf : null;
  }
  function staleCheck(s, t) {
    if (!t.staleIf || t.rewritten) return null;
    var by = s.tickets[t.staleIf.id];
    return by && by.status === 'locked' && by.choice === t.staleIf.choice ? t.staleIf : null;
  }

  // After anything locks: what it made moot or stale.
  function ripple(s, ch) {
    s.order.forEach(function (id) {
      var t = s.tickets[id];
      if (t.status !== 'open') return;
      var m = mootCheck(s, t);
      if (m) {
        if (s.cfg.reconcile) { t.status = 'moot'; t.answer = 'moot: ' + m.why; ch.push(t.id + ' closed as moot: ' + m.why); say(s, 'surveyor', 'Reconcile: ' + t.id + ' is moot. ' + m.why, t.id); }
        else if (!t.mootPending) { t.mootPending = m.why; }
      }
      var st = staleCheck(s, t);
      if (st) {
        if (s.cfg.reconcile) { t.q = st.rewrite; t.rewritten = true; s.m.rewritten++; cost(s, 'Rewrite ' + t.id, 'rewrite'); ch.push(t.id + ' rewritten: ' + st.why); say(s, 'surveyor', 'Reconcile: rewrote ' + t.id + '. ' + st.why, t.id); }
        else if (!t.stale) { t.stale = st.why; }
      }
    });
  }

  function chartFloor(s, fid, ch) {
    s.charted.push(fid);
    C.TICKETS.forEach(function (d) {
      if (d.floor !== fid) return;
      var t = s.tickets[d.id];
      t.status = 'open'; s.order.push(t.id);
      var st = staleCheck(s, t);
      if (st) { t.q = st.rewrite; t.rewritten = true; } // charted late, with what is known now
    });
    var n = C.TICKETS.filter(function (d) { return d.floor === fid; }).length;
    ch.push(floorName(fid) + ': ' + n + ' decision tickets charted.');
  }

  function startPipe(s, ch) {
    var steps = [];
    var fid = s.cfg.floors ? s.cur : 'all';
    if (s.cfg.outline && (fid === 'f0' || fid === 'all') && !s.outlineDone) steps.push('outline');
    if (s.cfg.foldin) { steps.push('spec', 'tickets'); } else { steps.push('tospec', 'totickets'); }
    steps.push('build');
    if (s.cfg.floors) {
      if (s.cfg.intake) steps.push('intake');
      steps.push(FLOOR_IDS.indexOf(s.cur) < FLOOR_IDS.length - 1 ? 'next' : 'done');
    } else steps.push('done');
    s.pipe = { steps: steps, i: 0, floor: fid };
    s.phase = 'pipe';
    ch.push(fid === 'all' ? 'The map is clear.' : floorName(fid) + ' is clear: no open decisions.');
    say(s, 'surveyor', fid === 'all' ? 'Map clear. Every decision is made.' : floorName(fid) + ': frontier empty.');
  }

  function afterRound(s, ch) {
    if (s.round && s.round.kind === 'destination') {
      s.phase = s.cfg.size ? 'size' : 'chart';
      say(s, 'surveyor', 'Destination written: ' + C.DESTINATION);
      return;
    }
    if (undecided(s).length === 0) startPipe(s, ch); else s.phase = 'frontier';
  }

  function pipeLabel(step, s) {
    return { outline: 'Review the structure outline', spec: 'Write the floor spec', tickets: 'Slice build tickets',
      tospec: 'Run /to-spec (new session)', totickets: 'Run /to-tickets (new session)', build: 'Agents build the tickets',
      intake: 'Intake: what the build taught', next: 'Chart the next floor', done: 'Finish' }[step];
  }

  function makeBuildTickets(s, ch) {
    var fids = s.cfg.floors ? [s.cur] : FLOOR_IDS;
    var made = 0;
    C.BUILD.forEach(function (b) {
      if (fids.indexOf(b.floor) < 0 || s.build[b.id]) return;
      var t = clone(b);
      var reworkBy = t.restsOn.filter(function (r) { return s.tickets[r] && s.tickets[r].staleAnswered; });
      t.status = reworkBy.length ? 'rework' : 'ready-for-agent';
      if (reworkBy.length) { t.why = 'rests on ' + reworkBy.join(', ') + ', answered while stale'; s.m.rework++; }
      s.build[t.id] = t; s.buildOrder.push(t.id); made++;
    });
    if (s.m.firstBuildMin == null) s.m.firstBuildMin = s.m.min;
    ch.push(made + ' build tickets are ready for agents.');
  }

  // ---------- the reducer ----------
  function dispatch(state, a) {
    var s = clone(state), ch = [];
    var label = a.label || a.type;
    function done() { s.last = { label: label, changes: ch, refused: null }; return s; }
    function no(why) { var n = clone(state); n.last = { label: label, changes: [], refused: [].concat(why) }; return n; }

    switch (a.type) {
      case 'START': {
        if (s.phase !== 'idle') return no('Already started.');
        s.cmd = a.cmd || '/surveyor enterprise todo app';
        say(s, 'you', s.cmd);
        say(s, 'surveyor', 'Empty folder: nothing to read, so facts will come from research. First, the destination.');
        s.m.sessions = 1; cost(s, 'Session 1: start', 'start');
        s.cur = 'dest';
        var ids = ['dst1', 'dst2', 'dst3'];
        ids.forEach(function (id) { var t = s.tickets[id]; t.status = 'open'; s.order.push(id); });
        openBatch(s, ids, 'destination');
        s.phase = 'round';
        ch.push('Started in an empty folder. Destination questions are up.');
        return done();
      }

      case 'BRIEF': {
        if (!s.cfg.rounds) return no('Rounds are off: pick one ticket from the frontier per session.');
        if (s.phase !== 'frontier') return no('Nothing to brief right now.');
        autoResearch(s, ch);
        var f = frontier(s);
        if (!f.length) { afterRound(s, ch); return done(); }
        var ids2 = f.slice(0, 5).map(function (t) { return t.id; });
        openBatch(s, ids2, 'round');
        s.phase = 'round';
        cost(s, 'Round ' + s.round.n + ': merge', 'merge');
        mins(s, H.page);
        addPage(s, 'batch', 'Round ' + s.round.n, s.history.length - 1);
        var need = ids2.filter(function (id) { return needsAnswer(s, s.tickets[id]); }).length;
        say(s, 'surveyor', 'Round ' + s.round.n + ': ' + ids2.length + ' decisions, ' + need + ' need you.');
        ch.push('Round ' + s.round.n + ': ' + ids2.length + ' decisions on one page; ' + need + ' need you.');
        return done();
      }

      case 'PICK': {
        if (s.cfg.rounds) return no('Rounds are on: the frontier is briefed together.');
        if (s.phase !== 'frontier') return no('Finish the current session first.');
        var t = s.tickets[a.id];
        if (!t || !frontier(s).some(function (x) { return x.id === a.id; })) return no(a.id + ' is not on the frontier: it is ' + (t ? t.status : 'unknown') + (t && t.blockedBy ? ', waiting on ' + t.blockedBy.join(', ') : '') + '.');
        s.m.sessions++; mins(s, H.session); cost(s, 'Session ' + s.m.sessions + ': ' + t.id, 'ticket', 300 * s.order.length);
        say(s, 'you', '/surveyor ' + t.id + '   (new session)');
        if (t.kind === 'research' && s.cfg.research) {
          resolveResearch(s, t, ch);
          if (undecided(s).length === 0) startPipe(s, ch);
          return done();
        }
        openBatch(s, [t.id], 'session');
        s.phase = 'round';
        ch.push('Session ' + s.m.sessions + ' on ' + t.id + '.');
        return done();
      }

      case 'ANSWER': {
        if (!s.round || !s.round.open || s.round.ids.indexOf(a.id) < 0) return no(a.id + ' is not waiting for an answer.');
        var x = s.tickets[a.id];
        if (x.kind === 'research') { x.ready = true; mins(s, H.findings); ch.push('You confirmed the findings for ' + x.id + '.'); return done(); }
        var wasTent = x.status === 'tentative';
        if (s.cfg.cards || wasTent) {
          x.choice = a.choice; x.ready = true; x.answers = [];
          var corr = a.choice !== x.rec;
          mins(s, (wasTent ? H.skim : H.card) + (corr ? H.correct : H.accept)); s.m.asked++;
          if (x.mootPending) s.m.wasted++;
          ch.push(x.id + ': ' + (corr ? 'corrected to' : 'accepted') + ' "' + x.options[a.choice] + '".');
          say(s, 'you', x.id + ' → ' + x.options[a.choice], x.id);
        } else {
          var qi = a.qi || 0;
          x.answers[qi] = a.choice; mins(s, H.grillQ); s.m.asked++;
          cost(s, x.id + ': grill question', 'grill');
          var g = x.grill[qi];
          say(s, 'you', g.q + ' → ' + g.options[a.choice], x.id);
          if (x.answers.filter(function (v) { return v != null; }).length >= x.grill.length) {
            var pick = x.answers[0];
            x.choice = Math.min(pick, x.options.length - 1); x.ready = true;
            if (x.mootPending) s.m.wasted++;
            ch.push(x.id + ': all questions answered → "' + x.options[x.choice] + '".');
          } else ch.push(x.id + ': ' + (x.answers.filter(function (v) { return v != null; }).length) + ' of ' + x.grill.length + ' questions answered.');
        }
        return done();
      }

      case 'SUBMIT': {
        if (!s.round || !s.round.open) return no('Nothing to submit.');
        var missing = s.round.ids.filter(function (id) { return needsAnswer(s, s.tickets[id]); });
        if (missing.length) return no(missing.map(function (id) { return id + ' still needs your answer.'; }));
        s.round.ids.forEach(function (id) {
          var t = s.tickets[id];
          if (t.kind === 'research') { t.status = 'fact'; t.answer = t.fact; s.m.you++; return; }
          var m = s.cfg.reconcile && mootCheckIn(s, t);
          if (m) { t.status = 'moot'; t.answer = 'moot: ' + m.why; ch.push(t.id + ' closed as moot: ' + m.why); return; }
          if (t.stale) { t.staleAnswered = true; s.m.wasted++; ch.push(t.id + ' was answered as written before ' + t.staleIf.id + ' was decided: it will need rework.'); }
          var agent = t.status === 'tentative' && !t.ready;
          if (agent) { s.m.agent++; mins(s, H.skim); } else { s.m.you++; }
          if (t.choice !== t.rec && !agent) s.m.corrected++;
          t.status = 'locked'; t.by = agent ? 'agent' : 'you'; t.answer = t.options[t.choice];
          (t.reveals || []).forEach(function (r) {
            if (s.cfg.floors && s.fog[r.floor]) { s.fog[r.floor].push(r.fog); ch.push('New fog on ' + floorName(r.floor) + ': ' + r.fog); }
          });
        });
        ripple(s, ch);
        var locked = s.round.ids.filter(function (id) { return s.tickets[id].status === 'locked'; }).length;
        ch.push(locked + ' decision' + (locked === 1 ? '' : 's') + ' locked.');
        say(s, 'surveyor', 'Locked: ' + s.round.ids.filter(function (id) { return s.tickets[id].status === 'locked' || s.tickets[id].status === 'fact'; }).join(', ') + '.');
        if (s.round.kind !== 'session') cost(s, 'Reconcile', 'merge');
        s.round.open = false;
        afterRound(s, ch);
        return done();
      }

      case 'SIZE': {
        if (s.phase !== 'size') return no('Sizing happens once, after the destination.');
        mins(s, H.size);
        say(s, 'surveyor', 'Size: large. Many one-way doors, more than one session → floors.');
        ch.push('Sized as large: it gets floors.');
        s.phase = 'chart';
        return done();
      }

      case 'CHART': {
        if (s.phase !== 'chart') return no('Nothing to chart now.');
        if (s.cfg.floors) {
          var next = FLOOR_IDS.filter(function (f) { return s.charted.indexOf(f) < 0; })[0];
          if (s.cur !== 'dest' && s.cur && s.charted.length) { s.m.sessions++; cost(s, 'New session for ' + floorName(next), 'start'); ch.push('A new session for the new floor.'); }
          s.cur = next; chartFloor(s, next, ch);
        } else {
          s.cur = 'all';
          FLOOR_IDS.forEach(function (f) { chartFloor(s, f, ch); });
          ch.push('Every floor is charted up front, as in wayfinder.');
        }
        cost(s, 'Chart', 'chart', 400 * s.order.length);
        mins(s, 1);
        say(s, 'surveyor', s.cfg.floors ? 'Charted ' + floorName(s.cur) + '. Floors above stay in fog.' : 'Charted the whole map: ' + scope(s).length + ' tickets.');
        s.phase = 'frontier';
        addPage(s, 'map', s.cfg.floors ? 'Map: ' + floorName(s.cur) : 'Map', null);
        return done();
      }

      case 'PIPE': {
        if (s.phase !== 'pipe') return no('Not at the end of a floor yet.');
        var step = s.pipe.steps[s.pipe.i];
        var nDec = scope(s).filter(resolved).length;
        if (step === 'outline') { cost(s, 'Structure outline', 'outline'); mins(s, H.outline); s.outlineDone = true; addPage(s, 'outline', 'Structure outline', null); ch.push('You reviewed the structure outline.'); say(s, 'surveyor', 'Structure outline approved.'); }
        if (step === 'spec') { cost(s, 'Spec', 'spec'); mins(s, H.spec); addPage(s, 'spec', 'Spec: ' + (s.cfg.floors ? floorName(s.cur) : 'all floors'), s.cur); ch.push('Spec written from ' + nDec + ' decisions.'); say(s, 'surveyor', 'Spec written into the floor epic.'); }
        if (step === 'tickets') { cost(s, 'Build tickets', 'tickets'); mins(s, H.ticketsReview); makeBuildTickets(s, ch); addPage(s, 'tickets', 'Build tickets: ' + (s.cfg.floors ? floorName(s.cur) : 'all floors'), s.cur); say(s, 'surveyor', 'Build tickets published to beads (ready-for-agent).'); }
        if (step === 'tospec') { s.m.sessions++; cost(s, '/to-spec session', 'tospec', 400 * nDec); mins(s, H.session + H.specQuiz); addPage(s, 'spec', 'Spec (/to-spec)', s.cur); say(s, 'you', '/to-spec   (new session)'); ch.push('/to-spec ran in its own session and re-read the map.'); }
        if (step === 'totickets') { s.m.sessions++; cost(s, '/to-tickets session', 'totickets', 3000); mins(s, H.session + H.toTickets); makeBuildTickets(s, ch); addPage(s, 'tickets', 'Build tickets (/to-tickets)', s.cur); say(s, 'you', '/to-tickets   (new session)'); }
        if (step === 'build') {
          var built = 0;
          s.buildOrder.forEach(function (id) { var b = s.build[id]; if (b.status === 'ready-for-agent') { b.status = 'built'; built++; } });
          ch.push('Agents built ' + built + ' tickets (outside surveyor).'); say(s, 'system', 'Agents built ' + built + ' tickets.');
        }
        if (step === 'intake') {
          cost(s, 'Intake', 'intake'); mins(s, H.intake);
          var it = C.INTAKE[s.cur];
          if (it) { s.findings.push({ floor: s.cur, text: it.finding }); s.glossary = s.glossary.concat(it.glossary); ch.push('Learned: ' + it.finding); say(s, 'surveyor', 'Intake: ' + it.finding); }
          addPage(s, 'intake', 'Intake: ' + floorName(s.cur), s.cur);
        }
        if (step === 'next') { s.phase = 'chart'; s.pipe = null; ch.push('Ready to chart the next floor.'); return done(); }
        if (step === 'done') { s.phase = 'done'; s.pipe = null; ch.push('Planning finished.'); say(s, 'surveyor', 'Done.'); return done(); }
        s.pipe.i++;
        return done();
      }

      case 'NOTE': { // ask / research / dive / inline / view, recorded for the judge
        var t3 = a.id ? s.tickets[a.id] : null;
        if (a.kind === 'ask') { mins(s, H.ask); if (!a.live) cost(s, 'Ask about ' + (a.id || 'project'), 'ask'); }
        if (a.kind === 'research') { mins(s, H.research); if (!a.live) cost(s, 'Research for ' + (a.id || 'project'), 'research'); }
        if (a.kind === 'dive') {
          if (!s.cfg.dives) return no('Dives are off: dig in inline instead.');
          s.m.side++; mins(s, H.dive); cost(s, 'Dive on ' + a.id, 'dive'); ch.push('Dive on ' + a.id + ' in a side session; only its summary came back.');
          if (t3) t3.dived = true;
        }
        if (a.kind === 'inline') { mins(s, H.inline); cost(s, 'Talk ' + a.id + ' through inline', 'inline'); ch.push('Talked ' + a.id + ' through in the main session; the main context grew.'); }
        if (a.live) { s.m.live.usd += a.live.usd || 0; s.m.live.tokens += a.live.tokens || 0; s.m.live.calls++; }
        return done();
      }

      default: return no('Unknown action ' + a.type);
    }
  }

  function mootCheckIn(s, t) {
    if (!t.mootIf) return null;
    var by = s.tickets[t.mootIf.id];
    var choice = by && (by.status === 'locked' ? by.choice : (s.round.ids.indexOf(by.id) >= 0 ? by.choice : null));
    return choice === t.mootIf.choice ? t.mootIf : null;
  }

  function resolveResearch(s, t, ch) {
    cost(s, 'Research ' + t.id, 'research');
    t.status = 'fact'; t.answer = t.fact;
    mins(s, 0.2);
    ch.push(t.id + ' answered by a research subagent: ' + t.fact);
    say(s, 'subagent', 'research ' + t.id + ': ' + t.fact, t.id);
  }
  function autoResearch(s, ch) {
    if (!s.cfg.research) return;
    var again = true;
    while (again) {
      again = false;
      frontier(s).forEach(function (t) { if (t.kind === 'research') { resolveResearch(s, t, ch); again = true; } });
    }
  }

  function openBatch(s, ids, kind) {
    s.roundN += kind === 'round' ? 1 : 0;
    s.round = { n: s.roundN, ids: ids, open: true, kind: kind };
    s.history = s.history || [];
    s.history.push({ n: s.roundN, ids: ids.slice(), kind: kind });
    if (kind === 'session') addPage(s, 'batch', 'Session: ' + ids[0], s.history.length - 1);
    if (kind === 'destination') addPage(s, 'batch', 'Destination questions', s.history.length - 1);
    ids.forEach(function (id) {
      var t = s.tickets[id];
      if (t.kind === 'prototype') { cost(s, 'Prototype for ' + t.id, 'prototype'); t.prototyped = true; }
      if (t.kind !== 'research' && s.cfg.cards) cost(s, 'Brief ' + t.id, 'brief');
      if (t.kind !== 'research' && autoTentative(s, t)) { t.status = 'tentative'; t.choice = t.rec; t.ready = false; }
      else { t.status = 'briefed'; t.ready = false; }
    });
  }

  // What the session is waiting for, in plain words, and the single most obvious action.
  function primary(s) {
    if (s.phase === 'idle') return { label: 'Run /surveyor enterprise todo app', action: { type: 'START' } };
    if (s.phase === 'round') {
      var miss = s.round.ids.filter(function (id) { return needsAnswer(s, s.tickets[id]); });
      if (miss.length) return { label: miss.length + ' to answer', action: null, waiting: miss };
      return { label: s.round.kind === 'session' ? 'Close this ticket' : s.round.kind === 'destination' ? 'Confirm the destination' : 'Submit round ' + s.round.n, action: { type: 'SUBMIT' } };
    }
    if (s.phase === 'size') return { label: 'Accept size: large, with floors', action: { type: 'SIZE' } };
    if (s.phase === 'chart') return { label: s.cfg.floors ? 'Chart the next floor' : 'Chart the whole map', action: { type: 'CHART' } };
    if (s.phase === 'frontier') {
      if (s.cfg.rounds) return { label: 'Brief the frontier', action: { type: 'BRIEF' } };
      var f = frontier(s);
      return f.length ? { label: 'Start a session on ' + f[0].id, action: { type: 'PICK', id: f[0].id }, choose: f.map(function (t) { return t.id; }) } : { label: 'Nothing on the frontier', action: null };
    }
    if (s.phase === 'pipe') return { label: pipeLabel(s.pipe.steps[s.pipe.i], s), action: { type: 'PIPE' } };
    return { label: 'Finished', action: null };
  }

  // Drive a whole session, accepting every recommendation. Used by the judge.
  function autopilot(cfg, stopAfter) {
    var s = init(cfg), guard = 0;
    stopAfter = stopAfter || 'f1';
    while (guard++ < 800) {
      if (s.phase === 'done') break;
      if (s.phase === 'pipe' && s.pipe.steps[s.pipe.i] === 'next' && s.cur === stopAfter) break;
      if (s.phase === 'round') {
        var progressed = false;
        s.round.ids.forEach(function (id) {
          var t = s.tickets[id];
          if (!needsAnswer(s, t)) return;
          progressed = true;
          if (t.kind === 'research' || s.cfg.cards) s = dispatch(s, { type: 'ANSWER', id: id, choice: t.rec || 0 });
          else t.grill.forEach(function (g, qi) { s = dispatch(s, { type: 'ANSWER', id: id, qi: qi, choice: g.rec }); });
        });
        if (!progressed) s = dispatch(s, { type: 'SUBMIT' });
        continue;
      }
      var p = primary(s);
      if (!p.action) break;
      s = dispatch(s, p.action);
    }
    return summary(s);
  }

  function summary(s) {
    var decided = s.m.you + s.m.agent;
    return { min: s.m.min, asked: s.m.asked, sessions: s.m.sessions + s.m.side, you: s.m.you, agent: s.m.agent, decided: decided,
      wasted: s.m.wasted, rework: s.m.rework, rewritten: s.m.rewritten, tokens: s.m.tokens, usd: s.m.usd + s.m.live.usd,
      firstBuildMin: s.m.firstBuildMin, ready: s.buildOrder.length, live: s.m.live,
      charted: s.order.filter(function (id) { return s.tickets[id].floor !== 'dest'; }).length };
  }

  return { init: init, dispatch: dispatch, primary: primary, frontier: frontier, scope: scope, undecided: undecided, needsAnswer: needsAnswer,
    autopilot: autopilot, summary: summary, DEFAULT: DEFAULT, NONE: NONE, PRICES: PRICES, P: P, H: H, run: run, FLOOR_IDS: FLOOR_IDS, floorName: floorName };
})(typeof CONTENT !== 'undefined' ? CONTENT : require('./content.js'));
if (typeof module !== 'undefined') module.exports = Engine;
