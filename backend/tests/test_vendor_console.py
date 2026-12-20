from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
import jwt

from app import vendor_console as vendor
from app.scripts import provision_vendor as bootstrap
from app.modules.licensing.service import LicenseService
from test_opd_workflow_integration import database, db


@pytest.fixture
def console(tmp_path, monkeypatch):
    data = tmp_path/'vendor'
    monkeypatch.setattr(vendor, 'DATA_DIR', data)
    monkeypatch.setattr(bootstrap, 'DATA_DIR', data)
    bootstrap.provision_vendor('vendor_test', 'Vendor-Test-Password-123')
    with TestClient(vendor.app) as client:
        yield client, data


def sign_in(client):
    response = client.post('/api/login',json={'username':'vendor_test','password':'Vendor-Test-Password-123'})
    assert response.status_code == 200
    return {'X-CSRF-Token':response.json()['csrf']}


def test_vendor_requires_own_authentication_and_csrf(console):
    client, data = console
    assert client.get('/api/catalog').status_code == 401
    assert client.post('/api/login',json={'username':'saveon_admin','password':'not-a-vendor-account'}).status_code == 401
    headers = sign_in(client)
    assert client.post('/api/hospitals',json={'id':str(uuid4()),'name':'Hospital'}).status_code == 403
    assert client.post('/api/hospitals',headers=headers,json={'id':str(uuid4()),'name':'Hospital'}).status_code == 200
    assert (data/'signing-private.pem').stat().st_mode & 0o777 == 0o600
    assert client.get('/api/catalog').headers['cache-control'] == 'no-store'


def test_vendor_can_issue_change_remove_and_suspend_modules(console):
    client, data = console
    headers = sign_in(client)
    hospital_id = str(uuid4())
    assert client.post('/api/hospitals',headers=headers,json={'id':hospital_id,'name':'Combination Hospital'}).status_code == 200
    expiry = (datetime.now(UTC)+timedelta(days=30)).isoformat()
    issued=[]
    for modules in [['M08','M10'],['M16','M18'],['M19'],['M10','M16'],['M08','M10','M16','M18']]:
        response = client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':modules,'expires_at':expiry})
        assert response.status_code == 200, response.text
        issued.append(response.json())
        settings = SimpleNamespace(hospital_id=hospital_id,license_public_key=(data/'signing-public.pem').read_text(),app_env='production',license_enforcement=True)
        claims = LicenseService(Mock(), settings).decode(response.json()['token'])
        assert set(claims.modules) == set(modules)
    assert [item['revision'] for item in issued] == [1,2,3,4,5]
    response = client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':[],'expires_at':expiry,'status':'suspended'})
    assert response.status_code == 200 and response.json()['included_modules'] == []
    assert jwt.decode(response.json()['token'], options={"verify_signature": False})['status'] == 'suspended'
    assert client.get(f'/api/hospitals/{hospital_id}/license').text == response.json()['token']
    assert client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':['M23'],'expires_at':expiry}).status_code == 422
    assert client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':[],'expires_at':expiry}).status_code == 422


def test_vendor_does_not_reset_existing_credentials(console):
    client, data = console
    result = bootstrap.provision_vendor('different-name','Different-Test-Password-123')
    assert not result['created'] and result['username'] == 'vendor_test'
    sign_in(client)


def test_vendor_publish_updates_hospital_and_removes_access(console, db, monkeypatch):
    from app.main import app as hospital_app
    from app.core.config import get_settings
    from app.core.database import get_db
    client, data = console
    settings = get_settings()
    hospital_id = str(uuid4())
    monkeypatch.setattr(settings, 'license_enforcement', True)
    monkeypatch.setattr(settings, 'hospital_id', hospital_id)
    monkeypatch.setattr(settings, 'license_public_key', (data/'signing-public.pem').read_text())
    headers = sign_in(client)
    client.post('/api/hospitals',headers=headers,json={'id':hospital_id,'name':'Publish Test','api_url':'http://127.0.0.1:8123/api/v1'})
    original = hospital_app.dependency_overrides.copy()
    hospital_app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(hospital_app) as hospital:
            monkeypatch.setattr(vendor.httpx, 'post', lambda url, **kwargs: hospital.post('/api/v1/licensing/vendor/activate',json=kwargs['json']))
            expiry = (datetime.now(UTC)+timedelta(days=30)).isoformat()
            for modules in [['M08','M10','M16','M18'], ['M16']]:
                result=client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':modules,'expires_at':expiry,'publish':True})
                assert result.status_code == 200 and result.json()['published']
                assert set(LicenseService(db).status()['purchased_modules']) == set(modules)
            access=hospital.get('/api/v1/licensing/access').json()['modules']
            assert 'M16' in access and not {'M08','M10','M18'} & set(access)
            assert client.post(f'/api/hospitals/{hospital_id}/license',headers=headers,json={'modules':[],'status':'suspended','expires_at':expiry,'publish':True}).json()['published']
            assert hospital.get('/api/v1/licensing/access').json()['modules'] == []
    finally:
        hospital_app.dependency_overrides.clear();hospital_app.dependency_overrides.update(original)


