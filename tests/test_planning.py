"""
Calendar, school breaks and My work: what each person sees, what may be moved
and by whom, and that the timer ends up as an ordinary labor entry.

Uses two sites of its own. Each test signs in one person only: Flask-Login
remembers the first one for as long as the shared test context lives.
"""
import io
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from application import planner, timers

TODAY = datetime.now(timezone.utc).date()


def person(app, email, role_id, site_id):
    from application.models import User
    from application.utils import hash_email
    from main import db
    user = User.query.filter_by(email_hash=hash_email(email, app.config['SECRET_KEY'])).first()
    if user is None:
        user = User(first_name='Tool', last_name=email.split('@')[0], status='Active', password='x',
                    must_change_password=False, failed_login_attempts=0, role_id=role_id, site_id=site_id)
        user.email = email
        db.session.add(user)
        db.session.commit()
    return user.id


@pytest.fixture(scope='module')
def place(app):
    """Two sites with a building, a room and an asset each, and one person per role."""
    with app.app_context():
        from application.models import Asset, AssetType, Facility, Room, Site
        from main import db
        kind = AssetType(name='Planning Unit')
        db.session.add(kind)
        out = {}
        for key, name in (('here', 'Planning Here'), ('there', 'Planning There')):
            site = Site(site_name=name, site_acronyms=key[:2].upper(), site_code=f'PL{key}', site_cds=f'PL-{key}',
                        site_address='1 Test St', site_type='Elementary')
            db.session.add(site)
            db.session.flush()
            facility = Facility(site_id=site.id, name=f'{name} Hall')
            db.session.add(facility)
            db.session.flush()
            room = Room(site_id=site.id, facility_id=facility.id, room_number='P1')
            db.session.add(room)
            db.session.flush()
            asset = Asset(site_id=site.id, facility_id=facility.id, room_id=room.id, asset_type_id=kind.id,
                          asset_tag=f'PL-{key}', name='Boiler')
            db.session.add(asset)
            db.session.flush()
            out[key] = {'site': site.id, 'facility': facility.id, 'room': room.id, 'asset': asset.id}
        db.session.commit()
        here = out['here']['site']
        out['spec'] = person(app, 'pl-spec@test.com', 2, here)
        out['tech'] = person(app, 'pl-tech@test.com', 3, here)
        out['mate'] = person(app, 'pl-mate@test.com', 3, here)
        out['staff'] = person(app, 'pl-staff@test.com', 4, here)
        return out


@pytest.fixture()
def login(app):
    def _login(user_id):
        client = app.test_client()
        with client.session_transaction() as sess:
            sess['_user_id'] = str(user_id)
            sess['_fresh'] = True
        return client
    return _login


def work(place, title, site='here', **fields):
    from application.models import Category, Priority, WorkOrder
    from main import db
    spot = place[site]
    wo = WorkOrder(**{**dict(site_id=spot['site'], facility_id=spot['facility'], room_id=spot['room'], title=title,
                             status='Open', source='Manual', category_id=Category.query.first().id,
                             priority_id=Priority.query.filter_by(name='Medium').one().id), **fields})
    db.session.add(wo)
    db.session.flush()
    wo.assign_number()
    db.session.commit()
    return wo.id


def get(model, row_id):
    from main import db
    db.session.expire_all()
    return db.session.get(model, row_id)


def plan(place, site='here', **fields):
    from application.models import Category, MaintenancePlan, MaintenanceSchedule, Priority
    from main import db
    row = MaintenancePlan(**{**dict(name='PL filter change', asset_id=place[site]['asset'], frequency='Weekly',
                                    category_id=Category.query.first().id, priority_id=Priority.query.first().id), **fields})
    db.session.add(row)
    db.session.flush()
    schedule = MaintenanceSchedule(maintenance_plan_id=row.id, asset_id=place[site]['asset'], next_due_date=date(2031, 3, 5))
    db.session.add(schedule)
    db.session.commit()
    return row.id, schedule.id


