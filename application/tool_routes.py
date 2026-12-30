"""
Pages for planning and daily work: calendar, my work, parts, labels and
scanning, workload, meters. They live on the same blueprint as routes.py and
reuse its permission helpers; the logic is in plain modules (planner.py, ...).
"""
from datetime import datetime, timedelta, timezone

import qrcode
from qrcode.image.svg import SvgPathImage
from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from main import db
from application import costs, planner, pm, stock, timers, workflow
from application.email_utils import send_work_order_notification
from application.forms import MeterReadingForm, PartForm, SchoolClosureForm, StockChangeForm, StockLocationForm, UsePartForm
from application.models import (CLOSURE_KINDS, METER_KINDS, Asset, AssetMeter, Facility, Inspection, MaintenancePlan,
                                MaintenanceSchedule, MeterReading, Part, PartStock, Priority,
                                ProjectTask, Room, SchoolClosure, Site, StockLocation, StockMovement, User, Vendor, WorkOrder,
                                WorkOrderAttachment, WorkOrderComment)
from application.routes import (_assignee_choices, _own_ids, _save_attachment, _visible_site_ids, can_access_inspection,
                                can_access_site, can_manage_work_order, is_admin, is_staff, routes_blueprint)
from application.workflow import WorkflowError


@routes_blueprint.app_context_processor
def _stock_helpers():
    return {'number': stock.number, 'in_units': stock.in_units, 'meter_form': _meter_form, 'meter_plans': _meter_plans}


def _today():
    return datetime.now(timezone.utc).date()


def _manages_stock():
    """Admins and Specialists keep parts and counts; Technicians look things
    up and use parts on their work orders."""
    return current_user.role_id in (1, 2)


def _site_filter():
    """(site ids to show, chosen site id, sites to offer). A site the user may
    not see is ignored, so the address bar cannot widen anyone's view."""
    visible = _visible_site_ids()
    if visible is not None:
        return visible, None, []
    sites = Site.query.order_by(Site.site_name).all()
    chosen = request.args.get('site', type=int)
    if chosen not in {s.id for s in sites}:
        chosen = None
    return ([chosen] if chosen else None), chosen, sites


# ****************** Calendar *******************************
@routes_blueprint.route('/calendar')
@login_required
def calendar():
    is_staff()
    today = _today()
    view = request.args.get('view')
    if view not in planner.VIEWS:
        view = 'month'
    day = planner.parse_day(request.args.get('date'), today)
    kinds = [k for k in request.args.getlist('type') if k in planner.KINDS] or list(planner.KINDS)
    site_ids, site, sites = _site_filter()
    people = _assignee_choices(site_ids)[1:]
    person = request.args.get('person', type=int)
    if person not in dict(people):
        person = None

    first, last, before, after = planner.view_range(view, day)
    items = {}
    for item in planner.collect(first, last, today, site_ids, person, kinds, admin=current_user.role_id == 1):
        items.setdefault(item['day'], []).append(item)

    keep = {k: v for k, v in (('site', site), ('person', person)) if v}
    if len(kinds) < len(planner.KINDS):
        keep['type'] = kinds

    def url(to_view, to_day):
        return url_for('routes.calendar', view=to_view, date=to_day.isoformat(), **keep)

    titles = {'month': day.strftime('%B %Y'), 'day': day.strftime('%A, %B %-d, %Y'),
              'week': f"{first.strftime('%b %-d')} to {last.strftime('%b %-d, %Y')}"}
    return render_template('calendar.html', current_page_name='Calendar', view=view, day=day, today=today,
        title=titles[view], days=[first + timedelta(days=n) for n in range((last - first).days + 1)], items=items,
        closures=planner.closures(first, last, site_ids), kinds=planner.KINDS, chosen_kinds=kinds, sites=sites, site=site,
        people=people, person=person, url=url, before=before, after=after)


