"""
What is planned on which day: work orders, preventive maintenance, inspections
and project tasks as one list of plain dicts, for the calendar and the
workload view. No request context, like pm.py and costs.py: the caller passes
the sites the user may see.

A work order sits on its scheduled date, or on its due date until someone
schedules it. Moving one sets the scheduled date and never touches the due
date, so a deadline cannot be lost by dragging.
"""
from datetime import date, timedelta

from application import pm, workflow

KINDS = {'work': ('Work orders', 'build'), 'pm': ('Preventive maintenance', 'event_repeat'),
         'inspection': ('Inspections', 'checklist'), 'task': ('Project tasks', 'construction')}
VIEWS = ('month', 'week', 'day')
LIMIT = 2000


def week_start(day):
    """Weeks run Sunday to Saturday."""
    return day - timedelta(days=(day.weekday() + 1) % 7)


def view_range(view, day):
    """(first, last, previous anchor, next anchor) for the days on screen."""
    if view == 'day':
        return day, day, day - timedelta(days=1), day + timedelta(days=1)
    if view == 'week':
        first = week_start(day)
        return first, first + timedelta(days=6), day - timedelta(days=7), day + timedelta(days=7)
    first = day.replace(day=1)
    last = (first + timedelta(days=32)).replace(day=1) - timedelta(days=1)
    return week_start(first), week_start(last) + timedelta(days=6), first - timedelta(days=1), last + timedelta(days=1)


def parse_day(raw, default):
    try:
        day = date.fromisoformat(raw or '')
    except ValueError:
        return default
    return day if 2000 <= day.year <= 2100 else default


def planned_day(wo):
    return wo.scheduled_date or wo.due_date


def _place(wo):
    if not wo.facility:
        return wo.site.site_name
    return f'{wo.facility.name}, room {wo.room.room_number}' if wo.room else wo.facility.name


def work_item(wo, today):
    is_open = wo.status in workflow.OPEN_STATUSES
    return {'kind': 'work', 'id': wo.id, 'day': planned_day(wo), 'title': wo.title, 'number': wo.wo_number,
            'where': _place(wo), 'person': wo.assigned_to, 'state': wo.status, 'priority': wo.priority,
            'done': not is_open, 'late': bool(is_open and wo.due_date and wo.due_date < today), 'due': wo.due_date,
            'endpoint': 'routes.edit_work_order', 'params': {'work_order_id': wo.id}, 'movable': is_open}


def _work(first, last, site_ids, person_id, today):
    from main import db
    from application.models import WorkOrder
    day = db.func.coalesce(WorkOrder.scheduled_date, WorkOrder.due_date)
    q = WorkOrder.query.filter(day.between(first, last), WorkOrder.status != workflow.CANCELLED)
    if site_ids is not None:
        q = q.filter(WorkOrder.site_id.in_(site_ids))
    if person_id:
        q = q.filter(WorkOrder.assigned_to_id == person_id)
    q = q.options(*(db.joinedload(getattr(WorkOrder, name))
                    for name in ('site', 'facility', 'room', 'assigned_to', 'priority')))
    return [work_item(wo, today) for wo in q.order_by(day, WorkOrder.id).limit(LIMIT)]


def _maintenance(first, last, site_ids, person_id, today, admin):
    from main import db
    from application.models import Asset, MaintenancePlan, MaintenanceSchedule
    q = MaintenanceSchedule.query.join(MaintenanceSchedule.plan).join(Asset, MaintenanceSchedule.asset_id == Asset.id).filter(
        MaintenancePlan.is_active.is_(True), Asset.is_active.is_(True), MaintenanceSchedule.next_due_date <= last)
    if site_ids is not None:
        q = q.filter(Asset.site_id.in_(site_ids))
    if person_id:
        q = q.filter(MaintenancePlan.assigned_to_id == person_id)
    items = []
    for sched in q.options(db.contains_eager(MaintenanceSchedule.plan)):
        # The stored date is the next one; later ones follow from the plan's frequency
        day, repeat = sched.next_due_date, False
        while day <= last and len(items) < LIMIT:
            if day >= first:
                items.append({'kind': 'pm', 'id': sched.id, 'day': day, 'title': sched.plan.name,
                              'number': sched.asset.asset_tag, 'where': sched.asset.facility.name,
                              'person': sched.plan.assigned_to, 'state': 'Repeats' if repeat else 'Next due',
                              'done': False, 'late': day < today, 'endpoint': 'routes.edit_asset',
                              'params': {'asset_id': sched.asset_id}, 'movable': admin and not repeat})
            day, repeat = pm.next_due_after(day, sched.plan), True
    return items