def inspection(place, site='here', **fields):
    from application.models import Category, Inspection, InspectionTemplate, Priority
    from main import db
    template = InspectionTemplate.query.filter_by(name='PL walk').first()
    if template is None:
        template = InspectionTemplate(name='PL walk', category_id=Category.query.first().id, priority_id=Priority.query.first().id)
        db.session.add(template)
        db.session.flush()
    row = Inspection(**{**dict(template_id=template.id, site_id=place[site]['site'], room_id=place[site]['room'],
                               due_date=date(2031, 3, 6), status='Scheduled'), **fields})
    db.session.add(row)
    db.session.commit()
    return row.id


def task(place, site='here'):
    from application.models import Project, ProjectTask
    from main import db
    project = Project(site_id=place[site]['site'], name=f'PL roof {site}', status='In Progress')
    db.session.add(project)
    db.session.flush()
    row = ProjectTask(project_id=project.id, name=f'PL order steel {site}', start_date=date(2031, 3, 3), due_date=date(2031, 3, 7))
    db.session.add(row)
    db.session.commit()
    return row.id


def titles(response):
    assert response.status_code == 200
    return re.findall(r'data-title="([^"]*)"', response.get_data(as_text=True))


class TestDates:
    def test_month_is_whole_weeks_from_sunday(self):
        first, last, before, after = planner.view_range('month', date(2026, 12, 29))
        assert (first, last) == (date(2026, 11, 29), date(2027, 1, 2))
        assert (before, after) == (date(2026, 11, 30), date(2027, 1, 1))

    def test_week_and_day(self):
        assert planner.view_range('week', date(2026, 12, 27))[:2] == (date(2026, 12, 27), date(2027, 1, 2))
        assert planner.view_range('day', date(2027, 1, 1))[2:] == (date(2026, 12, 31), date(2027, 1, 2))

    @pytest.mark.parametrize('raw', [None, '', 'soon', '2026-02-30', '0001-01-01', '9999-12-31'])
    def test_bad_dates_fall_back(self, raw):
        assert planner.parse_day(raw, TODAY) == TODAY


class TestCalendar:
    def test_shows_the_four_kinds_on_their_days(self, app, place, login):
        with app.app_context():
            work(place, 'PL paint gym', due_date=date(2031, 3, 4))
            plan(place), inspection(place), task(place)
        page = login(place['spec']).get('/calendar?date=2031-03-15')
        found = titles(page)
        assert {'PL paint gym', 'PL walk', 'PL order steel here'} <= set(found)
        # Weekly from March 5: the 5th, 12th, 19th, 26th and, in the last row, April 2
        assert found.count('PL filter change') == 5

    def test_scheduled_date_wins_over_due_date(self, app, place, login):
        with app.app_context():
            work(place, 'PL both dates', scheduled_date=date(2031, 5, 6), due_date=date(2031, 5, 20))
        client = login(place['spec'])
        assert 'PL both dates' in titles(client.get('/calendar?view=day&date=2031-05-06'))
        assert 'PL both dates' not in titles(client.get('/calendar?view=day&date=2031-05-20'))

    def test_filters(self, app, place, login):
        with app.app_context():
            work(place, 'PL mine', due_date=date(2031, 6, 3), assigned_to_id=place['tech'])
            work(place, 'PL elsewhere', site='there', due_date=date(2031, 6, 3))
            inspection(place, due_date=date(2031, 6, 3))
        client, base = login(place['spec']), '/calendar?view=day&date=2031-06-03'
        assert set(titles(client.get(base))) == {'PL mine', 'PL elsewhere', 'PL walk'}
        assert titles(client.get(f'{base}&site={place["there"]["site"]}')) == ['PL elsewhere']
        assert titles(client.get(f'{base}&person={place["tech"]}')) == ['PL mine']
        assert titles(client.get(f'{base}&type=inspection')) == ['PL walk']

    def test_technician_stays_on_their_site_whatever_the_address_says(self, app, place, login):
        with app.app_context():
            work(place, 'PL tech here', due_date=date(2031, 7, 1))
            work(place, 'PL tech there', site='there', due_date=date(2031, 7, 1))
            plan(place, 'there'), inspection(place, 'there', due_date=date(2031, 7, 1)), task(place, 'there')
        for query in ('', f'&site={place["there"]["site"]}'):
            assert titles(login(place['tech']).get(f'/calendar?view=day&date=2031-07-01{query}')) == ['PL tech here']

    def test_facilities_audit_is_one_entry(self, app, place, login):
        from application.models import InspectionCycle, Room
        from main import db
        with app.app_context():
            cycle = InspectionCycle(name='PL cycle')
            db.session.add(cycle)
            rooms = [Room(site_id=place['here']['site'], facility_id=place['here']['facility'], room_number=f'A{n}') for n in range(3)]
            db.session.add_all(rooms)
            db.session.commit()
            for room in rooms:
                inspection(place, room_id=room.id, cycle_id=cycle.id, due_date=date(2031, 8, 5))
        page = login(place['spec']).get('/calendar?view=day&date=2031-08-05')
        assert titles(page) == ['PL walk'] and '3 rooms, 3 left' in page.get_data(as_text=True)

    @pytest.mark.parametrize('query', ['view=year', 'date=x', 'person=x&site=x', 'type=x', 'view=week&date=2100-12-31'])
    def test_odd_addresses(self, place, login, query):
        assert login(place['spec']).get(f'/calendar?{query}').status_code == 200

    def test_requesters_have_no_calendar(self, place, login):
        client = login(place['staff'])
        assert client.get('/calendar').status_code == 403
        assert client.post('/plan/move', data={'kind': 'work', 'id': 1, 'date': '2031-01-01'}).status_code == 403


