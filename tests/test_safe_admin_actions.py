"""Administrator actions that must not destroy records or lock people out."""
import io
from uuid import uuid4

import pytest


def _site(name=None):
    from main import db
    from application.models import Site
    name = name or f'Site {uuid4().hex[:8]}'
    site = Site(site_name=name, site_acronyms='SA', site_cds=uuid4().hex[:12], site_code=uuid4().hex[:6],
                site_address='1 Test St', site_type='Elementary')
    db.session.add(site)
    db.session.commit()
    return site.id


def _user(site_id, role_id=4, status='Active'):
    from main import db
    from application.models import User
    user = User(first_name='Pat', last_name='Safe', email=f'{uuid4().hex[:10]}@example.com', status=status,
                password='unusable', role_id=role_id, site_id=site_id)
    db.session.add(user)
    db.session.commit()
    return user.id


def _work_order(site_id, **values):
    from main import db
    from application.models import Category, Priority, WorkOrder
    category = Category.query.first() or Category(name='Safe category')
    priority = Priority.query.first() or Priority(name='Safe priority', sort_order=1)
    db.session.add_all([category, priority])
    db.session.flush()
    wo = WorkOrder(site_id=site_id, title='Keep me', category_id=category.id, priority_id=priority.id,
                   source='Manual', status='Open', **values)
    db.session.add(wo)
    db.session.commit()
    return wo.id


def _get(model, row_id):
    from main import db
    from application import models
    db.session.expire_all()
    return db.session.get(getattr(models, model), row_id)


def test_site_with_records_is_not_deleted(app, admin_client):
    with app.app_context():
        site_id = _site()
        user_id = _user(site_id)
        wo_id = _work_order(site_id)
    page = admin_client.post(f'/delete_site/{site_id}', follow_redirects=True).get_data(as_text=True)
    assert 'cannot be deleted' in page
    with app.app_context():
        assert _get('Site', site_id) and _get('User', user_id) and _get('WorkOrder', wo_id)


def test_role_with_people_is_not_deleted(app, admin_client):
    with app.app_context():
        from main import db
        from application.models import Role
        role = Role(role_name=f'Role {uuid4().hex[:6]}')
        db.session.add(role)
        db.session.commit()
        role_id = role.id
        user_id = _user(_site(), role_id=role_id)
    page = admin_client.post(f'/delete_role/{role_id}', follow_redirects=True).get_data(as_text=True)
    assert 'cannot be deleted' in page
    with app.app_context():
        assert _get('Role', role_id) and _get('User', user_id)


def test_user_with_history_is_not_deleted(app, admin_client):
    with app.app_context():
        site_id = _site()
        user_id = _user(site_id)
        wo_id = _work_order(site_id, requester_id=user_id)
    page = admin_client.post(f'/delete_user/{user_id}', follow_redirects=True).get_data(as_text=True)
    assert 'Inactive' in page and 'cannot be deleted' in page
    with app.app_context():
        assert _get('User', user_id)
        assert _get('WorkOrder', wo_id).requester_id == user_id


def test_user_without_history_can_be_deleted(app, admin_client):
    with app.app_context():
        from main import db
        from application.models import NotificationPreference
        user_id = _user(_site())
        db.session.add(NotificationPreference(user_id=user_id))
        db.session.commit()
    page = admin_client.post(f'/delete_user/{user_id}', follow_redirects=True).get_data(as_text=True)
    assert 'User deleted successfully' in page
    with app.app_context():
        assert _get('User', user_id) is None


def _set_password(app, user_id):
    from werkzeug.security import generate_password_hash
    from main import db
    user = _get('User', user_id)
    user.password = generate_password_hash('Original-Pass1!')
    db.session.commit()


def test_temporary_password_is_shown_without_a_mail_server(app, admin_client, monkeypatch):
    from werkzeug.security import check_password_hash
    monkeypatch.setattr('application.email_utils._is_mail_configured', lambda: False)
    with app.app_context():
        user_id = _user(_site())
        _set_password(app, user_id)
    response = admin_client.post(f'/send_temp_password/{user_id}')
    data = response.get_json()
    assert data['success'] and data['temp_password']
    assert 'no-store' in response.headers.get('Cache-Control', '')
    with app.app_context():
        user = _get('User', user_id)
        assert user.must_change_password and check_password_hash(user.password, data['temp_password'])


def test_temporary_password_is_not_shown_when_it_was_emailed(app, admin_client, monkeypatch):
    monkeypatch.setattr('application.email_utils._is_mail_configured', lambda: True)
    monkeypatch.setattr('application.email_utils.mail.send', lambda message: None)
    with app.app_context():
        user_id = _user(_site())
    data = admin_client.post(f'/send_temp_password/{user_id}').get_json()
    assert data['success'] and 'temp_password' not in data


def test_failed_email_keeps_the_old_password(app, admin_client, monkeypatch):
    from werkzeug.security import check_password_hash

    def fail(message):
        raise OSError('mail server down')
    monkeypatch.setattr('application.email_utils._is_mail_configured', lambda: True)
    monkeypatch.setattr('application.email_utils.mail.send', fail)
    with app.app_context():
        user_id = _user(_site())
        _set_password(app, user_id)
    assert admin_client.post(f'/send_temp_password/{user_id}').status_code == 500
    with app.app_context():
        assert check_password_hash(_get('User', user_id).password, 'Original-Pass1!')


def test_only_admins_get_a_temporary_password(app, user_client):
    with app.app_context():
        user_id = _user(_site())
    response = user_client.post(f'/send_temp_password/{user_id}')
    assert response.status_code == 403 and 'temp_password' not in response.get_json()


@pytest.fixture
def people(app):
    """Everyone's status is put back, because the upload touches all users."""
    from main import db
    from application.models import User
    with app.app_context():
        name = f'Site {uuid4().hex[:8]}'
        site_id = _site(name)
        user_id = _user(site_id)
        before = {u.id: u.status for u in User.query.all()}
    yield name, user_id
    with app.app_context():
        for u in User.query.all():
            u.status = before.get(u.id, u.status)
        db.session.commit()


def _upload(client, site_name, email, **data):
    text = ('first_name,middle_name,last_name,email,role_id,site_name,rm_num,status\n'
            f'New,,Person,{email},4,{site_name},1,Active\n')
    return client.post('/bulk-upload-users', content_type='multipart/form-data', follow_redirects=True,
                       data={'csvFile': (io.BytesIO(text.encode()), 'users.csv'), **data}).get_data(as_text=True)


def test_bulk_upload_asks_before_turning_people_off(app, admin_client, people):
    from application.models import User
    site_name, user_id = people
    email = f'{uuid4().hex[:8]}@example.com'
    page = _upload(admin_client, site_name, email)
    assert 'Nothing was changed' in page
    with app.app_context():
        assert _get('User', user_id).status == 'Active'
        assert email not in [u.email for u in User.query.all()]


def test_bulk_upload_turns_people_off_when_confirmed(app, admin_client, people):
    site_name, user_id = people
    page = _upload(admin_client, site_name, f'{uuid4().hex[:8]}@example.com', confirm_deactivate='1')
    assert 'marked Inactive' in page
    with app.app_context():
        assert _get('User', user_id).status == 'Inactive'


def test_missing_page_has_the_site_design(admin_client):
    response = admin_client.get('/no-such-page')
    assert response.status_code == 404
    assert 'Page not found' in response.get_data(as_text=True)
