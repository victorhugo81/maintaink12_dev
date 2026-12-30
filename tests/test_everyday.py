"""
Internal comments, saved filters, emails to requesters, the create menu and
the scan page. Each test uses one signed-in person (see application/CLAUDE.md
on why two in one test are unreliable).
"""
import pytest

SECRET = 'Requester was rude, bring a colleague'


def _person(app, email, role_id, site_id=1):
    from application.models import User
    from application.utils import hash_email
    from main import db
    user = User.query.filter_by(email_hash=hash_email(email, app.config['SECRET_KEY'])).first()
    if user is None:
        user = User(first_name=email.split('@')[0].title(), last_name='Everyday', status='Active', password='x',
                    must_change_password=False, failed_login_attempts=0, role_id=role_id, site_id=site_id)
        user.email = email
        db.session.add(user)
        db.session.commit()
    return user.id


@pytest.fixture(scope='module')
def job(app):
    """A request by a teacher, assigned to a technician, with one public and one internal comment."""
    with app.app_context():
        from application.models import Category, Facility, Priority, Room, WorkOrder, WorkOrderComment
        from main import db
        people = {'teacher': _person(app, 'eve-teacher@test.com', 4), 'tech': _person(app, 'eve-tech@test.com', 3)}
        building = Facility(site_id=1, name='Everyday Building')
        db.session.add(building)
        db.session.flush()
        room = Room(site_id=1, facility_id=building.id, room_number='E-7')
        db.session.add(room)
        wo = WorkOrder(site_id=1, facility_id=building.id, title='Everyday job', source='Request', status='Open',
                       priority_id=Priority.query.first().id, category_id=Category.query.first().id,
                       requester_id=people['teacher'], assigned_to_id=people['tech'])
        db.session.add(wo)
        db.session.flush()
        wo.assign_number()
        db.session.add_all([
            WorkOrderComment(work_order_id=wo.id, content='Coming on Tuesday', user_id=people['tech']),
            WorkOrderComment(work_order_id=wo.id, content=SECRET, user_id=people['tech'], is_internal=True)])
        db.session.commit()
        return {**people, 'wo': wo.id, 'room': room.id, 'building': building.id, 'category': wo.category_id,
                'priority': wo.priority_id}


@pytest.fixture
def as_(app):
    def sign_in(user_id):
        client = app.test_client()
        with client.session_transaction() as session:
            session['_user_id'], session['_fresh'] = str(user_id), True
        return client
    return sign_in


@pytest.fixture
def outbox(app):
    """Every email the app sends during the test; a mail server counts as set up."""
    from application.models import Organization
    from main import db, mail
    with app.app_context():
        org = db.session.get(Organization, 1)
        before = org.mail_server, org.mail_username
        org.mail_server, org.mail_username = 'mail.invalid', 'someone'
        db.session.commit()
    sender, app.extensions['mail'].default_sender = app.extensions['mail'].default_sender, 'app@mail.invalid'
    with app.app_context(), mail.record_messages() as sent:
        yield sent
    app.extensions['mail'].default_sender = sender
    with app.app_context():
        org = db.session.get(Organization, 1)
        org.mail_server, org.mail_username = before
        db.session.commit()


def _to(outbox, name):
    return [m for m in outbox if m.recipients == [f'{name}@test.com']]