@routes_blueprint.route('/plan/move', methods=['POST'])
@login_required
def move_planned_item():
    """Reschedule something from the calendar, or reassign and reschedule a
    work order from the workload view. The rules are those of the item's own
    page: project tasks and maintenance schedules are for admins."""
    is_staff()
    page = 'routes.technician_workload' if request.form.get('page') == 'workload' else 'routes.calendar'
    back = f"{url_for(page)}?{request.form.get('back', '')}".rstrip('?')
    kind, item_id = request.form.get('kind'), request.form.get('id', type=int)
    raw_day = request.form.get('date', '')
    day = planner.parse_day(raw_day, None)
    if raw_day and day is None:
        flash('That is not a valid date.', 'danger')
        return redirect(back)

    if kind == 'work':
        return _move_work_order(item_id, day, back)
    if day is None:
        flash('Choose a date.', 'danger')
        return redirect(back)
    if kind == 'inspection':
        inspection = Inspection.query.get_or_404(item_id)
        if not can_access_inspection(inspection):
            abort(403)
        if inspection.status != 'Scheduled':
            flash('That inspection is already finished.', 'danger')
            return redirect(back)
        inspection.due_date = day
        label = inspection.template.name
    elif kind == 'pm':
        is_admin()
        schedule = MaintenanceSchedule.query.get_or_404(item_id)
        schedule.next_due_date = day
        label = f'{schedule.plan.name} for {schedule.asset.asset_tag}'
    elif kind == 'task':
        is_admin()
        task = ProjectTask.query.get_or_404(item_id)
        if task.start_date and task.due_date:
            task.start_date += day - task.due_date  # the task keeps its length
        task.due_date = day
        label = task.name
    else:
        abort(400)
    db.session.commit()
    flash(f'{label} moved to {day.strftime("%a, %b %-d")}.', 'success')
    return redirect(back)


def _move_work_order(work_order_id, day, back):
    wo = WorkOrder.query.get_or_404(work_order_id)
    if not can_manage_work_order(wo):
        abort(403)
    if wo.status in workflow.TERMINAL_STATUSES:
        flash(f'{wo.wo_number} is already finished.', 'danger')
        return redirect(back)
    if day == planner.planned_day(wo):
        day = None  # the dialog was saved without touching the date
    new_person = None
    if request.form.get('person', '') != '':
        person_id = request.form.get('person', type=int) or None
        if person_id != wo.assigned_to_id:
            if person_id and person_id not in dict(_assignee_choices(_visible_site_ids())):
                abort(400)
            wo.assigned_to_id = person_id
            new_person = db.session.get(User, person_id) if person_id else None
    if day:
        wo.scheduled_date = day
    wo.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    if new_person:
        send_work_order_notification('assigned', wo, new_assignee=new_person)
    parts = [f'planned for {day.strftime("%a, %b %-d")}'] if day else []
    if new_person:
        parts.append(f'assigned to {new_person.get_full_name()}')
    flash(f"{wo.wo_number} {' and '.join(parts) or 'updated'}.", 'success')
    if day and wo.due_date and day > wo.due_date:
        flash(f'That is after its due date, {wo.due_date.strftime("%b %-d")}.', 'warning')
    return redirect(back)


@routes_blueprint.route('/school_breaks', methods=['GET', 'POST'])
@login_required
def school_breaks():
    is_admin()
    form = SchoolClosureForm()
    form.kind.choices = [(k, k) for k in CLOSURE_KINDS]
    form.site_id.choices = [(0, 'Every site')] + [(s.id, s.site_name) for s in Site.query.order_by(Site.site_name)]
    if form.validate_on_submit():
        db.session.add(SchoolClosure(name=form.name.data, kind=form.kind.data, start_date=form.start_date.data,
                                     end_date=form.end_date.data, site_id=form.site_id.data or None,
                                     created_by_id=current_user.id))
        db.session.commit()
        flash(f'{form.name.data} added to the calendar.', 'success')
        return redirect(url_for('routes.school_breaks'))
    return render_template('school_breaks.html', form=form, current_page_name='School breaks',
                           closures=SchoolClosure.query.order_by(SchoolClosure.start_date.desc()).all())


@routes_blueprint.route('/delete_school_break/<int:closure_id>', methods=['POST'])
@login_required
def delete_school_break(closure_id):
    is_admin()
    closure = SchoolClosure.query.get_or_404(closure_id)
    db.session.delete(closure)
    db.session.commit()
    flash(f'{closure.name} removed from the calendar.', 'warning')
    return redirect(url_for('routes.school_breaks'))


# ****************** My work *******************************
SOON_DAYS = 7


