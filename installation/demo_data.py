"""
Fill a set-up site with invented schools, people and work, to try the app out.

    docker compose exec -T web python - < installation/demo_data.py   # Docker
    uv run python installation/demo_data.py                           # without Docker

Only adds rows, in one transaction, and refuses to run twice. There is no undo,
so back up first and do not run it on a site that holds real work.
"""
import os
import random
import secrets
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.getcwd())

from werkzeug.security import generate_password_hash  # noqa: E402

from main import create_app, db  # noqa: E402
from application import costs, pm  # noqa: E402
from application.models import (  # noqa: E402
    Asset, AssetType, Category, Facility, Inspection, InspectionCycle, InspectionResult, InspectionTemplate,
    MaintenancePlan, Priority, Project, ProjectTask, Room, Site, User, Vendor, WorkOrder, WorkOrderComment,
    WorkOrderLabor, WorkOrderMaterial, WorkOrderStatusHistory)
from application.utils import hash_email  # noqa: E402

SITES = [('Lincoln Elementary', 'LE', 'Elementary'), ('Washington Middle', 'WM', 'Middle'), ('Roosevelt High', 'RH', 'High')]
# example.com is reserved, so these addresses can never reach a real person
PEOPLE = [('Morgan', 'Lee', 2, 0), ('Alex', 'Rivera', 3, 0), ('Sam', 'Chen', 3, 1), ('Jordan', 'Patel', 3, 2),
          ('Casey', 'Brooks', 4, 0), ('Riley', 'Nguyen', 4, 1)]
JOBS = [('AC not cooling in classroom', 'HVAC'), ('Leaking faucet in restroom', 'Plumbing'),
        ('Flickering hallway lights', 'Lighting'), ('Door closer broken', 'Doors & Locks'),
        ('Outlet not working', 'Electrical'), ('Replace damaged ceiling tiles', 'General Maintenance'),
        ('Sprinkler head broken', 'Irrigation'), ('Roof leak near library', 'Roofing'),
        ('Swing chain needs replacing', 'Playground'), ('Repaint handrail', 'Painting'),
        ('Clogged floor drain', 'Plumbing'), ('Thermostat reads wrong temperature', 'HVAC')]
ASSETS = [('Rooftop HVAC Unit', 15, 8500), ('Boiler', 25, 18000), ('Water Heater', 12, 2400), ('Exhaust Fan', 10, 900)]


def email_for(first, last):
    return f'{first}.{last}@example.com'.lower()


def label_for(score):
    return 'Excellent' if score >= 90 else 'Good' if score >= 70 else 'Fair' if score >= 50 else 'Poor'


def add(row):
    db.session.add(row)
    db.session.flush()
    return row


