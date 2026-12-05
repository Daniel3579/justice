import pytest
from unittest.mock import Mock
from render import build_context
from schemas import CaseFacts, Composed

def test_register_login(api):
    c,_=api; data={'email':' A@B.ru ','password':'secret1'}
    r=c.post('/auth/register',json=data); assert r.status_code==200
    assert c.post('/auth/login',json=data).status_code==200
    assert c.get('/me',headers={'Authorization':'Bearer '+r.json()['access_token']}).json()['email']=='a@b.ru'

def test_duplicate(api,auth):
    assert api[0].post('/auth/register',json={'email':'test@example.com','password':'secret123'}).status_code==409

def test_short_password(api):
    assert api[0].post('/auth/register',json={'email':'a@b.ru','password':'123'}).status_code==400

def test_wrong_password(api,auth):
    assert api[0].post('/auth/login',json={'email':'test@example.com','password':'wrong'}).status_code==401

def test_unauthorized(api):
    c,_=api; assert c.post('/generate',json={'text':'test'}).status_code==401
    assert c.get('/me',headers={'Authorization':'Bearer bad'}).status_code==401

@pytest.mark.parametrize('text',['   ','a'*8001])
def test_invalid_generate(api,auth,text):
    assert api[0].post('/generate',json={'text':text},headers=auth).status_code==400

def test_generate(api,auth,monkeypatch):
    c,m=api; f=Mock(return_value={'isk':'Иск'}); monkeypatch.setattr(m,'generate_case',f)
    assert c.post('/generate',json={'text':' test '},headers=auth).json()=={'isk':'Иск'}
    f.assert_called_once_with('test')

def test_generate_error(api,auth,monkeypatch):
    c,m=api; monkeypatch.setattr(m,'generate_case',Mock(side_effect=RuntimeError('LLM error')))
    r=c.post('/generate',json={'text':'test'},headers=auth); assert r.status_code==500 and 'LLM error' in r.json()['error']

def test_chat(api,auth,monkeypatch):
    c,m=api; monkeypatch.setattr(m,'handle_chat',Mock(return_value={'type':'answer','answer':'ok'}))
    assert c.post('/chat',json={'message':'Вопрос?'},headers=auth).json()['answer']=='ok'

@pytest.mark.parametrize('fmt,prefix',[('docx',b'PK'),('pdf',b'%PDF'),('md',None)])
def test_export(api,auth,fmt,prefix):
    context=build_context(CaseFacts(price=1000),Composed())
    r=api[0].post('/export/'+fmt,json={'context':context},headers=auth)
    assert r.status_code==200 and r.headers['content-disposition'].endswith('.'+fmt+'"')
    if prefix: assert r.content.startswith(prefix)
    else: assert 'ИСКОВОЕ' in r.text.upper()

def test_admin_forbidden(api,auth):
    assert api[0].get('/admin/stats',headers=auth).status_code==403

def test_admin_upload(api,db,monkeypatch,tmp_path):
    c,m=api; monkeypatch.setattr(db,'ADMIN_EMAILS',['admin@example.com']); monkeypatch.setattr(m,'DOCUMENTS_PATH',tmp_path)
    token=c.post('/auth/register',json={'email':'admin@example.com','password':'secret123'}).json()['access_token']; h={'Authorization':'Bearer '+token}
    assert c.post('/admin/documents',files={'files':('law.pdf',b'%PDF-test','application/pdf')},headers=h).status_code==201
    assert (tmp_path/'law.pdf').exists()
    assert c.delete('/admin/documents/law.pdf',headers=h).status_code==204

def test_reset_api(api,auth,monkeypatch):
    c,m=api; mail=Mock(); monkeypatch.setattr(m,'send_reset_email',mail)
    assert c.post('/auth/forgot',json={'email':'test@example.com'}).status_code==204
    token=mail.call_args.args[1].split('token=')[1]
    assert c.post('/auth/reset',json={'token':token,'new_password':'newsecret'}).status_code==204
    assert c.get('/me',headers=auth).status_code==401

def test_change_password(api,auth):
    c,_=api
    assert c.post('/me/password',headers=auth,json={'current_password':'secret123','new_password':'newsecret'}).status_code==204
    assert c.post('/auth/login',json={'email':'test@example.com','password':'newsecret'}).status_code==200

def test_delete_account(api,auth):
    c,_=api
    assert c.delete('/me',headers=auth).status_code==204
    assert c.get('/me',headers=auth).status_code==401