@routes_blueprint.route('/my_work')
@login_required
def my_work():
    """What the signed-in person has to do, most pressing first."""
    is_staff()
    today = _today()
    jobs = WorkOrder.query.join(Priority, WorkOrder.priority_id == Priority.id).filter(
        WorkOrder.assigned_to_id == current_user.id, WorkOrder.status.in_(workflow.OPEN_STATUSES)).options(
        db.joinedload(WorkOrder.site), db.joinedload(WorkOrder.facility), db.joinedload(WorkOrder.room),
        db.joinedload(WorkOrder.asset), db.selectinload(WorkOrder.comments), db.selectinload(WorkOrder.attachments)
    ).order_by(Priority.sort_order, WorkOrder.id).all()
    jobs = [wo for wo in jobs if can_manage_work_order(wo)]

    groups = {'late': [], 'today': [], 'soon': [], 'later': []}
    for wo in jobs:
        day = planner.planned_day(wo)
        if wo.due_date and wo.due_date < today:
            key = 'late'
        elif day and day <= today:
            key = 'today'
        else:
            key = 'soon' if day and day <= today + timedelta(days=SOON_DAYS) else 'later'
        groups[key].append(wo)
    for rows in groups.values():
        rows.sort(key=lambda wo: (wo.status != workflow.IN_PROGRESS, wo.priority.sort_order,
                                  planner.planned_day(wo) or datetime.max.date(), wo.id))

    inspections = [i for i in Inspection.query.filter(
        Inspection.inspector_id == current_user.id, Inspection.status == 'Scheduled',
        Inspection.due_date <= today).order_by(Inspection.due_date) if can_access_inspection(i)]
    timer = timers.running(current_user)
    seconds = (datetime.now(timezone.utc).replace(tzinfo=None) - timer.started_at).total_seconds() if timer else 0
    return render_template('my_work.html', current_page_name='My work', groups=groups, today=today,
                           inspections=inspections, timer=timer, timer_seconds=int(max(seconds, 0)),
                           waiting=workflow.WAITING_STATUSES)


def _my_job(work_order_id):
    is_staff()
    wo = WorkOrder.query.get_or_404(work_order_id)
    if not can_manage_work_order(wo):
        abort(403)
    return wo


def _say_logged(entry):
    if entry is None:
        return
    text = f'{timers.describe(entry.labor_hours)} logged on {entry.work_order.wo_number}.'
    if entry.labor_hours > timers.LONG_HOURS:
        flash(f'{text} That is a long time. If the timer was left on, correct it under Labor on the work order.', 'warning')
    else:
        flash(text, 'info')


@routes_blueprint.route('/my_work/<int:work_order_id>/start', methods=['POST'])
@login_required
def start_my_job(work_order_id):
    wo = _my_job(work_order_id)
    old_status = wo.status
    if wo.status != workflow.IN_PROGRESS:
        try:
            workflow.apply_transition(wo, workflow.IN_PROGRESS, current_user)
        except WorkflowError as e:
            flash(str(e), 'danger')
            return redirect(url_for('routes.my_work'))
    entry = timers.start(wo, current_user)
    db.session.commit()
    if wo.status != old_status:
        send_work_order_notification('status', wo, old_status=old_status, new_status=wo.status)
    _say_logged(entry)
    return redirect(url_for('routes.my_work'))


@routes_blueprint.route('/my_work/<int:work_order_id>/stop', methods=['POST'])
@login_required
def stop_my_job(work_order_id):
    """Pause or complete a job: log the timer if it is running on this job,
    then make the status change, if one was asked for."""
    status = request.form.get('status', '')
    timer = timers.running(current_user)
    if timer and timer.work_order_id == work_order_id and not status:
        wo = timer.work_order  # anyone may stop their own clock, even after changing site
    else:
        wo = _my_job(work_order_id)
    note = request.form.get('note', '').strip()[:255]
    if status and status not in (*workflow.WAITING_STATUSES, workflow.COMPLETED):
        abort(400)
    old_status = wo.status
    if status and status != wo.status:
        try:
            workflow.apply_transition(wo, status, current_user, note=note or None,
                                      resolution=note if status == workflow.COMPLETED else None)
        except WorkflowError as e:
            flash(str(e), 'danger')
            return redirect(url_for('routes.my_work'))
    entry = timers.stop(current_user, note=note or None) if timer and timer.work_order_id == wo.id else None
    db.session.commit()
    if wo.status != old_status:
        send_work_order_notification('status', wo, old_status=old_status, new_status=wo.status)
        flash(f'{wo.wo_number} is now {wo.status}.', 'success')
    _say_logged(entry)
    return redirect(url_for('routes.my_work'))