@pytest.mark.skipif(__import__('os').environ.get('HMS_RUN_BROWSER_TESTS') != '1', reason='Enable real browser checks')
def test_vendor_browser_grants_and_revokes(console, tmp_path):
    import os, socket, subprocess, threading, time
    from pathlib import Path
    import uvicorn
    _, data = console
    sock = socket.socket(); sock.bind(('127.0.0.1', 0)); port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(vendor.app, log_level='error', lifespan='off'))
    thread = threading.Thread(target=lambda: server.run(sockets=[sock]), daemon=True); thread.start()
    script = tmp_path/'vendor-browser.cjs'
    script.write_text(r'''
const {chromium}=require(process.env.HMS_PLAYWRIGHT_MODULE);
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1400,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(process.env.HMS_VENDOR_URL);
  await page.getByLabel('Username',{exact:true}).fill('vendor_test');
  await page.getByLabel('Password',{exact:true}).fill('Vendor-Test-Password-123');
  await page.getByRole('button',{name:'Sign in',exact:true}).click();
  await page.locator('#workspace').waitFor({state:'visible'});
  await page.getByText('Register or update hospital',{exact:true}).click();
  await page.getByLabel('Hospital ID',{exact:true}).fill(process.env.HMS_VENDOR_HOSPITAL);
  await page.getByLabel('Hospital name',{exact:true}).fill('Browser Hospital');
  await page.getByRole('button',{name:'Save hospital',exact:true}).click();
  await page.getByLabel('Choose hospital').selectOption(process.env.HMS_VENDOR_HOSPITAL);
  const set=async codes=>{for(const input of await page.locator('#modules input').all())await input.setChecked(codes.includes(await input.inputValue()))};
  await set(['M08','M10','M16','M18']);
  await page.getByLabel('Expiry',{exact:true}).fill('2027-12-31T23:59');
  await page.getByRole('button',{name:'Save module grant',exact:true}).click();
  await page.getByRole('status').filter({hasText:'Signed module grant saved'}).waitFor();
  let token=await page.locator('#token').inputValue();assert(token.split('.').length===3);
  await set(['M16']);
  await page.getByRole('button',{name:'Save module grant',exact:true}).click();
  await page.waitForFunction(old=>document.querySelector('#token').value && document.querySelector('#token').value!==old,token);
  token=await page.locator('#token').inputValue();
  assert.deepEqual(JSON.parse(Buffer.from(token.split('.')[1],'base64url')).modules,['M16']);
  await page.getByLabel('Suspend subscription').check();
  await page.getByRole('button',{name:'Save module grant',exact:true}).click();
  await page.waitForFunction(old=>document.querySelector('#token').value && document.querySelector('#token').value!==old,token);
  token=await page.locator('#token').inputValue();assert.equal(JSON.parse(Buffer.from(token.split('.')[1],'base64url')).status,'suspended');
  await page.screenshot({path:'/tmp/saveon-vendor-control.png',fullPage:true});
  await page.getByRole('button',{name:'Sign out',exact:true}).click();
  await page.locator('#login').waitFor({state:'visible'});assert.deepEqual(errors,[]);
  console.log('PASS: Vendor Super Admin sign-in, hospital registration, module grants, removal, suspension and logout.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
''')
    try:
        for _ in range(100):
            if server.started: break
            time.sleep(.05)
        result = subprocess.run(['node', str(script)], env={**os.environ, 'HMS_PLAYWRIGHT_MODULE':str(Path(__file__).resolve().parents[2]/'frontend/node_modules/playwright'), 'HMS_VENDOR_URL':f'http://127.0.0.1:{port}', 'HMS_VENDOR_HOSPITAL':str(uuid4())}, capture_output=True,text=True,timeout=90)
        assert result.returncode == 0, result.stdout+'\n'+result.stderr
        print(result.stdout)
    finally:
        server.should_exit=True; thread.join(10)
