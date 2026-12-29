"""QR labels and the page behind them: who may open it, what a requester may
see of other people's reports, and that "Report a problem here" knows where."""
import re

import pytest

from tests.test_planning import login, person, place, work  # noqa: F401  (fixtures)


class TestScanPage:
    @pytest.mark.parametrize('kind', ['room', 'facility', 'asset'])
    def test_shows_open_work_and_history(self, app, place, login, kind):
        asset = place['here']['asset']
        with app.app_context():
            work(place, f'SC open {kind}', asset_id=asset)
            work(place, f'SC done {kind}', asset_id=asset, status='Completed')
            work(place, f'SC elsewhere {kind}', site='there', asset_id=place['there']['asset'])
        page = login(place['tech']).get(f'/scan/{kind}/{place["here"][kind]}').get_data(as_text=True)
        assert f'SC open {kind}' in page and f'SC done {kind}' in page and f'SC elsewhere {kind}' not in page

    def test_requester_sees_own_reports_and_only_counts_others(self, app, place, login):
        with app.app_context():
            work(place, 'SC mine', requester_id=place['staff'])
            work(place, 'SC private matter')
        page = login(place['staff']).get(f'/scan/room/{place["here"]["room"]}').get_data(as_text=True)
        assert 'SC mine' in page and 'SC private matter' not in page
        assert re.search(r'\d+ other problems? ha(s|ve) already been reported', page)

    @pytest.mark.parametrize('role', ['tech', 'staff'])
    @pytest.mark.parametrize('kind', ['room', 'facility', 'asset'])
    def test_not_at_another_site(self, place, login, role, kind):
        assert login(place[role]).get(f'/scan/{kind}/{place["there"][kind]}').status_code == 403

    def test_unknown_things(self, admin_client):
        assert admin_client.get('/scan/room/999999').status_code == admin_client.get('/scan/user/1').status_code == 404

    def test_after_signing_in_you_land_on_the_scanned_place(self, app, client, place):
        path = f'/scan/room/{place["here"]["room"]}'
        r = client.get(path)
        assert r.status_code == 302 and '/login?next=' in r.headers['Location']
        r = client.post(r.headers['Location'], data={'email': 'user@test.com', 'password': 'Regular@Password1'})
        assert r.status_code == 302 and r.headers['Location'].endswith(path)


class TestReportHere:
    def test_link_fills_in_the_place(self, place, login):
        client, here = login(place['staff']), place['here']
        page = client.get(f'/scan/asset/{here["asset"]}').get_data(as_text=True)
        form = client.get(re.search(r'href="(/request_work_order\?[^"]+)"', page).group(1)).get_data(as_text=True)
        assert f'<option selected value="{here["facility"]}">' in form and f'<option selected value="{here["room"]}">' in form
        assert 'About PL-here, Boiler' in form

    def _report(self, app, place, **more):
        from application.models import Category, Priority
        with app.app_context():
            return {'site_id': place['here']['site'], 'facility_id': place['here']['facility'], 'room_id': place['here']['room'],
                    'title': 'SC from label', 'category_id': Category.query.first().id, 'priority_id': Priority.query.first().id, **more}

    def test_request_is_linked_to_the_asset(self, app, place, login):
        from application.models import WorkOrder
        r = login(place['staff']).post('/request_work_order', data=self._report(app, place, asset_id=place['here']['asset'], title='SC linked'))
        assert r.status_code == 302
        with app.app_context():
            assert WorkOrder.query.filter_by(title='SC linked').one().asset_id == place['here']['asset']

    @pytest.mark.parametrize('asset', ['there', 'missing', 'text'])
    def test_other_assets_are_ignored(self, app, place, login, asset):
        from application.models import WorkOrder
        value = {'there': place['there']['asset'], 'missing': 999999, 'text': ''}[asset]
        login(place['staff']).post('/request_work_order', data=self._report(app, place, asset_id=value, title=f'SC {asset}'))
        with app.app_context():
            assert WorkOrder.query.filter_by(title=f'SC {asset}').one().asset_id is None

    @pytest.mark.parametrize('query', ['asset_id=999999', 'facility_id=x&room_id=y', 'facility_id=999999'])
    def test_odd_links_show_the_normal_form(self, place, login, query):
        assert login(place['staff']).get(f'/request_work_order?{query}').status_code == 200

    def test_link_to_another_site_fills_in_nothing(self, place, login):
        page = login(place['staff']).get(f'/request_work_order?asset_id={place["there"]["asset"]}').get_data(as_text=True)
        assert 'About PL-there' not in page and 'Planning There Hall' not in page


class TestLabels:
    @pytest.mark.parametrize('kind, text', [('room', 'Room P1'), ('facility', 'Planning Here Hall'), ('asset', 'PL-here')])
    def test_one_label_per_place_of_your_site(self, place, login, kind, text):
        page = login(place['tech']).get(f'/labels?kind={kind}').get_data(as_text=True)
        sheet = page.split('class="lb-sheet')[1]
        assert text in sheet and '<svg' in sheet and 'There' not in sheet

    def test_single_label(self, place, login):
        page = login(place['spec']).get(f'/labels?kind=asset&only={place["there"]["asset"]}').get_data(as_text=True)
        assert page.count('<svg') == 1 and 'PL-there' in page

    def test_technician_cannot_print_another_sites_label(self, place, login):
        page = login(place['tech']).get(f'/labels?kind=asset&only={place["there"]["asset"]}').get_data(as_text=True)
        assert '<svg' not in page

    def test_requesters_are_refused(self, place, login):
        assert login(place['staff']).get('/labels').status_code == 403

    def test_names_are_escaped(self, app, place, admin_client):
        from application.models import Room
        from main import db
        with app.app_context():
            room = Room(site_id=place['here']['site'], facility_id=place['here']['facility'], room_number='X9', room_name='<script>x</script>')
            db.session.add(room)
            db.session.commit()
            i = room.id
        assert '<script>x' not in admin_client.get(f'/labels?only={i}').get_data(as_text=True)
