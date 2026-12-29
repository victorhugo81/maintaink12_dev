"""
Work order tests: reference data, requester submission flow, staff creation,
status workflow (valid/invalid transitions, data-quality rules), assignment,
comments, and site-/ownership-scoping.
"""
import pytest


def _seed_facility(app):
    """A facility + room at site 1 for work orders; returns (facility_id, room_id)."""
    with app.app_context():
        from application.models import Facility, Room
        from main import db
        f = Facility.query.filter_by(name='WO Test Building').first()
        if f is None:
            f = Facility(site_id=1, name='WO Test Building')
            db.session.add(f)
            db.session.flush()
            db.session.add(Room(site_id=1, facility_id=f.id, room_number='W-12'))
            db.session.commit()
        r = Room.query.filter_by(facility_id=f.id, room_number='W-12').first()
        return f.id, r.id


def _ids(app):
    with app.app_context():
        from application.models import Priority, Category
        return (Priority.query.filter_by(name='High').first().id,
                Category.query.filter_by(name='HVAC').first().id)


def _user_id(app, email):
    with app.app_context():
        from application.models import User
        from application.utils import hash_email
        return User.query.filter_by(email_hash=hash_email(email, app.config['SECRET_KEY'])).first().id


def _make_user(app, email, role_id, site_id, first='Test'):
    with app.app_context():
        from application.models import User
        from application.utils import hash_email
        from werkzeug.security import generate_password_hash
        from main import db
        u = User.query.filter_by(email_hash=hash_email(email, app.config['SECRET_KEY'])).first()
        if u is None:
            u = User(first_name=first, last_name='User', status='Active',
                     password=generate_password_hash('Some@Password1'), must_change_password=False,
                     failed_login_attempts=0, role_id=role_id, site_id=site_id)
            u.email = email
            db.session.add(u)
            db.session.commit()
        return u.id


def _client_for(app, user_id):
    c = app.test_client()
    with c.session_transaction() as sess:
        sess['_user_id'] = str(user_id)
        sess['_fresh'] = True
    return c


WO_TITLE = 'Room W-12 is too hot'


def _wo(app, title=WO_TITLE):
    """
    Look up by title, not by an assumed wo_number/id. WorkOrder ids are a
    single auto-increment sequence shared with every other test module in
    this session-scoped DB (including tests/test_pm.py's PM-generated work
    orders), so "the first work order ever created is always WO-000001" only
    held before test_pm.py existed — it's fragile by construction. Every
    other cross-module lookup in this project's tests already keys off a
    distinguishing name/title for the same reason (see Facility/Room/Asset
    tests' `filter_by(name=...)` helpers).
    """
    with app.app_context():
        from application.models import WorkOrder
        return WorkOrder.query.filter_by(title=title).first()


class TestReferenceData:
    def test_defaults_seeded(self, app):
        with app.app_context():
            from application.models import Priority, Category
            assert Priority.query.count() == 5
            assert Category.query.count() == 24
            assert Priority.query.order_by(Priority.sort_order).first().name == 'Emergency'

    def test_priorities_page_loads_for_admin(self, admin_client):
        assert admin_client.get('/priorities').status_code == 200

    def test_priorities_forbidden_for_regular_user(self, user_client):
        assert user_client.get('/priorities').status_code == 403
        assert user_client.get('/categories').status_code == 403

    def test_add_priority_and_duplicate(self, app, admin_client):
        r = admin_client.post('/add_priority', data={'name': 'Deferred', 'sort_order': '6', 'color': 'secondary'}, follow_redirects=True)
        assert r.status_code == 200
        r = admin_client.post('/add_priority', data={'name': 'Deferred', 'sort_order': '6', 'color': 'secondary'}, follow_redirects=True)
        assert b'already exists' in r.data

    def test_add_subcategory(self, app, admin_client):
        _, cat_id = _ids(app)
        r = admin_client.post(f'/add_subcategory/{cat_id}', data={'name': 'Rooftop Unit'}, follow_redirects=True)
        assert r.status_code == 200
        with app.app_context():
            from application.models import Subcategory
            assert Subcategory.query.filter_by(category_id=cat_id, name='Rooftop Unit').first() is not None


