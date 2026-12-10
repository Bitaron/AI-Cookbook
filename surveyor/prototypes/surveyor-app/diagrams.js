// PROTOTYPE — throwaway. Diagrams as data (named boxes + arrows) and step-by-step animations over them.
var DIAGRAMS = (function () {
  function n(id, x, y, label, sub, tone, w, h) { return { id: id, x: x, y: y, w: w || 150, h: h || 54, label: label, sub: sub || '', tone: tone || '' }; }
  function e(from, to, label) { return { id: from + '>' + to, from: from, to: to, label: label || '' }; }

  var D = {
    context: {
      title: 'Who uses it, and what it talks to', w: 760, h: 330,
      nodes: [n('member', 20, 40, 'Team member', 'plans and does tasks'), n('admin', 20, 230, 'Company admin', 'members, roles, audit'),
        n('app', 300, 135, 'Todo app', 'multi-tenant SaaS', 'main', 170, 64), n('idp', 590, 30, 'Company IdP', 'Okta, Entra ID'),
        n('db', 590, 140, 'Postgres', 'every tenant\'s data'), n('mail', 590, 250, 'Email', 'invites, notices')],
      edges: [e('member', 'app', 'uses'), e('admin', 'app', 'manages'), e('app', 'idp', 'SSO'), e('app', 'db', 'reads/writes'), e('app', 'mail', 'sends')],
      frames: [
        { on: ['member', 'app'], move: ['member', 'app'], text: 'A team member opens the app to plan the week.' },
        { on: ['app', 'idp'], move: ['app', 'idp'], text: 'They sign in through their company\'s identity provider, not a password we store.' },
        { on: ['app', 'db'], move: ['app', 'db'], text: 'Their tasks live in Postgres next to every other company\'s, kept apart by tenant.' },
        { on: ['admin', 'app'], move: ['admin', 'app'], text: 'An admin manages members and roles, and reads the audit log.' },
        { on: ['app', 'mail'], move: ['app', 'mail'], text: 'Invites and notices go out by email.' },
      ] },
    tenancy: {
      title: 'Three ways to keep tenants apart (recommended: left)', w: 780, h: 360,
      nodes: [n('req', 20, 20, 'Request from Acme', 'user of tenant acme', '', 170), n('api', 20, 140, 'API', 'SET app.tenant_id = acme', 'main', 170),
        n('rls', 20, 260, 'tasks table + RLS', 'policy: tenant_id = app.tenant_id', 'good', 170),
        n('s1', 300, 150, 'schema acme', 'tasks, projects', '', 140), n('s2', 300, 250, 'schema globex', 'tasks, projects', '', 140),
        n('d1', 560, 150, 'db acme', 'its own Postgres', '', 140), n('d2', 560, 250, 'db globex', 'its own Postgres', '', 140),
        n('lbl2', 300, 40, 'Schema per tenant', 'migrate N schemas', 'muted', 140), n('lbl3', 560, 40, 'Database per tenant', 'N connections, N backups', 'muted', 140)],
      edges: [e('req', 'api', 'HTTPS'), e('api', 'rls', 'SELECT * FROM tasks')],
      frames: [
        { on: ['req'], text: 'A user from Acme asks for their tasks.' },
        { on: ['req', 'api'], move: ['req', 'api'], text: 'The API looks up the user\'s tenant and sets it once for the request.' },
        { on: ['api', 'rls'], move: ['api', 'rls'], text: 'The query forgets its WHERE clause. Row-level security adds it: only Acme rows come back.' },
        { on: ['rls'], text: 'One schema to migrate, one pool of connections, thousands of tenants.' },
        { on: ['lbl2', 's1', 's2'], text: 'Schema per tenant: stronger walls, but every migration runs once per tenant.' },
        { on: ['lbl3', 'd1', 'd2'], text: 'Database per tenant: the strongest walls, for a few very large customers.' },
      ] },
    sso: {
      title: 'Sign-in with SSO, and SCIM keeping members in sync', w: 780, h: 330,
      nodes: [n('user', 20, 140, 'Member', 'clicks "Sign in with SSO"'), n('app', 250, 140, 'Todo app', '', 'main'),
        n('ids', 470, 40, 'Identity service', 'hosted (e.g. WorkOS)', 'good', 160), n('idp', 470, 240, 'Company IdP', 'Okta, Entra ID', '', 160),
        n('sess', 250, 260, 'Session', 'user, tenant, role', '', 150)],
      edges: [e('user', 'app'), e('app', 'ids', 'SAML/OIDC'), e('ids', 'idp', 'redirect'), e('idp', 'ids', 'assertion'), e('ids', 'app', 'profile'), e('app', 'sess'), e('idp', 'app', 'SCIM')],
      frames: [
        { on: ['user', 'app'], move: ['user', 'app'], text: 'A member clicks "Sign in with SSO" and types their work email.' },
        { on: ['app', 'ids'], move: ['app', 'ids'], text: 'The app hands off to the identity service, which knows this company\'s IdP.' },
        { on: ['ids', 'idp'], move: ['ids', 'idp'], text: 'The member signs in at their own company, with MFA as IT requires.' },
        { on: ['idp', 'ids'], move: ['idp', 'ids'], text: 'The IdP sends back a signed assertion.' },
        { on: ['ids', 'app', 'sess'], move: ['ids', 'app'], text: 'The app gets a clean profile and starts a session with tenant and role.' },
        { on: ['idp', 'app'], move: ['idp', 'app'], text: 'Later, IT disables a leaver; SCIM tells the app and their access ends.' },
      ] },
    stack: {
      title: 'TypeScript end to end on Postgres', w: 760, h: 300,
      nodes: [n('web', 20, 120, 'Web app', 'React, TypeScript', '', 150), n('types', 300, 20, 'Shared types', 'API contracts', 'muted', 150),
        n('api', 300, 120, 'API', 'Node, TypeScript', 'main', 150), n('worker', 300, 220, 'Worker', 'emails, imports', '', 150),
        n('db', 580, 120, 'Postgres', 'RLS, audit table', 'good', 150)],
      edges: [e('web', 'api', 'JSON'), e('api', 'db', 'SQL'), e('worker', 'db', 'jobs'), e('types', 'web'), e('types', 'api')],
      frames: [
        { on: ['types', 'web', 'api'], text: 'One language: the API\'s types are shared with the web app, so a renamed field breaks the build, not production.' },
        { on: ['web', 'api'], move: ['web', 'api'], text: 'The browser calls the API with JSON.' },
        { on: ['api', 'db'], move: ['api', 'db'], text: 'The API talks to Postgres, which enforces tenancy with row-level security.' },
        { on: ['worker', 'db'], move: ['worker', 'db'], text: 'Slow work (emails, CSV imports) runs in a worker off a job queue.' },
      ] },
    rbac: {
      title: 'Four fixed roles, one permission check', w: 780, h: 340,
      nodes: [n('owner', 20, 20, 'Owner', 'billing, everything', '', 130, 48), n('admin', 20, 100, 'Admin', 'members, roles', '', 130, 48),
        n('member', 20, 180, 'Member', 'their projects', '', 130, 48), n('guest', 20, 260, 'Guest', 'shared projects', '', 130, 48),
        n('can', 300, 140, 'can(session, action, resource)', 'one function, every handler', 'main', 200, 64),
        n('allow', 600, 80, 'Allowed', '', 'good', 140, 48), n('deny', 600, 200, 'Denied (403)', '', 'bad', 140, 48)],
      edges: [e('owner', 'can'), e('admin', 'can'), e('member', 'can'), e('guest', 'can'), e('can', 'allow'), e('can', 'deny')],
      frames: [
        { on: ['owner', 'admin', 'member', 'guest'], text: 'Each user has one role in their company\'s workspace.' },
        { on: ['member', 'can'], move: ['member', 'can'], text: 'A Member edits a task in a project they belong to…' },
        { on: ['can', 'allow'], move: ['can', 'allow'], text: '…and the check allows it.' },
        { on: ['guest', 'can'], move: ['guest', 'can'], text: 'A Guest tries to edit the same task…' },
        { on: ['can', 'deny'], move: ['can', 'deny'], text: '…and is denied: Guests can only view and comment.' },
      ] },
    audit: {
      title: 'Audit rows commit with the change, or not at all', w: 760, h: 280,
      nodes: [n('h', 20, 110, 'API handler', 'rename task', 'main', 150), n('tx', 280, 40, 'BEGIN', '', 'muted', 120, 44),
        n('upd', 280, 110, 'UPDATE tasks', '', '', 150, 50), n('ins', 280, 190, 'INSERT audit_event', 'actor, before, after', '', 180, 54),
        n('commit', 560, 110, 'COMMIT', 'both or neither', 'good', 150), n('page', 560, 210, 'Admin audit page', 'reads audit_event', '', 150)],
      edges: [e('h', 'upd'), e('upd', 'ins'), e('ins', 'commit'), e('commit', 'page')],
      frames: [
        { on: ['h', 'tx'], text: 'A member renames a task; the handler opens a transaction.' },
        { on: ['upd'], move: ['h', 'upd'], text: 'The task row is updated.' },
        { on: ['ins'], move: ['upd', 'ins'], text: 'In the same transaction, an audit row records who, what, before and after.' },
        { on: ['commit'], move: ['ins', 'commit'], text: 'Both commit together. If anything fails, neither exists.' },
        { on: ['page'], move: ['commit', 'page'], text: 'Admins read the trail on the audit page, or export it.' },
      ] },
    deploy: {
      title: 'One region, managed services', w: 760, h: 240,
      nodes: [n('git', 20, 90, 'main branch', '', '', 130), n('ci', 200, 90, 'CI', 'tests, build image', '', 130),
        n('run', 380, 90, 'Containers', 'API, web, worker', 'main', 150), n('db', 590, 40, 'Managed Postgres', 'backups, failover', 'good', 150),
        n('q', 590, 150, 'Job queue', '', '', 150)],
      edges: [e('git', 'ci'), e('ci', 'run', 'deploy'), e('run', 'db'), e('run', 'q')],
      frames: [
        { on: ['git', 'ci'], move: ['git', 'ci'], text: 'A merge to main runs the tests and builds one image.' },
        { on: ['ci', 'run'], move: ['ci', 'run'], text: 'The image rolls out to managed containers in one region.' },
        { on: ['run', 'db', 'q'], move: ['run', 'db'], text: 'Postgres and the queue are managed: backups and failover are someone else\'s job.' },
      ] },
    model: {
      title: 'Workspace → projects → tasks', w: 760, h: 260,
      nodes: [n('ws', 20, 100, 'Workspace', 'one per company', 'main', 150), n('p1', 260, 40, 'Project: Launch', '', '', 160),
        n('p2', 260, 160, 'Project: Hiring', '', '', 160), n('t1', 520, 20, 'Task: write copy', 'To do', '', 170, 48),
        n('t2', 520, 90, 'Task: ship page', 'Doing', '', 170, 48), n('t3', 520, 180, 'Task: post role', 'Done', '', 170, 48)],
      edges: [e('ws', 'p1'), e('ws', 'p2'), e('p1', 't1'), e('p1', 't2'), e('p2', 't3')],
      frames: [
        { on: ['ws'], text: 'Each company gets one workspace.' },
        { on: ['ws', 'p1', 'p2'], text: 'Teams group work into projects.' },
        { on: ['p1', 't1', 't2'], move: ['p1', 't2'], text: 'Tasks live in a project, with an assignee, a due date and a status.' },
      ] },
    realtime: {
      title: 'Live updates without leaking across tenants', w: 780, h: 300,
      nodes: [n('a', 20, 40, 'Ana\'s browser', 'moves a task to Done', '', 160), n('api', 260, 40, 'API', 'can() + RLS', 'main', 150),
        n('db', 500, 40, 'Postgres', 'NOTIFY task_changed', 'good', 160), n('hub', 500, 190, 'Socket hub', 'per-tenant channels', '', 160),
        n('b', 20, 190, 'Ben\'s browser', 'same project', '', 160)],
      edges: [e('a', 'api', 'PATCH'), e('api', 'db', 'UPDATE'), e('db', 'hub', 'notify (ids only)'), e('hub', 'b', 'WebSocket')],
      frames: [
        { on: ['a', 'api'], move: ['a', 'api'], text: 'Ana moves a task to Done.' },
        { on: ['api', 'db'], move: ['api', 'db'], text: 'The API checks her role and writes the change.' },
        { on: ['db', 'hub'], move: ['db', 'hub'], text: 'Postgres notifies the hub with ids only, never task text.' },
        { on: ['hub', 'b'], move: ['hub', 'b'], text: 'The hub tells sockets in Acme\'s channel only; Ben\'s board refetches through the API.' },
      ] },
  };

  var NS = 'http://www.w3.org/2000/svg';
  function ctr(nd) { return { x: nd.x + nd.w / 2, y: nd.y + nd.h / 2 }; }
  function edgePts(a, b, off) {
    var ca = ctr(a), cb = ctr(b);
    if (off) { var dx0 = cb.x - ca.x, dy0 = cb.y - ca.y, L = Math.sqrt(dx0 * dx0 + dy0 * dy0) || 1, px = -dy0 / L * off, py = dx0 / L * off;
      ca = { x: ca.x + px, y: ca.y + py }; cb = { x: cb.x + px, y: cb.y + py }; }
    function clip(nd, from, to) {
      var dx = to.x - from.x, dy = to.y - from.y, hw = nd.w / 2 + 4, hh = nd.h / 2 + 4;
      var t = Math.min(Math.abs(dx) > 0 ? hw / Math.abs(dx) : 1e9, Math.abs(dy) > 0 ? hh / Math.abs(dy) : 1e9);
      return { x: from.x + dx * t, y: from.y + dy * t };
    }
    return { a: clip(a, ca, cb), b: clip(b, cb, ca) };
  }
  function labelAt(p, mx, my, paired) {
    var dx = p.b.x - p.a.x, dy = p.b.y - p.a.y, L = Math.sqrt(dx * dx + dy * dy) || 1;
    var k = paired ? 16 : 0, x = mx - dy / L * k, y = my + dx / L * k + (paired ? 4 : -6);
    var anchor = paired && Math.abs(dy) > Math.abs(dx) ? (-dy / L > 0 ? 'start' : 'end') : 'middle';
    return '<text x="' + x + '" y="' + y + '" text-anchor="' + anchor + '">';
  }
  function pairOff(d, ed) { return d.edges.some(function (x) { return x.from === ed.to && x.to === ed.from; }) ? 9 : 0; }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function render(key) {
    var d = D[key]; if (!d) return '';
    var by = {}; d.nodes.forEach(function (x) { by[x.id] = x; });
    var edges = d.edges.map(function (ed) {
      var p = edgePts(by[ed.from], by[ed.to], pairOff(d, ed));
      var mx = (p.a.x + p.b.x) / 2, my = (p.a.y + p.b.y) / 2;
      return '<g class="dg-edge" data-id="' + esc(ed.id) + '"><line x1="' + p.a.x + '" y1="' + p.a.y + '" x2="' + p.b.x + '" y2="' + p.b.y + '" marker-end="url(#dg-arrow)"/>' +
        (ed.label ? labelAt(p, mx, my, pairOff(d, ed)) + esc(ed.label) + '</text>' : '') + '</g>';
    }).join('');
    var nodes = d.nodes.map(function (x) {
      return '<g class="dg-node ' + x.tone + '" data-id="' + x.id + '"><rect x="' + x.x + '" y="' + x.y + '" width="' + x.w + '" height="' + x.h + '" rx="10"/>' +
        '<text x="' + (x.x + x.w / 2) + '" y="' + (x.y + (x.sub ? x.h / 2 - 3 : x.h / 2 + 5)) + '" text-anchor="middle" class="l">' + esc(x.label) + '</text>' +
        (x.sub ? '<text x="' + (x.x + x.w / 2) + '" y="' + (x.y + x.h / 2 + 14) + '" text-anchor="middle" class="s">' + esc(x.sub) + '</text>' : '') + '</g>';
    }).join('');
    return '<svg class="dg" viewBox="0 0 ' + d.w + ' ' + d.h + '" role="img" aria-label="' + esc(d.title) + '"><defs><marker id="dg-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="dg-head"/></marker></defs>' +
      edges + nodes + '<circle class="dg-token" r="8" cx="-20" cy="-20"/></svg>';
  }

  // A small player: highlights nodes frame by frame and moves a token along an arrow.
  function Player(host, key, onFrame) {
    var d = D[key], i = -1, timer = null, raf = null;
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var by = {}; d.nodes.forEach(function (x) { by[x.id] = x; });
    function svg() { return host.querySelector('svg.dg'); }
    function show(k) {
      i = k; var f = d.frames[i], s = svg(); if (!s) return;
      s.classList.add('playing');
      s.querySelectorAll('.dg-node').forEach(function (g) { g.classList.toggle('on', f.on.indexOf(g.getAttribute('data-id')) >= 0); });
      s.querySelectorAll('.dg-edge').forEach(function (g) { g.classList.toggle('on', !!f.move && g.getAttribute('data-id') === f.move[0] + '>' + f.move[1]); });
      var tok = s.querySelector('.dg-token');
      cancelAnimationFrame(raf);
      if (f.move) {
        var p = edgePts(by[f.move[0]], by[f.move[1]], pairOff(d, { from: f.move[0], to: f.move[1] })), t0 = null, dur = reduce ? 1 : 900;
        tok.style.opacity = 1;
        var step = function (ts) { if (t0 == null) t0 = ts; var t = Math.min(1, (ts - t0) / dur); var e2 = t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
          tok.setAttribute('cx', p.a.x + (p.b.x - p.a.x) * e2); tok.setAttribute('cy', p.a.y + (p.b.y - p.a.y) * e2); if (t < 1) raf = requestAnimationFrame(step); };
        raf = requestAnimationFrame(step);
      } else tok.style.opacity = 0;
      onFrame && onFrame(i, d.frames.length, f.text);
    }
    return {
      frames: d.frames.length,
      play: function () { this.stop(); if (i >= d.frames.length - 1) i = -1; var self = this; show(i + 1); timer = setInterval(function () { if (i >= d.frames.length - 1) { self.stop(); return; } show(i + 1); }, 2200); },
      stop: function () { clearInterval(timer); timer = null; },
      next: function () { this.stop(); show(Math.min(d.frames.length - 1, i + 1)); },
      prev: function () { this.stop(); show(Math.max(0, i - 1)); },
      playing: function () { return !!timer; },
      destroy: function () { clearInterval(timer); cancelAnimationFrame(raf); },
    };
  }

  return { D: D, render: render, Player: Player };
})();
