"""
Parts and stock: the shelf count and the history must always agree, a part
used on a work order must reach its costs and come back when removed, and
only the right people may change anything.
"""
from decimal import Decimal

import pytest

from application import stock
from tests.test_planning import get, login, person, place, work  # noqa: F401  (fixtures)


@pytest.fixture()
def shelf(app, place):
    """A fresh part with 5 on a shared shelf, 3 at 'there', and a warning level of 2."""
    from application.models import Part, PartStock, StockLocation, User
    from main import db
    with app.app_context():
        n = Part.query.count()
        part = Part(part_number=f'PT-{n}', name=f'Valve {n}', unit='each', unit_cost=Decimal('12.50'))
        shared, there = StockLocation(name=f'Shared {n}'), StockLocation(name=f'There {n}', site_id=place['there']['site'])
        db.session.add_all([part, shared, there])
        db.session.flush()
        keeper = db.session.get(User, place['spec'])
        row = stock.change(part, shared, 5, stock.RECEIVED, keeper)
        row.min_level = 2
        far = stock.change(part, there, 3, stock.RECEIVED, keeper)
        db.session.commit()
        return {'part': part.id, 'number': part.part_number, 'name': part.name, 'shared': shared.id, 'there': there.id,
                'row': row.id, 'far': far.id}


def held(shelf, key='row'):
    from application.models import PartStock
    return get(PartStock, shelf[key]).quantity


def history(shelf):
    from application.models import StockMovement
    return [(m.reason, float(m.change), float(m.balance))
            for m in StockMovement.query.filter_by(part_id=shelf['part'], location_id=shelf['shared']).order_by(StockMovement.id)]


class TestUsingParts:
    def test_stock_goes_down_and_cost_goes_up(self, app, place, login, shelf):
        from application.models import StockMovement, WorkOrder
        with app.app_context():
            i = work(place, 'PT use')
        login(place['tech']).post(f'/use_part/{i}', data={'stock_id': shelf['row'], 'quantity': '2'})
        with app.app_context():
            wo = get(WorkOrder, i)
            entry = wo.materials[0]
            assert (entry.description, entry.quantity, entry.unit_cost, entry.part_id) == (shelf['name'], 2, Decimal('12.50'), shelf['part'])
            assert wo.cost_record.material_cost == wo.cost_record.total_cost == Decimal('25.00')
            assert held(shelf) == 3
            assert StockMovement.query.filter_by(work_order_id=i).one().user_id == place['tech']

    def test_removing_the_material_returns_it(self, app, place, admin_client, shelf):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'PT return')
        admin_client.post(f'/use_part/{i}', data={'stock_id': shelf['row'], 'quantity': '4'})
        with app.app_context():
            m = get(WorkOrder, i).materials[0].id
        admin_client.post(f'/delete_work_order_material/{m}')
        with app.app_context():
            assert held(shelf) == 5 and get(WorkOrder, i).cost_record.material_cost == 0
            assert history(shelf) == [('Received', 5, 5), ('Used', -4, 1), ('Returned', 4, 5)]

    @pytest.mark.parametrize('quantity', ['6', '0', '-1', '', 'two'])
    def test_never_below_zero_and_nothing_half_done(self, app, place, login, shelf, quantity):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'PT too many')
        login(place['tech']).post(f'/use_part/{i}', data={'stock_id': shelf['row'], 'quantity': quantity})
        with app.app_context():
            assert held(shelf) == 5 and get(WorkOrder, i).materials == [] and len(history(shelf)) == 1

    def test_not_from_another_sites_shelf(self, app, place, login, shelf):
        with app.app_context():
            i = work(place, 'PT other shelf')
        client = login(place['tech'])
        assert f'There {shelf["number"][3:]}' not in client.get(f'/edit_work_order/{i}').get_data(as_text=True)
        client.post(f'/use_part/{i}', data={'stock_id': shelf['far'], 'quantity': '1'})
        with app.app_context():
            assert held(shelf, 'far') == 3

    @pytest.mark.parametrize('role, site', [('tech', 'there'), ('staff', 'here')])
    def test_only_for_work_you_manage(self, app, place, login, shelf, role, site):
        with app.app_context():
            i = work(place, 'PT refused', site=site, requester_id=place['staff'])
        assert login(place[role]).post(f'/use_part/{i}', data={'stock_id': shelf['row'], 'quantity': '1'}).status_code == 403

    def test_free_text_materials_leave_stock_alone(self, app, place, admin_client, shelf):
        from application.models import WorkOrder
        with app.app_context():
            i = work(place, 'PT free text')
        admin_client.post(f'/add_work_order_material/{i}', data={'description': 'Duct tape', 'quantity': '1', 'unit_cost': '4', 'vendor_id': '0'})
        with app.app_context():
            m = get(WorkOrder, i).materials[0]
            assert m.part_id is None and get(WorkOrder, i).cost_record.total_cost == 4
            m = m.id
        r = admin_client.post(f'/delete_work_order_material/{m}', follow_redirects=True)
        assert 'Material removed.' in r.get_data(as_text=True)


