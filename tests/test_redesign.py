"""
Redesigned dashboard, work order list and work order page: the numbers people
click must match the lists they open, filters must survive each other, and
each role must see only its own work.

Everything lives in two sites of its own, so work orders from other modules in
the shared session database cannot change the expected results.
"""
import html
import re
from datetime import datetime, timedelta, timezone

import pytest

from application import analytics

TODAY = datetime.now(timezone.utc).date()


def _user(app, email, role_id, site_id):
    from application.models import User
    from application.utils import hash_email
    from main import db
    user = User.query.filter_by(email_hash=hash_email(email, app.config['SECRET_KEY'])).first()
    if user is None:
        user = User(first_name='Redesign', last_name=email.split('@')[0], status='Active', password='x',
                    must_change_password=False, failed_login_attempts=0, role_id=role_id, site_id=site_id)
        user.email = email
        db.session.add(user)
        db.session.commit()
    return user.id


@pytest.fixture(scope='module')
def world(app):
    """Two sites. 'here' has one work order per situation the list tells apart."""
    with app.app_context():
        from application.models import Category, Facility, Priority, Site, WorkOrder
        from main import db
        sites = {}
        for name, acronym in (('Redesign Here', 'RH'), ('Redesign There', 'RT')):
            site = Site(site_name=name, site_acronyms=acronym, site_code=acronym, site_cds=f'00-{acronym}',
                        site_address='1 Test St', site_type='Elementary')
            db.session.add(site)
            db.session.flush()
            facility = Facility(site_id=site.id, name=f'{name} Building')
            db.session.add(facility)
            db.session.flush()
            sites[acronym] = (site.id, facility.id)
        db.session.commit()
        here, there = sites['RH'][0], sites['RT'][0]
        tech = _user(app, 'rd-tech@test.com', 3, here)
        staff = _user(app, 'rd-staff@test.com', 4, here)
        priority = {p.name: p.id for p in Priority.query.all()}
        category = Category.query.first().id

        def add(title, status='Open', level='Medium', due=None, site='RH', who=None, requester=None):
            wo = WorkOrder(site_id=sites[site][0], facility_id=sites[site][1], title=title, status=status,
                           source='Manual', priority_id=priority[level], category_id=category,
                           assigned_to_id=who, requester_id=requester,
                           due_date=None if due is None else TODAY + timedelta(days=due))
            db.session.add(wo)
            db.session.flush()
            wo.assign_number()
            db.session.commit()
            return wo.id

        ids = {
            'late-low': add('RD late low', level='Low', due=-5),
            'late-high': add('RD late high', status='In Progress', level='High', due=-1, who=tech, requester=staff),
            'today': add('RD due today', level='Medium', due=0),
            'soon': add('RD due soon', level='High', due=3, who=tech),
            'nodate': add('RD no date', status='Waiting for Parts', level='High'),
            'done': add('RD done late', status='Completed', due=-9),
            'elsewhere': add('RD elsewhere', level='High', due=-2, site='RT'),
        }
        return {'here': here, 'there': there, 'tech': tech, 'staff': staff, 'ids': ids}


def _as(app, user_id):
    client = app.test_client()
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user_id)
        sess['_fresh'] = True
    return client


def _titles(response):
    assert response.status_code == 200
    return re.findall(r'<a class="ui-title"[^>]*>(RD [^<]+)</a>', response.get_data(as_text=True))


def _total(response):
    found = re.search(r'\d+–\d+ of (\d+)', response.get_data(as_text=True))
    return int(found.group(1)) if found else 0


def _tiles(response):
    """{label: (number, url)} for each linked tile on the dashboard."""
    page = response.get_data(as_text=True)
    tiles = re.findall(r'<a href="([^"]*)" class="ui-stat[^"]*">\s*<span class="ui-stat-label">([^<]+)</span>\s*'
                       r'<span class="ui-stat-value">(\d+)</span>', page)
    return {label: (int(number), html.unescape(url)) for url, label, number in tiles}