@routes_blueprint.route('/my_work/<int:work_order_id>/note', methods=['POST'])
@login_required
def add_my_job_note(work_order_id):
    """A comment, a photo, or both."""
    wo = _my_job(work_order_id)
    text = request.form.get('content', '').strip()
    photo = request.files.get('photo')
    has_photo = bool(photo and photo.filename)
    if not text and not has_photo:
        flash('Write a note or choose a photo.', 'warning')
        return redirect(url_for('routes.my_work'))
    error = _save_attachment(photo, 'wo', wo.id, 'UPLOAD_WORK_ORDER_ATTACHMENT', WorkOrderAttachment, 'work_order_id')
    if error:
        flash(error, 'danger')
        return redirect(url_for('routes.my_work'))
    if text:
        internal = 'is_internal' in request.form
        db.session.add(WorkOrderComment(work_order_id=wo.id, content=text, user_id=current_user.id, is_internal=internal))
    wo.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    if text:
        send_work_order_notification('comment', wo, commenter=current_user, comment_text=text, internal=internal)
    flash(f"{'Note and photo' if text and has_photo else 'Photo' if has_photo else 'Note'} added to {wo.wo_number}.", 'success')
    return redirect(url_for('routes.my_work'))


# ****************** Parts and stock *******************************
HISTORY_ROWS = 50


@routes_blueprint.route('/parts')
@login_required
def parts():
    is_staff()
    site_ids = _visible_site_ids()
    places = stock.visible_locations(site_ids)
    place = request.args.get('place', type=int)
    if place not in {p.id for p in places}:
        place = None
    search = request.args.get('search', '').strip()[:100]
    show = request.args.get('show') if request.args.get('show') in ('low', 'inactive') else ''

    query = Part.query.filter(Part.is_active.is_(show != 'inactive'))
    if search:
        like = f'%{search}%'
        query = query.filter(db.or_(Part.name.ilike(like), Part.part_number.ilike(like)))
    wanted = {place} if place else {p.id for p in places}
    rows = []
    for part in query.options(db.selectinload(Part.stock).joinedload(PartStock.location), db.joinedload(Part.vendor)).order_by(Part.name):
        held = sorted((s for s in part.stock if s.location_id in wanted), key=lambda s: s.location.name)
        low = any(s.is_low for s in held)
        if (show == 'low' and not low) or (place and not held):
            continue
        rows.append({'part': part, 'stock': held, 'total': sum(s.quantity for s in held), 'low': low})
    return render_template('parts.html', current_page_name='Parts', rows=rows, places=places, place=place, search=search,
                           show=show, manages=_manages_stock())


def _part_form(part=None):
    form = PartForm(obj=part)
    vendors = Vendor.query.filter_by(is_active=True).order_by(Vendor.name).all()
    if part and part.vendor and part.vendor not in vendors:
        vendors.append(part.vendor)
    form.vendor_id.choices = [(0, 'No preferred vendor')] + [(v.id, v.name) for v in vendors]
    if request.method == 'GET':
        form.vendor_id.data = part.vendor_id or 0 if part else 0
    return form


def _save_part(form, part):
    """Copy the form to `part`. False, with the error on the field, if the number is taken."""
    number = form.part_number.data.strip()
    taken = Part.query.filter(db.func.lower(Part.part_number) == number.lower()).first()
    if taken and taken is not part:
        form.part_number.errors = [*form.part_number.errors, f'{taken.name} already has this number.']
        return False
    part.part_number, part.name, part.unit = number, form.name.data, form.unit.data.strip()
    part.unit_cost, part.vendor_id = form.unit_cost.data or 0, form.vendor_id.data or None
    part.description, part.is_active = form.description.data, form.is_active.data
    return True


@routes_blueprint.route('/add_part', methods=['GET', 'POST'])
@login_required
def add_part():
    is_staff()
    if not _manages_stock():
        abort(403)
    form = _part_form()
    if form.validate_on_submit():
        part = Part(created_by_id=current_user.id)
        with db.session.no_autoflush:
            saved = _save_part(form, part)
        if saved:
            part.is_active = True
            db.session.add(part)
            db.session.commit()
            flash(f'{part.name} added. Now say how many you have.', 'success')
            return redirect(url_for('routes.edit_part', part_id=part.id))
    return render_template('part.html', current_page_name='New part', form=form, part=None, manages=True)