class TestMoving:
    def move(self, client, kind, row_id, day='2031-09-10', **more):
        return client.post('/plan/move', data={'kind': kind, 'id': row_id, 'date': day, 'back': 'view=week', **more})

    def test_work_order_gets_a_planned_day_and_keeps_its_due_date(self, app, place, login):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'PL move', due_date=date(2031, 9, 1), assigned_to_id=place['tech'])
        r = self.move(login(place['tech']), 'work', i)
        assert r.headers['Location'].endswith('/calendar?view=week')
        with app.app_context():
            wo = get(WorkOrder, i)
            assert (wo.scheduled_date, wo.due_date, wo.assigned_to_id) == (date(2031, 9, 10), date(2031, 9, 1), place['tech'])

    def test_not_at_another_site(self, app, place, login):
        with app.app_context():
            i, n = work(place, 'PL move there', site='there'), inspection(place, 'there')
        client = login(place['tech'])
        assert self.move(client, 'work', i).status_code == 403
        assert self.move(client, 'inspection', n).status_code == 403

    def test_finished_work_stays_put(self, app, place, login):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'PL move done', status='Completed', due_date=date(2031, 9, 1))
        self.move(login(place['spec']), 'work', i)
        with app.app_context():
            assert get(WorkOrder, i).scheduled_date is None

    def test_admin_moves_maintenance_tasks_and_inspections(self, app, place, admin_client):
        from application.models import Inspection, MaintenanceSchedule, ProjectTask
        with app.app_context():
            (_, s), n, t = plan(place), inspection(place), task(place)
        for kind, i in (('pm', s), ('inspection', n), ('task', t)):
            assert self.move(admin_client, kind, i).status_code == 302
        with app.app_context():
            assert get(MaintenanceSchedule, s).next_due_date == get(Inspection, n).due_date == date(2031, 9, 10)
            moved = get(ProjectTask, t)
            assert (moved.start_date, moved.due_date) == (date(2031, 9, 6), date(2031, 9, 10))

    @pytest.mark.parametrize('kind', ['pm', 'task'])
    def test_plans_and_projects_are_for_admins(self, app, place, login, kind):
        with app.app_context():
            i = plan(place)[1] if kind == 'pm' else task(place)
        assert self.move(login(place['spec']), kind, i).status_code == 403

    @pytest.mark.parametrize('kind, day', [('work', 'never'), ('inspection', '')])
    def test_needs_a_real_date(self, app, place, login, kind, day):
        from application.models import Inspection, WorkOrder
        with app.app_context():
            i = work(place, 'PL bad date') if kind == 'work' else inspection(place)
        assert self.move(login(place['spec']), kind, i, day).status_code == 302
        with app.app_context():
            assert get(WorkOrder, i).scheduled_date is None if kind == 'work' else get(Inspection, i).due_date == date(2031, 3, 6)

    def test_unknown_kind(self, place, login):
        assert self.move(login(place['spec']), 'user', 1).status_code == 400