class TestChangingStock:
    def change(self, client, shelf, **data):
        return client.post(f'/change_stock/{shelf["part"]}', follow_redirects=True, data={
            f'stock-{k}': v for k, v in {'action': 'receive', 'location_id': shelf['shared'], 'to_location_id': 0, **data}.items()})

    def test_receive_count_and_move(self, app, place, login, shelf):
        client = login(place['spec'])
        self.change(client, shelf, quantity='10', min_level='4')
        self.change(client, shelf, action='count', quantity='12', note='Two missing')
        self.change(client, shelf, action='move', to_location_id=shelf['there'], quantity='2')
        with app.app_context():
            assert history(shelf) == [('Received', 5, 5), ('Received', 10, 15), ('Counted', -3, 12), ('Moved', -2, 10)]
            assert held(shelf) == 10 and held(shelf, 'far') == 5

    @pytest.mark.parametrize('data, text', [
        ({'action': 'move', 'quantity': '99', 'to': True}, 'has only 5'),
        ({'action': 'move', 'quantity': '1'}, 'Choose where'),
        ({'action': 'move', 'quantity': '1', 'same': True}, 'different place'),
        ({'quantity': '0'}, 'above zero'), ({'quantity': '-3'}, 'zero or more'), ({'quantity': ''}, 'zero or more')])
    def test_impossible_changes_are_explained(self, app, place, login, shelf, data, text):
        if data.pop('to', None):
            data = {**data, 'to_location_id': shelf['there']}
        if data.pop('same', None):
            data = {**data, 'to_location_id': shelf['shared']}
        assert text in self.change(login(place['spec']), shelf, **data).get_data(as_text=True)
        with app.app_context():
            assert held(shelf) == 5 and held(shelf, 'far') == 3 and len(history(shelf)) == 1

    @pytest.mark.parametrize('role', ['tech', 'staff'])
    def test_technicians_and_requesters_cannot_edit(self, place, login, shelf, role):
        client, i = login(place[role]), shelf['part']
        for path in (f'/change_stock/{i}', f'/edit_part/{i}', '/add_part', '/stock_locations', f'/delete_stock_location/{shelf["shared"]}'):
            assert client.post(path, data={}).status_code == 403

    def test_requesters_cannot_look_either(self, place, login, shelf):
        client = login(place['staff'])
        assert client.get('/parts').status_code == client.get(f'/edit_part/{shelf["part"]}').status_code == 403


class TestPartPages:
    def test_technician_sees_shared_stock_but_not_other_sites(self, place, login, shelf):
        client, n = login(place['tech']), shelf['number'][3:]
        for path in ('/parts?search=' + shelf['number'], f'/edit_part/{shelf["part"]}'):
            page = client.get(path).get_data(as_text=True)
            assert f'Shared {n}' in page and f'There {n}' not in page

    def test_low_list(self, app, place, admin_client, shelf):
        assert shelf['name'] not in admin_client.get('/parts?show=low').get_data(as_text=True)
        TestChangingStock().change(admin_client, shelf, action='count', quantity='2')
        assert shelf['name'] in admin_client.get('/parts?show=low').get_data(as_text=True)

    def test_add_and_duplicate_number(self, app, admin_client):
        from application.models import Part
        data = {'name': 'Ballast', 'part_number': 'BL-1', 'unit': 'each', 'unit_cost': '9.99', 'vendor_id': '0'}
        assert admin_client.post('/add_part', data=data).status_code == 302
        r = admin_client.post('/add_part', data={**data, 'part_number': 'bl-1'})
        assert 'already has this number' in r.get_data(as_text=True)
        with app.app_context():
            assert Part.query.filter_by(name='Ballast').one().unit_cost == Decimal('9.99')

    def test_a_place_with_parts_cannot_be_removed(self, app, admin_client, shelf):
        from application.models import StockLocation
        r = admin_client.post(f'/delete_stock_location/{shelf["shared"]}', follow_redirects=True)
        assert 'still has parts' in r.get_data(as_text=True)
        with app.app_context():
            assert get(StockLocation, shelf['shared']).is_active

    def test_search_finds_parts_for_staff_roles(self, place, login, shelf):
        rows = login(place['tech']).get(f'/search/suggest?q={shelf["number"]}').get_json()
        assert shelf['name'] in [r['title'] for r in rows if r['group'] == 'Parts']

    def test_search_hides_parts_from_requesters(self, place, login, shelf):
        assert login(place['staff']).get(f'/search/suggest?q={shelf["number"]}').get_json() == []


class TestLowStockNotice:
    def test_once_when_it_becomes_low_then_weekly(self, app, place, shelf):
        from application.models import NotificationLog, User, PartStock
        from application.notifications import _notify_low_stock
        from datetime import datetime, timedelta, timezone
        from main import db
        with app.app_context():
            row = db.session.get(PartStock, shelf['row'])
            sent = lambda: NotificationLog.query.filter_by(event_type='low_stock', entity_id=shelf['row'], user_id=place['spec']).count()
            stock.change(row.part, row.location, -2, stock.USED, None)
            assert sent() == 0
            stock.change(row.part, row.location, -1, stock.USED, None)
            stock.change(row.part, row.location, -1, stock.USED, None)
            today = datetime.now(timezone.utc).date()
            _notify_low_stock(today)
            assert sent() == 1
            _notify_low_stock(today + timedelta(days=7))
            assert sent() == 2
            db.session.commit()

    def test_can_be_switched_off(self, app, admin_client):
        page = admin_client.get('/notification_preferences').get_data(as_text=True)
        assert 'name="low_stock"' in page