@routes_blueprint.route('/edit_part/<int:part_id>', methods=['GET', 'POST'])
@login_required
def edit_part(part_id):
    is_staff()
    part = Part.query.get_or_404(part_id)
    manages = _manages_stock()
    if request.method == 'POST' and not manages:
        abort(403)
    form = _part_form(part)
    if form.validate_on_submit():
        with db.session.no_autoflush:
            saved = _save_part(form, part)
        if saved:
            part.updated_at = datetime.now(timezone.utc)
            db.session.commit()
            flash('Part saved.', 'success')
            return redirect(url_for('routes.edit_part', part_id=part.id))

    places = stock.visible_locations(_visible_site_ids())
    place_ids = [p.id for p in places]
    history = StockMovement.query.filter(StockMovement.part_id == part.id, StockMovement.location_id.in_(place_ids)).options(
        db.joinedload(StockMovement.user), db.joinedload(StockMovement.location), db.joinedload(StockMovement.work_order)
    ).order_by(StockMovement.id.desc()).limit(HISTORY_ROWS).all()
    return render_template('part.html', current_page_name=part.name, form=form, part=part, manages=manages,
                           held=sorted((s for s in part.stock if s.location_id in place_ids), key=lambda s: s.location.name),
                           stock_form=_stock_form(places) if manages else None, history=history, history_rows=HISTORY_ROWS)


def _stock_form(places):
    form = StockChangeForm(prefix='stock')
    form.location_id.choices = [(p.id, p.name) for p in places]
    form.to_location_id.choices = [(0, 'Choose…')] + form.location_id.choices
    return form


@routes_blueprint.route('/change_stock/<int:part_id>', methods=['POST'])
@login_required
def change_stock(part_id):
    is_staff()
    if not _manages_stock():
        abort(403)
    part = Part.query.get_or_404(part_id)
    back = redirect(url_for('routes.edit_part', part_id=part.id))
    places = {p.id: p for p in stock.visible_locations(_visible_site_ids())}
    form = _stock_form(places.values())
    if not form.validate_on_submit():
        flash('Enter a quantity of zero or more and choose where.', 'danger')
        return back
    place, quantity, note = places[form.location_id.data], form.quantity.data, form.note.data
    try:
        if form.action.data == 'count':
            row = stock.count(part, place, quantity, current_user, note)
        elif not quantity:
            raise stock.StockError('Enter a quantity above zero.')
        elif form.action.data == 'move':
            target = places.get(form.to_location_id.data)
            if target is None:
                raise stock.StockError('Choose where it was moved to.')
            row = stock.move(part, place, target, quantity, current_user, note)
        else:
            row = stock.change(part, place, quantity, stock.RECEIVED, current_user, note=note)
    except stock.StockError as e:
        db.session.rollback()
        flash(str(e), 'danger')
        return back
    if form.min_level.data is not None:
        row.min_level = form.min_level.data
    db.session.commit()
    flash(f'{row.location.name} now has {stock.in_units(row.quantity, part)} of {part.name}.', 'success')
    return back


@routes_blueprint.route('/use_part/<int:work_order_id>', methods=['POST'])
@login_required
def use_part(work_order_id):
    wo = WorkOrder.query.get_or_404(work_order_id)
    if not can_manage_work_order(wo):
        abort(403)
    back = redirect(url_for('routes.edit_work_order', work_order_id=wo.id, _anchor='womaterials'))
    form = UsePartForm()
    form.stock_id.choices = stock.choices_for(wo)
    if not form.validate_on_submit():
        flash('Choose a part that is in stock and a quantity above zero.', 'danger')
        return back
    try:
        entry = stock.use(wo, db.session.get(PartStock, form.stock_id.data), form.quantity.data, current_user)
    except stock.StockError as e:
        db.session.rollback()
        flash(str(e), 'danger')
        return back
    db.session.commit()
    flash(f'{stock.in_units(entry.quantity, entry.part)} of {entry.description} taken from {entry.stock_location.name}.', 'success')
    return back


