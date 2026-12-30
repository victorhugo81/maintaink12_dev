// Behavior shared by every page (base.html, base_auth.html).
(function () {
  // Navigation drawer (below 1100px)
  var nav = document.getElementById('app-nav');
  var openers = document.querySelectorAll('[data-nav-open]');
  var lastOpener = null;
  function setNav(open) {
    document.body.classList.toggle('ui-nav-open', open);
    openers.forEach(function (b) { b.setAttribute('aria-expanded', String(open)); });
    if (open) { nav.querySelector('[data-nav-close]').focus(); }
    else if (lastOpener) { lastOpener.focus(); lastOpener = null; }
  }
  openers.forEach(function (b) { b.addEventListener('click', function () { lastOpener = b; setNav(true); }); });
  document.querySelectorAll('[data-nav-close]').forEach(function (b) { b.addEventListener('click', function () { setNav(false); }); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && document.body.classList.contains('ui-nav-open')) { setNav(false); }
  });

  // Collapse the menu to icons. The choice is kept in this browser.
  var root = document.documentElement, mini = document.querySelector('[data-nav-mini]'), tip = document.querySelector('.ui-tip');
  function isMini() { return root.classList.contains('nav-mini') && matchMedia('(min-width: 1100px)').matches; }
  function setMini(on) {
    root.classList.toggle('nav-mini', on);
    mini.setAttribute('aria-expanded', String(!on));
    mini.firstElementChild.textContent = on ? 'left_panel_open' : 'left_panel_close';
    mini.lastElementChild.textContent = on ? 'Expand menu' : 'Collapse menu';
    tip.hidden = true;
  }
  function saveMini(on) {
    setMini(on);
    try { localStorage.setItem('nav', on ? 'mini' : 'full'); } catch (e) { /* applies to this page only */ }
  }
  if (mini) {
    setMini(root.classList.contains('nav-mini'));
    mini.addEventListener('click', function () { saveMini(!root.classList.contains('nav-mini')); });
    nav.querySelectorAll('.ui-nav-link').forEach(function (link) {
      function show() {
        if (!isMini()) { return; }
        var box = link.getBoundingClientRect();
        tip.textContent = link.querySelector('span:not(.material-symbols-rounded)').textContent;
        tip.style.left = box.right + 14 + 'px';
        tip.style.top = box.top + box.height / 2 + 'px';
        tip.hidden = false;
      }
      function hide() { tip.hidden = true; }
      link.addEventListener('mouseenter', show); link.addEventListener('focus', show);
      link.addEventListener('mouseleave', hide); link.addEventListener('blur', hide);
    });
    var here = nav.querySelector('.ui-nav [aria-current]');
    if (here) { here.scrollIntoView({ block: 'nearest' }); }
    // A group has no room to open in the icon bar, so bring the full menu back
    nav.querySelectorAll('.ui-nav-group > summary').forEach(function (summary) {
      summary.addEventListener('click', function (e) {
        if (isMini()) { e.preventDefault(); saveMini(false); summary.parentElement.open = true; }
      });
    });
  }

  // Toasts: confirmations fade on their own, errors stay until dismissed
  document.querySelectorAll('[data-dismiss-toast]').forEach(function (b) {
    b.addEventListener('click', function () { b.closest('.ui-toast').remove(); });
  });
  setTimeout(function () {
    document.querySelectorAll('.ui-toast[data-autohide]').forEach(function (t) { t.remove(); });
  }, 6000);

  // Edit-in-place: fields anywhere on the page that belong to a
  // [data-savebar] form reveal that form's save bar once changed. They may
  // sit outside the <form> (form="..." attribute), so their events never
  // reach the generic unsaved-changes watcher; this keeps its own flag.
  document.querySelectorAll('form[data-savebar]').forEach(function (form) {
    var bar = document.getElementById(form.dataset.savebar);
    var dirty = false;
    function mark() { dirty = true; bar.hidden = false; document.body.classList.add('ui-has-savebar'); }
    Array.prototype.forEach.call(form.elements, function (el) {
      el.addEventListener('input', mark);
      el.addEventListener('change', mark);
      // A hidden field cannot show a validation message, so open its section
      el.addEventListener('invalid', function () { var d = el.closest('details'); if (d) { d.open = true; } });
    });
    form.addEventListener('submit', function () { dirty = false; });
    bar.querySelector('[data-discard]').addEventListener('click', function () { dirty = false; window.location.reload(); });
    window.addEventListener('beforeunload', function (e) { if (dirty) { e.preventDefault(); e.returnValue = ''; } });
  });

  // "Back to the list" returns to the list as it was in this browser tab, with
  // its filters and page. Forgotten when nobody is signed in.
  try {
    if (!nav) { sessionStorage.removeItem('list'); }
    else if (document.querySelector('[data-work-order-list]')) { sessionStorage.setItem('list', window.location.search); }
    else {
      document.querySelectorAll('[data-back-to-list]').forEach(function (a) { a.search = sessionStorage.getItem('list') || ''; });
    }
  } catch (e) { /* storage blocked: the plain list */ }

  // Work order list: a bar of actions appears once rows are ticked
  var bulk = document.getElementById('bulk');
  if (bulk) {
    var ticks = Array.prototype.slice.call(document.querySelectorAll('input[name="ids"][form="bulk"]'));
    var all = document.querySelector('[data-select-all]');
    var count = function () {
      var n = ticks.filter(function (t) { return t.checked; }).length;
      bulk.hidden = n === 0;
      document.body.classList.toggle('ui-has-savebar', n > 0);
      bulk.querySelector('[data-bulk-count]').textContent = n;
      all.checked = n === ticks.length; all.indeterminate = n > 0 && n < ticks.length;
    };
    var setAll = function (on) { ticks.forEach(function (t) { t.checked = on; }); count(); };
    ticks.forEach(function (t) { t.addEventListener('change', count); });
    all.addEventListener('change', function () { setAll(all.checked); });
    bulk.querySelector('[data-bulk-clear]').addEventListener('click', function () { setAll(false); });
    count();  // the browser may restore ticks after Back
  }

  // Split view: swap the details panel, keep the list where it is. Without
  // room for the panel, a row opens the work order itself.
  var panel = document.getElementById('split-panel');
  if (panel) {
    var showItem = function (url, focus) {
      return fetch(url, { headers: { Accept: 'text/html' } }).then(function (r) {
        if (!r.ok || r.redirected) { throw new Error(r.status); }
        return r.text();
      }).then(function (text) {
        var next = new DOMParser().parseFromString(text, 'text/html').getElementById('split-panel');
        panel.replaceChildren.apply(panel, Array.prototype.slice.call(next.childNodes));
        panel.scrollTop = 0;
        document.querySelectorAll('[data-split-link]').forEach(function (a) {
          if (a.href === url) { a.setAttribute('aria-current', 'true'); } else { a.removeAttribute('aria-current'); }
        });
        if (focus) { panel.focus(); }
      }).catch(function () { window.location.href = url; });
    };
    document.querySelectorAll('[data-split-link]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        if (e.ctrlKey || e.metaKey || e.shiftKey) { return; }
        e.preventDefault();
        if (!panel.offsetParent) { window.location.href = a.dataset.full; return; }
        history.pushState(null, '', a.href);
        showItem(a.href, e.detail === 0);  // detail 0: opened from the keyboard
      });
    });
    window.addEventListener('popstate', function () { showItem(window.location.href, false); });
  }

  // My work: the running timer counts on from the server's number
  var clock = document.querySelector('[data-timer]');
  if (clock) {
    var began = Date.now() - clock.dataset.timer * 1000;
    clock.parentElement.parentElement.removeAttribute('role');  // do not announce every second
    setInterval(function () {
      var s = Math.floor((Date.now() - began) / 1000);
      clock.textContent = [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(function (n, i) { return i && n < 10 ? '0' + n : n; }).join(':');
    }, 1000);
  }

  // Stock: "Moved to" only matters when moving
  document.querySelectorAll('[data-stock-form]').forEach(function (form) {
    var what = form.querySelector('select'), only = form.querySelector('[data-only-move]');
    var sync = function () { only.hidden = what.value !== 'move'; };
    what.addEventListener('change', sync); sync();
  });

  document.querySelectorAll('[data-print]').forEach(function (b) { b.addEventListener('click', function () { window.print(); }); });

  // Status dialog: preselect the status of the button that opened it, and
  // show only the fields that status uses
  var dialog = document.getElementById('statusDialog');
  if (dialog) {
    var select = dialog.querySelector('[name="new_status"]');
    var sync = function () {
      dialog.querySelectorAll('[data-for-status]').forEach(function (el) {
        el.hidden = el.dataset.forStatus.split('|').indexOf(select.value) === -1;
      });
      dialog.querySelector('[name="resolution"]').required = select.value === 'Closed';
    };
    select.addEventListener('change', sync);
    dialog.addEventListener('show.bs.modal', function (e) {
      var wanted = e.relatedTarget && e.relatedTarget.dataset.status;
      if (wanted) { select.value = wanted; }
      sync();
    });
  }

  // Show or hide a password
  document.querySelectorAll('[data-show-password]').forEach(function (b) {
    b.addEventListener('click', function () {
      var input = document.getElementById(b.dataset.showPassword);
      var show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      b.setAttribute('aria-pressed', String(show));
      b.firstElementChild.textContent = show ? 'visibility_off' : 'visibility';
    });
  });

  // Tables that turn into cards on phones need each cell to know its heading
  document.querySelectorAll('.ui-cards-auto').forEach(function (table) {
    var heads = Array.prototype.map.call(table.querySelectorAll('thead th'), function (th) { return th.textContent.trim(); });
    // display: block drops table semantics, so state them
    table.setAttribute('role', 'table');
    table.querySelectorAll('tr').forEach(function (tr) { tr.setAttribute('role', 'row'); });
    table.querySelectorAll('th').forEach(function (th) { th.setAttribute('role', 'columnheader'); });
    table.querySelectorAll('tbody tr').forEach(function (tr) {
      Array.prototype.forEach.call(tr.cells, function (td, i) {
        td.setAttribute('role', 'cell');
        // Keep text and links that belong together in one piece beside the label
        if (td.childNodes.length > 1) {
          var wrap = document.createElement('div');
          wrap.append.apply(wrap, Array.prototype.slice.call(td.childNodes));
          td.appendChild(wrap);
        }
        if (heads[i]) { td.dataset.label = heads[i]; }
      });
    });
  });

  // Long filter rows start closed on phones, unless a filter is in use
  document.querySelectorAll('.ui-listbar').forEach(function (bar) {
    var selects = bar.querySelectorAll('select');
    if (selects.length < 3) { return; }
    var used = Array.prototype.some.call(selects, function (s) { return s.value !== '' && new URLSearchParams(window.location.search).get(s.name) === s.value; });
    var button = document.createElement('button');
    button.type = 'button'; button.className = 'btn btn-outline-secondary ui-listbar-toggle'; button.textContent = 'Filters';
    function set(open) { bar.classList.toggle('is-open', open); button.setAttribute('aria-expanded', String(open)); }
    button.addEventListener('click', function () { set(!bar.classList.contains('is-open')); });
    set(used); bar.classList.add('has-toggle');
    bar.insertBefore(button, selects[0]);
  });

  // Server-side validation messages, placed next to the field they are about
  var errors = document.getElementById('form-errors');
  if (errors) {
    var first = null, data = JSON.parse(errors.textContent);
    Object.keys(data).forEach(function (name) {
      var field = document.querySelector('main [name="' + CSS.escape(name) + '"]:not([type="hidden"])');
      var text = [].concat(data[name]).filter(function (t) { return typeof t === 'string'; }).join(' ');
      if (!field || !text) { return; }
      var note = document.createElement('span');
      note.className = 'ui-field-error'; note.id = 'error-' + name; note.textContent = text;
      field.classList.add('is-invalid');
      field.setAttribute('aria-invalid', 'true');
      field.setAttribute('aria-describedby', note.id);
      (field.closest('.input-group, .form-check, .ui-password') || field).insertAdjacentElement('afterend', note);
      first = first || field;
    });
    if (first) { first.focus(); }
  }

  // Quick search: Ctrl+K / Cmd+K
  var palette = document.getElementById('palette');
  if (palette) {
    var box = palette.querySelector('input'), list = palette.querySelector('ul'), note = palette.querySelector('.ui-palette-note');
    var actions = Array.prototype.slice.call(list.children), at = 0, timer, latest = 0;
    var ICONS = { 'Work Orders': 'build', 'Facilities': 'domain', 'Rooms': 'meeting_room', 'Assets': 'precision_manufacturing', 'Parts': 'inventory_2', 'Vendors': 'handshake', 'Projects': 'construction', 'Users': 'person' };
    var select = function (i) {
      var items = list.children;
      if (!items.length) { box.removeAttribute('aria-activedescendant'); return; }
      at = (i + items.length) % items.length;
      Array.prototype.forEach.call(items, function (li, n) { li.id = 'palette-' + n; li.setAttribute('aria-selected', String(n === at)); });
      box.setAttribute('aria-activedescendant', 'palette-' + at);
      items[at].scrollIntoView({ block: 'nearest' });
    };
    var option = function (row) {
      var li = document.createElement('li'), i = document.createElement('span'), t = document.createElement('span'), s = document.createElement('small');
      li.setAttribute('role', 'option'); li.dataset.url = row.url;
      i.className = 'material-symbols-rounded'; i.setAttribute('aria-hidden', 'true'); i.textContent = ICONS[row.group] || 'search';
      t.textContent = row.title; s.textContent = row.subtitle; t.appendChild(s); li.append(i, t);
      return li;
    };
    var show = function (rows) {
      var q = box.value.trim().toLowerCase();
      list.replaceChildren.apply(list, actions.filter(function (a) { return a.lastElementChild.textContent.toLowerCase().indexOf(q) !== -1; }).concat((rows || []).map(option)));
      note.textContent = list.children.length || rows === null ? '' : 'Nothing found.';
      select(0);
    };
    var update = function () {
      clearTimeout(timer);
      var q = box.value.trim(), ticket = ++latest;
      if (q.length < 2) { show([]); return; }
      show(null);
      timer = setTimeout(function () {
        fetch(palette.dataset.searchUrl + '?q=' + encodeURIComponent(q), { headers: { Accept: 'application/json' } })
          .then(function (r) { if (!r.ok) { throw new Error(r.status); } return r.json(); })
          .then(function (rows) { if (ticket === latest) { show(rows); } })
          .catch(function () { if (ticket === latest) { note.textContent = 'Search is not available right now.'; } });
      }, 180);
    };
    var openPalette = function () { if (!palette.open) { box.value = ''; show([]); palette.showModal(); box.focus(); } };
    document.addEventListener('keydown', function (e) {
      if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === 'k') { e.preventDefault(); openPalette(); }
    });
    document.querySelectorAll('[data-palette-open]').forEach(function (b) { b.addEventListener('click', openPalette); });
    palette.querySelector('[data-palette-close]').addEventListener('click', function () { palette.close(); });
    palette.addEventListener('click', function (e) {
      if (e.target === palette) { palette.close(); return; }
      var li = e.target.closest('[role="option"]');
      if (li) { window.location.href = li.dataset.url; }
    });
    box.addEventListener('input', update);
    box.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') { e.preventDefault(); select(at + 1); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); select(at - 1); }
      else if (e.key === 'Enter' && list.children[at]) { e.preventDefault(); window.location.href = list.children[at].dataset.url; }
    });
  }
})();