def _inspections(first, last, site_ids, person_id):
    from main import db
    from application.models import Inspection
    q = Inspection.query.filter(Inspection.due_date.between(first, last))
    if site_ids is not None:
        q = q.filter(Inspection.site_id.in_(site_ids))
    if person_id:
        q = q.filter(Inspection.inspector_id == person_id)
    # A facilities audit makes one inspection per room; show those as one entry
    groups = {}
    q = q.options(db.joinedload(Inspection.template), db.joinedload(Inspection.room), db.joinedload(Inspection.inspector))
    for insp in q.order_by(Inspection.due_date, Inspection.id).limit(LIMIT):
        key = (insp.due_date, insp.cycle_id, insp.template_id, insp.room.facility_id) if insp.cycle_id and insp.room_id else insp.id
        groups.setdefault(key, []).append(insp)
    items = []
    for rows in groups.values():
        insp, left = rows[0], sum(1 for r in rows if r.status != 'Completed')
        item = {'kind': 'inspection', 'id': insp.id, 'day': insp.due_date, 'title': insp.template.name, 'number': '',
                'where': insp.target_label, 'person': insp.inspector, 'state': insp.status, 'done': not left,
                'late': False, 'endpoint': 'routes.edit_inspection', 'params': {'inspection_id': insp.id},
                'movable': bool(left)}
        if len(rows) > 1:
            item.update(where=f'{insp.room.facility.name}: {len(rows)} rooms, {left} left', movable=False,
                        state='Facilities audit', endpoint='routes.inspections', params={})
        items.append(item)
    return items


def _tasks(first, last, site_ids, person_id, today, admin):
    from application.models import Project, ProjectTask
    q = ProjectTask.query.join(Project, ProjectTask.project_id == Project.id).filter(
        ProjectTask.due_date.between(first, last), Project.status != 'Cancelled')
    if site_ids is not None:
        q = q.filter(Project.site_id.in_(site_ids))
    if person_id:
        q = q.filter(ProjectTask.assigned_to_id == person_id)
    return [{'kind': 'task', 'id': t.id, 'day': t.due_date, 'title': t.name, 'number': '', 'where': t.project.name,
             'person': t.assigned_to, 'state': t.status, 'done': t.status == 'Completed',
             'late': t.status != 'Completed' and t.due_date < today, 'endpoint': 'routes.edit_project',
             'params': {'project_id': t.project_id, 'tab': 'tasks'}, 'movable': admin and t.status != 'Completed'}
            for t in q.order_by(ProjectTask.due_date, ProjectTask.id).limit(LIMIT)]


def collect(first, last, today, site_ids=None, person_id=None, kinds=tuple(KINDS), admin=False):
    """Everything planned from `first` to `last`, unfinished work first within a day."""
    items = []
    if 'work' in kinds:
        items += _work(first, last, site_ids, person_id, today)
    if 'pm' in kinds:
        items += _maintenance(first, last, site_ids, person_id, today, admin)
    if 'inspection' in kinds:
        items += _inspections(first, last, site_ids, person_id)
    if 'task' in kinds:
        items += _tasks(first, last, site_ids, person_id, today, admin)
    return sorted(items, key=lambda i: (i['day'], i['done']))


def closures(first, last, site_ids=None):
    """{day: [SchoolClosure, ...]} for the closures that touch these days."""
    from main import db
    from application.models import SchoolClosure
    q = SchoolClosure.query.filter(SchoolClosure.start_date <= last, SchoolClosure.end_date >= first)
    if site_ids is not None:
        q = q.filter(db.or_(SchoolClosure.site_id.is_(None), SchoolClosure.site_id.in_(site_ids)))
    days = {}
    for closure in q.order_by(SchoolClosure.start_date, SchoolClosure.id):
        day = max(closure.start_date, first)
        while day <= min(closure.end_date, last):
            days.setdefault(day, []).append(closure)
            day += timedelta(days=1)
    return days