@routes_blueprint.route('/stock_locations', methods=['GET', 'POST'])
@login_required
def stock_locations():
    is_staff()
    if not _manages_stock():
        abort(403)
    form = StockLocationForm()
    form.site_id.choices = [(0, 'Whole district')] + [(s.id, s.site_name) for s in Site.query.order_by(Site.site_name)]
    if form.validate_on_submit():
        name = form.name.data.strip()
        same = StockLocation.query.filter(db.func.lower(StockLocation.name) == name.lower()).first()
        if same and same.is_active:
            form.name.errors = [*form.name.errors, 'There is already a location with this name.']
        else:
            place = same or StockLocation(name=name)
            place.site_id, place.is_active = form.site_id.data or None, True
            db.session.add(place)
            db.session.commit()
            flash(f'{place.name} added.', 'success')
            return redirect(url_for('routes.stock_locations'))
    held = dict(db.session.query(PartStock.location_id, db.func.count(PartStock.id)).filter(
        PartStock.quantity > 0).group_by(PartStock.location_id).all())
    return render_template('stock_locations.html', current_page_name='Stock locations', form=form, held=held,
                           places=stock.visible_locations(None))


@routes_blueprint.route('/delete_stock_location/<int:location_id>', methods=['POST'])
@login_required
def delete_stock_location(location_id):
    """Only an empty place can go, and it is hidden, not deleted: its history stays."""
    is_staff()
    if not _manages_stock():
        abort(403)
    place = StockLocation.query.get_or_404(location_id)
    if PartStock.query.filter(PartStock.location_id == place.id, PartStock.quantity > 0).first():
        flash(f'{place.name} still has parts. Move them or count them to zero first.', 'danger')
    else:
        place.is_active = False
        db.session.commit()
        flash(f'{place.name} removed.', 'warning')
    return redirect(url_for('routes.stock_locations'))


# ****************** QR labels and scan page *******************************
PLACES = {'room': (Room, WorkOrder.room_id), 'facility': (Facility, WorkOrder.facility_id), 'asset': (Asset, WorkOrder.asset_id)}
LABEL_LIMIT = 300


def _describe_place(kind, place):
    """What a label and a scan page call this place."""
    if kind == 'room':
        return {'title': f'Room {place.room_number}', 'sub': place.room_name or '', 'where': place.facility.name}
    if kind == 'facility':
        site = db.session.get(Site, place.site_id)
        return {'title': place.name, 'sub': place.facility_type or '', 'where': site.site_name}
    room = f', room {place.room.room_number}' if place.room else ''
    return {'title': place.asset_tag, 'sub': place.name, 'where': f'{place.facility.name}{room}'}


@routes_blueprint.route('/scan')
@login_required
def scan_start():
    """Point the camera at a label, or type what is on it (static/js/scan.js)."""
    return render_template('scan_start.html', current_page_name='Scan a label')


@routes_blueprint.route('/scan/<any(room, facility, asset):kind>/<int:place_id>')
@login_required
def scan(kind, place_id):
    """The page behind a printed QR code, made for a phone in someone's hand."""
    model, column = PLACES[kind]
    place = model.query.get_or_404(place_id)
    if not can_access_site(place.site_id):
        abort(403)
    staff = current_user.role_id in (1, 2, 3)
    here = WorkOrder.query.filter(column == place.id, WorkOrder.site_id == place.site_id)
    open_here = here.filter(WorkOrder.status.in_(workflow.OPEN_STATUSES))
    total_open = open_here.count()
    if not staff:  # requesters see their own requests; of others, only that they exist
        mine = db.or_(WorkOrder.requester_id == current_user.id, WorkOrder.assigned_to_id == current_user.id)
        here, open_here = here.filter(mine), open_here.filter(mine)
    open_rows = open_here.join(Priority, WorkOrder.priority_id == Priority.id).order_by(
        Priority.sort_order, WorkOrder.created_at.desc()).limit(20).all()
    past = here.filter(WorkOrder.status.in_(workflow.TERMINAL_STATUSES)).order_by(
        WorkOrder.completed_at.desc().nullslast(), WorkOrder.id.desc()).limit(10).all()
    links = {'room': ('routes.edit_room', 'room_id'), 'facility': ('routes.edit_facility', 'facility_id'),
             'asset': ('routes.edit_asset', 'asset_id')}
    endpoint, arg = links[kind]
    report = {'asset_id': place.id} if kind == 'asset' else {
        'facility_id': place.facility_id if kind == 'room' else place.id, 'room_id': place.id if kind == 'room' else None}
    about = _describe_place(kind, place)
    return render_template('scan.html', current_page_name=about['title'], kind=kind, place=place, about=about, staff=staff,
                           open_rows=open_rows, others=total_open - len(open_rows) if not staff else 0, total_open=total_open,
                           past=past, today=_today(), full_url=url_for(endpoint, **{arg: place.id}),
                           report_url=url_for('routes.request_work_order', **report))


