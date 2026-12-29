// Calendar and workload view. Dragging an entry to a day (or a person) and the
// dialog behind each entry post the same form, so everything a mouse can do
// also works with a keyboard or a finger. The server decides what may move.
(function () {
  var dialog = document.getElementById('plan-dialog');
  if (!dialog) { return; }
  var form = dialog.querySelector('form');
  var field = function (name) { return form.elements.namedItem(name); };
  var dragged = null;

  function fill(item) {
    field('kind').value = item.dataset.kind;
    field('id').value = item.dataset.id;
    field('date').value = item.dataset.date;
    if (field('person')) { field('person').value = item.dataset.person; }
  }

  document.querySelectorAll('[data-plan-item]').forEach(function (item) {
    item.addEventListener('click', function (e) {
      if (e.ctrlKey || e.metaKey || e.shiftKey) { return; }
      e.preventDefault();
      fill(item);
      var movable = item.hasAttribute('data-movable');
      dialog.querySelector('h2').textContent = item.dataset.title;
      dialog.querySelector('[data-plan-info]').textContent = item.dataset.info;
      dialog.querySelector('[data-plan-open]').href = item.href;
      dialog.querySelectorAll('[data-plan-move]').forEach(function (el) { el.hidden = !movable; });
      dialog.querySelectorAll('[data-plan-hint]').forEach(function (el) { el.hidden = el.dataset.planHint !== item.dataset.kind; });
      dialog.showModal();
    });
    item.addEventListener('dragstart', function (e) {
      dragged = item;
      item.classList.add('is-dragged');
      e.dataTransfer.effectAllowed = 'move';
      e.dataTransfer.setData('text/plain', item.dataset.id);
    });
    item.addEventListener('dragend', function () { item.classList.remove('is-dragged'); dragged = null; });
  });
  dialog.querySelector('[data-plan-close]').addEventListener('click', function () { dialog.close(); });
  dialog.addEventListener('click', function (e) { if (e.target === dialog) { dialog.close(); } });

  document.querySelectorAll('[data-date], [data-person-row]').forEach(function (cell) {
    if (cell.hasAttribute('data-plan-item')) { return; }
    cell.addEventListener('dragover', function (e) {
      if (!dragged) { return; }
      e.preventDefault();
      cell.classList.add('is-over');
    });
    cell.addEventListener('dragleave', function (e) { if (!cell.contains(e.relatedTarget)) { cell.classList.remove('is-over'); } });
    cell.addEventListener('drop', function (e) {
      if (!dragged) { return; }
      e.preventDefault();
      cell.classList.remove('is-over');
      var date = cell.dataset.date || '', person = cell.dataset.personRow;
      var samePerson = person === undefined || person === dragged.dataset.person;
      if (samePerson && (!date || date === dragged.dataset.date)) { return; }
      fill(dragged);
      // No date on the cell, or only the person changed: leave the plan alone
      field('date').value = date === dragged.dataset.date ? '' : date;
      if (field('person')) { field('person').value = person; }
      form.requestSubmit();
    });
  });
})();
