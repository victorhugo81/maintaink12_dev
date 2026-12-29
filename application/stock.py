"""
Parts in stock. Every change goes through change(), which locks the row,
refuses to go below zero and writes a StockMovement, so the history always
adds up to the number on the shelf. Nothing here commits.
"""
from decimal import Decimal

RECEIVED, USED, RETURNED, COUNTED, MOVED = 'Received', 'Used', 'Returned', 'Counted', 'Moved'


def number(value):
    """12.50 -> '12.5', 24.00 -> '24'"""
    return f'{float(value or 0):,.2f}'.rstrip('0').rstrip('.')


def in_units(quantity, part):
    """'24', or '24 ft' for parts not counted one by one"""
    return number(quantity) if part.unit.lower() == 'each' else f'{number(quantity)} {part.unit}'


class StockError(Exception):
    """The change is not possible; the text is for the person who asked."""


def _row(part_id, location_id):
    """The PartStock row, locked until the end of the transaction so two
    people cannot take the same last part. Created on first use."""
    from main import db
    from application.models import PartStock
    found = PartStock.query.filter_by(part_id=part_id, location_id=location_id)
    row = found.populate_existing().with_for_update().first()
    if row is None:
        row = PartStock(part_id=part_id, location_id=location_id, quantity=0, min_level=0)
        db.session.add(row)
        db.session.flush()
    return row


def change(part, location, amount, reason, user, work_order=None, note=None):
    """Add `amount` (negative to take away). Returns the PartStock row."""
    from main import db
    from application.models import StockMovement
    amount = Decimal(amount)
    row = _row(part.id, location.id)
    balance = (row.quantity or 0) + amount
    if balance < 0:
        raise StockError(f'{location.name} has only {in_units(row.quantity, part)} of {part.name}.')
    was_low = row.is_low
    row.quantity = balance
    db.session.add(StockMovement(part_id=part.id, location_id=location.id, change=amount, balance=balance,
                                 reason=reason, work_order_id=work_order.id if work_order else None,
                                 note=note or None, user_id=user.id if user else None))
    db.session.flush()
    if row.is_low and not was_low:
        from application.notifications import notify_low_stock
        notify_low_stock(row)
    return row


def count(part, location, counted, user, note=None):
    """Set the stock to what is really there; the history gets the difference."""
    row = _row(part.id, location.id)
    return change(part, location, Decimal(counted) - (row.quantity or 0), COUNTED, user, note=note)


def move(part, source, target, amount, user, note=None):
    if source.id == target.id:
        raise StockError('Choose a different place to move it to.')
    change(part, source, -Decimal(amount), MOVED, user, note=f'To {target.name}' + (f'. {note}' if note else ''))
    return change(part, target, amount, MOVED, user, note=f'From {source.name}' + (f'. {note}' if note else ''))


def use(work_order, row, quantity, user):
    """Take a part for a work order: stock goes down, and a material entry at
    today's cost feeds the work order's costs as any other material does."""
    from main import db
    from application import costs
    from application.models import WorkOrderMaterial
    part, location = row.part, row.location
    change(part, location, -Decimal(quantity), USED, user, work_order=work_order)
    entry = WorkOrderMaterial(work_order_id=work_order.id, description=part.name, quantity=quantity,
                              unit_cost=part.unit_cost or 0, vendor_id=part.vendor_id, part_id=part.id,
                              stock_location_id=location.id, created_by_id=user.id)
    db.session.add(entry)
    db.session.flush()
    costs.refresh_cost_record(work_order)
    return entry


def put_back(material, user):
    """Undo use() when a material entry is removed. False for free-text ones."""
    if not (material.part and material.stock_location):
        return False
    change(material.part, material.stock_location, material.quantity, RETURNED, user, work_order=material.work_order)
    return True


def visible_locations(site_ids):
    """Active places for these sites, plus those the whole district shares."""
    from main import db
    from application.models import StockLocation
    q = StockLocation.query.filter(StockLocation.is_active.is_(True))
    if site_ids is not None:
        q = q.filter(db.or_(StockLocation.site_id.is_(None), StockLocation.site_id.in_(site_ids)))
    return q.order_by(StockLocation.name).all()


def available(work_order):
    """Stock that can go to a work order: at its site, or shared."""
    from main import db
    from application.models import Part, PartStock, StockLocation
    return PartStock.query.join(PartStock.part).join(PartStock.location).filter(
        Part.is_active.is_(True), StockLocation.is_active.is_(True), PartStock.quantity > 0,
        db.or_(StockLocation.site_id.is_(None), StockLocation.site_id == work_order.site_id)).options(
        db.contains_eager(PartStock.part), db.contains_eager(PartStock.location)).order_by(Part.name, StockLocation.name).all()


def choices_for(work_order):
    return [(row.id, f'{row.part.name} ({row.part.part_number}), {row.location.name}: {number(row.quantity)} left')
            for row in available(work_order)]
