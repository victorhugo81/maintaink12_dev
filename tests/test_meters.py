"""Meter readings: a plan is due by date or by meter, whichever comes first,
and one crossing makes exactly one work order."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from application import pm
from tests.test_planning import TODAY, get, login, person, place, work  # noqa: F401  (fixtures)


@pytest.fixture()
def engine(app, place):
    """A fresh asset with a plan for every 250 run hours or a year."""
    from application.models import Asset, Category, MaintenancePlan, Priority
    from main import db
    with app.app_context():
        base = db.session.get(Asset, place['here']['asset'])
        n = Asset.query.count()
        asset = Asset(site_id=base.site_id, facility_id=base.facility_id, asset_type_id=base.asset_type_id, asset_tag=f'MT-{n}', name='Generator')
        db.session.add(asset)
        db.session.flush()
        plan = MaintenancePlan(name=f'Oil {n}', asset_id=asset.id, frequency='Annual', start_date=TODAY + timedelta(days=90),
                               meter_kind='Run hours', meter_interval=250, description='Change oil',
                               category_id=Category.query.first().id, priority_id=Priority.query.first().id)
        db.session.add(plan)
        db.session.commit()
        return {'asset': asset.id, 'plan': plan.id, 'tag': asset.asset_tag}


def read(client, engine, value, **more):
    return client.post(f'/add_meter_reading/{engine["asset"]}', data={'kind': 'Run hours', 'value': value, **more}, follow_redirects=True)


def orders(engine):
    from application.models import WorkOrder
    return WorkOrder.query.filter_by(asset_id=engine['asset']).order_by(WorkOrder.id).all()


def schedule(engine):
    from application.models import MaintenanceSchedule
    from main import db
    db.session.expire_all()
    return MaintenanceSchedule.query.filter_by(maintenance_plan_id=engine['plan']).one()


class TestReadings:
    def test_first_reading_only_starts_the_count(self, app, place, login, engine):
        read(login(place['tech']), engine, '1000')
        with app.app_context():
            assert orders(engine) == [] and schedule(engine).next_meter_value == 1250

    def test_reaching_the_interval_makes_one_work_order_and_restarts_both(self, app, place, login, engine):
        client = login(place['tech'])
        for value in ('1000', '1249.9'):
            read(client, engine, value)
        with app.app_context():
            assert orders(engine) == []
        r = read(client, engine, '1260')
        assert 'Maintenance is due' in r.get_data(as_text=True)
        read(client, engine, '1261')
        with app.app_context():
            wo, = orders(engine)
            assert (wo.source, wo.due_date, wo.maintenance_plan_id) == ('PM', TODAY, engine['plan'])
            assert wo.description == 'Run hours reached 1,260.0 h.\n\nChange oil'
            s = schedule(engine)
            assert s.next_meter_value == 1510 and s.next_due_date == pm.next_due_after(TODAY, s.plan)

    def test_many_intervals_at_once_are_one_work_order(self, app, admin_client, engine):
        read(admin_client, engine, '0'), read(admin_client, engine, '5000')
        with app.app_context():
            assert len(orders(engine)) == 1 and schedule(engine).next_meter_value == 5250

    def test_date_first_restarts_the_meter_too(self, app, admin_client, engine):
        read(admin_client, engine, '100'), read(admin_client, engine, '200')
        with app.app_context():
            pm.generate_due_work_orders(today=TODAY + timedelta(days=90))
            assert len(orders(engine)) == 1 and schedule(engine).next_meter_value == 450

    def test_a_meter_cannot_run_backwards(self, app, admin_client, engine):
        from application.models import AssetMeter
        read(admin_client, engine, '100')
        assert 'only counts up' in read(admin_client, engine, '90').get_data(as_text=True)
        with app.app_context():
            assert AssetMeter.query.filter_by(asset_id=engine['asset']).one().value == 100

    def test_a_replaced_meter_starts_over_without_a_work_order(self, app, admin_client, engine):
        read(admin_client, engine, '100'), read(admin_client, engine, '3', is_reset='y')
        with app.app_context():
            assert orders(engine) == [] and schedule(engine).next_meter_value == 253

    def test_other_meters_do_not_trigger_the_plan(self, app, admin_client, engine):
        read(admin_client, engine, '0'), read(admin_client, engine, '0', kind='Mileage'), read(admin_client, engine, '9000', kind='Mileage')
        with app.app_context():
            assert orders(engine) == []

    @pytest.mark.parametrize('data', [{'value': ''}, {'value': '-1'}, {'value': 'lots'}, {'value': '5', 'kind': 'Password'}])
    def test_bad_input_saves_nothing(self, app, admin_client, engine, data):
        from application.models import AssetMeter
        admin_client.post(f'/add_meter_reading/{engine["asset"]}', data={'kind': 'Run hours', **data})
        with app.app_context():
            assert AssetMeter.query.filter_by(asset_id=engine['asset']).count() == 0

    def test_from_the_scan_page_back_to_it(self, place, login, engine):
        r = login(place['tech']).post(f'/add_meter_reading/{engine["asset"]}', data={'kind': 'Run hours', 'value': '5', 'from_scan': '1'})
        assert r.headers['Location'].endswith(f'/scan/asset/{engine["asset"]}')


class TestWhoMayRead:
    def test_not_at_another_site(self, place, login):
        r = login(place['tech']).post(f'/add_meter_reading/{place["there"]["asset"]}', data={'kind': 'Run hours', 'value': '5'})
        assert r.status_code == 403

    def test_requesters_are_refused_and_see_no_meters(self, place, login, engine):
        client = login(place['staff'])
        assert client.post(f'/add_meter_reading/{engine["asset"]}', data={'kind': 'Run hours', 'value': '5'}).status_code == 403
        assert 'Meter readings' not in client.get(f'/scan/asset/{engine["asset"]}').get_data(as_text=True)

    def test_only_admins_remove_readings_and_only_the_latest(self, app, admin_client, engine):
        from application.models import AssetMeter, MeterReading
        read(admin_client, engine, '10'), read(admin_client, engine, '99')
        with app.app_context():
            meter = AssetMeter.query.filter_by(asset_id=engine['asset']).one()
            new, old = [r.id for r in MeterReading.query.filter_by(meter_id=meter.id).order_by(MeterReading.id.desc())]
            meter = meter.id
        admin_client.post(f'/delete_meter_reading/{old}')
        with app.app_context():
            assert get(AssetMeter, meter).value == 99
        admin_client.post(f'/delete_meter_reading/{new}')
        with app.app_context():
            assert get(AssetMeter, meter).value == 10

    @pytest.mark.parametrize('role', ['spec', 'tech', 'staff'])
    def test_others_cannot_remove(self, place, login, role):
        assert login(place[role]).post('/delete_meter_reading/1').status_code == 403


class TestPlanForm:
    def _data(self, app, engine, **more):
        from application.models import Category, Priority
        with app.app_context():
            return {'name': 'Belt', 'asset_id': engine['asset'], 'asset_type_id': '0', 'frequency': 'Monthly', 'is_active': 'y',
                    'category_id': Category.query.first().id, 'priority_id': Priority.query.first().id, 'assigned_to_id': '0', **more}

    def test_meter_is_saved_and_changing_it_recounts(self, app, admin_client, engine):
        read(admin_client, engine, '1000')
        admin_client.post(f'/edit_maintenance_plan/{engine["plan"]}', data=self._data(app, engine, meter_kind='Run hours', meter_interval='100'))
        with app.app_context():
            s = schedule(engine)
            assert (s.plan.meter_interval, s.next_meter_value) == (Decimal('100.0'), 1100)

    @pytest.mark.parametrize('data', [{'meter_kind': 'Run hours'}, {'meter_interval': '100'}])
    def test_needs_both_halves(self, app, admin_client, engine, data):
        r = admin_client.post('/add_maintenance_plan', data=self._data(app, engine, name='Half a meter', **data))
        assert 'choose which one and how often' in r.get_data(as_text=True)

    def test_plans_without_a_meter_work_as_before(self, app, admin_client, engine):
        from application.models import MaintenancePlan
        assert admin_client.post('/add_maintenance_plan', data=self._data(app, engine, name='No meter')).status_code == 302
        with app.app_context():
            plan = MaintenancePlan.query.filter_by(name='No meter').one()
            assert plan.meter_kind is None and plan.meter_interval is None