class TestWorkOrderList:
    def test_default_is_all_unfinished_work(self, admin_client, world):
        titles = _titles(admin_client.get(f'/work_orders?site_filter={world["here"]}'))
        assert set(titles) == {'RD late low', 'RD late high', 'RD due today', 'RD due soon', 'RD no date'}

    def test_due_filters_ignore_finished_work(self, admin_client, world):
        base = f'/work_orders?status_filter=all&site_filter={world["here"]}'
        assert set(_titles(admin_client.get(base + '&due_filter=overdue'))) == {'RD late low', 'RD late high'}
        assert _titles(admin_client.get(base + '&due_filter=today')) == ['RD due today']

    def test_sort_by_due_date_keeps_undated_work_last(self, admin_client, world):
        base = f'/work_orders?site_filter={world["here"]}&sort=due'
        up = _titles(admin_client.get(base))
        assert up == ['RD late low', 'RD late high', 'RD due today', 'RD due soon', 'RD no date']
        assert _titles(admin_client.get(base + '&dir=desc')) == up[3::-1] + ['RD no date']

    @pytest.mark.parametrize('sort', ['number', 'priority', 'status', 'assigned', 'created', 'due'])
    @pytest.mark.parametrize('direction', ['asc', 'desc'])
    def test_every_sort_keeps_every_row(self, admin_client, world, sort, direction):
        r = admin_client.get(f'/work_orders?site_filter={world["here"]}&sort={sort}&dir={direction}')
        assert len(_titles(r)) == 5

    @pytest.mark.parametrize('query', ['sort=password', 'sort=due&dir=sideways', 'due_filter=x', 'per_page=100000',
                                       'per_page=abc', 'page=-3', 'page=abc', 'status_filter='])
    def test_odd_values_fall_back(self, admin_client, world, query):
        assert len(_titles(admin_client.get(f'/work_orders?site_filter={world["here"]}&{query}'))) == 5

    def test_page_size_form_carries_filters(self, admin_client, world):
        r = admin_client.get(f'/work_orders?site_filter={world["here"]}&sort=due&per_page=10')
        pager = r.get_data(as_text=True).split('class="ui-pager"')[1].split('</form>')[0]
        assert f'name="site_filter" value="{world["here"]}"' in pager and 'name="sort" value="due"' in pager

    def test_filter_text_is_escaped(self, admin_client):
        r = admin_client.get('/work_orders?search=<script>alert(1)</script>')
        assert b'<script>alert(1)' not in r.data


class TestWhoSeesWhat:
    def test_technician_sees_only_their_site(self, app, world):
        client = _as(app, world['tech'])
        for query in ('', '?status_filter=all', '?due_filter=overdue', f'?site_filter={world["there"]}', '?view=board'):
            assert b'RD elsewhere' not in client.get('/work_orders' + query).data

    def test_tab_counts_match_their_lists(self, app, world):
        client = _as(app, world['tech'])
        tabs = re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)<span[^>]*>(\d+)</span></a>',
                          client.get('/work_orders').get_data(as_text=True).split('class="ui-tabs"')[1].split('</nav>')[0])
        assert {label: int(n) for _, label, n in tabs} == {'Open': 5, 'Assigned to me': 2, 'Unassigned': 3, 'Overdue': 2}
        for url, label, number in tabs:
            assert _total(client.get(html.unescape(url))) == int(number), label

    def test_requester_sees_own_work_and_no_staff_views(self, app, world):
        r = _as(app, world['staff']).get('/work_orders')
        assert _titles(r) == ['RD late high']
        assert b'Unassigned' not in r.data and b'name="assigned_filter"' not in r.data

    def test_requester_page_has_no_management_controls(self, app, world):
        r = _as(app, world['staff']).get(f'/edit_work_order/{world["ids"]["late-high"]}')
        assert r.status_code == 200
        for control in (b'/change_work_order_status/', b'id="wo-form"', b'savebar"', b'/add_work_order_labor/',
                        b'name="assigned_to_id"'):
            assert control not in r.data, control

    def test_technician_page_has_them(self, app, world):
        r = _as(app, world['tech']).get(f'/edit_work_order/{world["ids"]["late-high"]}')
        for control in (b'/change_work_order_status/', b'id="wo-form"', b'savebar"', b'/add_work_order_labor/',
                        b'name="assigned_to_id"'):
            assert control in r.data, control

    def test_technician_blocked_from_other_site(self, app, world):
        assert _as(app, world['tech']).get(f'/edit_work_order/{world["ids"]["elsewhere"]}').status_code in (302, 403, 404)