class TestInternalComments:
    def test_requester_never_sees_them(self, as_, job):
        client = as_(job['teacher'])
        body = client.get(f"/edit_work_order/{job['wo']}").get_data(as_text=True)
        assert 'Coming on Tuesday' in body
        assert SECRET not in body and 'name="is_internal"' not in body
        for url in ('/work_orders?view=split&open=%s' % job['wo'], '/search?q=rude', '/search/suggest?q=rude', '/'):
            assert (r := client.get(url)).status_code == 200 and SECRET not in r.get_data(as_text=True), url

    def test_technician_sees_them_marked(self, as_, job):
        client = as_(job['tech'])
        for url in (f"/edit_work_order/{job['wo']}", f"/work_orders?view=split&open={job['wo']}"):
            body = client.get(url).get_data(as_text=True)
            assert SECRET in body and 'class="is-internal"' in body, url

    def test_requester_cannot_post_one(self, app, as_, job):
        as_(job['teacher']).post(f"/add_work_order_comment/{job['wo']}", data={'content': 'Forged flag', 'is_internal': 'y'})
        with app.app_context():
            from application.models import WorkOrderComment
            assert WorkOrderComment.query.filter_by(content='Forged flag').one().is_internal is False

    @pytest.mark.parametrize('url, data', [
        ('/add_work_order_comment/{}', {'content': 'Quiet word', 'is_internal': 'y'}),
        ('/my_work/{}/note', {'content': 'Quiet word', 'is_internal': 'on'})])
    def test_no_email_to_the_requester(self, app, as_, job, outbox, url, data):
        as_(job['tech']).post(url.format(job['wo']), data=data)
        assert outbox == []  # the technician wrote it, the requester must not get it
        with app.app_context():
            from application.models import WorkOrderComment
            assert WorkOrderComment.query.order_by(WorkOrderComment.id.desc()).first().is_internal is True

    def test_assignee_gets_it_by_email(self, admin_client, job, outbox):
        admin_client.post(f"/add_work_order_comment/{job['wo']}", data={'content': 'Use the side door', 'is_internal': 'y'})
        assert len(outbox) == 1 and 'Internal' in _to(outbox, 'eve-tech')[0].subject

    def test_public_comment_still_reaches_the_requester(self, as_, job, outbox):
        as_(job['tech']).post(f"/add_work_order_comment/{job['wo']}", data={'content': 'On my way'})
        assert 'On my way' in _to(outbox, 'eve-teacher')[0].body


class TestRequesterEmails:
    def test_receipt(self, as_, job, outbox):
        as_(job['teacher']).post('/request_work_order', data={
            'title': 'Lamp out', 'description': 'By the door', 'site_id': 1, 'facility_id': job['building'], 'room_id': 0,
            'category_id': job['category'], 'priority_id': job['priority']})
        assert ['We Got Your Request' in m.subject for m in _to(outbox, 'eve-teacher')] == [True]
        assert len(outbox) == 1

    def test_assigned_in_bulk_tells_both(self, app, admin_client, job, outbox):
        with app.app_context():
            other = _person(app, 'eve-other@test.com', 3)
        admin_client.post('/work_orders/bulk', data={'ids': job['wo'], 'assigned_to_id': other})
        assert 'Assigned to You' in _to(outbox, 'eve-other')[0].subject
        assert 'Eve-Other Everyday will take care of' in _to(outbox, 'eve-teacher')[0].body
        with app.app_context():
            from application.models import WorkOrder
            from main import db
            db.session.get(WorkOrder, job['wo']).assigned_to_id = job['tech']
            db.session.commit()

    def test_mail_trouble_does_not_stop_the_change(self, app, admin_client, job, outbox, monkeypatch):
        def fail():
            raise OSError('mail server down')
        monkeypatch.setattr('application.email_utils.mail.connect', fail)
        r = admin_client.post(f"/add_work_order_comment/{job['wo']}", data={'content': 'Saved anyway'})
        assert r.status_code == 302
        with app.app_context():
            from application.models import WorkOrderComment
            assert WorkOrderComment.query.filter_by(content='Saved anyway').count() == 1


