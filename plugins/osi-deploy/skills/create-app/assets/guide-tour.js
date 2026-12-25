/*!
 * guide-tour.js — アプリ標準のガイドツアー（依存なし・1 ファイル）
 *
 * 画面の見どころを順に枠で囲み、横に「どこを見て・何をして・業務がどう変わるか」を出す。
 * 決まり：create-app の references/guide-tour.md
 *
 * 置き方
 *   1. このファイルを静的ファイルとして置き、<script src="/guide-tour.js"></script> で読む
 *      （Next.js は public/guide-tour.js。1 枚の HTML の試作なら <script> にそのまま貼ってよい）
 *   2. ヘッダーに <button type="button" data-guide-tour-start>▶ ガイドツアー</button> を置く
 *   3. 案内したい場所に data-tour="名前" を付ける（class や DOM の形で探さない。画面を直しても壊れない）
 *   4. GuideTour.init({ steps: [...], navigate: (path) => router.push(path) }) を 1 回呼ぶ
 *   5. 隔離した見本画面だけ、practice: { isDemo, steps } と data-guide-tour-practice で操作を練習できる
 *
 * 1 歩（step）の形
 *   { id, target, section, step, title, body, point, page, before, when }
 *   - target  … data-tour の名前。無ければ画面の真ん中に説明だけ出す（はじめと終わりの挨拶など）
 *   - section … 段階の名前（例「A. 準備」）。step … 業務の手順番号（例「STEP 2」）。どちらも任意
 *   - title   … 見出し（その画面で何が起きるか・何をするか）
 *   - body    … 説明。**太字** と改行が使える
 *   - point   … 緑の枠で出す一言（今までと何が変わるか・押さえどころ）。任意
 *   - page    … その歩を出す画面の URL（例 "/orders"）。今の画面と違えば navigate で移ってから出す
 *   - before  … 出す前に呼ぶ関数（URL の無い画面切り替え・タブを開く等）。任意
 *   - when    … false を返すとその歩を飛ばす（役割で出し分けるとき）。任意
 */