class TestSchoolBreaks:
    def test_added_break_is_on_the_calendar_of_its_site_only(self, app, place, admin_client):
        r = admin_client.post('/school_breaks', data={
            'name': 'PL spring break', 'kind': 'Break', 'start_date': '2031-04-07', 'end_date': '2031-04-11',
            'site_id': place['there']['site']})
        assert r.status_code == 302
        with app.app_context():
            assert len(planner.closures(date(2031, 4, 1), date(2031, 4, 9), [place['there']['site']])) == 3
            assert planner.closures(date(2031, 4, 1), date(2031, 4, 9), [place['here']['site']]) == {}
        assert 'PL spring break' in admin_client.get('/calendar?date=2031-04-07').get_data(as_text=True)

    def test_last_day_before_first_day(self, app, place, admin_client):
        from application.models import SchoolClosure
        r = admin_client.post('/school_breaks', data={'name': 'PL backwards', 'kind': 'Break', 'site_id': 0,
                                                      'start_date': '2031-04-11', 'end_date': '2031-04-07'})
        assert 'cannot be before' in r.get_data(as_text=True)
        with app.app_context():
            assert SchoolClosure.query.filter_by(name='PL backwards').count() == 0

    def test_remove(self, app, admin_client):
        from application.models import SchoolClosure
        from main import db
        with app.app_context():
            row = SchoolClosure(name='PL gone', kind='Holiday', start_date=TODAY, end_date=TODAY)
            db.session.add(row)
            db.session.commit()
            i = row.id
        admin_client.post(f'/delete_school_break/{i}')
        with app.app_context():
            assert get(SchoolClosure, i) is None

    @pytest.mark.parametrize('role', ['spec', 'tech', 'staff'])
    def test_admins_only(self, place, login, role):
        client = login(place[role])
        assert client.get('/school_breaks').status_code == 403
        assert client.post('/delete_school_break/1').status_code == 403


