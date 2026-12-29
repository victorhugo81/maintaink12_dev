"""
The work timer. One per person: starting a job while another is running first
logs the time on the other. Time becomes a normal WorkOrderLabor entry, so
costs, reports and the work order page need no knowledge of timers.
"""
from datetime import datetime, timezone
from decimal import Decimal

from application import costs

MIN_SECONDS = 30       # a tap by mistake is not work
LONG_HOURS = 12        # probably forgotten; logged, but the person is told


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def running(user):
    from application.models import WorkTimer
    return WorkTimer.query.filter_by(user_id=user.id).first()


def start(work_order, user, now=None):
    """Start timing. Returns the labor entry of the job that was running, if any."""
    from main import db
    from application.models import WorkTimer
    timer = running(user)
    if timer and timer.work_order_id == work_order.id:
        return None
    entry = stop(user, now=now)
    db.session.add(WorkTimer(user_id=user.id, work_order_id=work_order.id, started_at=now or _now()))
    db.session.flush()
    return entry


def stop(user, note=None, now=None):
    """Stop the person's timer and log the time. None if nothing was running
    or it ran too short to count. Does not commit."""
    from main import db
    from application.models import WorkOrderLabor
    timer = running(user)
    if timer is None:
        return None
    now = now or _now()
    seconds = (now - timer.started_at).total_seconds()
    work_order, started = timer.work_order, timer.started_at
    db.session.delete(timer)
    db.session.flush()
    if seconds < MIN_SECONDS:
        return None
    hours = max(Decimal(str(round(seconds / 3600, 2))), Decimal('0.01'))
    entry = WorkOrderLabor(work_order_id=work_order.id, technician_id=user.id, start_time=started, end_time=now,
                           labor_hours=min(hours, Decimal('9999')), labor_type='Regular', notes=note or 'Timer',
                           created_by_id=user.id)
    db.session.add(entry)
    db.session.flush()
    costs.refresh_cost_record(work_order)
    return entry


def describe(hours):
    """1.25 -> '1 h 15 min'"""
    minutes = max(1, round(float(hours) * 60))
    return f'{minutes // 60} h {minutes % 60} min' if minutes >= 60 else f'{minutes} min'