class TestSavedFilters:
    LIST = 'view=table&status_filter=open&assigned_filter=me&due_filter=overdue&page=3&sort=due'

    def _saved(self, app, user_id):
        with app.app_context():
            from application.models import SavedFilter
            return [(s.id, s.name, s.filters) for s in SavedFilter.query.filter_by(user_id=user_id).order_by(SavedFilter.name)]

    def test_save_open_replace_and_delete(self, app, as_, job):
        client = as_(job['tech'])
        client.post('/work_orders/filters', data={'name': '  My   late jobs ', 'back': self.LIST})
        (saved_id, name, filters), = self._saved(app, job['tech'])
        assert (name, filters) == ('My late jobs', 'due_filter=overdue&assigned_filter=me&sort=due')
        # Same filters in another order and on another page: this is the open tab, and it can be deleted
        body = client.get('/work_orders?assigned_filter=me&page=1&due_filter=overdue').get_data(as_text=True)
        assert body.count('aria-current="page">') and 'Delete saved filter “My late jobs”' in body
        client.post('/work_orders/filters', data={'name': 'My late jobs', 'back': 'assigned_filter=me'})
        assert [s[2] for s in self._saved(app, job['tech'])] == ['assigned_filter=me']
        client.post(f'/work_orders/filters/{saved_id}/delete')
        assert self._saved(app, job['tech']) == []

    @pytest.mark.parametrize('name, back', [('', 'assigned_filter=me'), ('x' * 41, 'assigned_filter=me'),
                                            ('Nothing chosen', 'view=table&page=2'), ('Long', 'search=' + 'a' * 600)])
    def test_refuses(self, app, as_, job, name, back):
        assert as_(job['tech']).post('/work_orders/filters', data={'name': name, 'back': back}).status_code == 302
        assert self._saved(app, job['tech']) == []

    def test_belongs_to_one_person(self, app, admin_client, job):
        with app.app_context():
            from application.models import SavedFilter
            from main import db
            row = SavedFilter(user_id=job['teacher'], name='Teacher only', filters='search=lamp')
            db.session.add(row)
            db.session.commit()
            saved_id = row.id
        assert 'Teacher only' not in admin_client.get('/work_orders').get_data(as_text=True)
        assert admin_client.post(f'/work_orders/filters/{saved_id}/delete').status_code == 404
        assert len(self._saved(app, job['teacher'])) == 1

    def test_do_not_keep_a_person_from_being_deleted(self, app, admin_client):
        with app.app_context():
            from application.models import SavedFilter, User
            from main import db
            user_id = _person(app, 'eve-leaver@test.com', 4)
            db.session.add(SavedFilter(user_id=user_id, name='Old', filters='search=x'))
            db.session.commit()
        admin_client.post(f'/delete_user/{user_id}')
        with app.app_context():
            assert db.session.get(User, user_id) is None
            assert SavedFilter.query.filter_by(user_id=user_id).count() == 0

    def test_board_keeps_its_filters(self, admin_client, job):
        r = admin_client.post(f"/update_work_order_status_board/{job['wo']}",
                              data={'status': 'Nonsense', 'back': 'view=board&search=Everyday'})
        assert r.location == '/work_orders?view=board&search=Everyday'


class TestCreateAndScan:
    def test_menu_by_role(self, as_, admin_client):
        body = admin_client.get('/profile').get_data(as_text=True)
        assert 'Create something else' in body and 'href="/add_project"' in body

    def test_technician_menu_has_no_admin_pages(self, as_, job):
        body = as_(job['tech']).get('/profile').get_data(as_text=True)
        assert 'href="/add_inspection"' in body
        assert 'href="/add_project"' not in body and '/add_maintenance_plan' not in body

    def test_school_staff_have_no_menu(self, as_, job):
        body = as_(job['teacher']).get('/profile').get_data(as_text=True)
        assert 'Create something else' not in body and 'href="/scan"' in body

    def test_new_work_order_starts_with_the_room(self, admin_client, job):
        page = admin_client.get(f"/edit_room/{job['room']}").get_data(as_text=True)
        assert f'href="/request_work_order?room_id={job["room"]}"' in page
        form = admin_client.get(f"/request_work_order?room_id={job['room']}").get_data(as_text=True)
        assert f'<option selected value="{job["room"]}">' in form and f'<option selected value="{job["building"]}">' in form

    def test_only_the_scan_page_may_use_the_camera(self, as_, job):
        client = as_(job['teacher'])
        assert "camera=(self)" in client.get('/scan').headers['Permissions-Policy']
        assert "camera=()" in client.get('/profile').headers['Permissions-Policy']

    def test_scan_needs_sign_in(self, client):
        assert client.get('/scan').status_code == 302