class TestRequesterFlow:
    def test_request_page_loads_for_regular_user(self, app, user_client):
        _seed_facility(app)
        r = user_client.get('/request_work_order')
        assert r.status_code == 200
        assert b'WO Test Building' in r.data

    def test_regular_user_does_not_see_full_work_order_tab(self, app, user_client):
        # /request_work_order and /add_work_order share one page
        # (new_work_order.html) with a staff-only "Full Work Order" tab —
        # a non-staff user must only ever get the lightweight request form.
        _seed_facility(app)
        r = user_client.get('/request_work_order')
        assert b'id="full-tab"' not in r.data
        assert b'id="full-pane"' not in r.data
        assert b'nav-tabs' not in r.data

    def test_staff_sees_both_tabs_with_full_active_on_add_work_order(self, app, admin_client):
        _seed_facility(app)
        r = admin_client.get('/add_work_order')
        assert r.status_code == 200
        self._assert_tabs(r, active='/add_work_order', other='/request_work_order')

    def test_staff_sees_both_tabs_with_request_active_on_request_work_order(self, app, admin_client):
        _seed_facility(app)
        r = admin_client.get('/request_work_order')
        assert r.status_code == 200
        self._assert_tabs(r, active='/request_work_order', other='/add_work_order')

    @staticmethod
    def _assert_tabs(r, active, other):
        """Both forms are one click away; only the active one is on the page."""
        page = r.get_data(as_text=True)
        assert f'<a href="{active}" aria-current="page">' in page and f'<a href="{other}">' in page
        assert f'<form method="POST" action="{active}"' in page and f'<form method="POST" action="{other}"' not in page

    def test_regular_user_gets_only_the_request_form(self, app, user_client):
        _seed_facility(app)
        page = user_client.get('/request_work_order').get_data(as_text=True)
        assert 'href="/add_work_order"' not in page and 'name="assigned_to_id"' not in page

    def test_submit_request(self, app, user_client):
        facility_id, room_id = _seed_facility(app)
        pri, cat = _ids(app)
        r = user_client.post('/request_work_order', data={
            'title': 'Room W-12 is too hot', 'site_id': '1',
            'facility_id': str(facility_id), 'room_id': str(room_id),
            'category_id': str(cat), 'priority_id': str(pri),
            'description': 'Thermostat reads 84F all day.',
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'submitted' in r.data

        with app.app_context():
            from application.models import WorkOrder
            from application import workflow
            wo = WorkOrder.query.filter_by(title='Room W-12 is too hot').first()
            assert wo is not None
            assert wo.wo_number == f'WO-{wo.id:06d}'
            assert wo.source == workflow.SOURCE_REQUEST
            assert wo.status == workflow.OPEN
            assert wo.site_id == 1 and wo.facility_id == facility_id and wo.room_id == room_id
            assert wo.requester_id == _user_id(app, 'user@test.com')
            assert wo.assigned_to_id is None
            assert len(wo.status_history) == 1
            assert wo.status_history[0].from_status is None and wo.status_history[0].to_status == 'Open'

    def test_room_from_other_facility_rejected(self, app, user_client):
        _, room_id = _seed_facility(app)
        pri, cat = _ids(app)
        with app.app_context():
            from application.models import Facility
            from main import db
            other = Facility(site_id=1, name='WO Other Building')
            db.session.add(other)
            db.session.commit()
            other_id = other.id
        r = user_client.post('/request_work_order', data={
            'title': 'Mismatch', 'site_id': '1', 'facility_id': str(other_id), 'room_id': str(room_id),
            'category_id': str(cat), 'priority_id': str(pri),
        }, follow_redirects=True)
        assert b'does not belong' in r.data

    def test_requester_sees_own_request_in_list_and_detail(self, app, user_client):
        wo = _wo(app)
        r = user_client.get('/work_orders')
        assert wo.wo_number.encode() in r.data
        r = user_client.get(f'/edit_work_order/{wo.id}')
        assert r.status_code == 200
        assert b'change status' not in r.data.lower()  # requesters cannot change status
        assert b'/change_work_order_status/' not in r.data

    def test_requester_cannot_edit(self, app, user_client):
        wo = _wo(app)
        r = user_client.post(f'/edit_work_order/{wo.id}', data={'title': 'hacked'})
        assert r.status_code == 403

    def test_requester_can_comment(self, app, user_client):
        wo = _wo(app)
        r = user_client.post(f'/add_work_order_comment/{wo.id}', data={'content': 'Still hot today.'}, follow_redirects=True)
        assert r.status_code == 200
        with app.app_context():
            from application.models import WorkOrderComment
            assert WorkOrderComment.query.filter_by(work_order_id=wo.id).count() == 1

    def test_other_regular_user_cannot_see_it(self, app):
        wo = _wo(app)
        other_id = _make_user(app, 'other-teacher@test.com', role_id=4, site_id=1, first='Other')
        c = _client_for(app, other_id)
        assert c.get(f'/edit_work_order/{wo.id}').status_code == 403
        assert wo.wo_number.encode() not in c.get('/work_orders').data


class TestStaffFlow:
    def test_regular_user_cannot_open_staff_form(self, user_client):
        assert user_client.get('/add_work_order').status_code == 403

    def test_manual_work_order_without_requester_and_with_assignee(self, app, admin_client):
        facility_id, _ = _seed_facility(app)
        pri, cat = _ids(app)
        tech_id = _make_user(app, 'wo-tech@test.com', role_id=3, site_id=1, first='Tech')
        r = admin_client.post('/add_work_order', data={
            'title': 'Quarterly boiler check', 'site_id': '1', 'facility_id': str(facility_id),
            'room_id': '0', 'asset_id': '0', 'category_id': str(cat), 'subcategory_id': '0',
            'priority_id': str(pri), 'assigned_to_id': str(tech_id), 'assigned_team': '',
        }, follow_redirects=True)
        assert r.status_code == 200
        with app.app_context():
            from application.models import WorkOrder
            from application import workflow
            wo = WorkOrder.query.filter_by(title='Quarterly boiler check').first()
            assert wo.source == workflow.SOURCE_MANUAL
            assert wo.requester_id is None
            assert wo.assigned_to_id == tech_id
            # Assigning no longer changes status (New/Assigned/Scheduled
            # collapsed into one OPEN status) — setting an assignee at
            # creation just leaves it Open, same as creating it unassigned.
            assert wo.status == workflow.OPEN
            assert [h.to_status for h in wo.status_history] == ['Open']

    def test_technician_at_other_site_cannot_see_it(self, app):
        wo = _wo(app)
        with app.app_context():
            from application.models import Site
            from main import db
            site = Site.query.filter_by(site_name='WO Other School').first()
            if site is None:
                site = Site(site_name='WO Other School', site_acronyms='WOS', site_code='077',
                            site_cds='00-000-0000077', site_address='7 Other St', site_type='Elementary')
                db.session.add(site)
                db.session.commit()
            other_site_id = site.id
        tech_id = _make_user(app, 'far-tech@test.com', role_id=3, site_id=other_site_id, first='Far')
        c = _client_for(app, tech_id)
        assert c.get(f'/edit_work_order/{wo.id}').status_code == 403
        assert c.post(f'/change_work_order_status/{wo.id}', data={'new_status': 'In Progress'}).status_code == 403

    def test_assigning_a_work_order_does_not_change_status(self, app, admin_client):
        wo = _wo(app)
        status_before = wo.status
        tech_id = _user_id(app, 'wo-tech@test.com')
        pri, cat = _ids(app)
        r = admin_client.post(f'/edit_work_order/{wo.id}', data={
            'title': wo.title, 'site_id': '1', 'facility_id': str(wo.facility_id), 'room_id': str(wo.room_id),
            'asset_id': '0', 'category_id': str(cat), 'subcategory_id': '0', 'priority_id': str(pri),
            'assigned_to_id': str(tech_id), 'assigned_team': '',
        }, follow_redirects=True)
        assert r.status_code == 200
        wo = _wo(app)
        assert wo.assigned_to_id == tech_id
        assert wo.status == status_before


class TestWorkflow:
    def test_transition_matrix(self):
        from application import workflow as w
        assert w.can_transition(w.OPEN, w.IN_PROGRESS)
        assert w.can_transition(w.IN_PROGRESS, w.COMPLETED)
        assert w.can_transition(w.COMPLETED, w.CLOSED)
        assert not w.can_transition(w.OPEN, w.CLOSED)
        assert not w.can_transition(w.OPEN, w.COMPLETED)
        assert not w.can_transition(w.CLOSED, w.COMPLETED)
        assert w.can_transition(w.CANCELLED, w.OPEN)  # reopen
        for s in w.ALL_STATUSES:
            assert not w.can_transition(s, s)

    def test_apply_transition_rejects_unknown_status(self, app):
        from application import workflow as w
        wo = _wo(app)
        with app.app_context():
            from main import db
            wo = db.session.merge(wo)
            with pytest.raises(w.WorkflowError):
                w.apply_transition(wo, 'Bogus')
            db.session.rollback()

    def test_invalid_transition_via_route_is_rejected(self, app, admin_client):
        wo = _wo(app)  # currently Open
        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={'new_status': 'Closed'}, follow_redirects=True)
        assert b'valid status' in r.data or b'Cannot move' in r.data
        assert _wo(app).status == 'Open'

    def test_in_progress_sets_started_at(self, app, admin_client):
        wo = _wo(app)
        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={
            'new_status': 'In Progress', 'note': 'On site',
        }, follow_redirects=True)
        assert b'Status changed to In Progress' in r.data
        wo = _wo(app)
        assert wo.status == 'In Progress' and wo.started_at is not None
        with app.app_context():
            from main import db
            wo = db.session.merge(wo)
            assert wo.status_history[0].note == 'On site'

    def test_completed_requires_valid_completion_date(self, app, admin_client):
        wo = _wo(app)
        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={
            'new_status': 'Completed', 'completed_at': '2999-01-01',
        }, follow_redirects=True)
        assert b'cannot be in the future' in r.data
        assert _wo(app).status == 'In Progress'

        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={
            'new_status': 'Completed', 'completed_at': '2026-09-05',
        }, follow_redirects=True)
        assert b'Status changed to Completed' in r.data
        wo = _wo(app)
        assert wo.status == 'Completed'
        assert wo.completed_at.date().isoformat() == '2026-09-05'

    def test_closed_requires_resolution(self, app, admin_client):
        wo = _wo(app)
        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={'new_status': 'Closed'}, follow_redirects=True)
        assert b'resolution is required' in r.data
        assert _wo(app).status == 'Completed'

        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={
            'new_status': 'Closed', 'resolution': 'Replaced thermostat and recalibrated damper.',
        }, follow_redirects=True)
        assert b'Status changed to Closed' in r.data
        wo = _wo(app)
        assert wo.status == 'Closed' and wo.closed_at is not None
        assert 'thermostat' in wo.resolution

    def test_status_history_is_complete(self, app):
        wo = _wo(app)
        with app.app_context():
            from main import db
            wo = db.session.merge(wo)
            trail = [h.to_status for h in reversed(wo.status_history)]
            assert trail == ['Open', 'In Progress', 'Completed', 'Closed']

    def test_reopen_closed_work_order(self, app, admin_client):
        wo = _wo(app)
        r = admin_client.post(f'/change_work_order_status/{wo.id}', data={
            'new_status': 'In Progress', 'note': 'Reopened — still hot',
        }, follow_redirects=True)
        assert b'Status changed to In Progress' in r.data
        wo = _wo(app)
        assert wo.status == 'In Progress' and wo.closed_at is None and wo.completed_at is None

    def test_closed_list_filter(self, app, admin_client):
        wo_number = _wo(app).wo_number.encode()
        r = admin_client.get('/work_orders?status_filter=Closed')
        assert wo_number not in r.data
        r = admin_client.get('/work_orders?status_filter=open')
        assert wo_number in r.data

    def test_cannot_delete_priority_in_use(self, app, admin_client):
        pri, _ = _ids(app)
        r = admin_client.post(f'/delete_priority/{pri}', follow_redirects=True)
        assert b'still use' in r.data