class TestMyWork:
    def test_groups_and_order(self, app, place, login):
        me = {'assigned_to_id': place['mate']}
        with app.app_context():
            from application.models import Priority
            high = Priority.query.filter_by(name='High').one().id
            work(place, 'MW none', **me)
            work(place, 'MW soon', due_date=TODAY + timedelta(days=3), **me)
            work(place, 'MW today', due_date=TODAY, **me)
            work(place, 'MW today high', scheduled_date=TODAY, due_date=TODAY + timedelta(days=30), priority_id=high, **me)
            work(place, 'MW late', due_date=TODAY - timedelta(days=2), **me)
            work(place, 'MW done', status='Completed', due_date=TODAY, **me)
            work(place, 'MW someone else', due_date=TODAY, assigned_to_id=place['tech'])
        page = login(place['mate']).get('/my_work').get_data(as_text=True)
        assert re.findall(r'<span class="ui-title">(MW [^<]+)<', page) == [
            'MW late', 'MW today high', 'MW today', 'MW soon', 'MW none']

    def test_start_switch_and_stop_log_labor(self, app, place, login):
        from application.models import WorkOrder, WorkOrderLabor, WorkTimer
        from main import db
        with app.app_context():
            a, b = (work(place, f'MW clock {n}', assigned_to_id=place['tech']) for n in 'ab')
        client = login(place['tech'])
        client.post(f'/my_work/{a}/start')
        with app.app_context():
            assert get(WorkOrder, a).status == 'In Progress'
            WorkTimer.query.one().started_at -= timedelta(minutes=90)
            db.session.commit()
        client.post(f'/my_work/{b}/start')  # switching logs the first job
        with app.app_context():
            entry = WorkOrderLabor.query.filter_by(work_order_id=a).one()
            assert entry.labor_hours == Decimal('1.50') and entry.technician_id == place['tech']
            assert WorkTimer.query.one().work_order_id == b
            WorkTimer.query.one().started_at -= timedelta(minutes=30)
            db.session.commit()
        client.post(f'/my_work/{b}/stop', data={'status': 'Waiting for Parts', 'note': 'Need a valve'})
        with app.app_context():
            wo = get(WorkOrder, b)
            assert wo.status == 'Waiting for Parts' and wo.status_history[0].note == 'Need a valve'
            assert wo.labor_entries[0].labor_hours == Decimal('0.50') and wo.cost_record is not None
            assert WorkTimer.query.count() == 0

    def test_complete_records_what_was_done(self, app, place, login):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'MW complete', assigned_to_id=place['tech'], status='In Progress')
        login(place['tech']).post(f'/my_work/{i}/stop', data={'status': 'Completed', 'note': 'New valve'})
        with app.app_context():
            wo = get(WorkOrder, i)
            assert (wo.status, wo.resolution, wo.labor_entries) == ('Completed', 'New valve', [])
            assert wo.completed_at

    def test_a_tap_by_mistake_is_not_logged(self, app, place):
        from application.models import User, WorkOrder
        from main import db
        with app.app_context():
            user, wo = db.session.get(User, place['tech']), db.session.get(WorkOrder, work(place, 'MW tap'))
            began = datetime(2031, 1, 1, 8)
            timers.start(wo, user, now=began)
            assert timers.stop(user, now=began + timedelta(seconds=10)) is None
            timers.start(wo, user, now=began)
            assert timers.stop(user, now=began + timedelta(seconds=40)).labor_hours == Decimal('0.01')
            db.session.commit()

    def test_note_and_photo(self, app, place, login, tmp_path):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'MW note', assigned_to_id=place['tech'])
        old, app.config['UPLOAD_WORK_ORDER_ATTACHMENT'] = app.config['UPLOAD_WORK_ORDER_ATTACHMENT'], str(tmp_path)
        try:
            from PIL import Image
            picture = io.BytesIO()
            Image.new('RGB', (4, 4)).save(picture, 'PNG')
            picture.seek(0)
            r = login(place['tech']).post(f'/my_work/{i}/note', data={'content': 'Looked at it', 'photo': (picture, 'a.png')},
                                          content_type='multipart/form-data', follow_redirects=True)
        finally:
            app.config['UPLOAD_WORK_ORDER_ATTACHMENT'] = old
        assert 'Note and photo added' in r.get_data(as_text=True)
        with app.app_context():
            wo = get(WorkOrder, i)
            assert wo.comments[0].content == 'Looked at it' and len(wo.attachments) == 1

    def test_empty_note_adds_nothing(self, app, place, login):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'MW empty')
        login(place['tech']).post(f'/my_work/{i}/note', data={'content': '  '})
        with app.app_context():
            assert get(WorkOrder, i).comments == []

    @pytest.mark.parametrize('action', ['start', 'stop', 'note'])
    def test_not_at_another_site(self, app, place, login, action):
        with app.app_context():
            i = work(place, 'MW there', site='there')
        assert login(place['tech']).post(f'/my_work/{i}/{action}', data={'content': 'x'}).status_code == 403

    @pytest.mark.parametrize('action', ['start', 'stop', 'note'])
    def test_requesters_are_refused(self, app, place, login, action):
        with app.app_context():
            i = work(place, 'MW staff', requester_id=place['staff'])
        client = login(place['staff'])
        assert client.get('/my_work').status_code == client.post(f'/my_work/{i}/{action}').status_code == 403

    def test_only_pause_and_complete_are_offered_here(self, app, place, login):
        with app.app_context():
            i = work(place, 'MW cancel')
        assert login(place['tech']).post(f'/my_work/{i}/stop', data={'status': 'Cancelled'}).status_code == 400


