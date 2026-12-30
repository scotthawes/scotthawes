/* PROTOTYPE — throwaway design exploration. Three variants of a profile/work summary page.
   Switch with ?variant=A|B|C or ← / →. Data lives in window.PROFILE_DATA (data.js). */
(function () {
  'use strict';

  var DATA = window.PROFILE_DATA;
  var T = DATA.totals;
  var ACT = T.activity;
  var MAX_REPO = DATA.repos[0].total;
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  var VARIANTS = [
    { key: 'A', name: 'Annual report' },
    { key: 'B', name: 'Mission control' },
    { key: 'C', name: 'Project atlas' }
  ];

  var AFF = {
    personal: { label: 'Personal', color: '#1f883d', light: '#1d6b4a' },
    ifoa: { label: 'IFoA ADSWP', color: '#1f6feb', light: '#2457a6' },
    eboot: { label: 'EBOOT Labs', color: '#8957e5', light: '#8a5cc7' },
    external: { label: 'Open source', color: '#bc5a1c', light: '#c66a1f' }
  };

  var SEG = { commits: '#3fb950', prs: '#58a6ff', issues: '#f0883e' };

  function fmt(n) { return Number(n).toLocaleString('en-US'); }
  function pct(n, d) { return d ? (n / d * 100).toFixed(1) + '%' : '0%'; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function shortDate(iso) {
    var p = iso.split('-');
    return (+p[2]) + ' ' + MONTHS[(+p[1]) - 1];
  }
  function repoById(id) {
    for (var i = 0; i < DATA.repos.length; i++) if (DATA.repos[i].id === id) return DATA.repos[i];
    return null;
  }
  function darkLang(name, color) {
    var override = { C: '#9aa4b2' };
    return override[name] || color || '#8b949e';
  }
  function hexMix(a, b, t) {
    function rgb(h) { h = h.replace('#', ''); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
    var A = rgb(a), B = rgb(b);
    var out = A.map(function (v, i) { return Math.round(v + (B[i] - v) * t); });
    return '#' + out.map(function (v) { return v.toString(16).padStart(2, '0'); }).join('');
  }
  function ownerLabel(r) {
    if (r.visibility === 'aggregate') return r.projects + ' private repos · aggregate';
    var owner = r.full ? r.full.split('/')[0] : '';
    return owner + ' · ' + r.visibility;
  }
  function repoLink(r, cls) {
    if (r.url) return '<a' + (cls ? ' class="' + cls + '"' : '') + ' href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>';
    return '<span' + (cls ? ' class="' + cls + '"' : '') + '>' + esc(r.label) + '</span>';
  }
  function bar(commit, prs, issues, max, height) {
    var h = height || 7;
    function w(v) { return (v / max * 100).toFixed(3) + '%'; }
    return '<div class="c-dbar" style="height:' + h + 'px">' +
      (commit ? '<span style="width:' + w(commit) + ';background:' + SEG.commits + '"></span>' : '') +
      (prs ? '<span style="width:' + w(prs) + ';background:' + SEG.prs + '"></span>' : '') +
      (issues ? '<span style="width:' + w(issues) + ';background:' + SEG.issues + '"></span>' : '') +
      '</div>';
  }

  /* ------------------------------------------------------------------ */
  /* Switcher                                                            */
  /* ------------------------------------------------------------------ */
  var switcher = document.getElementById('proto-switcher');
  var tooltip = document.getElementById('b-tooltip');
  var app = document.getElementById('app');
  var active = 'A';

  function variantFromUrl() {
    var v = new URLSearchParams(location.search).get('variant');
    for (var i = 0; i < VARIANTS.length; i++) if (VARIANTS[i].key === v) return v;
    return 'A';
  }

  function paintSwitcher() {
    var v = VARIANTS.filter(function (x) { return x.key === active; })[0];
    switcher.innerHTML =
      '<button type="button" data-dir="-1" aria-label="Previous variant">←</button>' +
      '<span class="proto-label"><b>' + v.key + '</b> · ' + esc(v.name) + '</span>' +
      '<span class="proto-tag">prototype · ← →</span>' +
      '<button type="button" data-dir="1" aria-label="Next variant">→</button>';
  }

  function setVariant(key, replace) {
    active = key;
    document.body.dataset.variant = key;
    var url = new URL(location.href);
    url.searchParams.set('variant', key);
    if (replace) history.replaceState(null, '', url); else history.pushState(null, '', url);
    if (tooltip) tooltip.classList.remove('is-on');
    paintSwitcher();
    render();
    window.scrollTo(0, 0);
  }

  switcher.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-dir]');
    if (!btn) return;
    var idx = 0;
    for (var i = 0; i < VARIANTS.length; i++) if (VARIANTS[i].key === active) idx = i;
    var next = (idx + (btn.dataset.dir === '1' ? 1 : -1) + VARIANTS.length) % VARIANTS.length;
    setVariant(VARIANTS[next].key);
  });

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    var t = e.target;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
    var idx = 0;
    for (var i = 0; i < VARIANTS.length; i++) if (VARIANTS[i].key === active) idx = i;
    var next = (idx + (e.key === 'ArrowRight' ? 1 : -1) + VARIANTS.length) % VARIANTS.length;
    setVariant(VARIANTS[next].key);
  });

  window.addEventListener('popstate', function () {
    var v = variantFromUrl();
    if (v !== active) setVariant(v, true);
  });

  function render() {
    if (active === 'A') renderA();
    else if (active === 'B') renderB();
    else renderC();
  }

  /* ================================================================== */
  /* VARIANT A — Annual report                                           */
  /* ================================================================== */
  function aRow(r, i) {
    var name = r.url
      ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>'
      : esc(r.label);
    var tags = '';
    if (r.owner && r.affiliation !== 'personal') tags += '<span class="a-tag org">' + esc(AFF[r.affiliation].label) + '</span>';
    if (r.visibility === 'private') tags += '<span class="a-tag priv">Private</span>';
    if (r.visibility === 'aggregate') tags += '<span class="a-tag priv">Private · ' + r.projects + ' repos</span>';
    if (r.language) tags += '<span class="a-tag">' + esc(r.language) + '</span>';

    var langBit = r.language
      ? '<span class="a-dot" style="background:' + esc(r.languageColor) + '"></span> ' + esc(r.language) + ' · '
      : (r.visibility === 'aggregate' ? 'mixed stack · ' : '');
    var meta = langBit + fmt(r.commits) + ' commits · ' + fmt(r.prs) + ' PRs · ' + fmt(r.issues) + ' issues';
    if (r.visibility === 'aggregate') meta += ' · ' + r.projects + ' private repos';

    return '<div class="a-row">' +
      '<div class="a-rank">' + String(i + 1).padStart(2, '0') + '</div>' +
      '<div class="a-row-main">' +
        '<div class="a-repo-top"><span class="a-repo-name">' + name + '</span>' + tags + '</div>' +
        '<div class="a-bar">' +
          (r.commits ? '<span class="a-seg-commits" style="width:' + (r.commits / MAX_REPO * 100).toFixed(3) + '%"></span>' : '') +
          (r.prs ? '<span class="a-seg-prs" style="width:' + (r.prs / MAX_REPO * 100).toFixed(3) + '%"></span>' : '') +
          (r.issues ? '<span class="a-seg-issues" style="width:' + (r.issues / MAX_REPO * 100).toFixed(3) + '%"></span>' : '') +
        '</div>' +
        '<div class="a-meta">' + meta + '</div>' +
      '</div>' +
      '<div class="a-row-total">' + fmt(r.total) + '<small>' + pct(r.total, ACT) + ' of activity</small></div>' +
    '</div>';
  }

  function aChapter(id, num) {
    var r = repoById(id);
    if (!r) return '';
    var title = r.url
      ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>'
      : esc(r.label);
    var desc = r.description || '';
    var tags = '';
    if (r.affiliation !== 'personal' && r.owner) tags += '<span class="a-tag org">' + esc(AFF[r.affiliation].label) + '</span>';
    if (r.visibility !== 'public') tags += '<span class="a-tag priv">Private</span>';
    if (r.language) tags += '<span class="a-tag">' + esc(r.language) + '</span>';
    if (r.stars) tags += '<span class="a-tag">★ ' + r.stars + '</span>';
    return '<article class="a-chapter">' +
      '<div class="a-chapter-num">' + String(num).padStart(2, '0') + '</div>' +
      '<div><h3>' + title + '</h3><p>' + esc(desc) + '</p><div class="a-repo-top" style="margin-top:12px">' + tags + '</div></div>' +
      '<div class="a-chapter-stats"><b>' + fmt(r.total) + '</b>' +
        fmt(r.commits) + ' commits<br>' + fmt(r.prs) + ' pull requests<br>' + fmt(r.issues) + ' issues' +
      '</div>' +
    '</article>';
  }

  function renderA() {
    var months = DATA.rhythm.months.filter(function (m) { return m.key >= '2026-01'; });
    var maxMonth = Math.max.apply(null, months.map(function (m) { return m.count; }));
    var peakMonth = months.reduce(function (a, b) { return b.count > a.count ? b : a; });
    var top = DATA.repos.slice(0, 12);
    var tail = DATA.repos.slice(12);
    var tailTotal = tail.reduce(function (s, r) { return s + r.total; }, 0);
    var maxLang = DATA.languages[0].total;

    var html = '' +
    '<div class="a-page">' +
      '<header class="a-masthead">' +
        '<span class="a-brand"><span class="a-mark">S</span> Shawes</span>' +
        '<span class="a-date">GitHub year in review · ' + esc(DATA.range.label) + '</span>' +
      '</header>' +

      '<section class="a-hero">' +
        '<p class="a-eyebrow">The year in commits</p>' +
        '<h1>Thirteen thousand contributions, and <em>one</em> very persistent handheld.</h1>' +
        '<p class="a-deck">This year’s work runs from <strong>insurance benchmarks for tabular foundation models</strong> to a <strong>C game loop on a 2005 handheld</strong> — with a great deal of OpenCode tooling in between. Across ' + fmt(T.reposTouched) + ' repositories and two organisations, ' + esc(DATA.profile.name) + ' put in ' + fmt(T.calendar) + ' contributions.</p>' +
      '</section>' +

      '<section class="a-stats" aria-label="Headline numbers">' +
        '<div class="a-stat"><div class="a-stat-val">' + fmt(T.calendar) + '</div><div class="a-stat-lbl">Contributions</div></div>' +
        '<div class="a-stat"><div class="a-stat-val">' + fmt(T.commits) + '</div><div class="a-stat-lbl">Commits</div></div>' +
        '<div class="a-stat"><div class="a-stat-val">' + fmt(T.prs) + '</div><div class="a-stat-lbl">Pull requests</div></div>' +
        '<div class="a-stat"><div class="a-stat-val">' + fmt(T.issues) + '</div><div class="a-stat-lbl">Issues</div></div>' +
        '<div class="a-stat-note">plus ' + fmt(T.reviews) + ' reviews and ' + fmt(T.other) + ' other contributions · ' + T.activeDays + ' active days · longest streak ' + T.longestStreak + ' days</div>' +
      '</section>' +

      '<section class="a-section">' +
        '<div class="a-shead"><h2>The year, month by month</h2><span class="a-kicker">Contributions · 2026</span></div>' +
        '<div class="a-months" role="img" aria-label="Monthly contribution counts for 2026">' +
          months.map(function (m) {
            var h = Math.max(1, Math.round(m.count / maxMonth * 168));
            return '<div class="a-month' + (m === peakMonth ? ' is-peak' : '') + '" title="' + esc(m.label) + ': ' + fmt(m.count) + ' contributions">' +
              '<div class="a-month-wrap">' +
                (m.count ? '<span class="a-month-val">' + fmt(m.count) + '</span>' : '') +
                '<div class="a-month-bar" style="height:' + h + 'px"></div>' +
              '</div>' +
              '<span class="a-month-lbl">' + esc(m.label.split(' ')[0]) + '</span>' +
            '</div>';
          }).join('') +
        '</div>' +
        '<p class="a-note">The year starts quietly, then accelerates from July. <b>August</b> was the peak month (' + fmt(peakMonth.count) + ' contributions); the single best day was <b>' + shortDate(T.bestDay.date) + '</b> with ' + fmt(T.bestDay.count) + '. The longest unbroken streak ran <b>' + T.longestStreak + ' days</b>, across ' + T.activeDays + ' active days in all.</p>' +
      '</section>' +

      '<section class="a-section">' +
        '<div class="a-shead"><h2>Where the work went</h2><span class="a-kicker">Commits + PRs + issues · top 12 of ' + DATA.repos.length + '</span></div>' +
        '<div class="a-ledger">' + top.map(aRow).join('') + '</div>' +
        '<p class="a-tail">…and ' + tail.length + ' more repositories accounting for ' + fmt(tailTotal) + ' tracked activities. Private repositories are aggregated except PSP-latro, Virtual Garage and opencode-platform.</p>' +
      '</section>' +

      '<section class="a-section">' +
        '<div class="a-shead"><h2>By affiliation</h2><span class="a-kicker">Share of ' + fmt(ACT) + ' tracked activities</span></div>' +
        '<div class="a-affils">' +
          DATA.affiliations.map(function (a) {
            return '<div class="a-affil ' + a.key + '">' +
              '<div class="a-affil-val">' + fmt(a.total) + '</div>' +
              '<div class="a-affil-lbl">' + esc(a.label) + '</div>' +
              '<div class="a-affil-sub">' + pct(a.total, ACT) + ' · ' + a.repos + ' repos</div>' +
            '</div>';
          }).join('') +
        '</div>' +
      '</section>' +

      '<section class="a-section">' +
        '<div class="a-shead"><h2>What it was written in</h2><span class="a-kicker">By primary language · share of activity</span></div>' +
        '<div class="a-langs">' +
          DATA.languages.map(function (l) {
            return '<div class="a-lang" title="' + esc(l.name) + ': ' + fmt(l.total) + ' (' + pct(l.total, ACT) + ')">' +
              '<span class="a-lang-name"><span class="a-dot" style="background:' + esc(l.color) + '"></span>' + esc(l.name) + '</span>' +
              '<span class="a-lang-track"><span class="a-lang-fill" style="display:block;width:' + (l.total / maxLang * 100).toFixed(2) + '%;background:' + esc(l.color) + '"></span></span>' +
              '<span class="a-lang-val">' + fmt(l.total) + '</span>' +
            '</div>';
          }).join('') +
        '</div>' +
      '</section>' +

      '<section class="a-section">' +
        '<div class="a-shead"><h2>Selected work</h2><span class="a-kicker">Six projects from the year</span></div>' +
        '<div class="a-chapters">' +
          ['psp-latro', 'ifoa-adswp-tabular-foundation-model', 'eboot-labs-pspalatro', 'ifoa-adswp-tabpfn-reserving', 'virtual-garage', 'scotthawes-miles-and-metal']
            .map(function (id, i) { return aChapter(id, i + 1); }).join('') +
        '</div>' +
      '</section>' +

      '<footer class="a-footer">Prototype A · Annual report — throwaway design exploration, not production.<br>Data: GitHub GraphQL, ' + esc(DATA.range.label) + '. Private repositories aggregated except PSP-latro, Virtual Garage and opencode-platform.</footer>' +
    '</div>';

    app.innerHTML = html;
  }

  /* ================================================================== */
  /* VARIANT B — Mission control                                         */
  /* ================================================================== */
  function bCalendarSvg() {
    var weeks = DATA.calendar.weeks;
    var counts = [];
    weeks.forEach(function (w) { w.forEach(function (d) { if (d[1] > 0) counts.push(d[1]); }); });
    counts.sort(function (a, b) { return a - b; });
    function q(p) { return counts[Math.min(counts.length - 1, Math.floor((counts.length - 1) * p))] || 1; }
    var q1 = q(0.25), q2 = q(0.5), q3 = q(0.75);
    function level(c) { return c === 0 ? 0 : c <= q1 ? 1 : c <= q2 ? 2 : c <= q3 ? 3 : 4; }
    var colors = ['#161b22', '#0e4429', '#006d32', '#26a641', '#39d353'];
    var cell = 12, pitch = 15, left = 32, top = 20;
    var width = left + weeks.length * pitch + 4;
    var height = top + 7 * pitch + 2;
    var out = '<svg viewBox="0 0 ' + width + ' ' + height + '" width="' + width + '" height="' + height + '" role="img" aria-label="Contribution calendar, ' + esc(DATA.range.label) + ' — ' + fmt(T.calendar) + ' contributions">';
    var lastLabelX = -100;
    weeks.forEach(function (wk, ci) {
      wk.forEach(function (d) {
        if (d[0].slice(8) === '01') {
          var x = left + ci * pitch;
          if (x - lastLabelX > 30) {
            out += '<text x="' + x + '" y="12" fill="#8b949e" font-size="10.5">' + MONTHS[(+d[0].slice(5, 7)) - 1] + '</text>';
            lastLabelX = x;
          }
        }
      });
    });
    [['Mon', 1], ['Wed', 3], ['Fri', 5]].forEach(function (item) {
      out += '<text x="0" y="' + (top + item[1] * pitch + 10) + '" fill="#8b949e" font-size="10">' + item[0] + '</text>';
    });
    weeks.forEach(function (wk, ci) {
      wk.forEach(function (d) {
        var x = left + ci * pitch, y = top + d[2] * pitch;
        out += '<rect x="' + x + '" y="' + y + '" width="' + cell + '" height="' + cell + '" rx="3" fill="' + colors[level(d[1])] + '" data-cal-date="' + d[0] + '" data-cal-count="' + d[1] + '"/>';
      });
    });
    out += '</svg>';
    return out;
  }

  function bRepoRow(r, max) {
    var color = r.language ? darkLang(r.language, r.languageColor) : '#6e7681';
    var name = r.url
      ? '<a class="b-repo-name" href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>'
      : '<span class="b-repo-name" title="Private repository">' + esc(r.label) + '</span>';
    var lock = r.visibility === 'public' ? '' : '<span class="b-lock">' + (r.visibility === 'aggregate' ? 'agg' : 'private') + '</span>';
    var sub = r.visibility === 'aggregate' ? r.projects + ' private repos · aggregate' : (r.full ? r.full.split('/')[0] : '') + ' · ' + r.visibility + (r.language ? ' · ' + r.language : '');
    var w = function (v) { return (v / max * 100).toFixed(3) + '%'; };
    var mini = r.total ? '<div class="b-mini" title="' + fmt(r.commits) + ' commits · ' + fmt(r.prs) + ' PRs · ' + fmt(r.issues) + ' issues">' +
      (r.commits ? '<span style="width:' + w(r.commits) + ';background:' + SEG.commits + '"></span>' : '') +
      (r.prs ? '<span style="width:' + w(r.prs) + ';background:' + SEG.prs + '"></span>' : '') +
      (r.issues ? '<span style="width:' + w(r.issues) + ';background:' + SEG.issues + '"></span>' : '') +
      '</div>' : '';
    return '<tr>' +
      '<td><div class="b-repo"><span class="b-dot" style="background:' + esc(color) + '"></span><div><div class="b-repo-top">' + name + lock + '</div><div class="b-repo-owner">' + esc(sub) + '</div></div></div></td>' +
      '<td>' + mini + '</td>' +
      '<td class="b-num">' + fmt(r.commits) + '</td>' +
      '<td class="b-num">' + fmt(r.prs) + '</td>' +
      '<td class="b-num">' + fmt(r.issues) + '</td>' +
      '<td class="b-num total">' + fmt(r.total) + '</td>' +
    '</tr>';
  }

  function renderB() {
    var months = DATA.rhythm.months.filter(function (m) { return m.key >= '2026-01'; });
    var maxMonth = Math.max.apply(null, months.map(function (m) { return m.count; }));
    var peakMonth = months.reduce(function (a, b) { return b.count > a.count ? b : a; });
    var weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map(function (label) {
      return DATA.rhythm.weekdays.filter(function (w) { return w.label === label; })[0];
    });
    var maxWd = Math.max.apply(null, weekdays.map(function (w) { return w.count; }));
    var peakWd = weekdays.reduce(function (a, b) { return b.count > a.count ? b : a; });

    var langItems = DATA.languages.slice(0, 7).map(function (l) {
      return { name: l.name, value: l.total, color: darkLang(l.name, l.color) };
    });
    var rest = DATA.languages.slice(7).reduce(function (s, l) { return s + l.total; }, 0);
    if (rest) langItems.push({ name: 'Other', value: rest, color: '#6e7681' });
    var r = 52, C = 2 * Math.PI * r, offset = 0;
    var arcs = langItems.map(function (it) {
      var len = it.value / ACT * C;
      var arc = '<circle r="' + r + '" cx="76" cy="76" fill="none" stroke="' + it.color + '" stroke-width="17" stroke-dasharray="' + len.toFixed(2) + ' ' + (C - len).toFixed(2) + '" stroke-dashoffset="' + (-offset).toFixed(2) + '" transform="rotate(-90 76 76)"><title>' + esc(it.name) + ': ' + fmt(it.value) + ' (' + pct(it.value, ACT) + ')</title></circle>';
      offset += len;
      return arc;
    }).join('');
    var donut = '<svg viewBox="0 0 152 152" width="152" height="152" role="img" aria-label="Activity share by primary language">' + arcs +
      '<text x="76" y="70" text-anchor="middle" fill="#8b949e" font-size="9.5" font-family="ui-monospace,Menlo,monospace">ACTIVITY</text>' +
      '<text x="76" y="88" text-anchor="middle" fill="#e6edf3" font-size="18" font-weight="600" font-family="ui-monospace,Menlo,monospace">' + fmt(ACT) + '</text></svg>';

    var html = '' +
    '<div class="b-shell">' +
      '<aside class="b-side">' +
        '<div class="b-id">' +
          '<img class="b-avatar" src="' + esc(DATA.profile.avatar) + '" alt="" onerror="this.style.visibility=\'hidden\'">' +
          '<div><div class="b-id-name">' + esc(DATA.profile.name) + '</div><div class="b-id-login">@' + esc(DATA.profile.login) + '</div></div>' +
        '</div>' +
        '<p class="b-bio">' + esc(DATA.profile.bio) + '</p>' +
        '<div class="b-orgchips">' + DATA.profile.orgs.map(function (o) { return '<span class="b-chip">' + esc(o.name) + '</span>'; }).join('') + '</div>' +
        '<nav class="b-nav" aria-label="Sections">' +
          '<a href="#b-cal">Calendar <span class="b-nav-num">' + fmt(T.calendar) + '</span></a>' +
          '<a href="#b-repos">Repositories <span class="b-nav-num">' + T.reposTouched + '</span></a>' +
          '<a href="#b-langs">Languages <span class="b-nav-num">' + DATA.languages.length + '</span></a>' +
          '<a href="#b-affil">Affiliations <span class="b-nav-num">' + DATA.affiliations.length + '</span></a>' +
        '</nav>' +
        '<div class="b-side-foot">Snapshot ' + esc(DATA.generated_at) + '<br>' + esc(DATA.range.label) + '<br><br>Private repositories aggregated<br>except PSP-latro, Virtual Garage<br>and opencode-platform.</div>' +
      '</aside>' +

      '<main class="b-main">' +
        '<div class="b-top" id="b-top"><h1>Mission control</h1><span class="b-live"><i></i> GitHub activity · last 12 months</span></div>' +

        '<section class="b-kpis" aria-label="Headline metrics">' +
          '<div class="b-kpi"><div class="b-kpi-val">' + fmt(T.calendar) + '</div><div class="b-kpi-lbl">Contributions</div><div class="b-kpi-sub">' + fmt(T.reviews) + ' reviews · ' + fmt(T.other) + ' other</div></div>' +
          '<div class="b-kpi"><div class="b-kpi-val">' + fmt(T.commits) + '</div><div class="b-kpi-lbl">Commits</div><div class="b-kpi-sub">' + T.reposWithCommits + ' repositories</div></div>' +
          '<div class="b-kpi"><div class="b-kpi-val">' + fmt(T.prs) + '</div><div class="b-kpi-lbl">Pull requests</div><div class="b-kpi-sub">' + T.reposWithPrs + ' repositories</div></div>' +
          '<div class="b-kpi"><div class="b-kpi-val">' + fmt(T.issues) + '</div><div class="b-kpi-lbl">Issues</div><div class="b-kpi-sub">' + T.reposWithIssues + ' repositories</div></div>' +
          '<div class="b-kpi"><div class="b-kpi-val">' + T.reposTouched + '</div><div class="b-kpi-lbl">Repositories</div><div class="b-kpi-sub">' + DATA.profile.orgs.length + ' organisations</div></div>' +
          '<div class="b-kpi"><div class="b-kpi-val">' + T.activeDays + '</div><div class="b-kpi-lbl">Active days</div><div class="b-kpi-sub">best ' + fmt(T.bestDay.count) + ' · ' + shortDate(T.bestDay.date) + '</div></div>' +
        '</section>' +

        '<section class="b-panel b-cal" id="b-cal">' +
          '<div class="b-panel-head"><h2>Contribution calendar</h2><span class="b-sub">' + fmt(T.calendar) + ' contributions · hover a day</span></div>' +
          '<div class="b-cal-wrap">' + bCalendarSvg() + '</div>' +
          '<div class="b-cal-legend">Less ' + ['#161b22', '#0e4429', '#006d32', '#26a641', '#39d353'].map(function (c) { return '<i style="background:' + c + '"></i>'; }).join('') + ' More</div>' +
        '</section>' +

        '<div class="b-grid2">' +
          '<section class="b-panel">' +
            '<div class="b-panel-head"><h2>By month</h2><span class="b-sub">peak ' + esc(peakMonth.label) + ' · ' + fmt(peakMonth.count) + '</span></div>' +
            '<div class="b-months">' +
              months.map(function (m) {
                return '<div class="b-month' + (m === peakMonth ? ' is-peak' : '') + '" title="' + esc(m.label) + ': ' + fmt(m.count) + '">' +
                  '<div class="b-month-bar" style="height:' + Math.max(2, Math.round(m.count / maxMonth * 112)) + 'px"></div>' +
                  '<span class="b-month-lbl">' + esc(m.label.split(' ')[0]) + '</span></div>';
              }).join('') +
            '</div>' +
          '</section>' +
          '<section class="b-panel">' +
            '<div class="b-panel-head"><h2>By weekday</h2><span class="b-sub">peak ' + esc(peakWd.label) + ' · ' + fmt(peakWd.count) + '</span></div>' +
            '<div class="b-weekdays">' +
              weekdays.map(function (w) {
                return '<div class="b-wd' + (w === peakWd ? ' is-peak' : '') + '" title="' + esc(w.label) + ': ' + fmt(w.count) + '">' +
                  '<span class="b-wd-val">' + fmt(w.count) + '</span>' +
                  '<div class="b-wd-bar" style="height:' + Math.round(w.count / maxWd * 88) + 'px"></div>' +
                  '<span class="b-wd-lbl">' + esc(w.label) + '</span></div>';
              }).join('') +
            '</div>' +
          '</section>' +
        '</div>' +

        '<section class="b-panel b-explorer" id="b-repos">' +
          '<div class="b-panel-head"><h2>Where the contributions landed</h2><span class="b-sub" id="b-count"></span></div>' +
          '<div class="b-toolbar">' +
            '<div class="b-chips" role="group" aria-label="Filter repositories">' +
              '<button type="button" class="b-chipbtn" data-filter="all">All</button>' +
              '<button type="button" class="b-chipbtn" data-filter="personal">Personal</button>' +
              '<button type="button" class="b-chipbtn" data-filter="ifoa">IFoA ADSWP</button>' +
              '<button type="button" class="b-chipbtn" data-filter="eboot">EBOOT Labs</button>' +
              '<button type="button" class="b-chipbtn" data-filter="external">Open source</button>' +
            '</div>' +
            '<label class="b-sort">Sort by <select id="b-sort">' +
              '<option value="total">Total activity</option><option value="commits">Commits</option><option value="prs">Pull requests</option><option value="issues">Issues</option>' +
            '</select></label>' +
          '</div>' +
          '<div class="b-table-wrap"><table class="b-table">' +
            '<thead><tr><th>Repository</th><th>Activity</th><th>Commits</th><th>PRs</th><th>Issues</th><th>Total</th></tr></thead>' +
            '<tbody id="b-rows"></tbody>' +
          '</table></div>' +
        '</section>' +

        '<div class="b-grid2" style="grid-template-columns:1fr 1fr">' +
          '<section class="b-panel" id="b-langs">' +
            '<div class="b-panel-head"><h2>Language of the work</h2><span class="b-sub">share of ' + fmt(ACT) + ' tracked activities</span></div>' +
            '<div class="b-donut">' + donut +
              '<div class="b-legend">' + langItems.map(function (it) {
                return '<div class="b-leg"><span class="b-dot" style="background:' + it.color + '"></span><span class="b-leg-name">' + esc(it.name) + '</span><span class="b-leg-val">' + fmt(it.value) + ' · ' + pct(it.value, ACT) + '</span></div>';
              }).join('') + '</div>' +
            '</div>' +
          '</section>' +
          '<section class="b-panel" id="b-affil">' +
            '<div class="b-panel-head"><h2>Where it lands</h2><span class="b-sub">by affiliation</span></div>' +
            '<div class="b-split">' + DATA.affiliations.map(function (a) {
              return '<span style="width:' + (a.total / ACT * 100).toFixed(3) + '%;background:' + AFF[a.key].color + '" title="' + esc(a.label) + ': ' + fmt(a.total) + '"></span>';
            }).join('') + '</div>' +
            '<div class="b-legs2">' + DATA.affiliations.map(function (a) {
              return '<div class="b-leg"><span class="b-dot" style="background:' + AFF[a.key].color + '"></span><span class="b-leg-name">' + esc(a.label) + ' <span style="color:#6e7681">· ' + a.repos + ' repos</span></span><span class="b-leg-val">' + fmt(a.total) + ' · ' + pct(a.total, ACT) + '</span></div>';
            }).join('') + '</div>' +
            '<div class="b-streaks">' +
              '<div class="b-streak"><b>' + T.longestStreak + ' days</b><span>Longest streak</span></div>' +
              '<div class="b-streak"><b>' + T.currentStreak + ' days</b><span>Current streak</span></div>' +
              '<div class="b-streak"><b>' + T.activeDays + ' / 366</b><span>Active days</span></div>' +
            '</div>' +
          '</section>' +
        '</div>' +

        '<p class="b-foot">Prototype B · Mission control — throwaway design exploration, not production. Data: GitHub GraphQL, ' + esc(DATA.range.label) + '.<br>Activity = commits + pull requests + issues (' + fmt(ACT) + '); calendar also counts ' + fmt(T.reviews) + ' reviews and ' + fmt(T.other) + ' other contributions. Private repositories aggregated except PSP-latro, Virtual Garage and opencode-platform.</p>' +
      '</main>' +
    '</div>';

    app.innerHTML = html;

    /* explorer interactivity */
    var state = { filter: 'all', sort: 'total' };
    var rowsEl = document.getElementById('b-rows');
    var countEl = document.getElementById('b-count');
    var chips = app.querySelectorAll('.b-chipbtn');

    function paint() {
      var rows = DATA.repos.filter(function (r) { return state.filter === 'all' || r.affiliation === state.filter; });
      rows.sort(function (a, b) { return (b[state.sort] - a[state.sort]) || (b.total - a.total); });
      rowsEl.innerHTML = rows.map(function (r) { return bRepoRow(r, MAX_REPO); }).join('');
      countEl.textContent = rows.length + ' of ' + DATA.repos.length + ' entries';
      chips.forEach(function (b) { b.classList.toggle('is-active', b.dataset.filter === state.filter); });
    }
    chips.forEach(function (btn) {
      btn.addEventListener('click', function () { state.filter = btn.dataset.filter; paint(); });
    });
    document.getElementById('b-sort').addEventListener('change', function (e) { state.sort = e.target.value; paint(); });
    paint();

    /* calendar tooltip */
    var svg = app.querySelector('.b-cal svg');
    if (svg && tooltip) {
      svg.addEventListener('mousemove', function (e) {
        var rect = e.target.closest ? e.target.closest('rect[data-cal-date]') : null;
        if (!rect) { tooltip.classList.remove('is-on'); return; }
        var n = +rect.dataset.calCount;
        var iso = rect.dataset.calDate;
        tooltip.textContent = shortDate(iso) + ' · ' + fmt(n) + ' contribution' + (n === 1 ? '' : 's');
        tooltip.style.left = Math.min(window.innerWidth - 170, e.clientX + 14) + 'px';
        tooltip.style.top = (e.clientY - 34) + 'px';
        tooltip.classList.add('is-on');
      });
      svg.addEventListener('mouseleave', function () { tooltip.classList.remove('is-on'); });
    }
  }

  /* ================================================================== */
  /* VARIANT C — Project atlas                                           */
  /* ================================================================== */
  function squarify(items, W, H) {
    var total = items.reduce(function (s, it) { return s + it.value; }, 0);
    var scale = (W * H) / total;
    var remaining = items.map(function (it) { return Object.assign({}, it, { area: it.value * scale }); });
    var rect = { x: 0, y: 0, w: W, h: H };
    var out = [];
    while (remaining.length) {
      var shortSide = Math.min(rect.w, rect.h);
      var row = [];
      var best = Infinity;
      while (remaining.length) {
        var next = remaining[0];
        var trial = row.concat([next]);
        var sum = trial.reduce(function (s, n) { return s + n.area; }, 0);
        var maxA = Math.max.apply(null, trial.map(function (n) { return n.area; }));
        var minA = Math.min.apply(null, trial.map(function (n) { return n.area; }));
        var worst = Math.max((shortSide * shortSide * maxA) / (sum * sum), (sum * sum) / (shortSide * shortSide * minA));
        if (!row.length || worst <= best) { row = trial; best = worst; remaining.shift(); }
        else break;
      }
      var rowArea = row.reduce(function (s, n) { return s + n.area; }, 0);
      if (rect.w >= rect.h) {
        var cw = rowArea / rect.h, y = rect.y;
        row.forEach(function (n) {
          var nh = n.area / cw;
          out.push(Object.assign({}, n, { x: rect.x, y: y, w: cw, h: nh }));
          y += nh;
        });
        rect = { x: rect.x + cw, y: rect.y, w: rect.w - cw, h: rect.h };
      } else {
        var rh = rowArea / rect.w, x = rect.x;
        row.forEach(function (n) {
          var nw = n.area / rh;
          out.push(Object.assign({}, n, { x: x, y: rect.y, w: nw, h: rh }));
          x += nw;
        });
        rect = { x: rect.x, y: rect.y + rh, w: rect.w, h: rect.h - rh };
      }
    }
    return out;
  }

  function cDossier(id, num, cls) {
    var r = repoById(id);
    if (!r) return '';
    var featured = cls === 'is-feature';
    var top = '<div class="c-dossier-top"><span class="c-dossier-num">' + String(num).padStart(2, '0') + '</span><span>' +
      esc(r.affiliation === 'personal' ? 'Personal' : AFF[r.affiliation].label) + ' · ' + (r.visibility === 'public' ? 'Public' : 'Private') +
      (r.language ? ' · ' + esc(r.language) : '') + '</span></div>';
    var h3 = '<h3>' + (r.url ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>' : esc(r.label)) + '</h3>';
    var p = '<p>' + esc(r.description || '') + '</p>';
    var tags = '<div class="c-tags">' +
      (r.visibility !== 'public' ? '<span class="c-tag priv">Private</span>' : '<span class="c-tag">Public</span>') +
      (r.language ? '<span class="c-tag">' + esc(r.language) + '</span>' : '') +
      (r.stars ? '<span class="c-tag">★ ' + r.stars + '</span>' : '') +
      '</div>';
    var barHtml = bar(r.commits, r.prs, r.issues, r.total, featured ? 8 : 6);
    if (featured) {
      return '<article class="c-dossier is-feature">' +
        '<div class="c-feature-main">' + top + h3 + p + tags + '</div>' +
        '<div class="c-feature-side">' +
          '<div class="c-bignums">' +
            '<div class="c-bigstat"><b>' + fmt(r.total) + '</b><span>commits + PRs + issues</span></div>' +
            '<div class="c-bigstat"><b>' + fmt(r.commits) + '</b><span>commits</span></div>' +
            '<div class="c-bigstat"><b>' + fmt(r.prs) + '</b><span>pull requests</span></div>' +
            '<div class="c-bigstat"><b>' + fmt(r.issues) + '</b><span>issues</span></div>' +
          '</div>' + barHtml +
          '<div class="c-sidenote">' + pct(r.total, ACT) + ' of all tracked activity this year</div>' +
        '</div>' +
      '</article>';
    }
    return '<article class="c-dossier ' + cls + '">' +
      top + h3 + p + tags +
      '<div class="c-dstats">' +
        '<div class="c-dstat"><b>' + fmt(r.commits) + '</b><span>commits</span></div>' +
        '<div class="c-dstat"><b>' + fmt(r.prs) + '</b><span>PRs</span></div>' +
        '<div class="c-dstat"><b>' + fmt(r.issues) + '</b><span>issues</span></div>' +
        '<div class="c-dstat"><b>' + fmt(r.total) + '</b><span>total</span></div>' +
      '</div>' + barHtml +
    '</article>';
  }

  function renderC() {
    /* treemap */
    var W = 1000, H = 470;
    var rects = squarify(DATA.repos.map(function (r) { return { id: r.id, value: r.total, repo: r }; }), W, H);
    var tiles = rects.map(function (t) {
      var r = t.repo;
      var base = AFF[r.affiliation].color;
      var color = r.visibility === 'aggregate' ? hexMix(base, '#0a1019', 0.55) : hexMix(base, '#0a1019', 0.18);
      var tiny = t.w < 64 || t.h < 42;
      var small = !tiny && (t.w < 140 || t.h < 60);
      var cls = 'c-tile' + (tiny ? ' is-tiny' : (small ? ' is-small' : ''));
      var tip = r.label + ' — ' + fmt(r.total) + ' activity (' + fmt(r.commits) + ' commits, ' + fmt(r.prs) + ' PRs, ' + fmt(r.issues) + ' issues)' + (r.visibility === 'aggregate' ? ' · ' + r.projects + ' private repos' : '');
      return '<div class="' + cls + '" title="' + esc(tip) + '" style="left:' + (t.x / W * 100).toFixed(3) + '%;top:' + (t.y / H * 100).toFixed(3) + '%;width:' + (t.w / W * 100).toFixed(3) + '%;height:' + (t.h / H * 100).toFixed(3) + '%;background:' + color + '">' +
        '<span class="c-tile-name">' + esc(r.label) + '</span>' +
        '<span class="c-tile-val">' + fmt(r.total) + '</span>' +
      '</div>';
    }).join('');

    var featured = [
      ['psp-latro', 'is-feature'],
      ['ifoa-adswp-tabular-foundation-model', 'is-wide'],
      ['virtual-garage', 'is-narrow'],
      ['eboot-labs-pspalatro', 'is-narrow'],
      ['ifoa-adswp-tabpfn-reserving', 'is-wide'],
      ['scotthawes-miles-and-metal', ''],
      ['scotthawes-opencode-model-monitor', '']
    ];
    var featuredIds = {};
    featured.forEach(function (f) { featuredIds[f[0]] = true; });

    var also = DATA.repos.filter(function (r) { return !featuredIds[r.id] && r.visibility !== 'aggregate'; }).slice(0, 10);
    var alsoHtml = also.map(function (r) {
      var name = r.url ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.label) + '</a>' : esc(r.label);
      var org = r.affiliation !== 'personal' ? '<span class="c-also-org">' + esc(AFF[r.affiliation].label) + '</span>' : (r.visibility === 'private' ? '<span class="c-also-org">private</span>' : '');
      return '<div class="c-also-row"><span>' + name + org + '</span><small>' + fmt(r.total) + ' · ' + esc(r.language || 'mixed') + '</small></div>';
    }).join('');

    /* daily rhythm strip */
    var days = [];
    DATA.calendar.weeks.forEach(function (wk) { wk.forEach(function (d) { days.push(d); }); });
    var maxDay = T.bestDay.count;
    var ticks = days.map(function (d) {
      var h = d[1] === 0 ? 3 : Math.max(4, Math.round(d[1] / maxDay * 58));
      return '<span class="c-rhythm-tick' + (d[1] === 0 ? ' is-empty' : '') + '" style="height:' + h + 'px" title="' + d[0] + ' · ' + fmt(d[1]) + ' contributions"></span>';
    }).join('');

    var aff = {};
    DATA.affiliations.forEach(function (a) { aff[a.key] = a; });
    var legend = ['personal', 'ifoa', 'eboot', 'external'].map(function (k) {
      return '<span><i style="background:' + hexMix(AFF[k].color, '#0a1019', 0.18) + '"></i>' + esc(AFF[k].label) + ' <b>' + fmt(aff[k].total) + '</b></span>';
    }).join('') + '<em>area = commits + PRs + issues · faded tiles aggregate private repositories</em>';

    var html = '' +
    '<div class="c-page">' +
      '<div class="c-top"><span><strong>Shawes</strong> · Project atlas</span><span>GitHub work · ' + esc(DATA.range.label) + '</span></div>' +
      '<header class="c-hero">' +
        '<h1>Shawes</h1>' +
        '<div class="c-hero-side">' +
          '<p>Actuarial data science and developer tooling, <strong>shipped relentlessly</strong>: foundation models for insurance, a soldering-iron-free PSP fan-port, and the OpenCode ecosystem around it.</p>' +
          '<div class="c-hero-facts">' +
            '<div><b>' + fmt(T.calendar) + '</b>contributions</div>' +
            '<div><b>' + fmt(T.commits) + '</b>commits</div>' +
            '<div><b>' + T.reposTouched + '</b>repositories</div>' +
            '<div><b>' + DATA.profile.orgs.length + '</b>organisations</div>' +
          '</div>' +
        '</div>' +
      '</header>' +

      '<section class="c-section">' +
        '<div class="c-shead"><h2>Contribution map</h2><p>size = commits + PRs + issues · hover for detail</p></div>' +
        '<div class="c-treemap" role="img" aria-label="Treemap of repositories sized by commits, pull requests and issues">' + tiles + '</div>' +
        '<div class="c-legend">' + legend + '</div>' +
      '</section>' +

      '<section class="c-section">' +
        '<div class="c-shead"><h2>Selected dossiers</h2><p>seven projects that define the year</p></div>' +
        '<div class="c-spot">' + featured.map(function (f, i) { return cDossier(f[0], i + 1, f[1]); }).join('') + '</div>' +
      '</section>' +

      '<section class="c-section">' +
        '<div class="c-shead"><h2>Also in the open</h2><p>more public and named repositories</p></div>' +
        '<div class="c-also">' + alsoHtml + '</div>' +
      '</section>' +

      '<section class="c-section">' +
        '<div class="c-shead"><h2>The daily rhythm</h2><p>every day, ' + esc(DATA.range.label) + ' · peak ' + fmt(T.bestDay.count) + ' on ' + shortDate(T.bestDay.date) + '</p></div>' +
        '<div class="c-rhythm"><div class="c-rhythm-strip" role="img" aria-label="Daily contributions across the year">' + ticks + '</div></div>' +
      '</section>' +

      '<footer class="c-footer">' +
        '<span>Prototype C · Project atlas — throwaway design exploration, not production.</span>' +
        '<span>Data: GitHub GraphQL · ' + esc(DATA.range.label) + ' · private repositories aggregated except PSP-latro, Virtual Garage and opencode-platform.</span>' +
      '</footer>' +
    '</div>';

    app.innerHTML = html;
  }

  /* ------------------------------------------------------------------ */
  /* boot                                                                */
  /* ------------------------------------------------------------------ */
  active = variantFromUrl();
  document.body.dataset.variant = active;
  paintSwitcher();
  render();
})();
