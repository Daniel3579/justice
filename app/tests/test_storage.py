EMAIL='a@example.com'

def test_user(db):
    assert db.create_user(EMAIL,'secret1')
    assert db.check_password(EMAIL,'secret1') and not db.check_password(EMAIL,'wrong')
    assert not db.create_user(EMAIL,'secret1')

def test_session(db):
    db.create_user(EMAIL,'secret1'); token=db.create_session(EMAIL)
    assert db.user_by_token(token)['email']==EMAIL and db.user_by_token('bad') is None

def test_password(db):
    db.create_user(EMAIL,'secret1'); db.set_password(EMAIL,'secret2')
    assert db.check_password(EMAIL,'secret2') and not db.check_password(EMAIL,'secret1')

def test_chats(db):
    db.create_user(EMAIL,'secret1'); db.save_chat(EMAIL,'c','old',[])
    db.save_chat(EMAIL,'c','new',[{'role':'user','content':'hi'}])
    assert db.list_chats(EMAIL)[0]['title']=='new'
    assert db.list_chats(EMAIL)[0]['messages'][0]['content']=='hi'
    db.delete_chat(EMAIL,'c'); assert db.list_chats(EMAIL)==[]

def test_cascade(db):
    db.create_user(EMAIL,'secret1'); token=db.create_session(EMAIL); db.save_chat(EMAIL,'c','t',[])
    db.delete_user(EMAIL)
    assert db.get_user(EMAIL) is None and db.user_by_token(token) is None and db.list_chats(EMAIL)==[]

def test_reset(db):
    db.create_user(EMAIL,'secret1'); session=db.create_session(EMAIL); token=db.create_password_reset(EMAIL)
    assert token and db.reset_password(token,'secret2')
    assert not db.reset_password(token,'secret3') and db.user_by_token(session) is None
    assert db.check_password(EMAIL,'secret2')

def test_reset_cooldown(db):
    assert db.create_password_reset(EMAIL) is None
    db.create_user(EMAIL,'secret1'); assert db.create_password_reset(EMAIL)
    assert db.create_password_reset(EMAIL) is None

def test_stats(db):
    db.create_user(EMAIL,'secret1'); db.log_event('isk')
    s=db.stats(); assert s['users']==1 and s['events'][0]['total']==1
