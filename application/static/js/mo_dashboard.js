// M&O Dashboard charts (Phase 9). Reads window.MO_DASHBOARD (set by an
// inline nonce'd script in dashboard.html) and draws one Chart.js chart
// per <canvas data-chart="key"> found on the page. Same Chart.js bundle the
// ticket dashboard already uses.
(function () {
  var data = window.MO_DASHBOARD || {};
  var charts = data.charts || {};
  var primary = getComputedStyle(document.documentElement).getPropertyValue('--bs-main-color-primary').trim() || '#083D5D';
  var palette = [primary, '#4F93B8', '#C2703D', '#7A8894', '#2F7D5B', '#B3CFDF', '#8A4B08', '#9B6A9E', '#5B6F1F', '#16212B'];

  var css = getComputedStyle(document.documentElement);
  function token(name) { return css.getPropertyValue(name).trim(); }
  var line = token('--line'), ink = token('--muted');
  if (window.Chart && Chart.defaults) { Chart.defaults.color = ink; }

  var axisOpts = {
    y: { beginAtZero: true, grid: { color: line, borderDash: [4, 4], drawTicks: false }, ticks: { color: ink, padding: 8, font: { size: 11 }, precision: 0 } },
    x: { grid: { display: false }, ticks: { color: ink, padding: 8, font: { size: 11 }, autoSkip: true, maxRotation: 45 } }
  };

  function build(canvas) {
    var key = canvas.getAttribute('data-chart');
    var spec = charts[key];
    if (!spec) { return; }
    var type = canvas.getAttribute('data-type') || 'bar';
    var multi = spec.datasets.length > 1;
    var datasets = spec.datasets.map(function (ds, i) {
      var color = palette[i % palette.length];
      var base = { label: ds.label, data: ds.data, borderWidth: 2 };
      if (type === 'doughnut' || type === 'pie') {
        base.backgroundColor = spec.labels.map(function (_, j) { return palette[j % palette.length]; });
        base.borderWidth = 1;
      } else if (type === 'line') {
        base.borderColor = color; base.backgroundColor = color; base.pointBackgroundColor = color;
        base.tension = 0.3; base.fill = false; base.spanGaps = true;
      } else {
        base.backgroundColor = multi ? color : primary; base.borderRadius = 4; base.borderWidth = 0; base.barThickness = 'flex';
      }
      return base;
    });
    new Chart(canvas.getContext('2d'), {
      type: type,
      data: { labels: spec.labels, datasets: datasets },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: multi || type === 'doughnut' || type === 'pie', position: 'bottom', labels: { font: { size: 11 } } } },
        interaction: { intersect: false, mode: 'index' },
        scales: (type === 'doughnut' || type === 'pie') ? {} : axisOpts
      }
    });
  }

  document.querySelectorAll('canvas[data-chart]').forEach(build);

  // Filter form: every select except "preset" uses the generic
  // [data-autosubmit] wiring in includes/footer.html. "preset" needs its
  // own listener (toggle the custom-date inputs; skip auto-submit while
  // "custom" is selected so the user can type dates first) and must NOT
  // also carry data-autosubmit, or footer.html's delegated listener would
  // submit the form on that same change too, defeating the skip.
  //
  // This split matters: a per-select listener calling form.requestSubmit()
  // races with includes/footer.html's unsaved-changes watcher, which
  // listens for "change" on the form itself. Because requestSubmit()
  // synchronously fires a nested "submit" event (clearing the watcher's
  // dirty flag) *before* the original "change" event finishes bubbling
  // from the select up to the form (which sets the flag right back to
  // true), the watcher's dirty flag can end up true again by the time the
  // navigation actually happens — spuriously triggering the "Leave site?"
  // beforeunload prompt. Routing non-preset selects through
  // [data-autosubmit] avoids this: that attribute makes the whole form
  // untrackable (see footer.html's isTrackable()), so the watcher never
  // listens on it in the first place.
  var form = document.getElementById('dashboard-filters');
  if (form) {
    var preset = form.querySelector('[name="preset"]');
    var custom = form.querySelector('#custom-range');
    function toggleCustom() { if (custom) { custom.hidden = preset.value !== 'custom'; } }
    toggleCustom();
    if (preset) {
      preset.addEventListener('change', function () {
        toggleCustom();
        if (preset.value !== 'custom') { form.requestSubmit(); }
      });
    }
  }
})();
