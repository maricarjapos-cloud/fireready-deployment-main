"""Unit/integration tests use temporary, fictional data only."""
import importlib
import os
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient


def setup_client():
    td = tempfile.TemporaryDirectory()
    os.environ['FIREREADY_DB'] = str(Path(td.name) / 'test.sqlite3')
    import app
    app.DB_PATH = os.environ['FIREREADY_DB']
    app.init_db()
    return td, app, TestClient(app.app)


def test_health_and_home():
    td, mod, client = setup_client()
    try:
        assert client.get('/health').json()['status'] == 'ok'
        r = client.get('/')
        assert r.status_code == 200
        assert 'No boarding-house guides published yet' in r.text
    finally: td.cleanup()


def test_unverified_api_fails_closed():
    td, mod, client = setup_client()
    try:
        with mod.db() as conn:
            conn.execute("INSERT INTO sites(code,title,updated_at) VALUES(?,?,?)", ('demo','Fictional Test House',mod.iso_now()))
        assert client.get('/api/sites/demo').status_code == 409
        assert 'NOT VERIFIED' in client.get('/b/demo').text
    finally: td.cleanup()


def test_verified_api_and_admin_auth():
    td, mod, client = setup_client()
    try:
        assert client.get('/admin').status_code == 401
        with mod.db() as conn:
            conn.execute("INSERT INTO sites(code,title,guide,contacts,verified,verified_by,verified_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                         ('testverified','Fictional Site', 'Only fictitious demonstration text', 'DEMO contacts', 1,
                          'Fictional representative', mod.iso_now(), mod.iso_now()))
            conn.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                         ('testadmin',mod.password_hash('safe-password-123'),'admin',mod.iso_now()))
        data = client.get('/api/sites/testverified').json()
        assert data['status'] == 'verified_by_representative'
        assert 'Fictional' in data['title']
        qr=client.get('/qr/testverified.png')
        assert qr.status_code==200 and qr.headers['content-type']=='image/png'
        assert qr.content.startswith(b'\x89PNG')
        login_page = client.get('/admin/login')
        import re
        token = re.search(r'name="csrf" value="([^"]+)"',login_page.text).group(1)
        r=client.post('/admin/login', data={'csrf':token,'username':'testadmin','password':'safe-password-123'},follow_redirects=False)
        assert r.status_code == 303
        assert client.get('/admin').status_code == 200
    finally: td.cleanup()


def test_quiz_and_csrf():
    td, mod, client = setup_client()
    try:
        assert client.post('/knowledge-check',data={'q_1':'1'}).status_code == 403
        page=client.get('/knowledge-check').text
        import re
        token=re.search(r'name="csrf" value="([^"]+)"',page).group(1)
        r=client.post('/knowledge-check',data={'csrf':token,'q_1':'1','q_2':'1','q_3':'1'})
        assert r.status_code==200
        assert 'Your score: 3/3' in r.text
        with mod.db() as conn:
            assert conn.execute('SELECT COUNT(*) AS n FROM attempts').fetchone()['n'] == 1
    finally: td.cleanup()


def test_draft_update_requires_owner_approval_and_records_history():
    import re
    td, mod, client = setup_client()
    try:
        with mod.db() as conn:
            conn.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                         ('checker',mod.password_hash('test-long-password-123'),'admin',mod.iso_now()))
            conn.execute("INSERT INTO sites(code,title,updated_at) VALUES(?,?,?)",
                         ('sitecode','Fictional Location',mod.iso_now()))
        login_html=client.get('/admin/login').text
        token=re.search(r'name="csrf" value="([^"]+)"',login_html).group(1)
        assert client.post('/admin/login',data={
            'csrf':token,'username':'checker','password':'test-long-password-123'
        },follow_redirects=False).status_code==303
        page=client.get('/admin/site/1').text
        token=re.search(r'name="csrf" value="([^"]+)"',page).group(1)
        form={'csrf':token,'title':'Fictional Location','guide':'Demonstration text only',
              'contacts':'Demo contacts','assembly_description':'Demo only',
              'publish':'yes','verified_by':'Fake verifier'}
        assert client.post('/admin/site/1',data=form).status_code==400
        with mod.db() as conn:
            assert conn.execute('SELECT verified FROM sites WHERE id=1').fetchone()['verified']==0
            assert conn.execute('SELECT COUNT(*) AS n FROM guide_versions').fetchone()['n']==0
        form['owner_consent']='yes'
        assert client.post('/admin/site/1',data=form,follow_redirects=False).status_code==303
        with mod.db() as conn:
            site=conn.execute('SELECT verified,version FROM sites WHERE id=1').fetchone()
            assert site['verified']==1 and site['version']==2
            v=conn.execute('SELECT site_id,version FROM guide_versions').fetchone()
            assert v['site_id']==1 and v['version']==2
        assert client.get('/api/sites/sitecode').status_code==200
    finally:
        td.cleanup()