def build(password):
    rng = random.Random(7)
    now, today = datetime.now(timezone.utc).replace(tzinfo=None), date.today()
    sites = [add(Site(site_name=n, site_acronyms=a, site_code=f'DEMO{i}', site_cds=f'DEMO-{i}',
                      site_address=f'{i}00 School St', site_type=t)) for i, (n, a, t) in enumerate(SITES, 1)]
    users = []
    hashed = generate_password_hash(password)
    for first, last, role, site in PEOPLE:
        user = User(first_name=first, last_name=last, status='Active', password=hashed, must_change_password=False,
                    role_id=role, site_id=sites[site].id)
        user.email = email_for(first, last)
        users.append(add(user))
    specialist, techs, staff = users[0], users[1:4], users[4:]
    priority = {p.name: p.id for p in Priority.query}
    category = {c.name: c.id for c in Category.query}

    facilities, rooms, assets = [], {}, {}
    types = {}
    for name, life, _ in ASSETS:
        types[name] = AssetType.query.filter_by(name=name).first() or add(AssetType(name=name, expected_life_years=life))
    for i, site in enumerate(sites):
        for building in ('Main Building', 'Gymnasium'):
            f = add(Facility(site_id=site.id, name=f'{site.site_name.split()[0]} {building}', facility_type='School',
                             year_built=1985 + i * 8, square_footage=42000 if building == 'Main Building' else 12000))
            facilities.append(f)
            rooms[f.id] = [add(Room(site_id=site.id, facility_id=f.id, room_number=str(101 + k), room_type='Classroom'))
                           for k in range(6)]
            assets[f.id] = []
            for name, life, cost in ASSETS:
                score = rng.choice([95, 88, 82, 76, 70, 58, 45])
                assets[f.id].append(add(Asset(
                    site_id=site.id, facility_id=f.id, asset_type_id=types[name].id, name=name,
                    asset_tag=f'DEMO-{len(facilities):02d}{len(assets[f.id]) + 1:02d}', install_date=date(2012 + rng.randrange(11), 6, 1),
                    purchase_cost=cost, expected_life_years=life, condition_score=score, condition_label=label_for(score))))
    vendors = [add(Vendor(name=n, contact_name=c, email=f'{e}@example.com', phone='555-0100',
                          contract_end_date=today + timedelta(days=d)))
               for n, c, e, d in (('Valley Mechanical (demo)', 'Pat Gomez', 'valley', 40),
                                  ('Bright Roofing (demo)', 'Lou Adams', 'bright', 300))]

    def tech_for(site_id):
        return next(t for t in techs if t.site_id == site_id)

    # A year of requests: older ones mostly finished, recent ones mostly not
    for n in range(120):
        title, cat = JOBS[(n * 5) % len(JOBS)]
        f = rng.choice(facilities)
        age = int(330 * (1 - n / 120) ** 1.2)
        created = now - timedelta(days=age, hours=rng.randint(1, 9))
        done = rng.random() < (.96 if age > 30 else .35 if age > 4 else 0)
        status = 'Completed' if done else rng.choice(['Open', 'Open', 'In Progress', 'Waiting for Parts', 'Waiting for Vendor'])
        tech = tech_for(f.site_id)
        requester = staff[n % 2]
        wo = WorkOrder(site_id=f.site_id, facility_id=f.id, room_id=rng.choice(rooms[f.id]).id, title=title,
                       description=f'{title}. Please take a look when you can.', source='Request', status=status,
                       priority_id=priority[rng.choice(['High', 'Medium', 'Medium', 'Low', 'Critical'])],
                       category_id=category[cat], requester_id=requester.id, created_by_id=requester.id, created_at=created,
                       due_date=today if n in (111, 115) else (created + timedelta(days=9)).date(),
                       assigned_to_id=None if status == 'Open' and rng.random() < .6 else tech.id,
                       vendor_id=vendors[0].id if status == 'Waiting for Vendor' else None,
                       asset_id=assets[f.id][0].id if cat == 'HVAC' else None)
        if status != 'Open':
            wo.started_at = min(created + timedelta(hours=rng.randint(4, 30)), now)
        add(wo).assign_number()
        history = [(None, 'Open', created, requester, 'Created (Request)')]
        if status != 'Open':
            history.append(('Open', 'In Progress', wo.started_at, tech, None))
            db.session.add(WorkOrderComment(work_order_id=wo.id, user_id=tech.id, content='Checked it. Working on it now.',
                                            created_at=wo.started_at))
        if status.startswith('Waiting'):
            history.append(('In Progress', status, min(wo.started_at + timedelta(hours=5), now), tech, 'Waiting to hear back'))
        if done:
            wo.completed_at = min(now, created + timedelta(days=rng.randint(2, 11)))
            wo.resolution = 'Repaired and tested.'
            history.append(('In Progress', 'Completed', wo.completed_at, tech, None))
            db.session.add(WorkOrderLabor(work_order_id=wo.id, technician_id=tech.id, labor_hours=rng.choice([1, 1.5, 2, 4]),
                                          labor_type='Regular', hourly_rate=42, created_by_id=tech.id))
            db.session.add(WorkOrderMaterial(work_order_id=wo.id, description='Parts and supplies', quantity=1,
                                             unit_cost=rng.randint(15, 320), created_by_id=tech.id))
        for old, new, at, who, note in history:
            db.session.add(WorkOrderStatusHistory(work_order_id=wo.id, from_status=old, to_status=new, changed_at=at,
                                                  changed_by_id=who.id, note=note))
        db.session.flush()
        if done:
            costs.refresh_cost_record(wo)

    # Start dates in the future: the nightly job must not create overdue work
    for k, (name, asset, frequency) in enumerate((('Change HVAC filters', 0, 'Quarterly'), ('Boiler safety check', 1, 'Annual'),
                                                  ('Flush water heater', 2, 'Annual'))):
        for f in facilities[::2]:
            plan = add(MaintenancePlan(name=f'{name} - {f.name}', asset_id=assets[f.id][asset].id, frequency=frequency,
                                       start_date=today + timedelta(days=5 + 12 * k), category_id=category['HVAC'],
                                       priority_id=priority['Medium'], assigned_to_id=tech_for(f.site_id).id))
            pm._ensure_schedules(plan, today)

    template = InspectionTemplate.query.order_by(InspectionTemplate.id).first()
    if template:
        cycle = add(InspectionCycle(name='Demo walkthrough', start_date=today - timedelta(days=20),
                                    end_date=today + timedelta(days=40), is_active=InspectionCycle.query.filter_by(is_active=True).first() is None))
        for f in facilities:
            for k, room in enumerate(rooms[f.id]):
                finished = k < (6 if f is facilities[0] else 3 if f.site_id != sites[2].id else 0)
                inspection = add(Inspection(template_id=template.id, cycle_id=cycle.id, site_id=f.site_id,
                                            room_id=room.id, due_date=today + timedelta(days=10 + k), inspector_id=tech_for(f.site_id).id,
                                            status='Completed' if finished else 'Scheduled',
                                            completed_at=now - timedelta(days=k + 1) if finished else None))
                if finished:
                    for item in template.items:
                        db.session.add(InspectionResult(inspection_id=inspection.id, inspection_item_id=item.id,
                                                        result=rng.choice(['Pass'] * 8 + ['Needs Attention', 'Fail'])))

    for site, name, status, budget, tasks in (
            (sites[0], 'Lincoln roof replacement', 'In Progress', 240000,
             [('Remove old membrane', 'Completed', 100), ('Install insulation', 'In Progress', 40), ('Final inspection', 'Not Started', 0)]),
            (sites[2], 'Roosevelt gym lighting upgrade', 'Planning', 65000,
             [('Get three quotes', 'In Progress', 60), ('Order fixtures', 'Not Started', 0)])):
        project = add(Project(site_id=site.id, name=name, status=status, budget=budget, start_date=today - timedelta(days=45),
                              target_end_date=today + timedelta(days=90)))
        for order, (task, state, percent) in enumerate(tasks):
            db.session.add(ProjectTask(project_id=project.id, name=task, status=state, percent_complete=percent,
                                       sort_order=order, due_date=today + timedelta(days=15 * (order + 1)), assigned_to_id=specialist.id))


def main():
    app = create_app()
    with app.app_context():
        if not Priority.query.first() or not User.query.first():
            sys.exit('Run installation/seed_data.py first; this only adds to a site that is set up.')
        known = User.query.filter_by(email_hash=hash_email(email_for(*PEOPLE[0][:2]), app.config['SECRET_KEY'])).first()
        if known or Site.query.filter(Site.site_name.in_([s[0] for s in SITES])).first():
            sys.exit('Demo data is already here (or a school has the same name). Nothing was changed.')
        password = f'Demo-{secrets.token_hex(4)}-A1!'
        build(password)
        db.session.commit()
        print('Added 3 schools, 6 people, 120 work orders and more. Everyone signs in with:', password)
        roles = {2: 'Specialist', 3: 'Technician', 4: 'Staff'}
        for first, last, role, site in PEOPLE:
            print(f'  {roles[role]:<11} {email_for(first, last):<26} {SITES[site][0]}')


main()