class TestWorkload:
    def grid(self, response):
        """{(person id, day or ''): [titles]} as drawn."""
        assert response.status_code == 200
        cells = {}
        for cell in re.findall(r'<td class="wl-cell.*?</td>', response.get_data(as_text=True), re.S):
            who = int(re.search(r'data-person-row="(\d+)"', cell).group(1))
            when = re.search(r'data-person-row="\d+" data-date="([^"]+)"', cell)
            cells[who, when.group(1) if when else ''] = re.findall(r'data-title="(WL [^"]*)"', cell)
        return cells

    def test_each_job_sits_with_its_person_and_day(self, app, place, login):
        with app.app_context():
            work(place, 'WL tuesday', assigned_to_id=place['tech'], due_date=date(2032, 3, 2))
            work(place, 'WL planned', assigned_to_id=place['mate'], scheduled_date=date(2032, 3, 3), due_date=date(2032, 4, 1))
            work(place, 'WL nobody', due_date=date(2032, 3, 2))
            work(place, 'WL undated', assigned_to_id=place['tech'])
            work(place, 'WL finished', assigned_to_id=place['tech'], status='Completed', due_date=date(2032, 3, 2))
            work(place, 'WL there', site='there', assigned_to_id=place['spec'], due_date=date(2032, 3, 2))
        cells = self.grid(login(place['spec']).get('/technician_workload?date=2032-03-03'))
        assert cells[place['tech'], '2032-03-02'] == ['WL tuesday'] and cells[place['mate'], '2032-03-03'] == ['WL planned']
        assert cells[0, '2032-03-02'] == ['WL nobody'] and 'WL undated' in cells[place['tech'], '']
        assert cells[place['spec'], '2032-03-02'] == ['WL there']  # not a technician, but holds work
        assert 'WL finished' not in sum(cells.values(), [])

    def test_technician_sees_only_their_site(self, app, place, login):
        cells = self.grid(login(place['tech']).get(f'/technician_workload?date=2032-03-03&site={place["there"]["site"]}'))
        assert 'WL there' not in sum(cells.values(), []) and 'WL tuesday' in sum(cells.values(), [])

    def test_move_to_another_person_and_day(self, app, place, login):
        from application.models import AuditLog, WorkOrder
        with app.app_context():
            i = work(place, 'WL handover', assigned_to_id=place['tech'], due_date=date(2032, 5, 4))
        r = login(place['tech']).post('/plan/move', data={'kind': 'work', 'id': i, 'person': place['mate'], 'date': '2032-05-03',
                                                          'page': 'workload', 'back': 'view=day'})
        assert r.headers['Location'].endswith('/technician_workload?view=day')
        with app.app_context():
            wo = get(WorkOrder, i)
            assert (wo.assigned_to_id, wo.scheduled_date, wo.due_date) == (place['mate'], date(2032, 5, 3), date(2032, 5, 4))
            assert AuditLog.query.filter_by(entity_type='WorkOrder', entity_id=i, field='assigned_to_id').count() == 1

    def test_only_the_person_changes_without_a_date(self, app, place, login):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'WL unassign', assigned_to_id=place['tech'], scheduled_date=date(2032, 5, 4))
        login(place['spec']).post('/plan/move', data={'kind': 'work', 'id': i, 'person': '0', 'date': '', 'page': 'workload'})
        with app.app_context():
            assert (get(WorkOrder, i).assigned_to_id, get(WorkOrder, i).scheduled_date) == (None, date(2032, 5, 4))

    def test_technician_cannot_hand_work_to_someone_at_another_site(self, app, place, login):
        with app.app_context():
            i, far = work(place, 'WL far'), person(app, 'pl-far@test.com', 3, place['there']['site'])
        r = login(place['tech']).post('/plan/move', data={'kind': 'work', 'id': i, 'person': far, 'page': 'workload'})
        assert r.status_code == 400

    def test_requesters_are_refused(self, place, login):
        assert login(place['staff']).get('/technician_workload').status_code == 403