def _qr_svg(url):
    code = qrcode.QRCode(border=2, image_factory=SvgPathImage)
    code.add_data(url)
    svg = code.make_image().to_string(encoding='unicode')
    return svg.replace(' id="qr-path"', '')  # ids must be unique, and a sheet holds many codes


@routes_blueprint.route('/labels')
@login_required
def labels():
    """A sheet of QR labels to print. The codes are drawn into the page, so a
    full sheet is one request."""
    is_staff()
    site_ids, site, sites = _site_filter()
    kind = request.args.get('kind') if request.args.get('kind') in PLACES else 'room'
    model = PLACES[kind][0]
    buildings = Facility.query.filter(Facility.is_active.is_(True))
    if site_ids is not None:
        buildings = buildings.filter(Facility.site_id.in_(site_ids))
    buildings = buildings.order_by(Facility.name).all()
    building = request.args.get('building', type=int)
    if building not in {b.id for b in buildings}:
        building = None
    only = request.args.get('only', type=int)

    query = model.query.filter(model.is_active.is_(True))
    if site_ids is not None:
        query = query.filter(model.site_id.in_(site_ids))
    if building:
        query = query.filter((Facility.id if kind == 'facility' else model.facility_id) == building)
    if only:
        query = query.filter(model.id == only)
    query = query.order_by(*{'room': lambda: (Room.facility_id, Room.room_number), 'facility': lambda: (Facility.name,),
                             'asset': lambda: (Asset.asset_tag,)}[kind]())
    total = query.count()
    ready = only or building or kind == 'facility' or total <= 60  # do not draw a whole district by accident
    rows = [{**_describe_place(kind, place), 'svg': _qr_svg(url_for('routes.scan', kind=kind, place_id=place.id, _external=True))}
            for place in query.limit(LABEL_LIMIT)] if ready else []
    return render_template('labels.html', current_page_name='QR labels', rows=rows, total=total, limit=LABEL_LIMIT, ready=ready,
                           kind=kind, only=only, sites=sites, site=site, buildings=buildings, building=building,
                           large=request.args.get('size') == 'large', address=url_for('routes.index', _external=True))


# ****************** Technician workload *******************************
@routes_blueprint.route('/technician_workload')
@login_required
def technician_workload():
    """Who has what on which day, for a week or a single day, and the totals
    per technician below it."""
    is_staff()
    today = _today()
    view = 'day' if request.args.get('view') == 'day' else 'week'
    day = planner.parse_day(request.args.get('date'), today)
    first, last, before, after = planner.view_range(view, day)
    site_ids, site, sites = _site_filter()

    open_work = WorkOrder.query.filter(WorkOrder.status.in_(workflow.OPEN_STATUSES)).options(
        db.joinedload(WorkOrder.site), db.joinedload(WorkOrder.facility), db.joinedload(WorkOrder.room),
        db.joinedload(WorkOrder.assigned_to), db.joinedload(WorkOrder.priority))
    if site_ids is not None:
        open_work = open_work.filter(WorkOrder.site_id.in_(site_ids))
    open_work = open_work.join(Priority, WorkOrder.priority_id == Priority.id).order_by(Priority.sort_order, WorkOrder.id).all()

    crew = User.query.filter_by(role_id=3, status='Active')
    if site_ids is not None:
        crew = crew.filter(User.site_id.in_(site_ids))
    crew = crew.order_by(User.first_name, User.last_name).all()
    # Anyone else who holds open work gets a row too, or it would be invisible
    others = {wo.assigned_to for wo in open_work if wo.assigned_to and wo.assigned_to not in crew}

    grid, by_person = {}, {}
    for wo in open_work:
        by_person.setdefault(wo.assigned_to_id, []).append(wo)
        when = planner.planned_day(wo)
        # Late or undated work waits in the first column until someone plans it
        column = when if when and first <= when <= last else ('later' if when and when > last else 'waiting')
        grid.setdefault((wo.assigned_to_id or 0, column), []).append(planner.work_item(wo, today))

    def url(to_view, to_day):
        return url_for('routes.technician_workload', view=to_view, date=to_day.isoformat(), site=site)

    title = f"{first.strftime('%b %-d')} to {last.strftime('%b %-d, %Y')}" if view == 'week' else day.strftime('%A, %B %-d')
    return render_template('technician_workload.html', current_page_name='Technician workload',
        rows=costs.technician_workload(crew, by_person), people=[*crew, *sorted(others, key=lambda u: u.get_full_name())],
        grid=grid, days=[first + timedelta(days=n) for n in range((last - first).days + 1)], view=view, day=day, today=today,
        title=title, url=url, before=before, after=after, sites=sites, site=site, kinds=planner.KINDS,
        closures=planner.closures(first, last, site_ids), choices=_assignee_choices(_visible_site_ids())[1:])