def _board_wo(app, title, status='Open'):
    """A work order at the given status, for board tests — bypasses
    apply_transition() (direct status set) since these tests are about the
    BOARD route's own validation, not about proving the transition engine
    works (that's TestWorkflow's job)."""
    with app.app_context():
        from application.models import WorkOrder
        from main import db
        pri, cat = _ids(app)
        wo = WorkOrder(site_id=1, title=title, source='Manual', status=status,
                      priority_id=pri, category_id=cat)
        db.session.add(wo)
        db.session.flush()
        wo.assign_number()
        db.session.commit()
        return wo.id


class TestWorkOrdersBoard:
    """The Work Orders Kanban board (modern-SaaS redesign, phase 1) — unlike
    the Project task board, WorkOrder.status is governed by workflow.py's
    transition matrix, so the drop handler must go through
    allowed_transitions()/apply_transition(), never a raw status set."""

    def test_board_view_groups_by_status(self, app, admin_client):
        wo_id = _board_wo(app, 'Board Group Test WO', status='Open')
        r = admin_client.get('/work_orders?view=board')
        assert r.status_code == 200
        assert b'board-scroll-x' in r.data
        assert b'data-status="Open"' in r.data
        assert b'data-status="In Progress"' in r.data

    def test_valid_drop_applies_transition_and_writes_history(self, app, admin_client):
        wo_id = _board_wo(app, 'Board Valid Drop WO', status='Open')
        r = admin_client.post(f'/update_work_order_status_board/{wo_id}', data={
            'status': 'In Progress',
        }, follow_redirects=True)
        assert r.status_code == 200
        with app.app_context():
            from application.models import WorkOrder, WorkOrderStatusHistory
            from main import db
            wo = db.session.get(WorkOrder, wo_id)
            assert wo.status == 'In Progress'
            assert wo.started_at is not None
            hist = WorkOrderStatusHistory.query.filter_by(work_order_id=wo_id).order_by(
                WorkOrderStatusHistory.id.desc()).first()
            assert hist.from_status == 'Open' and hist.to_status == 'In Progress'

    def test_invalid_drop_rejected_no_state_change(self, app, admin_client):
        """In Progress -> Open is not in workflow.allowed_transitions —
        card must stay put, no history row written."""
        wo_id = _board_wo(app, 'Board Invalid Drop WO', status='In Progress')
        r = admin_client.post(f'/update_work_order_status_board/{wo_id}', data={
            'status': 'Open',
        }, follow_redirects=True)
        assert r.status_code == 200
        assert b'Cannot move a work order' in r.data
        with app.app_context():
            from application.models import WorkOrder, WorkOrderStatusHistory
            from main import db
            wo = db.session.get(WorkOrder, wo_id)
            assert wo.status == 'In Progress'
            assert WorkOrderStatusHistory.query.filter_by(work_order_id=wo_id).count() == 0

    def test_not_in_allowed_transitions_rejected_before_apply(self, app, admin_client):
        """A status string that's technically a real ALL_STATUSES value but
        not reachable from the current one (e.g. Open -> Closed) is caught
        by the allowed_transitions() check, same guard as the general case."""
        wo_id = _board_wo(app, 'Board Closed Skip WO', status='Open')
        r = admin_client.post(f'/update_work_order_status_board/{wo_id}', data={
            'status': 'Closed',
        }, follow_redirects=True)
        assert b'Cannot move a work order' in r.data
        with app.app_context():
            from application.models import WorkOrder
            from main import db
            assert db.session.get(WorkOrder, wo_id).status == 'Open'

    def test_regular_user_cannot_drop(self, app, user_client):
        wo_id = _board_wo(app, 'Board Perm Test WO', status='Open')
        r = user_client.post(f'/update_work_order_status_board/{wo_id}', data={'status': 'In Progress'})
        assert r.status_code == 403

    def test_board_view_preserves_other_filters_in_toggle_links(self, app, admin_client):
        r = admin_client.get('/work_orders?view=table&priority_filter=1')
        assert r.status_code == 200
        assert b'priority_filter=1' in r.data  # the Board toggle link must carry it along