class TestDashboard:
    def test_manager_tiles_open_lists_of_the_same_size(self, admin_client, world):
        for query in ('/', f'/?site_id={world["here"]}'):
            tiles = _tiles(admin_client.get(query))
            assert {'Overdue', 'Due today', 'Unassigned', 'Waiting', 'All open'} <= set(tiles)
            for label, (number, url) in tiles.items():
                if url.startswith('/work_orders'):
                    r = admin_client.get(url)
                    assert r.status_code == 200 and _total(r) == number, (query, label)

    def test_technician_tiles_count_their_own_work(self, app, world):
        client = _as(app, world['tech'])
        tiles = _tiles(client.get('/'))
        assert tiles['All open'][0] == 2 and tiles['Overdue'][0] == 1
        for label, (number, url) in tiles.items():
            assert _total(client.get(url)) == number, label

    def test_next_to_work_on_order(self, app, world):
        with app.app_context():
            filters = {'site_id': world['here'], 'site_ids': [world['here']]}
            found = [wo.title for wo in analytics.next_work_orders(filters, TODAY)]
            assert found == ['RD late high', 'RD due today', 'RD late low', 'RD due soon', 'RD no date']
            assert len(analytics.next_work_orders(filters, TODAY, limit=2)) == 2

    def test_next_to_work_on_respects_site_scope(self, app, world):
        with app.app_context():
            found = analytics.next_work_orders({'site_id': None, 'site_ids': [world['there']]}, TODAY)
            assert [wo.title for wo in found] == ['RD elsewhere']


class TestActivity:
    def test_comments_and_status_changes_in_one_list(self, app, world):
        client, wo_id = _as(app, world['tech']), world['ids']['soon']
        client.post(f'/add_work_order_comment/{wo_id}', data={'content': 'First <b>note</b>'})
        client.post(f'/change_work_order_status/{wo_id}', data={'new_status': 'In Progress', 'note': 'On my way'})
        page = client.get(f'/edit_work_order/{wo_id}').get_data(as_text=True)
        assert 'First <b>note</b>' not in page
        assert page.index('First &lt;b&gt;note') < page.index('On my way')


# The tests below change data, so they stay after the ones that count it.

def _work(app, world, title, site='here', **fields):
    """A fresh open work order in one of the two sites."""
    from application.models import Category, Facility, Priority, WorkOrder
    from main import db
    with app.app_context():
        site_id = world[site]
        wo = WorkOrder(**{**dict(site_id=site_id, facility_id=Facility.query.filter_by(site_id=site_id).first().id,
                                 title=title, status='Open', source='Manual', category_id=Category.query.first().id,
                                 priority_id=Priority.query.filter_by(name='Low').one().id), **fields})
        db.session.add(wo)
        db.session.flush()
        wo.assign_number()
        db.session.commit()
        return wo.id


def _wo(app, work_order_id):
    from application.models import WorkOrder
    from main import db
    db.session.expire_all()
    return db.session.get(WorkOrder, work_order_id)