# ****************** Meter readings *******************************
def _meter_form():
    form = _own_ids(MeterReadingForm(formdata=request.form if request.endpoint == 'routes.add_meter_reading' else None), 'meter')
    form.kind.choices = [(k, f'{k} ({unit})') for k, unit in METER_KINDS.items()]
    return form


def _meter_plans(meter):
    """Active schedules that follow this meter and know when they are due."""
    return MaintenanceSchedule.query.join(MaintenancePlan).filter(
        MaintenanceSchedule.asset_id == meter.asset_id, MaintenancePlan.is_active.is_(True),
        MaintenancePlan.meter_kind == meter.kind, MaintenanceSchedule.next_meter_value.isnot(None)).all()


@routes_blueprint.route('/add_meter_reading/<int:asset_id>', methods=['POST'])
@login_required
def add_meter_reading(asset_id):
    is_staff()
    asset = Asset.query.get_or_404(asset_id)
    if not can_access_site(asset.site_id):
        abort(403)
    back = redirect(url_for('routes.scan', kind='asset', place_id=asset.id) if request.form.get('from_scan')
                    else url_for('routes.edit_asset', asset_id=asset.id, _anchor='assetmeters'))
    form = _meter_form()
    if not form.validate_on_submit():
        flash('Enter the number the meter shows.', 'danger')
        return back
    meter = AssetMeter.query.filter_by(asset_id=asset.id, kind=form.kind.data).with_for_update().first()
    value, restart = form.value.data, form.is_reset.data
    if meter and meter.value is not None and value < meter.value and not restart:
        flash(f'The last reading was {stock.number(meter.value)} {meter.unit}, and a meter only counts up. '
              'If it was replaced or started over, tick that box.', 'danger')
        return back
    if meter is None:
        meter = AssetMeter(asset_id=asset.id, kind=form.kind.data)
        db.session.add(meter)
        db.session.flush()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.add(MeterReading(meter_id=meter.id, value=value, is_reset=restart, note=form.note.data or None,
                                user_id=current_user.id, read_at=now))
    meter.value, meter.read_at = value, now
    db.session.flush()
    created = pm.check_meter(meter, _today(), current_user, restart=restart)
    db.session.commit()
    db.session.expire(meter, ['readings'])
    for wo in created:
        send_work_order_notification('created', wo)
    flash(f'{meter.kind} saved: {stock.number(value)} {meter.unit}.', 'success')
    if created:
        flash(f"Maintenance is due. {', '.join(wo.wo_number for wo in created)} created.", 'warning')
    return back


@routes_blueprint.route('/delete_meter_reading/<int:reading_id>', methods=['POST'])
@login_required
def delete_meter_reading(reading_id):
    """Take back a mistyped reading. Only the latest, so the count stays in order."""
    is_admin()
    reading = MeterReading.query.get_or_404(reading_id)
    meter = reading.meter
    back = redirect(url_for('routes.edit_asset', asset_id=meter.asset_id, _anchor='assetmeters'))
    newest = MeterReading.query.filter_by(meter_id=meter.id).order_by(MeterReading.id.desc()).limit(2).all()
    if newest[0].id != reading.id:
        flash('Only the latest reading can be removed.', 'danger')
        return back
    db.session.delete(reading)
    before = newest[1] if len(newest) > 1 else None
    if before:
        meter.value, meter.read_at = before.value, before.read_at
    else:
        db.session.delete(meter)
    db.session.commit()
    flash('Reading removed. A work order it created stays; cancel it if it is not needed.', 'warning')
    return back