(function (w, d) {
  'use strict';
  if (w.GuideTour) return;

  var STATE = 'guide-tour:state';
  var cfg = { steps: [], navigate: null, autoStart: true, storageKey: 'app', waitMs: 8000, labels: {} };
  var list = [];
  var idx = 0;
  var openNow = false;
  var bound = false;
  var nodes = null;
  var waitTimer = 0;
  var raf = 0;
  var lastFocus = null;
  var currentEl = null;
  var token = 0;
  var practice = null;
  var activeButton = null;
  var practiceDone = false;

  var L = function (k) {
    var base = { start: '▶ ガイドツアー', prev: '‹ 前へ', next: '次へ ›', done: '終える', close: '閉じる', finding: '画面を開いています…' };
    return (cfg.labels && cfg.labels[k]) || base[k];
  };

  function injectCss() {
    if (d.getElementById('guide-tour-css')) return;
    var s = d.createElement('style');
    s.id = 'guide-tour-css';
    s.textContent = [
      ':root{--gt-accent:#D97706;--gt-brand:#1E3A8A;--gt-ink:#1F2937;--gt-soft:#4B5563;--gt-line:#E5E7EB;--gt-point-bg:#ECFDF5;--gt-point-ink:#047857;--gt-dim:rgba(15,23,42,.45)}',
      '.gt-root{position:fixed;inset:0;z-index:2147483000;pointer-events:auto}',
      'body.gt-practicing *{pointer-events:none!important}',
      'body.gt-practicing [data-gt-active],body.gt-practicing .gt-tip,body.gt-practicing .gt-tip *{pointer-events:auto!important}',
      '.gt-root.gt-nofocus{background:var(--gt-dim);transition:background .32s cubic-bezier(.33,1,.68,1)}',
      '.gt-ring{position:fixed;border:3px solid var(--gt-accent);border-radius:12px;box-shadow:0 0 0 9999px var(--gt-dim);pointer-events:none;',
      'transition:top .3s cubic-bezier(.65,0,.35,1),left .3s cubic-bezier(.65,0,.35,1),width .3s cubic-bezier(.65,0,.35,1),height .3s cubic-bezier(.65,0,.35,1),opacity .2s}',
      '.gt-tip{position:fixed;width:min(440px,calc(100vw - 24px));max-height:calc(100vh - 24px);overflow:auto;background:#fff;color:var(--gt-ink);border-radius:14px;',
      'box-shadow:0 18px 48px rgba(15,23,42,.28);padding:20px 22px 16px;font:15px/1.75 system-ui,-apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;outline:none;',
      'opacity:0;transform:scale(.96);transition:opacity .32s cubic-bezier(.33,1,.68,1),transform .32s cubic-bezier(.33,1,.68,1)}',
      '.gt-tip.gt-on{opacity:1;transform:none}',
      '.gt-close{position:absolute;top:10px;right:10px;width:32px;height:32px;border:0;background:none;border-radius:8px;font-size:20px;line-height:1;color:var(--gt-soft);cursor:pointer}',
      '.gt-close:hover{background:#F3F4F6}',
      '.gt-kicker{font-size:13px;font-weight:700;color:var(--gt-accent);letter-spacing:.02em;margin:0 32px 2px 0}',
      '.gt-kicker span+span{margin-left:.8em}',
      '.gt-title{font-size:19px;font-weight:700;line-height:1.5;margin:0 32px 8px 0;color:var(--gt-ink)}',
      '.gt-body{margin:0;color:var(--gt-ink)}',
      '.gt-body strong,.gt-point strong{color:var(--gt-brand)}',
      '.gt-point{margin-top:12px;padding:10px 14px;border-radius:10px;background:var(--gt-point-bg);color:var(--gt-point-ink);font-size:14px}',
      '.gt-bar{margin-top:16px;height:4px;border-radius:4px;background:var(--gt-line);overflow:hidden}',
      '.gt-bar i{display:block;height:100%;background:var(--gt-accent);transition:width .3s cubic-bezier(.65,0,.35,1)}',
      '.gt-foot{display:flex;align-items:center;gap:8px;margin-top:12px}',
      '.gt-count{font-size:14px;color:var(--gt-soft);margin-right:auto}',
      '.gt-btn{min-height:40px;padding:0 16px;border-radius:8px;font:inherit;font-size:14px;font-weight:700;cursor:pointer;white-space:nowrap}',
      '.gt-prev{background:#fff;color:var(--gt-ink);border:1px solid #D1D5DB}',
      '.gt-next{background:var(--gt-brand);color:#fff;border:1px solid var(--gt-brand)}',
      '.gt-btn:focus-visible,.gt-close:focus-visible{outline:3px solid var(--gt-accent);outline-offset:2px}',
      '.gt-finding{font-size:14px;color:var(--gt-soft)}',
      '@media (max-width:640px){.gt-tip{left:12px!important;right:12px!important;top:auto!important;bottom:12px!important;width:auto}}',
      '.gt-tip.gt-above{top:12px!important;bottom:auto!important}',
      '@media (prefers-reduced-motion:reduce){.gt-ring,.gt-tip,.gt-bar i,.gt-root{transition:none}}'
    ].join('');
    d.head.appendChild(s);
  }

  function esc(t) {
    return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function rich(t) {
    return esc(t).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>');
  }

  function save(i) {
    try { w.sessionStorage.setItem(STATE + ':' + cfg.storageKey, JSON.stringify({ i: i })); } catch (e) { /* 使えない環境では続きから再開しないだけ */ }
  }
  function clearSaved() {
    try { w.sessionStorage.removeItem(STATE + ':' + cfg.storageKey); } catch (e) { /* noop */ }
  }
  function readSaved() {
    try { var v = w.sessionStorage.getItem(STATE + ':' + cfg.storageKey); return v ? JSON.parse(v) : null; } catch (e) { return null; }
  }
  function seenKey() { return 'guide-tour:seen:' + cfg.storageKey; }
  function markSeen() { try { w.localStorage.setItem(seenKey(), '1'); } catch (e) { /* noop */ } }
  function wasSeen() { try { return w.localStorage.getItem(seenKey()) === '1'; } catch (e) { return true; } }

  function samePage(p) {
    if (!p) return true;
    var u = new URL(p, w.location.href);
    if (u.pathname.replace(/\/$/, '') !== w.location.pathname.replace(/\/$/, '')) return false;
    if (u.search && u.search !== w.location.search) return false;
    if (u.hash && u.hash !== w.location.hash) return false;
    return true;
  }

  function findTarget(s) {
    if (!s.target) return null;
    var sel = '[data-tour="' + (w.CSS && w.CSS.escape ? w.CSS.escape(s.target) : s.target) + '"]';
    var all = d.querySelectorAll(sel);
    for (var i = 0; i < all.length; i++) {
      var r = all[i].getBoundingClientRect();
      if (r.width > 0 || r.height > 0) return all[i];
    }
    return null;
  }

  function build() {
    if (nodes) return;
    injectCss();
    var root = d.createElement('div');
    root.className = 'gt-root';
    var ring = d.createElement('div');
    ring.className = 'gt-ring';
    var tip = d.createElement('div');
    tip.className = 'gt-tip';
    tip.setAttribute('role', 'dialog');
    tip.setAttribute('aria-modal', 'true');
    tip.setAttribute('aria-labelledby', 'gt-title');
    tip.tabIndex = -1;
    root.appendChild(ring);
    root.appendChild(tip);
    d.body.appendChild(root);
    nodes = { root: root, ring: ring, tip: tip };
    tip.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-gt]') : null;
      if (!b) return;
      var a = b.getAttribute('data-gt');
      if (a === 'close' || (practiceDone && a === 'next')) close();
      else if (practice) return;
      else if (a === 'prev') go(idx - 1);
      else if (a === 'next') { if (idx >= list.length - 1) close(); else go(idx + 1); }
    });
    d.addEventListener('keydown', onKey, true);
    w.addEventListener('resize', schedule);
    w.addEventListener('scroll', schedule, true);
  }

  function teardown() {
    if (!nodes) return;
    d.removeEventListener('keydown', onKey, true);
    w.removeEventListener('resize', schedule);
    w.removeEventListener('scroll', schedule, true);
    nodes.root.remove();
    nodes = null;
  }

  function onKey(e) {
    if (!openNow) return;
    if (practice) {
      e.stopImmediatePropagation();
      if (e.key === 'Tab') {
        e.preventDefault();
        var other = activeButton || nodes.tip.querySelector('.gt-next');
        (other && d.activeElement !== other ? other : nodes.tip.querySelector('.gt-close')).focus();
        return;
      }
      if (e.key !== 'Escape') {
        if (!(e.key === 'Enter' || e.key === ' ') || !(nodes.tip.contains(e.target) || e.target === activeButton)) e.preventDefault();
        return;
      }
    }
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); if (idx < list.length - 1) go(idx + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); if (idx > 0) go(idx - 1); }
    else if (e.key === 'Tab' && nodes) {
      // 吹き出しの中だけを回る（後ろの画面に抜けない）
      var f = nodes.tip.querySelectorAll('button');
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && (d.activeElement === first || d.activeElement === nodes.tip)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && d.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  function schedule() {
    if (!openNow) return;
    if (raf) w.cancelAnimationFrame(raf);
    raf = w.requestAnimationFrame(place);
  }

  function place() {
    raf = 0;
    if (!nodes) return;
    var ring = nodes.ring, tip = nodes.tip, root = nodes.root;
    var vw = w.innerWidth, vh = w.innerHeight, gap = 14, pad = 6;
    var el = currentEl && d.contains(currentEl) ? currentEl : null;
    tip.classList.remove('gt-above');
    tip.style.maxHeight = '';
    tip.style.bottom = '';
    if (!el) {
      root.classList.add('gt-nofocus');
      ring.style.opacity = '0';
      var tw0 = tip.offsetWidth, th0 = tip.offsetHeight;
      tip.style.left = Math.max(12, (vw - tw0) / 2) + 'px';
      tip.style.top = Math.max(12, (vh - th0) / 2) + 'px';
      return;
    }
    root.classList.remove('gt-nofocus');
    ring.style.opacity = '1';
    var r = el.getBoundingClientRect();
    var top = Math.max(4, r.top - pad), left = Math.max(4, r.left - pad);
    var bottom = Math.min(vh - 4, r.bottom + pad), right = Math.min(vw - 4, r.right + pad);
    ring.style.top = top + 'px';
    ring.style.left = left + 'px';
    ring.style.width = Math.max(0, right - left) + 'px';
    ring.style.height = Math.max(0, bottom - top) + 'px';
    if (activeButton && (vw <= 640 || (Math.max(left, vw - right) < tip.offsetWidth + gap + 12))) {
      // 押す場所に吹き出しを重ねない。狭い場合は吹き出しの中だけスクロールする。
      if (top > vh - bottom) tip.classList.add('gt-above');
      tip.style.maxHeight = Math.max(0, Math.max(top, vh - bottom) - gap - 12) + 'px';
      tip.style.boxSizing = 'border-box';
      tip.style.bottom = '12px';
      tip.style.top = 'auto';
      tip.style.left = '12px';
      return;
    }
    if (vw <= 640) return; // 狭い画面は下に貼りつける（CSS）
    var tw = tip.offsetWidth, th = tip.offsetHeight;
    var clampY = function (y) { return Math.min(Math.max(12, y), vh - th - 12); };
    var clampX = function (x) { return Math.min(Math.max(12, x), vw - tw - 12); };
    var cand = [
      { ok: vw - right - gap >= tw + 12, x: right + gap, y: clampY(top) },
      { ok: left - gap >= tw + 12, x: left - gap - tw, y: clampY(top) },
      { ok: vh - bottom - gap >= th + 12, x: clampX(left), y: bottom + gap },
      { ok: top - gap >= th + 12, x: clampX(left), y: top - gap - th }
    ];
    var pick = null;
    for (var i = 0; i < cand.length; i++) if (cand[i].ok) { pick = cand[i]; break; }
    // どこにも収まらない（対象が画面いっぱい）ときは、対象の右下の内側に重ねる
    if (!pick) pick = { x: clampX(right - tw - 16), y: clampY(bottom - th - 16) };
    tip.style.left = pick.x + 'px';
    tip.style.top = pick.y + 'px';
  }

  function render(s, el, finding) {
    var tip = nodes.tip;
    var n = list.length, i = idx;
    var kicker = '';
    if (s.section || s.step) kicker = '<p class="gt-kicker">' + (s.section ? '<span>' + esc(s.section) + '</span>' : '') + (s.step ? '<span>' + esc(s.step) + '</span>' : '') + '</p>';
    tip.innerHTML =
      '<button type="button" class="gt-close" data-gt="close" aria-label="' + esc(L('close')) + '">×</button>' +
      kicker +
      '<h2 class="gt-title" id="gt-title">' + esc(s.title) + '</h2>' +
      (finding ? '<p class="gt-finding">' + esc(L('finding')) + '</p>' : '<p class="gt-body">' + rich(s.body) + '</p>' + (s.point ? '<div class="gt-point">' + rich(s.point) + '</div>' : '')) +
      '<div class="gt-bar" aria-hidden="true"><i style="width:' + Math.round(((i + 1) / n) * 100) + '%"></i></div>' +
      '<div class="gt-foot"><span class="gt-count">' + (i + 1) + ' / ' + n + '</span>' +
      (!practice && i > 0 ? '<button type="button" class="gt-btn gt-prev" data-gt="prev">' + esc(L('prev')) + '</button>' : '') +
      (practice && !practiceDone ? '' : '<button type="button" class="gt-btn gt-next" data-gt="next">' + esc(i >= n - 1 ? L('done') : L('next')) + '</button>') + '</div>';
    currentEl = el;
    if (el && !finding) {
      try { el.scrollIntoView({ block: 'center', inline: 'nearest' }); } catch (e) { el.scrollIntoView(); }
    }
    place();
    w.requestAnimationFrame(function () { if (nodes) { nodes.tip.classList.add('gt-on'); place(); } });
    if (practice || !finding) {
      var nb = tip.querySelector('.gt-next');
      (activeButton || nb || tip).focus({ preventScroll: true });
    }
  }

  // 練習は別台本。URL は照合にだけ使う。自動クリック、遷移、before、途中からの再開はしない。
  function inDemo() {
    try { return practice && practice.isDemo() === true; } catch (_) { return false; }
  }

  function releaseButton() {
    if (activeButton) activeButton.removeAttribute('data-gt-active');
    activeButton = null;
    d.body.classList.remove('gt-practicing');
  }

  function practiceError() {
    releaseButton();
    render({ title: '練習を中断しました', body: '見本の画面を確認できません。閉じて見本の一覧からやり直してください。' }, null, false);
  }

  function practiceTarget(step) {
    if (step.page && new URL(step.page, w.location.href).href !== w.location.href) return null;
    var el = findTarget(step);
    if (!el || !el.closest('[data-tour-sample]') || !el.getClientRects().length) return null;
    var style = w.getComputedStyle(el);
    if (style.visibility !== 'visible' || style.opacity === '0') return null;
    return el;
  }

  function canPress(el, step) {
    return el && el.tagName === 'BUTTON' && el.getAttribute('type') === 'button' &&
      !el.form && !el.disabled && !el.closest('a,form,[inert],[aria-disabled="true"]') &&
      el.getAttribute('data-tour-action') === step.action;
  }

  function waitForSample(i) {
    var my = ++token, started = Date.now(), step = list[i];
    (function poll() {
      if (!openNow || my !== token) return;
      if (!inDemo()) return practiceError();
      var el = practiceTarget(step);
      if (el && (i === list.length - 1 || canPress(el, step))) {
        idx = i;
        practiceDone = !step.action;
        if (!practiceDone) {
          activeButton = el;
          el.setAttribute('data-gt-active', '');
          d.body.classList.add('gt-practicing');
        }
        render(step, el, false);
        return;
      }
      if (Date.now() - started >= cfg.waitMs) return practiceError();
      waitTimer = w.setTimeout(poll, 100);
    })();
  }

  function onPracticeClick(e) {
    if (nodes.tip.contains(e.target)) return;
    var s = list[idx];
    if (!activeButton || !activeButton.contains(e.target) || !e.isTrusted) {
      e.preventDefault();
      e.stopImmediatePropagation();
      return;
    }
    if (!inDemo() || practiceTarget(s) !== activeButton || !canPress(activeButton, s) || practiceTarget(list[idx + 1])) {
      e.preventDefault();
      e.stopImmediatePropagation();
      return practiceError();
    }
    // 今回のクリックだけを画面に通す。ハンドラが動いた後、次の対象が実際に出るまで待つ。
    releaseButton();
    render(s, null, true);
    waitTimer = w.setTimeout(function () { waitForSample(idx + 1); }, 0);
  }

  function startPractice() {
    if (openNow || !cfg.practice) return false;
    practice = cfg.practice;
    var steps = practice.steps;
    if (!inDemo() || !Array.isArray(steps) || steps.length < 2 || !steps.every(function (s, i) {
      return s && typeof s.target === 'string' && /^[\w-]+$/.test(s.target) && !s.before && !s.when &&
        (!s.page || /^\/(?![\/\\])/.test(s.page)) &&
        (i === steps.length - 1 ? !s.action : ['open', 'select', 'preview'].indexOf(s.action) !== -1);
    })) {
      practice = null;
      return false;
    }
    list = steps.map(function (step) { return Object.assign({}, step); });
    idx = 0;
    openNow = true;
    lastFocus = d.activeElement;
    build();
    nodes.tip.setAttribute('aria-modal', 'false');
    w.addEventListener('click', onPracticeClick, true);
    render(list[0], null, true);
    waitForSample(0);
    return true;
  }

  function go(i) {
    if (i < 0 || i >= list.length) return;
    idx = i;
    var my = ++token;
    save(i);
    build();
    openNow = true;
    var s = list[i];
    w.clearTimeout(waitTimer);
    if (s.page && !samePage(s.page)) {
      render(s, null, true);
      if (typeof cfg.navigate === 'function') cfg.navigate(s.page);
      else { w.location.assign(s.page); return; } // 読み直したら init が続きから出す
    }
    if (typeof s.before === 'function') {
      try { s.before(); } catch (e) { if (w.console) console.warn('[guide-tour] before で失敗:', s.id, e); }
    }
    var started = Date.now();
    (function poll() {
      if (my !== token || !openNow) return;
      var el = findTarget(s);
      var pageOk = !s.page || samePage(s.page);
      if ((el || !s.target) && pageOk) { render(s, el, false); return; }
      if (Date.now() - started > cfg.waitMs) {
        if (w.console) console.warn('[guide-tour] 案内する場所が見つかりません:', s.id || i, s.target);
        render(s, null, false);
        return;
      }
      waitTimer = w.setTimeout(poll, 100);
    })();
  }

  function start(from) {
    if (practice) return;
    list = cfg.steps.filter(function (s) { return !s.when || s.when(); });
    if (!list.length) return;
    lastFocus = d.activeElement;
    go(Math.min(Math.max(0, from || 0), list.length - 1));
  }

  function close() {
    token++;
    openNow = false;
    currentEl = null;
    w.clearTimeout(waitTimer);
    if (practice) {
      releaseButton();
      w.removeEventListener('click', onPracticeClick, true);
      practice = null;
      practiceDone = false;
    } else {
      clearSaved();
      markSeen();
    }
    teardown();
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) { /* noop */ } }
  }

  function init(opts) {
    cfg.practice = null;
    for (var k in opts) if (Object.prototype.hasOwnProperty.call(opts, k)) cfg[k] = opts[k];
    if (practice && (!cfg.practice || !inDemo())) close();
    if (!bound) {
      bound = true;
      d.addEventListener('click', function (e) {
        var b = e.target && e.target.closest ? e.target.closest('[data-guide-tour-start],[data-guide-tour-practice]') : null;
        if (!b) return;
        e.preventDefault();
        if (b.hasAttribute('data-guide-tour-practice')) startPractice();
        else start(0);
      });
    }
    if (openNow) return;
    var saved = readSaved();
    if (saved && typeof saved.i === 'number') { start(saved.i); return; }
    if (cfg.autoStart && !wasSeen()) w.setTimeout(function () { if (!openNow && !wasSeen()) start(0); }, 600);
  }

  // 点検用：今の画面で出すはずの歩のうち、案内する場所が見つからないものを返す。
  // before で開く場所は数えない（全部を確かめるのは、ツアーを最後まで進めて警告が出ないかで見る）
  function check() {
    var miss = [];
    cfg.steps.forEach(function (s, i) {
      if (s.target && !s.before && samePage(s.page) && !findTarget(s)) miss.push(s.id || String(i));
    });
    return miss;
  }

  w.GuideTour = {
    init: init,
    start: start,
    practice: startPractice,
    close: close,
    check: check,
    isOpen: function () { return openNow; },
    current: function () { return openNow ? (list[idx] && (list[idx].id || idx)) : null; }
  };
})(window, document);