class TestBulkChanges:
    def test_assign_priority_and_status_together(self, app, admin_client, world):
        from application.models import AuditLog, Priority
        ids = [_work(app, world, f'RD bulk {n}') for n in range(2)]
        with app.app_context():
            high = Priority.query.filter_by(name='High').one().id
        r = admin_client.post('/work_orders/bulk', data={
            'ids': ids, 'assigned_to_id': world['tech'], 'priority_id': high, 'status': 'In Progress',
            'back': 'sort=due&page=2'})
        assert r.status_code == 302 and r.headers['Location'].endswith('/work_orders?sort=due&page=2')
        with app.app_context():
            for i in ids:
                wo = _wo(app, i)
                assert (wo.assigned_to_id, wo.priority_id, wo.status) == (world['tech'], high, 'In Progress')
                assert wo.started_at and wo.status_history[0].to_status == 'In Progress'
                fields = {a.field for a in AuditLog.query.filter_by(entity_type='WorkOrder', entity_id=i)}
                assert {'assigned_to_id', 'priority_id', 'status'} <= fields

    def test_a_move_the_workflow_forbids_is_skipped_whole(self, app, admin_client, world):
        good = _work(app, world, 'RD bulk open')
        bad = _work(app, world, 'RD bulk finished', status='Completed')
        r = admin_client.post('/work_orders/bulk', data={
            'ids': [good, bad], 'status': 'On Hold', 'assigned_to_id': world['tech']}, follow_redirects=True)
        page = r.get_data(as_text=True)
        assert 'updated.' in page and 'Not changed:' in page
        with app.app_context():
            assert (_wo(app, good).status, _wo(app, good).assigned_to_id) == ('On Hold', world['tech'])
            assert (_wo(app, bad).status, _wo(app, bad).assigned_to_id) == ('Completed', None)

    def test_closing_needs_a_resolution(self, app, admin_client, world):
        done = _work(app, world, 'RD bulk close', status='Completed')
        r = admin_client.post('/work_orders/bulk', data={'ids': [done], 'status': 'Closed'}, follow_redirects=True)
        assert 'A resolution is required' in r.get_data(as_text=True)
        with app.app_context():
            assert _wo(app, done).status == 'Completed'

    def test_unassign(self, app, admin_client, world):
        i = _work(app, world, 'RD bulk unassign', assigned_to_id=world['tech'])
        admin_client.post('/work_orders/bulk', data={'ids': [i], 'assigned_to_id': '0'})
        with app.app_context():
            assert _wo(app, i).assigned_to_id is None

    def test_technician_cannot_reach_another_site_or_change_half_the_list(self, app, world):
        mine, theirs = _work(app, world, 'RD bulk mine'), _work(app, world, 'RD bulk theirs', site='there')
        r = _as(app, world['tech']).post('/work_orders/bulk', data={'ids': [mine, theirs], 'status': 'In Progress'})
        assert r.status_code == 403
        with app.app_context():
            assert _wo(app, mine).status == _wo(app, theirs).status == 'Open'

    def test_technician_cannot_assign_someone_outside_their_site(self, app, world):
        with app.app_context():
            other = _user(app, 'rd-tech-there@test.com', 3, world['there'])
        i = _work(app, world, 'RD bulk outsider')
        assert _as(app, world['tech']).post('/work_orders/bulk', data={'ids': [i], 'assigned_to_id': other}).status_code == 400

    def test_requester_is_refused_and_sees_no_checkboxes(self, app, world):
        client = _as(app, world['staff'])
        i = _work(app, world, 'RD bulk requester', requester_id=world['staff'])
        assert client.post('/work_orders/bulk', data={'ids': [i], 'status': 'Cancelled'}).status_code == 403
        assert 'name="ids"' not in client.get('/work_orders').get_data(as_text=True)

    @pytest.mark.parametrize('data', [{'status': 'Nope'}, {'priority_id': '99999'}, {'assigned_to_id': '99999'}])
    def test_made_up_values_are_refused(self, app, admin_client, world, data):
        assert admin_client.post('/work_orders/bulk', data={'ids': [world['ids']['soon']], **data}).status_code == 400

    def test_nothing_selected_or_chosen_changes_nothing(self, admin_client, world):
        for data, text in (({'status': 'On Hold'}, 'Select at least one'), ({'ids': [world['ids']['soon']]}, 'Choose what to change'),
                           ({'ids': list(range(1, 102)), 'status': 'On Hold'}, 'at most 100')):
            assert text in admin_client.post('/work_orders/bulk', data=data, follow_redirects=True).get_data(as_text=True)


class TestSplitView:
    def test_shows_the_chosen_work_order_beside_the_list(self, admin_client, world):
        r = admin_client.get(f'/work_orders?view=split&site_filter={world["here"]}&open={world["ids"]["soon"]}')
        panel = r.get_data(as_text=True).split('id="split-panel"')[1]
        assert r.status_code == 200 and '<h2>RD due soon</h2>' in panel and 'Update' in panel

    def test_opens_the_first_one_by_default(self, admin_client, world):
        r = admin_client.get(f'/work_orders?view=split&site_filter={world["here"]}&sort=due')
        assert '<h2>RD late low</h2>' in r.get_data(as_text=True)

    @pytest.mark.parametrize('user', ['tech', 'staff'])
    def test_other_peoples_work_stays_closed(self, app, world, user):
        assert _as(app, world[user]).get(f'/work_orders?view=split&open={world["ids"]["elsewhere"]}').status_code == 403

    def test_requester_gets_no_controls(self, app, world):
        page = _as(app, world['staff']).get(f'/work_orders?view=split&open={world["ids"]["late-high"]}').get_data(as_text=True)
        assert '<h2>RD late high</h2>' in page and 'split-status' not in page


class TestQuickSearch:
    def test_needs_a_login(self, client):
        assert client.get('/search/suggest?q=RD').status_code == 302

    def test_finds_work_with_links(self, admin_client, world):
        rows = admin_client.get('/search/suggest?q=RD late low').get_json()
        assert rows and rows[0]['url'] == f'/edit_work_order/{world["ids"]["late-low"]}'

    # One signed-in person per test: Flask-Login remembers the first one it
    # sees for as long as the shared test context lives.
    @pytest.mark.parametrize('path', ['/search/suggest?q=', '/search?q='])
    @pytest.mark.parametrize('user, title, key, found', [
        ('staff', 'RD late high', 'late-high', True), ('staff', 'RD late low', 'late-low', False),
        ('tech', 'RD late low', 'late-low', True), ('tech', 'RD elsewhere', 'elsewhere', False)])
    def test_everyone_sees_only_what_they_may_open(self, app, world, path, user, title, key, found):
        page = _as(app, world[user]).get(path + title).get_data(as_text=True)
        assert (f'/edit_work_order/{world["ids"][key]}' in page) is found

    @pytest.mark.parametrize('user, found', [('tech', True), ('staff', False)])
    def test_vendors_and_projects_are_for_staff_only(self, app, world, user, found):
        from application.models import Vendor
        from main import db
        with app.app_context():
            if not Vendor.query.filter_by(name='Zebra Quicksearch Co').first():
                db.session.add(Vendor(name='Zebra Quicksearch Co'))
                db.session.commit()
        assert bool(_as(app, world[user]).get('/search/suggest?q=Zebra').get_json()) is found


class TestRequestForm:
    def _data(self, app, world):
        from application.models import Category, Facility, Priority
        with app.app_context():
            return {'site_id': world['here'], 'facility_id': Facility.query.filter_by(site_id=world['here']).first().id,
                    'room_id': 0, 'title': 'RD from the form', 'description': 'It drips',
                    'category_id': Category.query.first().id, 'priority_id': Priority.query.filter_by(name='Medium').one().id}

    def test_starts_with_medium_priority_and_no_category(self, app, world):
        page = _as(app, world['staff']).get('/request_work_order').get_data(as_text=True)
        assert re.search(r'<option selected value="\d+">Medium', page) and 'Choose…' in page

    def test_category_must_be_chosen(self, app, world):
        r = _as(app, world['staff']).post('/request_work_order', data={**self._data(app, world), 'category_id': 0})
        assert r.status_code == 200 and 'id="form-errors"' in r.get_data(as_text=True)

    def test_confirms_with_the_number(self, app, world):
        r = _as(app, world['staff']).post('/request_work_order', data=self._data(app, world))
        assert r.status_code == 302 and 'submitted=1' in r.headers['Location']
        page = _as(app, world['staff']).get(r.headers['Location']).get_data(as_text=True)
        assert re.search(r'Its number is WO-\d+', page)

    def test_confirmation_is_only_for_the_requester(self, admin_client, world):
        page = admin_client.get(f'/edit_work_order/{world["ids"]["late-high"]}?submitted=1').get_data(as_text=True)
        assert 'Its number is' not in page
